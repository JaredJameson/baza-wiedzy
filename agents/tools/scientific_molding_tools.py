"""
Scientific Molding Tools for ARGUS Agent.

Agent tools based on Scientific Molding Pocket Guide calculations.
These tools enable the AI assistant to perform scientific molding
calculations and validations.
"""

import logging
from typing import Dict, Any, Optional
from langchain_core.tools import tool

from argus.calculations.scientific_molding_calculations import (
    calculate_intensification_ratio,
    calculate_dryer_sizing,
    calculate_screw_wear,
    calculate_barrel_residence_time,
    calculate_chiller_requirements,
    validate_scientific_process,
)

logger = logging.getLogger(__name__)


# =============================================================================
# INTENSIFICATION RATIO TOOLS
# =============================================================================

@tool
def calculate_intensification_ratio_tool(
    screw_diameter_mm: Optional[float] = None,
    hydraulic_cylinder_diameter_mm: Optional[float] = None,
    num_hydraulic_cylinders: int = 1,
    plastic_pressure_bar: Optional[float] = None,
    hydraulic_pressure_bar: Optional[float] = None
) -> Dict[str, Any]:
    """
    Calculate the intensification ratio of an injection molding machine.

    The intensification ratio determines how hydraulic pressure is multiplied
    to create plastic pressure. Higher ratios mean more plastic pressure
    for the same hydraulic pressure.

    Methods available:
    1. From pressure measurements (provide both pressures)
    2. From cylinder geometry (provide diameters)
    3. Estimation from screw diameter only

    Typical intensification ratios are 8:1 to 12:1.

    Args:
        screw_diameter_mm: Injection screw diameter [mm]
        hydraulic_cylinder_diameter_mm: Hydraulic cylinder diameter [mm]
        num_hydraulic_cylinders: Number of hydraulic cylinders (1 or 2)
        plastic_pressure_bar: Measured plastic/cavity pressure [bar]
        hydraulic_pressure_bar: Measured hydraulic pressure [bar]

    Returns:
        Dict with intensification_ratio, pressures, and notes

    Example:
        For a 45mm screw with 160mm hydraulic cylinder:
        calculate_intensification_ratio_tool(
            screw_diameter_mm=45,
            hydraulic_cylinder_diameter_mm=160
        )
    """
    try:
        result = calculate_intensification_ratio(
            plastic_pressure_bar=plastic_pressure_bar,
            hydraulic_pressure_bar=hydraulic_pressure_bar,
            screw_diameter_mm=screw_diameter_mm,
            hydraulic_cylinder_diameter_mm=hydraulic_cylinder_diameter_mm,
            num_hydraulic_cylinders=num_hydraulic_cylinders
        )
        return result.to_dict()
    except Exception as e:
        logger.error(f"Intensification ratio calculation failed: {e}")
        return {
            "error": str(e),
            "help": "Provide either: pressures, cylinder diameters, or screw diameter"
        }


# =============================================================================
# DRYER SIZING TOOLS
# =============================================================================

@tool
def calculate_dryer_capacity(
    shot_weight_g: float,
    cycle_time_s: float,
    material: str,
    drying_time_hours: Optional[float] = None
) -> Dict[str, Any]:
    """
    Calculate material dryer capacity requirements.

    Determines the required dryer capacity based on material consumption
    rate and drying time. Ensures residence time in hopper exceeds
    the required drying time.

    Formula:
    - Consumption = (Shot_g × 3600) / (Cycle_s × 1000) [kg/hr]
    - Dryer Capacity = Consumption × Drying_Time × Safety_Factor

    Args:
        shot_weight_g: Total shot weight including runners [grams]
        cycle_time_s: Total cycle time [seconds]
        material: Material type (e.g., 'PA66', 'PC', 'ABS')
        drying_time_hours: Override drying time, otherwise uses standard

    Returns:
        Dict with consumption rate, recommended capacity, and notes

    Example:
        For PA66 parts with 50g shot, 25s cycle:
        calculate_dryer_capacity(
            shot_weight_g=50,
            cycle_time_s=25,
            material='PA66'
        )
    """
    try:
        result = calculate_dryer_sizing(
            shot_weight_g=shot_weight_g,
            cycle_time_s=cycle_time_s,
            material=material,
            drying_time_hours=drying_time_hours
        )
        return result.to_dict()
    except Exception as e:
        logger.error(f"Dryer sizing calculation failed: {e}")
        return {"error": str(e)}


