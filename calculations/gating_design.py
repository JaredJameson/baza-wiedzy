"""
Gating Design.

Gate type selection, shear rate, pressure drop, and freeze time calculations.
Source: Injection Mold Design Engineering, Chapter 7

Key calculations:
- Shear rate (Table 7.2) - Strip and Cylinder, Newtonian and Power-law
- Pressure drop (Table 7.3) - Strip and Cylinder
- Gate freeze time (Table 7.4) - Pack time estimation
- Gate type selection (Table 7.1) - 10 gate types
"""

import math
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum


# =============================================================================
# GATE TYPES (Table 7.1)
# =============================================================================

class GateType(str, Enum):
    """10 standard gate types."""
    SPRUE = "sprue"
    PIN_POINT = "pin_point"
    EDGE = "edge"
    TAB = "tab"
    FAN = "fan"
    FLASH_DIAPHRAGM = "flash_diaphragm"
    TUNNEL = "tunnel"
    THERMAL_PIN_POINT = "thermal_pin_point"
    THERMAL_SPRUE = "thermal_sprue"
    VALVE = "valve"


class RunnerType(str, Enum):
    COLD = "cold"
    HOT = "hot"


class DeGatingMethod(str, Enum):
    MANUAL = "manual"
    AUTOMATIC = "automatic"


class ShearRateLevel(str, Enum):
    LOW = "low"      # ~10,000 s⁻¹
    MODERATE = "moderate"  # ~40,000 s⁻¹
    HIGH = "high"    # ~100,000 s⁻¹


class FlowPattern(str, Enum):
    RADIAL = "radial"
    LINEAR = "linear"


@dataclass
class GateProperties:
    """Properties of a gate type."""
    name: str
    runner_type: RunnerType
    de_gating: DeGatingMethod
    shear_level: ShearRateLevel
    flow_pattern: FlowPattern
    geometry: str  # "cylinder" or "strip"
    notes: str


GATE_TYPES: Dict[GateType, GateProperties] = {
    GateType.SPRUE: GateProperties(
        "Sprue Gate", RunnerType.COLD, DeGatingMethod.MANUAL,
        ShearRateLevel.MODERATE, FlowPattern.RADIAL, "cylinder",
        "Direct connection, large vestige, difficult de-gating"
    ),
    GateType.PIN_POINT: GateProperties(
        "Pin-Point Gate", RunnerType.COLD, DeGatingMethod.AUTOMATIC,
        ShearRateLevel.HIGH, FlowPattern.RADIAL, "cylinder",
        "Three-plate mold, small vestige, high pressure drop"
    ),
    GateType.EDGE: GateProperties(
        "Edge Gate", RunnerType.COLD, DeGatingMethod.MANUAL,
        ShearRateLevel.MODERATE, FlowPattern.RADIAL, "strip",
        "Versatile, adjustable dimensions"
    ),
    GateType.TAB: GateProperties(
        "Tab Gate", RunnerType.COLD, DeGatingMethod.MANUAL,
        ShearRateLevel.MODERATE, FlowPattern.RADIAL, "strip",
        "Edge variant with permanent tab, potential sink"
    ),
    GateType.FAN: GateProperties(
        "Fan Gate", RunnerType.COLD, DeGatingMethod.MANUAL,
        ShearRateLevel.LOW, FlowPattern.LINEAR, "strip",
        "Wide gate, low shear, linear flow"
    ),
    GateType.FLASH_DIAPHRAGM: GateProperties(
        "Flash/Diaphragm Gate", RunnerType.COLD, DeGatingMethod.MANUAL,
        ShearRateLevel.MODERATE, FlowPattern.LINEAR, "strip",
        "Thin gate, flex or punch removal"
    ),
    GateType.TUNNEL: GateProperties(
        "Tunnel/Submarine Gate", RunnerType.COLD, DeGatingMethod.AUTOMATIC,
        ShearRateLevel.HIGH, FlowPattern.RADIAL, "cylinder",
        "Two-plate auto de-gating, 45° angle, 20° taper"
    ),
    GateType.THERMAL_PIN_POINT: GateProperties(
        "Thermal Pin-Point", RunnerType.HOT, DeGatingMethod.AUTOMATIC,
        ShearRateLevel.HIGH, FlowPattern.RADIAL, "cylinder",
        "Torpedo with orifices, plug seal, economical hot runner"
    ),
    GateType.THERMAL_SPRUE: GateProperties(
        "Thermal Sprue", RunnerType.HOT, DeGatingMethod.AUTOMATIC,
        ShearRateLevel.MODERATE, FlowPattern.RADIAL, "cylinder",
        "Open bore, lower shear, sprue vestige"
    ),
    GateType.VALVE: GateProperties(
        "Valve Gate", RunnerType.HOT, DeGatingMethod.AUTOMATIC,
        ShearRateLevel.MODERATE, FlowPattern.RADIAL, "cylinder",
        "Mechanical seal, minimal vestige, 2× cost, sequential filling"
    ),
}


