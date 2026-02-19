"""
Title Block Extraction Service.

Extracts technical information from drawing title blocks (tabliczka rysunkowa)
using Claude Vision API.

Adapted from GRAFORM_OCR project with injection molding specific enhancements.
"""

import logging
import base64
import json
import re
from pathlib import Path
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field
from datetime import datetime

import anthropic

from argus.config import settings

logger = logging.getLogger(__name__)


@dataclass
class IdentificationInfo:
    """Drawing identification information."""
    drawing_number: Optional[str] = None
    part_name: Optional[str] = None
    part_number: Optional[str] = None
    project: Optional[str] = None
    revision: Optional[str] = None
    customer: Optional[str] = None


@dataclass
class MaterialInfo:
    """Material and treatment specifications."""
    specification: Optional[str] = None      # "PA66-GF30", "1.4301"
    heat_treatment: Optional[str] = None     # "Hartowanie 58-62 HRC"
    surface_treatment: Optional[str] = None  # "Cynkowanie", "Anodowanie"
    surface_finish: Optional[str] = None     # "Ra 3.2"


@dataclass
class GeometryInfo:
    """Geometric specifications."""
    general_tolerances: Optional[str] = None  # "ISO 2768-mK"
    scale: Optional[str] = None               # "1:1", "2:1"
    weight: Optional[str] = None              # "2.5 kg"
    format: Optional[str] = None              # "A3", "A1"


@dataclass
class DocumentationInfo:
    """Documentation metadata."""
    drawn_by: Optional[str] = None
    checked_by: Optional[str] = None
    approved_by: Optional[str] = None
    date: Optional[str] = None
    company: Optional[str] = None


@dataclass
class MoldInfo:
    """Injection mold specific information."""
    mold_number: Optional[str] = None
    cavity_count: Optional[int] = None
    machine_size: Optional[str] = None        # "250T", "500T"
    cycle_time_target: Optional[str] = None   # "25s"
    part_weight: Optional[str] = None         # "45g"


