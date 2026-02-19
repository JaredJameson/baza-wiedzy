"""
Gates and Runners Module for Injection Mold Design
===================================================

Moduł do projektowania systemu zasilania form wtryskowych:
- Przewężki (gates) - edge, submarine, pin point, fan, valve, etc.
- Kanały wlewowe (runners) - cold runner sizing, balancing
- Obliczenia szybkości ścinania
- Analiza L/T ratio
- Straty ciśnienia

Tematy IMD: 46-49, 129-139, 179

Przykład użycia:
    from mold_engineering_knowledge.gates_runners import (
        calculate_edge_gate_dimensions,
        calculate_runner_diameter,
        calculate_shear_rate_circular,
        calculate_lt_ratio
    )
    
    # Projekt przewężki krawędziowej
    gate = calculate_edge_gate_dimensions(
        wall_thickness_mm=2.5,
        cavity_surface_area_mm2=10000,
        material="ABS"
    )
    
    # Projekt kanału
    runner = calculate_runner_diameter(
        wall_thickness_mm=2.5,
        fill_time_s=1.5,
        material="ABS"
    )
"""

from .gates_runners_calculations import (
    # Enumy
    GateType,
    RunnerShape,
    RunnerLayout,
    MaterialFlowGroup,
    SubmarineGateShape,
    
    # Dataclasses
    GateDesignResult,
    RunnerDesignResult,
    FeedSystemResult,
    ShearRateResult,
    LTRatioResult,
    
    # Bazy danych
    GATE_DEPTH_FACTORS,
    GATE_WIDTH_FACTORS,
    MAX_SHEAR_RATES,
    LT_RATIOS,
    VISCOSITY_CORRECTION_FACTORS,
    RUNNER_SHAPE_EFFICIENCY,
    GATE_DIMENSION_RANGES,
    
    # Funkcje - Gates
    calculate_edge_gate_dimensions,
    calculate_pin_point_gate_dimensions,
    calculate_submarine_gate_dimensions,
    calculate_fan_gate_dimensions,
    calculate_valve_gate_dimensions,
    calculate_direct_sprue_gate_dimensions,
    convert_edge_gate_to_submarine,
    
    # Funkcje - Runners
    calculate_runner_diameter,
    calculate_branch_runner_diameter,
    calculate_graduated_runner_system,
    calculate_hydraulic_diameter,
    calculate_runner_volume,
    
    # Funkcje - Shear rate
    calculate_shear_rate_circular,
    calculate_shear_rate_rectangular,
    check_shear_rate_limit,
    calculate_volumetric_flow_rate,
    
    # Funkcje - L/T ratio
    calculate_lt_ratio,
    estimate_number_of_gates,
    
    # Funkcje - Pressure drop
    calculate_pressure_drop_runner,
    calculate_pressure_drop_gate,
    
    # Funkcje - Design helpers
    get_gate_type_recommendation,
    validate_gate_design,
    design_complete_feed_system,
    
    # Meta
    get_all_functions,
    get_databases,
)

__version__ = "1.0.0"
__author__ = "Mold Engineering Knowledge Base"

__all__ = [
    # Enumy
    "GateType",
    "RunnerShape",
    "RunnerLayout",
    "MaterialFlowGroup",
    "SubmarineGateShape",
    
    # Dataclasses
    "GateDesignResult",
    "RunnerDesignResult",
    "FeedSystemResult",
    "ShearRateResult",
    "LTRatioResult",
    
    # Bazy danych
    "GATE_DEPTH_FACTORS",
    "GATE_WIDTH_FACTORS",
    "MAX_SHEAR_RATES",
    "LT_RATIOS",
    "VISCOSITY_CORRECTION_FACTORS",
    "RUNNER_SHAPE_EFFICIENCY",
    "GATE_DIMENSION_RANGES",
    
    # Funkcje - Gates
    "calculate_edge_gate_dimensions",
    "calculate_pin_point_gate_dimensions",
    "calculate_submarine_gate_dimensions",
    "calculate_fan_gate_dimensions",
    "calculate_valve_gate_dimensions",
    "calculate_direct_sprue_gate_dimensions",
    "convert_edge_gate_to_submarine",
    
    # Funkcje - Runners
    "calculate_runner_diameter",
    "calculate_branch_runner_diameter",
    "calculate_graduated_runner_system",
    "calculate_hydraulic_diameter",
    "calculate_runner_volume",
    
    # Funkcje - Shear rate
    "calculate_shear_rate_circular",
    "calculate_shear_rate_rectangular",
    "check_shear_rate_limit",
    "calculate_volumetric_flow_rate",
    
    # Funkcje - L/T ratio
    "calculate_lt_ratio",
    "estimate_number_of_gates",
    
    # Funkcje - Pressure drop
    "calculate_pressure_drop_runner",
    "calculate_pressure_drop_gate",
    
    # Funkcje - Design helpers
    "get_gate_type_recommendation",
    "validate_gate_design",
    "design_complete_feed_system",
    
    # Meta
    "get_all_functions",
    "get_databases",
]
