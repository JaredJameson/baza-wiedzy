"""
Cooling System Design.

Heat transfer and cooling calculations for injection mold design.
Source: Injection Mold Design Engineering, Chapter 9

Key calculations:
- Cooling time (Eq 9.5, 9.6, 9.8)
- Heat transfer rate and cooling power (Eq 9.10-9.11)
- Coolant flow rate (Eq 9.12-9.14)
- Cooling line sizing (diameter, depth, pitch)
- Reynolds number and pressure drop
"""

import math
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum


# =============================================================================
# COOLANT PROPERTIES DATABASE
# =============================================================================

@dataclass
class CoolantProperties:
    """Coolant thermal and flow properties."""
    name: str
    density: float  # kg/m³
    specific_heat: float  # J/kg°C
    viscosity: float  # Pa·s
    thermal_conductivity: float  # W/m°C
    max_temp: float  # °C
    notes: str = ""


COOLANT_DATABASE: Dict[str, CoolantProperties] = {
    "water": CoolantProperties(
        "Water", 1000, 4180, 0.001, 0.6, 100,
        "Most common, best heat transfer, corrosion concern above 100°C"
    ),
    "water_glycol_50": CoolantProperties(
        "Water + 50% Ethylene Glycol", 1070, 3350, 0.005, 0.4, 130,
        "Lower freezing point, higher viscosity, extended temp range"
    ),
    "oil": CoolantProperties(
        "Heat Transfer Oil", 850, 2000, 0.05, 0.12, 350,
        "High temp applications (>160°C), 50x water viscosity"
    ),
}


def get_coolant_properties(coolant_type: str) -> Optional[CoolantProperties]:
    """Get coolant properties."""
    return COOLANT_DATABASE.get(coolant_type.lower().replace(" ", "_"))


# =============================================================================
# MOLD MATERIAL PROPERTIES DATABASE
# =============================================================================

@dataclass
class MoldMaterialProperties:
    """Mold material thermal and mechanical properties."""
    name: str
    thermal_conductivity: float  # W/m°C
    thermal_diffusivity: float  # m²/s
    fatigue_limit: float  # MPa
    relative_cost: float  # multiplier vs P20


MOLD_MATERIAL_DATABASE: Dict[str, MoldMaterialProperties] = {
    "copper": MoldMaterialProperties("Copper", 400, 1.2e-4, 100, 5.0),
    "aluminum": MoldMaterialProperties("Aluminum", 200, 8.5e-5, 166, 2.0),
    "p20": MoldMaterialProperties("P20 Steel", 32, 8.0e-6, 456, 1.0),
    "h13": MoldMaterialProperties("H13 Steel", 28, 7.2e-6, 620, 1.5),
    "ss420": MoldMaterialProperties("420 Stainless", 25, 6.5e-6, 380, 1.8),
}


def get_mold_material_properties(material: str) -> Optional[MoldMaterialProperties]:
    """Get mold material properties."""
    return MOLD_MATERIAL_DATABASE.get(material.lower().replace(" ", "_").replace("-", ""))


# =============================================================================
# PLASTIC THERMAL PROPERTIES
# =============================================================================

@dataclass
class PlasticThermalProperties:
    """Plastic material thermal properties for cooling calculations."""
    material: str
    thermal_diffusivity: float  # m²/s
    melt_temp_min: float  # °C
    melt_temp_max: float  # °C
    eject_temp_min: float  # °C
    eject_temp_max: float  # °C
    density: float  # kg/m³
    specific_heat: float  # J/kg°C (approximate)


