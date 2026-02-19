"""
Vision AI Service.

Processes images and analyzes them with Claude Vision.
"""

import base64
import io
import json
import logging
from typing import Dict, Any, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum

from PIL import Image

from argus.services.anthropic import get_anthropic_service
from argus.config import settings

logger = logging.getLogger(__name__)


class ImageType(Enum):
    """Types of images for analysis."""
    MACHINE_SCREEN = "machine_screen"
    DEFECT_PHOTO = "defect_photo"
    MATERIAL_DATASHEET = "material_datasheet"
    TECHNICAL_DRAWING = "technical_drawing"
    MOLD_PHOTO = "mold_photo"
    OTHER = "other"


@dataclass
class DetectedParameter:
    """A parameter detected from image."""
    name: str
    value: float
    unit: str
    confidence: float


@dataclass
class ParameterIssue:
    """Issue with detected parameter."""
    parameter: str
    current_value: float
    recommended_range: str
    severity: str  # critical, high, medium, low
    message: str
    action: str


@dataclass
class VisionAnalysisResult:
    """Complete result of vision analysis."""
    image_type: ImageType
    machine_brand: Optional[str] = None
    parameters_detected: Dict[str, Any] = field(default_factory=dict)
    parameter_issues: list = field(default_factory=list)
    defect_detected: Optional[Dict[str, Any]] = None
    recommendations: list = field(default_factory=list)
    confidence: float = 0.0
    raw_response: str = ""


