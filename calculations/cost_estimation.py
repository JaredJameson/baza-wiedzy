"""
Mold Cost Estimation Engine.

Complete cost estimation system for injection molds.
Source: Injection Mold Design Engineering, Chapter 3

Implements:
- Eq 3.1: Total Part Cost
- Eq 3.2: Mold Cost Per Part  
- Eq 3.3: Material Cost Per Part
- Eq 3.4: Processing Cost Per Part
- Eq 3.7: Total Mold Cost
- Eq 3.9: Mold Base Cost
- Eq 3.19: Cavity Machining Cost
- Eq 3.24: Cavity Finishing Time
- Eq 3.25: Mold Customization Cost
- Eq 3.26: Total Production Cost
- Eq 3.27: Total Production Time
- Eq 3.28: Average Part Cost
"""

import math
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum

from argus.calculations.cost_tables import (
    get_maintenance_coefficient,
    get_waste_coefficient,
    get_efficiency_coefficient,
    get_cavity_discount,
    get_finishing_rate,
    calculate_finishing_time,
    get_machine_rate,
    get_labor_rate,
    estimate_complexity,
    FEED_SYSTEM_COEFFICIENTS,
    COOLING_SYSTEM_COEFFICIENTS,
    EJECTOR_SYSTEM_COEFFICIENTS,
    STRUCTURAL_SYSTEM_COEFFICIENTS,
    OTHER_CUSTOMIZATION_COEFFICIENTS,
)


# =============================================================================
# DATA CLASSES
# =============================================================================

@dataclass
class PartSpecification:
    """Part geometry and material specification."""
    volume_cm3: float
    surface_area_m2: float
    projected_area_cm2: float
    wall_thickness_mm: float
    
    # Material
    material_name: str
    material_density_g_cm3: float
    material_cost_per_kg: float
    
    # Complexity
    num_features: int = 10
    num_undercuts: int = 0
    tolerance_tight: bool = False
    surface_finish: str = "C3"
    
    @property
    def weight_g(self) -> float:
        """Part weight in grams."""
        return self.volume_cm3 * self.material_density_g_cm3


@dataclass
class MoldSpecification:
    """Mold design specification."""
    num_cavities: int = 1
    
    # Materials
    mold_base_material: str = "P20"
    cavity_material: str = "P20"
    
    # Systems
    feed_system: str = "cold_runner_2plate"
    cooling_system: str = "straight_lines"
    ejector_system: str = "round_pins"
    structural_system: str = "planar_parting"
    
    # Other customizations
    customizations: List[str] = field(default_factory=list)
    
    # Machine
    machine_tonnage: int = 100
    molding_mode: str = "fully_automatic"


@dataclass
class ProductionParameters:
    """Production volume and timing parameters."""
    total_quantity: int
    annual_quantity: int = 0
    mold_lifetime_parts: int = 500000
    
    # Regrind
    use_regrind: bool = False
    regrind_fraction: float = 0.0
    regrind_efficiency: float = 0.85


@dataclass
class CostBreakdown:
    """Complete cost breakdown."""
    # Part costs
    material_cost_per_part: float
    processing_cost_per_part: float
    mold_cost_per_part: float
    total_cost_per_part: float
    
    # Mold costs
    mold_base_cost: float
    cavity_set_cost: float
    customization_cost: float
    total_mold_cost: float
    
    # Production costs
    total_production_cost: float
    average_part_cost: float
    
    # Timing
    cycle_time_s: float
    mold_lead_time_days: float
    production_time_days: float
    
    # Details
    details: Dict[str, Any] = field(default_factory=dict)


# =============================================================================
# COST FORMULAS
# =============================================================================