def select_gate_type(
    runner_type: str = "cold",
    automatic_degating: bool = False,
    max_shear_level: str = "high",
    linear_flow_required: bool = False,
    aesthetic_critical: bool = False
) -> Dict[str, Any]:
    """
    Recommend gate type based on requirements.
    
    Args:
        runner_type: "cold" or "hot"
        automatic_degating: Require automatic de-gating
        max_shear_level: Maximum acceptable shear ("low", "moderate", "high")
        linear_flow_required: Need linear flow pattern
        aesthetic_critical: Minimal vestige required
    
    Returns:
        Recommended gate type with properties
    """
    candidates = []
    
    for gate_type, props in GATE_TYPES.items():
        # Filter by runner type
        if runner_type == "cold" and props.runner_type == RunnerType.HOT:
            continue
        if runner_type == "hot" and props.runner_type == RunnerType.COLD:
            continue
        
        # Filter by de-gating
        if automatic_degating and props.de_gating == DeGatingMethod.MANUAL:
            continue
        
        # Filter by shear level
        shear_order = {"low": 1, "moderate": 2, "high": 3}
        if shear_order.get(props.shear_level.value, 3) > shear_order.get(max_shear_level, 3):
            continue
        
        # Filter by flow pattern
        if linear_flow_required and props.flow_pattern == FlowPattern.RADIAL:
            continue
        
        candidates.append((gate_type, props))
    
    if not candidates:
        # Fallback to edge gate
        candidates = [(GateType.EDGE, GATE_TYPES[GateType.EDGE])]
    
    # Prioritize by aesthetic requirements
    if aesthetic_critical:
        # Prefer valve gate for hot runner, pin-point/tunnel for cold
        for gate_type, props in candidates:
            if gate_type in [GateType.VALVE, GateType.PIN_POINT, GateType.TUNNEL]:
                selected = (gate_type, props)
                break
        else:
            selected = candidates[0]
    else:
        selected = candidates[0]
    
    gate_type, props = selected
    
    return {
        "gate_type": gate_type.value,
        "name": props.name,
        "runner_type": props.runner_type.value,
        "de_gating": props.de_gating.value,
        "shear_level": props.shear_level.value,
        "flow_pattern": props.flow_pattern.value,
        "geometry": props.geometry,
        "notes": props.notes,
        "all_candidates": [g.value for g, _ in candidates]
    }


# =============================================================================
# SHEAR RATE CALCULATIONS (Table 7.2)
# =============================================================================

def calculate_shear_rate_strip_newtonian(
    flow_rate_mm3_s: float,
    width_mm: float,
    thickness_mm: float
) -> float:
    """
    Shear rate in strip geometry (Newtonian).
    
    γ̇ = 6V / (W × h²)
    """
    return (6 * flow_rate_mm3_s) / (width_mm * thickness_mm ** 2)


def calculate_shear_rate_strip_power_law(
    flow_rate_mm3_s: float,
    width_mm: float,
    thickness_mm: float,
    n: float = 0.35
) -> float:
    """
    Shear rate in strip geometry (Power-law) - PREFERRED.
    
    γ̇ = [(2n+2)/n] × V / (W × h²)
    """
    coefficient = (2 * n + 2) / n
    return coefficient * flow_rate_mm3_s / (width_mm * thickness_mm ** 2)


def calculate_shear_rate_cylinder_newtonian(
    flow_rate_mm3_s: float,
    radius_mm: float
) -> float:
    """
    Shear rate in cylinder geometry (Newtonian).
    
    γ̇ = 4V / (π × R³)
    """
    return (4 * flow_rate_mm3_s) / (math.pi * radius_mm ** 3)


def calculate_shear_rate_cylinder_power_law(
    flow_rate_mm3_s: float,
    radius_mm: float,
    n: float = 0.35
) -> float:
    """
    Shear rate in cylinder geometry (Power-law) - PREFERRED.
    
    γ̇ = [(3n+1)/n] × V / (π × R³)
    """
    coefficient = (3 * n + 1) / n
    return coefficient * flow_rate_mm3_s / (math.pi * radius_mm ** 3)


