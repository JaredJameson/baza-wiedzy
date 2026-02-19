"""
Batch 8: Advanced Ejection Systems & Tolerance Standards
=========================================================

Comprehensive module covering:
1. Advanced ejection force calculations (Kazmer formula, Walsh method)
2. Ejector pin design and selection (DIN, DME, HASCO, MISUMI standards)
3. Stripper plate and sleeve ejection systems
4. Lifter design with angle calculations
5. Tolerance standards (DIN 16901, DIN 16742, ISO 20457)
6. GD&T for plastic molded parts (ISO 10135)
7. Material-specific tolerance groups

Author: Mold Engineering Knowledge Base
Version: 1.0.0
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Tuple, Any
import math
import logging

logger = logging.getLogger(__name__)


# =============================================================================
# ENUMERATIONS
# =============================================================================

class EjectionSystemType(Enum):
    """Types of ejection systems in injection molds."""
    EJECTOR_PIN = "ejector_pin"
    EJECTOR_BLADE = "ejector_blade"
    EJECTOR_SLEEVE = "ejector_sleeve"
    STRIPPER_PLATE = "stripper_plate"
    STRIPPER_RING = "stripper_ring"
    AIR_EJECTION = "air_ejection"
    VALVE_EJECTOR = "valve_ejector"
    LIFTER = "lifter"
    COMBINED = "combined"


class EjectorPinStandard(Enum):
    """Ejector pin manufacturing standards."""
    DIN_1530_A = "DIN 1530 A"       # Cylindrical head, through-hardened
    DIN_1530_AH = "DIN 1530 AH"     # Cylindrical head, nitrided
    DIN_1530_C = "DIN 1530 C"       # Shoulder pin, through-hardened
    DIN_1530_CH = "DIN 1530 CH"     # Shoulder pin, nitrided (ISO 8694)
    DME_P_PIN = "DME P-Pin"         # American standard
    DME_EP_PIN = "DME EP-Pin"       # Extended length
    HASCO_Z40 = "HASCO Z40"         # Standard ejector
    HASCO_Z410 = "HASCO Z410"       # Nitrided ejector
    MISUMI_EJ = "MISUMI EJ"         # Japanese standard
    JIS_B5132 = "JIS B5132"         # Japanese industrial standard


class EjectorPinMaterial(Enum):
    """Ejector pin material types."""
    SKD61 = "SKD61"             # H13 equivalent, general purpose
    SKH51 = "SKH51"             # High-speed steel M2
    SKD11 = "SKD11"             # D2 equivalent, high wear resistance
    H13 = "H13"                 # Hot work tool steel
    M2 = "M2"                   # High-speed steel
    WS_1_2210 = "1.2210"        # 115CrV3
    WAS_1_2344 = "1.2344"       # X40CrMoV5-1 (H13)
    NITRIDED_H13 = "Nitrided H13"
    BLACK_COATED = "Black Coated"  # Self-lubricating, up to 1000°C


class ToleranceStandard(Enum):
    """Tolerance standards for plastic molded parts."""
    DIN_16901 = "DIN 16901"          # Withdrawn, but still used
    DIN_16742 = "DIN 16742"          # Current German standard
    ISO_20457 = "ISO 20457"          # International standard
    ISO_20461 = "ISO 20461"          # Linear dimensions
    GB_T_14486 = "GB/T 14486-2008"   # Chinese standard


class ToleranceSeries(Enum):
    """Production accuracy series per DIN 16742 / ISO 20457."""
    SERIES_1 = "Series 1"   # Standard/Simple production
    SERIES_2 = "Series 2"   # Accurate/Precise production  
    SERIES_3 = "Series 3"   # Precision production


class ToleranceGroup(Enum):
    """Tolerance groups based on material shrinkage behavior."""
    TG_1 = "TG1"    # 0.10 mm base (low shrinkage, filled)
    TG_2 = "TG2"    # 0.14 mm base
    TG_3 = "TG3"    # 0.20 mm base
    TG_4 = "TG4"    # 0.28 mm base
    TG_5 = "TG5"    # 0.40 mm base (ABS, PC, PS unfilled)
    TG_6 = "TG6"    # 0.56 mm base (PA, POM unfilled)
    TG_7 = "TG7"    # 0.80 mm base (PP, PE unfilled)
    TG_8 = "TG8"    # 1.10 mm base (high shrinkage)


class DimensionType(Enum):
    """Dimension types affecting tolerance."""
    TYPE_A = "Type A"   # Across parting line (larger tolerance)
    TYPE_B = "Type B"   # Same mold half (tighter tolerance)
    TYPE_W = "Type W"   # Tool-dependent (NW = non-tool)


class GDTSymbol(Enum):
    """GD&T symbols for plastic parts per ISO 10135."""
    # Form tolerances
    FLATNESS = "flatness"
    STRAIGHTNESS = "straightness"
    CIRCULARITY = "circularity"
    CYLINDRICITY = "cylindricity"
    # Profile tolerances
    PROFILE_LINE = "profile_of_line"
    PROFILE_SURFACE = "profile_of_surface"
    # Orientation tolerances
    PERPENDICULARITY = "perpendicularity"
    PARALLELISM = "parallelism"
    ANGULARITY = "angularity"
    # Location tolerances
    POSITION = "position"
    CONCENTRICITY = "concentricity"
    SYMMETRY = "symmetry"
    # Runout tolerances
    CIRCULAR_RUNOUT = "circular_runout"
    TOTAL_RUNOUT = "total_runout"


# =============================================================================
# DATA CLASSES
# =============================================================================

@dataclass
class EjectorPinSpec:
    """Specification for ejector pin."""
    standard: EjectorPinStandard
    diameter_mm: float
    length_mm: float
    head_diameter_mm: float
    head_thickness_mm: float
    material: EjectorPinMaterial
    head_hardness_hrc: float = 47.5      # HRC 45-50
    shaft_hardness_hrc: float = 60.0     # HRC 58-62
    surface_hardness_hv: Optional[float] = None  # For nitrided: HV 950+
    max_working_temp_c: float = 200.0
    tolerance_diameter_mm: float = 0.005  # ±0.005 mm typical


@dataclass
class EjectionForceResult:
    """Results from ejection force calculation."""
    total_force_N: float
    total_force_kN: float
    force_per_pin_N: float
    min_pin_count: int
    recommended_pin_count: int
    recommended_pin_diameter_mm: float
    safety_factor: float
    force_per_area_kg_cm2: float
    method: str
    warnings: List[str] = field(default_factory=list)
    details: Dict[str, Any] = field(default_factory=dict)


@dataclass
class LifterDesignResult:
    """Results from lifter design calculation."""
    lifter_angle_deg: float
    horizontal_travel_mm: float
    vertical_stroke_mm: float
    undercut_clearance_mm: float
    shrinkage_allowance_mm: float
    safety_clearance_mm: float
    total_travel_mm: float
    is_feasible: bool
    friction_check: str
    deflection_mm: Optional[float] = None
    recommended_material: str = "SKD61 (HRC 50-52)"
    warnings: List[str] = field(default_factory=list)


@dataclass
class ToleranceResult:
    """Results from tolerance calculation."""
    nominal_dimension_mm: float
    tolerance_band_mm: float
    upper_deviation_mm: float
    lower_deviation_mm: float
    tolerance_grade: ToleranceGroup
    dimension_type: DimensionType
    series: ToleranceSeries
    standard: ToleranceStandard
    achievable_cpk: float
    notes: List[str] = field(default_factory=list)


@dataclass
class StripperPlateDesign:
    """Stripper plate design parameters."""
    plate_thickness_mm: float
    travel_stroke_mm: float
    contact_area_mm2: float
    ejection_force_N: float
    material: str
    clearance_to_core_mm: float
    actuation_method: str  # "machine_ejector", "hydraulic", "spring"
    maintenance_interval_hours: float = 48.0
    tolerances: Dict[str, float] = field(default_factory=dict)


# =============================================================================
# MATERIAL FRICTION AND PROPERTIES DATABASE
# =============================================================================

# Coefficient of friction for plastic on steel
FRICTION_COEFFICIENTS: Dict[str, Dict[str, float]] = {
    # Material: {static, kinetic}
    "ABS": {"static": 0.45, "kinetic": 0.35, "mold_release": 0.25},
    "PA6": {"static": 0.35, "kinetic": 0.25, "mold_release": 0.18},
    "PA66": {"static": 0.38, "kinetic": 0.28, "mold_release": 0.20},
    "PA66_GF30": {"static": 0.42, "kinetic": 0.32, "mold_release": 0.22},
    "PC": {"static": 0.50, "kinetic": 0.40, "mold_release": 0.28},
    "PC_ABS": {"static": 0.48, "kinetic": 0.38, "mold_release": 0.26},
    "POM": {"static": 0.25, "kinetic": 0.18, "mold_release": 0.12},
    "PP": {"static": 0.30, "kinetic": 0.22, "mold_release": 0.15},
    "PP_GF30": {"static": 0.40, "kinetic": 0.30, "mold_release": 0.20},
    "PE_HD": {"static": 0.28, "kinetic": 0.20, "mold_release": 0.14},
    "PE_LD": {"static": 0.32, "kinetic": 0.24, "mold_release": 0.16},
    "PS": {"static": 0.42, "kinetic": 0.32, "mold_release": 0.22},
    "PMMA": {"static": 0.55, "kinetic": 0.45, "mold_release": 0.32},
    "PBT": {"static": 0.38, "kinetic": 0.28, "mold_release": 0.20},
    "PBT_GF30": {"static": 0.45, "kinetic": 0.35, "mold_release": 0.25},
    "PET": {"static": 0.40, "kinetic": 0.30, "mold_release": 0.22},
    "PPE_PS": {"static": 0.48, "kinetic": 0.38, "mold_release": 0.26},
    "TPU": {"static": 0.60, "kinetic": 0.50, "mold_release": 0.35},
    "TPE": {"static": 0.55, "kinetic": 0.45, "mold_release": 0.32},
    "PEEK": {"static": 0.35, "kinetic": 0.25, "mold_release": 0.18},
    "PPS": {"static": 0.38, "kinetic": 0.28, "mold_release": 0.20},
    "LCP": {"static": 0.30, "kinetic": 0.22, "mold_release": 0.15},
}

# Material properties for ejection force calculation
MATERIAL_EJECTION_PROPERTIES: Dict[str, Dict[str, float]] = {
    # Material: {E_modulus_MPa, poisson_ratio, thermal_expansion_1/K, softening_temp_C}
    "ABS": {
        "E_modulus_MPa": 2300,
        "poisson_ratio": 0.35,
        "thermal_expansion": 8.8e-5,
        "softening_temp_C": 100,
        "ejection_temp_C": 70
    },
    "PA6": {
        "E_modulus_MPa": 2800,
        "poisson_ratio": 0.35,
        "thermal_expansion": 8.0e-5,
        "softening_temp_C": 180,
        "ejection_temp_C": 80
    },
    "PA66": {
        "E_modulus_MPa": 3000,
        "poisson_ratio": 0.35,
        "thermal_expansion": 8.0e-5,
        "softening_temp_C": 200,
        "ejection_temp_C": 85
    },
    "PA66_GF30": {
        "E_modulus_MPa": 8500,
        "poisson_ratio": 0.38,
        "thermal_expansion": 3.5e-5,
        "softening_temp_C": 210,
        "ejection_temp_C": 100
    },
    "PC": {
        "E_modulus_MPa": 2400,
        "poisson_ratio": 0.37,
        "thermal_expansion": 6.5e-5,
        "softening_temp_C": 145,
        "ejection_temp_C": 90
    },
    "POM": {
        "E_modulus_MPa": 3100,
        "poisson_ratio": 0.35,
        "thermal_expansion": 10.0e-5,
        "softening_temp_C": 160,
        "ejection_temp_C": 90
    },
    "PP": {
        "E_modulus_MPa": 1500,
        "poisson_ratio": 0.40,
        "thermal_expansion": 15.0e-5,
        "softening_temp_C": 130,
        "ejection_temp_C": 60
    },
    "PP_GF30": {
        "E_modulus_MPa": 6000,
        "poisson_ratio": 0.38,
        "thermal_expansion": 5.0e-5,
        "softening_temp_C": 150,
        "ejection_temp_C": 80
    },
    "PE_HD": {
        "E_modulus_MPa": 1000,
        "poisson_ratio": 0.42,
        "thermal_expansion": 20.0e-5,
        "softening_temp_C": 110,
        "ejection_temp_C": 50
    },
    "PS": {
        "E_modulus_MPa": 3000,
        "poisson_ratio": 0.35,
        "thermal_expansion": 7.0e-5,
        "softening_temp_C": 95,
        "ejection_temp_C": 60
    },
    "PMMA": {
        "E_modulus_MPa": 3300,
        "poisson_ratio": 0.37,
        "thermal_expansion": 7.0e-5,
        "softening_temp_C": 105,
        "ejection_temp_C": 75
    },
    "PBT": {
        "E_modulus_MPa": 2600,
        "poisson_ratio": 0.37,
        "thermal_expansion": 7.0e-5,
        "softening_temp_C": 200,
        "ejection_temp_C": 80
    },
    "PBT_GF30": {
        "E_modulus_MPa": 9500,
        "poisson_ratio": 0.40,
        "thermal_expansion": 3.0e-5,
        "softening_temp_C": 210,
        "ejection_temp_C": 100
    },
    "PEEK": {
        "E_modulus_MPa": 3700,
        "poisson_ratio": 0.38,
        "thermal_expansion": 5.0e-5,
        "softening_temp_C": 280,
        "ejection_temp_C": 150
    },
}

# Tolerance groups per DIN 16901 / ISO 20457 material assignment
MATERIAL_TOLERANCE_GROUPS: Dict[str, Dict[str, ToleranceGroup]] = {
    # Material: {series_1, series_2, precision}
    "ABS": {"series_1": ToleranceGroup.TG_5, "series_2": ToleranceGroup.TG_4, "precision": ToleranceGroup.TG_3},
    "ABS_GF": {"series_1": ToleranceGroup.TG_4, "series_2": ToleranceGroup.TG_3, "precision": ToleranceGroup.TG_2},
    "PA6": {"series_1": ToleranceGroup.TG_6, "series_2": ToleranceGroup.TG_5, "precision": ToleranceGroup.TG_4},
    "PA66": {"series_1": ToleranceGroup.TG_6, "series_2": ToleranceGroup.TG_5, "precision": ToleranceGroup.TG_4},
    "PA_GF": {"series_1": ToleranceGroup.TG_5, "series_2": ToleranceGroup.TG_4, "precision": ToleranceGroup.TG_3},
    "PC": {"series_1": ToleranceGroup.TG_5, "series_2": ToleranceGroup.TG_4, "precision": ToleranceGroup.TG_3},
    "PC_GF": {"series_1": ToleranceGroup.TG_4, "series_2": ToleranceGroup.TG_3, "precision": ToleranceGroup.TG_2},
    "POM": {"series_1": ToleranceGroup.TG_6, "series_2": ToleranceGroup.TG_5, "precision": ToleranceGroup.TG_4},
    "PP": {"series_1": ToleranceGroup.TG_7, "series_2": ToleranceGroup.TG_6, "precision": ToleranceGroup.TG_5},
    "PP_GF": {"series_1": ToleranceGroup.TG_5, "series_2": ToleranceGroup.TG_4, "precision": ToleranceGroup.TG_3},
    "PE": {"series_1": ToleranceGroup.TG_7, "series_2": ToleranceGroup.TG_6, "precision": ToleranceGroup.TG_5},
    "PS": {"series_1": ToleranceGroup.TG_5, "series_2": ToleranceGroup.TG_4, "precision": ToleranceGroup.TG_3},
    "PMMA": {"series_1": ToleranceGroup.TG_5, "series_2": ToleranceGroup.TG_4, "precision": ToleranceGroup.TG_3},
    "PBT": {"series_1": ToleranceGroup.TG_6, "series_2": ToleranceGroup.TG_5, "precision": ToleranceGroup.TG_4},
    "PBT_GF": {"series_1": ToleranceGroup.TG_5, "series_2": ToleranceGroup.TG_4, "precision": ToleranceGroup.TG_3},
    "PEEK": {"series_1": ToleranceGroup.TG_5, "series_2": ToleranceGroup.TG_4, "precision": ToleranceGroup.TG_3},
    "PPS": {"series_1": ToleranceGroup.TG_5, "series_2": ToleranceGroup.TG_4, "precision": ToleranceGroup.TG_3},
    "LCP": {"series_1": ToleranceGroup.TG_4, "series_2": ToleranceGroup.TG_3, "precision": ToleranceGroup.TG_2},
}

# Tolerance values per group and dimension range (mm)
# Format: {ToleranceGroup: {(min_dim, max_dim): tolerance_mm}}
TOLERANCE_VALUES_TYPE_B: Dict[ToleranceGroup, Dict[Tuple[float, float], float]] = {
    ToleranceGroup.TG_1: {
        (0, 3): 0.10, (3, 6): 0.12, (6, 10): 0.14, (10, 18): 0.16,
        (18, 30): 0.18, (30, 50): 0.20, (50, 80): 0.24, (80, 120): 0.28,
        (120, 180): 0.32, (180, 250): 0.38, (250, 315): 0.44, (315, 400): 0.50
    },
    ToleranceGroup.TG_2: {
        (0, 3): 0.14, (3, 6): 0.16, (6, 10): 0.20, (10, 18): 0.22,
        (18, 30): 0.26, (30, 50): 0.28, (50, 80): 0.34, (80, 120): 0.40,
        (120, 180): 0.46, (180, 250): 0.54, (250, 315): 0.62, (315, 400): 0.72
    },
    ToleranceGroup.TG_3: {
        (0, 3): 0.20, (3, 6): 0.22, (6, 10): 0.28, (10, 18): 0.32,
        (18, 30): 0.36, (30, 50): 0.40, (50, 80): 0.48, (80, 120): 0.56,
        (120, 180): 0.66, (180, 250): 0.78, (250, 315): 0.90, (315, 400): 1.02
    },
    ToleranceGroup.TG_4: {
        (0, 3): 0.28, (3, 6): 0.32, (6, 10): 0.40, (10, 18): 0.44,
        (18, 30): 0.52, (30, 50): 0.56, (50, 80): 0.68, (80, 120): 0.80,
        (120, 180): 0.94, (180, 250): 1.10, (250, 315): 1.26, (315, 400): 1.44
    },
    ToleranceGroup.TG_5: {
        (0, 3): 0.40, (3, 6): 0.44, (6, 10): 0.56, (10, 18): 0.64,
        (18, 30): 0.74, (30, 50): 0.80, (50, 80): 0.96, (80, 120): 1.14,
        (120, 180): 1.32, (180, 250): 1.56, (250, 315): 1.80, (315, 400): 2.04
    },
    ToleranceGroup.TG_6: {
        (0, 3): 0.56, (3, 6): 0.64, (6, 10): 0.80, (10, 18): 0.90,
        (18, 30): 1.04, (30, 50): 1.14, (50, 80): 1.36, (80, 120): 1.60,
        (120, 180): 1.88, (180, 250): 2.20, (250, 315): 2.54, (315, 400): 2.90
    },
    ToleranceGroup.TG_7: {
        (0, 3): 0.80, (3, 6): 0.90, (6, 10): 1.14, (10, 18): 1.28,
        (18, 30): 1.48, (30, 50): 1.60, (50, 80): 1.92, (80, 120): 2.26,
        (120, 180): 2.66, (180, 250): 3.12, (250, 315): 3.60, (315, 400): 4.10
    },
    ToleranceGroup.TG_8: {
        (0, 3): 1.10, (3, 6): 1.28, (6, 10): 1.60, (10, 18): 1.80,
        (18, 30): 2.08, (30, 50): 2.26, (50, 80): 2.72, (80, 120): 3.20,
        (120, 180): 3.76, (180, 250): 4.40, (250, 315): 5.08, (315, 400): 5.80
    },
}

# Type A tolerances (across parting line) are typically 1.4-1.6× Type B
TYPE_A_MULTIPLIER = 1.5


# Standard ejector pin diameters (mm) per DIN/ISO
STANDARD_PIN_DIAMETERS_MM = [
    0.8, 1.0, 1.2, 1.5, 1.6, 1.8, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0,
    5.5, 6.0, 6.5, 7.0, 8.0, 9.0, 10.0, 11.0, 12.0, 13.0, 14.0, 15.0,
    16.0, 18.0, 20.0, 22.0, 25.0, 28.0, 30.0, 32.0, 35.0, 40.0
]

# Standard ejector pin lengths (mm)
STANDARD_PIN_LENGTHS_MM = [
    50, 63, 71, 80, 90, 100, 112, 125, 140, 160, 180, 200, 224, 250,
    280, 315, 355, 400, 450, 500
]


# =============================================================================
# EJECTION FORCE CALCULATION FUNCTIONS
# =============================================================================

def calculate_ejection_force_kazmer(
    contact_area_cm2: float,
    material: str,
    draft_angle_deg: float,
    mold_temp_C: float,
    use_mold_release: bool = False
) -> EjectionForceResult:
    """
    Calculate ejection force using Kazmer formula.
    
    F = μ × cos(α) × E × β × ΔT × A
    
    Where:
        μ = coefficient of friction
        α = draft angle
        E = Young's modulus
        β = thermal expansion coefficient
        ΔT = temperature difference (softening - ejection)
        A = contact area
    
    Args:
        contact_area_cm2: Total contact area between part and core (cm²)
        material: Material name from database
        draft_angle_deg: Draft angle in degrees
        mold_temp_C: Mold temperature in °C
        use_mold_release: Whether mold release agent is used
        
    Returns:
        EjectionForceResult with calculated values
    """
    warnings = []
    
    # Get material properties
    if material not in MATERIAL_EJECTION_PROPERTIES:
        material_key = "ABS"  # Default
        warnings.append(f"Material '{material}' not in database, using ABS properties")
    else:
        material_key = material
    
    props = MATERIAL_EJECTION_PROPERTIES[material_key]
    
    # Get friction coefficient
    friction_key = material.split("_")[0] if "_" in material else material
    if friction_key not in FRICTION_COEFFICIENTS:
        friction_key = "ABS"
        warnings.append(f"Friction data not found for material, using ABS")
    
    friction_data = FRICTION_COEFFICIENTS[friction_key]
    
    if use_mold_release:
        friction = friction_data["mold_release"]
    else:
        friction = friction_data["static"]
    
    # Calculate parameters
    E_modulus_Pa = props["E_modulus_MPa"] * 1e6  # Convert to Pa
    thermal_exp = props["thermal_expansion"]
    softening_temp = props["softening_temp_C"]
    ejection_temp = props["ejection_temp_C"]
    
    # Temperature difference
    delta_T = softening_temp - mold_temp_C
    if delta_T < 0:
        delta_T = softening_temp - ejection_temp
        warnings.append(f"Mold temp higher than softening temp, using default ΔT")
    
    # Convert draft angle to radians
    draft_rad = math.radians(draft_angle_deg)
    
    # Contact area in m²
    area_m2 = contact_area_cm2 * 1e-4
    
    # Kazmer formula: F = μ × cos(α) × E × β × ΔT × A
    force_N = friction * math.cos(draft_rad) * E_modulus_Pa * thermal_exp * delta_T * area_m2
    
    # Apply safety factor for vacuum and other effects
    # Rule of thumb: actual force is 1.5-2× calculated
    safety_factor = 1.75
    force_N_safe = force_N * safety_factor
    
    # Check against rule of thumb (2.5-3 kg/cm²)
    force_kg_cm2 = force_N_safe / (9.81 * contact_area_cm2)
    rule_of_thumb_kg_cm2 = 2.75  # Average
    
    if force_kg_cm2 < 1.5:
        warnings.append(f"Calculated force ({force_kg_cm2:.2f} kg/cm²) lower than typical minimum")
    elif force_kg_cm2 > 5.0:
        warnings.append(f"Calculated force ({force_kg_cm2:.2f} kg/cm²) higher than typical maximum")
    
    # Recommend pin configuration
    recommended_pin_diameter, min_pins, recommended_pins = _recommend_pin_configuration(
        force_N_safe, contact_area_cm2
    )
    
    return EjectionForceResult(
        total_force_N=force_N_safe,
        total_force_kN=force_N_safe / 1000,
        force_per_pin_N=force_N_safe / recommended_pins,
        min_pin_count=min_pins,
        recommended_pin_count=recommended_pins,
        recommended_pin_diameter_mm=recommended_pin_diameter,
        safety_factor=safety_factor,
        force_per_area_kg_cm2=force_kg_cm2,
        method="Kazmer Formula",
        warnings=warnings,
        details={
            "friction_coefficient": friction,
            "E_modulus_MPa": props["E_modulus_MPa"],
            "thermal_expansion": thermal_exp,
            "delta_T_C": delta_T,
            "draft_angle_deg": draft_angle_deg,
            "base_force_N": force_N
        }
    )


def calculate_ejection_force_walsh(
    contact_area_cm2: float,
    material: str,
    wall_thickness_mm: float,
    projected_perimeter_cm: float,
    mold_temp_C: float,
    softening_temp_C: Optional[float] = None
) -> EjectionForceResult:
    """
    Calculate ejection force using Walsh formula (for thin-walled parts).
    
    Fp = (E × A × μ × α × ΔT) / (d/t × (1 - ν²) + 1)
    
    Where:
        E = Young's modulus
        A = contact area
        μ = friction coefficient
        α = thermal expansion coefficient
        ΔT = temperature difference
        d = equivalent diameter (perimeter/π)
        t = wall thickness
        ν = Poisson's ratio
    
    Args:
        contact_area_cm2: Contact area in cm²
        material: Material name
        wall_thickness_mm: Average wall thickness in mm
        projected_perimeter_cm: Projected perimeter of part in cm
        mold_temp_C: Mold temperature in °C
        softening_temp_C: Optional override for softening temperature
        
    Returns:
        EjectionForceResult with calculated values
    """
    warnings = []
    
    # Get material properties
    if material not in MATERIAL_EJECTION_PROPERTIES:
        material_key = "ABS"
        warnings.append(f"Material '{material}' not in database, using ABS")
    else:
        material_key = material
    
    props = MATERIAL_EJECTION_PROPERTIES[material_key]
    
    # Get friction
    friction_key = material.split("_")[0] if "_" in material else material
    if friction_key not in FRICTION_COEFFICIENTS:
        friction_key = "ABS"
    
    friction = FRICTION_COEFFICIENTS[friction_key]["static"]
    
    # Parameters
    E = props["E_modulus_MPa"] * 1e4  # Convert to N/cm²
    nu = props["poisson_ratio"]
    alpha = props["thermal_expansion"]
    
    soft_temp = softening_temp_C if softening_temp_C else props["softening_temp_C"]
    delta_T = soft_temp - mold_temp_C
    
    # Convert units
    A = contact_area_cm2
    t = wall_thickness_mm / 10  # Convert to cm
    d = projected_perimeter_cm / math.pi  # Equivalent diameter
    
    # Walsh formula
    denominator = (d / t) * (1 - nu**2) + 1
    force_N = (E * A * friction * alpha * delta_T) / denominator
    
    # Safety factors
    safety_factor = 1.5
    force_N_safe = force_N * safety_factor
    
    force_kg_cm2 = force_N_safe / (9.81 * contact_area_cm2)
    
    # Pin recommendations
    recommended_pin_diameter, min_pins, recommended_pins = _recommend_pin_configuration(
        force_N_safe, contact_area_cm2
    )
    
    return EjectionForceResult(
        total_force_N=force_N_safe,
        total_force_kN=force_N_safe / 1000,
        force_per_pin_N=force_N_safe / recommended_pins,
        min_pin_count=min_pins,
        recommended_pin_count=recommended_pins,
        recommended_pin_diameter_mm=recommended_pin_diameter,
        safety_factor=safety_factor,
        force_per_area_kg_cm2=force_kg_cm2,
        method="Walsh Formula (Thin-Wall)",
        warnings=warnings,
        details={
            "friction_coefficient": friction,
            "poisson_ratio": nu,
            "equivalent_diameter_cm": d,
            "wall_thickness_cm": t,
            "delta_T_C": delta_T
        }
    )


def calculate_ejection_force_rule_of_thumb(
    contact_area_cm2: float,
    force_per_area_kg_cm2: float = 2.75,
    spring_return: bool = True
) -> EjectionForceResult:
    """
    Quick ejection force estimate using rule of thumb.
    
    Industry standard: 2.5-3 kg/cm² contact area
    
    Args:
        contact_area_cm2: Contact area in cm²
        force_per_area_kg_cm2: Force per unit area (default 2.75 kg/cm²)
        spring_return: Whether ejector system uses spring return
        
    Returns:
        EjectionForceResult with estimated values
    """
    # Base force
    base_force_kg = contact_area_cm2 * force_per_area_kg_cm2
    base_force_N = base_force_kg * 9.81
    
    # Factor for system type
    if spring_return:
        system_factor = 1.5  # Spring return systems need more force
    else:
        system_factor = 1.25  # Non-spring systems
    
    total_force_N = base_force_N * system_factor
    
    recommended_pin_diameter, min_pins, recommended_pins = _recommend_pin_configuration(
        total_force_N, contact_area_cm2
    )
    
    return EjectionForceResult(
        total_force_N=total_force_N,
        total_force_kN=total_force_N / 1000,
        force_per_pin_N=total_force_N / recommended_pins,
        min_pin_count=min_pins,
        recommended_pin_count=recommended_pins,
        recommended_pin_diameter_mm=recommended_pin_diameter,
        safety_factor=system_factor,
        force_per_area_kg_cm2=force_per_area_kg_cm2 * system_factor,
        method="Rule of Thumb",
        warnings=[],
        details={
            "base_force_kg_cm2": force_per_area_kg_cm2,
            "system_factor": system_factor,
            "spring_return": spring_return
        }
    )


def _recommend_pin_configuration(
    total_force_N: float,
    contact_area_cm2: float
) -> Tuple[float, int, int]:
    """
    Recommend ejector pin diameter and count.
    
    Returns:
        Tuple of (recommended_diameter_mm, min_pin_count, recommended_pin_count)
    """
    # Maximum stress on ejector pin (MPa)
    # For SKD61/H13: yield ~1400 MPa, use ~200 MPa working stress
    max_stress_MPa = 200
    
    # Calculate minimum pin area needed
    min_total_area_mm2 = total_force_N / (max_stress_MPa * 1e6) * 1e6
    
    # Start with standard pin sizes and find optimal
    for diameter in STANDARD_PIN_DIAMETERS_MM:
        pin_area_mm2 = math.pi * (diameter / 2) ** 2
        
        # Check if diameter is appropriate for contact area
        # Rule: pin diameter should be 3-10% of equivalent part diameter
        equiv_diameter_mm = math.sqrt(contact_area_cm2 * 100 * 4 / math.pi)
        
        if diameter < 0.03 * equiv_diameter_mm:
            continue  # Pin too small
        if diameter > 0.15 * equiv_diameter_mm:
            break  # Pin too large
        
        # Calculate number of pins needed
        min_pins = max(4, math.ceil(min_total_area_mm2 / pin_area_mm2))
        
        # Recommended: add 20-50% more pins for safety
        recommended_pins = max(min_pins, int(min_pins * 1.3))
        
        # Ensure even distribution (prefer 4, 6, 8, etc.)
        if recommended_pins % 2 != 0:
            recommended_pins += 1
        
        return diameter, min_pins, recommended_pins
    
    # Default fallback
    return 6.0, 4, 6


# =============================================================================
# LIFTER DESIGN FUNCTIONS
# =============================================================================

def calculate_lifter_angle(
    undercut_depth_mm: float,
    ejector_stroke_mm: float,
    shrinkage_percent: float = 1.5,
    clearance_mm: float = 2.0,
    part_width_from_center_mm: float = 0.0
) -> LifterDesignResult:
    """
    Calculate optimal lifter angle and validate design.
    
    The lifter must travel far enough to clear:
    - Undercut depth
    - Shrinkage allowance
    - Safety clearance
    
    Args:
        undercut_depth_mm: Depth of undercut feature in mm
        ejector_stroke_mm: Available ejector stroke in mm
        shrinkage_percent: Material shrinkage percentage
        clearance_mm: Additional clearance for safe ejection
        part_width_from_center_mm: Distance from center to undercut (for shrinkage calc)
        
    Returns:
        LifterDesignResult with angle and validation
    """
    warnings = []
    
    # Calculate shrinkage allowance
    if part_width_from_center_mm > 0:
        shrinkage_allowance = part_width_from_center_mm * (shrinkage_percent / 100) * 2
    else:
        shrinkage_allowance = undercut_depth_mm * (shrinkage_percent / 100) * 2
    
    # Total horizontal travel needed
    total_travel_mm = undercut_depth_mm + shrinkage_allowance + clearance_mm
    
    # Calculate angle
    # tan(θ) = horizontal_travel / vertical_stroke
    angle_rad = math.atan(total_travel_mm / ejector_stroke_mm)
    angle_deg = math.degrees(angle_rad)
    
    # Check feasibility
    is_feasible = True
    friction_check = "OK"
    
    # Maximum practical angle is 15-18° due to friction self-locking
    if angle_deg > 18:
        warnings.append(f"Angle {angle_deg:.1f}° exceeds max 18° - risk of friction lock")
        friction_check = "HIGH RISK - Friction self-locking likely"
        is_feasible = False
    elif angle_deg > 15:
        warnings.append(f"Angle {angle_deg:.1f}° near limit - consider longer stroke")
        friction_check = "CAUTION - Near friction limit"
    elif angle_deg > 11:
        warnings.append(f"Angle {angle_deg:.1f}° above standard max 11° - verify design")
        friction_check = "ACCEPTABLE with verification"
    
    # Minimum 3° for shut-off
    if angle_deg < 3:
        warnings.append(f"Angle {angle_deg:.1f}° below minimum 3° shut-off")
        friction_check = "TOO LOW - Insufficient shut-off"
        is_feasible = False
    
    # Estimate deflection (simplified)
    # Assuming lifter as cantilever beam
    lifter_length_mm = ejector_stroke_mm / math.cos(angle_rad)
    # Typical lifter: 10mm wide × 15mm deep cross section
    typical_width = 10  # mm
    typical_depth = 15  # mm
    moment_of_inertia = (typical_width * typical_depth**3) / 12  # mm^4
    E_steel = 210000  # MPa
    
    # Assume 500N lateral force
    lateral_force = 500  # N
    deflection = (lateral_force * lifter_length_mm**3) / (3 * E_steel * moment_of_inertia)
    
    if deflection > 0.1:
        warnings.append(f"Estimated deflection {deflection:.3f}mm may cause binding")
    
    return LifterDesignResult(
        lifter_angle_deg=round(angle_deg, 2),
        horizontal_travel_mm=round(total_travel_mm, 3),
        vertical_stroke_mm=ejector_stroke_mm,
        undercut_clearance_mm=undercut_depth_mm,
        shrinkage_allowance_mm=round(shrinkage_allowance, 3),
        safety_clearance_mm=clearance_mm,
        total_travel_mm=round(total_travel_mm, 3),
        is_feasible=is_feasible,
        friction_check=friction_check,
        deflection_mm=round(deflection, 4),
        warnings=warnings
    )


def calculate_lifter_travel_per_degree(ejector_stroke_mm: float) -> Dict[int, float]:
    """
    Calculate horizontal travel for each degree of lifter angle.
    
    Rule: 1° travels approximately 0.017" (0.43mm) per inch (25.4mm) of stroke
    
    Args:
        ejector_stroke_mm: Available ejector stroke in mm
        
    Returns:
        Dictionary of {angle_degrees: horizontal_travel_mm}
    """
    result = {}
    
    for angle in range(1, 21):
        travel = ejector_stroke_mm * math.tan(math.radians(angle))
        result[angle] = round(travel, 3)
    
    return result


# =============================================================================
# STRIPPER PLATE DESIGN
# =============================================================================

def design_stripper_plate(
    part_perimeter_mm: float,
    wall_thickness_mm: float,
    ejection_force_N: float,
    core_diameter_mm: float,
    material: str = "P20"
) -> StripperPlateDesign:
    """
    Design stripper plate parameters.
    
    Args:
        part_perimeter_mm: Perimeter of part at ejection contact
        wall_thickness_mm: Part wall thickness
        ejection_force_N: Required ejection force
        core_diameter_mm: Core diameter the plate surrounds
        material: Plate material (P20, H13, D2, S420)
        
    Returns:
        StripperPlateDesign with specifications
    """
    # Contact area
    contact_area_mm2 = part_perimeter_mm * wall_thickness_mm
    
    # Plate thickness (rule: 0.5-1.0 × ejection stroke, min 15mm)
    min_thickness = 15
    estimated_stroke = max(20, wall_thickness_mm * 3)
    plate_thickness = max(min_thickness, estimated_stroke * 0.7)
    
    # Clearance to core (tight: 0.01-0.02mm per side)
    clearance = 0.015
    
    # Travel stroke (1.5-2× wall thickness typically)
    travel_stroke = wall_thickness_mm * 2
    
    # Actuation method based on force
    if ejection_force_N < 5000:
        actuation = "machine_ejector"
    elif ejection_force_N < 20000:
        actuation = "hydraulic_single"
    else:
        actuation = "hydraulic_dual"
    
    # Material selection
    material_grades = {
        "P20": {"hardness": "30-34 HRC", "temp_max": 200},
        "H13": {"hardness": "48-52 HRC", "temp_max": 300},
        "D2": {"hardness": "58-62 HRC", "temp_max": 150},
        "420SS": {"hardness": "48-52 HRC", "temp_max": 250}
    }
    
    tolerances = {
        "plate_flatness_mm": 0.02,
        "core_clearance_mm": clearance,
        "parallelism_mm": 0.01,
        "surface_finish_Ra": 0.4
    }
    
    return StripperPlateDesign(
        plate_thickness_mm=round(plate_thickness, 1),
        travel_stroke_mm=round(travel_stroke, 1),
        contact_area_mm2=round(contact_area_mm2, 2),
        ejection_force_N=ejection_force_N,
        material=material,
        clearance_to_core_mm=clearance,
        actuation_method=actuation,
        maintenance_interval_hours=48.0,
        tolerances=tolerances
    )


# =============================================================================
# TOLERANCE CALCULATION FUNCTIONS
# =============================================================================

def calculate_tolerance(
    dimension_mm: float,
    material: str,
    dimension_type: DimensionType = DimensionType.TYPE_B,
    series: ToleranceSeries = ToleranceSeries.SERIES_1,
    standard: ToleranceStandard = ToleranceStandard.ISO_20457
) -> ToleranceResult:
    """
    Calculate tolerance for a given dimension per ISO 20457 / DIN 16742.
    
    Args:
        dimension_mm: Nominal dimension in mm
        material: Material name
        dimension_type: TYPE_A (across parting) or TYPE_B (same half)
        series: Production series (1=standard, 2=accurate, 3=precision)
        standard: Tolerance standard to apply
        
    Returns:
        ToleranceResult with tolerance values
    """
    notes = []
    
    # Get material tolerance group
    material_key = material.upper().replace("-", "_").replace(" ", "_")
    
    # Try to find in database
    if material_key in MATERIAL_TOLERANCE_GROUPS:
        groups = MATERIAL_TOLERANCE_GROUPS[material_key]
    else:
        # Try partial match
        for key in MATERIAL_TOLERANCE_GROUPS:
            if material_key.startswith(key) or key.startswith(material_key):
                groups = MATERIAL_TOLERANCE_GROUPS[key]
                notes.append(f"Using tolerance data for {key}")
                break
        else:
            # Default to TG5 (medium)
            groups = {"series_1": ToleranceGroup.TG_5, "series_2": ToleranceGroup.TG_4, "precision": ToleranceGroup.TG_3}
            notes.append("Material not in database, using default TG5")
    
    # Select group based on series
    if series == ToleranceSeries.SERIES_1:
        tolerance_group = groups["series_1"]
    elif series == ToleranceSeries.SERIES_2:
        tolerance_group = groups["series_2"]
    else:
        tolerance_group = groups["precision"]
    
    # Get base tolerance from table
    tolerance_table = TOLERANCE_VALUES_TYPE_B.get(tolerance_group, {})
    
    base_tolerance = None
    for (min_dim, max_dim), tol in tolerance_table.items():
        if min_dim <= dimension_mm < max_dim:
            base_tolerance = tol
            break
    
    if base_tolerance is None:
        # Extrapolate for larger dimensions
        base_tolerance = dimension_mm * 0.005  # 0.5% rule of thumb
        notes.append("Dimension outside standard range, using 0.5% rule")
    
    # Apply Type A multiplier if across parting line
    if dimension_type == DimensionType.TYPE_A:
        tolerance_band = base_tolerance * TYPE_A_MULTIPLIER
        notes.append(f"Type A: tolerance increased by {TYPE_A_MULTIPLIER}×")
    else:
        tolerance_band = base_tolerance
    
    # Calculate deviations (symmetric)
    upper_deviation = tolerance_band / 2
    lower_deviation = -tolerance_band / 2
    
    # Estimate achievable Cpk
    # Assuming process capability = tolerance / 6σ
    # For injection molding, typical σ ≈ tolerance / 8 for capable process
    achievable_cpk = tolerance_band / (6 * (tolerance_band / 8))  # Simplified
    achievable_cpk = min(2.0, max(0.5, achievable_cpk))
    
    return ToleranceResult(
        nominal_dimension_mm=dimension_mm,
        tolerance_band_mm=round(tolerance_band, 3),
        upper_deviation_mm=round(upper_deviation, 3),
        lower_deviation_mm=round(lower_deviation, 3),
        tolerance_grade=tolerance_group,
        dimension_type=dimension_type,
        series=series,
        standard=standard,
        achievable_cpk=round(achievable_cpk, 2),
        notes=notes
    )


def calculate_tolerance_percentage(
    dimension_mm: float,
    tolerance_mm: float
) -> float:
    """
    Calculate tolerance as percentage of dimension (POT).
    
    POT = (Tolerance / Dimension) × 100
    
    Higher POT = easier to achieve in production
    Minimum practical POT ≈ 0.3-0.5% for injection molding
    
    Args:
        dimension_mm: Nominal dimension
        tolerance_mm: Total tolerance band (±)
        
    Returns:
        Percentage of tolerance from dimension
    """
    if dimension_mm == 0:
        return 0.0
    
    return (tolerance_mm * 2 / dimension_mm) * 100


def get_recommended_tolerances(
    material: str,
    dimension_mm: float
) -> Dict[str, ToleranceResult]:
    """
    Get recommended tolerances for all series.
    
    Args:
        material: Material name
        dimension_mm: Nominal dimension
        
    Returns:
        Dictionary with tolerances for each series and type
    """
    results = {}
    
    for series in ToleranceSeries:
        for dim_type in [DimensionType.TYPE_A, DimensionType.TYPE_B]:
            key = f"{series.value}_{dim_type.value}"
            results[key] = calculate_tolerance(
                dimension_mm=dimension_mm,
                material=material,
                dimension_type=dim_type,
                series=series
            )
    
    return results


def estimate_mold_cavity_dimension(
    part_dimension_mm: float,
    shrinkage_percent: float,
    tolerance_mm: float
) -> Dict[str, float]:
    """
    Calculate mold cavity dimension accounting for shrinkage.
    
    Cavity = Part_Dimension / (1 - Shrinkage)
    
    Args:
        part_dimension_mm: Desired part dimension
        shrinkage_percent: Expected shrinkage (%)
        tolerance_mm: Part tolerance (±)
        
    Returns:
        Dict with cavity dimensions and ranges
    """
    shrinkage_factor = shrinkage_percent / 100
    
    # Nominal cavity dimension
    cavity_nominal = part_dimension_mm / (1 - shrinkage_factor)
    
    # Cavity for min/max part dimensions
    part_max = part_dimension_mm + tolerance_mm
    part_min = part_dimension_mm - tolerance_mm
    
    # Shrinkage variation typically ±10-15% of nominal shrinkage
    shrinkage_variation = 0.15
    shrink_max = shrinkage_factor * (1 + shrinkage_variation)
    shrink_min = shrinkage_factor * (1 - shrinkage_variation)
    
    return {
        "cavity_nominal_mm": round(cavity_nominal, 4),
        "cavity_for_part_max_mm": round(part_max / (1 - shrinkage_factor), 4),
        "cavity_for_part_min_mm": round(part_min / (1 - shrinkage_factor), 4),
        "shrinkage_allowance_mm": round(cavity_nominal - part_dimension_mm, 4),
        "cavity_tolerance_mm": round((part_max - part_min) / (1 - shrinkage_factor) / 2, 4),
        "shrinkage_range_percent": f"{shrink_min*100:.2f} - {shrink_max*100:.2f}"
    }


# =============================================================================
# EJECTOR PIN SELECTION
# =============================================================================

def select_ejector_pin(
    required_force_per_pin_N: float,
    length_mm: float,
    working_temp_C: float = 80,
    standard: EjectorPinStandard = EjectorPinStandard.DIN_1530_AH
) -> EjectorPinSpec:
    """
    Select appropriate ejector pin for given requirements.
    
    Args:
        required_force_per_pin_N: Force per pin
        length_mm: Required pin length
        working_temp_C: Operating temperature
        standard: Preferred standard
        
    Returns:
        EjectorPinSpec with recommended pin
    """
    # Calculate required pin cross-section
    # Using conservative 100 MPa working stress
    working_stress_Pa = 100e6
    required_area_mm2 = required_force_per_pin_N / working_stress_Pa * 1e6
    
    # Required diameter
    required_diameter = math.sqrt(4 * required_area_mm2 / math.pi)
    
    # Find next standard size
    selected_diameter = 2.0  # Minimum
    for d in STANDARD_PIN_DIAMETERS_MM:
        if d >= required_diameter:
            selected_diameter = d
            break
    else:
        selected_diameter = STANDARD_PIN_DIAMETERS_MM[-1]
    
    # Stepped pin for small diameters
    if selected_diameter < 2.5:
        # Use stepped pin with larger shoulder
        head_diameter = selected_diameter * 2
    else:
        head_diameter = selected_diameter + 3  # Standard head overhang
    
    # Select length
    selected_length = 100  # Default
    for l in STANDARD_PIN_LENGTHS_MM:
        if l >= length_mm:
            selected_length = l
            break
    
    # Material based on temperature
    if working_temp_C > 200:
        material = EjectorPinMaterial.NITRIDED_H13
        max_temp = 600
        surface_hv = 950
    elif working_temp_C > 150:
        material = EjectorPinMaterial.SKH51
        max_temp = 300
        surface_hv = None
    else:
        material = EjectorPinMaterial.SKD61
        max_temp = 200
        surface_hv = None
    
    return EjectorPinSpec(
        standard=standard,
        diameter_mm=selected_diameter,
        length_mm=selected_length,
        head_diameter_mm=head_diameter,
        head_thickness_mm=min(5.0, selected_diameter * 0.8),
        material=material,
        head_hardness_hrc=47.5,
        shaft_hardness_hrc=60.0,
        surface_hardness_hv=surface_hv,
        max_working_temp_c=max_temp
    )


def get_standard_pin_sizes(
    standard: EjectorPinStandard = EjectorPinStandard.DIN_1530_AH
) -> Dict[str, List[float]]:
    """
    Get available standard pin sizes for a given standard.
    
    Returns:
        Dictionary with diameter and length options
    """
    sizes = {
        "diameters_mm": STANDARD_PIN_DIAMETERS_MM.copy(),
        "lengths_mm": STANDARD_PIN_LENGTHS_MM.copy(),
        "head_styles": ["cylindrical", "shoulder", "stepped"]
    }
    
    # Standard-specific limitations
    if standard in [EjectorPinStandard.DME_P_PIN, EjectorPinStandard.DME_EP_PIN]:
        # DME uses imperial converted to metric
        sizes["notes"] = "DME standard - verify imperial equivalents"
    elif standard in [EjectorPinStandard.HASCO_Z40, EjectorPinStandard.HASCO_Z410]:
        # HASCO has specific head dimensions
        sizes["notes"] = "HASCO - head diameter varies with shaft diameter"
    
    return sizes


# =============================================================================
# GD&T FOR PLASTIC PARTS
# =============================================================================

def get_gdt_recommendations(
    part_type: str,
    precision_level: str = "standard"
) -> Dict[str, Dict[str, Any]]:
    """
    Get GD&T recommendations for plastic molded parts per ISO 10135.
    
    Args:
        part_type: Type of part (housing, cover, connector, gear, etc.)
        precision_level: "standard", "precision", or "high_precision"
        
    Returns:
        Dictionary of recommended GD&T controls
    """
    # Base tolerances for different precision levels (mm)
    precision_factors = {
        "standard": 1.0,
        "precision": 0.5,
        "high_precision": 0.25
    }
    
    factor = precision_factors.get(precision_level, 1.0)
    
    recommendations = {
        "flatness": {
            "symbol": "⏥",
            "typical_value_mm": 0.1 * factor,
            "applies_to": ["sealing surfaces", "mating faces", "mounting surfaces"],
            "notes": "Critical for seal integrity and assembly fit"
        },
        "parallelism": {
            "symbol": "//",
            "typical_value_mm": 0.15 * factor,
            "applies_to": ["opposite walls", "mounting bosses", "guide surfaces"],
            "notes": "Referenced to primary datum"
        },
        "perpendicularity": {
            "symbol": "⊥",
            "typical_value_mm": 0.2 * factor,
            "applies_to": ["walls to base", "bosses", "ribs"],
            "notes": "Critical for assembly orientation"
        },
        "position": {
            "symbol": "⌖",
            "typical_value_mm": 0.3 * factor,
            "applies_to": ["holes", "bosses", "mounting features"],
            "notes": "Use MMC modifier where applicable"
        },
        "profile_surface": {
            "symbol": "⌓",
            "typical_value_mm": 0.25 * factor,
            "applies_to": ["curved surfaces", "complex contours"],
            "notes": "For freeform surfaces per ISO 10135"
        },
        "concentricity": {
            "symbol": "◎",
            "typical_value_mm": 0.15 * factor,
            "applies_to": ["cylindrical features", "rotating parts"],
            "notes": "Often replaced by position for plastic parts"
        },
        "runout": {
            "symbol": "↗",
            "typical_value_mm": 0.2 * factor,
            "applies_to": ["rotating features", "bearing surfaces"],
            "notes": "Critical for gears and rotating components"
        }
    }
    
    # Part-specific additions
    part_specific = {
        "housing": ["flatness", "parallelism", "position"],
        "cover": ["flatness", "profile_surface", "position"],
        "connector": ["position", "perpendicularity", "concentricity"],
        "gear": ["runout", "profile_surface", "concentricity"],
        "lens": ["profile_surface", "flatness", "parallelism"]
    }
    
    if part_type.lower() in part_specific:
        recommendations["priority_controls"] = part_specific[part_type.lower()]
    
    return recommendations


# =============================================================================
# COMPLETE EJECTION SYSTEM DESIGN
# =============================================================================

def design_ejection_system(
    part_contact_area_cm2: float,
    material: str,
    draft_angle_deg: float,
    wall_thickness_mm: float,
    mold_temp_C: float,
    has_undercuts: bool = False,
    undercut_depth_mm: float = 0,
    ejector_stroke_mm: float = 50,
    num_cavities: int = 1
) -> Dict[str, Any]:
    """
    Complete ejection system design.
    
    Args:
        part_contact_area_cm2: Contact area per cavity
        material: Material name
        draft_angle_deg: Draft angle
        wall_thickness_mm: Wall thickness
        mold_temp_C: Mold temperature
        has_undercuts: Whether part has undercuts
        undercut_depth_mm: Undercut depth if applicable
        ejector_stroke_mm: Available ejector stroke
        num_cavities: Number of cavities
        
    Returns:
        Complete ejection system specification
    """
    # Calculate ejection force
    force_result = calculate_ejection_force_kazmer(
        contact_area_cm2=part_contact_area_cm2,
        material=material,
        draft_angle_deg=draft_angle_deg,
        mold_temp_C=mold_temp_C
    )
    
    # Total force for all cavities
    total_force_N = force_result.total_force_N * num_cavities
    
    # Select primary ejection method
    if wall_thickness_mm < 1.0:
        primary_method = EjectionSystemType.STRIPPER_PLATE
        method_note = "Thin wall - stripper plate recommended"
    elif has_undercuts and undercut_depth_mm > 0:
        primary_method = EjectionSystemType.LIFTER
        method_note = "Undercuts present - lifters required"
    elif part_contact_area_cm2 > 100:
        primary_method = EjectionSystemType.COMBINED
        method_note = "Large part - combined ejection recommended"
    else:
        primary_method = EjectionSystemType.EJECTOR_PIN
        method_note = "Standard pin ejection suitable"
    
    # Design lifters if needed
    lifter_design = None
    if has_undercuts and undercut_depth_mm > 0:
        lifter_design = calculate_lifter_angle(
            undercut_depth_mm=undercut_depth_mm,
            ejector_stroke_mm=ejector_stroke_mm
        )
    
    # Select ejector pins
    pin_spec = select_ejector_pin(
        required_force_per_pin_N=force_result.force_per_pin_N,
        length_mm=ejector_stroke_mm + 50,  # Add plate thickness
        working_temp_C=mold_temp_C
    )
    
    # Design stripper if thin wall
    stripper_design = None
    if primary_method == EjectionSystemType.STRIPPER_PLATE:
        perimeter = math.sqrt(part_contact_area_cm2 * 100) * 4  # Approximate
        stripper_design = design_stripper_plate(
            part_perimeter_mm=perimeter,
            wall_thickness_mm=wall_thickness_mm,
            ejection_force_N=force_result.total_force_N,
            core_diameter_mm=perimeter / math.pi
        )
    
    return {
        "primary_method": primary_method.value,
        "method_note": method_note,
        "force_calculation": {
            "force_per_cavity_kN": round(force_result.total_force_kN, 2),
            "total_force_kN": round(total_force_N / 1000, 2),
            "force_per_area_kg_cm2": round(force_result.force_per_area_kg_cm2, 2)
        },
        "ejector_pins": {
            "recommended_count": force_result.recommended_pin_count * num_cavities,
            "diameter_mm": pin_spec.diameter_mm,
            "length_mm": pin_spec.length_mm,
            "material": pin_spec.material.value,
            "standard": pin_spec.standard.value
        },
        "lifter_design": lifter_design.__dict__ if lifter_design else None,
        "stripper_design": stripper_design.__dict__ if stripper_design else None,
        "warnings": force_result.warnings,
        "machine_requirements": {
            "min_ejector_force_kN": round(total_force_N / 1000 * 1.5, 1),
            "ejector_stroke_mm": ejector_stroke_mm,
            "num_ejector_connections": max(4, num_cavities * 2)
        }
    }


# =============================================================================
# UTILITY FUNCTIONS
# =============================================================================

def print_tolerance_table(material: str, dimensions: List[float]) -> None:
    """Print tolerance table for given material and dimensions."""
    logger.info(f"\nTolerance Table for {material}")
    logger.info("=" * 80)
    logger.info(f"{'Dimension':>10} | {'Type B':>12} | {'Type A':>12} | {'Series 2 B':>12} | {'Precision B':>12}")
    logger.info("-" * 80)
    
    for dim in dimensions:
        tol_1b = calculate_tolerance(dim, material, DimensionType.TYPE_B, ToleranceSeries.SERIES_1)
        tol_1a = calculate_tolerance(dim, material, DimensionType.TYPE_A, ToleranceSeries.SERIES_1)
        tol_2b = calculate_tolerance(dim, material, DimensionType.TYPE_B, ToleranceSeries.SERIES_2)
        tol_3b = calculate_tolerance(dim, material, DimensionType.TYPE_B, ToleranceSeries.SERIES_3)
        
        logger.info(f"{dim:>10.1f} | ±{tol_1b.tolerance_band_mm/2:>10.3f} | ±{tol_1a.tolerance_band_mm/2:>10.3f} | "
              f"±{tol_2b.tolerance_band_mm/2:>10.3f} | ±{tol_3b.tolerance_band_mm/2:>10.3f}")
    
    logger.info("-" * 80)
    logger.info(f"Tolerance Group: {tol_1b.tolerance_grade.value}")


def print_lifter_travel_table(ejector_stroke_mm: float) -> None:
    """Print lifter travel table for given stroke."""
    travels = calculate_lifter_travel_per_degree(ejector_stroke_mm)
    
    logger.info(f"\nLifter Travel Table (Stroke: {ejector_stroke_mm}mm)")
    logger.info("=" * 40)
    logger.info(f"{'Angle (°)':>10} | {'Travel (mm)':>12} | {'Status':>15}")
    logger.info("-" * 40)
    
    for angle, travel in travels.items():
        if angle <= 11:
            status = "Standard"
        elif angle <= 15:
            status = "Acceptable"
        elif angle <= 18:
            status = "Caution"
        else:
            status = "Not recommended"
        
        logger.info(f"{angle:>10} | {travel:>12.3f} | {status:>15}")


# =============================================================================
# MODULE TESTING
# =============================================================================

if __name__ == "__main__":
    logger.info("=" * 80)
    logger.info("BATCH 8: EJECTION ADVANCED & TOLERANCES - MODULE TEST")
    logger.info("=" * 80)
    
    # Test 1: Ejection Force Calculation
    logger.info("\n1. EJECTION FORCE CALCULATION (Kazmer Method)")
    logger.info("-" * 60)
    
    force_result = calculate_ejection_force_kazmer(
        contact_area_cm2=50,
        material="ABS",
        draft_angle_deg=1.5,
        mold_temp_C=50
    )
    
    logger.info(f"   Contact Area: 50 cm²")
    logger.info(f"   Material: ABS")
    logger.info(f"   Draft Angle: 1.5°")
    logger.info(f"   Mold Temp: 50°C")
    logger.info(f"   → Total Force: {force_result.total_force_kN:.2f} kN")
    logger.info(f"   → Force/Area: {force_result.force_per_area_kg_cm2:.2f} kg/cm²")
    logger.info(f"   → Recommended Pins: {force_result.recommended_pin_count} × Ø{force_result.recommended_pin_diameter_mm}mm")
    
    # Test 2: Rule of Thumb
    logger.info("\n2. EJECTION FORCE (Rule of Thumb)")
    logger.info("-" * 60)
    
    rot_result = calculate_ejection_force_rule_of_thumb(
        contact_area_cm2=50,
        spring_return=True
    )
    
    logger.info(f"   → Total Force: {rot_result.total_force_kN:.2f} kN")
    logger.info(f"   → Force/Area: {rot_result.force_per_area_kg_cm2:.2f} kg/cm²")
    
    # Test 3: Lifter Design
    logger.info("\n3. LIFTER DESIGN CALCULATION")
    logger.info("-" * 60)
    
    lifter_result = calculate_lifter_angle(
        undercut_depth_mm=5.0,
        ejector_stroke_mm=80,
        shrinkage_percent=1.5,
        clearance_mm=2.0
    )
    
    logger.info(f"   Undercut: 5.0mm")
    logger.info(f"   Ejector Stroke: 80mm")
    logger.info(f"   → Lifter Angle: {lifter_result.lifter_angle_deg}°")
    logger.info(f"   → Horizontal Travel: {lifter_result.horizontal_travel_mm}mm")
    logger.info(f"   → Feasible: {lifter_result.is_feasible}")
    logger.info(f"   → Friction Check: {lifter_result.friction_check}")
    
    # Test 4: Tolerance Calculation
    logger.info("\n4. TOLERANCE CALCULATION (ISO 20457)")
    logger.info("-" * 60)
    
    tol_result = calculate_tolerance(
        dimension_mm=100,
        material="ABS",
        dimension_type=DimensionType.TYPE_B,
        series=ToleranceSeries.SERIES_1
    )
    
    logger.info(f"   Dimension: 100mm")
    logger.info(f"   Material: ABS")
    logger.info(f"   → Tolerance: ±{tol_result.tolerance_band_mm/2:.3f}mm")
    logger.info(f"   → Tolerance Group: {tol_result.tolerance_grade.value}")
    logger.info(f"   → Achievable Cpk: {tol_result.achievable_cpk}")
    
    # Test 5: Tolerance Table
    logger.info("\n5. TOLERANCE TABLE (ABS)")
    print_tolerance_table("ABS", [10, 25, 50, 100, 150, 200])
    
    # Test 6: Lifter Travel Table
    logger.info("\n6. LIFTER TRAVEL TABLE")
    print_lifter_travel_table(80)
    
    # Test 7: Ejector Pin Selection
    logger.info("\n7. EJECTOR PIN SELECTION")
    logger.info("-" * 60)
    
    pin_spec = select_ejector_pin(
        required_force_per_pin_N=500,
        length_mm=100,
        working_temp_C=80
    )
    
    logger.info(f"   → Diameter: Ø{pin_spec.diameter_mm}mm")
    logger.info(f"   → Length: {pin_spec.length_mm}mm")
    logger.info(f"   → Material: {pin_spec.material.value}")
    logger.info(f"   → Standard: {pin_spec.standard.value}")
    logger.info(f"   → Max Temp: {pin_spec.max_working_temp_c}°C")
    
    # Test 8: Complete System Design
    logger.info("\n8. COMPLETE EJECTION SYSTEM DESIGN")
    logger.info("-" * 60)
    
    system = design_ejection_system(
        part_contact_area_cm2=30,
        material="PA66_GF30",
        draft_angle_deg=1.0,
        wall_thickness_mm=2.5,
        mold_temp_C=80,
        has_undercuts=True,
        undercut_depth_mm=3.0,
        ejector_stroke_mm=60,
        num_cavities=4
    )
    
    logger.info(f"   Part: PA66-GF30, 30cm² contact, 4 cavities")
    logger.info(f"   → Primary Method: {system['primary_method']}")
    logger.info(f"   → Total Force: {system['force_calculation']['total_force_kN']:.1f} kN")
    logger.info(f"   → Ejector Pins: {system['ejector_pins']['recommended_count']} × "
          f"Ø{system['ejector_pins']['diameter_mm']}mm")
    if system['lifter_design']:
        logger.info(f"   → Lifter Angle: {system['lifter_design']['lifter_angle_deg']}°")
    logger.info(f"   → Min Machine Ejector Force: {system['machine_requirements']['min_ejector_force_kN']} kN")
    
    # Test 9: Mold Cavity Dimension
    logger.info("\n9. MOLD CAVITY DIMENSION CALCULATION")
    logger.info("-" * 60)
    
    cavity = estimate_mold_cavity_dimension(
        part_dimension_mm=100,
        shrinkage_percent=1.8,
        tolerance_mm=0.2
    )
    
    logger.info(f"   Part Dimension: 100.0 ±0.2mm")
    logger.info(f"   Shrinkage: 1.8%")
    logger.info(f"   → Cavity Nominal: {cavity['cavity_nominal_mm']:.4f}mm")
    logger.info(f"   → Shrinkage Allowance: {cavity['shrinkage_allowance_mm']:.4f}mm")
    logger.info(f"   → Cavity Tolerance: ±{cavity['cavity_tolerance_mm']:.4f}mm")
    
    # Test 10: GD&T Recommendations
    logger.info("\n10. GD&T RECOMMENDATIONS")
    logger.info("-" * 60)
    
    gdt = get_gdt_recommendations("housing", "precision")
    logger.info(f"   Part Type: Housing (Precision)")
    logger.info(f"   Priority Controls: {gdt.get('priority_controls', [])}")
    logger.info(f"   Flatness: {gdt['flatness']['typical_value_mm']}mm")
    logger.info(f"   Position: {gdt['position']['typical_value_mm']}mm")
    
    logger.info("\n" + "=" * 80)
    logger.info("ALL TESTS COMPLETED SUCCESSFULLY")
    logger.info("=" * 80)
