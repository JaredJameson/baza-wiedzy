"""
Force Calculation Tools.

LangChain tools for force calculations in injection molding.
"""

import math
from typing import Optional, Dict, Any
from langchain_core.tools import tool


# =============================================================================
# TOOLS
# =============================================================================

@tool
def calculate_lateral_forces(
    core_area: float,
    injection_pressure: float = 1000,
    angle: float = 15,
    friction_coefficient: float = 0.15
) -> Dict[str, Any]:
    """
    Calculate lateral forces on slides and lifters.

    Use this tool to determine forces on side cores, slides and lifters
    in injection molds with undercuts.

    Args:
        core_area: Projected area of core/slide in cm²
        injection_pressure: Injection pressure in bar (default 1000)
        angle: Slide/lifter angle in degrees (default 15)
        friction_coefficient: Friction coefficient (default 0.15)

    Returns:
        Force calculations with recommendations.

    Example:
        calculate_lateral_forces(25, 800, 20, 0.15)
    """
    # Convert angle to radians
    angle_rad = math.radians(angle)

    # Calculate forces
    # Normal force: F = A × P / 1000 (converting bar to kN/cm²)
    normal_force = core_area * injection_pressure * 0.1  # kN

    # Lateral force component
    lateral_force = normal_force * math.tan(angle_rad)

    # Friction force
    friction_force = normal_force * friction_coefficient

    # Total lateral force
    total_lateral_force = lateral_force + friction_force

    # Required locking force (with safety factor 1.5)
    required_locking = total_lateral_force * 1.5

    # Cylinder sizing (assuming 100 bar hydraulic pressure)
    cylinder_area = required_locking * 10 / 100  # cm² at 100 bar
    cylinder_diameter = 2 * math.sqrt(cylinder_area / math.pi) * 10  # mm

    warnings = []
    recommendations = []

    if angle > 20:
        warnings.append("Duży kąt suwaka - rozważ mechanizm krzywkowy")
    if angle < 5:
        warnings.append("Mały kąt - ryzyko zakleszczenia")
    if total_lateral_force > 50:
        recommendations.append("Rozważ siłownik hydrauliczny dla dużych sił")
    else:
        recommendations.append("Sprężyna lub siłownik pneumatyczny wystarczający")

    recommendations.append("Użyj hartowanych prowadnic dla suwaków")

    return {
        "status": "success",
        "lateral_force_kN": round(lateral_force, 2),
        "friction_force_kN": round(friction_force, 2),
        "total_lateral_force_kN": round(total_lateral_force, 2),
        "normal_force_kN": round(normal_force, 2),
        "required_locking_force_kN": round(required_locking, 2),
        "cylinder_sizing": {
            "min_cylinder_area_cm2": round(cylinder_area, 1),
            "recommended_diameter_mm": round(cylinder_diameter, 0)
        },
        "inputs": {
            "core_area_cm2": core_area,
            "injection_pressure_bar": injection_pressure,
            "angle_deg": angle,
            "friction_coefficient": friction_coefficient
        },
        "formula": "F_lateral = F_normal × tan(α) + F_friction",
        "warnings": warnings,
        "recommendations": recommendations,
        "recommendation_pl": f"Wymagana siła blokowania suwaka: {round(required_locking, 1)} kN"
    }


