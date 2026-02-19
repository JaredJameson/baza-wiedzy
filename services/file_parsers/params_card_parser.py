"""
Params card parser — extracts injection molding process parameters from photos.

Supports:
- Analog paper parameter cards (handwritten or printed forms)
- Machine HMI screens (Engel, Arburg, Fanuc, KraussMaffei, etc.)

Uses Claude Vision API for OCR and structured extraction.
"""

import base64
import json
import logging
import re
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Dict, List, Optional, Any

from argus.services.anthropic import get_anthropic_service

logger = logging.getLogger(__name__)


# =============================================================================
# RESULT DATACLASS
# =============================================================================

@dataclass
class ParamsCardResult:
    """Structured result from params card OCR extraction."""

    # Process parameters (mapped to ProcessCard JSONB fields)
    barrel_temperatures: Dict[str, Any] = field(default_factory=dict)
    # { zone1_hopper_c, zone2_c, zone3_c, zone4_c, zone5_c, nozzle_c }

    mold_temperatures: Dict[str, Any] = field(default_factory=dict)
    # { fixed_side_c, moving_side_c, coolant_temp_c }

    injection_parameters: Dict[str, Any] = field(default_factory=dict)
    # { injection_pressure_bar, injection_speed_mm_s, injection_time_s,
    #   holding_pressure_bar, holding_time_s, vp_position_mm,
    #   shot_size_mm, cushion_mm, screw_rpm, back_pressure_bar }

    cycle_times: Dict[str, Any] = field(default_factory=dict)
    # { injection_s, packing_s, cooling_s, mold_open_s, mold_close_s,
    #   ejection_s, total_cycle_s }

    clamping_parameters: Dict[str, Any] = field(default_factory=dict)
    # { clamping_force_kn, clamping_force_tons, opening_stroke_mm }

    ejection_parameters: Dict[str, Any] = field(default_factory=dict)
    # { stroke_mm, speed_mm_s, strokes_count }

    hot_runner_temperatures: Dict[str, Any] = field(default_factory=dict)
    # { zones: { HR1: temp, HR2: temp, ... } }

    material_info: Dict[str, Any] = field(default_factory=dict)
    # { type, batch_number } — if visible on card

    machine_info: Dict[str, Any] = field(default_factory=dict)
    # { model, machine_number, operator } — if visible

    quality_control: Dict[str, Any] = field(default_factory=dict)
    # { part_weight_g, runner_weight_g }

    # Extraction metadata
    confidence_scores: Dict[str, float] = field(default_factory=dict)
    # { overall, barrel_temperatures, mold_temperatures, injection_parameters,
    #   cycle_times, clamping_parameters }

    extraction_warnings: List[str] = field(default_factory=list)
    raw_extracted_text: str = ""
    detected_card_type: str = "unknown"   # "analog_paper" | "hmi_screen" | "printed_report"
    tokens_used: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @property
    def overall_confidence(self) -> float:
        return self.confidence_scores.get("overall", 0.0)

    def has_data(self) -> bool:
        """Return True if at least some parameters were extracted."""
        return any([
            self.barrel_temperatures,
            self.mold_temperatures,
            self.injection_parameters,
            self.cycle_times,
        ])


# =============================================================================
# PARSER
# =============================================================================

