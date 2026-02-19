"""
Dimension Extraction Service.

Uses Claude Vision API to extract dimensions from technical drawings.
Adapted from GRAFORM_OCR project with injection molding specific enhancements.
"""

import logging
import base64
import json
import re
from pathlib import Path
from typing import List, Dict, Any, Optional, Literal
from dataclasses import dataclass, field
from enum import Enum

import anthropic

from argus.config import settings

logger = logging.getLogger(__name__)


class DimensionType(str, Enum):
    """Types of dimensions found in technical drawings."""
    LINEAR = "linear"
    DIAMETER = "diameter"
    RADIUS = "radius"
    ANGLE = "angle"
    THREAD = "thread"
    SURFACE = "surface"      # Ra, Rz
    GDT = "gdt"              # Geometric dimensioning & tolerancing
    WALL_THICKNESS = "wall_thickness"
    DRAFT_ANGLE = "draft_angle"
    OTHER = "other"


@dataclass
class ExtractedDimension:
    """Single dimension extracted from drawing."""
    number: Optional[int] = None
    value: str = ""
    tolerance: Optional[str] = None
    unit: str = "mm"
    dimension_type: DimensionType = DimensionType.LINEAR
    section: Optional[str] = None       # "Section A-A", "Detail K"
    note: Optional[str] = None
    is_critical: bool = False
    confidence: float = 1.0

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "number": self.number,
            "value": self.value,
            "tolerance": self.tolerance,
            "unit": self.unit,
            "dimension_type": self.dimension_type.value,
            "section": self.section,
            "note": self.note,
            "is_critical": self.is_critical,
            "confidence": self.confidence
        }


@dataclass
class ExtractionResult:
    """Result of dimension extraction from an image."""
    dimensions: List[ExtractedDimension] = field(default_factory=list)
    raw_text: Optional[str] = None
    page_number: int = 1
    tokens_used: int = 0
    success: bool = True
    error: Optional[str] = None

    @property
    def critical_dimensions(self) -> List[ExtractedDimension]:
        """Get only critical dimensions."""
        return [d for d in self.dimensions if d.is_critical]

    @property
    def tolerance_classes(self) -> List[str]:
        """Get unique tolerance specifications."""
        tolerances = set()
        for d in self.dimensions:
            if d.tolerance:
                tolerances.add(d.tolerance)
        return list(tolerances)


