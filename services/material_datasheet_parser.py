"""
Material Datasheet Parser

Extracts injection molding parameters from manufacturer datasheets (PDF)
using Claude Vision API for accurate multi-modal parsing.

Core component of process optimization system (Week 1).
"""

import json
import time
import base64
from pathlib import Path
from typing import Optional, List, Dict, Any
import logging

try:
    from pdf2image import convert_from_path
    PDF2IMAGE_AVAILABLE = True
except ImportError:
    PDF2IMAGE_AVAILABLE = False
    logging.warning("pdf2image not installed. Install: pip install pdf2image pillow")

from argus.services.anthropic import AnthropicService
from argus.services.material_datasheet import (
    MaterialDatasheet,
    DatasheetParsingResult,
    ExtractionMethod,
    PolymerFamily,
    FillerType,
)
from argus.config import settings


logger = logging.getLogger(__name__)


class MaterialDatasheetParser:
    """
    Parse material datasheets using Vision API.

    Extracts injection molding parameters from PDF datasheets using
    Claude Sonnet 4.5 Vision API for multi-modal understanding.

    Example:
        parser = MaterialDatasheetParser(use_vision=True)
        result = await parser.parse_datasheet(
            Path("Zytel_XT70G35HSL_BK044A.pdf")
        )
        if result.success:
            print(f"Melt temp: {result.datasheet.melt_temp_c}°C")
    """

    # Vision API cost estimation (2026-02-13 pricing)
    VISION_COST_PER_1K_INPUT_TOKENS = 0.003  # $3 per million
    VISION_COST_PER_1K_OUTPUT_TOKENS = 0.015  # $15 per million
    ESTIMATED_TOKENS_PER_PAGE = 1500  # Conservative estimate for datasheet pages

    def __init__(
        self,
        use_vision: bool = True,
        max_pages: int = 15,
        anthropic_api_key: Optional[str] = None,
    ):
        """
        Initialize parser.

        Args:
            use_vision: Use Claude Vision API (recommended for accuracy)
            max_pages: Maximum pages to process from PDF
            anthropic_api_key: Optional API key (defaults to settings)
        """
        self.use_vision = use_vision
        self.max_pages = max_pages

        if self.use_vision:
            api_key = anthropic_api_key or settings.anthropic_api_key
            if not api_key:
                raise ValueError("ANTHROPIC_API_KEY required for Vision API parsing")
            self.client = AnthropicService(api_key=api_key)
        else:
            self.client = None

        if not PDF2IMAGE_AVAILABLE:
            raise ImportError(
                "pdf2image required for datasheet parsing. "
                "Install: pip install pdf2image pillow\n"
                "System dependencies: poppler-utils (apt install poppler-utils)"
            )

    async def parse_datasheet(
        self,
        pdf_path: Path,
        material_hint: Optional[str] = None,
    ) -> DatasheetParsingResult:
        """
        Parse material datasheet from PDF.

        Args:
            pdf_path: Path to PDF datasheet
            material_hint: Optional material name hint for disambiguation

        Returns:
            DatasheetParsingResult with parsed data or error
        """
        start_time = time.time()

        try:
            if not pdf_path.exists():
                return DatasheetParsingResult(
                    success=False,
                    error_message=f"PDF not found: {pdf_path}",
                )

            logger.info(f"Parsing datasheet: {pdf_path.name}")

            if self.use_vision:
                result = await self._parse_with_vision(pdf_path, material_hint)
            else:
                # Fallback to Docling (future implementation)
                result = await self._parse_with_docling(pdf_path)

            processing_time = time.time() - start_time
            result.processing_time_s = processing_time

            if result.success:
                logger.info(
                    f"✅ Parsed {pdf_path.name} in {processing_time:.2f}s "
                    f"(confidence: {result.datasheet.extraction_confidence:.2f})"
                )
            else:
                logger.error(f"❌ Failed to parse {pdf_path.name}: {result.error_message}")

            return result

        except Exception as e:
            logger.exception(f"Exception parsing {pdf_path.name}")
            return DatasheetParsingResult(
                success=False,
                error_message=f"Exception: {str(e)}",
                processing_time_s=time.time() - start_time,
            )

    async def _parse_with_vision(
        self,
        pdf_path: Path,
        material_hint: Optional[str] = None,
    ) -> DatasheetParsingResult:
        """Parse datasheet using Claude Vision API."""
        try:
            # Convert PDF to images (first max_pages pages)
            logger.info(f"Converting PDF to images (max {self.max_pages} pages)...")
            images = self._pdf_to_images(pdf_path, max_pages=self.max_pages)

            if not images:
                return DatasheetParsingResult(
                    success=False,
                    error_message="Failed to convert PDF to images",
                )

            logger.info(f"Converted {len(images)} pages to images")

            # Estimate cost
            estimated_cost = self._estimate_vision_cost(len(images))
            logger.info(f"Estimated Vision API cost: ${estimated_cost:.3f}")

            # Build prompt
            prompt = self._build_vision_prompt(material_hint)

            # Call Vision API
            logger.info("Calling Claude Vision API...")
            response = await self.client.vision_multi(
                images_base64=images,
                media_type="image/jpeg",
                prompt=prompt,
                max_tokens=8192,
                temperature=0.0,  # Deterministic extraction
            )

            # Parse response
            response_text = response.content
            logger.debug(f"Vision API response: {response_text[:500]}...")

            # Extract JSON from response
            datasheet_data = self._extract_json_from_response(response_text)

            if not datasheet_data:
                return DatasheetParsingResult(
                    success=False,
                    error_message="Failed to extract JSON from Vision API response",
                )

            # Convert to MaterialDatasheet
            datasheet = self._dict_to_datasheet(datasheet_data, pdf_path)

            # Calculate actual cost
            actual_cost = self._calculate_actual_cost(response)

            return DatasheetParsingResult(
                success=True,
                datasheet=datasheet,
                processing_time_s=0.0,  # Will be set by caller
                vision_api_cost_usd=actual_cost,
                pages_processed=len(images),
            )

        except Exception as e:
            logger.exception("Vision API parsing failed")
            return DatasheetParsingResult(
                success=False,
                error_message=f"Vision API error: {str(e)}",
            )

    def _pdf_to_images(self, pdf_path: Path, max_pages: int = 15) -> List[str]:
        """
        Convert PDF pages to base64-encoded JPEG images.

        Args:
            pdf_path: Path to PDF file
            max_pages: Maximum number of pages to convert

        Returns:
            List of base64-encoded JPEG images
        """
        try:
            # Convert PDF to PIL images
            images = convert_from_path(
                str(pdf_path),
                first_page=1,
                last_page=max_pages,
                dpi=150,  # Balance quality vs. size
                fmt="jpeg",
            )

            # Convert to base64
            base64_images = []
            for img in images:
                import io
                buffer = io.BytesIO()
                img.save(buffer, format="JPEG", quality=85)
                img_bytes = buffer.getvalue()
                img_base64 = base64.b64encode(img_bytes).decode("utf-8")
                base64_images.append(img_base64)

            return base64_images

        except Exception as e:
            logger.error(f"PDF to images conversion failed: {e}")
            return []

    def _build_vision_prompt(self, material_hint: Optional[str] = None) -> str:
        """Build Vision API prompt for datasheet extraction."""
        hint_section = ""
        if material_hint:
            hint_section = f"\n\nMaterial hint: {material_hint}"

        return f"""Extract injection molding processing parameters from this material datasheet.

Focus on the **PROCESSING CONDITIONS** section, typically in pages 3-8.

**CRITICAL FIELDS** (highest priority):
- melt_temp_c_min, melt_temp_c_max (°C)
- mold_temp_c_min, mold_temp_c_max (°C)
- drying_temp_c_min, drying_temp_c_max (°C)
- drying_time_hours

**IMPORTANT FIELDS**:
- material_name (full commercial name)
- grade, manufacturer
- polymer_family (PA, PA66, PP, PE, ABS, PC, POM, PBT, PET, PS, PPS, PEEK, etc.)
- filler_type (glass_fiber, carbon_fiber, mineral, talc, none, other)
- filler_percentage (0-60%)
- density_g_cm3
- shrinkage_parallel, shrinkage_perpendicular (%)

**OPTIONAL FIELDS** (if available):
- max_residence_time_min
- melt_flow_rate (string, e.g., "10 g/10min (275°C, 5kg)")
- moisture_sensitivity (high, medium, low)
- recommended_injection_speed (string)

**OUTPUT FORMAT**:
Return ONLY valid JSON with these exact field names. Use null for missing fields.

{{
  "material_name": "Full commercial name",
  "grade": "Grade designation",
  "manufacturer": "Company name",
  "polymer_family": "PA66",
  "filler_type": "glass_fiber",
  "filler_percentage": 35.0,

  "melt_temp_c_min": 260.0,
  "melt_temp_c_max": 290.0,
  "mold_temp_c_min": 80.0,
  "mold_temp_c_max": 120.0,
  "drying_temp_c_min": 80.0,
  "drying_temp_c_max": 90.0,
  "drying_time_hours": 4.0,
  "max_residence_time_min": 8.0,

  "density_g_cm3": 1.48,
  "shrinkage_parallel": 0.3,
  "shrinkage_perpendicular": 0.8,
  "melt_flow_rate": "10 g/10min (275°C, 5kg)",

  "moisture_sensitivity": "high",
  "recommended_injection_speed": "medium to fast",
  "special_notes": "Any warnings or special considerations"
}}

**IMPORTANT**:
- Return ONLY the JSON object, no markdown code blocks
- Use null for missing fields
- Temperatures in °C (convert from °F if needed: °C = (°F - 32) × 5/9)
- Percentages as decimals (35% → 35.0)
- If ranges like "260-290°C", split to min/max
{hint_section}"""

    def _extract_json_from_response(self, response_text: str) -> Optional[Dict[str, Any]]:
        """Extract JSON from Vision API response (handles markdown code blocks)."""
        try:
            # Try direct JSON parsing first
            return json.loads(response_text)
        except json.JSONDecodeError:
            pass

        # Try extracting from markdown code block
        if "```json" in response_text:
            start = response_text.find("```json") + 7
            end = response_text.find("```", start)
            if end != -1:
                json_str = response_text[start:end].strip()
                try:
                    return json.loads(json_str)
                except json.JSONDecodeError:
                    pass

        # Try extracting from any code block
        if "```" in response_text:
            start = response_text.find("```") + 3
            end = response_text.find("```", start)
            if end != -1:
                json_str = response_text[start:end].strip()
                try:
                    return json.loads(json_str)
                except json.JSONDecodeError:
                    pass

        logger.error("Failed to extract JSON from Vision API response")
        return None

    def _dict_to_datasheet(
        self,
        data: Dict[str, Any],
        pdf_path: Path,
    ) -> MaterialDatasheet:
        """Convert parsed dictionary to MaterialDatasheet object."""
        # Parse polymer family
        polymer_str = data.get("polymer_family", "OTHER").upper()
        try:
            polymer_family = PolymerFamily[polymer_str]
        except KeyError:
            logger.warning(f"Unknown polymer family '{polymer_str}', using OTHER")
            polymer_family = PolymerFamily.OTHER

        # Parse filler type
        filler_str = data.get("filler_type", "none").lower()
        filler_map = {
            "glass_fiber": FillerType.GLASS_FIBER,
            "glass": FillerType.GLASS_FIBER,
            "carbon_fiber": FillerType.CARBON_FIBER,
            "carbon": FillerType.CARBON_FIBER,
            "mineral": FillerType.MINERAL,
            "talc": FillerType.TALC,
            "none": FillerType.NONE,
        }
        filler_type = filler_map.get(filler_str, FillerType.OTHER)

        # Build temperature tuples
        melt_temp = None
        if data.get("melt_temp_c_min") and data.get("melt_temp_c_max"):
            melt_temp = (float(data["melt_temp_c_min"]), float(data["melt_temp_c_max"]))

        mold_temp = None
        if data.get("mold_temp_c_min") and data.get("mold_temp_c_max"):
            mold_temp = (float(data["mold_temp_c_min"]), float(data["mold_temp_c_max"]))

        drying_temp = None
        if data.get("drying_temp_c_min") and data.get("drying_temp_c_max"):
            drying_temp = (float(data["drying_temp_c_min"]), float(data["drying_temp_c_max"]))

        # Identify missing critical fields
        missing_fields = []
        critical_fields = [
            "melt_temp_c_min", "melt_temp_c_max",
            "mold_temp_c_min", "mold_temp_c_max",
        ]
        for field in critical_fields:
            if not data.get(field):
                missing_fields.append(field)

        # Calculate confidence score
        # Base: 0.9 (Vision API is high quality)
        # Penalty: -0.1 per missing critical field
        # Penalty: -0.05 per missing important field
        confidence = 0.9
        confidence -= len(missing_fields) * 0.1

        important_fields = ["drying_temp_c_min", "drying_time_hours", "density_g_cm3"]
        for field in important_fields:
            if not data.get(field):
                confidence -= 0.05
                missing_fields.append(field)

        confidence = max(0.0, min(1.0, confidence))  # Clamp to [0, 1]

        # Create datasheet object
        return MaterialDatasheet(
            # Identification
            material_name=data.get("material_name", "Unknown"),
            grade=data.get("grade", ""),
            manufacturer=data.get("manufacturer", ""),
            polymer_family=polymer_family,
            filler_type=filler_type,
            filler_percentage=data.get("filler_percentage"),

            # Critical processing
            melt_temp_c=melt_temp,
            mold_temp_c=mold_temp,
            drying_temp_c=drying_temp,
            drying_time_hours=data.get("drying_time_hours"),
            max_residence_time_min=data.get("max_residence_time_min"),

            # Physical properties
            shrinkage_parallel=data.get("shrinkage_parallel"),
            shrinkage_perpendicular=data.get("shrinkage_perpendicular"),
            density_g_cm3=data.get("density_g_cm3"),
            melt_flow_rate=data.get("melt_flow_rate"),

            # Optional
            moisture_sensitivity=data.get("moisture_sensitivity"),
            recommended_injection_speed=data.get("recommended_injection_speed"),
            special_notes=data.get("special_notes"),

            # Metadata
            extraction_method=ExtractionMethod.VISION_API,
            extraction_confidence=confidence,
            missing_fields=missing_fields,
            source_pdf_path=str(pdf_path),
        )

    def _estimate_vision_cost(self, num_pages: int) -> float:
        """Estimate Vision API cost for parsing."""
        input_tokens = num_pages * self.ESTIMATED_TOKENS_PER_PAGE
        output_tokens = 2000  # Typical JSON response size

        cost = (
            (input_tokens / 1000) * self.VISION_COST_PER_1K_INPUT_TOKENS +
            (output_tokens / 1000) * self.VISION_COST_PER_1K_OUTPUT_TOKENS
        )
        return cost

    def _calculate_actual_cost(self, response: Any) -> float:
        """Calculate actual cost from API usage statistics."""
        if not response:
            return 0.0

        input_tokens = response.input_tokens
        output_tokens = response.output_tokens

        cost = (
            (input_tokens / 1000) * self.VISION_COST_PER_1K_INPUT_TOKENS +
            (output_tokens / 1000) * self.VISION_COST_PER_1K_OUTPUT_TOKENS
        )
        return cost

    async def _parse_with_docling(self, pdf_path: Path) -> DatasheetParsingResult:
        """Fallback parser using Docling (IBM) - future implementation."""
        return DatasheetParsingResult(
            success=False,
            error_message="Docling parser not yet implemented (Week 1 Day 5)",
        )


