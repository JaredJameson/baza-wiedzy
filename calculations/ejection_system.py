"""
Ejection System Design.

Ejection force estimation, ejector sizing, and buckling analysis.
Source: Injection Mold Design Engineering, Chapter 11

Key calculations:
- Ejection force from friction and thermal stress (Eq 11.1-11.6)
- Effective area calculation (Eq 11.7)
- Minimum ejector perimeter from shear stress (Eq 11.12) - USUALLY CONSTRAINING
- Compressive stress in pins (Eq 11.10)
- Buckling analysis for pins and blades (Eq 11.13-11.18)
- Ejector pin and blade sizing

Design objectives:
- Transmit ejection forces reliably
- Minimize distortion and stress
- Maximize ejection speed for short cycles
- Minimize cooling interference
- Minimize aesthetic impact
"""

import math
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from enum import Enum


# =============================================================================
# FRICTION COEFFICIENTS (Table 11.1)
# =============================================================================

# Coefficient of friction: polymer → {mold_surface: friction}
FRICTION_COEFFICIENTS: Dict[str, Dict[str, float]] = {
    "ABS": {"P20_polished": 0.40, "LaserForm": None, "SL5170": None},
    "HIPS": {"P20_polished": 0.23, "LaserForm": 0.25, "SL5170": 0.38},
    "HDPE": {"P20_polished": 0.35, "LaserForm": 0.54, "SL5170": 5.47},
    "PA6": {"P20_polished": 0.54, "LaserForm": None, "SL5170": None},
    "PA66": {"P20_polished": 0.54, "LaserForm": None, "SL5170": None},
    "PC": {"P20_polished": 0.31, "LaserForm": None, "SL5170": None},
    "PP": {"P20_polished": 0.36, "LaserForm": None, "SL5170": None},
    "POM": {"P20_polished": 0.35, "LaserForm": None, "SL5170": None},
    "PMMA": {"P20_polished": 0.40, "LaserForm": None, "SL5170": None},
    "PS": {"P20_polished": 0.30, "LaserForm": None, "SL5170": None},
}

# Default friction for unknown materials
DEFAULT_FRICTION = 0.5


# =============================================================================
# MATERIAL PROPERTIES FOR EJECTION (Table 11.5)
# =============================================================================

@dataclass
class EjectionMaterialProperties:
    """Material properties for ejection force calculation."""
    name: str
    yield_stress_mpa: float
    elastic_modulus_mpa: float  # at ejection temperature
    cte: float  # coefficient of thermal expansion (1/°C)
    t_glass_c: float  # glass transition or solidification temperature
    poisson_ratio: float


EJECTION_MATERIALS: Dict[str, EjectionMaterialProperties] = {
    "ABS": EjectionMaterialProperties("ABS", 44, 2300, 9.5e-5, 105, 0.35),
    "PC": EjectionMaterialProperties("PC", 60, 2400, 6.8e-5, 150, 0.37),
    "PP": EjectionMaterialProperties("PP", 35, 1500, 1.5e-4, 0, 0.42),
    "HDPE": EjectionMaterialProperties("HDPE", 28, 1000, 2.0e-4, -20, 0.42),
    "PA6": EjectionMaterialProperties("PA6", 75, 2800, 8.0e-5, 220, 0.35),
    "PA66": EjectionMaterialProperties("PA66", 80, 3000, 8.0e-5, 260, 0.35),
    "POM": EjectionMaterialProperties("POM", 65, 2800, 1.1e-4, 175, 0.35),
    "PS": EjectionMaterialProperties("PS", 40, 3000, 7.0e-5, 100, 0.33),
    "PMMA": EjectionMaterialProperties("PMMA", 70, 3000, 7.0e-5, 105, 0.35),
    "HIPS": EjectionMaterialProperties("HIPS", 25, 2000, 8.0e-5, 95, 0.35),
}


# =============================================================================
# STEEL PROPERTIES
# =============================================================================