PLASTIC_THERMAL_DATABASE: Dict[str, PlasticThermalProperties] = {
    "ABS": PlasticThermalProperties("ABS", 9.0e-8, 220, 260, 95, 110, 1050, 1800),
    "PC": PlasticThermalProperties("PC", 1.4e-7, 280, 320, 125, 135, 1200, 1200),
    "PP": PlasticThermalProperties("PP", 8.5e-8, 200, 240, 80, 100, 905, 1800),
    "PE": PlasticThermalProperties("PE-HD", 1.2e-7, 180, 220, 70, 90, 960, 2300),
    "PA6": PlasticThermalProperties("PA6", 1.0e-7, 240, 280, 100, 120, 1140, 1700),
    "PA66": PlasticThermalProperties("PA66", 1.0e-7, 270, 300, 110, 130, 1140, 1700),
    "POM": PlasticThermalProperties("POM", 9.5e-8, 180, 220, 90, 110, 1410, 1500),
    "TPE": PlasticThermalProperties("TPE", 1.15e-7, 180, 220, 80, 100, 1100, 1800),
}


def get_plastic_thermal_properties(material: str) -> Optional[PlasticThermalProperties]:
    """Get plastic thermal properties."""
    key = material.upper().replace("-", "").replace(" ", "")
    return PLASTIC_THERMAL_DATABASE.get(key)


# =============================================================================
# STANDARD COOLING PLUG SIZES
# =============================================================================

STANDARD_COOLING_PLUGS = [
    {"dme": "JP-250", "thread": "1/16", "diameter_mm": 4.76, "diameter_inch": "3/16"},
    {"dme": "JP-251", "thread": "1/8", "diameter_mm": 6.35, "diameter_inch": "1/4"},
    {"dme": "JP-352", "thread": "1/4", "diameter_mm": 9.53, "diameter_inch": "3/8"},
    {"dme": "JP-553", "thread": "3/8", "diameter_mm": 11.1, "diameter_inch": "7/16"},
    {"dme": "JP-554", "thread": "1/2", "diameter_mm": 15.9, "diameter_inch": "5/8"},
]


def get_nearest_standard_diameter(diameter_mm: float) -> Dict[str, Any]:
    """Find nearest standard cooling plug size."""
    nearest = min(STANDARD_COOLING_PLUGS, key=lambda x: abs(x["diameter_mm"] - diameter_mm))
    return nearest


# =============================================================================
# COOLING TIME CALCULATIONS
# =============================================================================

def calculate_cooling_time_plate(
    wall_thickness_mm: float,
    thermal_diffusivity: float,
    melt_temp_c: float,
    eject_temp_c: float,
    coolant_temp_c: float
) -> Dict[str, Any]:
    """
    Eq 9.5: Cooling time for flat plates (centerline criterion).
    
    t_cool = (h² / π²α) × ln[(4/π) × (T_melt - T_coolant) / (T_eject - T_coolant)]
    
    Args:
        wall_thickness_mm: Part wall thickness in mm
        thermal_diffusivity: Material α in m²/s
        melt_temp_c: Melt temperature in °C
        eject_temp_c: Ejection temperature in °C
        coolant_temp_c: Coolant temperature in °C
    
    Returns:
        Cooling time calculation
    """
    h = wall_thickness_mm / 1000  # Convert to meters
    alpha = thermal_diffusivity
    
    # Temperature ratio
    temp_ratio = (melt_temp_c - coolant_temp_c) / (eject_temp_c - coolant_temp_c)
    
    # Cooling time (Eq 9.5)
    t_cool = (h ** 2 / (math.pi ** 2 * alpha)) * math.log((4 / math.pi) * temp_ratio)
    
    # Rule of thumb comparison: t ≈ h²/4 (h in mm, t in seconds)
    t_rule_of_thumb = (wall_thickness_mm ** 2) / 4
    
    return {
        "cooling_time_s": round(t_cool, 2),
        "rule_of_thumb_s": round(t_rule_of_thumb, 2),
        "wall_thickness_mm": wall_thickness_mm,
        "thermal_diffusivity": thermal_diffusivity,
        "melt_temp_c": melt_temp_c,
        "eject_temp_c": eject_temp_c,
        "coolant_temp_c": coolant_temp_c,
        "geometry": "flat_plate",
        "notes": "Theoretical minimum - actual 20-50% longer due to contact resistance"
    }


