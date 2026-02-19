# =============================================================================
# MOLD ENGINEERING CALCULATIONS PACKAGE
# =============================================================================
# Kompleksowy pakiet obliczeń inżynierskich dla form wtryskowych
# Zintegrowany z knowledge_base - 9 modułów obliczeniowych
#
# Moduły:
#   - cavity_calculations: Obliczenia gniazd formy
#   - clamping_calculations: Siła zwarcia formy
#   - cooling_calculations: System chłodzenia
#   - core_ejection_calculations: Rdzenie i wypychanie
#   - core_pulling_calculations: Mechanizmy suwakowe
#   - cycle_time_calculations: Czas cyklu
#   - ejection_tolerances_calculations: Tolerancje i system wypychania
#   - gates_runners_calculations: Wlewy i kanały
#   - machine_database: Baza maszyn (110+ modeli)
#   - material_database: Baza materiałów (100+ gatunków)
#   - shrinkage_warpage_calculations: Skurcz i odkształcenia
# =============================================================================

from typing import Dict, List, Any, Optional

# =============================================================================
# CAVITY CALCULATIONS MODULE
# =============================================================================
from .cavity_calculations import (
    MoldSteelGrade,
    CavityDeflectionResult,
    CavityWallThicknessResult,
    CavityCountResult,
    CavityStrengthResult,
    calculate_cavity_plate_deflection,
    calculate_minimum_plate_thickness,
    calculate_cavity_wall_thickness,
    calculate_number_of_cavities,
    calculate_rectangular_cavity_strength,
    calculate_cavity_working_dimension,
)

# =============================================================================
# CLAMPING FORCE MODULE
# =============================================================================
from .clamping_calculations import (
    calculate_clamping_force,
    calculate_clamping_force_from_cavity_pressure,
    select_machine_for_mold,
    estimate_clamping_force_by_weight,
    get_machine_specification,
    calculate_clamping_unit_forces,
    PlasticMaterial,
    ClampingForceResult,
    MachineClampingSpec,
    ClampingUnitForces,
    FILLING_PRESSURE_FACTORS,
    MACHINE_SPECIFICATIONS,
)

# =============================================================================
# COOLING SYSTEM MODULE
# =============================================================================
from .cooling_calculations import (
    FlowRegime,
    CoolingTimeResult as CoolingCalcResult,
    ReynoldsResult,
    HeatTransferResult,
    CoolingChannelResult,
    calculate_cooling_time,
    estimate_cooling_time_empirical,
    calculate_cooling_time_cylinder,
    calculate_reynolds_number,
    calculate_required_flow_rate,
    calculate_nusselt_number,
    calculate_convective_heat_transfer_coeff,
    calculate_heat_to_remove,
    calculate_coolant_temperature_rise,
    calculate_required_flow_for_delta_T,
    design_cooling_channels,
    calculate_cooling_channel_length,
    get_water_properties,
    get_plastic_thermal_properties,
    list_available_materials as list_cooling_materials,
    calculate_thermal_diffusivity as calc_thermal_diffusivity,
    get_material_info as get_cooling_material_info,
)

# =============================================================================
# CORE & EJECTION MODULE
# =============================================================================
from .core_ejection_calculations import (
    CorePinMaterial,
    CorePinDeflectionResult,
    EjectionForceResult,
    DraftAngleResult,
    calculate_core_pin_deflection_concentrated,
    calculate_core_pin_deflection_distributed,
    calculate_ejection_force,
    calculate_ejection_force_practical,
    calculate_draft_angle,
    calculate_dimension_change_from_draft,
    calculate_core_working_dimension,
    CORE_PIN_MODULUS,
    FRICTION_COEFFICIENTS,
    THERMAL_EXPANSION,
)

# =============================================================================
# CORE PULLING MECHANISMS MODULE
# =============================================================================
from .core_pulling_calculations import (
    CorePullType,
    SliderPosition,
    UnderCutType,
    CylinderMountStyle,
    CorePullStrokeResult,
    AnglePinResult,
    LifterResult,
    CorePullForceResult,
    HydraulicCylinderResult,
    UnscrewingResult,
    SliderDesignResult,
    calculate_core_pull_stroke,
    calculate_angle_pin,
    calculate_angle_pin_from_stroke,
    calculate_lifter,
    calculate_core_pull_force,
    estimate_core_pull_force_simple,
    calculate_hydraulic_cylinder,
    calculate_injection_force_on_core,
    calculate_unscrewing_mechanism,
    calculate_slider_design,
    recommend_core_pull_type,
    get_core_pull_mechanisms_comparison,
)