def calculate_material_cost_per_part(
    part_volume_cm3: float,
    material_density_g_cm3: float,
    material_cost_per_kg: float,
    feed_system: str = "cold_runner",
    use_regrind: bool = False,
    regrind_fraction: float = 0.0,
    regrind_efficiency: float = 0.85
) -> Dict[str, float]:
    """
    Eq 3.3: Material Cost Per Part.
    
    C_material = (V × ρ × c × f_waste) / (1 - f_regrind × η_regrind)
    
    Args:
        part_volume_cm3: Part volume in cm³
        material_density_g_cm3: Material density in g/cm³
        material_cost_per_kg: Material cost in USD/kg
        feed_system: Feed system type (cold_runner, hot_runner_thermal, hot_runner_valve)
        use_regrind: Whether regrind is used
        regrind_fraction: Fraction of regrind (0-1)
        regrind_efficiency: Regrind cost efficiency (typically 0.85)
    
    Returns:
        Dictionary with cost breakdown
    """
    # Part weight in kg
    part_weight_kg = (part_volume_cm3 * material_density_g_cm3) / 1000
    
    # Waste coefficient from Table 3.3
    waste_coeff = get_waste_coefficient(feed_system)
    
    # Regrind adjustment
    if use_regrind and regrind_fraction > 0:
        regrind_factor = 1 - (regrind_fraction * regrind_efficiency)
    else:
        regrind_factor = 1.0
    
    # Material cost
    material_cost = (part_weight_kg * material_cost_per_kg * waste_coeff) / regrind_factor
    
    return {
        "material_cost_per_part": round(material_cost, 4),
        "part_weight_kg": round(part_weight_kg, 4),
        "waste_coefficient": waste_coeff,
        "waste_percent": round((waste_coeff - 1) * 100, 1),
        "regrind_factor": round(regrind_factor, 3)
    }


def calculate_processing_cost_per_part(
    machine_rate_usd_h: float,
    cycle_time_s: float,
    num_cavities: int = 1,
    molding_mode: str = "fully_automatic"
) -> Dict[str, float]:
    """
    Eq 3.4: Processing Cost Per Part.
    
    C_processing = (R_machine × t_cycle × f_efficiency) / n_cavities
    
    Args:
        machine_rate_usd_h: Machine hourly rate in USD/h
        cycle_time_s: Cycle time in seconds
        num_cavities: Number of cavities
        molding_mode: Automation level (manual, semi_automatic, fully_automatic, robotic)
    
    Returns:
        Dictionary with cost breakdown
    """
    # Efficiency coefficient from Table 3.4
    efficiency_coeff = get_efficiency_coefficient(molding_mode)
    
    # Convert cycle time to hours
    cycle_time_h = cycle_time_s / 3600
    
    # Processing cost per part
    processing_cost = (machine_rate_usd_h * cycle_time_h * efficiency_coeff) / num_cavities
    
    # Parts per hour
    parts_per_hour = (3600 / cycle_time_s) * num_cavities / efficiency_coeff
    
    return {
        "processing_cost_per_part": round(processing_cost, 4),
        "efficiency_coefficient": efficiency_coeff,
        "parts_per_hour": round(parts_per_hour, 1),
        "machine_rate_usd_h": machine_rate_usd_h
    }


def calculate_mold_cost_per_part(
    total_mold_cost: float,
    production_quantity: int,
    mold_material: str = "P20",
    plastic_type: str = "thermoplastic"
) -> Dict[str, float]:
    """
    Eq 3.2: Mold Cost Per Part.
    
    C_mold_per_part = (C_mold × f_maintenance) / n_lifetime
    
    Args:
        total_mold_cost: Total mold cost in USD
        production_quantity: Total parts to produce
        mold_material: Mold material (aluminum, p20, h13)
        plastic_type: thermoplastic or thermoset
    
    Returns:
        Dictionary with cost breakdown
    """
    # Maintenance coefficient from Table 3.2
    maintenance_coeff = get_maintenance_coefficient(mold_material, plastic_type)
    
    # Mold cost per part with maintenance
    mold_cost_per_part = (total_mold_cost * (1 + maintenance_coeff)) / production_quantity
    
    return {
        "mold_cost_per_part": round(mold_cost_per_part, 4),
        "maintenance_coefficient": maintenance_coeff,
        "maintenance_cost_total": round(total_mold_cost * maintenance_coeff, 2),
        "effective_mold_cost": round(total_mold_cost * (1 + maintenance_coeff), 2)
    }


