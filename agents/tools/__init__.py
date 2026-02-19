"""
ARGUS Agent Tools.

Exports all available tools for the agent system.
"""

# Material tools
from argus.agents.tools.material_tools import (
    material_get,
    material_search,
    material_compare,
    material_get_drying_params,
    material_get_full,
    material_search_advanced,
    material_compare_detailed,
    material_get_processing,
    material_list_all
)

# Calculation tools
from argus.agents.tools.calculation_tools import (
    calculate_cooling_time,
    calculate_clamping_force,
    calculate_cycle_time,
    calculate_shot_weight,
    calculate_dosing_stroke,
    calculate_gate_size,
    generate_startup_params
)

# Troubleshoot tools (corrected names)
from argus.agents.tools.troubleshoot_tools import (
    diagnose_defect,
    get_defect_info,
    list_defects,
    navigate_flow_chart,
    get_drying_parameters,
    get_quick_solutions,
    # NEW: Flowchart navigation
    start_flowchart_navigation,
    answer_flowchart_question,
    get_flowchart_rag_context,
    # NEW: Vision-enhanced diagnosis
    diagnose_defect_with_vision
)

# DFM tools (corrected names)
from argus.agents.tools.dfm_tools import (
    validate_wall_thickness,
    validate_rib_design,
    validate_boss_design,
    calculate_shrinkage,
    validate_full_dfm
)

# Vision tools
from argus.agents.tools.vision_tools import (
    prepare_image_for_analysis,
    analyze_defect_photo,
    analyze_machine_screen,
    compare_parameters
)

# Learning tools (may fail if DB session not configured)
try:
    from argus.agents.tools.learning_tools import (
        learning_find_similar_projects,
        learning_get_successful_solutions,
        learning_suggest_parameters,
        learning_compare_parameters,
        learning_get_success_patterns,
        learning_get_mold_history,
        learning_find_similar_geometry,
        learning_get_recommendations_with_fallback,
    )
    _LEARNING_AVAILABLE = True
except ImportError:
    _LEARNING_AVAILABLE = False
    learning_find_similar_projects = None
    learning_get_successful_solutions = None
    learning_suggest_parameters = None
    learning_compare_parameters = None
    learning_get_success_patterns = None
    learning_get_mold_history = None
    learning_find_similar_geometry = None
    learning_get_recommendations_with_fallback = None

# Historical Intelligence tools (Phase 4.5 - Voice workflow integration)
# ✅ FIXED: Refactored to use dependency injection (AsyncSession created inside tools)
try:
    from argus.agents.historical_intelligence.agent_tools import (
        find_similar_parts_with_history,
        synthesize_startup_parameters,
        get_production_quality_summary,
    )
    _HISTORICAL_INTELLIGENCE_AVAILABLE = True
except ImportError:
    _HISTORICAL_INTELLIGENCE_AVAILABLE = False
    find_similar_parts_with_history = None
    synthesize_startup_parameters = None
    get_production_quality_summary = None

# Force calculation tools
from argus.agents.tools.force_tools import (
    calculate_lateral_forces,
    calculate_ejection_force,
    calculate_compression_force,
    FORCE_TOOLS
)

# Thermal calculation tools
from argus.agents.tools.thermal_tools import (
    calculate_heating_power,
    calculate_cooling_power,
    calculate_cooling_flow_rate,
    calculate_heat_removal,
    calculate_hot_runner_expansion,
    THERMAL_TOOLS
)

# Economic calculation tools
from argus.agents.tools.economic_tools import (
    calculate_mold_amortization,
    calculate_production_efficiency,
    calculate_optimal_cavities,
    calculate_cost_breakdown,
    calculate_roi,
    # Advanced tools with artifacts
    calculate_optimal_cavities_advanced,
    calculate_roi_advanced,
    calculate_lateral_forces as calculate_lateral_forces_advanced,
    calculate_compression_molding,
    ECONOMIC_TOOLS
)

