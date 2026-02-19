"""
Shrinkage and Warpage Calculations Module
=========================================

Moduł obliczeń skurczu i odkształceń dla projektowania form wtryskowych.

Główne funkcje:
- get_material_shrinkage() - dane skurczu materiału
- calculate_cavity_dimension() - wymiar gniazda z kompensacją
- calculate_shrinkage_rate() - obliczanie współczynnika skurczu
- analyze_sink_mark_risk() - analiza ryzyka zapadnięć
- analyze_warpage_risk() - analiza ryzyka odkształceń
- estimate_pvt_shrinkage() - analiza PVT

Tematy IMD: 110, 141, 143, 144, 145, 181
"""

from .shrinkage_warpage_calculations import (
    # Enums
    PolymerType,
    ShrinkagePhase,
    ShrinkageDirection,
    WarpageType,
    SinkMarkRisk,
    
    # Dataclasses
    ShrinkageResult,
    CavityDimensionResult,
    VolumetricShrinkageResult,
    SinkMarkResult,
    WarpageAnalysisResult,
    ProcessShrinkageEffect,
    PVTAnalysisResult,
    
    # Material Database
    MATERIAL_SHRINKAGE_DATA,
    
    # Core Functions - Shrinkage
    get_material_shrinkage,
    calculate_shrinkage_rate,
    calculate_cavity_dimension,
    calculate_volumetric_from_linear_shrinkage,
    
    # Sink Mark Functions
    analyze_sink_mark_risk,
    calculate_boss_sink_risk,
    
    # Warpage Functions
    analyze_warpage_risk,
    
    # Process Effects
    get_process_shrinkage_effects,
    estimate_shrinkage_with_process,
    
    # PVT Analysis
    estimate_pvt_shrinkage,
    
    # Utility Functions
    get_all_materials,
    get_materials_by_shrinkage_range,
    get_isotropic_materials,
    compare_materials_shrinkage,
)

__all__ = [
    # Enums
    "PolymerType",
    "ShrinkagePhase",
    "ShrinkageDirection",
    "WarpageType",
    "SinkMarkRisk",
    
    # Dataclasses
    "ShrinkageResult",
    "CavityDimensionResult",
    "VolumetricShrinkageResult",
    "SinkMarkResult",
    "WarpageAnalysisResult",
    "ProcessShrinkageEffect",
    "PVTAnalysisResult",
    
    # Database
    "MATERIAL_SHRINKAGE_DATA",
    
    # Functions
    "get_material_shrinkage",
    "calculate_shrinkage_rate",
    "calculate_cavity_dimension",
    "calculate_volumetric_from_linear_shrinkage",
    "analyze_sink_mark_risk",
    "calculate_boss_sink_risk",
    "analyze_warpage_risk",
    "get_process_shrinkage_effects",
    "estimate_shrinkage_with_process",
    "estimate_pvt_shrinkage",
    "get_all_materials",
    "get_materials_by_shrinkage_range",
    "get_isotropic_materials",
    "compare_materials_shrinkage",
]