# =============================================================================
# SCREW/BARREL WEAR TOOLS
# =============================================================================

@tool
def check_screw_barrel_wear(
    barrel_diameter_mm: float,
    screw_diameter_mm: float,
    design_clearance_mm: Optional[float] = None
) -> Dict[str, Any]:
    """
    Assess screw and barrel wear condition from measurements.

    Compares measured clearance against design specification to
    determine wear level. Excessive wear causes:
    - Inconsistent shot weight
    - Poor color/additive mixing
    - Material degradation
    - Process instability

    Formula:
    - Design Clearance = 0.001 × Screw_Diameter (if not known)
    - Actual Clearance = (Barrel_D - Screw_D) / 2
    - Wear = Actual - Design

    Args:
        barrel_diameter_mm: Measured barrel inner diameter [mm]
        screw_diameter_mm: Measured screw flight diameter [mm]
        design_clearance_mm: Original design clearance if known [mm]

    Returns:
        Dict with clearances, wear amount, condition assessment

    Example:
        For 45mm screw with measured barrel 45.15mm:
        check_screw_barrel_wear(
            barrel_diameter_mm=45.15,
            screw_diameter_mm=45.0
        )
    """
    try:
        result = calculate_screw_wear(
            barrel_diameter_mm=barrel_diameter_mm,
            screw_diameter_mm=screw_diameter_mm,
            design_clearance_mm=design_clearance_mm
        )
        return result.to_dict()
    except Exception as e:
        logger.error(f"Screw wear calculation failed: {e}")
        return {"error": str(e)}


# =============================================================================
# BARREL RESIDENCE TIME TOOLS
# =============================================================================

@tool
def calculate_residence_time(
    shot_weight_g: float,
    cycle_time_s: float,
    screw_diameter_mm: float,
    material: str,
    l_d_ratio: float = 20.0
) -> Dict[str, Any]:
    """
    Calculate barrel residence time to prevent material degradation.

    Residence time is how long material stays in the heated barrel.
    Excessive residence time causes:
    - Thermal degradation
    - Color changes (yellowing)
    - Property loss
    - Brittleness

    Formula:
    - Barrel Volume = π/4 × D² × L
    - Shots in Barrel = Effective Volume / Shot Weight
    - Residence Time = Shots × Cycle Time

    Args:
        shot_weight_g: Total shot weight [grams]
        cycle_time_s: Cycle time [seconds]
        screw_diameter_mm: Screw diameter [mm]
        material: Material type for max residence lookup
        l_d_ratio: Length/Diameter ratio (default 20:1)

    Returns:
        Dict with residence time, shots in barrel, acceptability

    Example:
        For PA66 with 50g shot, 25s cycle, 45mm screw:
        calculate_residence_time(
            shot_weight_g=50,
            cycle_time_s=25,
            screw_diameter_mm=45,
            material='PA66'
        )
    """
    try:
        result = calculate_barrel_residence_time(
            shot_weight_g=shot_weight_g,
            cycle_time_s=cycle_time_s,
            screw_diameter_mm=screw_diameter_mm,
            material=material,
            l_d_ratio=l_d_ratio
        )
        return result.to_dict()
    except Exception as e:
        logger.error(f"Residence time calculation failed: {e}")
        return {"error": str(e)}