# Flow analysis tools
from argus.agents.tools.flow_tools import (
    calculate_filling_pressure,
    calculate_reynolds_number,
    calculate_flow_path,
    calculate_runner_diameter,
    FLOW_TOOLS
)

# Quality analysis tools
from argus.agents.tools.quality_tools import (
    calculate_mold_deflection,
    calculate_tolerance_limits,
    calculate_part_quality_risk,
    calculate_draft_angle,
    QUALITY_TOOLS
)

# Knowledge base tools (RAG-powered)
from argus.agents.tools.knowledge_tools import (
    search_knowledge_base,
    get_scientific_molding_info,
    get_mold_design_basics,
    get_process_optimization_tips,
    explain_molding_concept,
    get_troubleshooting_guidance,
    get_material_processing_info,
    KNOWLEDGE_TOOLS
)

# Structured knowledge tools (formulas, decision rules, selection tables, profile optimization)
from argus.agents.tools.structured_knowledge_tools import (
    get_formula_by_id,
    search_formulas,
    apply_decision_rule,
    lookup_selection_table,
    search_profile_solutions,
    get_profile_zones,
    STRUCTURED_KNOWLEDGE_TOOLS
)

# Scientific Molding calculation tools
from argus.agents.tools.scientific_molding_tools import (
    calculate_intensification_ratio_tool,
    calculate_dryer_capacity,
    check_screw_barrel_wear,
    calculate_residence_time,
    calculate_cooling_requirements,
    validate_scientific_molding_process,
    convert_hydraulic_to_plastic_pressure,
    calculate_material_consumption,
    SCIENTIFIC_MOLDING_TOOLS
)

# Drawing analysis tools
from argus.agents.tools.drawing_tools import (
    analyze_drawing,
    get_drawing_dimensions,
    get_drawing_title_block,
    get_material_from_drawing,
    validate_drawing_tolerances,
    DRAWING_TOOLS
)

# Knowledge base calculator tools
from argus.agents.tools.calculator_tools import (
    get_calculator_formula,
    get_material_calculator_coefficients,
    list_available_calculators,
    CALCULATOR_KB_TOOLS
)

# Advanced process tools
from argus.agents.tools.process_tools import (
    detect_advanced_process,
    get_process_requirements,
    check_machine_compatibility,
    PROCESS_TOOLS
)

# Optimization tools
from argus.agents.tools.optimization_tools import (
    auto_optimize_defect,
    get_optimization_rules,
    list_available_defects,
    preview_optimization_impact,
    OPTIMIZATION_TOOLS
)

# Validation tools
from argus.agents.tools.validation_tools import (
    validate_parameter,
    validate_parameters_batch,
    check_cross_parameter_rules,
    get_parameter_limits,
    get_all_limits_for_material,
    compare_to_optimal,
    VALIDATION_TOOLS
)

# Onboarding tools (may fail if services not configured)
try:
    from argus.agents.tools.onboarding_tools import (
        onboarding_analyze_project,
        onboarding_find_similar_projects,
        onboarding_get_project_details,
        onboarding_generate_recommendations,
        onboarding_save_project,
        onboarding_update_outcome,
        onboarding_get_repository_stats,
        ONBOARDING_TOOLS,
    )
    _ONBOARDING_AVAILABLE = True
except ImportError:
    _ONBOARDING_AVAILABLE = False
    onboarding_analyze_project = None
    onboarding_find_similar_projects = None
    onboarding_get_project_details = None
    onboarding_generate_recommendations = None
    onboarding_save_project = None
    onboarding_update_outcome = None
    onboarding_get_repository_stats = None
    ONBOARDING_TOOLS = []


# Tool lists by category
MATERIAL_TOOLS = [
    material_get,
    material_search,
    material_compare,
    material_get_drying_params,
    material_get_full,
    material_search_advanced,
    material_compare_detailed,
    material_get_processing,
    material_list_all,
]