def calculate_total_part_cost(
    material_cost_per_part: float,
    processing_cost_per_part: float,
    mold_cost_per_part: float
) -> Dict[str, float]:
    """
    Eq 3.1: Total Part Cost.
    
    C_part = C_mold_per_part + C_material + C_processing
    """
    total = material_cost_per_part + processing_cost_per_part + mold_cost_per_part
    
    return {
        "total_cost_per_part": round(total, 4),
        "material_cost_per_part": round(material_cost_per_part, 4),
        "processing_cost_per_part": round(processing_cost_per_part, 4),
        "mold_cost_per_part": round(mold_cost_per_part, 4),
        "cost_breakdown_percent": {
            "material": round(material_cost_per_part / total * 100, 1),
            "processing": round(processing_cost_per_part / total * 100, 1),
            "mold": round(mold_cost_per_part / total * 100, 1)
        }
    }


# =============================================================================
# MOLD COST FORMULAS
# =============================================================================

def calculate_mold_base_cost(
    mold_length_mm: float,
    mold_width_mm: float,
    mold_height_mm: float,
    material: str = "P20",
    material_cost_per_kg: float = 11.6
) -> Dict[str, float]:
    """
    Eq 3.9: Mold Base Cost.
    
    C_mold_base = M_base × c_material × f_machining
    
    Args:
        mold_length_mm: Mold length in mm
        mold_width_mm: Mold width in mm
        mold_height_mm: Mold height in mm
        material: Mold base material
        material_cost_per_kg: Material cost in USD/kg
    
    Returns:
        Dictionary with cost breakdown
    """
    # Steel density ~7.85 g/cm³
    steel_density = 7.85e-6  # kg/mm³
    
    # Mold base volume and mass
    volume_mm3 = mold_length_mm * mold_width_mm * mold_height_mm
    # Utilization factor ~0.6 (not solid block)
    utilization = 0.6
    mass_kg = volume_mm3 * steel_density * utilization
    
    # Machining factor (typical 2.5-3.5)
    machining_factor = 3.0
    
    # Base cost
    base_cost = mass_kg * material_cost_per_kg * machining_factor
    
    return {
        "mold_base_cost": round(base_cost, 2),
        "mass_kg": round(mass_kg, 2),
        "material_cost": round(mass_kg * material_cost_per_kg, 2),
        "machining_cost": round(base_cost - mass_kg * material_cost_per_kg, 2),
        "dimensions_mm": f"{mold_length_mm} × {mold_width_mm} × {mold_height_mm}"
    }


def calculate_cavity_set_cost(
    cavity_volume_cm3: float,
    cavity_surface_area_m2: float,
    num_cavities: int = 1,
    surface_finish: str = "C3",
    complexity_factor: float = 1.0,
    labor_rate: float = 55.0
) -> Dict[str, float]:
    """
    Eq 3.19 + 3.24: Cavity Set Cost (machining + finishing).
    
    Args:
        cavity_volume_cm3: Volume to be removed in cm³
        cavity_surface_area_m2: Cavity surface area in m²
        num_cavities: Number of cavities
        surface_finish: SPI finish level
        complexity_factor: Geometric complexity multiplier
        labor_rate: Labor rate in USD/h
    
    Returns:
        Dictionary with cost breakdown
    """
    # Machining time estimate (cm³/h varies by complexity)
    machining_rate_cm3_h = 5.0 / complexity_factor  # cm³/h
    machining_time_h = cavity_volume_cm3 / machining_rate_cm3_h
    
    # Finishing time from Table 3.11
    finishing_time_h = calculate_finishing_time(cavity_surface_area_m2, surface_finish)
    
    # Cavity discount for multiple cavities (Table 3.10)
    discount = get_cavity_discount(num_cavities)
    
    # Single cavity cost
    single_cavity_cost = (machining_time_h + finishing_time_h) * labor_rate * complexity_factor
    
    # Total with discount
    total_cost = single_cavity_cost * num_cavities * discount
    
    return {
        "cavity_set_cost": round(total_cost, 2),
        "single_cavity_cost": round(single_cavity_cost, 2),
        "machining_time_h": round(machining_time_h, 2),
        "finishing_time_h": round(finishing_time_h, 2),
        "cavity_discount": discount,
        "num_cavities": num_cavities
    }


