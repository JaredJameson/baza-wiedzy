"""
Vision-Troubleshooting Integration Service.

Automatycznie diagnozuje wady na podstawie zdjęć:
1. Vision AI analizuje obraz
2. Rozpoznana wada przekazywana do TroubleshootingService
3. Zwraca pełną diagnozę z flow chartem i rozwiązaniami
"""

import logging
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field
from datetime import datetime

from argus.services.vision import (
    get_vision_service,
    VisionService,
    VisionAnalysisResult,
    ImageType
)
from argus.services.troubleshooting_service import (
    get_troubleshooting_service,
    TroubleshootingService,
    DiagnosedDefect,
    Solution,
    DiagnosticSession
)

logger = logging.getLogger(__name__)


# =============================================================================
# DEFECT MAPPING
# =============================================================================

# Map Vision detected defect types to Troubleshooting defect IDs
VISION_TO_DEFECT_MAP = {
    # Exact matches
    "sink_marks": "D001",
    "burn_marks": "D002",
    "burnt_streaks": "D002",
    "silver_streaks": "D003",
    "moisture_streaks": "D003",
    "color_streaks": "D004",
    "air_streaks": "D005",
    "glass_fiber_streaks": "D006",
    "gloss_differences": "D007",
    "weld_lines": "D008",
    "jetting": "D009",
    "diesel_effect": "D010",
    "record_grooves": "D011",
    "stress_whitening": "D012",
    "short_shot": "D013",
    "flash": "D014",
    "ejector_marks": "D015",
    "warpage": "D016",
    "deformation": "D016",
    "flaking": "D017",
    "cold_slugs": "D018",
    "entrapped_air": "D019",
    "voids": "D019",
    "dark_spots": "D020",
    "dull_spots": "D021",
    
    # Aliases / fuzzy matches
    "srebrne_smugi": "D003",
    "srebrne smugi": "D003",
    "wypływki": "D014",
    "niedolew": "D013",
    "zapadnięcia": "D001",
    "przypalenia": "D010",
    "linie łączenia": "D008",
    "streaks": "D003",  # Default to moisture (most common)
}


# =============================================================================
# DATA CLASSES
# =============================================================================

@dataclass
class VisionDiagnosisResult:
    """Complete result of vision-based diagnosis."""
    
    # Vision analysis
    image_type: str
    machine_brand: Optional[str]
    parameters_detected: Dict[str, Any]
    parameter_issues: List[Dict[str, Any]]
    vision_confidence: float
    
    # Defect detection
    defect_from_vision: Optional[Dict[str, Any]]
    defect_mapped_id: Optional[str]
    
    # Troubleshooting diagnosis
    session_id: Optional[str]
    diagnosed_defects: List[Dict[str, Any]]
    primary_defect: Optional[Dict[str, Any]]
    material_notes: List[Dict[str, Any]]
    
    # Flow chart
    flow_chart_state: Optional[Dict[str, Any]]
    
    # Solutions
    solutions: List[Dict[str, Any]]
    
    # Combined recommendations
    all_recommendations: List[str]
    
    # Metadata
    processing_time_ms: float
    timestamp: str


# =============================================================================
# SERVICE
# =============================================================================