STEEL_ELASTIC_MODULUS_GPA = 200  # GPa for all steel grades
P20_FATIGUE_LIMIT_MPA = 450  # Conservative for P20
H13_FATIGUE_LIMIT_MPA = 800  # Hardened H13


# =============================================================================
# STANDARD EJECTOR PIN SIZES
# =============================================================================

STANDARD_PIN_DIAMETERS_MM = [
    1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0,
    5.5, 6.0, 6.5, 7.0, 8.0, 9.0, 10.0,
    12.0, 14.0, 16.0, 18.0, 20.0, 22.0, 25.0
]


# =============================================================================
# EJECTION FORCE CALCULATIONS
# =============================================================================

def get_friction_coefficient(
    material: str,
    surface: str = "P20_polished"
) -> float:
    """
    Get coefficient of friction for material and surface.
    
    Args:
        material: Polymer name (e.g., "ABS", "PP")
        surface: Mold surface type ("P20_polished", "LaserForm", "SL5170")
    
    Returns:
        Friction coefficient (dimensionless)
    """
    material_upper = material.upper().replace("-", "").replace(" ", "")
    
    # Handle common variants
    if "PA66" in material_upper or "NYLON66" in material_upper:
        material_upper = "PA66"
    elif "PA6" in material_upper or "NYLON" in material_upper:
        material_upper = "PA6"
    
    if material_upper in FRICTION_COEFFICIENTS:
        mu = FRICTION_COEFFICIENTS[material_upper].get(surface)
        if mu is not None:
            return mu
    
    return DEFAULT_FRICTION


def calculate_thermal_strain(
    cte: float,
    t_solidification_c: float,
    t_ejection_c: float = 60
) -> float:
    """
    Calculate thermal strain (Eq 11.3).
    
    ε = CTE × (T_solidification - T_ejection)
    
    Args:
        cte: Coefficient of thermal expansion (1/°C)
        t_solidification_c: Solidification temperature (Tg for amorphous)
        t_ejection_c: Ejection temperature
    
    Returns:
        Thermal strain (dimensionless)
    """
    return cte * (t_solidification_c - t_ejection_c)


def calculate_thermal_stress(
    elastic_modulus_mpa: float,
    thermal_strain: float
) -> float:
    """
    Calculate tensile stress from thermal strain (Eq 11.4).
    
    σ = E × ε
    
    Args:
        elastic_modulus_mpa: Modulus at ejection temperature
        thermal_strain: From calculate_thermal_strain
    
    Returns:
        Tensile stress in MPa
    """
    return elastic_modulus_mpa * thermal_strain


def calculate_normal_force(
    thermal_stress_mpa: float,
    effective_area_mm2: float
) -> float:
    """
    Calculate normal force from thermal contraction (Eq 11.5).
    
    F_normal = σ × A_eff
    
    Args:
        thermal_stress_mpa: Thermal stress
        effective_area_mm2: Effective cross-sectional area
    
    Returns:
        Normal force in N
    """
    return thermal_stress_mpa * effective_area_mm2


def calculate_friction_force(
    friction_coeff: float,
    normal_force_n: float
) -> float:
    """
    Calculate friction force (Eq 11.1).
    
    F_friction = μ × F_normal
    
    Args:
        friction_coeff: Coefficient of friction
        normal_force_n: Normal force
    
    Returns:
        Friction force in N
    """
    return friction_coeff * normal_force_n


def calculate_ejection_force(
    friction_force_n: float,
    draft_angle_deg: float = 1.0
) -> float:
    """
    Calculate total ejection force (Eq 11.2).
    
    F_eject = F_friction / cos(φ)
    
    Args:
        friction_force_n: Friction force
        draft_angle_deg: Draft angle in degrees
    
    Returns:
        Ejection force in N
    """
    cos_phi = math.cos(math.radians(draft_angle_deg))
    return friction_force_n / cos_phi