def calculate_customization_cost(
    cavity_set_cost: float,
    mold_base_cost: float,
    feed_system: str = "cold_runner_2plate",
    cooling_system: str = "straight_lines",
    ejector_system: str = "round_pins",
    structural_system: str = "planar_parting",
    other_customizations: List[str] = None
) -> Dict[str, float]:
    """
    Eq 3.25: Mold Customization Cost.
    
    C_customization = Σ(f_i_cavity × C_cavity + f_i_mold × C_mold_base)
    
    Args:
        cavity_set_cost: Total cavity set cost
        mold_base_cost: Mold base cost
        feed_system: Feed system type
        cooling_system: Cooling system type
        ejector_system: Ejector system type
        structural_system: Structural system type
        other_customizations: List of other customization keys
    
    Returns:
        Dictionary with customization breakdown
    """
    customization_details = {}
    total_customization = 0.0
    
    # Feed system
    if feed_system in FEED_SYSTEM_COEFFICIENTS:
        coeffs = FEED_SYSTEM_COEFFICIENTS[feed_system]
        cost = (coeffs["cavity_coefficient"] * cavity_set_cost + 
                coeffs["mold_coefficient"] * mold_base_cost)
        customization_details["feed_system"] = {
            "type": feed_system,
            "cost": round(cost, 2),
            "notes": coeffs.get("notes", "")
        }
        total_customization += cost
    
    # Cooling system
    if cooling_system in COOLING_SYSTEM_COEFFICIENTS:
        coeffs = COOLING_SYSTEM_COEFFICIENTS[cooling_system]
        cost = (coeffs["cavity_coefficient"] * cavity_set_cost + 
                coeffs["mold_coefficient"] * mold_base_cost)
        customization_details["cooling_system"] = {
            "type": cooling_system,
            "cost": round(cost, 2),
            "notes": coeffs.get("notes", "")
        }
        total_customization += cost
    
    # Ejector system
    if ejector_system in EJECTOR_SYSTEM_COEFFICIENTS:
        coeffs = EJECTOR_SYSTEM_COEFFICIENTS[ejector_system]
        cost = (coeffs["cavity_coefficient"] * cavity_set_cost + 
                coeffs["mold_coefficient"] * mold_base_cost)
        customization_details["ejector_system"] = {
            "type": ejector_system,
            "cost": round(cost, 2),
            "notes": coeffs.get("notes", "")
        }
        total_customization += cost
    
    # Structural system
    if structural_system in STRUCTURAL_SYSTEM_COEFFICIENTS:
        coeffs = STRUCTURAL_SYSTEM_COEFFICIENTS[structural_system]
        cost = (coeffs["cavity_coefficient"] * cavity_set_cost + 
                coeffs["mold_coefficient"] * mold_base_cost)
        customization_details["structural_system"] = {
            "type": structural_system,
            "cost": round(cost, 2),
            "notes": coeffs.get("notes", "")
        }
        total_customization += cost
    
    # Other customizations
    if other_customizations:
        for custom in other_customizations:
            if custom in OTHER_CUSTOMIZATION_COEFFICIENTS:
                coeffs = OTHER_CUSTOMIZATION_COEFFICIENTS[custom]
                cost = (coeffs["cavity_coefficient"] * cavity_set_cost + 
                        coeffs["mold_coefficient"] * mold_base_cost)
                customization_details[custom] = {
                    "cost": round(cost, 2),
                    "notes": coeffs.get("notes", "")
                }
                total_customization += cost
    
    return {
        "customization_cost": round(total_customization, 2),
        "details": customization_details,
        "customization_percent": round(total_customization / (cavity_set_cost + mold_base_cost) * 100, 1)
    }


