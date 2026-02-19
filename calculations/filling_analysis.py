"""
Cavity Filling Analysis.

Core process calculations for injection molding.
Source: Injection Mold Design Engineering, Chapter 5

Key formulas:
- Shear rate (Eq 5.13)
- Power-law viscosity (Eq 5.14)
- Filling pressure (Eq 5.22)
- Clamp tonnage (Eq 5.25-5.27)
- Minimum wall thickness
- Flow leader design
"""

import math
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum


# =============================================================================
# POWER-LAW PARAMETERS DATABASE
# Source: Chapter 5, Table 5.2
# =============================================================================

@dataclass
class PowerLawParameters:
    """Power-law viscosity model parameters."""
    material: str
    grade: str
    temperature_c: float
    k_consistency: float  # Pa·s^n
    n_power_index: float  # dimensionless
    shear_rate_min: float = 100  # s⁻¹
    shear_rate_max: float = 10000  # s⁻¹
    confidence: float = 0.95


POWER_LAW_DATABASE: Dict[str, List[PowerLawParameters]] = {
    "ABS": [
        PowerLawParameters("ABS", "Cycolac MG47", 239, 17070, 0.348, confidence=0.95),
        PowerLawParameters("ABS", "General purpose", 218, 25000, 0.35, confidence=0.70),
        PowerLawParameters("ABS", "General purpose", 260, 12000, 0.35, confidence=0.70),
    ],
    "PP": [
        PowerLawParameters("PP", "General purpose", 230, 12000, 0.35, confidence=0.70),
        PowerLawParameters("PP", "High flow", 230, 8000, 0.38, confidence=0.60),
    ],
    "PC": [
        PowerLawParameters("PC", "General purpose", 300, 25000, 0.35, confidence=0.70),
        PowerLawParameters("PC", "Lexan 121", 290, 22000, 0.33, confidence=0.75),
    ],
    "PA66": [
        PowerLawParameters("PA66", "General purpose", 280, 14000, 0.35, confidence=0.70),
        PowerLawParameters("PA66", "GF30", 280, 18000, 0.32, confidence=0.65),
    ],
    "POM": [
        PowerLawParameters("POM", "Delrin", 200, 15000, 0.30, confidence=0.70),
    ],
    "PBT": [
        PowerLawParameters("PBT", "General purpose", 250, 16000, 0.35, confidence=0.65),
    ],
    "PMMA": [
        PowerLawParameters("PMMA", "General purpose", 230, 20000, 0.32, confidence=0.65),
    ],
}


def get_power_law_params(
    material: str,
    temperature_c: float = None,
    grade: str = None
) -> Optional[PowerLawParameters]:
    """
    Get power-law parameters for material.
    
    Args:
        material: Material name (ABS, PP, PC, etc.)
        temperature_c: Target temperature (selects closest match)
        grade: Specific grade (optional)
    
    Returns:
        PowerLawParameters or None
    """
    mat_key = material.upper().replace("-", "").replace(" ", "")
    
    if mat_key not in POWER_LAW_DATABASE:
        return None
    
    params_list = POWER_LAW_DATABASE[mat_key]
    
    if grade:
        for p in params_list:
            if grade.lower() in p.grade.lower():
                return p
    
    if temperature_c:
        # Find closest temperature match
        closest = min(params_list, key=lambda p: abs(p.temperature_c - temperature_c))
        return closest
    
    # Return highest confidence
    return max(params_list, key=lambda p: p.confidence)


# =============================================================================
# SHEAR RATE CALCULATIONS
# =============================================================================

def calculate_shear_rate_rectangular(
    flow_rate_m3_s: float,
    width_m: float,
    thickness_m: float
) -> float:
    """
    Eq 5.13: Shear rate for rectangular channel flow.
    
    γ̇ = 6Q / (W × H²)
    
    Args:
        flow_rate_m3_s: Volumetric flow rate in m³/s
        width_m: Channel width in m
        thickness_m: Channel thickness in m
    
    Returns:
        Shear rate in s⁻¹
    """
    return (6 * flow_rate_m3_s) / (width_m * thickness_m ** 2)


