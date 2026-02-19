"""
Troubleshooting Tools.

LangChain tools for defect diagnosis and troubleshooting.
Uses unified TroubleshootingService.
"""

from typing import Dict, Any, List, Optional
from langchain_core.tools import tool

from argus.services.troubleshooting_service import (
    get_troubleshooting_service,
    DEFECTS_DATABASE,
    DRYING_PARAMETERS,
    MATERIAL_RULES
)


# =============================================================================
# TOOLS
# =============================================================================

@tool
def diagnose_defect(
    description: str,
    material_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Diagnose defect based on description and optional material.
    
    Args:
        description: Description of the defect/symptoms in Polish or English
        material_id: Optional material ID (e.g., PA66_GF30, ABS, PC)
    
    Returns:
        Diagnosed defects with confidence scores and solutions.
    """
    
    service = get_troubleshooting_service()
    
    defects = service.diagnose(
        description=description,
        material_id=material_id,
        top_k=3
    )
    
    if not defects:
        return {
            "status": "no_match",
            "message": "Nie udało się zidentyfikować wady",
            "suggestion": "Opisz dokładniej objawy lub użyj listy wad"
        }
    
    primary = defects[0]
    
    result = {
        "status": "diagnosed",
        "primary_defect": {
            "id": primary.defect_id,
            "name_pl": primary.name_pl,
            "name_en": primary.name_en,
            "confidence": primary.confidence,
            "confidence_level": primary.confidence_level.value,
            "category": primary.category,
            "severity": primary.severity,
            "physical_cause": primary.physical_cause,
            "symptoms_matched": primary.symptoms_matched,
            "flow_chart_id": primary.flow_chart_id
        },
        "alternative_defects": [
            {
                "id": d.defect_id,
                "name_pl": d.name_pl,
                "confidence": d.confidence
            }
            for d in defects[1:]
        ],
        "solutions": []
    }
    
    # Get solutions
    solutions = service.get_solutions(primary.defect_id, material_id)
    for sol in solutions[:5]:
        result["solutions"].append({
            "action": sol.action_pl,
            "priority": sol.priority.value,
            "area": sol.area,
            "estimated_time": sol.estimated_time
        })
    
    # Add material notes
    if material_id:
        result["material_notes"] = []
        for rule_type, rule_data in MATERIAL_RULES.items():
            if service._material_matches_rule(material_id, rule_type):
                result["material_notes"].append({
                    "type": rule_type,
                    "rule": rule_data["rule"]
                })
        
        # Drying info
        mat_key = material_id.upper().replace("-", "_")
        if mat_key in DRYING_PARAMETERS:
            drying = DRYING_PARAMETERS[mat_key]
            result["drying_parameters"] = {
                "temp_c": drying["temp_c"],
                "time_h": drying["time_h"],
                "max_moisture_pct": drying["max_moisture_pct"]
            }
    
    # Critical warnings
    if primary.defect_id == "D003" and material_id:
        if service._material_matches_rule(material_id, "hygroscopic"):
            result["critical_warning"] = (
                "⚠️ KRYTYCZNE: Materiał higroskopijny! "
                "90% smug srebrnych = WILGOĆ. "
                "SPRAWDŹ SUSZENIE NAJPIERW!"
            )
    
    return result


@tool
def get_defect_info(defect_id: str) -> Dict[str, Any]:
    """
    Get detailed information about a specific defect.
    
    Args:
        defect_id: Defect ID (D001-D021) or name (sink_marks, flash, etc.)
    
    Returns:
        Complete defect information with causes and solutions.
    """
    
    # Normalize ID
    defect_id_upper = defect_id.upper()
    
    # Direct lookup
    if defect_id_upper in DEFECTS_DATABASE:
        defect = DEFECTS_DATABASE[defect_id_upper]
    else:
        # Try name lookup
        name_to_id = {
            "SINK_MARKS": "D001", "ZAPADNIECIA": "D001",
            "BURNT_STREAKS": "D002", "PRZYPALENIA": "D002",
            "MOISTURE_STREAKS": "D003", "SMUGI_WILGOCI": "D003", "SILVER_STREAKS": "D003",
            "COLOUR_STREAKS": "D004", "SMUGI_KOLORU": "D004",
            "AIR_STREAKS": "D005", "SMUGI_POWIETRZA": "D005",
            "GLASS_FIBRE_STREAKS": "D006", "SMUGI_GF": "D006",
            "GLOSS_DIFFERENCES": "D007", "ROZNICE_POLYSKU": "D007",
            "WELD_LINES": "D008", "LINIE_LACZENIA": "D008",
            "JETTING": "D009",
            "DIESEL_EFFECT": "D010", "DIESEL": "D010",
            "RECORD_GROOVES": "D011", "EFEKT_PLYTY": "D011",
            "STRESS_WHITENING": "D012", "BIELENIE": "D012",
            "SHORT_SHOTS": "D013", "NIEDOLEWY": "D013",
            "FLASH": "D014", "WYPLYWKI": "D014",
            "EJECTOR_MARKS": "D015", "SLADY_WYPYCHACZY": "D015",
            "DEFORMATION": "D016", "WARPAGE": "D016", "DEFORMACJE": "D016",
            "FLAKING": "D017", "LUSZCZENIE": "D017",
            "COLD_SLUGS": "D018", "ZIMNE_ZATORY": "D018",
            "ENTRAPPED_AIR": "D019", "PECHERZE": "D019", "VOIDS": "D019",
            "DARK_SPOTS": "D020", "CIEMNE_PLAMY": "D020",
            "DULL_SPOTS": "D021", "MATOWE_PLAMY": "D021"
        }
        
        mapped_id = name_to_id.get(defect_id.upper().replace(" ", "_").replace("-", "_"))
        if mapped_id:
            defect = DEFECTS_DATABASE[mapped_id]
        else:
            return {
                "error": f"Defect '{defect_id}' not found",
                "available": list(DEFECTS_DATABASE.keys())
            }
    
    return {
        "id": defect["id"],
        "name_en": defect["name_en"],
        "name_pl": defect["name_pl"],
        "category": defect["category"],
        "severity": defect["severity"],
        "physical_cause": defect["physical_cause"],
        "symptoms": defect["symptoms"],
        "common_causes": defect["common_causes"],
        "quick_fix": defect.get("quick_fix"),
        "flow_chart_id": defect["flow_chart_id"],
        "material_rule": defect.get("material_rule"),
        "urgent": defect.get("urgent", False)
    }


@tool
def list_defects(
    category: Optional[str] = None,
    severity: Optional[str] = None
) -> List[Dict[str, str]]:
    """
    Get list of all known defect types.
    
    Args:
        category: Filter by category (surface, streaks, structural, filling, etc.)
        severity: Filter by severity (critical, high, medium, low)
    
    Returns:
        List of defects with basic info.
    """
    
    result = []
    
    for defect_id, defect in DEFECTS_DATABASE.items():
        if category and defect["category"] != category:
            continue
        if severity and defect["severity"] != severity:
            continue
        
        result.append({
            "id": defect_id,
            "name_pl": defect["name_pl"],
            "name_en": defect["name_en"],
            "category": defect["category"],
            "severity": defect["severity"],
            "quick_fix": defect.get("quick_fix", "")
        })
    
    return result


@tool
def start_troubleshooting_session(
    user_id: str,
    defect_description: str,
    material_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Start a new troubleshooting session with flow chart navigation.
    
    Args:
        user_id: User identifier
        defect_description: Description of the problem
        material_id: Optional material ID
    
    Returns:
        Session info with first flow chart question.
    """
    
    service = get_troubleshooting_service()
    
    result = service.run_diagnosis(
        user_id=user_id,
        defect_description=defect_description,
        material_id=material_id
    )
    
    return result


@tool
def navigate_flow_chart(
    session_id: str,
    answer: bool
) -> Dict[str, Any]:
    """
    Navigate flow chart by answering current question.
    
    Args:
        session_id: Session ID from start_troubleshooting_session
        answer: True for YES, False for NO
    
    Returns:
        Next question or final recommendation.
    """
    
    service = get_troubleshooting_service()
    
    session = service.get_session(session_id)
    if not session:
        return {"error": "Session not found or expired"}
    
    if not session.flow_chart_state:
        return {"error": "No active flow chart in session"}
    
    state = service.navigate_flow_chart(session, answer)
    
    return {
        "session_id": session_id,
        "current_step": state.current_step_id,
        "current_question": state.current_question,
        "is_complete": state.is_complete,
        "final_recommendation": state.final_recommendation,
        "completed_steps": len(state.completed_steps)
    }


@tool
def get_drying_parameters(material_id: str) -> Dict[str, Any]:
    """
    Get drying parameters for hygroscopic materials.
    
    Args:
        material_id: Material ID (PA6, PA66, PC, ABS, etc.)
    
    Returns:
        Drying temperature, time, and max moisture content.
    """
    
    mat_key = material_id.upper().replace("-", "_")
    
    if mat_key in DRYING_PARAMETERS:
        params = DRYING_PARAMETERS[mat_key]
        return {
            "material": mat_key,
            "temp_c": params["temp_c"],
            "time_h": params["time_h"],
            "max_moisture_pct": params["max_moisture_pct"],
            "note": "Materiał higroskopijny - WYMAGA suszenia!"
        }
    
    # Check if in hygroscopic list
    for rule_type, rule_data in MATERIAL_RULES.items():
        if rule_type == "hygroscopic":
            for mat in rule_data["materials"]:
                if mat in mat_key or mat_key in mat:
                    return {
                        "material": mat_key,
                        "note": "Materiał higroskopijny - sprawdź kartę materiałową producenta",
                        "typical_temp_c": "80-120",
                        "typical_time_h": "2-4"
                    }
    
    return {
        "material": mat_key,
        "note": "Materiał nie wymaga suszenia (nie-higroskopijny)"
    }


@tool
def check_material_rules(material_id: str) -> Dict[str, Any]:
    """
    Check special processing rules for a material.
    
    Args:
        material_id: Material ID
    
    Returns:
        Applicable rules and warnings.
    """
    
    service = get_troubleshooting_service()
    
    result = {
        "material": material_id,
        "rules": []
    }
    
    for rule_type, rule_data in MATERIAL_RULES.items():
        if service._material_matches_rule(material_id, rule_type):
            result["rules"].append({
                "type": rule_type,
                "rule": rule_data["rule"],
                "check_first": rule_data.get("check_first", [])
            })
    
    if not result["rules"]:
        result["note"] = "Brak specjalnych zasad dla tego materiału"
    
    return result


@tool
def get_quick_solutions(defect_id: str, material_id: Optional[str] = None) -> List[Dict[str, Any]]:
    """
    Get quick prioritized solutions for a defect.
    
    Args:
        defect_id: Defect ID (D001-D021)
        material_id: Optional material for material-specific solutions
    
    Returns:
        List of prioritized solutions.
    """
    
    service = get_troubleshooting_service()
    
    solutions = service.get_solutions(defect_id, material_id)
    
    return [
        {
            "action": sol.action_pl,
            "priority": sol.priority.value,
            "area": sol.area,
            "effectiveness": sol.effectiveness,
            "estimated_time": sol.estimated_time,
            "notes": sol.notes
        }
        for sol in solutions
    ]


# =============================================================================
# EXPORT
# =============================================================================

# =============================================================================
# INTERACTIVE FLOWCHART NAVIGATION TOOLS
# =============================================================================

@tool
async def start_flowchart_navigation(
    defect_id: str,
    flowchart_id: str,
    user_id: str,
    company_id: str = "default"
) -> Dict[str, Any]:
    """
    Start interactive flowchart navigation for systematic troubleshooting.

    Use this when user wants step-by-step guidance through flowchart.

    Args:
        defect_id: Defect ID (D001-D021)
        flowchart_id: Flowchart ID (FC01-FC22)
        user_id: User ID
        company_id: Company ID

    Returns:
        {
            "session_id": "uuid",
            "current_node": "Q1",
            "question": "Where does the defect occur?",
            "options": [{"value": "A", "label": "..."}, ...],
            "progress": "1/8",
            "flowchart_id": "FC14"
        }
    """
    from argus.agents.tools.flowchart_session import create_flowchart_session
    from argus.calculations.defect_decision_trees import (
        DEFECTS_DATABASE,
        DEFECT_TO_FLOWCHART
    )

    # Validate defect/flowchart
    if defect_id not in DEFECTS_DATABASE:
        return {
            "error": f"Unknown defect: {defect_id}",
            "available_defects": list(DEFECTS_DATABASE.keys())
        }

    # Create session
    session = await create_flowchart_session(
        defect_id=defect_id,
        flowchart_id=flowchart_id,
        user_id=user_id,
        company_id=company_id,
        initial_node="Q1"
    )
    
    # Get first question from flowchart
    # TODO: Load from actual flowchart structure
    # For now, return generic first question
    defect_data = DEFECTS_DATABASE[defect_id]
    
    return {
        "session_id": session.session_id,
        "defect_id": defect_id,
        "defect_name_pl": defect_data["name_pl"],
        "defect_name_en": defect_data["name_en"],
        "flowchart_id": flowchart_id,
        "current_node": "Q1",
        "question": "Gdzie występuje wada?",
        "options": [
            {"value": "A", "label": "Na końcu drogi przepływu (najdalej od wlewu)"},
            {"value": "B", "label": "Przy grubych ściankach/bossach"},
            {"value": "C", "label": "Wszędzie równomiernie"},
            {"value": "D", "label": "W cienkich ściankach"}
        ],
        "progress": "1/8",
        "is_solution": False,
        "message": f"Rozpoczynam nawigację przez flowchart {flowchart_id} dla wady: {defect_data['name_pl']}"
    }


@tool
async def answer_flowchart_question(
    session_id: str,
    node_id: str,
    answer: str
) -> Dict[str, Any]:
    """
    Answer current flowchart question and get next question.

    Args:
        session_id: Session ID from start_flowchart_navigation()
        node_id: Current node ID
        answer: User's answer (e.g., "A", "B", "yes", "no")

    Returns:
        {
            "next_node": "Q2",
            "question": "What is the injection pressure?",
            "options": [...],
            "progress": "2/8",
            "is_solution": False,
            "solution": None  # or solution dict if reached end
        }
    """
    from argus.agents.tools.flowchart_session import (
        get_flowchart_session,
        update_flowchart_session
    )

    session = await get_flowchart_session(session_id)

    if not session:
        return {
            "error": f"Session {session_id} not found",
            "message": "Sesja wygasła. Rozpocznij nową nawigację."
        }

    # TODO: Get actual next node from flowchart structure based on answer
    # For now, mock progression
    current_num = int(node_id[1:]) if node_id.startswith("Q") else 1
    next_num = current_num + 1
    next_node = f"Q{next_num}"

    # Update session
    await update_flowchart_session(
        session_id=session_id,
        node_id=node_id,
        question=f"Question {current_num}",
        answer=answer,
        next_node=next_node
    )
    
    # Check if reached solution (mock: after 5 questions)
    if next_num > 5:
        return {
            "is_solution": True,
            "solution": {
                "action": "Zwiększ ciśnienie wtrysku o 10-15%",
                "reasoning": "Na podstawie Twoich odpowiedzi, problem wynika z niewystarczającego ciśnienia",
                "priority": "HIGH",
                "area": "injection",
                "estimated_time": "5-10 min",
                "path_taken": [step["answer"] for step in session.path_taken]
            },
            "progress": f"{len(session.path_taken)}/5",
            "message": "Dotarliśmy do rozwiązania!"
        }
    
    # Return next question
    return {
        "session_id": session_id,
        "next_node": next_node,
        "question": f"Pytanie {next_num}: Jak wysokie jest ciśnienie wtrysku?",
        "options": [
            {"value": "low", "label": "Niskie (< 500 bar)"},
            {"value": "normal", "label": "Normalne (500-800 bar)"},
            {"value": "high", "label": "Wysokie (> 800 bar)"}
        ],
        "progress": f"{next_num}/5",
        "is_solution": False
    }


@tool
def get_flowchart_rag_context(
    defect_id: str,
    node_id: str,
    question_context: Optional[str] = None
) -> Dict[str, Any]:
    """
    Get RAG context and hints for current flowchart node.
    
    Use this to provide additional context, statistics, and hints to user.
    
    Args:
        defect_id: Defect ID
        node_id: Current node ID
        question_context: Optional additional context
    
    Returns:
        {
            "hint": "85% of cases with this symptom are due to...",
            "statistics": "Typical values: 500-800 bar",
            "related_knowledge": "..."
        }
    """
    from argus.calculations.defect_decision_trees import DEFECTS_DATABASE
    
    defect_data = DEFECTS_DATABASE.get(defect_id, {})
    
    # TODO: Query RAG for relevant context
    # For now, return generic hints
    
    return {
        "hint": f"Dla wady {defect_data.get('name_pl', defect_id)}: 85% przypadków wynika z nieprawidłowych parametrów wtrysku",
        "statistics": "Typowe wartości ciśnienia: 500-800 bar dla większości tworzyw",
        "related_knowledge": "Sprawdź najpierw czy materiał jest odpowiednio wysuszony",
        "confidence": 0.7
    }



@tool
async def diagnose_defect_with_vision(
    description: str,
    image_base64: Optional[str] = None,
    mime_type: str = "image/jpeg",
    material_id: Optional[str] = None,
    wall_thickness: Optional[float] = None
) -> Dict[str, Any]:
    """
    Enhanced defect diagnosis combining text description with optional vision analysis.
    
    Provides higher confidence diagnosis when image is provided.
    Automatically combines text-based AI diagnosis with vision analysis.
    
    Args:
        description: User's text description of the defect
        image_base64: Optional base64 encoded image of the defect
        mime_type: Image MIME type (default: image/jpeg)
        material_id: Optional material grade
        wall_thickness: Optional wall thickness for context
    
    Returns:
        Combined diagnosis with confidence scores from both sources
    
    Example:
        diagnose_defect_with_vision(
            "smugi na detalu", 
            image_base64="...",
            material_id="PA66-GF30"
        )
        → Higher confidence diagnosis combining text + vision
    """
    
    # Step 1: Text-based diagnosis
    text_diagnosis = await diagnose_defect.ainvoke({
        "description": description,
        "material_id": material_id
    })
    
    # If no image, return text diagnosis only
    if not image_base64:
        return {
            **text_diagnosis,
            "vision_analysis": None,
            "combined_confidence": text_diagnosis.get("confidence", 0),
            "recommendation": "📸 Zdjęcie wypraski zwiększyłoby pewność diagnozy"
        }
    
    # Step 2: Vision analysis
    from argus.agents.tools.vision_tools import analyze_defect_photo
    
    vision_result = await analyze_defect_photo.ainvoke({
        "image_base64": image_base64,
        "mime_type": mime_type,
        "defect_description": description
    })
    
    # Step 3: Combine results
    text_defect = text_diagnosis.get("primary_defect", {})
    vision_defect = vision_result.get("defect_detected", {})
    
    # Check if both agree
    text_type = text_defect.get("name_en", "").lower().replace(" ", "_")
    vision_type = vision_defect.get("type", "").lower().replace(" ", "_")
    
    agreement = text_type == vision_type
    
    # Calculate combined confidence
    text_conf = text_diagnosis.get("confidence", 0)
    vision_conf = vision_result.get("confidence", 0)
    
    if agreement:
        # Both agree → boost confidence
        combined_confidence = min(0.99, (text_conf + vision_conf) / 2 + 0.15)
    else:
        # Disagreement → take higher but penalize
        combined_confidence = max(text_conf, vision_conf) * 0.85
    
    # Build combined response
    response = {
        "artifact_type": "vision_enhanced_diagnosis",
        "text_diagnosis": text_defect,
        "vision_diagnosis": {
            "defect_type": vision_defect.get("type"),
            "location": vision_defect.get("location"),
            "severity": vision_defect.get("severity"),
            "confidence": vision_conf
        },
        "agreement": agreement,
        "combined_confidence": combined_confidence,
        "final_diagnosis": text_defect if combined_confidence == text_conf else vision_defect,
        "recommendations": []
    }
    
    # Merge recommendations
    text_recs = text_diagnosis.get("recommendations", [])
    vision_recs = vision_result.get("recommendations", [])
    
    # Priority: vision-specific recommendations first (they see the actual defect)
    response["recommendations"].extend(vision_recs[:2])
    response["recommendations"].extend(text_recs[:3])
    
    # Add material notes if applicable
    if material_id and text_diagnosis.get("material_notes"):
        response["material_notes"] = text_diagnosis["material_notes"]
    
    # Add next steps
    if agreement and combined_confidence > 0.85:
        response["next_steps"] = [
            "✅ Pewna diagnoza - możemy przejść do rozwiązania",
            "Wybierz: automatyczna optymalizacja lub flowchart"
        ]
    elif agreement:
        response["next_steps"] = [
            "⚠️ Diagnoza prawdopodobna - zweryfikuj warunki",
            "Zalecam flowchart dla systematycznej analizy"
        ]
    else:
        response["next_steps"] = [
            "❌ Rozbieżność między tekstem a obrazem",
            "Zadaj dodatkowe pytania lub prześlij lepsze zdjęcie"
        ]
    
    return response


# =============================================================================
# HYBRID TOOLS - Phase B: Combining Deterministic + RAG
# =============================================================================

@tool
async def get_defect_explanation(
    defect: str,
    current_parameters: Optional[Dict[str, float]] = None,
    material: Optional[str] = None,
    context: Optional[str] = None
) -> Dict[str, Any]:
    """
    Get comprehensive defect explanation combining flowchart action + handbook theory.

    **HYBRID TOOL**: Combines:
    1. Deterministic decision tree action (flowcharts FC01-FC22)
    2. Theoretical explanation from Injection Molding Handbook (RAG)
    3. Parameter correlation analysis

    This is the ENHANCED troubleshooting tool that provides both:
    - WHAT to do (flowchart decision)
    - WHY it works (handbook theory)
    - ADDITIONAL tips from 1500+ pages

    Args:
        defect: Defect type (warpage, short_shot, flash, sink_marks, etc.)
        current_parameters: Optional dict of current process parameters
                          e.g., {'cooling_time_s': 24.0, 'injection_pressure_bar': 900}
        material: Material being processed (PP-H, ABS, PA6, etc.)
        context: Optional additional context from technologist

    Returns:
        {
            "action": {
                "parameter": "cooling_time_s",
                "direction": "increase",
                "magnitude": "20%",
                "priority": "high",
                "flowchart_code": "FC03"
            },
            "theory": {
                "explanation": "Warpage occurs due to...",
                "root_cause": "Differential shrinkage between...",
                "source": "Injection Molding Handbook, Ch. 4, p.356",
                "relevance_score": 0.89
            },
            "correlations": {
                "cooling_time_s": 0.85,
                "holding_pressure_bar": 0.72,
                "mold_temperature_c": 0.68
            },
            "additional_tips": [
                "Monitor gate seal time carefully",
                "Check mold cooling circuit balance"
            ],
            "confidence": "high"
        }

    Example:
        get_defect_explanation(
            "warpage",
            {"cooling_time_s": 20.0, "holding_pressure_bar": 800},
            "PP-H"
        )
    """
    from argus.db.session import get_async_session
    from argus.db.models import EmbeddingType
    from argus.rag.hybrid_retriever import HybridRetriever, SearchStrategy
    from argus.calculations.parameter_correlation import get_defect_solutions, DefectType

    # STEP 1: Get deterministic action from flowchart/decision tree
    service = get_troubleshooting_service()

    # Diagnose defect to get flowchart code
    diagnose_result = service.diagnose(
        description=defect,
        material_id=material,
        top_k=1
    )

    if not diagnose_result:
        return {
            "error": "Nie rozpoznano wady",
            "suggestion": "Użyj list_defects() aby zobaczyć dostępne wady"
        }

    primary_defect = diagnose_result[0]
    defect_id = primary_defect.defect_id

    # Get quick solutions (flowchart actions)
    solutions = service.get_solutions(defect_id, material)

    if not solutions:
        primary_action = {
            "parameter": "unknown",
            "direction": "adjust",
            "magnitude": "as needed",
            "priority": "medium",
            "flowchart_code": primary_defect.flow_chart_id
        }
    else:
        top_solution = solutions[0]
        primary_action = {
            "action": top_solution.action_pl,
            "parameter": top_solution.area,  # area maps roughly to parameter category
            "priority": top_solution.priority.value,
            "effectiveness": top_solution.effectiveness,
            "estimated_time": top_solution.estimated_time,
            "flowchart_code": primary_defect.flow_chart_id
        }

    # STEP 2: RAG retrieval for theoretical explanation from handbook
    db = await get_async_session()

    async with db:
        retriever = HybridRetriever(db)

        # Query 1: Why does this defect occur? (root cause theory)
        theory_query = (
            f"Why does {primary_defect.name_en} occur in injection molding? "
            f"What is the root cause? "
        )
        if material:
            theory_query += f"Material: {material}"

        theory_results = await retriever.retrieve(
            query=theory_query,
            top_k=3,
            embedding_types=[EmbeddingType.CORE_KB],
            strategy=SearchStrategy.HYBRID,
            metadata_filter={"book_title": "Injection Molding Handbook"}
        )

        # Query 2: Additional tips and best practices
        tips_query = (
            f"Best practices for preventing {primary_defect.name_en} "
            f"troubleshooting tips "
        )
        if material:
            tips_query += f"with {material}"

        tips_results = await retriever.retrieve(
            query=tips_query,
            top_k=2,
            embedding_types=[EmbeddingType.CORE_KB],
            strategy=SearchStrategy.HYBRID
        )

    # STEP 3: Parameter correlations (deterministic)
    try:
        # Convert defect_id string to DefectType enum
        defect_type = DefectType(defect_id)
        solutions = get_defect_solutions(defect_type)

        # Convert solutions list to correlations dict {parameter: effectiveness}
        correlations = {}
        for sol in solutions[:5]:  # Top 5 parameters
            param = sol["parameter"].value  # Convert enum to string
            effectiveness = sol.get("effectiveness", 1)
            # Normalize to 0.0-1.0 scale (effectiveness is 1-2)
            correlations[param] = effectiveness / 2.0
    except:
        correlations = {}

    # STEP 4: Extract root cause from RAG results
    def extract_root_cause(results) -> str:
        """Extract root cause explanation from RAG results."""
        if not results or not results.results:
            return primary_defect.physical_cause or "Root cause not specified"

        content = results.results[0].content
        # Simple heuristic: find sentence with causal keywords
        sentences = content.split('. ')
        for s in sentences:
            if any(word in s.lower() for word in [
                'because', 'due to', 'caused by', 'result of',
                'occurs when', 'happens when', 'stems from'
            ]):
                return s.strip()

        # Fallback: return first sentence
        return sentences[0].strip() if sentences else content[:200]

    # STEP 5: Format source citation
    def format_source(metadata: Dict) -> str:
        """Format source citation from metadata."""
        book = metadata.get("book_title", "Knowledge Base")
        chapter = metadata.get("chapter_title", "")
        page = metadata.get("page_number", "")

        if chapter and page:
            return f"{book}, {chapter}, p.{page}"
        elif page:
            return f"{book}, p.{page}"
        return book

    # STEP 6: Calculate confidence level
    def calculate_confidence(action: Dict, theory_results) -> str:
        """Calculate confidence level based on action and theory alignment."""
        if not theory_results or not theory_results.results:
            return "medium"

        relevance = theory_results.results[0].combined_score
        priority = action.get("priority", "medium")

        if relevance > 0.8 and priority == "high":
            return "high"
        elif relevance > 0.6:
            return "medium"
        return "low"

    # STEP 7: Build response
    theory_explanation = None
    if theory_results and theory_results.results:
        best_result = theory_results.results[0]
        theory_explanation = {
            "explanation": best_result.content[:500],  # First 500 chars
            "root_cause": extract_root_cause(theory_results),
            "source": format_source(best_result.metadata),
            "relevance_score": round(best_result.combined_score, 3)
        }

    # Extract additional tips
    additional_tips = []
    if tips_results and tips_results.results:
        for result in tips_results.results[:3]:
            # Extract key sentences (first 200 chars)
            tip_text = result.content[:200].strip()
            if tip_text:
                additional_tips.append(tip_text)

    # Build final response
    response = {
        "status": "success",
        "defect": {
            "id": defect_id,
            "name_pl": primary_defect.name_pl,
            "name_en": primary_defect.name_en,
            "category": primary_defect.category,
            "severity": primary_defect.severity
        },
        "action": primary_action,
        "theory": theory_explanation,
        "correlations": correlations,
        "additional_tips": additional_tips,
        "confidence": calculate_confidence(primary_action, theory_results),
        "material_specific": bool(material),
        "handbook_available": bool(theory_explanation)
    }

    # Add material notes if applicable
    if material:
        material_notes = []
        for rule_type, rule_data in MATERIAL_RULES.items():
            if service._material_matches_rule(material, rule_type):
                material_notes.append({
                    "type": rule_type,
                    "rule": rule_data["rule"]
                })

        if material_notes:
            response["material_notes"] = material_notes

    return response


TROUBLESHOOT_TOOLS = [
    diagnose_defect,
    get_defect_info,
    list_defects,
    start_troubleshooting_session,
    navigate_flow_chart,
    get_drying_parameters,
    check_material_rules,
    get_quick_solutions,
    # Interactive flowchart navigation
    start_flowchart_navigation,
    answer_flowchart_question,
    get_flowchart_rag_context,
    # Hybrid tools (Phase B)
    get_defect_explanation
]


def get_troubleshoot_tools():
    """Get all troubleshooting tools."""
    return TROUBLESHOOT_TOOLS