def calculate_total_mold_cost(
    mold_base_cost: float,
    cavity_set_cost: float,
    customization_cost: float
) -> Dict[str, float]:
    """
    Eq 3.7: Total Mold Cost.
    
    C_mold = C_mold_base + C_cavity_sets + C_customization
    """
    total = mold_base_cost + cavity_set_cost + customization_cost
    
    return {
        "total_mold_cost": round(total, 2),
        "mold_base_cost": round(mold_base_cost, 2),
        "cavity_set_cost": round(cavity_set_cost, 2),
        "customization_cost": round(customization_cost, 2),
        "cost_breakdown_percent": {
            "mold_base": round(mold_base_cost / total * 100, 1),
            "cavity_sets": round(cavity_set_cost / total * 100, 1),
            "customization": round(customization_cost / total * 100, 1)
        }
    }


# =============================================================================
# PRODUCTION COST AND BREAKEVEN ANALYSIS
# =============================================================================

def calculate_total_production_cost(
    fixed_cost: float,
    marginal_cost_per_part: float,
    total_quantity: int
) -> Dict[str, float]:
    """
    Eq 3.26: Total Production Cost.
    
    C_total = C_fixed + n × C_marginal
    """
    total = fixed_cost + (total_quantity * marginal_cost_per_part)
    
    return {
        "total_production_cost": round(total, 2),
        "fixed_cost": round(fixed_cost, 2),
        "marginal_cost_per_part": round(marginal_cost_per_part, 4),
        "total_quantity": total_quantity,
        "variable_cost": round(total_quantity * marginal_cost_per_part, 2)
    }


def calculate_average_part_cost(
    fixed_cost: float,
    marginal_cost_per_part: float,
    total_quantity: int
) -> Dict[str, float]:
    """
    Eq 3.28: Average Part Cost.
    
    C_avg = C_fixed / n + C_marginal
    """
    if total_quantity <= 0:
        return {"error": "Quantity must be positive"}
    
    fixed_per_part = fixed_cost / total_quantity
    average = fixed_per_part + marginal_cost_per_part
    
    return {
        "average_part_cost": round(average, 4),
        "fixed_cost_per_part": round(fixed_per_part, 4),
        "marginal_cost_per_part": round(marginal_cost_per_part, 4),
        "total_quantity": total_quantity
    }


def calculate_breakeven_quantity(
    fixed_cost_option1: float,
    marginal_cost_option1: float,
    fixed_cost_option2: float,
    marginal_cost_option2: float
) -> Dict[str, Any]:
    """
    Calculate breakeven quantity between two manufacturing options.
    
    At breakeven: C_fixed1 + n × C_marginal1 = C_fixed2 + n × C_marginal2
    Solving: n = (C_fixed2 - C_fixed1) / (C_marginal1 - C_marginal2)
    
    Args:
        fixed_cost_option1: Fixed cost for option 1 (e.g., cold runner)
        marginal_cost_option1: Per-part cost for option 1
        fixed_cost_option2: Fixed cost for option 2 (e.g., hot runner)
        marginal_cost_option2: Per-part cost for option 2
    
    Returns:
        Breakeven analysis
    """
    delta_marginal = marginal_cost_option1 - marginal_cost_option2
    delta_fixed = fixed_cost_option2 - fixed_cost_option1
    
    if delta_marginal <= 0:
        return {
            "breakeven_quantity": None,
            "recommendation": "Option 1 is always cheaper (lower fixed AND lower marginal cost)",
            "error": "No breakeven point exists"
        }
    
    breakeven_qty = delta_fixed / delta_marginal
    
    if breakeven_qty < 0:
        return {
            "breakeven_quantity": None,
            "recommendation": "Option 2 is always cheaper",
            "error": "Negative breakeven indicates option 2 always wins"
        }
    
    return {
        "breakeven_quantity": int(math.ceil(breakeven_qty)),
        "recommendation": f"Use Option 1 for < {int(breakeven_qty):,} parts, Option 2 for > {int(breakeven_qty):,} parts",
        "cost_at_breakeven": round(fixed_cost_option1 + breakeven_qty * marginal_cost_option1, 2),
        "marginal_savings_per_part": round(delta_marginal, 4),
        "additional_fixed_cost": round(delta_fixed, 2)
    }