def calculate_shear_rate_from_velocity(
    velocity_m_s: float,
    width_m: float,
    thickness_m: float
) -> float:
    """
    Shear rate from linear velocity.
    
    Q = V × W × H
    γ̇ = 6V / H
    
    Args:
        velocity_m_s: Linear melt velocity in m/s
        width_m: Channel width in m
        thickness_m: Channel thickness in m
    
    Returns:
        Shear rate in s⁻¹
    """
    flow_rate = velocity_m_s * width_m * thickness_m
    return calculate_shear_rate_rectangular(flow_rate, width_m, thickness_m)


# =============================================================================
# VISCOSITY CALCULATIONS
# =============================================================================

def calculate_power_law_viscosity(
    shear_rate: float,
    k_consistency: float,
    n_power_index: float
) -> float:
    """
    Eq 5.14: Power-law viscosity model.
    
    η = k × γ̇^(n-1)
    
    Args:
        shear_rate: Shear rate in s⁻¹
        k_consistency: Consistency index in Pa·s^n
        n_power_index: Power-law index (dimensionless, typically 0.2-0.4)
    
    Returns:
        Apparent viscosity in Pa·s
    """
    if shear_rate <= 0:
        return k_consistency  # At zero shear
    
    return k_consistency * (shear_rate ** (n_power_index - 1))


def calculate_viscosity_for_material(
    material: str,
    shear_rate: float,
    temperature_c: float = None
) -> Dict[str, Any]:
    """
    Calculate viscosity for a material at given conditions.
    
    Args:
        material: Material name
        shear_rate: Shear rate in s⁻¹
        temperature_c: Melt temperature in °C
    
    Returns:
        Viscosity calculation result
    """
    params = get_power_law_params(material, temperature_c)
    
    if not params:
        return {"error": f"Material '{material}' not found in database"}
    
    viscosity = calculate_power_law_viscosity(
        shear_rate, params.k_consistency, params.n_power_index
    )
    
    return {
        "material": params.material,
        "grade": params.grade,
        "temperature_c": params.temperature_c,
        "shear_rate_s": shear_rate,
        "viscosity_pa_s": round(viscosity, 2),
        "k_consistency": params.k_consistency,
        "n_power_index": params.n_power_index,
        "confidence": params.confidence
    }


# =============================================================================
# FILLING PRESSURE CALCULATIONS
# =============================================================================

def calculate_filling_pressure_power_law(
    flow_length_m: float,
    thickness_m: float,
    width_m: float,
    velocity_m_s: float,
    k_consistency: float,
    n_power_index: float
) -> Dict[str, Any]:
    """
    Eq 5.22: Power-law pressure drop for rectangular channel.
    
    ΔP = (2kL / H) × (6Q / (W × H²))^n
       = (2kL / H) × (6V / H)^n
    
    Args:
        flow_length_m: Flow length in m
        thickness_m: Wall thickness in m
        width_m: Channel width in m
        velocity_m_s: Linear melt velocity in m/s
        k_consistency: Consistency index in Pa·s^n
        n_power_index: Power-law index
    
    Returns:
        Pressure calculation result
    """
    # Shear rate
    shear_rate = (6 * velocity_m_s) / thickness_m
    
    # Viscosity
    viscosity = calculate_power_law_viscosity(shear_rate, k_consistency, n_power_index)
    
    # Pressure drop (power-law)
    # ΔP = 2kL × (6V/H)^n / H
    pressure_pa = (2 * k_consistency * flow_length_m * (shear_rate ** n_power_index)) / thickness_m
    pressure_mpa = pressure_pa / 1e6
    
    return {
        "filling_pressure_mpa": round(pressure_mpa, 2),
        "filling_pressure_pa": pressure_pa,
        "shear_rate_s": round(shear_rate, 1),
        "viscosity_pa_s": round(viscosity, 2),
        "flow_length_m": flow_length_m,
        "thickness_m": thickness_m,
        "velocity_m_s": velocity_m_s,
        "model": "power_law"
    }