@dataclass
class TitleBlockInfo:
    """Complete title block information."""
    identification: IdentificationInfo = field(default_factory=IdentificationInfo)
    material: MaterialInfo = field(default_factory=MaterialInfo)
    geometry: GeometryInfo = field(default_factory=GeometryInfo)
    documentation: DocumentationInfo = field(default_factory=DocumentationInfo)
    mold: MoldInfo = field(default_factory=MoldInfo)
    notes: List[str] = field(default_factory=list)
    standards: List[str] = field(default_factory=list)
    special_requirements: List[str] = field(default_factory=list)
    additional_text: Optional[str] = None
    tokens_used: int = 0
    success: bool = True
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON storage."""
        return {
            "identification": {
                "drawing_number": self.identification.drawing_number,
                "part_name": self.identification.part_name,
                "part_number": self.identification.part_number,
                "project": self.identification.project,
                "revision": self.identification.revision,
                "customer": self.identification.customer,
            },
            "material": {
                "specification": self.material.specification,
                "heat_treatment": self.material.heat_treatment,
                "surface_treatment": self.material.surface_treatment,
                "surface_finish": self.material.surface_finish,
            },
            "geometry": {
                "general_tolerances": self.geometry.general_tolerances,
                "scale": self.geometry.scale,
                "weight": self.geometry.weight,
                "format": self.geometry.format,
            },
            "documentation": {
                "drawn_by": self.documentation.drawn_by,
                "checked_by": self.documentation.checked_by,
                "approved_by": self.documentation.approved_by,
                "date": self.documentation.date,
                "company": self.documentation.company,
            },
            "mold": {
                "mold_number": self.mold.mold_number,
                "cavity_count": self.mold.cavity_count,
                "machine_size": self.mold.machine_size,
                "cycle_time_target": self.mold.cycle_time_target,
                "part_weight": self.mold.part_weight,
            },
            "notes": self.notes,
            "standards": self.standards,
            "special_requirements": self.special_requirements,
            "additional_text": self.additional_text,
        }

    def generate_markdown(self, filename: str = "drawing") -> str:
        """Generate formatted Markdown document from extracted info."""
        lines = []

        lines.append(f"# Informacje Techniczne - {filename}")
        lines.append("")
        lines.append(f"*Wygenerowano: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*")
        lines.append("")
        lines.append("---")
        lines.append("")

        # Identification
        ident = self.identification
        if any([ident.drawing_number, ident.part_name, ident.project]):
            lines.append("## Identyfikacja")
            lines.append("")
            if ident.drawing_number:
                lines.append(f"- **Numer rysunku:** {ident.drawing_number}")
            if ident.part_name:
                lines.append(f"- **Nazwa części:** {ident.part_name}")
            if ident.part_number:
                lines.append(f"- **Numer części:** {ident.part_number}")
            if ident.project:
                lines.append(f"- **Projekt:** {ident.project}")
            if ident.revision:
                lines.append(f"- **Rewizja:** {ident.revision}")
            if ident.customer:
                lines.append(f"- **Klient:** {ident.customer}")
            lines.append("")

        # Material
        mat = self.material
        if any([mat.specification, mat.heat_treatment, mat.surface_treatment]):
            lines.append("## Materiał i Obróbka")
            lines.append("")
            if mat.specification:
                lines.append(f"- **Materiał:** {mat.specification}")
            if mat.heat_treatment:
                lines.append(f"- **Obróbka cieplna:** {mat.heat_treatment}")
            if mat.surface_treatment:
                lines.append(f"- **Obróbka powierzchni:** {mat.surface_treatment}")
            if mat.surface_finish:
                lines.append(f"- **Chropowatość:** {mat.surface_finish}")
            lines.append("")

        # Geometry
        geom = self.geometry
        if any([geom.general_tolerances, geom.scale, geom.weight]):
            lines.append("## Specyfikacja Geometryczna")
            lines.append("")
            if geom.general_tolerances:
                lines.append(f"- **Tolerancje ogólne:** {geom.general_tolerances}")
            if geom.scale:
                lines.append(f"- **Skala:** {geom.scale}")
            if geom.weight:
                lines.append(f"- **Masa:** {geom.weight}")
            if geom.format:
                lines.append(f"- **Format:** {geom.format}")
            lines.append("")

        # Mold info
        mold = self.mold
        if any([mold.mold_number, mold.cavity_count, mold.machine_size]):
            lines.append("## Informacje o Formie")
            lines.append("")
            if mold.mold_number:
                lines.append(f"- **Numer formy:** {mold.mold_number}")
            if mold.cavity_count:
                lines.append(f"- **Liczba gniazd:** {mold.cavity_count}")
            if mold.machine_size:
                lines.append(f"- **Wtryskarka:** {mold.machine_size}")
            if mold.cycle_time_target:
                lines.append(f"- **Docelowy czas cyklu:** {mold.cycle_time_target}")
            if mold.part_weight:
                lines.append(f"- **Masa detalu:** {mold.part_weight}")
            lines.append("")

        # Documentation
        doc = self.documentation
        if any([doc.company, doc.drawn_by, doc.date]):
            lines.append("## Dokumentacja")
            lines.append("")
            if doc.company:
                lines.append(f"- **Firma:** {doc.company}")
            if doc.drawn_by:
                lines.append(f"- **Opracował:** {doc.drawn_by}")
            if doc.checked_by:
                lines.append(f"- **Sprawdził:** {doc.checked_by}")
            if doc.approved_by:
                lines.append(f"- **Zatwierdził:** {doc.approved_by}")
            if doc.date:
                lines.append(f"- **Data:** {doc.date}")
            lines.append("")

        # Notes
        if self.notes:
            lines.append("## Uwagi")
            lines.append("")
            for note in self.notes:
                lines.append(f"- {note}")
            lines.append("")

        # Standards
        if self.standards:
            lines.append("## Normy")
            lines.append("")
            for std in self.standards:
                lines.append(f"- {std}")
            lines.append("")

        # Special requirements
        if self.special_requirements:
            lines.append("## Wymagania Specjalne")
            lines.append("")
            for req in self.special_requirements:
                lines.append(f"- {req}")
            lines.append("")

        lines.append("---")
        lines.append("")
        lines.append("*Dokument wygenerowany automatycznie przez ARGUS Drawing Analysis*")

        return "\n".join(lines)


class TitleBlockExtractor:
    """
    Extract technical information from drawing title blocks.

    Title blocks (tabliczki rysunkowe) contain:
    - Drawing/part identification
    - Material specifications
    - Heat/surface treatment
    - General tolerances
    - Revision history
    - Author, checker, approver
    - Mold-specific info for injection molding
    """

    MODEL = "claude-sonnet-4-5-20250929"
    MAX_TOKENS = 4096
    TEMPERATURE = 0.0

    # Claude API limits
    # Note: API limit is 5MB for base64, but base64 adds ~33% overhead
    # So raw file must be ~3.75MB to stay under 5MB after encoding
    MAX_IMAGE_SIZE_BYTES = int(3.75 * 1024 * 1024)  # ~3.75 MB raw (< 5 MB base64)
    MAX_IMAGE_DIMENSION = 6000  # pixels on longest side (reduced from 8000)

    def __init__(self):
        """Initialize with Anthropic client."""
        self.client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

    def _compress_image(self, image_path: Path) -> bytes:
        """Compress image if needed to fit Claude API limits."""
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
                    logger.info(f"Compressed to {compressed_size / (1024*1024):.2f} MB (quality={quality})")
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
        """Create system prompt for title block extraction."""
        return """You are a specialized AI agent for extracting technical information from engineering drawing title blocks (tabliczki rysunkowe) for injection molded parts.