# =============================================================================
# COOLING/CHILLER TOOLS
# =============================================================================

@tool
def calculate_cooling_requirements(
    shot_weight_g: float,
    cycle_time_s: float,
    material: str,
    wall_thickness_mm: float,
    num_cavities: int = 1,
    coolant_temp_c: float = 20.0
) -> Dict[str, Any]:
    """
    Calculate mold cooling and chiller requirements.

    Determines heat removal, cooling power, and flow rate needed
    to maintain cycle time. Essential for:
    - Chiller sizing
    - Cooling circuit design
    - Temperature control setup

    Formulas:
    - Cooling Time = 2 sec/mm² × H²
    - Heat to Remove = Mass × Cp × ΔT
    - Cooling Power = Heat / Cycle Time
    - Flow Rate = Power / (4.18 × ΔT_coolant)

    Args:
        shot_weight_g: Shot weight per cavity [grams]
        cycle_time_s: Target cycle time [seconds]
        material: Material type
        wall_thickness_mm: Maximum wall thickness [mm]
        num_cavities: Number of cavities
        coolant_temp_c: Coolant supply temperature [°C]

    Returns:
        Dict with heat removal, cooling power, flow rate, chiller sizing

    Example:
        For 4-cavity ABS mold, 100g total shot, 3mm walls:
        calculate_cooling_requirements(
            shot_weight_g=100,
            cycle_time_s=30,
            material='ABS',
            wall_thickness_mm=3.0,
            num_cavities=4
        )
    """
    try:
        result = calculate_chiller_requirements(
            shot_weight_g=shot_weight_g,
            cycle_time_s=cycle_time_s,
            material=material,
            wall_thickness_mm=wall_thickness_mm,
            num_cavities=num_cavities,
            coolant_temp_c=coolant_temp_c
        )
        return result.to_dict()
    except Exception as e:
        logger.error(f"Cooling requirements calculation failed: {e}")
        return {"error": str(e)}


# =============================================================================
# PROCESS VALIDATION TOOLS
# =============================================================================

@tool
def validate_scientific_molding_process(
    material: str,
    shot_weight_g: float,
    cycle_time_s: float,
    screw_diameter_mm: float,
    barrel_capacity_g: Optional[float] = None,
    hydraulic_pressure_bar: Optional[float] = None,
    intensification_ratio: Optional[float] = None,
    melt_temp_c: Optional[float] = None,
    mold_temp_c: Optional[float] = None
) -> Dict[str, Any]:
    """
    Validate process parameters against scientific molding principles.

    Performs comprehensive validation including:
    1. Barrel utilization (20-80% recommended)
    2. Residence time (material-specific limits)
    3. Pressure capability
    4. Temperature ranges

    This is based on the 7-Step Scientific Troubleshooting methodology
    from the Scientific Molding Pocket Guide.

    Args:
        material: Material type
        shot_weight_g: Total shot weight [grams]
        cycle_time_s: Cycle time [seconds]
        screw_diameter_mm: Screw diameter [mm]
        barrel_capacity_g: Known barrel capacity [grams]
        hydraulic_pressure_bar: Available hydraulic pressure [bar]
        intensification_ratio: Known intensification ratio
        melt_temp_c: Current melt temperature [°C]
        mold_temp_c: Current mold temperature [°C]

    Returns:
        Dict with validation results, pass/fail status, recommendations

    Example:
        validate_scientific_molding_process(
            material='PA66_GF30',
            shot_weight_g=85,
            cycle_time_s=28,
            screw_diameter_mm=45,
            melt_temp_c=285,
            hydraulic_pressure_bar=140,
            intensification_ratio=10.5
        )
    """
    try:
        result = validate_scientific_process(
            material=material,
            shot_weight_g=shot_weight_g,
            cycle_time_s=cycle_time_s,
            screw_diameter_mm=screw_diameter_mm,
            barrel_capacity_g=barrel_capacity_g,
            hydraulic_pressure_bar=hydraulic_pressure_bar,
            intensification_ratio=intensification_ratio,
            melt_temp_c=melt_temp_c,
            mold_temp_c=mold_temp_c
        )
        return result
    except Exception as e:
        logger.error(f"Scientific process validation failed: {e}")
        return {"error": str(e)}