def calculate_cooling_time_rod(
    diameter_mm: float,
    thermal_diffusivity: float,
    melt_temp_c: float,
    eject_temp_c: float,
    coolant_temp_c: float
) -> Dict[str, Any]:
    """
    Eq 9.6: Cooling time for cylindrical sections (runners, sprues).
    
    t_cool = (d² / 5.78α) × ln[0.692 × (T_melt - T_coolant) / (T_eject - T_coolant)]
    
    Args:
        diameter_mm: Rod/runner diameter in mm
        thermal_diffusivity: Material α in m²/s
        melt_temp_c: Melt temperature in °C
        eject_temp_c: Ejection temperature in °C
        coolant_temp_c: Coolant temperature in °C
    
    Returns:
        Cooling time calculation
    """
    d = diameter_mm / 1000  # Convert to meters
    alpha = thermal_diffusivity
    
    # Temperature ratio
    temp_ratio = (melt_temp_c - coolant_temp_c) / (eject_temp_c - coolant_temp_c)
    
    # Cooling time (Eq 9.6)
    t_cool = (d ** 2 / (5.78 * alpha)) * math.log(0.692 * temp_ratio)
    
    return {
        "cooling_time_s": round(t_cool, 2),
        "diameter_mm": diameter_mm,
        "thermal_diffusivity": thermal_diffusivity,
        "geometry": "cylindrical",
        "notes": "Rods cool slower than plates - minimize runner diameter"
    }


def estimate_cooling_time(
    material: str,
    wall_thickness_mm: float,
    melt_temp_c: float = None,
    coolant_temp_c: float = 50
) -> Dict[str, Any]:
    """
    Estimate cooling time for a material and geometry.
    
    Args:
        material: Plastic material name
        wall_thickness_mm: Part wall thickness in mm
        melt_temp_c: Melt temperature (uses typical if None)
        coolant_temp_c: Coolant temperature in °C
    
    Returns:
        Cooling time estimate
    """
    props = get_plastic_thermal_properties(material)
    
    if not props:
        return {"error": f"Material '{material}' not found"}
    
    # Use mid-range temperatures if not specified
    if melt_temp_c is None:
        melt_temp_c = (props.melt_temp_min + props.melt_temp_max) / 2
    
    eject_temp_c = (props.eject_temp_min + props.eject_temp_max) / 2
    
    result = calculate_cooling_time_plate(
        wall_thickness_mm=wall_thickness_mm,
        thermal_diffusivity=props.thermal_diffusivity,
        melt_temp_c=melt_temp_c,
        eject_temp_c=eject_temp_c,
        coolant_temp_c=coolant_temp_c
    )
    
    result["material"] = material
    result["eject_temp_range"] = [props.eject_temp_min, props.eject_temp_max]
    
    return result


# =============================================================================
# HEAT TRANSFER CALCULATIONS
# =============================================================================

def calculate_heat_to_remove(
    part_mass_kg: float,
    specific_heat: float,
    melt_temp_c: float,
    eject_temp_c: float,
    runner_mass_kg: float = 0
) -> Dict[str, Any]:
    """
    Eq 9.10: Total heat to be removed per cycle.
    
    Q_moldings = m × Cp × (T_melt - T_eject)
    
    Args:
        part_mass_kg: Mass of parts per shot
        specific_heat: Material specific heat in J/kg°C
        melt_temp_c: Melt temperature in °C
        eject_temp_c: Ejection temperature in °C
        runner_mass_kg: Mass of runners per shot
    
    Returns:
        Heat calculation
    """
    total_mass = part_mass_kg + runner_mass_kg
    delta_T = melt_temp_c - eject_temp_c
    
    Q = total_mass * specific_heat * delta_T
    
    return {
        "heat_to_remove_j": round(Q, 1),
        "heat_to_remove_kj": round(Q / 1000, 2),
        "total_mass_kg": total_mass,
        "temperature_drop_c": delta_T,
        "specific_heat_j_kg_c": specific_heat
    }