def estimate_ejection_force(
    material: str,
    effective_area_mm2: float,
    t_ejection_c: float = 60,
    draft_angle_deg: float = 1.0,
    surface: str = "P20_polished"
) -> Dict[str, Any]:
    """
    Estimate ejection force for a part (Eq 11.6 combined).
    
    Args:
        material: Polymer name
        effective_area_mm2: Sum of wall and rib cross-sections
        t_ejection_c: Ejection temperature
        draft_angle_deg: Draft angle
        surface: Mold surface type
    
    Returns:
        Complete ejection force analysis
    """
    material_upper = material.upper()
    
    # Get material properties
    if material_upper in EJECTION_MATERIALS:
        props = EJECTION_MATERIALS[material_upper]
    else:
        # Default to ABS
        props = EJECTION_MATERIALS["ABS"]
    
    # Get friction coefficient
    mu = get_friction_coefficient(material, surface)
    
    # Calculate thermal strain and stress
    thermal_strain = calculate_thermal_strain(
        props.cte, props.t_glass_c, t_ejection_c
    )
    thermal_stress = calculate_thermal_stress(props.elastic_modulus_mpa, thermal_strain)
    
    # Calculate forces
    normal_force = calculate_normal_force(thermal_stress, effective_area_mm2)
    friction_force = calculate_friction_force(mu, normal_force)
    ejection_force = calculate_ejection_force(friction_force, draft_angle_deg)
    
    # Clamp tonnage comparison (typical 1-2% of clamp force)
    # 1000 kN = 100 ton → ejection ~1000-2000 N typical
    
    return {
        "ejection_force_n": round(ejection_force, 0),
        "ejection_force_kn": round(ejection_force / 1000, 2),
        "friction_force_n": round(friction_force, 0),
        "normal_force_n": round(normal_force, 0),
        "thermal_stress_mpa": round(thermal_stress, 2),
        "thermal_strain_percent": round(thermal_strain * 100, 3),
        "friction_coefficient": mu,
        "material": material,
        "effective_area_mm2": effective_area_mm2
    }


# =============================================================================
# EFFECTIVE AREA CALCULATION
# =============================================================================

def calculate_effective_area(
    wall_perimeter_mm: float,
    wall_height_mm: float,
    rib_count: int = 0,
    rib_height_mm: float = 0,
    rib_thickness_mm: float = 0,
    boss_count: int = 0,
    boss_od_mm: float = 0,
    boss_height_mm: float = 0
) -> Dict[str, Any]:
    """
    Calculate effective area for ejection force (Eq 11.7).
    
    A_eff = sum of cross-sectional areas perpendicular to ejection direction.
    
    Args:
        wall_perimeter_mm: Perimeter of walls (side walls on core)
        wall_height_mm: Average wall height
        rib_count: Number of ribs
        rib_height_mm: Average rib height
        rib_thickness_mm: Rib thickness at base
        boss_count: Number of bosses
        boss_od_mm: Boss outer diameter
        boss_height_mm: Boss height
    
    Returns:
        Effective area breakdown
    """
    # Wall contribution (walls shrink onto core)
    # Cross-section = wall thickness × average height
    # For simplicity, assume wall thickness 2mm typical
    wall_thickness = 2.0  # mm assumption
    wall_area = wall_perimeter_mm * wall_thickness
    
    # Rib contribution (ribs shrink onto core)
    rib_area = rib_count * rib_height_mm * rib_thickness_mm
    
    # Boss contribution (bosses shrink onto core pins)
    # Cross-section is annular: π × D × t_wall (approximate)
    boss_wall = 1.5  # mm typical boss wall
    boss_area = boss_count * math.pi * boss_od_mm * boss_wall
    
    total_area = wall_area + rib_area + boss_area
    
    return {
        "effective_area_mm2": round(total_area, 1),
        "wall_area_mm2": round(wall_area, 1),
        "rib_area_mm2": round(rib_area, 1),
        "boss_area_mm2": round(boss_area, 1),
        "notes": "Sum of cross-sections perpendicular to ejection"
    }


# =============================================================================
# EJECTOR SIZING
# =============================================================================