## YOUR TASK

Analyze the drawing image and extract ALL technical information from:
1. Title block (usually bottom-right corner)
2. General notes area
3. Material specifications
4. Revision blocks
5. Any injection mold specific information

## INFORMATION TO EXTRACT

### IDENTIFICATION
- Drawing Number / Part Number (Numer rysunku)
- Part Name (Nazwa części)
- Project / Assembly (Projekt)
- Revision (Rewizja)
- Customer (Klient)

### MATERIAL & TREATMENT
- Material specification: steel grades, plastics (PA66-GF30, ABS, PC), etc.
- Heat treatment: hardening, tempering
- Surface treatment: plating, coating, painting
- Surface finish: Ra/Rz values

### GEOMETRY
- General tolerances: ISO 2768-mK, DIN 7168-m
- Scale: 1:1, 2:1
- Weight
- Format: A0-A4

### MOLD SPECIFIC (for injection molding)
- Mold number / Tool number
- Cavity count (1x, 2x, 4x)
- Machine size (tonnage)
- Target cycle time
- Part weight

### DOCUMENTATION
- Drawn by, Checked by, Approved by
- Date
- Company name

### NOTES & STANDARDS
- General notes
- Referenced standards (ISO, DIN)
- Special requirements

## OUTPUT FORMAT

Return ONLY a valid JSON object:
```json
{
  "identification": {
    "drawing_number": "<value or null>",
    "part_name": "<value or null>",
    "part_number": "<value or null>",
    "project": "<value or null>",
    "revision": "<value or null>",
    "customer": "<value or null>"
  },
  "material": {
    "specification": "<value or null>",
    "heat_treatment": "<value or null>",
    "surface_treatment": "<value or null>",
    "surface_finish": "<value or null>"
  },
  "geometry": {
    "general_tolerances": "<value or null>",
    "scale": "<value or null>",
    "weight": "<value or null>",
    "format": "<value or null>"
  },
  "documentation": {
    "drawn_by": "<value or null>",
    "checked_by": "<value or null>",
    "approved_by": "<value or null>",
    "date": "<value or null>",
    "company": "<value or null>"
  },
  "mold": {
    "mold_number": "<value or null>",
    "cavity_count": <number or null>,
    "machine_size": "<value or null>",
    "cycle_time_target": "<value or null>",
    "part_weight": "<value or null>"
  },
  "notes": ["<note1>", "<note2>"],
  "standards": ["<std1>", "<std2>"],
  "special_requirements": ["<req1>", "<req2>"],
  "additional_text": "<any other relevant text>"
}
```

## CRITICAL RULES

1. Extract EXACTLY what is written - do not interpret
2. If a field is not found, use null
3. Preserve original formatting
4. Look in ALL areas of the drawing
5. Return ONLY valid JSON"""

    async def extract(
        self,
        image_path: Path,
        page_number: int = 1
    ) -> TitleBlockInfo:
        """
        Extract title block information from drawing image.

        Args:
            image_path: Path to PNG image of drawing
            page_number: Page number (title block usually on page 1)

        Returns:
            TitleBlockInfo with extracted data
        """
        logger.info(f"Extracting title block from: {image_path.name}")

        if not image_path.exists():
            return TitleBlockInfo(
                success=False,
                error=f"Image not found: {image_path}"
            )

        try:
            # Encode image (with compression if needed)
            image_data, media_type = self._encode_image(image_path)

            user_prompt = f"""Analyze this technical drawing (page {page_number}) and extract all information from the title block and annotation areas.

