"""
07_CORE_PULLING_MECHANISMS
==========================

Moduł obliczeń dla mechanizmów wysuwania rdzeni bocznych w formach wtryskowych.

Funkcje:
--------
Skok wysuwania:
- calculate_core_pull_stroke: Oblicza wymagany skok rdzenia

Sworzeń skośny (Angle Pin):
- calculate_angle_pin: Oblicza parametry sworznia skośnego
- calculate_angle_pin_from_stroke: Oblicza kąt na podstawie skoku

Wypychacz skośny (Lifter):
- calculate_lifter: Oblicza parametry wypychacza skośnego

Siła wysuwania:
- calculate_core_pull_force: Oblicza siłę wysuwania rdzenia
- estimate_core_pull_force_simple: Uproszczone szacowanie siły

Cylindry hydrauliczne:
- calculate_hydraulic_cylinder: Dobór cylindra hydraulicznego
- calculate_injection_force_on_core: Siła od ciśnienia wtrysku

Odkręcanie:
- calculate_unscrewing_mechanism: Obliczenia mechanizmu odkręcania

Projektowanie suwaka:
- calculate_slider_design: Parametry projektowe suwaka

Pomocnicze:
- recommend_core_pull_type: Rekomendacja typu mechanizmu
- get_core_pull_mechanisms_comparison: Porównanie mechanizmów

Przykład użycia:
    from mold_engineering_knowledge import calculate_angle_pin, calculate_core_pull_force
    
    # Sworzeń skośny
    pin = calculate_angle_pin(lateral_stroke_mm=20, angle_deg=20)
    print(f"Średnica sworznia: {pin.pin_diameter_mm}mm")
    
    # Siła wysuwania
    force = calculate_core_pull_force(
        core_surface_area_mm2=500,
        core_perimeter_mm=50,
        core_length_mm=30,
        material="PP"
    )
    print(f"Siła wysuwania: {force.total_pull_force_kN:.2f} kN")
"""

from .core_pulling_calculations import (
    # Enumerations
    CorePullType,
    SliderPosition,
    UnderCutType,
    CylinderMountStyle,
    
    # Data classes
    CorePullStrokeResult,
    AnglePinResult,
    LifterResult,
    CorePullForceResult,
    HydraulicCylinderResult,
    UnscrewingResult,
    SliderDesignResult,
    
    # Core pulling stroke
    calculate_core_pull_stroke,
    
    # Angle pin
    calculate_angle_pin,
    calculate_angle_pin_from_stroke,
    
    # Lifter
    calculate_lifter,
    
    # Core pull force
    calculate_core_pull_force,
    estimate_core_pull_force_simple,
    
    # Hydraulic cylinder
    calculate_hydraulic_cylinder,
    calculate_injection_force_on_core,
    
    # Unscrewing
    calculate_unscrewing_mechanism,
    
    # Slider design
    calculate_slider_design,
    
    # Utilities
    recommend_core_pull_type,
    get_core_pull_mechanisms_comparison,
    
    # Constants
    ANGLE_PIN_ANGLES,
    LIFTER_ANGLES,
    FRICTION_COEFFICIENTS_CORE,
    HYDRAULIC_PRESSURES,
    SAFETY_FACTORS,
)

__all__ = [
    # Enumerations
    "CorePullType",
    "SliderPosition", 
    "UnderCutType",
    "CylinderMountStyle",
    
    # Data classes
    "CorePullStrokeResult",
    "AnglePinResult",
    "LifterResult",
    "CorePullForceResult",
    "HydraulicCylinderResult",
    "UnscrewingResult",
    "SliderDesignResult",
    
    # Functions
    "calculate_core_pull_stroke",
    "calculate_angle_pin",
    "calculate_angle_pin_from_stroke",
    "calculate_lifter",
    "calculate_core_pull_force",
    "estimate_core_pull_force_simple",
    "calculate_hydraulic_cylinder",
    "calculate_injection_force_on_core",
    "calculate_unscrewing_mechanism",
    "calculate_slider_design",
    "recommend_core_pull_type",
    "get_core_pull_mechanisms_comparison",
    
    # Constants
    "ANGLE_PIN_ANGLES",
    "LIFTER_ANGLES",
    "FRICTION_COEFFICIENTS_CORE",
    "HYDRAULIC_PRESSURES",
    "SAFETY_FACTORS",
]