class ParamsCardParser:
    """
    Extract injection molding process parameters from photos using Vision API.

    Handles:
    - Analog paper cards (handwritten forms used by technologists)
    - Machine HMI screens (screenshots or photos of machine panels)
    - Printed machine reports

    Returns structured ParamsCardResult mapped to ProcessCard JSONB fields.
    """

    SYSTEM_PROMPT = """Jesteś ekspertem od procesu wtryskiwania tworzyw sztucznych.
Twoim zadaniem jest wyciągnięcie parametrów procesu z zdjęcia karty technologicznej
lub ekranu maszyny wtryskowej.

Zasady:
- Odczytaj WSZYSTKIE widoczne wartości liczbowe z ich jednostkami
- Przypisz je do odpowiednich kategorii parametrów
- Jeśli wartość jest nieczytelna, wpisz null
- Podaj pewność ekstrakcji dla każdej sekcji (0.0-1.0)
- Wykryj typ dokumentu (analog_paper / hmi_screen / printed_report)
- Odpowiedz WYŁĄCZNIE w formacie JSON (bez markdown, bez wyjaśnień)"""

    ANALOG_CARD_PROMPT = """Przeanalizuj to zdjęcie karty parametrów procesu wtrysku (karta papierowa).

Odczytaj wszystkie parametry i zwróć JSON o tej strukturze:

{
  "detected_card_type": "analog_paper",
  "confidence_scores": {
    "overall": 0.85,
    "barrel_temperatures": 0.9,
    "mold_temperatures": 0.8,
    "injection_parameters": 0.75,
    "cycle_times": 0.85,
    "clamping_parameters": 0.7
  },
  "barrel_temperatures": {
    "zone1_hopper_c": 220,
    "zone2_c": 230,
    "zone3_c": 240,
    "zone4_c": 245,
    "zone5_c": 245,
    "nozzle_c": 240
  },
  "mold_temperatures": {
    "fixed_side_c": 60,
    "moving_side_c": 55,
    "coolant_temp_c": null
  },
  "injection_parameters": {
    "injection_pressure_bar": 900,
    "injection_speed_mm_s": 80,
    "injection_time_s": 2.5,
    "holding_pressure_bar": 700,
    "holding_time_s": 8.0,
    "vp_position_mm": 15.0,
    "shot_size_mm": 120.0,
    "cushion_mm": 5.0,
    "screw_rpm": 120,
    "back_pressure_bar": 50
  },
  "cycle_times": {
    "injection_s": 2.5,
    "packing_s": 8.0,
    "cooling_s": 22.0,
    "mold_open_s": 3.0,
    "mold_close_s": 2.5,
    "ejection_s": 2.0,
    "total_cycle_s": 42.0
  },
  "clamping_parameters": {
    "clamping_force_kn": null,
    "clamping_force_tons": 250,
    "opening_stroke_mm": 350
  },
  "ejection_parameters": {
    "stroke_mm": null,
    "speed_mm_s": null,
    "strokes_count": null
  },
  "hot_runner_temperatures": {
    "zones": {}
  },
  "material_info": {
    "type": null,
    "batch_number": null
  },
  "machine_info": {
    "model": null,
    "machine_number": null,
    "operator": null
  },
  "quality_control": {
    "part_weight_g": null,
    "runner_weight_g": null
  },
  "extraction_warnings": [],
  "raw_extracted_text": "sumaryczny tekst z karty"
}

WAŻNE:
- Temperatury stref cylindra: szukaj wartości 150-350°C
- Ciśnienie wtrysku: typowo 500-2000 bar
- Czasy: w sekundach
- Siła zwarcia: w tonach LUB kN (przelicz: 1t ≈ 9.81 kN)
- Jeśli pole niewidoczne: null (nie 0)
- Dla gorących kanałów szukaj HR1, HR2 itp."""

    HMI_SCREEN_PROMPT = """Przeanalizuj to zdjęcie ekranu sterownika maszyny wtryskowej (HMI/panel operatora).

Producenci maszyn: Engel, Arburg, KraussMaffei, Haitian, Sumitomo, Fanuc, Demag, Nissei, Battenfeld

Odczytaj wszystkie parametry procesu widoczne na ekranie i zwróć JSON o tej strukturze:

{
  "detected_card_type": "hmi_screen",
  "machine_brand": "ENGEL",
  "confidence_scores": {
    "overall": 0.90,
    "barrel_temperatures": 0.95,
    "mold_temperatures": 0.90,
    "injection_parameters": 0.88,
    "cycle_times": 0.85,
    "clamping_parameters": 0.80
  },
  "barrel_temperatures": {
    "zone1_hopper_c": 220,
    "zone2_c": 230,
    "zone3_c": 240,
    "zone4_c": 245,
    "zone5_c": 245,
    "nozzle_c": 240
  },
  "mold_temperatures": {
    "fixed_side_c": 60,
    "moving_side_c": 55,
    "coolant_temp_c": null
  },
  "injection_parameters": {
    "injection_pressure_bar": 900,
    "injection_speed_mm_s": 80,
    "injection_time_s": 2.5,
    "holding_pressure_bar": 700,
    "holding_time_s": 8.0,
    "vp_position_mm": 15.0,
    "shot_size_mm": 120.0,
    "cushion_mm": 5.0,
    "screw_rpm": 120,
    "back_pressure_bar": 50
  },
  "cycle_times": {
    "injection_s": 2.5,
    "packing_s": 8.0,
    "cooling_s": 22.0,
    "mold_open_s": 3.0,
    "mold_close_s": 2.5,
    "ejection_s": 2.0,
    "total_cycle_s": 42.0
  },
  "clamping_parameters": {
    "clamping_force_kn": null,
    "clamping_force_tons": 250,
    "opening_stroke_mm": 350
  },
  "ejection_parameters": {
    "stroke_mm": null,
    "speed_mm_s": null,
    "strokes_count": null
  },
  "hot_runner_temperatures": {
    "zones": {}
  },
  "material_info": {
    "type": null,
    "batch_number": null
  },
  "machine_info": {
    "model": null,
    "machine_number": null,
    "operator": null
  },
  "quality_control": {
    "part_weight_g": null,
    "runner_weight_g": null
  },
  "extraction_warnings": [],
  "raw_extracted_text": "sumaryczny tekst z ekranu"
}

Zwróć TYLKO JSON."""

    AUTO_DETECT_PROMPT = """Przeanalizuj to zdjęcie i wyciągnij parametry procesu wtrysku.

Najpierw określ typ dokumentu:
- "analog_paper": papierowa karta z ręcznie lub maszynowo wpisanymi wartościami
- "hmi_screen": zdjęcie/screenshot ekranu sterownika maszyny (Engel, Arburg, itp.)
- "printed_report": wydruk z maszyny lub systemu SCADA

Następnie odczytaj WSZYSTKIE widoczne parametry procesu.

Zwróć JSON:
{
  "detected_card_type": "analog_paper|hmi_screen|printed_report",
  "machine_brand": null,
  "confidence_scores": {
    "overall": 0.0,
    "barrel_temperatures": 0.0,
    "mold_temperatures": 0.0,
    "injection_parameters": 0.0,
    "cycle_times": 0.0,
    "clamping_parameters": 0.0
  },
  "barrel_temperatures": {
    "zone1_hopper_c": null, "zone2_c": null, "zone3_c": null,
    "zone4_c": null, "zone5_c": null, "nozzle_c": null
  },
  "mold_temperatures": {
    "fixed_side_c": null, "moving_side_c": null, "coolant_temp_c": null
  },
  "injection_parameters": {
    "injection_pressure_bar": null, "injection_speed_mm_s": null,
    "injection_time_s": null, "holding_pressure_bar": null,
    "holding_time_s": null, "vp_position_mm": null,
    "shot_size_mm": null, "cushion_mm": null,
    "screw_rpm": null, "back_pressure_bar": null
  },
  "cycle_times": {
    "injection_s": null, "packing_s": null, "cooling_s": null,
    "mold_open_s": null, "mold_close_s": null,
    "ejection_s": null, "total_cycle_s": null
  },
  "clamping_parameters": {
    "clamping_force_kn": null, "clamping_force_tons": null,
    "opening_stroke_mm": null
  },
  "ejection_parameters": {
    "stroke_mm": null, "speed_mm_s": null, "strokes_count": null
  },
  "hot_runner_temperatures": { "zones": {} },
  "material_info": { "type": null, "batch_number": null },
  "machine_info": { "model": null, "machine_number": null, "operator": null },
  "quality_control": { "part_weight_g": null, "runner_weight_g": null },
  "extraction_warnings": [],
  "raw_extracted_text": ""
}

Zwróć TYLKO JSON, bez markdown."""

    def __init__(self):
        self.anthropic = get_anthropic_service()

    async def parse(
        self,
        image_path: str,
        card_type: Optional[str] = None
    ) -> ParamsCardResult:
        """
        Extract injection molding parameters from a photo.

        Args:
            image_path: Absolute path to image (JPEG/PNG/WEBP)
            card_type: Optional hint — "analog", "hmi", or None for auto-detect

        Returns:
            ParamsCardResult with extracted parameters and confidence scores

        Raises:
            FileNotFoundError: If image doesn't exist
            ValueError: If image format unsupported or parsing fails
        """
        path = Path(image_path)
        if not path.exists():
            raise FileNotFoundError(f"Image not found: {image_path}")

        # Read and encode image
        image_data = path.read_bytes()
        mime_type = self._get_mime_type(path.suffix.lower())
        base64_image = base64.standard_b64encode(image_data).decode("utf-8")

        # Select prompt
        prompt = self._select_prompt(card_type)

        logger.info(f"Parsing params card: {path.name} (type hint: {card_type})")

        # Call Vision API
        try:
            response = await self.anthropic.vision(
                image_base64=base64_image,
                media_type=mime_type,
                prompt=prompt,
                system=self.SYSTEM_PROMPT,
                max_tokens=4096,
                temperature=0.1,
            )
            raw_text = response.content
            tokens = getattr(response, "tokens_used", 0)
        except Exception as e:
            logger.error(f"Vision API call failed: {e}")
            raise ValueError(f"Vision API extraction failed: {e}") from e

        # Parse JSON response
        return self._parse_response(raw_text, tokens)

    async def parse_from_bytes(
        self,
        image_data: bytes,
        mime_type: str,
        card_type: Optional[str] = None
    ) -> ParamsCardResult:
        """
        Extract parameters from raw image bytes (for direct upload handling).

        Args:
            image_data: Raw image bytes
            mime_type: MIME type (image/jpeg, image/png, image/webp)
            card_type: Optional type hint

        Returns:
            ParamsCardResult
        """
        base64_image = base64.standard_b64encode(image_data).decode("utf-8")
        prompt = self._select_prompt(card_type)

        logger.info(f"Parsing params card from bytes ({len(image_data)} bytes)")

        try:
            response = await self.anthropic.vision(
                image_base64=base64_image,
                media_type=mime_type,
                prompt=prompt,
                system=self.SYSTEM_PROMPT,
                max_tokens=4096,
                temperature=0.1,
            )
            raw_text = response.content
            tokens = getattr(response, "tokens_used", 0)
        except Exception as e:
            logger.error(f"Vision API call failed: {e}")
            raise ValueError(f"Vision API extraction failed: {e}") from e

        return self._parse_response(raw_text, tokens)

    def _select_prompt(self, card_type: Optional[str]) -> str:
        """Select appropriate extraction prompt."""
        if card_type == "analog":
            return self.ANALOG_CARD_PROMPT
        elif card_type == "hmi":
            return self.HMI_SCREEN_PROMPT
        else:
            return self.AUTO_DETECT_PROMPT

    def _get_mime_type(self, suffix: str) -> str:
        """Map file extension to MIME type."""
        mapping = {
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".png": "image/png",
            ".webp": "image/webp",
        }
        mime = mapping.get(suffix)
        if not mime:
            raise ValueError(f"Unsupported image format: {suffix}. Use JPEG, PNG or WEBP.")
        return mime

    def _parse_response(self, raw_text: str, tokens: int) -> ParamsCardResult:
        """Parse Vision API JSON response into ParamsCardResult."""
        # Strip markdown if model wrapped in code block
        cleaned = raw_text.strip()
        if cleaned.startswith("```"):
            lines = cleaned.split("\n")
            # Remove first and last lines (```json ... ```)
            cleaned = "\n".join(lines[1:-1]) if lines[-1].strip() == "```" else "\n".join(lines[1:])

        # Try to extract JSON from response
        try:
            data = json.loads(cleaned)
        except json.JSONDecodeError:
            # Try to find JSON block within text
            match = re.search(r'\{.*\}', cleaned, re.DOTALL)
            if match:
                try:
                    data = json.loads(match.group())
                except json.JSONDecodeError:
                    logger.error(f"Failed to parse JSON from Vision response: {cleaned[:200]}")
                    return self._empty_result_with_warning(
                        "Nie udało się sparsować odpowiedzi Vision API jako JSON",
                        tokens
                    )
            else:
                logger.error("No JSON found in Vision response")
                return self._empty_result_with_warning(
                    "Brak JSON w odpowiedzi Vision API",
                    tokens
                )

        # Strip null values — keep only keys with actual values
        barrel = self._filter_nulls(data.get("barrel_temperatures", {}))
        mold = self._filter_nulls(data.get("mold_temperatures", {}))
        injection = self._filter_nulls(data.get("injection_parameters", {}))
        cycle = self._filter_nulls(data.get("cycle_times", {}))
        clamping = self._filter_nulls(data.get("clamping_parameters", {}))
        ejection = self._filter_nulls(data.get("ejection_parameters", {}))
        hot_runner = data.get("hot_runner_temperatures", {})
        material = self._filter_nulls(data.get("material_info", {}))
        machine = self._filter_nulls(data.get("machine_info", {}))
        quality = self._filter_nulls(data.get("quality_control", {}))

        # Add machine_brand to machine_info if detected
        machine_brand = data.get("machine_brand")
        if machine_brand:
            machine["brand"] = machine_brand

        confidence = data.get("confidence_scores", {})
        warnings = data.get("extraction_warnings", [])
        raw = data.get("raw_extracted_text", "")
        detected_type = data.get("detected_card_type", "unknown")

        # Validate plausible temperature ranges and add warnings
        warnings.extend(self._validate_temperatures(barrel))
        warnings.extend(self._validate_pressures(injection))

        return ParamsCardResult(
            barrel_temperatures=barrel,
            mold_temperatures=mold,
            injection_parameters=injection,
            cycle_times=cycle,
            clamping_parameters=clamping,
            ejection_parameters=ejection,
            hot_runner_temperatures=hot_runner,
            material_info=material,
            machine_info=machine,
            quality_control=quality,
            confidence_scores=confidence,
            extraction_warnings=warnings,
            raw_extracted_text=raw,
            detected_card_type=detected_type,
            tokens_used=tokens,
        )

    def _filter_nulls(self, d: dict) -> dict:
        """Remove keys with None/null values."""
        return {k: v for k, v in d.items() if v is not None}

    def _validate_temperatures(self, barrel: dict) -> List[str]:
        """Flag implausible temperature values."""
        warnings = []
        for key, val in barrel.items():
            if isinstance(val, (int, float)):
                if val < 100 or val > 400:
                    warnings.append(
                        f"Podejrzana temperatura {key}: {val}°C "
                        f"(oczekiwany zakres 100-400°C)"
                    )
        return warnings

    def _validate_pressures(self, injection: dict) -> List[str]:
        """Flag implausible pressure values."""
        warnings = []
        pressure = injection.get("injection_pressure_bar")
        if pressure and isinstance(pressure, (int, float)):
            if pressure < 100 or pressure > 2500:
                warnings.append(
                    f"Podejrzane ciśnienie wtrysku: {pressure} bar "
                    f"(typowy zakres 100-2500 bar)"
                )
        return warnings

    def _empty_result_with_warning(self, warning: str, tokens: int) -> ParamsCardResult:
        """Return empty result with extraction failure warning."""
        return ParamsCardResult(
            extraction_warnings=[warning],
            detected_card_type="unknown",
            tokens_used=tokens,
            confidence_scores={"overall": 0.0},
        )