def calculate_cooling_power(
    heat_to_remove_j: float,
    cycle_time_s: float
) -> Dict[str, Any]:
    """
    Eq 9.11: Required cooling power.
    
    P_cool = Q / t_cycle
    
    Args:
        heat_to_remove_j: Heat to remove per cycle in J
        cycle_time_s: Total cycle time in seconds
    
    Returns:
        Cooling power calculation
    """
    power_w = heat_to_remove_j / cycle_time_s
    
    return {
        "cooling_power_w": round(power_w, 1),
        "cooling_power_kw": round(power_w / 1000, 2),
        "heat_per_cycle_j": heat_to_remove_j,
        "cycle_time_s": cycle_time_s
    }


# =============================================================================
# COOLANT FLOW CALCULATIONS
# =============================================================================

def calculate_coolant_flow_rate(
    cooling_power_w: float,
    coolant_type: str = "water",
    temp_rise_c: float = 1.0
) -> Dict[str, Any]:
    """
    Eq 9.12: Required coolant flow rate.
    
    Q_dot = P_cool / (ρ × Cp × ΔT)
    
    Args:
        cooling_power_w: Required cooling power in W
        coolant_type: Type of coolant
        temp_rise_c: Allowable temperature rise in coolant
    
    Returns:
        Flow rate calculation
    """
    coolant = get_coolant_properties(coolant_type)
    
    if not coolant:
        return {"error": f"Coolant '{coolant_type}' not found"}
    
    # Volumetric flow rate in m³/s
    Q_dot = cooling_power_w / (coolant.density * coolant.specific_heat * temp_rise_c)
    
    # Convert to common units
    Q_dot_lpm = Q_dot * 60000  # liters per minute
    Q_dot_gpm = Q_dot_lpm * 0.264172  # gallons per minute
    
    return {
        "flow_rate_m3_s": Q_dot,
        "flow_rate_lpm": round(Q_dot_lpm, 2),
        "flow_rate_gpm": round(Q_dot_gpm, 2),
        "coolant": coolant.name,
        "coolant_density": coolant.density,
        "coolant_specific_heat": coolant.specific_heat,
        "temp_rise_c": temp_rise_c
    }


def calculate_reynolds_number(
    flow_rate_m3_s: float,
    diameter_mm: float,
    coolant_type: str = "water"
) -> Dict[str, Any]:
    """
    Eq 9.15: Reynolds number for turbulent flow check.
    
    Re = 4 × ρ × Q_dot / (π × D × μ)
    
    Args:
        flow_rate_m3_s: Volumetric flow rate in m³/s
        diameter_mm: Cooling line diameter in mm
        coolant_type: Type of coolant
    
    Returns:
        Reynolds number and flow regime
    """
    coolant = get_coolant_properties(coolant_type)
    
    if not coolant:
        return {"error": f"Coolant '{coolant_type}' not found"}
    
    D = diameter_mm / 1000  # Convert to meters
    
    # Reynolds number
    Re = (4 * coolant.density * flow_rate_m3_s) / (math.pi * D * coolant.viscosity)
    
    # Flow regime
    if Re > 4000:
        flow_regime = "turbulent"
        recommendation = "Good - turbulent flow provides effective heat transfer"
    elif Re > 2300:
        flow_regime = "transition"
        recommendation = "Warning - flow may be unstable, increase flow rate or reduce diameter"
    else:
        flow_regime = "laminar"
        recommendation = "Poor - laminar flow has much lower heat transfer, increase flow rate"
    
    return {
        "reynolds_number": round(Re, 0),
        "flow_regime": flow_regime,
        "recommendation": recommendation,
        "diameter_mm": diameter_mm,
        "flow_rate_m3_s": flow_rate_m3_s,
        "turbulent_threshold": 4000
    }