# =============================================================================
# QUICK CALCULATION TOOLS
# =============================================================================

@tool
def convert_hydraulic_to_plastic_pressure(
    hydraulic_pressure_bar: float,
    intensification_ratio: float
) -> Dict[str, Any]:
    """
    Convert hydraulic pressure to plastic/cavity pressure.

    Simple conversion using intensification ratio.
    Plastic Pressure = Hydraulic Pressure × Intensification Ratio

    Args:
        hydraulic_pressure_bar: Hydraulic gauge pressure [bar]
        intensification_ratio: Machine's intensification ratio

    Returns:
        Dict with plastic pressure in bar and psi

    Example:
        convert_hydraulic_to_plastic_pressure(
            hydraulic_pressure_bar=100,
            intensification_ratio=10.5
        )
    """
    plastic_pressure_bar = hydraulic_pressure_bar * intensification_ratio
    plastic_pressure_psi = plastic_pressure_bar * 14.504

    return {
        "hydraulic_pressure_bar": hydraulic_pressure_bar,
        "intensification_ratio": intensification_ratio,
        "plastic_pressure_bar": round(plastic_pressure_bar, 1),
        "plastic_pressure_psi": round(plastic_pressure_psi, 0),
        "note": "Actual cavity pressure depends on flow path and part geometry"
    }


@tool
def calculate_material_consumption(
    shot_weight_g: float,
    cycle_time_s: float,
    hours_per_shift: float = 8.0
) -> Dict[str, Any]:
    """
    Calculate material consumption rate for production planning.

    Formulas:
    - kg/hr = (Shot_g × 3600) / (Cycle_s × 1000)
    - Shots/hr = 3600 / Cycle_s

    Args:
        shot_weight_g: Total shot weight [grams]
        cycle_time_s: Cycle time [seconds]
        hours_per_shift: Hours per production shift

    Returns:
        Dict with consumption rates and shift requirements

    Example:
        calculate_material_consumption(
            shot_weight_g=75,
            cycle_time_s=20,
            hours_per_shift=8
        )
    """
    shots_per_hour = 3600 / cycle_time_s
    kg_per_hour = (shot_weight_g * 3600) / (cycle_time_s * 1000)
    kg_per_shift = kg_per_hour * hours_per_shift
    parts_per_shift = shots_per_hour * hours_per_shift

    return {
        "shots_per_hour": round(shots_per_hour, 1),
        "kg_per_hour": round(kg_per_hour, 2),
        "kg_per_shift": round(kg_per_shift, 1),
        "parts_per_shift": round(parts_per_shift, 0),
        "hours_per_shift": hours_per_shift,
        "tip": "Add 2-3% for startup scrap and color changes"
    }


# =============================================================================
# TOOL LISTS
# =============================================================================

SCIENTIFIC_MOLDING_TOOLS = [
    calculate_intensification_ratio_tool,
    calculate_dryer_capacity,
    check_screw_barrel_wear,
    calculate_residence_time,
    calculate_cooling_requirements,
    validate_scientific_molding_process,
    convert_hydraulic_to_plastic_pressure,
    calculate_material_consumption,
]

__all__ = [
    # Tools
    "calculate_intensification_ratio_tool",
    "calculate_dryer_capacity",
    "check_screw_barrel_wear",
    "calculate_residence_time",
    "calculate_cooling_requirements",
    "validate_scientific_molding_process",
    "convert_hydraulic_to_plastic_pressure",
    "calculate_material_consumption",
    # List
    "SCIENTIFIC_MOLDING_TOOLS",
]