class VisionService:
    """
    Service for processing images with Claude Vision API.
    
    Supports:
    - Machine screen analysis (parameter extraction)
    - Defect photo analysis
    - Material datasheet OCR
    - Technical drawing analysis
    """
    
    MAX_IMAGE_SIZE = 4 * 1024 * 1024  # 4MB Claude limit
    SUPPORTED_FORMATS = {"image/jpeg", "image/png", "image/gif", "image/webp"}
    
    # Known machine brands
    MACHINE_BRANDS = [
        "ENGEL", "ARBURG", "KRAUSSMAFFEI", "HAITIAN", 
        "SUMITOMO", "DEMAG", "NISSEI", "FANUC", "TOSHIBA",
        "HUSKY", "MILACRON", "NEGRI BOSSI", "WITTMANN BATTENFELD"
    ]
    
    def __init__(self):
        self.anthropic = get_anthropic_service()
    
    def preprocess_image(
        self,
        image_data: bytes,
        mime_type: str
    ) -> Tuple[bytes, str]:
        """
        Preprocess image for Claude Vision.
        
        - Converts unsupported formats to JPEG
        - Resizes if larger than 4MB
        - Optimizes quality
        
        Args:
            image_data: Raw image bytes
            mime_type: Original MIME type
        
        Returns:
            Tuple of (processed_bytes, mime_type)
        """
        
        # Check if format supported
        if mime_type not in self.SUPPORTED_FORMATS:
            logger.info(f"Converting {mime_type} to JPEG")
            img = Image.open(io.BytesIO(image_data))
            buffer = io.BytesIO()
            img.convert("RGB").save(buffer, format="JPEG", quality=85)
            image_data = buffer.getvalue()
            mime_type = "image/jpeg"
        
        # Check size and resize if needed
        if len(image_data) > self.MAX_IMAGE_SIZE:
            logger.info(f"Resizing image from {len(image_data)} bytes")
            
            img = Image.open(io.BytesIO(image_data))
            
            # Calculate resize ratio
            ratio = (self.MAX_IMAGE_SIZE / len(image_data)) ** 0.5 * 0.9
            new_size = (int(img.width * ratio), int(img.height * ratio))
            
            img = img.resize(new_size, Image.Resampling.LANCZOS)
            
            buffer = io.BytesIO()
            if mime_type == "image/png":
                img.save(buffer, format="PNG", optimize=True)
            else:
                img.convert("RGB").save(buffer, format="JPEG", quality=75)
            
            image_data = buffer.getvalue()
            logger.info(f"Resized to {len(image_data)} bytes")
        
        return image_data, mime_type
    
    async def analyze_image(
        self,
        image_data: bytes,
        mime_type: str,
        context: Optional[Dict[str, Any]] = None,
        analysis_type: str = "auto"
    ) -> VisionAnalysisResult:
        """
        Analyze image using Claude Vision.
        
        Args:
            image_data: Raw image bytes
            mime_type: Image MIME type
            context: Optional context (material, mold data)
            analysis_type: Type of analysis (auto, machine_screen, defect, etc.)
        
        Returns:
            VisionAnalysisResult with extracted data
        """
        
        # Preprocess image
        image_data, mime_type = self.preprocess_image(image_data, mime_type)
        
        # Encode to base64
        base64_image = base64.standard_b64encode(image_data).decode("utf-8")
        
        # Build prompt
        prompt = self._build_analysis_prompt(context, analysis_type)
        system_prompt = self._get_system_prompt()
        
        # Call Claude Vision
        response = await self.anthropic.vision(
            image_base64=base64_image,
            media_type=mime_type,
            prompt=prompt,
            system=system_prompt,
            max_tokens=4096,
            temperature=0.2
        )
        
        # Parse response
        return self._parse_response(response.content, context)
    
    def _build_analysis_prompt(
        self,
        context: Optional[Dict[str, Any]],
        analysis_type: str
    ) -> str:
        """Build the analysis prompt with context."""
        
        base_prompt = """Przeanalizuj szczegółowo to zdjęcie z produkcji wtryskowej.

ZADANIA:
1. Określ typ obrazu (ekran maszyny, wada wypraski, karta materiałowa, rysunek techniczny)
2. Jeśli to ekran maszyny - odczytaj WSZYSTKIE widoczne parametry procesu
3. Jeśli to wada - zidentyfikuj typ wady i lokalizację
4. Porównaj odczytane wartości z rekomendowanymi (jeśli podane w kontekście)
5. Zaproponuj konkretne korekty parametrów

"""
        
        # Add context if available
        if context:
            base_prompt += f"""
KONTEKST PROJEKTU:
- Materiał: {context.get('material', 'nieznany')}
- Grubość ścianki: {context.get('wall_thickness', 'nieznana')} mm
- Liczba gniazd: {context.get('num_cavities', 'nieznana')}
- Waga wypraski: {context.get('part_weight', 'nieznana')} g

"""
            
            if context.get('recommended_melt_temp'):
                base_prompt += f"""REKOMENDOWANE PARAMETRY DLA TEGO MATERIAŁU:
- Temp. stopu: {context.get('recommended_melt_temp')}°C
- Temp. formy: {context.get('recommended_mold_temp')}°C
- Czas chłodzenia (obliczony): {context.get('calculated_cooling_time', 'N/A')} s

"""
            
            if context.get('known_issues'):
                base_prompt += f"""ZGŁOSZONE PROBLEMY:
{context.get('known_issues')}

"""
        
        base_prompt += """
ODPOWIEDZ W FORMACIE JSON:
{
    "image_type": "machine_screen|defect_photo|material_datasheet|technical_drawing|other",
    "machine_brand": "ENGEL|ARBURG|KRAUSSMAFFEI|...|unknown|null",
    "parameters_detected": {
        "melt_temp": <number or null>,
        "mold_temp": <number or null>,
        "mold_temp_cavity": <number or null>,
        "mold_temp_core": <number or null>,
        "injection_pressure": <number or null>,
        "holding_pressure": <number or null>,
        "injection_speed": <number or null>,
        "injection_time": <number or null>,
        "holding_time": <number or null>,
        "cooling_time": <number or null>,
        "cycle_time": <number or null>,
        "shot_size": <number or null>,
        "cushion": <number or null>,
        "screw_rpm": <number or null>,
        "back_pressure": <number or null>
    },
    "parameter_issues": [
        {
            "parameter": "nazwa_parametru",
            "current": <wartość>,
            "recommended": "zakres np. 80-100",
            "severity": "critical|high|medium|low",
            "message": "Opis problemu",
            "action": "Konkretna akcja do podjęcia"
        }
    ],
    "defect_detected": {
        "type": "sink_marks|flash|short_shot|weld_lines|burn_marks|streaks|jetting|warpage|none",
        "location": "opis lokalizacji",
        "severity": "low|medium|high"
    },
    "recommendations": [
        "Konkretna rekomendacja 1",
        "Konkretna rekomendacja 2"
    ],
    "confidence": 0.0-1.0
}

WAŻNE:
- Podawaj KONKRETNE wartości liczbowe (nie "zwiększ trochę")
- Dla parametrów niewidocznych użyj null
- Priorytetyzuj recommendations od najważniejszej
- confidence = pewność odczytu (0.5 = niepewny, 0.9+ = pewny)
"""
        
        return base_prompt
    
    def _get_system_prompt(self) -> str:
        """Get system prompt for vision analysis."""
        
        return """Jesteś ARGUS Vision - ekspertem od analizy obrazów z produkcji wtryskowej.

TWOJA WIEDZA:
1. EKRANY MASZYN:
   - Rozpoznajesz interfejsy: ENGEL (CC300, CC200), Arburg (SELOGICA, GESTICA), 
     KraussMaffei (MC6), Haitian, Sumitomo, Nissei
   - Wiesz gdzie szukać parametrów na każdym interfejsie
   - Rozumiesz jednostki (°C, bar, mm, s, mm/s)

2. WADY WYPRASEK (21 typów):
   - Zapadnięcia (sink marks) - przy żebrach, grubościach
   - Wypływki (flash) - na podziale formy
   - Niedolewy (short shot) - niekompletne wypełnienie
   - Linie łączenia (weld lines) - gdzie spotykają się fronty
   - Smugi (streaks) - srebrne, brązowe, szklane
   - Przypalenia (burn marks, diesel effect)
   - Jetting, warpage, deformacje

3. MATERIAŁY:
   - PA66-GF30: temp formy 80-100°C, temp stopu 270-290°C
   - PP: temp formy 20-60°C, temp stopu 200-250°C
   - ABS: temp formy 50-80°C, temp stopu 220-260°C
   - PC: temp formy 80-120°C, temp stopu 280-320°C

ZASADY:
- Bądź PRECYZYJNY - podawaj konkretne liczby
- Bądź PEWNY - jeśli widzisz wartość, podaj ją
- Bądź PRAKTYCZNY - rekomendacje muszą być wykonalne
- Odpowiadaj TYLKO w formacie JSON"""
    
    def _parse_response(
        self,
        response_text: str,
        context: Optional[Dict[str, Any]]
    ) -> VisionAnalysisResult:
        """Parse Claude response into structured result."""
        
        # Try to extract JSON from response
        try:
            # Find JSON in response
            json_start = response_text.find("{")
            json_end = response_text.rfind("}") + 1
            
            if json_start >= 0 and json_end > json_start:
                json_str = response_text[json_start:json_end]
                data = json.loads(json_str)
            else:
                logger.warning("No JSON found in response")
                data = {}
                
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON: {e}")
            data = {}
        
        # Build result
        image_type_str = data.get("image_type", "other")
        try:
            image_type = ImageType(image_type_str)
        except ValueError:
            image_type = ImageType.OTHER
        
        return VisionAnalysisResult(
            image_type=image_type,
            machine_brand=data.get("machine_brand"),
            parameters_detected=data.get("parameters_detected", {}),
            parameter_issues=data.get("parameter_issues", []),
            defect_detected=data.get("defect_detected"),
            recommendations=data.get("recommendations", []),
            confidence=data.get("confidence", 0.5),
            raw_response=response_text
        )
    
    async def compare_with_recommendations(
        self,
        detected_params: Dict[str, Any],
        material: str,
        wall_thickness: Optional[float] = None
    ) -> list:
        """
        Compare detected parameters with material recommendations.
        
        Args:
            detected_params: Parameters extracted from image
            material: Material grade
            wall_thickness: Wall thickness for cooling calculation
        
        Returns:
            List of ParameterIssue objects
        """
        
        # Import here to avoid circular imports
        from argus.calculations.material_database import MATERIAL_DATABASE
        
        issues = []
        
        # Get material data
        mat_key = material.upper().replace("-", "_").replace(" ", "_")
        mat_data = MATERIAL_DATABASE.get(mat_key)
        
        if not mat_data:
            return issues
        
        processing = mat_data.get("processing", {})
        
        # Check melt temperature
        melt_temp = detected_params.get("melt_temp")
        if melt_temp is not None:
            melt_range = processing.get("melt_temp", {})
            min_temp = melt_range.get("min", 0)
            max_temp = melt_range.get("max", 999)
            
            if melt_temp < min_temp:
                issues.append(ParameterIssue(
                    parameter="melt_temp",
                    current_value=melt_temp,
                    recommended_range=f"{min_temp}-{max_temp}",
                    severity="high",
                    message=f"Temperatura stopu {melt_temp}°C poniżej minimum {min_temp}°C",
                    action=f"Zwiększ temperaturę stopu do min. {min_temp}°C"
                ))
            elif melt_temp > max_temp:
                issues.append(ParameterIssue(
                    parameter="melt_temp",
                    current_value=melt_temp,
                    recommended_range=f"{min_temp}-{max_temp}",
                    severity="high",
                    message=f"Temperatura stopu {melt_temp}°C powyżej maksimum {max_temp}°C",
                    action=f"Zmniejsz temperaturę stopu do max. {max_temp}°C"
                ))
        
        # Check mold temperature
        mold_temp = detected_params.get("mold_temp")
        if mold_temp is not None:
            mold_range = processing.get("mold_temp", {})
            min_temp = mold_range.get("min", 0)
            max_temp = mold_range.get("max", 200)
            
            if mold_temp < min_temp:
                issues.append(ParameterIssue(
                    parameter="mold_temp",
                    current_value=mold_temp,
                    recommended_range=f"{min_temp}-{max_temp}",
                    severity="high",
                    message=f"Temperatura formy {mold_temp}°C za niska dla {material}",
                    action=f"Zwiększ temperaturę formy do {min_temp}-{max_temp}°C"
                ))
        
        # Check cooling time if wall thickness provided
        if wall_thickness and detected_params.get("cooling_time"):
            try:
                from argus.calculations.cooling_calculations import calculate_cooling_time
                
                calc_result = calculate_cooling_time(
                    wall_thickness=wall_thickness,
                    material=material
                )
                
                current_cooling = detected_params["cooling_time"]
                recommended_cooling = calc_result.cooling_time
                
                if current_cooling < recommended_cooling * 0.8:
                    issues.append(ParameterIssue(
                        parameter="cooling_time",
                        current_value=current_cooling,
                        recommended_range=f"min. {recommended_cooling:.1f}",
                        severity="high",
                        message=f"Czas chłodzenia {current_cooling}s za krótki (obliczony: {recommended_cooling:.1f}s)",
                        action=f"Wydłuż czas chłodzenia do min. {recommended_cooling:.1f}s"
                    ))
            except Exception as e:
                logger.warning(f"Could not calculate cooling time: {e}")
        
        return issues


# Singleton instance
_vision_service: Optional[VisionService] = None


def get_vision_service() -> VisionService:
    """Get or create Vision service instance."""
    global _vision_service
    
    if _vision_service is None:
        _vision_service = VisionService()
    
    return _vision_service