def calculate_max_diameter_for_turbulence(
    flow_rate_m3_s: float,
    coolant_type: str = "water",
    re_min: float = 4000
) -> Dict[str, Any]:
    """
    Calculate maximum cooling line diameter to maintain turbulent flow.
    
    D_max = 4 × ρ × Q_dot / (π × μ × Re_min)
    
    Args:
        flow_rate_m3_s: Volumetric flow rate in m³/s
        coolant_type: Type of coolant
        re_min: Minimum Reynolds number (default 4000)
    
    Returns:
        Maximum diameter for turbulence
    """
    coolant = get_coolant_properties(coolant_type)
    
    if not coolant:
        return {"error": f"Coolant '{coolant_type}' not found"}
    
    D_max = (4 * coolant.density * flow_rate_m3_s) / (math.pi * coolant.viscosity * re_min)
    D_max_mm = D_max * 1000
    
    # Find nearest standard size
    standard = get_nearest_standard_diameter(D_max_mm)
    
    return {
        "max_diameter_mm": round(D_max_mm, 2),
        "nearest_standard_mm": standard["diameter_mm"],
        "dme_plug": standard["dme"],
        "coolant": coolant.name,
        "reynolds_target": re_min
    }


# =============================================================================
# COOLING LINE SIZING
# =============================================================================

def calculate_pressure_drop(
    flow_rate_m3_s: float,
    diameter_mm: float,
    line_length_m: float,
    coolant_type: str = "water"
) -> Dict[str, Any]:
    """
    Eq 9.16: Pressure drop in turbulent flow.
    
    ΔP = (32 × Q̇² × ρ × L) / (π² × D⁵)
    
    Args:
        flow_rate_m3_s: Volumetric flow rate in m³/s
        diameter_mm: Cooling line diameter in mm
        line_length_m: Total cooling line length in m
        coolant_type: Type of coolant
    
    Returns:
        Pressure drop calculation
    """
    coolant = get_coolant_properties(coolant_type)
    
    if not coolant:
        return {"error": f"Coolant '{coolant_type}' not found"}
    
    D = diameter_mm / 1000  # meters
    Q = flow_rate_m3_s
    rho = coolant.density
    L = line_length_m
    
    # Pressure drop (turbulent flow)
    delta_P = (32 * Q ** 2 * rho * L) / (math.pi ** 2 * D ** 5)
    delta_P_kpa = delta_P / 1000
    
    # Check against typical controller limit
    controller_max_kpa = 200
    margin_percent = ((controller_max_kpa - delta_P_kpa) / controller_max_kpa) * 100
    
    if delta_P_kpa > controller_max_kpa / 2:
        status = "WARNING - Pressure drop exceeds 50% of controller capacity"
    else:
        status = "OK - Adequate pressure margin"
    
    return {
        "pressure_drop_pa": round(delta_P, 0),
        "pressure_drop_kpa": round(delta_P_kpa, 2),
        "controller_max_kpa": controller_max_kpa,
        "margin_percent": round(margin_percent, 1),
        "status": status,
        "diameter_mm": diameter_mm,
        "line_length_m": line_length_m
    }


def calculate_min_diameter_for_pressure(
    flow_rate_m3_s: float,
    line_length_m: float,
    max_pressure_kpa: float = 100,
    coolant_type: str = "water"
) -> Dict[str, Any]:
    """
    Eq 9.17: Minimum diameter to avoid excessive pressure drop.
    
    D_min = [(32 × Q̇² × ρ × L) / (π² × ΔP_max)]^(1/5)
    
    Args:
        flow_rate_m3_s: Volumetric flow rate
        line_length_m: Total cooling line length
        max_pressure_kpa: Maximum allowable pressure drop
        coolant_type: Type of coolant
    
    Returns:
        Minimum diameter calculation
    """
    coolant = get_coolant_properties(coolant_type)
    
    if not coolant:
        return {"error": f"Coolant '{coolant_type}' not found"}
    
    Q = flow_rate_m3_s
    rho = coolant.density
    L = line_length_m
    delta_P = max_pressure_kpa * 1000  # Pa
    
    D_min = ((32 * Q ** 2 * rho * L) / (math.pi ** 2 * delta_P)) ** 0.2
    D_min_mm = D_min * 1000
    
    return {
        "min_diameter_mm": round(D_min_mm, 2),
        "max_pressure_kpa": max_pressure_kpa,
        "line_length_m": line_length_m
    }