def calculate_min_ejector_perimeter(
    ejection_force_n: float,
    wall_thickness_mm: float,
    yield_stress_mpa: float
) -> Dict[str, Any]:
    """
    Calculate minimum ejector perimeter from shear stress (Eq 11.12).
    
    THIS IS TYPICALLY THE CONSTRAINING FACTOR!
    
    Ω_min = 2 × F_eject / (h × σ_yield)
    
    Use σ_yield/2 for safety factor.
    
    Args:
        ejection_force_n: Total ejection force
        wall_thickness_mm: Part wall thickness at ejection points
        yield_stress_mpa: Yield stress of plastic
    
    Returns:
        Minimum perimeter and pin count estimate
    """
    # Use half yield stress for safety
    allowable_shear = yield_stress_mpa / 2
    
    # Ω_min = 2 × F / (h × τ_allow)
    omega_min = 2 * ejection_force_n / (wall_thickness_mm * allowable_shear)
    
    # Estimate number of pins for different diameters
    estimates = []
    for d in [3, 5, 8, 10]:
        perimeter_per_pin = math.pi * d
        num_pins = math.ceil(omega_min / perimeter_per_pin)
        estimates.append({"diameter_mm": d, "num_pins": num_pins})
    
    return {
        "min_perimeter_mm": round(omega_min, 1),
        "allowable_shear_mpa": round(allowable_shear, 1),
        "constraint": "SHEAR STRESS IN MOLDING (typically constraining)",
        "pin_estimates": estimates
    }


def check_pin_compressive_stress(
    force_per_pin_n: float,
    pin_diameter_mm: float,
    steel_type: str = "H13"
) -> Dict[str, Any]:
    """
    Check compressive stress in ejector pin (Eq 11.10).
    
    σ_pin = F / (π × R²) < σ_fatigue
    
    This rarely constrains design.
    
    Args:
        force_per_pin_n: Force per pin
        pin_diameter_mm: Pin diameter
        steel_type: "H13" or "P20"
    
    Returns:
        Stress check result
    """
    radius = pin_diameter_mm / 2
    area = math.pi * radius ** 2
    stress = force_per_pin_n / area
    
    limit = H13_FATIGUE_LIMIT_MPA if steel_type == "H13" else P20_FATIGUE_LIMIT_MPA
    
    margin = (limit - stress) / limit * 100
    
    if stress < limit:
        status = f"OK - {margin:.0f}% margin"
    else:
        status = "EXCEEDED - increase diameter or add pins"
    
    return {
        "compressive_stress_mpa": round(stress, 1),
        "fatigue_limit_mpa": limit,
        "status": status,
        "note": "Compressive stress rarely constrains design"
    }


def check_pin_buckling(
    force_per_pin_n: float,
    pin_diameter_mm: float,
    pin_length_mm: float
) -> Dict[str, Any]:
    """
    Check buckling of ejector pin (Eq 11.13-11.15).
    
    F_buckling = (π² × E × I) / (4 × L²)
    
    For circular pin: I = π × R⁴ / 4
    
    Args:
        force_per_pin_n: Force per pin
        pin_diameter_mm: Pin diameter
        pin_length_mm: Unsupported length
    
    Returns:
        Buckling check result
    """
    R = pin_diameter_mm / 2  # mm
    L = pin_length_mm  # mm
    E = STEEL_ELASTIC_MODULUS_GPA * 1000  # Convert GPa to MPa
    
    # Moment of inertia for circular section
    I = math.pi * R ** 4 / 4  # mm⁴
    
    # Euler buckling force (fixed-free column, k=2 → use 4L² equivalent)
    F_buckling = (math.pi ** 2 * E * I) / (4 * L ** 2)
    
    # Safety factor
    safety_factor = F_buckling / force_per_pin_n
    
    # Slenderness ratio
    slenderness = L / pin_diameter_mm
    
    if safety_factor > 1.5:
        status = f"OK - SF={safety_factor:.1f}×"
    elif safety_factor > 1.0:
        status = f"MARGINAL - SF={safety_factor:.1f}× (recommend 1.5×)"
    else:
        status = f"BUCKLES - SF={safety_factor:.2f}× - increase diameter"
    
    return {
        "buckling_force_n": round(F_buckling, 0),
        "applied_force_n": force_per_pin_n,
        "safety_factor": round(safety_factor, 2),
        "slenderness_ratio": round(slenderness, 1),
        "status": status,
        "note": "Critical for L/D > 50"
    }