class DimensionExtractor:
    """
    Extract dimensions from technical drawing images using Claude Vision API.

    Supports:
    - Linear dimensions with tolerances
    - Diameters, radii, angles
    - GD&T symbols
    - Surface finish (Ra, Rz)
    - Thread specifications
    - Wall thickness callouts (injection molding)
    """

    # Claude model for vision
    MODEL = "claude-sonnet-4-5-20250929"  # Fast and accurate for extraction
    MAX_TOKENS = 4096
    TEMPERATURE = 0.0  # Deterministic extraction

    # Claude API limits
    # Note: API limit is 5MB for base64, but base64 adds ~33% overhead
    # So raw file must be ~3.75MB to stay under 5MB after encoding
    MAX_IMAGE_SIZE_BYTES = int(3.75 * 1024 * 1024)  # ~3.75 MB raw (< 5 MB base64)
    MAX_IMAGE_DIMENSION = 6000  # pixels on longest side (reduced from 8000)

    def __init__(self):
        """Initialize with Anthropic client."""
        self.client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

    def _compress_image(self, image_path: Path) -> bytes:
        """
        Compress image if needed to fit Claude API limits.

        Args:
            image_path: Path to source image

        Returns:
            Compressed image bytes (JPEG format)
        """
        from PIL import Image
        import io

        with Image.open(image_path) as img:
            original_size = image_path.stat().st_size
            width, height = img.size

            logger.info(f"Original image: {width}x{height}, {original_size / (1024*1024):.2f} MB")

            # Check if resizing needed
            max_dim = max(width, height)
            if max_dim > self.MAX_IMAGE_DIMENSION:
                scale = self.MAX_IMAGE_DIMENSION / max_dim
                new_width = int(width * scale)
                new_height = int(height * scale)
                img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
                logger.info(f"Resized to: {new_width}x{new_height}")

            # Convert to RGB if necessary (for JPEG)
            if img.mode in ('RGBA', 'P'):
                img = img.convert('RGB')

            # Try different quality levels to fit under limit
            for quality in [85, 70, 55, 40]:
                buffer = io.BytesIO()
                img.save(buffer, format='JPEG', quality=quality, optimize=True)
                compressed_size = buffer.tell()

                if compressed_size <= self.MAX_IMAGE_SIZE_BYTES:
                    logger.info(
                        f"Compressed to {compressed_size / (1024*1024):.2f} MB "
                        f"(quality={quality})"
                    )
                    buffer.seek(0)
                    return buffer.read()

            # If still too large, resize more aggressively
            logger.warning("Image still too large, reducing resolution further")
            width, height = img.size
            img = img.resize((width // 2, height // 2), Image.Resampling.LANCZOS)

            buffer = io.BytesIO()
            img.save(buffer, format='JPEG', quality=50, optimize=True)
            buffer.seek(0)
            return buffer.read()

    def _encode_image(self, image_path: Path) -> tuple[str, str]:
        """
        Encode image to base64, compressing if needed.

        Returns:
            Tuple of (base64_data, media_type)
        """
        file_size = image_path.stat().st_size

        # If small enough, use original PNG
        if file_size <= self.MAX_IMAGE_SIZE_BYTES:
            with open(image_path, "rb") as f:
                data = base64.standard_b64encode(f.read()).decode("utf-8")
            return data, "image/png"

        # Otherwise compress to JPEG
        compressed = self._compress_image(image_path)
        data = base64.standard_b64encode(compressed).decode("utf-8")
        return data, "image/jpeg"

    def _create_system_prompt(self) -> str:
        """Create system prompt for dimension extraction."""
        return """You are a specialized AI agent for extracting dimensions from technical drawings of injection molded parts.

## EXTRACTION PROTOCOL

For each dimension in the image, extract:

### 1. IDENTIFY DIMENSIONS
Look for:
- Numbered callout boxes (red/colored boxes with numbers: 1, 2, 3...)
- Dimension lines with values
- Tolerances (+/-, h7, H7, etc.)
- GD&T symbols and frames

### 2. DIMENSION TYPES
| Type | Visual Example | How to Extract |
|------|----------------|----------------|
| Linear | "57.3 ±0.5" | value=57.3, tolerance=±0.5 |
| Diameter | "⌀ 22.3 +0/-0.3" | value=⌀ 22.3, tolerance=+0/-0.3 |
| Radius | "R 10.85 ±0.20" | value=R 10.85, tolerance=±0.20 |
| Angle | "30°" or "1.5°" (draft) | value=30°, unit=degrees |
| Thread | "M24 X 2.0" | value=M24 X 2.0, type=thread |
| Surface | "Ra 3.2" or "Rz 16" | value=Ra 3.2, type=surface |
| GD&T | "⌖ 0.1 A B" | value=⌖ 0.1, note=A B |
| Wall thickness | "t = 2.5" or "2.5 wall" | value=2.5, type=wall_thickness |

### 3. RECOGNIZE SYMBOLS
**Dimension Symbols:**
- ⌀ = diameter
- R = radius
- □ = square
- ° = degrees (angle)
- t = wall thickness

**GD&T Symbols:**
- ⌖ = position
- ⌓ = straightness
- ⌒ = flatness
- ○ = circularity
- ⊙ = concentricity
- ∥ = parallelism
- ⊥ = perpendicularity

**Critical Markers:**
- ◆ = major characteristic
- ▼ = critical characteristic (ALWAYS has tolerance)
- (4X) = repeated 4 times

### 4. INJECTION MOLDING SPECIFICS
Pay attention to:
- Draft angles (typically 0.5° - 3°)
- Wall thickness dimensions
- Gate location markers (⊕)
- Ejector pin locations
- Parting line indicators
- Rib/boss dimensions

## OUTPUT FORMAT

Return ONLY a valid JSON object:
```json
{
  "dimensions": [
    {
      "number": 1,
      "value": "57.3",
      "tolerance": "±0.5",
      "unit": "mm",
      "dimension_type": "linear",
      "section": null,
      "note": null,
      "is_critical": false
    },
    {
      "number": 2,
      "value": "⌀ 22.3",
      "tolerance": "+0/-0.3",
      "unit": "mm",
      "dimension_type": "diameter",
      "section": "Section G-G",
      "note": "◆",
      "is_critical": true
    }
  ],
  "raw_text": "All readable text from the drawing area"
}
```

## CRITICAL RULES

1. Extract EVERY visible dimension - do not skip any
2. Preserve EXACT formatting of values and tolerances
3. Mark dimensions with ▼ or ◆ as is_critical: true
4. For injection molding drawings, identify wall thickness and draft angles
5. If no dimensions visible, return empty array
6. Return ONLY valid JSON, no explanations"""

    async def extract_from_image(
        self,
        image_path: Path,
        page_number: int = 1,
        context: Optional[str] = None
    ) -> ExtractionResult:
        """
        Extract dimensions from a single image.

        Args:
            image_path: Path to PNG image
            page_number: Page number for reference
            context: Optional context about what to focus on

        Returns:
            ExtractionResult with extracted dimensions
        """
        logger.info(f"Extracting dimensions from: {image_path.name}")

        if not image_path.exists():
            return ExtractionResult(
                success=False,
                error=f"Image not found: {image_path}",
                page_number=page_number
            )

        try:
            # Encode image (with compression if needed)
            image_data, media_type = self._encode_image(image_path)

            # Build user prompt
            user_prompt = f"Analyze this technical drawing (page {page_number}) and extract all visible dimensions."
            if context:
                user_prompt += f"\n\nContext: {context}"

            # Call Claude Vision
            message = self.client.messages.create(
                model=self.MODEL,
                max_tokens=self.MAX_TOKENS,
                temperature=self.TEMPERATURE,
                system=self._create_system_prompt(),
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image",
                                "source": {
                                    "type": "base64",
                                    "media_type": media_type,
                                    "data": image_data,
                                },
                            },
                            {
                                "type": "text",
                                "text": user_prompt
                            }
                        ],
                    }
                ],
            )

            # Extract response
            response_text = message.content[0].text
            tokens_used = message.usage.input_tokens + message.usage.output_tokens

            logger.info(f"Extraction complete, tokens used: {tokens_used}")

            # Parse JSON response
            dimensions = self._parse_response(response_text)

            return ExtractionResult(
                dimensions=dimensions,
                raw_text=response_text,
                page_number=page_number,
                tokens_used=tokens_used,
                success=True
            )

        except anthropic.APIError as e:
            logger.error(f"API error during extraction: {e}")
            return ExtractionResult(
                success=False,
                error=f"API error: {str(e)}",
                page_number=page_number
            )
        except Exception as e:
            logger.error(f"Error extracting dimensions: {e}", exc_info=True)
            return ExtractionResult(
                success=False,
                error=str(e),
                page_number=page_number
            )

    def _parse_response(self, response_text: str) -> List[ExtractedDimension]:
        """
        Parse Claude's JSON response into ExtractedDimension objects.

        Args:
            response_text: Raw response from Claude

        Returns:
            List of ExtractedDimension objects
        """
        dimensions = []

        try:
            # Try to extract JSON from response
            # Sometimes Claude wraps JSON in markdown code blocks
            json_match = re.search(r'```(?:json)?\s*([\s\S]*?)\s*```', response_text)
            if json_match:
                json_str = json_match.group(1)
            else:
                # Try to find raw JSON object
                json_match = re.search(r'\{[\s\S]*\}', response_text)
                if json_match:
                    json_str = json_match.group(0)
                else:
                    logger.warning("No JSON found in response")
                    return dimensions

            data = json.loads(json_str)

            for dim_data in data.get("dimensions", []):
                try:
                    dim_type_str = dim_data.get("dimension_type", "linear")
                    try:
                        dim_type = DimensionType(dim_type_str)
                    except ValueError:
                        dim_type = DimensionType.OTHER

                    dim = ExtractedDimension(
                        number=dim_data.get("number"),
                        value=str(dim_data.get("value", "")),
                        tolerance=dim_data.get("tolerance"),
                        unit=dim_data.get("unit", "mm"),
                        dimension_type=dim_type,
                        section=dim_data.get("section"),
                        note=dim_data.get("note"),
                        is_critical=dim_data.get("is_critical", False),
                        confidence=dim_data.get("confidence", 1.0)
                    )
                    dimensions.append(dim)
                except Exception as e:
                    logger.warning(f"Failed to parse dimension: {e}")
                    continue

        except json.JSONDecodeError as e:
            logger.error(f"JSON parse error: {e}")

        return dimensions

    async def extract_from_pages(
        self,
        image_paths: List[Path],
        context: Optional[str] = None
    ) -> List[ExtractionResult]:
        """
        Extract dimensions from multiple pages.

        Args:
            image_paths: List of page image paths
            context: Optional context

        Returns:
            List of ExtractionResult, one per page
        """
        results = []
        total_tokens = 0

        for i, path in enumerate(image_paths, 1):
            logger.info(f"Processing page {i}/{len(image_paths)}")
            result = await self.extract_from_image(path, page_number=i, context=context)
            results.append(result)
            total_tokens += result.tokens_used

        logger.info(f"Extracted from {len(image_paths)} pages, total tokens: {total_tokens}")
        return results

    async def extract_from_region(
        self,
        image_path: Path,
        x: int,
        y: int,
        width: int,
        height: int,
        page_number: int = 1
    ) -> ExtractionResult:
        """
        Extract dimensions from a specific region of an image.

        Args:
            image_path: Path to full page image
            x, y: Top-left corner coordinates
            width, height: Region dimensions
            page_number: Page number for reference

        Returns:
            ExtractionResult with dimensions from region
        """
        from PIL import Image
        import tempfile

        logger.info(f"Extracting from region: ({x}, {y}, {width}, {height})")

        try:
            # Crop region
            with Image.open(image_path) as img:
                region = img.crop((x, y, x + width, y + height))

                # Save to temp file
                with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
                    region.save(tmp.name, "PNG")
                    tmp_path = Path(tmp.name)

            # Extract from cropped region
            result = await self.extract_from_image(
                tmp_path,
                page_number=page_number,
                context="This is a user-selected region from the drawing."
            )

            # Clean up temp file
            tmp_path.unlink(missing_ok=True)

            return result

        except Exception as e:
            logger.error(f"Error extracting from region: {e}")
            return ExtractionResult(
                success=False,
                error=str(e),
                page_number=page_number
            )


# Singleton instance
_dimension_extractor: Optional[DimensionExtractor] = None


def get_dimension_extractor() -> DimensionExtractor:
    """Get singleton dimension extractor instance."""
    global _dimension_extractor
    if _dimension_extractor is None:
        _dimension_extractor = DimensionExtractor()
    return _dimension_extractor