CALCULATION_TOOLS = [
    calculate_cooling_time,
    calculate_clamping_force,
    calculate_cycle_time,
    calculate_shot_weight,
    calculate_dosing_stroke,
    calculate_gate_size,
    generate_startup_params,
]

TROUBLESHOOT_TOOLS = [
    # Core diagnosis
    diagnose_defect,
    diagnose_defect_with_vision,
    get_defect_info,
    list_defects,
    # Flowchart navigation
    navigate_flow_chart,
    start_flowchart_navigation,
    answer_flowchart_question,
    get_flowchart_rag_context,
    # Support tools
    get_drying_parameters,
    get_quick_solutions,
]

DFM_TOOLS = [
    validate_wall_thickness,
    validate_rib_design,
    validate_boss_design,
    calculate_shrinkage,
    validate_full_dfm,
]

VISION_TOOLS = [
    prepare_image_for_analysis,
    analyze_defect_photo,
    analyze_machine_screen,
    compare_parameters,
]

if _LEARNING_AVAILABLE:
    LEARNING_TOOLS = [
        learning_find_similar_projects,
        learning_get_successful_solutions,
        learning_suggest_parameters,
        learning_compare_parameters,
        learning_get_success_patterns,
        learning_get_mold_history,
        learning_find_similar_geometry,
        learning_get_recommendations_with_fallback,
    ]
else:
    LEARNING_TOOLS = []

if _HISTORICAL_INTELLIGENCE_AVAILABLE:
    HISTORICAL_INTELLIGENCE_TOOLS = [
        find_similar_parts_with_history,
        synthesize_startup_parameters,
        get_production_quality_summary,
    ]
else:
    HISTORICAL_INTELLIGENCE_TOOLS = []

# All available tools
ALL_TOOLS = (
    MATERIAL_TOOLS +
    CALCULATION_TOOLS +
    TROUBLESHOOT_TOOLS +
    DFM_TOOLS +
    VISION_TOOLS +
    LEARNING_TOOLS +
    HISTORICAL_INTELLIGENCE_TOOLS +
    FORCE_TOOLS +
    THERMAL_TOOLS +
    ECONOMIC_TOOLS +
    FLOW_TOOLS +
    QUALITY_TOOLS +
    KNOWLEDGE_TOOLS +
    STRUCTURED_KNOWLEDGE_TOOLS +
    SCIENTIFIC_MOLDING_TOOLS +
    DRAWING_TOOLS +
    CALCULATOR_KB_TOOLS +
    PROCESS_TOOLS +
    OPTIMIZATION_TOOLS +
    VALIDATION_TOOLS +
    (ONBOARDING_TOOLS if _ONBOARDING_AVAILABLE else [])
)