def calculate_shear_rate(
    geometry: str,
    flow_rate_mm3_s: float,
    dimension1_mm: float,  # width for strip, radius for cylinder
    dimension2_mm: float = None,  # thickness for strip, None for cylinder
    n: float = 0.35,
    use_power_law: bool = True
) -> Dict[str, Any]:
    """
    Calculate shear rate for gate.
    
    Args:
        geometry: "strip" or "cylinder"
        flow_rate_mm3_s: Volumetric flow rate in mm³/s
        dimension1_mm: Width (strip) or radius (cylinder)
        dimension2_mm: Thickness (strip only)
        n: Power-law index (typically 0.3-0.6)
        use_power_law: Use power-law model (recommended)
    
    Returns:
        Shear rate calculation with verification
    """
    if geometry == "strip":
        if dimension2_mm is None:
            raise ValueError("thickness required for strip geometry")
        
        if use_power_law:
            shear_rate = calculate_shear_rate_strip_power_law(
                flow_rate_mm3_s, dimension1_mm, dimension2_mm, n
            )
            method = "Power-law (PREFERRED)"
        else:
            shear_rate = calculate_shear_rate_strip_newtonian(
                flow_rate_mm3_s, dimension1_mm, dimension2_mm
            )
            method = "Newtonian"
    else:  # cylinder
        if use_power_law:
            shear_rate = calculate_shear_rate_cylinder_power_law(
                flow_rate_mm3_s, dimension1_mm, n
            )
            method = "Power-law (PREFERRED)"
        else:
            shear_rate = calculate_shear_rate_cylinder_newtonian(
                flow_rate_mm3_s, dimension1_mm
            )
            method = "Newtonian"
    
    # Classify shear rate level
    if shear_rate < 20000:
        level = "LOW"
        status = "OK"
    elif shear_rate < 60000:
        level = "MODERATE"
        status = "OK"
    elif shear_rate < 100000:
        level = "HIGH"
        status = "WARNING - verify with material data"
    else:
        level = "EXCESSIVE"
        status = "CRITICAL - risk of degradation, jetting, splay"
    
    return {
        "shear_rate_s": round(shear_rate, 0),
        "shear_rate_level": level,
        "status": status,
        "method": method,
        "geometry": geometry,
        "typical_max_abs": 50000,
        "notes": "Verify against Appendix A maximum values"
    }


# =============================================================================
# PRESSURE DROP CALCULATIONS (Table 7.3)
# =============================================================================

def calculate_pressure_drop_strip_power_law(
    k: float,  # Pa·s^n
    n: float,
    length_mm: float,
    flow_rate_mm3_s: float,
    width_mm: float,
    thickness_mm: float
) -> float:
    """
    Pressure drop in strip geometry (Power-law) - PREFERRED.
    
    ΔP = 2k × [(2n+2)/h]^n × [L/(W×h)] × V^n
    
    Returns pressure drop in Pa.
    """
    # Convert mm to m for SI units
    L = length_mm / 1000
    W = width_mm / 1000
    h = thickness_mm / 1000
    V = flow_rate_mm3_s * 1e-9  # mm³/s to m³/s
    
    coefficient = 2 * k * ((2 * n + 2) / h) ** n
    geometry_term = L / (W * h)
    flow_term = V ** n
    
    return coefficient * geometry_term * flow_term


def calculate_pressure_drop_cylinder_power_law(
    k: float,  # Pa·s^n
    n: float,
    length_mm: float,
    flow_rate_mm3_s: float,
    radius_mm: float
) -> float:
    """
    Pressure drop in cylinder geometry (Power-law) - PREFERRED.
    
    ΔP = 2k × [(3n+1)/R]^n × [L/(π×R³)] × V^n
    
    Returns pressure drop in Pa.
    """
    # Convert mm to m for SI units
    L = length_mm / 1000
    R = radius_mm / 1000
    V = flow_rate_mm3_s * 1e-9  # mm³/s to m³/s
    
    coefficient = 2 * k * ((3 * n + 1) / R) ** n
    geometry_term = L / (math.pi * R ** 3)
    flow_term = V ** n
    
    return coefficient * geometry_term * flow_term