Focus on:
1. Title block (usually bottom-right corner)
2. General notes
3. Material and treatment specifications
4. Revision information
5. Mold-specific information if present"""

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

            response_text = message.content[0].text
            tokens_used = message.usage.input_tokens + message.usage.output_tokens

            logger.info(f"Title block extraction complete, tokens: {tokens_used}")

            # Parse response
            result = self._parse_response(response_text)
            result.tokens_used = tokens_used

            return result

        except anthropic.APIError as e:
            logger.error(f"API error: {e}")
            return TitleBlockInfo(success=False, error=f"API error: {str(e)}")
        except Exception as e:
            logger.error(f"Error extracting title block: {e}", exc_info=True)
            return TitleBlockInfo(success=False, error=str(e))

    def _parse_response(self, response_text: str) -> TitleBlockInfo:
        """Parse Claude's JSON response into TitleBlockInfo."""
        result = TitleBlockInfo()

        try:
            # Extract JSON
            json_match = re.search(r'```(?:json)?\s*([\s\S]*?)\s*```', response_text)
            if json_match:
                json_str = json_match.group(1)
            else:
                json_match = re.search(r'\{[\s\S]*\}', response_text)
                if json_match:
                    json_str = json_match.group(0)
                else:
                    logger.warning("No JSON found in response")
                    return result

            data = json.loads(json_str)

            # Identification
            ident = data.get("identification", {})
            result.identification = IdentificationInfo(
                drawing_number=ident.get("drawing_number"),
                part_name=ident.get("part_name"),
                part_number=ident.get("part_number"),
                project=ident.get("project"),
                revision=ident.get("revision"),
                customer=ident.get("customer"),
            )

            # Material
            mat = data.get("material", {})
            result.material = MaterialInfo(
                specification=mat.get("specification"),
                heat_treatment=mat.get("heat_treatment"),
                surface_treatment=mat.get("surface_treatment"),
                surface_finish=mat.get("surface_finish"),
            )

            # Geometry
            geom = data.get("geometry", {})
            result.geometry = GeometryInfo(
                general_tolerances=geom.get("general_tolerances"),
                scale=geom.get("scale"),
                weight=geom.get("weight"),
                format=geom.get("format"),
            )

            # Documentation
            doc = data.get("documentation", {})
            result.documentation = DocumentationInfo(
                drawn_by=doc.get("drawn_by"),
                checked_by=doc.get("checked_by"),
                approved_by=doc.get("approved_by"),
                date=doc.get("date"),
                company=doc.get("company"),
            )

            # Mold info
            mold = data.get("mold", {})
            result.mold = MoldInfo(
                mold_number=mold.get("mold_number"),
                cavity_count=mold.get("cavity_count"),
                machine_size=mold.get("machine_size"),
                cycle_time_target=mold.get("cycle_time_target"),
                part_weight=mold.get("part_weight"),
            )

            # Lists
            result.notes = data.get("notes", [])
            result.standards = data.get("standards", [])
            result.special_requirements = data.get("special_requirements", [])
            result.additional_text = data.get("additional_text")

            result.success = True

        except json.JSONDecodeError as e:
            logger.error(f"JSON parse error: {e}")
            result.success = False
            result.error = f"JSON parse error: {str(e)}"

        return result

    async def extract_from_region(
        self,
        image_path: Path,
        x: int,
        y: int,
        width: int,
        height: int,
        page_number: int = 1
    ) -> TitleBlockInfo:
        """
        Extract title block from a specific region of an image.

        This is the recommended approach for large format drawings (A0, A1)
        where the user selects the title block region in the UI.

        Args:
            image_path: Path to full page image
            x, y: Top-left corner coordinates of the region
            width, height: Region dimensions in pixels
            page_number: Page number for reference

        Returns:
            TitleBlockInfo with extracted data
        """
        from PIL import Image
        import tempfile

        logger.info(f"Extracting title block from region: ({x}, {y}, {width}x{height})")

        try:
            # Crop region
            with Image.open(image_path) as img:
                # Handle alpha channel if present
                if img.mode in ('RGBA', 'P'):
                    img = img.convert('RGB')

                region = img.crop((x, y, x + width, y + height))

                # Save to temp file
                with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
                    region.save(tmp.name, "PNG", optimize=True)
                    tmp_path = Path(tmp.name)

            # Extract from cropped region
            result = await self.extract(tmp_path, page_number=page_number)

            # Clean up temp file
            tmp_path.unlink(missing_ok=True)

            return result

        except Exception as e:
            logger.error(f"Error extracting from region: {e}")
            return TitleBlockInfo(
                success=False,
                error=str(e)
            )


# Singleton instance
_title_block_extractor: Optional[TitleBlockExtractor] = None


def get_title_block_extractor() -> TitleBlockExtractor:
    """Get singleton title block extractor instance."""
    global _title_block_extractor
    if _title_block_extractor is None:
        _title_block_extractor = TitleBlockExtractor()
    return _title_block_extractor
