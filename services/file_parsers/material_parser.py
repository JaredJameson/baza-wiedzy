"""
Material datasheet parser for extracting material properties.

Uses Vision API for PDF extraction via MaterialDatasheetParser.
"""

from pathlib import Path
from typing import Dict, Optional
import os
import logging

from argus.services.ai_learning.material_datasheet_parser import (
    MaterialDatasheetParser,
    MaterialDatasheetResult
)

logger = logging.getLogger(__name__)


class MaterialParser:
    """
    Parse material datasheet PDFs to extract properties.

    Wraps MaterialDatasheetParser for Vision API-based extraction.
    """

    def __init__(self, anthropic_api_key: Optional[str] = None):
        """
        Initialize material parser.

        Args:
            anthropic_api_key: Anthropic API key for Vision AI
                              (defaults to ANTHROPIC_API_KEY env var)
        """
        # Initialize underlying parser (uses settings.anthropic_api_key)
        self.parser = MaterialDatasheetParser()

    async def parse_material_datasheet(self, pdf_path: str) -> Dict:
        """
        Extract material properties from datasheet PDF.

        Uses Vision API via MaterialDatasheetParser.

        Args:
            pdf_path: Absolute path to material datasheet PDF

        Returns:
            {
                "polymer_family": "PP" | "PA" | "ABS" | "PC" | "PE" | ...,
                "grade": "PP GF30",
                "manufacturer": "Sabic",
                "trade_name": "Sabic PP 540K",
                "filler_type": "glass_fiber" | "mineral" | "talc" | "none",
                "filler_percentage": 30,
                "properties": {
                    "mfi": 25,  # g/10min
                    "density": 1.1,  # g/cm³
                    "melting_temp": 165,  # °C
                    "tensile_strength": 60,  # MPa
                    "flexural_modulus": 4500,  # MPa
                    "izod_impact": 4.5,  # kJ/m²
                    "hdt": 110,  # °C (Heat Deflection Temperature)
                    "shrinkage_parallel": 0.8,  # %
                    "shrinkage_perpendicular": 2.0,  # %
                },
                "processing_recommendations": {
                    "cylinder_temp_range": [220, 260],  # °C
                    "mold_temp_range": [40, 80],  # °C
                    "injection_speed": "medium",
                    "drying_required": true,
                    "drying_temp": 80,  # °C
                    "drying_time": 3,  # hours
                    "max_moisture": 0.02  # %
                },
                "applications": [],
                "color": "natural",
                "certifications": [],
                "extracted_text_confidence": 0.85
            }

        Raises:
            FileNotFoundError: If PDF doesn't exist
            ValueError: If PDF is corrupt or parsing fails
        """
        # Validate file exists
        pdf_file = Path(pdf_path)
        if not pdf_file.exists():
            raise FileNotFoundError(f"Material datasheet not found: {pdf_path}")

        logger.info(f"Parsing material datasheet: {pdf_file.name}")

        # Parse using Vision API
        result = await self.parser.parse_from_pdf(pdf_file)

        # Convert MaterialDatasheetResult to expected format
        return self._convert_result(result)

    def _convert_result(self, result: MaterialDatasheetResult) -> Dict:
        """
        Convert MaterialDatasheetResult to MaterialParser format.

        Args:
            result: Parsed datasheet result from MaterialDatasheetParser

        Returns:
            Dictionary in MaterialParser format
        """
        # Map filler type
        filler_type = "none"
        if result.filler_type:
            filler_lower = result.filler_type.lower()
            if "gf" in filler_lower or "glass" in filler_lower:
                filler_type = "glass_fiber"
            elif "cf" in filler_lower or "carbon" in filler_lower:
                filler_type = "carbon_fiber"
            elif "mineral" in filler_lower:
                filler_type = "mineral"
            elif "talc" in filler_lower:
                filler_type = "talc"

        # Build processing recommendations
        processing_recs = {}

        if result.processing.melt_temp_min_c and result.processing.melt_temp_max_c:
            processing_recs["cylinder_temp_range"] = [
                result.processing.melt_temp_min_c,
                result.processing.melt_temp_max_c
            ]

        if result.processing.mold_temp_min_c and result.processing.mold_temp_max_c:
            processing_recs["mold_temp_range"] = [
                result.processing.mold_temp_min_c,
                result.processing.mold_temp_max_c
            ]

        processing_recs["injection_speed"] = result.processing.injection_speed or "medium"

        if result.processing.drying_temp_c:
            processing_recs["drying_required"] = True
            processing_recs["drying_temp"] = result.processing.drying_temp_c
            processing_recs["drying_time"] = result.processing.drying_time_h or 4
            processing_recs["max_moisture"] = result.processing.max_moisture_percent or 0.02
        else:
            processing_recs["drying_required"] = False

        # Build properties dict
        properties = {}

        if result.mfi_g_10min:
            properties["mfi"] = result.mfi_g_10min

        if result.mechanical.density_g_cm3:
            properties["density"] = result.mechanical.density_g_cm3

        if result.thermal.melting_point_c:
            properties["melting_temp"] = result.thermal.melting_point_c

        if result.mechanical.tensile_strength_mpa:
            properties["tensile_strength"] = result.mechanical.tensile_strength_mpa

        if result.mechanical.flexural_modulus_mpa:
            properties["flexural_modulus"] = result.mechanical.flexural_modulus_mpa

        if result.thermal.hdt_a_c:
            properties["hdt"] = result.thermal.hdt_a_c

        if result.shrinkage.shrinkage_parallel_percent:
            properties["shrinkage_parallel"] = result.shrinkage.shrinkage_parallel_percent

        if result.shrinkage.shrinkage_perpendicular_percent:
            properties["shrinkage_perpendicular"] = result.shrinkage.shrinkage_perpendicular_percent

        return {
            "polymer_family": result.base_polymer,
            "grade": result.grade_name,
            "manufacturer": result.manufacturer,
            "trade_name": result.product_line,
            "filler_type": filler_type,
            "filler_percentage": result.filler_percent or 0,
            "properties": properties,
            "processing_recommendations": processing_recs,
            "applications": [],  # Not extracted by parser
            "color": "natural",  # Not extracted by parser
            "certifications": [],  # Not extracted by parser
            "extracted_text_confidence": result.confidence,
            "_tokens_used": result.tokens_used,
            "_warnings": result.warnings
        }

    def get_supported_polymers(self) -> list:
        """
        Get list of supported polymer families.

        Returns:
            List of polymer abbreviations
        """
        return [
            'PP',   # Polypropylene
            'PA',   # Polyamide (Nylon)
            'ABS',  # Acrylonitrile Butadiene Styrene
            'PC',   # Polycarbonate
            'PE',   # Polyethylene
            'POM',  # Polyoxymethylene (Acetal)
            'PBT',  # Polybutylene Terephthalate
            'PET',  # Polyethylene Terephthalate
            'PMMA', # Polymethyl Methacrylate (Acrylic)
            'PS',   # Polystyrene
            'PVC',  # Polyvinyl Chloride
            'TPU',  # Thermoplastic Polyurethane
            'TPE',  # Thermoplastic Elastomer
        ]