def calculate_gate_pressure_drop(
    geometry: str,
    k: float,
    n: float,
    length_mm: float,
    flow_rate_mm3_s: float,
    dimension1_mm: float,  # width for strip, radius for cylinder
    dimension2_mm: float = None  # thickness for strip
) -> Dict[str, Any]:
    """
    Calculate pressure drop through gate.
    
    Args:
        geometry: "strip" or "cylinder"
        k: Consistency index in Pa·s^n
        n: Power-law index
        length_mm: Gate length in mm
        flow_rate_mm3_s: Flow rate in mm³/s
        dimension1_mm: Width (strip) or radius (cylinder)
        dimension2_mm: Thickness (strip only)
    
    Returns:
        Pressure drop with status
    """
    if geometry == "strip":
        if dimension2_mm is None:
            raise ValueError("thickness required for strip geometry")
        delta_P = calculate_pressure_drop_strip_power_law(
            k, n, length_mm, flow_rate_mm3_s, dimension1_mm, dimension2_mm
        )
    else:
        delta_P = calculate_pressure_drop_cylinder_power_law(
            k, n, length_mm, flow_rate_mm3_s, dimension1_mm
        )
    
    delta_P_mpa = delta_P / 1e6
    
    # Evaluate pressure drop
    if delta_P_mpa < 2:
        status = "TYPICAL - acceptable"
    elif delta_P_mpa < 6:
        status = "MODERATE - verify adequate injection pressure"
    elif delta_P_mpa < 10:
        status = "EXCESSIVE - consider enlarging gate"
    else:
        status = "IMPROPER DESIGN - gate too thin or too long"
    
    return {
        "pressure_drop_pa": delta_P,
        "pressure_drop_mpa": round(delta_P_mpa, 2),
        "status": status,
        "typical_mpa": 2,
        "excessive_mpa": 6,
        "improper_mpa": 10,
        "geometry": geometry,
        "method": "Power-law (PREFERRED)"
    }


# =============================================================================
# GATE FREEZE TIME (Table 7.4)
# =============================================================================

def calculate_gate_freeze_time_strip(
    thickness_mm: float,
    thermal_diffusivity_mm2_s: float,
    t_melt_c: float,
    t_wall_c: float,
    t_no_flow_c: float
) -> float:
    """
    Gate freeze time for strip geometry.
    
    t_pack = (h²/π²α) × ln[(4/π) × (T_melt - T_wall)/(T_no-flow - T_wall)]
    
    Returns minimum pack time in seconds.
    """
    h = thickness_mm
    alpha = thermal_diffusivity_mm2_s
    
    temp_ratio = (4 / math.pi) * (t_melt_c - t_wall_c) / (t_no_flow_c - t_wall_c)
    
    if temp_ratio <= 0:
        return 0
    
    t_pack = (h ** 2 / (math.pi ** 2 * alpha)) * math.log(temp_ratio)
    
    return max(0, t_pack)


def calculate_gate_freeze_time_cylinder(
    radius_mm: float,
    thermal_diffusivity_mm2_s: float,
    t_melt_c: float,
    t_wall_c: float,
    t_no_flow_c: float
) -> float:
    """
    Gate freeze time for cylinder geometry.
    
    t_pack = (R²/5.78α) × ln[(4/π) × (T_melt - T_wall)/(T_no-flow - T_wall)]
    
    Returns minimum pack time in seconds.
    """
    R = radius_mm
    alpha = thermal_diffusivity_mm2_s
    
    temp_ratio = (4 / math.pi) * (t_melt_c - t_wall_c) / (t_no_flow_c - t_wall_c)
    
    if temp_ratio <= 0:
        return 0
    
    t_pack = (R ** 2 / (5.78 * alpha)) * math.log(temp_ratio)
    
    return max(0, t_pack)


def calculate_gate_freeze_time(
    geometry: str,
    dimension_mm: float,  # thickness for strip, radius for cylinder
    thermal_diffusivity_mm2_s: float = 0.1,  # typical for thermoplastics
    t_melt_c: float = 240,
    t_wall_c: float = 60,
    t_no_flow_c: float = 120
) -> Dict[str, Any]:
    """
    Calculate gate freeze time (minimum pack time).
    
    Args:
        geometry: "strip" or "cylinder"
        dimension_mm: Thickness (strip) or radius (cylinder)
        thermal_diffusivity_mm2_s: From Appendix A
        t_melt_c: Melt temperature
        t_wall_c: Mold wall temperature
        t_no_flow_c: No-flow temperature (viscosity ≈ 100000 Pa·s)
    
    Returns:
        Pack time estimation
    """
    if geometry == "strip":
        t_pack = calculate_gate_freeze_time_strip(
            dimension_mm, thermal_diffusivity_mm2_s,
            t_melt_c, t_wall_c, t_no_flow_c
        )
    else:
        t_pack = calculate_gate_freeze_time_cylinder(
            dimension_mm, thermal_diffusivity_mm2_s,
            t_melt_c, t_wall_c, t_no_flow_c
        )
    
    # Evaluate pack time
    if t_pack < 0.5:
        status = "VERY SHORT - may cause premature freeze, inadequate packing"
    elif t_pack < 1:
        status = "SHORT - verify adequate packing"
    elif t_pack <= 5:
        status = "TYPICAL - adequate pack time (1-5s)"
    else:
        status = "LONG - may extend cycle time"
    
    return {
        "freeze_time_s": round(t_pack, 2),
        "status": status,
        "typical_range_s": "1-5",
        "geometry": geometry,
        "notes": "Minimum estimate - actual freeze time longer due to melt flow convection"
    }