def calculate_filling_pressure_newtonian(
    flow_length_m: float,
    thickness_m: float,
    width_m: float,
    velocity_m_s: float,
    viscosity_pa_s: float
) -> Dict[str, Any]:
    """
    Eq 5.17: Newtonian pressure drop for rectangular channel.
    
    ΔP = (12 × η × L × V) / H²
    
    Args:
        flow_length_m: Flow length in m
        thickness_m: Wall thickness in m
        width_m: Channel width in m
        velocity_m_s: Linear melt velocity in m/s
        viscosity_pa_s: Constant viscosity in Pa·s
    
    Returns:
        Pressure calculation result
    """
    # Newtonian pressure drop
    pressure_pa = (12 * viscosity_pa_s * flow_length_m * velocity_m_s) / (thickness_m ** 2)
    pressure_mpa = pressure_pa / 1e6
    
    # Shear rate (for reference)
    shear_rate = (6 * velocity_m_s) / thickness_m
    
    return {
        "filling_pressure_mpa": round(pressure_mpa, 2),
        "filling_pressure_pa": pressure_pa,
        "shear_rate_s": round(shear_rate, 1),
        "viscosity_pa_s": viscosity_pa_s,
        "flow_length_m": flow_length_m,
        "thickness_m": thickness_m,
        "velocity_m_s": velocity_m_s,
        "model": "newtonian"
    }


def estimate_filling_pressure(
    material: str,
    flow_length_mm: float,
    wall_thickness_mm: float,
    melt_velocity_m_s: float = 0.5,
    melt_temperature_c: float = None,
    channel_width_mm: float = 100
) -> Dict[str, Any]:
    """
    Estimate filling pressure for a material and geometry.
    
    Args:
        material: Material name (ABS, PP, PC, etc.)
        flow_length_mm: Maximum flow length in mm
        wall_thickness_mm: Wall thickness in mm
        melt_velocity_m_s: Linear melt velocity in m/s (default 0.5)
        melt_temperature_c: Melt temperature in °C (uses mid-range if None)
        channel_width_mm: Average channel width in mm
    
    Returns:
        Complete filling analysis
    """
    params = get_power_law_params(material, melt_temperature_c)
    
    if not params:
        return {"error": f"Material '{material}' not found"}
    
    # Convert to meters
    flow_length_m = flow_length_mm / 1000
    thickness_m = wall_thickness_mm / 1000
    width_m = channel_width_mm / 1000
    
    # Calculate pressure
    result = calculate_filling_pressure_power_law(
        flow_length_m=flow_length_m,
        thickness_m=thickness_m,
        width_m=width_m,
        velocity_m_s=melt_velocity_m_s,
        k_consistency=params.k_consistency,
        n_power_index=params.n_power_index
    )
    
    # Add material info
    result["material"] = params.material
    result["grade"] = params.grade
    result["temperature_c"] = params.temperature_c
    result["flow_length_mm"] = flow_length_mm
    result["wall_thickness_mm"] = wall_thickness_mm
    
    # Machine capability check
    if result["filling_pressure_mpa"] > 150:
        result["warning"] = "Filling pressure exceeds typical machine capability (150 MPa)"
    elif result["filling_pressure_mpa"] > 120:
        result["warning"] = "High filling pressure - verify machine capability"
    
    return result


# =============================================================================
# CLAMP TONNAGE CALCULATIONS
# =============================================================================

def calculate_clamp_tonnage_filling(
    filling_pressure_mpa: float,
    projected_area_cm2: float,
    method: str = "conservative"
) -> Dict[str, Any]:
    """
    Eq 5.25-5.27: Clamp tonnage during filling phase.
    
    Conservative: F = P_filling × A_projected (assumes max pressure everywhere)
    Typical: F = (P_filling / 2) × A_projected (linear pressure decay)
    
    Args:
        filling_pressure_mpa: Filling pressure in MPa
        projected_area_cm2: Projected area in cm²
        method: "conservative" or "typical"
    
    Returns:
        Clamp tonnage calculation
    """
    # Convert area to m²
    area_m2 = projected_area_cm2 / 10000
    
    if method == "conservative":
        # Assume filling pressure everywhere (safe design)
        avg_pressure_mpa = filling_pressure_mpa
        notes = "Conservative estimate - assumes filling pressure over entire area"
    else:
        # Linear pressure decay from gate to end
        avg_pressure_mpa = filling_pressure_mpa / 2
        notes = "Typical estimate - assumes linear pressure decay"
    
    # Force in N
    force_n = avg_pressure_mpa * 1e6 * area_m2
    force_kn = force_n / 1000
    force_tons = force_kn / 9.81  # Metric tons
    
    return {
        "clamp_force_kn": round(force_kn, 1),
        "clamp_force_tons": round(force_tons, 1),
        "average_pressure_mpa": round(avg_pressure_mpa, 1),
        "projected_area_cm2": projected_area_cm2,
        "method": method,
        "phase": "filling",
        "notes": notes
    }