@tool
def calculate_ejection_force(
    part_surface_area: float,
    draft_angle: float = 1.0,
    surface_roughness: float = 0.8,
    ejection_temperature: float = 80,
    material: str = "PP"
) -> Dict[str, Any]:
    """
    Calculate required ejection force for part removal.

    Use this tool to determine the force needed to eject parts
    from the mold cavity.

    Args:
        part_surface_area: Total part contact surface area in cm²
        draft_angle: Draft angle in degrees (default 1.0)
        surface_roughness: Surface roughness Ra in μm (default 0.8)
        ejection_temperature: Part temperature at ejection in °C (default 80)
        material: Material type for shrinkage reference

    Returns:
        Ejection force with ejector pin recommendations.

    Example:
        calculate_ejection_force(150, 1.5, 0.4, 90, "PA66_GF30")
    """
    # Friction coefficient based on surface roughness
    if surface_roughness < 0.4:
        friction_coeff = 0.30  # Polished
    elif surface_roughness < 0.8:
        friction_coeff = 0.20  # Semi-polished
    else:
        friction_coeff = 0.15  # Standard EDM/machined

    # Material shrinkage factor (higher shrinkage = more grip)
    shrinkage_factors = {
        "PA66": 1.4, "PA66_GF30": 1.2, "PA6": 1.3,
        "PP": 1.5, "PE": 1.6, "ABS": 1.1,
        "PC": 1.1, "POM": 1.8, "PBT": 1.3,
    }

    mat_key = material.upper().replace("-", "_").replace(" ", "_")
    shrinkage_factor = shrinkage_factors.get(mat_key, 1.2)

    # Temperature factor (higher temp = easier ejection)
    temp_factor = 1.0 + (ejection_temperature - 60) * 0.01

    # Calculate ejection force
    # F = A × μ × k_shrink / tan(α)
    if draft_angle < 0.1:
        draft_angle = 0.1  # Minimum to avoid division by near-zero

    ejection_force = (part_surface_area * friction_coeff * shrinkage_factor *
                      temp_factor / math.tan(math.radians(draft_angle)))

    # Convert to proper units (N)
    ejection_force_N = ejection_force * 10  # Approximate conversion
    ejection_force_kN = ejection_force_N / 1000

    # Ejector pin recommendations
    # Typical ejector pin capacity: 5-15 kN per pin
    min_pins = max(2, int(ejection_force_kN / 10) + 1)
    recommended_pins = max(4, int(ejection_force_kN / 5) + 2)

    # Ejector plate force (with safety factor 1.5)
    ejector_plate_force = ejection_force_kN * 1.5

    warnings = []
    recommendations = []

    if draft_angle < 0.5:
        warnings.append("Bardzo mały kąt pochylenia - duża siła wypychania!")
    if draft_angle < 1.0:
        warnings.append("Rozważ zwiększenie kąta pochylenia do min. 1°")

    if surface_roughness > 1.0:
        recommendations.append("Polowanie powierzchni zmniejszy siłę wypychania")

    if shrinkage_factor > 1.5:
        recommendations.append("Materiał o wysokim skurczu - rozważ tuleje wypychające")

    recommendations.append("Dla cienkościennych części rozważ tuleje zamiast kołków")

    return {
        "status": "success",
        "ejection_force_N": round(ejection_force_N, 1),
        "ejection_force_kN": round(ejection_force_kN, 3),
        "ejector_plate_force_kN": round(ejector_plate_force, 2),
        "friction_coefficient": friction_coeff,
        "temperature_factor": round(temp_factor, 2),
        "shrinkage_factor": shrinkage_factor,
        "ejector_pin_count": {
            "minimum": min_pins,
            "recommended": recommended_pins
        },
        "inputs": {
            "part_surface_area_cm2": part_surface_area,
            "draft_angle_deg": draft_angle,
            "surface_roughness_Ra_um": surface_roughness,
            "ejection_temperature_C": ejection_temperature,
            "material": material
        },
        "warnings": warnings,
        "recommendations": recommendations,
        "recommendation_pl": f"Siła wypychania: {round(ejection_force_kN, 2)} kN, "
                            f"zalecana liczba kołków: {recommended_pins}"
    }


@tool
def calculate_compression_force(
    part_area: float,
    compression_pressure: float = 500,
    material_thickness: float = 3.0
) -> Dict[str, Any]:
    """
    Calculate compression force for compression molding or insert compression.

    Use this tool to determine forces needed for compression molding
    or for compressing inserts/cores.

    Args:
        part_area: Part projected area in cm²
        compression_pressure: Required compression pressure in bar (default 500)
        material_thickness: Material charge thickness in mm (default 3.0)

    Returns:
        Compression force with press recommendations.

    Example:
        calculate_compression_force(100, 600, 4.0)
    """
    # Calculate force
    # F = A × P / 10 (converting bar×cm² to kN)
    compression_force_kN = part_area * compression_pressure / 100

    # Press tonnage
    press_tonnage = compression_force_kN / 9.81

    # Pressure in MPa for reference
    pressure_MPa = compression_pressure / 10

    # Force per unit area
    force_per_cm2 = compression_force_kN / part_area

    # Compression stroke estimation (based on material thickness)
    compression_stroke = material_thickness * 0.3  # ~30% compression typical

    # Press sizing (standard sizes)
    standard_presses = [50, 100, 150, 200, 300, 400, 500, 800, 1000, 1500, 2000]
    recommended_press = next(
        (size for size in standard_presses if size >= press_tonnage * 1.2),
        press_tonnage * 1.3
    )

    warnings = []
    recommendations = []

    if compression_pressure > 800:
        warnings.append("Wysokie ciśnienie - sprawdź wytrzymałość formy")
    if material_thickness > 5:
        recommendations.append("Rozważ podgrzewanie wstępne dla grubych materiałów")

    recommendations.append("Zapewnij równomierny rozkład ciśnienia")

    return {
        "status": "success",
        "compression_force_kN": round(compression_force_kN, 1),
        "press_tonnage": round(press_tonnage, 1),
        "pressure_MPa": round(pressure_MPa, 1),
        "force_per_cm2_kN": round(force_per_cm2, 3),
        "compression_stroke_mm": round(compression_stroke, 1),
        "press_sizing": {
            "minimum_tonnage": round(press_tonnage, 0),
            "recommended_press_t": round(recommended_press, 0)
        },
        "inputs": {
            "part_area_cm2": part_area,
            "compression_pressure_bar": compression_pressure,
            "material_thickness_mm": material_thickness
        },
        "formula": "F = A × P / 100 [kN]",
        "warnings": warnings,
        "recommendations": recommendations,
        "recommendation_pl": f"Wymagana prasa: min. {round(press_tonnage, 0)}t, "
                            f"zalecana: {round(recommended_press, 0)}t"
    }


# =============================================================================
# TOOL LIST EXPORT
# =============================================================================

FORCE_TOOLS = [
    calculate_lateral_forces,
    calculate_ejection_force,
    calculate_compression_force,
]