# =============================================================================
# CYCLE TIME MODULE
# =============================================================================
from .cycle_time_calculations import (
    MachineType,
    ClampType,
    RunnerType,
    EjectionMethod,
    CycleTimeResult,
    CoolingTimeResult,
    InjectionTimeResult,
    ShotSizeResult,
    MachineSelectionResult,
    PlasticizingResult,
    ResidenceTimeResult,
    calculate_cooling_time as calc_cooling_time_cycle,
    estimate_cooling_time_quick,
    calculate_injection_time,
    calculate_cycle_time,
    estimate_cycle_time_quick,
    calculate_shot_size,
    convert_shot_capacity_for_material,
    select_injection_machine,
    calculate_plasticizing_time,
    calculate_residence_time,
    get_machine_specifications,
    calculate_production_output,
    THERMAL_DIFFUSIVITY,
    MATERIAL_TEMPERATURES,
    MELT_DENSITY,
    SOLID_DENSITY,
    MACHINE_DRY_CYCLE,
    INJECTION_SPEED_BY_TONNAGE,
    PLASTICIZING_CAPACITY,
)

# =============================================================================
# GATES & RUNNERS MODULE
# =============================================================================
from .gates_runners_calculations import (
    GateType,
    RunnerShape,
    RunnerLayout,
    MaterialFlowGroup,
    SubmarineGateShape,
    GateDesignResult,
    RunnerDesignResult,
    FeedSystemResult,
    ShearRateResult,
    LTRatioResult,
    calculate_edge_gate_dimensions,
    calculate_pin_point_gate_dimensions,
    calculate_submarine_gate_dimensions,
    calculate_fan_gate_dimensions,
    calculate_valve_gate_dimensions,
    calculate_direct_sprue_gate_dimensions,
    convert_edge_gate_to_submarine,
    calculate_runner_diameter,
    calculate_branch_runner_diameter,
    calculate_graduated_runner_system,
    calculate_hydraulic_diameter,
    calculate_runner_volume,
    calculate_shear_rate_circular,
    calculate_shear_rate_rectangular,
    check_shear_rate_limit,
    calculate_volumetric_flow_rate,
    calculate_lt_ratio,
    estimate_number_of_gates,
    calculate_pressure_drop_runner,
    calculate_pressure_drop_gate,
    get_gate_type_recommendation,
    validate_gate_design,
    design_complete_feed_system,
)

# =============================================================================
# SHRINKAGE & WARPAGE MODULE
# =============================================================================
from .shrinkage_warpage_calculations import (
    PolymerType,
    ShrinkagePhase,
    ShrinkageDirection,
    WarpageType,
    SinkMarkRisk,
    ShrinkageResult,
    CavityDimensionResult,
    VolumetricShrinkageResult,
    SinkMarkResult,
    WarpageAnalysisResult,
    ProcessShrinkageEffect,
    PVTAnalysisResult,
    get_material_shrinkage,
    calculate_shrinkage_rate,
    calculate_cavity_dimension,
    calculate_volumetric_from_linear_shrinkage,
    analyze_sink_mark_risk,
    calculate_boss_sink_risk,
    analyze_warpage_risk,
    get_process_shrinkage_effects,
    estimate_shrinkage_with_process,
    estimate_pvt_shrinkage,
    get_all_materials as get_shrinkage_materials,
    get_materials_by_shrinkage_range,
    get_isotropic_materials,
    compare_materials_shrinkage,
)

# =============================================================================
# EJECTION & TOLERANCES MODULE
# =============================================================================
from .ejection_tolerances_calculations import (
    EjectionSystemType,
    EjectorPinStandard,
    EjectorPinMaterial,
    ToleranceStandard,
    ToleranceSeries,
    ToleranceGroup,
    DimensionType,
    GDTSymbol,
    EjectorPinSpec,
    EjectionForceResult as EjectorForceResult,
    LifterDesignResult,
    ToleranceResult,
    StripperPlateDesign,
    calculate_ejection_force_kazmer,
    calculate_ejection_force_walsh,
    calculate_ejection_force_rule_of_thumb,
    calculate_lifter_angle,
    calculate_lifter_travel_per_degree,
    design_stripper_plate,
    calculate_tolerance,
    calculate_tolerance_percentage,
    get_recommended_tolerances,
    estimate_mold_cavity_dimension,
    select_ejector_pin,
    get_standard_pin_sizes,
    get_gdt_recommendations,
    design_ejection_system,
    STANDARD_PIN_DIAMETERS_MM,
    STANDARD_PIN_LENGTHS_MM,
)

# =============================================================================
# MACHINE DATABASE MODULE (110+ maszyn)
# =============================================================================
from .machine_database import (
    Manufacturer,
    DriveType,
    ClampingType,
    ApplicationSegment,
    EnergyClass,
    InjectionUnit,
    ClampingUnit,
    MachinePerformance,
    MachineModel,
    MachineSearchResult,
    build_machine_database,
    search_machines,
    find_best_machine,
    get_manufacturer_summary,
    compare_technologies,
)