def calculate_clamp_tonnage_packing(
    packing_pressure_mpa: float,
    projected_area_cm2: float
) -> Dict[str, Any]:
    """
    Clamp tonnage during packing phase.
    
    F = P_packing × A_projected
    
    Packing pressure typically 50-90% of filling pressure (50-80 MPa typical).
    
    Args:
        packing_pressure_mpa: Packing pressure in MPa
        projected_area_cm2: Projected area in cm²
    
    Returns:
        Clamp tonnage calculation
    """
    # Convert area to m²
    area_m2 = projected_area_cm2 / 10000
    
    # Force in N
    force_n = packing_pressure_mpa * 1e6 * area_m2
    force_kn = force_n / 1000
    force_tons = force_kn / 9.81
    
    return {
        "clamp_force_kn": round(force_kn, 1),
        "clamp_force_tons": round(force_tons, 1),
        "packing_pressure_mpa": packing_pressure_mpa,
        "projected_area_cm2": projected_area_cm2,
        "phase": "packing",
        "notes": "Packing phase - uniform pressure distribution"
    }


def estimate_clamp_tonnage(
    filling_pressure_mpa: float,
    projected_area_cm2: float,
    packing_pressure_percent: float = 70
) -> Dict[str, Any]:
    """
    Complete clamp tonnage estimation for both phases.
    
    Args:
        filling_pressure_mpa: Filling pressure in MPa
        projected_area_cm2: Projected area in cm²
        packing_pressure_percent: Packing pressure as % of filling (default 70%)
    
    Returns:
        Complete clamp tonnage analysis
    """
    # Filling phase (conservative)
    filling = calculate_clamp_tonnage_filling(
        filling_pressure_mpa, projected_area_cm2, method="conservative"
    )
    
    # Packing phase
    packing_pressure = filling_pressure_mpa * packing_pressure_percent / 100
    packing = calculate_clamp_tonnage_packing(packing_pressure, projected_area_cm2)
    
    # Required clamp force = max of both phases
    required_kn = max(filling["clamp_force_kn"], packing["clamp_force_kn"])
    required_tons = max(filling["clamp_force_tons"], packing["clamp_force_tons"])
    
    # Recommended machine (with 10% margin)
    recommended_tons = required_tons * 1.1
    
    return {
        "required_clamp_force_kn": round(required_kn, 1),
        "required_clamp_force_tons": round(required_tons, 1),
        "recommended_machine_tons": round(recommended_tons, 0),
        "filling_phase": filling,
        "packing_phase": packing,
        "controlling_phase": "packing" if packing["clamp_force_kn"] > filling["clamp_force_kn"] else "filling",
        "packing_pressure_percent": packing_pressure_percent
    }


# =============================================================================
# MINIMUM WALL THICKNESS
# =============================================================================