def calculate_cooling_line_depth(
    diameter_mm: float,
    mold_material: str = "p20",
    convection_coefficient: float = 1000
) -> Dict[str, Any]:
    """
    Calculate recommended cooling line depth.
    
    Constraints:
    - Structural: H_min = 4 × D (stress concentration)
    - Thermal: H_max = k_mold / h_c (effective heat transfer)
    
    Args:
        diameter_mm: Cooling line diameter in mm
        mold_material: Mold material
        convection_coefficient: Coolant convection coefficient W/m²°C
    
    Returns:
        Depth recommendations
    """
    material = get_mold_material_properties(mold_material)
    
    if not material:
        return {"error": f"Mold material '{mold_material}' not found"}
    
    D = diameter_mm
    k = material.thermal_conductivity
    h_c = convection_coefficient
    
    # Structural minimum (4D)
    H_min_structural = 4 * D
    
    # Thermal maximum (k/h_c converted to mm)
    H_max_thermal = (k / h_c) * 1000
    
    # Recommended range
    H_recommended = (H_min_structural + H_max_thermal) / 2
    
    # Stress concentration factor at 4D
    K_t_at_4D = 2.6
    allowable_pressure = material.fatigue_limit / K_t_at_4D
    
    return {
        "min_depth_structural_mm": round(H_min_structural, 1),
        "max_depth_thermal_mm": round(H_max_thermal, 1),
        "recommended_depth_mm": round(H_recommended, 1),
        "diameter_mm": diameter_mm,
        "mold_material": material.name,
        "thermal_conductivity": k,
        "stress_concentration_at_4D": K_t_at_4D,
        "allowable_melt_pressure_mpa": round(allowable_pressure, 0),
        "notes": f"Depth range: {H_min_structural:.0f}-{H_max_thermal:.0f} mm"
    }


def calculate_cooling_line_pitch(
    diameter_mm: float,
    tolerance_requirement: str = "standard"
) -> Dict[str, Any]:
    """
    Recommend cooling line pitch (spacing).
    
    Guidelines:
    - Tight tolerance: 2D (close pitch for uniformity)
    - Standard: 3D
    - Loose tolerance: 4D (wider pitch acceptable)
    
    Args:
        diameter_mm: Cooling line diameter
        tolerance_requirement: tight, standard, or loose
    
    Returns:
        Pitch recommendations
    """
    D = diameter_mm
    
    pitch_multipliers = {
        "tight": 2.0,
        "standard": 3.0,
        "loose": 4.0
    }
    
    multiplier = pitch_multipliers.get(tolerance_requirement.lower(), 3.0)
    pitch = D * multiplier
    
    return {
        "recommended_pitch_mm": round(pitch, 1),
        "pitch_range_mm": [round(D * 2, 1), round(D * 4, 1)],
        "diameter_mm": diameter_mm,
        "tolerance_requirement": tolerance_requirement,
        "multiplier_used": multiplier,
        "notes": f"Pitch = {multiplier}D for {tolerance_requirement} tolerance"
    }


# =============================================================================
# COMPLETE COOLING SYSTEM DESIGN
# =============================================================================