def calculate_min_pin_diameter_buckling(
    force_per_pin_n: float,
    pin_length_mm: float,
    safety_factor: float = 1.5
) -> float:
    """
    Calculate minimum pin diameter to avoid buckling (derived from Eq 11.15).
    
    R_min = [(4 × F × L² × SF) / (π³ × E)]^(1/4)
    
    Args:
        force_per_pin_n: Force per pin
        pin_length_mm: Unsupported length
        safety_factor: Recommended 1.5
    
    Returns:
        Minimum pin diameter in mm
    """
    F = force_per_pin_n * safety_factor
    L = pin_length_mm
    E = STEEL_ELASTIC_MODULUS_GPA * 1000  # MPa
    
    # R_min = [(4FL²) / (π³E)]^(1/4)
    R_min = ((4 * F * L ** 2) / (math.pi ** 3 * E)) ** 0.25
    
    return R_min * 2  # Return diameter


def check_blade_buckling(
    force_per_blade_n: float,
    blade_width_mm: float,
    blade_thickness_mm: float,
    blade_length_mm: float
) -> Dict[str, Any]:
    """
    Check buckling of ejector blade (Eq 11.16-11.18).
    
    L_max = H × √[(π² × E × W) / (12 × F)]
    
    Args:
        force_per_blade_n: Force per blade
        blade_width_mm: Blade width (larger dimension)
        blade_thickness_mm: Blade thickness (buckling direction)
        blade_length_mm: Actual blade length
    
    Returns:
        Buckling check result
    """
    H = blade_thickness_mm
    W = blade_width_mm
    F = force_per_blade_n
    L_actual = blade_length_mm
    E = STEEL_ELASTIC_MODULUS_GPA * 1000  # MPa
    
    # Maximum length to avoid buckling
    L_max = H * math.sqrt((math.pi ** 2 * E * W) / (12 * F))
    
    if L_actual < L_max * 0.8:
        status = f"OK - actual {L_actual}mm < max {L_max:.0f}mm"
    elif L_actual < L_max:
        status = f"MARGINAL - actual {L_actual}mm approaching max {L_max:.0f}mm"
    else:
        status = f"BUCKLES - actual {L_actual}mm > max {L_max:.0f}mm - add blades or increase thickness"
    
    return {
        "max_length_mm": round(L_max, 0),
        "actual_length_mm": blade_length_mm,
        "margin_percent": round((L_max - L_actual) / L_max * 100, 0),
        "status": status,
        "solutions": "Add blades, wider/thicker blade, push pad, stepped blade"
    }


# =============================================================================
# NEAREST STANDARD PIN SIZE
# =============================================================================

def get_nearest_standard_pin(diameter_mm: float, round_up: bool = True) -> float:
    """
    Get nearest standard ejector pin diameter.
    
    Args:
        diameter_mm: Calculated diameter
        round_up: Round up for safety (default True)
    
    Returns:
        Standard pin diameter
    """
    for std_d in STANDARD_PIN_DIAMETERS_MM:
        if round_up and std_d >= diameter_mm:
            return std_d
        elif not round_up and std_d >= diameter_mm:
            # Return previous size if not rounding up
            idx = STANDARD_PIN_DIAMETERS_MM.index(std_d)
            if idx > 0:
                return STANDARD_PIN_DIAMETERS_MM[idx - 1]
            return std_d
    
    return STANDARD_PIN_DIAMETERS_MM[-1]  # Return largest


# =============================================================================
# COMPLETE EJECTION SYSTEM DESIGN
# =============================================================================