def calculate_minimum_wall_thickness(
    material: str,
    flow_length_mm: float,
    max_injection_pressure_mpa: float = 150,
    feed_system_margin_percent: float = 25,
    melt_velocity_m_s: float = 0.5,
    temperature_c: float = None
) -> Dict[str, Any]:
    """
    Calculate minimum wall thickness based on machine capability.
    
    Args:
        material: Material name
        flow_length_mm: Maximum flow length in mm
        max_injection_pressure_mpa: Machine max injection pressure
        feed_system_margin_percent: Reserve for runner pressure drop
        melt_velocity_m_s: Target melt velocity
        temperature_c: Melt temperature
    
    Returns:
        Minimum wall thickness analysis
    """
    params = get_power_law_params(material, temperature_c)
    
    if not params:
        return {"error": f"Material '{material}' not found"}
    
    # Available cavity pressure
    available_pressure = max_injection_pressure_mpa * (1 - feed_system_margin_percent / 100)
    
    # Solve for minimum H iteratively
    # P = 2kL × (6V/H)^n / H
    # Rearranging is complex, use iterative search
    
    flow_length_m = flow_length_mm / 1000
    k = params.k_consistency
    n = params.n_power_index
    V = melt_velocity_m_s
    P_target = available_pressure * 1e6  # Pa
    
    # Binary search for H
    H_min = 0.0005  # 0.5 mm
    H_max = 0.010   # 10 mm
    
    for _ in range(50):  # Max iterations
        H_mid = (H_min + H_max) / 2
        shear_rate = 6 * V / H_mid
        P_calc = 2 * k * flow_length_m * (shear_rate ** n) / H_mid
        
        if P_calc > P_target:
            H_min = H_mid  # Need thicker wall
        else:
            H_max = H_mid  # Can go thinner
        
        if abs(H_max - H_min) < 0.00001:  # 0.01 mm precision
            break
    
    min_thickness_mm = round(H_mid * 1000, 2)
    
    # Verify calculation
    verify = estimate_filling_pressure(
        material=material,
        flow_length_mm=flow_length_mm,
        wall_thickness_mm=min_thickness_mm,
        melt_velocity_m_s=melt_velocity_m_s,
        melt_temperature_c=temperature_c
    )
    
    return {
        "minimum_wall_thickness_mm": min_thickness_mm,
        "material": params.material,
        "flow_length_mm": flow_length_mm,
        "max_injection_pressure_mpa": max_injection_pressure_mpa,
        "available_cavity_pressure_mpa": round(available_pressure, 1),
        "feed_system_margin_percent": feed_system_margin_percent,
        "calculated_filling_pressure_mpa": verify.get("filling_pressure_mpa"),
        "melt_temperature_c": params.temperature_c,
        "recommendation": f"Use wall thickness ≥ {min_thickness_mm} mm for {material}"
    }


# =============================================================================
# FILLING TIME CALCULATIONS
# =============================================================================

def calculate_filling_time(
    part_volume_cm3: float,
    num_cavities: int,
    melt_velocity_m_s: float,
    gate_area_mm2: float
) -> Dict[str, Any]:
    """
    Calculate filling time from volume and flow rate.
    
    t_fill = V_total / Q
    Q = V_melt × A_gate
    
    Args:
        part_volume_cm3: Part volume in cm³
        num_cavities: Number of cavities
        melt_velocity_m_s: Melt velocity in m/s
        gate_area_mm2: Gate cross-sectional area in mm²
    
    Returns:
        Filling time calculation
    """
    # Convert to consistent units
    total_volume_m3 = (part_volume_cm3 * num_cavities) / 1e6
    gate_area_m2 = gate_area_mm2 / 1e6
    
    # Volumetric flow rate
    flow_rate_m3_s = melt_velocity_m_s * gate_area_m2
    
    # Filling time
    filling_time_s = total_volume_m3 / flow_rate_m3_s
    
    return {
        "filling_time_s": round(filling_time_s, 2),
        "part_volume_cm3": part_volume_cm3,
        "total_volume_cm3": part_volume_cm3 * num_cavities,
        "flow_rate_cm3_s": round(flow_rate_m3_s * 1e6, 2),
        "melt_velocity_m_s": melt_velocity_m_s,
        "gate_area_mm2": gate_area_mm2
    }


def estimate_recommended_velocity(
    wall_thickness_mm: float,
    material: str = "ABS"
) -> Dict[str, Any]:
    """
    Estimate recommended melt velocity based on wall thickness.
    
    Thinner walls → higher velocity to prevent freeze-off
    Thicker walls → lower velocity for controlled filling
    
    Args:
        wall_thickness_mm: Wall thickness in mm
        material: Material name
    
    Returns:
        Recommended velocity range
    """
    # Empirical relationship (simplified from Eq 5.23)
    # V_rec ≈ 0.8 / H for ABS-like materials
    
    H = wall_thickness_mm
    
    if H <= 1.0:
        v_min, v_max = 0.8, 1.5
        note = "Thin wall - high velocity to prevent freeze-off"
    elif H <= 2.0:
        v_min, v_max = 0.5, 1.0
        note = "Standard wall - typical velocity range"
    elif H <= 3.0:
        v_min, v_max = 0.3, 0.7
        note = "Moderate wall - controlled filling"
    else:
        v_min, v_max = 0.2, 0.5
        note = "Thick wall - slow filling to reduce shear heating"
    
    v_recommended = (v_min + v_max) / 2
    
    return {
        "recommended_velocity_m_s": round(v_recommended, 2),
        "velocity_range_m_s": [v_min, v_max],
        "wall_thickness_mm": wall_thickness_mm,
        "material": material,
        "notes": note
    }