def design_cooling_system(
    material: str,
    part_mass_g: float,
    wall_thickness_mm: float,
    projected_area_cm2: float,
    cycle_time_target_s: float = None,
    coolant_type: str = "water",
    mold_material: str = "p20",
    num_cavities: int = 1,
    runner_mass_g: float = 0
) -> Dict[str, Any]:
    """
    Complete cooling system design.
    
    Args:
        material: Plastic material
        part_mass_g: Part mass in grams
        wall_thickness_mm: Wall thickness in mm
        projected_area_cm2: Projected area in cm²
        cycle_time_target_s: Target cycle time (calculates minimum if None)
        coolant_type: Type of coolant
        mold_material: Mold material
        num_cavities: Number of cavities
        runner_mass_g: Runner mass in grams
    
    Returns:
        Complete cooling system specification
    """
    # Get material properties
    plastic = get_plastic_thermal_properties(material)
    if not plastic:
        return {"error": f"Material '{material}' not found"}
    
    # 1. Calculate cooling time
    cooling = estimate_cooling_time(
        material=material,
        wall_thickness_mm=wall_thickness_mm
    )
    
    min_cooling_time = cooling["cooling_time_s"]
    
    # Use target or minimum
    if cycle_time_target_s is None:
        # Estimate cycle time: cooling (70%) + fill (20%) + other (10%)
        cycle_time_s = min_cooling_time / 0.7
    else:
        cycle_time_s = cycle_time_target_s
    
    # 2. Calculate heat to remove
    total_mass_kg = (part_mass_g * num_cavities + runner_mass_g) / 1000
    melt_temp = (plastic.melt_temp_min + plastic.melt_temp_max) / 2
    eject_temp = (plastic.eject_temp_min + plastic.eject_temp_max) / 2
    
    heat = calculate_heat_to_remove(
        part_mass_kg=total_mass_kg,
        specific_heat=plastic.specific_heat,
        melt_temp_c=melt_temp,
        eject_temp_c=eject_temp
    )
    
    # 3. Calculate cooling power
    power = calculate_cooling_power(
        heat_to_remove_j=heat["heat_to_remove_j"],
        cycle_time_s=cycle_time_s
    )
    
    # 4. Calculate flow rate
    flow = calculate_coolant_flow_rate(
        cooling_power_w=power["cooling_power_w"],
        coolant_type=coolant_type,
        temp_rise_c=1.0
    )
    
    # 5. Size cooling lines for turbulence
    turbulence = calculate_max_diameter_for_turbulence(
        flow_rate_m3_s=flow["flow_rate_m3_s"],
        coolant_type=coolant_type
    )
    
    # 6. Select standard diameter
    recommended_diameter = turbulence["nearest_standard_mm"]
    
    # 7. Calculate depth
    depth = calculate_cooling_line_depth(
        diameter_mm=recommended_diameter,
        mold_material=mold_material
    )
    
    # 8. Calculate pitch
    pitch = calculate_cooling_line_pitch(
        diameter_mm=recommended_diameter,
        tolerance_requirement="standard"
    )
    
    # 9. Verify Reynolds number
    reynolds = calculate_reynolds_number(
        flow_rate_m3_s=flow["flow_rate_m3_s"],
        diameter_mm=recommended_diameter,
        coolant_type=coolant_type
    )
    
    return {
        "material": material,
        "part_specs": {
            "mass_g": part_mass_g,
            "wall_thickness_mm": wall_thickness_mm,
            "num_cavities": num_cavities,
            "total_shot_mass_g": total_mass_kg * 1000
        },
        
        "timing": {
            "min_cooling_time_s": round(min_cooling_time, 1),
            "estimated_cycle_time_s": round(cycle_time_s, 1),
            "cooling_percent": 70
        },
        
        "heat_transfer": {
            "heat_per_cycle_kj": heat["heat_to_remove_kj"],
            "cooling_power_kw": power["cooling_power_kw"]
        },
        
        "coolant": {
            "type": coolant_type,
            "flow_rate_lpm": flow["flow_rate_lpm"],
            "flow_rate_gpm": flow["flow_rate_gpm"],
            "temp_rise_c": 1.0
        },
        
        "cooling_lines": {
            "diameter_mm": recommended_diameter,
            "dme_plug": turbulence["dme_plug"],
            "depth_mm": depth["recommended_depth_mm"],
            "depth_range_mm": [depth["min_depth_structural_mm"], depth["max_depth_thermal_mm"]],
            "pitch_mm": pitch["recommended_pitch_mm"],
            "pitch_range_mm": pitch["pitch_range_mm"]
        },
        
        "verification": {
            "reynolds_number": reynolds["reynolds_number"],
            "flow_regime": reynolds["flow_regime"],
            "max_melt_pressure_mpa": depth["allowable_melt_pressure_mpa"]
        },
        
        "mold_material": mold_material
    }