def calculate_production_time(
    mold_lead_time_days: float,
    cycle_time_s: float,
    num_cavities: int,
    total_quantity: int,
    hours_per_day: float = 20.0
) -> Dict[str, float]:
    """
    Eq 3.27: Total Production Time.
    
    t_total = t_initial + n × t_marginal
    """
    # Parts per hour
    parts_per_hour = (3600 / cycle_time_s) * num_cavities
    
    # Production hours
    production_hours = total_quantity / parts_per_hour
    production_days = production_hours / hours_per_day
    
    # Total time
    total_days = mold_lead_time_days + production_days
    
    return {
        "total_time_days": round(total_days, 1),
        "mold_lead_time_days": mold_lead_time_days,
        "production_time_days": round(production_days, 1),
        "production_hours": round(production_hours, 1),
        "parts_per_hour": round(parts_per_hour, 1),
        "hours_per_day": hours_per_day
    }


# =============================================================================
# COMPLETE COST ESTIMATION
# =============================================================================

def estimate_mold_cost(
    part: PartSpecification,
    mold: MoldSpecification,
    production: ProductionParameters
) -> CostBreakdown:
    """
    Complete mold cost estimation using all Chapter 3 formulas.
    
    Args:
        part: Part specification
        mold: Mold specification
        production: Production parameters
    
    Returns:
        Complete cost breakdown
    """
    
    # Estimate mold dimensions based on part + clearance
    mold_length = max(part.projected_area_cm2 ** 0.5 * 10 * 2, 200)  # mm
    mold_width = mold_length * 0.8
    mold_height = mold_length * 0.5
    
    # Complexity factors
    complexity = estimate_complexity(
        num_features=part.num_features,
        tolerance_tight=part.tolerance_tight,
        surface_finish=part.surface_finish,
        num_undercuts=part.num_undercuts
    )
    
    # === MOLD COSTS ===
    
    # Mold base cost
    mold_base = calculate_mold_base_cost(
        mold_length_mm=mold_length,
        mold_width_mm=mold_width,
        mold_height_mm=mold_height,
        material=mold.mold_base_material
    )
    
    # Cavity set cost
    cavity_sets = calculate_cavity_set_cost(
        cavity_volume_cm3=part.volume_cm3 * 1.5,  # Remove material around part
        cavity_surface_area_m2=part.surface_area_m2,
        num_cavities=mold.num_cavities,
        surface_finish=part.surface_finish,
        complexity_factor=complexity.total
    )
    
    # Customization cost
    customization = calculate_customization_cost(
        cavity_set_cost=cavity_sets["cavity_set_cost"],
        mold_base_cost=mold_base["mold_base_cost"],
        feed_system=mold.feed_system,
        cooling_system=mold.cooling_system,
        ejector_system=mold.ejector_system,
        structural_system=mold.structural_system,
        other_customizations=mold.customizations
    )
    
    # Total mold cost
    total_mold = calculate_total_mold_cost(
        mold_base_cost=mold_base["mold_base_cost"],
        cavity_set_cost=cavity_sets["cavity_set_cost"],
        customization_cost=customization["customization_cost"]
    )
    
    # === PART COSTS ===
    
    # Material cost per part
    material = calculate_material_cost_per_part(
        part_volume_cm3=part.volume_cm3,
        material_density_g_cm3=part.material_density_g_cm3,
        material_cost_per_kg=part.material_cost_per_kg,
        feed_system=mold.feed_system.split("_")[0] + "_" + mold.feed_system.split("_")[1] if "runner" in mold.feed_system else "cold_runner",
        use_regrind=production.use_regrind,
        regrind_fraction=production.regrind_fraction,
        regrind_efficiency=production.regrind_efficiency
    )
    
    # Estimate cycle time (simplified formula)
    # t_cycle ≈ 2 × wall_thickness² + 5 seconds (packing + cooling + mold open/close)
    cycle_time_s = 2 * (part.wall_thickness_mm ** 2) + 5
    cycle_time_s = max(cycle_time_s, 15)  # Minimum 15 seconds
    
    # Processing cost per part
    machine_rate = get_machine_rate(mold.machine_tonnage)
    processing = calculate_processing_cost_per_part(
        machine_rate_usd_h=machine_rate,
        cycle_time_s=cycle_time_s,
        num_cavities=mold.num_cavities,
        molding_mode=mold.molding_mode
    )
    
    # Mold cost per part
    mold_per_part = calculate_mold_cost_per_part(
        total_mold_cost=total_mold["total_mold_cost"],
        production_quantity=production.total_quantity,
        mold_material=mold.cavity_material,
        plastic_type="thermoplastic"
    )
    
    # Total part cost
    total_part = calculate_total_part_cost(
        material_cost_per_part=material["material_cost_per_part"],
        processing_cost_per_part=processing["processing_cost_per_part"],
        mold_cost_per_part=mold_per_part["mold_cost_per_part"]
    )
    
    # === PRODUCTION COSTS ===
    
    marginal_cost = material["material_cost_per_part"] + processing["processing_cost_per_part"]
    
    production_cost = calculate_total_production_cost(
        fixed_cost=total_mold["total_mold_cost"],
        marginal_cost_per_part=marginal_cost,
        total_quantity=production.total_quantity
    )
    
    average_cost = calculate_average_part_cost(
        fixed_cost=total_mold["total_mold_cost"],
        marginal_cost_per_part=marginal_cost,
        total_quantity=production.total_quantity
    )
    
    # Mold lead time estimate
    mold_lead_time = 28 + (complexity.total - 1) * 14  # 4-8 weeks
    
    # Production time
    production_time = calculate_production_time(
        mold_lead_time_days=mold_lead_time,
        cycle_time_s=cycle_time_s,
        num_cavities=mold.num_cavities,
        total_quantity=production.total_quantity
    )
    
    return CostBreakdown(
        # Part costs
        material_cost_per_part=material["material_cost_per_part"],
        processing_cost_per_part=processing["processing_cost_per_part"],
        mold_cost_per_part=mold_per_part["mold_cost_per_part"],
        total_cost_per_part=total_part["total_cost_per_part"],
        
        # Mold costs
        mold_base_cost=mold_base["mold_base_cost"],
        cavity_set_cost=cavity_sets["cavity_set_cost"],
        customization_cost=customization["customization_cost"],
        total_mold_cost=total_mold["total_mold_cost"],
        
        # Production
        total_production_cost=production_cost["total_production_cost"],
        average_part_cost=average_cost["average_part_cost"],
        
        # Timing
        cycle_time_s=cycle_time_s,
        mold_lead_time_days=mold_lead_time,
        production_time_days=production_time["production_time_days"],
        
        # Details
        details={
            "material": material,
            "processing": processing,
            "mold_per_part": mold_per_part,
            "total_part": total_part,
            "mold_base": mold_base,
            "cavity_sets": cavity_sets,
            "customization": customization,
            "total_mold": total_mold,
            "production": production_cost,
            "timing": production_time,
            "complexity": {
                "geometric": complexity.geometric,
                "tolerance": complexity.tolerance,
                "surface": complexity.surface,
                "undercuts": complexity.undercuts,
                "total": round(complexity.total, 2)
            }
        }
    )