# =============================================================================
# MATERIAL DATABASE MODULE (100+ materiałów)
# =============================================================================
from .material_database import (
    MaterialCategory,
    Morphology,
    ThermalProperties,
    ProcessingTemperatures,
    DryingParameters,
    InjectionParameters,
    get_material,
    get_thermal_properties,
    get_processing_parameters,
    get_shrinkage,
    get_drying_parameters,
    search_materials,
    list_all_materials,
    get_materials_by_category,
    compare_materials,
    calculate_thermal_diffusivity,
    validate_thermal_data,
    get_recommended_cooling_time,
    get_material_for_cooling_calculation,
    export_to_cooling_calculations_format,
    suggest_alternatives,
    print_material_datasheet,
    resolve_material_alias,
    get_database_stats,
    MATERIAL_ALIASES,
)

# =============================================================================
# PACKAGE METADATA
# =============================================================================
__version__ = "1.0.0"
__author__ = "ARGUS Platform"
__description__ = "Mold Engineering Calculations - kompleksowe obliczenia form wtryskowych"

# Lista wszystkich modułów
MODULES = [
    "cavity_calculations",
    "clamping_calculations",
    "cooling_calculations",
    "core_ejection_calculations",
    "core_pulling_calculations",
    "cycle_time_calculations",
    "gates_runners_calculations",
    "shrinkage_warpage_calculations",
    "ejection_tolerances_calculations",
    "machine_database",
    "material_database",
]

# Eksportowane symbole
__all__ = [
    # Cavity Calculations
    "MoldSteelGrade",
    "CavityDeflectionResult",
    "CavityCountResult",
    "calculate_cavity_plate_deflection",
    "calculate_number_of_cavities",
    "calculate_cavity_wall_thickness",

    # Clamping
    "calculate_clamping_force",
    "calculate_clamping_force_from_cavity_pressure",
    "select_machine_for_mold",
    "estimate_clamping_force_by_weight",
    "PlasticMaterial",
    "ClampingForceResult",

    # Cooling
    "calculate_cooling_time",
    "calculate_reynolds_number",
    "design_cooling_channels",
    "calculate_heat_to_remove",
    "CoolingChannelResult",

    # Core & Ejection
    "calculate_core_pin_deflection_concentrated",
    "calculate_ejection_force",
    "calculate_draft_angle",
    "CorePinMaterial",
    "EjectionForceResult",

    # Core Pulling
    "CorePullType",
    "calculate_core_pull_stroke",
    "calculate_angle_pin",
    "calculate_lifter",
    "calculate_slider_design",
    "SliderDesignResult",

    # Cycle Time
    "calculate_cycle_time",
    "calculate_injection_time",
    "calculate_shot_size",
    "select_injection_machine",
    "CycleTimeResult",

    # Gates & Runners
    "calculate_edge_gate_dimensions",
    "calculate_runner_diameter",
    "design_complete_feed_system",
    "GateType",
    "GateDesignResult",

    # Shrinkage & Warpage
    "get_material_shrinkage",
    "calculate_cavity_dimension",
    "analyze_sink_mark_risk",
    "analyze_warpage_risk",
    "ShrinkageResult",

    # Ejection & Tolerances
    "calculate_tolerance",
    "design_ejection_system",
    "select_ejector_pin",
    "ToleranceResult",

    # Machine Database
    "build_machine_database",
    "search_machines",
    "find_best_machine",
    "MachineModel",

    # Material Database
    "get_material",
    "search_materials",
    "list_all_materials",
    "compare_materials",
    "MaterialCategory",

    # Module list
    "MODULES",
]


def get_module_info() -> Dict[str, Any]:
    """Zwraca informacje o wszystkich modułach w pakiecie."""
    return {
        "version": __version__,
        "modules": MODULES,
        "total_modules": len(MODULES),
        "description": __description__,
        "capabilities": {
            "clamping": "Obliczenia siły zwarcia formy",
            "cooling": "Projektowanie systemu chłodzenia",
            "ejection": "System wypychania i rdzenie",
            "core_pulling": "Mechanizmy suwakowe",
            "cycle_time": "Optymalizacja czasu cyklu",
            "gates_runners": "Projektowanie wlewów i kanałów",
            "shrinkage": "Analiza skurczu i odkształceń",
            "tolerances": "Tolerancje wg DIN 16901",
            "machines": "Baza 110+ maszyn wtryskowych",
            "materials": "Baza 100+ materiałów tworzyw",
        }
    }
