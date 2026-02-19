"""
09_ejection_tolerances - Advanced Ejection Systems & Tolerance Standards
=========================================================================

This module provides comprehensive calculations and databases for:

1. EJECTION FORCE CALCULATIONS
   - Kazmer formula (thermal-mechanical approach)
   - Walsh formula (thin-wall specific)
   - Rule of thumb estimations
   - Safety factor considerations

2. EJECTOR PIN DESIGN
   - Standard selection (DIN 1530, DME, HASCO, MISUMI)
   - Material selection (SKD61, SKH51, H13, nitrided)
   - Sizing and count optimization

3. ADVANCED EJECTION SYSTEMS
   - Stripper plates for thin-wall parts
   - Lifters for internal undercuts
   - Sleeve ejectors
   - Air ejection systems

4. LIFTER DESIGN
   - Angle calculation from undercut requirements
   - Friction self-locking analysis
   - Travel and stroke optimization

5. TOLERANCE STANDARDS
   - DIN 16901 (legacy)
   - DIN 16742 / ISO 20457 (current)
   - Material-based tolerance groups (TG1-TG8)
   - Type A (parting line) vs Type B (same half)

6. GD&T FOR PLASTIC PARTS
   - ISO 10135 recommendations
   - Form, profile, and position tolerances
   - Part-specific control priorities

Example Usage
-------------

# Ejection force calculation
>>> from mold_engineering_knowledge import calculate_ejection_force_kazmer
>>> result = calculate_ejection_force_kazmer(
...     contact_area_cm2=50,
...     material="ABS",
...     draft_angle_deg=1.5,
...     mold_temp_C=50
... )
>>> print(f"Force: {result.total_force_kN:.2f} kN")
Force: 3.45 kN

# Lifter design
>>> from mold_engineering_knowledge import calculate_lifter_angle
>>> lifter = calculate_lifter_angle(
...     undercut_depth_mm=5.0,
...     ejector_stroke_mm=80
... )
>>> print(f"Angle: {lifter.lifter_angle_deg}°")
Angle: 5.71°

# Tolerance calculation
>>> from mold_engineering_knowledge import calculate_tolerance, DimensionType
>>> tol = calculate_tolerance(
...     dimension_mm=100,
...     material="ABS",
...     dimension_type=DimensionType.TYPE_B
... )
>>> print(f"Tolerance: ±{tol.tolerance_band_mm/2:.3f}mm")
Tolerance: ±0.285mm

# Complete system design
>>> from mold_engineering_knowledge import design_ejection_system
>>> system = design_ejection_system(
...     part_contact_area_cm2=30,
...     material="PA66_GF30",
...     draft_angle_deg=1.0,
...     wall_thickness_mm=2.5,
...     mold_temp_C=80,
...     has_undercuts=True,
...     undercut_depth_mm=3.0,
...     ejector_stroke_mm=60,
...     num_cavities=4
... )

Standards Reference
-------------------
- DIN 1530 A/AH/C/CH: Ejector pin standards
- DIN 16742: Tolerances for plastic moulded parts (Germany)
- ISO 20457: Tolerances for plastic moulded parts (International)
- ISO 10135: Drawing indications for moulded parts
- ISO 8694: Shoulder ejector pins

Author: Mold Engineering Knowledge Base
Version: 1.0.0
"""

from .ejection_tolerances_calculations import (
    # Enumerations
    EjectionSystemType,
    EjectorPinStandard,
    EjectorPinMaterial,
    ToleranceStandard,
    ToleranceSeries,
    ToleranceGroup,
    DimensionType,
    GDTSymbol,
    
    # Data classes
    EjectorPinSpec,
    EjectionForceResult,
    LifterDesignResult,
    ToleranceResult,
    StripperPlateDesign,
    
    # Databases
    FRICTION_COEFFICIENTS,
    MATERIAL_EJECTION_PROPERTIES,
    MATERIAL_TOLERANCE_GROUPS,
    TOLERANCE_VALUES_TYPE_B,
    TYPE_A_MULTIPLIER,
    STANDARD_PIN_DIAMETERS_MM,
    STANDARD_PIN_LENGTHS_MM,
    
    # Ejection force functions
    calculate_ejection_force_kazmer,
    calculate_ejection_force_walsh,
    calculate_ejection_force_rule_of_thumb,
    
    # Lifter design functions
    calculate_lifter_angle,
    calculate_lifter_travel_per_degree,
    
    # Stripper plate design
    design_stripper_plate,
    
    # Tolerance functions
    calculate_tolerance,
    calculate_tolerance_percentage,
    get_recommended_tolerances,
    estimate_mold_cavity_dimension,
    
    # Ejector pin functions
    select_ejector_pin,
    get_standard_pin_sizes,
    
    # GD&T functions
    get_gdt_recommendations,
    
    # Complete system design
    design_ejection_system,
    
    # Utility functions
    print_tolerance_table,
    print_lifter_travel_table,
)

__all__ = [
    # Enumerations
    "EjectionSystemType",
    "EjectorPinStandard",
    "EjectorPinMaterial",
    "ToleranceStandard",
    "ToleranceSeries",
    "ToleranceGroup",
    "DimensionType",
    "GDTSymbol",
    
    # Data classes
    "EjectorPinSpec",
    "EjectionForceResult",
    "LifterDesignResult",
    "ToleranceResult",
    "StripperPlateDesign",
    
    # Databases
    "FRICTION_COEFFICIENTS",
    "MATERIAL_EJECTION_PROPERTIES",
    "MATERIAL_TOLERANCE_GROUPS",
    "TOLERANCE_VALUES_TYPE_B",
    "TYPE_A_MULTIPLIER",
    "STANDARD_PIN_DIAMETERS_MM",
    "STANDARD_PIN_LENGTHS_MM",
    
    # Functions
    "calculate_ejection_force_kazmer",
    "calculate_ejection_force_walsh",
    "calculate_ejection_force_rule_of_thumb",
    "calculate_lifter_angle",
    "calculate_lifter_travel_per_degree",
    "design_stripper_plate",
    "calculate_tolerance",
    "calculate_tolerance_percentage",
    "get_recommended_tolerances",
    "estimate_mold_cavity_dimension",
    "select_ejector_pin",
    "get_standard_pin_sizes",
    "get_gdt_recommendations",
    "design_ejection_system",
    "print_tolerance_table",
    "print_lifter_travel_table",
]

__version__ = "1.0.0"
__author__ = "Mold Engineering Knowledge Base"