__all__ = [
    # Tool Lists
    "ALL_TOOLS",
    "MATERIAL_TOOLS",
    "CALCULATION_TOOLS",
    "TROUBLESHOOT_TOOLS",
    "DFM_TOOLS",
    "VISION_TOOLS",
    "LEARNING_TOOLS",
    "HISTORICAL_INTELLIGENCE_TOOLS",
    "FORCE_TOOLS",
    "THERMAL_TOOLS",
    "ECONOMIC_TOOLS",
    "FLOW_TOOLS",
    "QUALITY_TOOLS",
    "KNOWLEDGE_TOOLS",
    "STRUCTURED_KNOWLEDGE_TOOLS",
    "SCIENTIFIC_MOLDING_TOOLS",
    "DRAWING_TOOLS",
    "ONBOARDING_TOOLS",
    "CALCULATOR_KB_TOOLS",
    "PROCESS_TOOLS",
    "OPTIMIZATION_TOOLS",
    "VALIDATION_TOOLS",
    # Material
    "material_get",
    "material_search",
    "material_compare",
    "material_get_drying_params",
    "material_get_full",
    "material_search_advanced",
    "material_compare_detailed",
    "material_get_processing",
    "material_list_all",
    # Calculation
    "calculate_cooling_time",
    "calculate_clamping_force",
    "calculate_cycle_time",
    "calculate_shot_weight",
    "calculate_dosing_stroke",
    "calculate_gate_size",
    "generate_startup_params",
    # Troubleshoot
    "diagnose_defect",
    "get_defect_info",
    "list_defects",
    "navigate_flow_chart",
    "get_drying_parameters",
    "get_quick_solutions",
    # DFM
    "validate_wall_thickness",
    "validate_rib_design",
    "validate_boss_design",
    "calculate_shrinkage",
    "validate_full_dfm",
    # Vision
    "prepare_image_for_analysis",
    # Learning
    "learning_find_similar_projects",
    "learning_get_successful_solutions",
    "learning_suggest_parameters",
    "learning_compare_parameters",
    "learning_get_success_patterns",
    "learning_get_mold_history",
    "learning_find_similar_geometry",
    "learning_get_recommendations_with_fallback",
    # Historical Intelligence (Phase 4.5)
    "find_similar_parts_with_history",
    "synthesize_startup_parameters",
    "get_production_quality_summary",
    # Force
    "calculate_lateral_forces",
    "calculate_ejection_force",
    "calculate_compression_force",
    # Thermal
    "calculate_heating_power",
    "calculate_cooling_power",
    "calculate_cooling_flow_rate",
    "calculate_heat_removal",
    "calculate_hot_runner_expansion",
    # Economic
    "calculate_mold_amortization",
    "calculate_production_efficiency",
    "calculate_optimal_cavities",
    "calculate_cost_breakdown",
    "calculate_roi",
    # Economic Advanced (with artifacts)
    "calculate_optimal_cavities_advanced",
    "calculate_roi_advanced",
    "calculate_lateral_forces_advanced",
    "calculate_compression_molding",
    # Flow
    "calculate_filling_pressure",
    "calculate_reynolds_number",
    "calculate_flow_path",
    "calculate_runner_diameter",
    # Quality
    "calculate_mold_deflection",
    "calculate_tolerance_limits",
    "calculate_part_quality_risk",
    "calculate_draft_angle",
    # Knowledge
    "search_knowledge_base",
    "get_scientific_molding_info",
    "get_mold_design_basics",
    "get_process_optimization_tips",
    "explain_molding_concept",
    "get_troubleshooting_guidance",
    "get_material_processing_info",
    # Structured Knowledge
    "get_formula_by_id",
    "search_formulas",
    "apply_decision_rule",
    "lookup_selection_table",
    "search_profile_solutions",
    "get_profile_zones",
    # Scientific Molding
    "calculate_intensification_ratio_tool",
    "calculate_dryer_capacity",
    "check_screw_barrel_wear",
    "calculate_residence_time",
    "calculate_cooling_requirements",
    "validate_scientific_molding_process",
    "convert_hydraulic_to_plastic_pressure",
    "calculate_material_consumption",
    # Drawing Analysis
    "analyze_drawing",
    "get_drawing_dimensions",
    "get_drawing_title_block",
    "get_material_from_drawing",
    "validate_drawing_tolerances",
    # Onboarding
    "onboarding_analyze_project",
    "onboarding_find_similar_projects",
    "onboarding_get_project_details",
    "onboarding_generate_recommendations",
    "onboarding_save_project",
    "onboarding_update_outcome",
    "onboarding_get_repository_stats",
    # Calculator KB
    "get_calculator_formula",
    "get_material_calculator_coefficients",
    "list_available_calculators",
    # Process
    "detect_advanced_process",
    "get_process_requirements",
    "check_machine_compatibility",
    # Optimization
    "auto_optimize_defect",
    "get_optimization_rules",
    "list_available_defects",
    "preview_optimization_impact",
    # Validation
    "validate_parameter",
    "validate_parameters_batch",
    "check_cross_parameter_rules",
    "get_parameter_limits",
    "get_all_limits_for_material",
    "compare_to_optimal",
]