def design_ejection_system(
    material: str,
    effective_area_mm2: float,
    wall_thickness_mm: float,
    pin_length_mm: float,
    t_ejection_c: float = 60,
    draft_angle_deg: float = 1.0,
    surface: str = "P20_polished",
    target_pin_count: Optional[int] = None
) -> Dict[str, Any]:
    """
    Complete ejection system design.
    
    Args:
        material: Polymer name
        effective_area_mm2: From calculate_effective_area
        wall_thickness_mm: Part wall thickness
        pin_length_mm: Ejector pin length (unsupported)
        t_ejection_c: Ejection temperature
        draft_angle_deg: Draft angle
        surface: Mold surface type
        target_pin_count: Desired number of pins (optional)
    
    Returns:
        Complete ejection system specification
    """
    # Get material properties
    material_upper = material.upper()
    if material_upper in EJECTION_MATERIALS:
        props = EJECTION_MATERIALS[material_upper]
    else:
        props = EJECTION_MATERIALS["ABS"]
    
    # 1. Calculate ejection force
    force_result = estimate_ejection_force(
        material, effective_area_mm2, t_ejection_c, draft_angle_deg, surface
    )
    ejection_force = force_result["ejection_force_n"]
    
    # 2. Calculate minimum perimeter (shear stress constraint)
    perimeter_result = calculate_min_ejector_perimeter(
        ejection_force, wall_thickness_mm, props.yield_stress_mpa
    )
    min_perimeter = perimeter_result["min_perimeter_mm"]
    
    # 3. Determine pin count and size
    if target_pin_count:
        num_pins = target_pin_count
    else:
        # Default: aim for 5mm pins
        perimeter_per_5mm = math.pi * 5
        num_pins = max(4, math.ceil(min_perimeter / perimeter_per_5mm))
    
    force_per_pin = ejection_force / num_pins
    
    # 4. Calculate minimum diameter from shear
    min_diameter_shear = min_perimeter / (num_pins * math.pi)
    
    # 5. Calculate minimum diameter from buckling
    min_diameter_buckling = calculate_min_pin_diameter_buckling(
        force_per_pin, pin_length_mm
    )
    
    # 6. Use larger of the two constraints
    min_diameter = max(min_diameter_shear, min_diameter_buckling)
    recommended_diameter = get_nearest_standard_pin(min_diameter * 1.2)  # 20% margin
    
    # 7. Verify design
    compressive_check = check_pin_compressive_stress(
        force_per_pin, recommended_diameter
    )
    buckling_check = check_pin_buckling(
        force_per_pin, recommended_diameter, pin_length_mm
    )
    
    # 8. Determine if design is acceptable
    issues = []
    if "EXCEEDED" in compressive_check["status"]:
        issues.append("Compressive stress exceeded")
    if "BUCKLES" in buckling_check["status"]:
        issues.append("Buckling risk")
    
    overall_status = "OK" if not issues else "; ".join(issues)
    
    return {
        "material": material,
        "ejection_force": force_result,
        "perimeter_analysis": perimeter_result,
        "recommended_pins": {
            "count": num_pins,
            "diameter_mm": recommended_diameter,
            "length_mm": pin_length_mm,
            "force_per_pin_n": round(force_per_pin, 0)
        },
        "sizing_constraints": {
            "min_diameter_shear_mm": round(min_diameter_shear, 2),
            "min_diameter_buckling_mm": round(min_diameter_buckling, 2),
            "governing_constraint": "SHEAR" if min_diameter_shear > min_diameter_buckling else "BUCKLING"
        },
        "verification": {
            "compressive_stress": compressive_check,
            "buckling": buckling_check
        },
        "overall_status": overall_status,
        "recommendations": [
            f"Use {num_pins}× Ø{recommended_diameter}mm H13 ejector pins",
            f"Locate pins near ribs, bosses, and side walls",
            f"Use 0.02mm clearance for venting",
            f"Ejection force = {round(ejection_force/1000, 2)} kN (~1-2% of clamp force)"
        ]
    }