# =============================================================================
# COMPLETE FILLING ANALYSIS
# =============================================================================

def analyze_cavity_filling(
    material: str,
    part_volume_cm3: float,
    flow_length_mm: float,
    wall_thickness_mm: float,
    projected_area_cm2: float,
    num_cavities: int = 1,
    melt_temperature_c: float = None,
    packing_pressure_percent: float = 70
) -> Dict[str, Any]:
    """
    Complete cavity filling analysis.
    
    Args:
        material: Material name
        part_volume_cm3: Part volume in cm³
        flow_length_mm: Maximum flow length in mm
        wall_thickness_mm: Wall thickness in mm
        projected_area_cm2: Projected area in cm²
        num_cavities: Number of cavities
        melt_temperature_c: Melt temperature (uses mid-range if None)
        packing_pressure_percent: Packing pressure as % of filling
    
    Returns:
        Complete filling analysis with all parameters
    """
    
    # Get recommended velocity
    velocity = estimate_recommended_velocity(wall_thickness_mm, material)
    melt_velocity = velocity["recommended_velocity_m_s"]
    
    # Calculate filling pressure
    filling = estimate_filling_pressure(
        material=material,
        flow_length_mm=flow_length_mm,
        wall_thickness_mm=wall_thickness_mm,
        melt_velocity_m_s=melt_velocity,
        melt_temperature_c=melt_temperature_c
    )
    
    if "error" in filling:
        return filling
    
    # Calculate clamp tonnage
    clamp = estimate_clamp_tonnage(
        filling_pressure_mpa=filling["filling_pressure_mpa"],
        projected_area_cm2=projected_area_cm2,
        packing_pressure_percent=packing_pressure_percent
    )
    
    # Estimate filling time
    gate_area = 2.0 * wall_thickness_mm  # Approximate gate area
    timing = calculate_filling_time(
        part_volume_cm3=part_volume_cm3,
        num_cavities=num_cavities,
        melt_velocity_m_s=melt_velocity,
        gate_area_mm2=gate_area
    )
    
    return {
        "material": filling["material"],
        "grade": filling.get("grade"),
        "melt_temperature_c": filling["temperature_c"],
        
        "geometry": {
            "part_volume_cm3": part_volume_cm3,
            "flow_length_mm": flow_length_mm,
            "wall_thickness_mm": wall_thickness_mm,
            "projected_area_cm2": projected_area_cm2,
            "num_cavities": num_cavities
        },
        
        "process_parameters": {
            "melt_velocity_m_s": melt_velocity,
            "velocity_range_m_s": velocity["velocity_range_m_s"],
            "shear_rate_s": filling["shear_rate_s"],
            "viscosity_pa_s": filling["viscosity_pa_s"]
        },
        
        "filling_analysis": {
            "filling_pressure_mpa": filling["filling_pressure_mpa"],
            "filling_time_s": timing["filling_time_s"],
            "flow_rate_cm3_s": timing["flow_rate_cm3_s"]
        },
        
        "clamp_tonnage": {
            "required_kn": clamp["required_clamp_force_kn"],
            "required_tons": clamp["required_clamp_force_tons"],
            "recommended_machine_tons": clamp["recommended_machine_tons"],
            "controlling_phase": clamp["controlling_phase"],
            "packing_pressure_percent": packing_pressure_percent
        },
        
        "recommendations": {
            "machine_size_tons": clamp["recommended_machine_tons"],
            "injection_pressure_check": "OK" if filling["filling_pressure_mpa"] < 150 else "HIGH",
            "velocity_note": velocity["notes"]
        },
        
        "warnings": [filling.get("warning")] if filling.get("warning") else []
    }