# ===== CLI Test Script =====

async def main():
    """Test parser with GRAFORM datasheet."""
    import asyncio
    from pathlib import Path

    # GRAFORM datasheet path
    datasheet_path = Path(
        "/home/jarek/projects/ARGUS/knowledge_base/GRAFORM_pliki/"
        "Zytel® XT70G35HSL BK044A-gb.pdf"
    )

    if not datasheet_path.exists():
        print(f"❌ Datasheet not found: {datasheet_path}")
        return

    print(f"🔍 Testing Material Datasheet Parser")
    print(f"   PDF: {datasheet_path.name}")
    print()

    # Parse with Vision API
    parser = MaterialDatasheetParser(use_vision=True, max_pages=15)
    result = await parser.parse_datasheet(datasheet_path, material_hint="PA66-GF35")

    if result.success:
        ds = result.datasheet
        print(f"✅ SUCCESS")
        print(f"   Material: {ds.material_name}")
        print(f"   Polymer: {ds.polymer_family.value}")
        print(f"   Filler: {ds.filler_type.value} ({ds.filler_percentage}%)")
        print()
        print(f"   Melt temp: {ds.melt_temp_c}°C")
        print(f"   Mold temp: {ds.mold_temp_c}°C")
        print(f"   Drying: {ds.drying_temp_c}°C for {ds.drying_time_hours}h")
        print()
        print(f"   Confidence: {ds.extraction_confidence:.2f}")
        print(f"   Missing fields: {ds.missing_fields}")
        print()
        print(f"   Processing time: {result.processing_time_s:.2f}s")
        print(f"   Cost: ${result.vision_api_cost_usd:.4f}")
        print(f"   Pages: {result.pages_processed}")
    else:
        print(f"❌ FAILED: {result.error_message}")


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