# =============================================================================
# COMPLETE GATE DESIGN
# =============================================================================

def design_gate(
    gate_type: str,
    flow_rate_cc_s: float,
    gate_dimension_mm: float,  # diameter for cylinder, thickness for strip
    gate_width_mm: float = None,  # for strip gates only
    gate_length_mm: float = None,  # optional, defaults based on type
    k: float = 15000,  # Pa·s^n typical
    n: float = 0.35,
    t_melt_c: float = 240,
    t_wall_c: float = 60,
    t_no_flow_c: float = 120,
    thermal_diffusivity_mm2_s: float = 0.1
) -> Dict[str, Any]:
    """
    Complete gate design analysis.
    
    Args:
        gate_type: Gate type from GateType enum
        flow_rate_cc_s: Flow rate in cc/s
        gate_dimension_mm: Diameter (cylinder) or thickness (strip)
        gate_width_mm: Width for strip gates
        gate_length_mm: Gate length (optional)
        k, n: Power-law parameters
        t_melt_c, t_wall_c, t_no_flow_c: Temperatures
        thermal_diffusivity_mm2_s: From material data
    
    Returns:
        Complete gate analysis
    """
    # Get gate properties
    try:
        gate_enum = GateType(gate_type)
        props = GATE_TYPES[gate_enum]
    except (ValueError, KeyError):
        # Default to edge gate
        gate_enum = GateType.EDGE
        props = GATE_TYPES[gate_enum]
    
    geometry = props.geometry
    flow_rate_mm3_s = flow_rate_cc_s * 1000  # cc/s to mm³/s
    
    # Default gate length
    if gate_length_mm is None:
        if geometry == "cylinder":
            gate_length_mm = gate_dimension_mm  # L ≈ D for cylindrical
        else:
            gate_length_mm = 1.5  # typical for edge gates
    
    # Shear rate calculation
    if geometry == "strip":
        if gate_width_mm is None:
            gate_width_mm = gate_dimension_mm * 3  # typical W/h ratio
        
        shear = calculate_shear_rate(
            geometry, flow_rate_mm3_s,
            gate_width_mm, gate_dimension_mm, n
        )
        
        pressure = calculate_gate_pressure_drop(
            geometry, k, n, gate_length_mm, flow_rate_mm3_s,
            gate_width_mm, gate_dimension_mm
        )
        
        freeze = calculate_gate_freeze_time(
            geometry, gate_dimension_mm,
            thermal_diffusivity_mm2_s, t_melt_c, t_wall_c, t_no_flow_c
        )
    else:  # cylinder
        radius_mm = gate_dimension_mm / 2
        
        shear = calculate_shear_rate(
            geometry, flow_rate_mm3_s,
            radius_mm, None, n
        )
        
        pressure = calculate_gate_pressure_drop(
            geometry, k, n, gate_length_mm, flow_rate_mm3_s,
            radius_mm
        )
        
        freeze = calculate_gate_freeze_time(
            geometry, radius_mm,
            thermal_diffusivity_mm2_s, t_melt_c, t_wall_c, t_no_flow_c
        )
    
    # Overall assessment
    issues = []
    if "EXCESSIVE" in shear["status"] or "CRITICAL" in shear["status"]:
        issues.append("High shear rate - enlarge gate")
    if "EXCESSIVE" in pressure["status"] or "IMPROPER" in pressure["status"]:
        issues.append("High pressure drop - enlarge gate")
    if "VERY SHORT" in freeze["status"]:
        issues.append("Short pack time - enlarge gate")
    if "LONG" in freeze["status"]:
        issues.append("Long freeze time - may extend cycle")
    
    overall_status = "OK" if not issues else "; ".join(issues)
    
    return {
        "gate_type": gate_type,
        "gate_name": props.name,
        "geometry": geometry,
        "dimensions": {
            "diameter_mm" if geometry == "cylinder" else "thickness_mm": gate_dimension_mm,
            "width_mm": gate_width_mm if geometry == "strip" else None,
            "length_mm": gate_length_mm
        },
        "shear_rate": shear,
        "pressure_drop": pressure,
        "freeze_time": freeze,
        "overall_status": overall_status,
        "de_gating": props.de_gating.value,
        "flow_pattern": props.flow_pattern.value
    }