class VisionTroubleshootingService:
    """
    Integrated Vision + Troubleshooting service.
    
    Provides end-to-end defect diagnosis from images.
    """
    
    def __init__(self):
        self.vision = get_vision_service()
        self.troubleshooting = get_troubleshooting_service()
    
    async def diagnose_from_image(
        self,
        image_data: bytes,
        mime_type: str,
        user_id: str,
        material_id: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None
    ) -> VisionDiagnosisResult:
        """
        Complete diagnosis workflow from image.
        
        1. Analyze image with Vision AI
        2. Map detected defect to troubleshooting database
        3. Run full diagnosis
        4. Combine all recommendations
        
        Args:
            image_data: Raw image bytes
            mime_type: Image MIME type
            user_id: User ID for session
            material_id: Optional material (enhances diagnosis)
            context: Optional additional context
        
        Returns:
            VisionDiagnosisResult with complete diagnosis
        """
        
        start_time = datetime.utcnow()
        
        logger.info(f"Starting vision diagnosis for user {user_id}")
        
        # 1. Vision Analysis
        vision_context = context or {}
        if material_id:
            vision_context["material"] = material_id
        
        vision_result = await self.vision.analyze_image(
            image_data=image_data,
            mime_type=mime_type,
            context=vision_context,
            analysis_type="auto"
        )
        
        logger.info(f"Vision analysis: type={vision_result.image_type.value}, confidence={vision_result.confidence}")
        
        # 2. Map defect to troubleshooting ID
        defect_id = None
        defect_from_vision = vision_result.defect_detected
        
        if defect_from_vision and defect_from_vision.get("type"):
            defect_type = defect_from_vision["type"].lower().replace(" ", "_")
            defect_id = VISION_TO_DEFECT_MAP.get(defect_type)
            
            if defect_id:
                logger.info(f"Mapped vision defect '{defect_type}' to {defect_id}")
            else:
                logger.warning(f"No mapping for vision defect: {defect_type}")
        
        # 3. Build description for troubleshooting
        description_parts = []
        
        if defect_from_vision:
            defect_type = defect_from_vision.get("type", "nieznana wada")
            location = defect_from_vision.get("location", "")
            description_parts.append(f"Wada: {defect_type}")
            if location:
                description_parts.append(f"Lokalizacja: {location}")
        
        # Add parameter issues to description
        for issue in vision_result.parameter_issues:
            description_parts.append(f"Problem z {issue.get('parameter')}: {issue.get('message')}")
        
        # Add vision recommendations
        for rec in vision_result.recommendations[:2]:
            description_parts.append(rec)
        
        description = ". ".join(description_parts) if description_parts else "Analiza obrazu"
        
        # 4. Run Troubleshooting if defect found
        session_id = None
        diagnosed_defects = []
        primary_defect = None
        material_notes = []
        flow_chart_state = None
        solutions = []
        
        if defect_id or description_parts:
            # Create image analysis dict for troubleshooting
            image_analysis = {
                "defect_detected": defect_from_vision.get("type") if defect_from_vision else None,
                "confidence": vision_result.confidence,
                "location": defect_from_vision.get("location") if defect_from_vision else None,
                "parameter_issues": vision_result.parameter_issues
            }
            
            # Run diagnosis
            diagnosis_result = self.troubleshooting.run_diagnosis(
                user_id=user_id,
                defect_description=description,
                material_id=material_id,
                image_analysis=image_analysis
            )
            
            session_id = diagnosis_result.get("session_id")
            diagnosed_defects = diagnosis_result.get("diagnosed_defects", [])
            primary_defect = diagnosis_result.get("primary_defect")
            material_notes = diagnosis_result.get("material_notes", [])
            flow_chart_state = diagnosis_result.get("flow_chart_state")
            solutions = diagnosis_result.get("solutions", [])
        
        # 5. Combine all recommendations
        all_recommendations = []
        
        # Priority 1: Material notes (critical for hygroscopic)
        for note in material_notes:
            if "90%" in note.get("rule", "") or "OBOWIĄZKOWE" in note.get("rule", ""):
                all_recommendations.insert(0, f"⚠️ {note['rule']}")
            else:
                all_recommendations.append(note["rule"])
        
        # Priority 2: Vision recommendations
        all_recommendations.extend(vision_result.recommendations)
        
        # Priority 3: Solution actions (top 3)
        for sol in solutions[:3]:
            action = sol.get("action_pl") or sol.get("action", "")
            if action and action not in all_recommendations:
                all_recommendations.append(action)
        
        # Priority 4: Parameter fixes
        for issue in vision_result.parameter_issues:
            action = issue.get("action", "")
            if action and action not in all_recommendations:
                all_recommendations.append(action)
        
        # Remove duplicates while preserving order
        seen = set()
        unique_recommendations = []
        for rec in all_recommendations:
            if rec not in seen:
                seen.add(rec)
                unique_recommendations.append(rec)
        
        # Calculate processing time
        processing_time = (datetime.utcnow() - start_time).total_seconds() * 1000
        
        return VisionDiagnosisResult(
            # Vision
            image_type=vision_result.image_type.value,
            machine_brand=vision_result.machine_brand,
            parameters_detected=vision_result.parameters_detected,
            parameter_issues=vision_result.parameter_issues,
            vision_confidence=vision_result.confidence,
            
            # Defect mapping
            defect_from_vision=defect_from_vision,
            defect_mapped_id=defect_id,
            
            # Troubleshooting
            session_id=session_id,
            diagnosed_defects=diagnosed_defects,
            primary_defect=primary_defect,
            material_notes=material_notes,
            
            # Flow chart
            flow_chart_state=flow_chart_state,
            
            # Solutions
            solutions=solutions,
            
            # Combined
            all_recommendations=unique_recommendations[:10],
            
            # Metadata
            processing_time_ms=processing_time,
            timestamp=datetime.utcnow().isoformat()
        )
    
    async def analyze_machine_screen(
        self,
        image_data: bytes,
        mime_type: str,
        material_id: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Analyze machine screen and compare with recommendations.
        
        Returns detected parameters and any issues.
        """
        
        # Build context with material info
        vision_context = context or {}
        if material_id:
            vision_context["material"] = material_id
            
            # Get material recommendations
            try:
                from argus.calculations.process_parameters import MATERIAL_PROCESS_PARAMS
                
                mat_key = material_id.upper().replace("-", "_")
                if mat_key in MATERIAL_PROCESS_PARAMS:
                    params = MATERIAL_PROCESS_PARAMS[mat_key]
                    vision_context["recommended_melt_temp"] = params.get("melt_temp_optimal_c")
                    vision_context["recommended_mold_temp"] = params.get("mold_temp_optimal_c")
            except ImportError:
                pass
        
        # Analyze
        result = await self.vision.analyze_image(
            image_data=image_data,
            mime_type=mime_type,
            context=vision_context,
            analysis_type="machine_screen"
        )
        
        return {
            "image_type": result.image_type.value,
            "machine_brand": result.machine_brand,
            "parameters": result.parameters_detected,
            "issues": result.parameter_issues,
            "recommendations": result.recommendations,
            "confidence": result.confidence
        }
    
    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get troubleshooting session."""
        session = self.troubleshooting.get_session(session_id)
        if session:
            return self.troubleshooting._build_response(session)
        return None
    
    def navigate_flow_chart(
        self,
        session_id: str,
        answer: bool
    ) -> Optional[Dict[str, Any]]:
        """Navigate flow chart for a session."""
        session = self.troubleshooting.get_session(session_id)
        if not session:
            return None
        
        state = self.troubleshooting.navigate_flow_chart(session, answer)
        
        return {
            "flow_chart_id": state.flow_chart_id,
            "current_step_id": state.current_step_id,
            "current_question": state.current_question,
            "completed_steps": state.completed_steps,
            "is_complete": state.is_complete,
            "final_recommendation": state.final_recommendation
        }


# =============================================================================
# SINGLETON
# =============================================================================

_service: Optional[VisionTroubleshootingService] = None


def get_vision_troubleshooting_service() -> VisionTroubleshootingService:
    """Get singleton VisionTroubleshootingService instance."""
    global _service
    if _service is None:
        _service = VisionTroubleshootingService()
    return _service
