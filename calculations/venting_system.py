"""
Venting System Design.

Vent location, sizing, and design type selection.
Source: Injection Mold Design Engineering, Chapter 8

Key calculations:
- Pressure drop in vent channel (Eq. 8.1)
- Minimum vent thickness for air flow (Eq. 8.2)
- Maximum vent thickness to prevent flash (Eq. 8.3)
- Vent location identification (3 types)
- Vent design selection (5 alternatives)

Defects from poor venting:
- Short shots (incomplete fill)
- Burn marks (dieseling)
- Weak weld lines
"""

import math
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from enum import Enum


# =============================================================================
# CONSTANTS
# =============================================================================

# Air viscosity at room temperature (conservative)
AIR_VISCOSITY_PA_S = 1.8e-5  # Pa·s

# Maximum allowable pressure drop (1 atmosphere)
MAX_PRESSURE_DROP_PA = 100000  # Pa (0.1 MPa)

# Typical melt pressure ramp rate
TYPICAL_PRESSURE_RAMP_PA_S = 100e6  # 100 MPa/s


# =============================================================================
# VENT LOCATION TYPES
# =============================================================================

class VentLocationType(str, Enum):
    """Three primary vent location types."""
    PARTING_PLANE = "parting_plane"  # End of flow, edges
    WELD_LINE = "weld_line"  # Internal melt front convergence
    DEAD_POCKET = "dead_pocket"  # Boss ends, rib tops, corners


class VentDesignType(str, Enum):
    """Five vent design alternatives."""
    PARTING_DISCRETE = "parting_discrete"
    PARTING_RING = "parting_ring"
    EJECTOR_PIN = "ejector_pin"
    MACHINED_INSERT = "machined_insert"
    SINTERED = "sintered"


class MaterialViscosityClass(str, Enum):
    """Material viscosity classification for vent sizing."""
    LOW = "low"  # PP, PA, POM, PE
    MEDIUM = "medium"  # PS, ABS, PC, PMMA


@dataclass
class VentLocation:
    """Vent location specification."""
    location_type: VentLocationType
    count: int
    description: str
    priority: str


@dataclass
class VentDesign:
    """Vent design specification."""
    design_type: VentDesignType
    thickness_mm: float
    length_mm: float
    width_mm: float
    cost_level: str
    maintenance: str


# =============================================================================
# VENT THICKNESS RECOMMENDATIONS (Table 8.1)
# =============================================================================

VENT_THICKNESS_RECOMMENDATIONS: Dict[str, Dict[str, float]] = {
    "low_viscosity": {
        "materials": ["PP", "PA", "POM", "PE", "PA6", "PA66"],
        "glanvill_1965_mm": 0.08,
        "rosato_1986_mm": 0.10,
        "menges_2001_mm": 0.015,
        "recommended_min_mm": 0.015,
        "recommended_max_mm": 0.05,
    },
    "medium_viscosity": {
        "materials": ["PS", "ABS", "PC", "PMMA", "SAN", "ASA"],
        "glanvill_1965_mm": 0.20,
        "rosato_1986_mm": 0.30,
        "menges_2001_mm": 0.03,
        "recommended_min_mm": 0.03,
        "recommended_max_mm": 0.08,
    },
}


# =============================================================================
# VENT DESIGN ALTERNATIVES (Table 8.3)
# =============================================================================

VENT_DESIGNS: Dict[VentDesignType, Dict[str, Any]] = {
    VentDesignType.PARTING_DISCRETE: {
        "name": "Parting Plane Discrete Vents",
        "thickness_mm": (0.02, 0.05),
        "length_mm": 2.0,
        "width_mm": (10, 50),
        "relief_channel_mm": 2.0,
        "cost": "Low ($50-200)",
        "effectiveness": "High",
        "maintenance": "Medium",
        "advantages": "Simple, easy to add, direct path",
        "limitations": "Flash risk with deflection, visible",
    },
    VentDesignType.PARTING_RING: {
        "name": "Parting Plane Ring Vents",
        "thickness_mm": (0.015, 0.03),
        "length_mm": 1.0,
        "width_mm": "continuous",
        "relief_channel_mm": 2.5,
        "cost": "Medium ($200-500)",
        "effectiveness": "Very High",
        "maintenance": "Low-Medium",
        "advantages": "Maximum venting, uniform release",
        "limitations": "Very high flash risk, aesthetic concerns",
    },
    VentDesignType.EJECTOR_PIN: {
        "name": "Ejector Pin Clearance Vents",
        "thickness_mm": 0.065,  # radial clearance
        "diametral_clearance_mm": 0.13,
        "vent_depth_mm": 3.0,
        "cost": "Very Low (no additional)",
        "effectiveness": "High",
        "maintenance": "Low (self-clearing)",
        "advantages": "No cost, dual purpose, standard",
        "limitations": "Thicker than optimal, location limited",
    },
    VentDesignType.MACHINED_INSERT: {
        "name": "Vented Inserts (Machined)",
        "thickness_mm": 0.05,
        "length_mm": 2.0,
        "cost": "Medium-High ($200-800)",
        "effectiveness": "Medium-High",
        "maintenance": "Medium-High",
        "advantages": "Flexible placement, replaceable",
        "limitations": "Higher cost, complex machining",
    },
    VentDesignType.SINTERED: {
        "name": "Sintered Vents",
        "pore_size_mm": (0.03, 0.1),
        "diameter_mm": (2, 12),
        "cost": "High ($100-400 + replacement)",
        "effectiveness": "High",
        "maintenance": "Very High (replacement required)",
        "replacement_cycles": "50K-200K",
        "advantages": "Effective micro-channels, flush mount",
        "limitations": "Expensive, cannot clean, replacement",
    },
}


# =============================================================================
# PRESSURE DROP CALCULATION (Eq. 8.1)
# =============================================================================

def calculate_vent_pressure_drop(
    flow_rate_cc_s: float,
    length_mm: float,
    width_mm: float,
    thickness_mm: float,
    viscosity_pa_s: float = AIR_VISCOSITY_PA_S
) -> Dict[str, Any]:
    """
    Calculate pressure drop in rectangular vent channel.
    
    ΔP = (12 × μ × V × L) / (W × h³)
    
    Args:
        flow_rate_cc_s: Volumetric flow rate in cc/s
        length_mm: Vent length in mm
        width_mm: Vent width in mm
        thickness_mm: Vent thickness in mm
        viscosity_pa_s: Fluid viscosity (default: air)
    
    Returns:
        Pressure drop analysis
    """
    # Convert to SI units
    V = flow_rate_cc_s * 1e-6  # cc/s to m³/s
    L = length_mm / 1000  # mm to m
    W = width_mm / 1000  # mm to m
    h = thickness_mm / 1000  # mm to m
    
    # Newtonian laminar flow: ΔP = 12μVL / (Wh³)
    delta_P = (12 * viscosity_pa_s * V * L) / (W * h**3)
    
    # Evaluate
    if delta_P < MAX_PRESSURE_DROP_PA:
        status = "OK - adequate venting"
    elif delta_P < 2 * MAX_PRESSURE_DROP_PA:
        status = "WARNING - marginal venting, consider larger vent"
    else:
        status = "CRITICAL - insufficient venting, enlarge vent"
    
    return {
        "pressure_drop_pa": round(delta_P, 1),
        "pressure_drop_mpa": round(delta_P / 1e6, 4),
        "pressure_drop_atm": round(delta_P / MAX_PRESSURE_DROP_PA, 2),
        "max_allowed_pa": MAX_PRESSURE_DROP_PA,
        "status": status,
        "method": "Newtonian laminar flow (conservative)"
    }


# =============================================================================
# MINIMUM VENT THICKNESS (Eq. 8.2)
# =============================================================================

def calculate_min_vent_thickness(
    flow_rate_cc_s: float,
    length_mm: float,
    width_mm: float,
    max_pressure_drop_pa: float = MAX_PRESSURE_DROP_PA,
    viscosity_pa_s: float = AIR_VISCOSITY_PA_S
) -> Dict[str, Any]:
    """
    Calculate minimum vent thickness for adequate air flow.
    
    h_min = (12 × μ × V × L / (ΔP × W))^(1/3)
    
    Args:
        flow_rate_cc_s: Air flow rate in cc/s (≈ melt flow rate)
        length_mm: Vent length in mm
        width_mm: Vent width in mm
        max_pressure_drop_pa: Maximum allowable pressure drop
        viscosity_pa_s: Air viscosity
    
    Returns:
        Minimum vent thickness specification
    """
    # Convert to SI units
    V = flow_rate_cc_s * 1e-6  # m³/s
    L = length_mm / 1000  # m
    W = width_mm / 1000  # m
    
    # h_min = (12μVL / (ΔP×W))^(1/3)
    numerator = 12 * viscosity_pa_s * V * L
    denominator = max_pressure_drop_pa * W
    h_min_m = (numerator / denominator) ** (1/3)
    h_min_mm = h_min_m * 1000
    
    # Recommend practical value
    if h_min_mm < 0.02:
        recommended_mm = 0.02
        note = "Calculated value very thin, use 0.02mm minimum"
    elif h_min_mm < 0.05:
        recommended_mm = round(h_min_mm, 3)
        note = "Within typical range"
    else:
        recommended_mm = round(h_min_mm, 3)
        note = "Thicker than typical - verify dimensions or reduce flow rate"
    
    return {
        "h_min_mm": round(h_min_mm, 4),
        "recommended_mm": recommended_mm,
        "note": note,
        "typical_range_mm": "0.02-0.05",
        "formula": "h = (12μVL / ΔPW)^(1/3)"
    }


# =============================================================================
# MAXIMUM VENT THICKNESS (Eq. 8.3)
# =============================================================================

def calculate_max_vent_thickness(
    flash_length_mm: float = 0.2,
    melt_viscosity_pa_s: float = 10.0,
    melt_pressure_pa: float = 300000,
    solidification_time_s: float = 0.003,
    length_mm: float = 5.0,
    width_mm: float = 10.0
) -> Dict[str, Any]:
    """
    Calculate maximum vent thickness to prevent flash.
    
    Based on Newtonian flow and solidification time.
    
    Args:
        flash_length_mm: Allowable flash length (typically 0.2mm)
        melt_viscosity_pa_s: Shear-thinned melt viscosity
        melt_pressure_pa: Melt pressure at vent
        solidification_time_s: Time for flash to solidify
        length_mm: Vent length
        width_mm: Vent width
    
    Returns:
        Maximum vent thickness specification
    """
    # Convert to SI
    x_flash = flash_length_mm / 1000  # m
    L = length_mm / 1000  # m
    W = width_mm / 1000  # m
    
    # Simplified analysis: volume of flash = flow through vent
    # V_flash = x_flash × W × h
    # V_flow = ΔP × W × h³ × t / (12 × μ × L)
    # Setting equal and solving for h:
    # h_max ≈ (12 × μ × L × x_flash / (P × t))^(1/2)
    
    numerator = 12 * melt_viscosity_pa_s * L * x_flash
    denominator = melt_pressure_pa * solidification_time_s
    h_max_m = math.sqrt(numerator / denominator)
    h_max_mm = h_max_m * 1000
    
    # Clamp to practical range
    if h_max_mm > 0.10:
        recommended_mm = 0.10
        note = "Calculated value high, use 0.10mm max for safety"
    elif h_max_mm < 0.02:
        recommended_mm = h_max_mm
        note = "Very thin required - high flash risk, use extreme care"
    else:
        recommended_mm = round(h_max_mm, 3)
        note = "Within typical range"
    
    return {
        "h_max_mm": round(h_max_mm, 4),
        "recommended_mm": round(recommended_mm, 3),
        "flash_length_mm": flash_length_mm,
        "note": note,
        "typical_range_mm": "0.06-0.10"
    }


# =============================================================================
# FLASH SOLIDIFICATION TIME (Eq. 8.6)
# =============================================================================

def estimate_flash_solidification_time(
    vent_thickness_mm: float,
    thermal_diffusivity_mm2_s: float = 0.1
) -> float:
    """
    Estimate flash solidification time using gate freeze correlation.
    
    Based on Chapter 7, Table 7.4 for thin sections.
    
    Args:
        vent_thickness_mm: Vent thickness in mm
        thermal_diffusivity_mm2_s: Material thermal diffusivity
    
    Returns:
        Estimated solidification time in seconds
    """
    # Simplified: t ≈ h² / (π²α) for thin strip
    h = vent_thickness_mm
    alpha = thermal_diffusivity_mm2_s
    
    t_freeze = (h ** 2) / (math.pi ** 2 * alpha)
    
    return round(t_freeze, 4)


# =============================================================================
# MELT PRESSURE AT VENT (Eq. 8.4)
# =============================================================================

def calculate_melt_pressure_at_vent(
    pressure_ramp_pa_s: float = TYPICAL_PRESSURE_RAMP_PA_S,
    solidification_time_s: float = 0.003
) -> Dict[str, Any]:
    """
    Estimate melt pressure during flash solidification.
    
    P_melt = (dP/dt) × t_flash
    
    Args:
        pressure_ramp_pa_s: Melt pressure ramp rate (Pa/s)
        solidification_time_s: Flash solidification time
    
    Returns:
        Melt pressure estimation
    """
    P_melt = pressure_ramp_pa_s * solidification_time_s
    
    return {
        "melt_pressure_pa": round(P_melt, 0),
        "melt_pressure_mpa": round(P_melt / 1e6, 2),
        "ramp_rate_mpa_s": pressure_ramp_pa_s / 1e6,
        "solidification_time_s": solidification_time_s,
        "note": "Conservative linear ramp assumption"
    }


# =============================================================================
# VENT THICKNESS BY MATERIAL
# =============================================================================

def get_vent_thickness_recommendation(
    material: str
) -> Dict[str, Any]:
    """
    Get recommended vent thickness for material.
    
    Args:
        material: Material name (e.g., "ABS", "PP", "PC")
    
    Returns:
        Vent thickness recommendations
    """
    material_upper = material.upper()
    
    # Check low viscosity
    if any(m in material_upper for m in ["PP", "PA", "POM", "PE", "NYLON"]):
        data = VENT_THICKNESS_RECOMMENDATIONS["low_viscosity"]
        viscosity_class = "Low viscosity"
    else:
        # Default to medium viscosity
        data = VENT_THICKNESS_RECOMMENDATIONS["medium_viscosity"]
        viscosity_class = "Medium viscosity"
    
    return {
        "material": material,
        "viscosity_class": viscosity_class,
        "recommended_min_mm": data["recommended_min_mm"],
        "recommended_max_mm": data["recommended_max_mm"],
        "modern_recommendation_mm": data["menges_2001_mm"],
        "historical_note": f"Trend: {data['glanvill_1965_mm']}mm (1965) → {data['menges_2001_mm']}mm (2001)"
    }


# =============================================================================
# VENT LOCATION IDENTIFICATION
# =============================================================================

def identify_vent_locations(
    has_parting_line_edges: bool = True,
    num_gates: int = 1,
    has_bosses: bool = False,
    has_ribs: bool = False,
    has_corners: bool = False,
    complex_geometry: bool = False
) -> Dict[str, Any]:
    """
    Identify required vent locations based on part geometry.
    
    Args:
        has_parting_line_edges: Part has edges on parting line
        num_gates: Number of gates (>1 creates weld lines)
        has_bosses: Part has boss features
        has_ribs: Part has rib features
        has_corners: Part has corner cutouts
        complex_geometry: Complex internal geometry
    
    Returns:
        Vent location recommendations
    """
    locations = []
    
    # Type 1: Parting plane vents (always needed)
    if has_parting_line_edges:
        locations.append(VentLocation(
            location_type=VentLocationType.PARTING_PLANE,
            count=4 + (4 if complex_geometry else 0),
            description="End of flow on parting plane edges",
            priority="HIGH"
        ))
    
    # Type 2: Weld line vents (if multiple gates)
    if num_gates > 1:
        weld_count = (num_gates - 1) * 2 + (5 if complex_geometry else 2)
        locations.append(VentLocation(
            location_type=VentLocationType.WELD_LINE,
            count=weld_count,
            description="Internal weld line convergence points",
            priority="MEDIUM"
        ))
    
    # Type 3: Dead pocket vents
    dead_pocket_count = 0
    if has_bosses:
        dead_pocket_count += 4
    if has_ribs:
        dead_pocket_count += 6
    if has_corners:
        dead_pocket_count += 4
    if complex_geometry:
        dead_pocket_count += 10
    
    if dead_pocket_count > 0:
        locations.append(VentLocation(
            location_type=VentLocationType.DEAD_POCKET,
            count=dead_pocket_count,
            description="Boss ends, rib tops, corner cutouts",
            priority="LOW-MEDIUM"
        ))
    
    total_count = sum(loc.count for loc in locations)
    
    return {
        "locations": [
            {
                "type": loc.location_type.value,
                "count": loc.count,
                "description": loc.description,
                "priority": loc.priority
            }
            for loc in locations
        ],
        "total_vent_count": total_count,
        "recommendation": "Initially vent HIGH priority locations only. Add others post-trialing as needed."
    }


# =============================================================================
# VENT DESIGN SELECTION
# =============================================================================

def select_vent_design(
    location_type: str,
    aesthetic_surface: bool = False,
    budget_constrained: bool = False,
    high_volume: bool = False
) -> Dict[str, Any]:
    """
    Select appropriate vent design type.
    
    Args:
        location_type: "parting_plane", "weld_line", or "dead_pocket"
        aesthetic_surface: Vent on visible surface
        budget_constrained: Minimize cost
        high_volume: High production volume
    
    Returns:
        Recommended vent design
    """
    if location_type == "parting_plane":
        if aesthetic_surface:
            design = VentDesignType.PARTING_DISCRETE
            thickness = 0.02  # Thin to minimize vestige
            note = "Use thin 0.02mm to minimize flash on aesthetic surface"
        else:
            design = VentDesignType.PARTING_DISCRETE
            thickness = 0.05
            note = "Standard discrete vent at end of flow"
    
    elif location_type == "weld_line":
        design = VentDesignType.EJECTOR_PIN
        thickness = 0.065
        note = "Ejector pin clearance provides venting at weld lines"
    
    elif location_type == "dead_pocket":
        if budget_constrained:
            design = VentDesignType.EJECTOR_PIN
            thickness = 0.065
            note = "Ejector blade preferred for dead pockets (dual purpose)"
        elif high_volume:
            design = VentDesignType.SINTERED
            thickness = 0.05  # pore size
            note = "Sintered vent for flat surfaces - budget for replacement"
        else:
            design = VentDesignType.MACHINED_INSERT
            thickness = 0.05
            note = "Machined insert for complex dead pocket geometry"
    
    else:
        design = VentDesignType.PARTING_DISCRETE
        thickness = 0.05
        note = "Default to parting plane discrete vent"
    
    design_info = VENT_DESIGNS[design]
    
    return {
        "design_type": design.value,
        "name": design_info["name"],
        "thickness_mm": thickness,
        "cost": design_info["cost"],
        "effectiveness": design_info["effectiveness"],
        "maintenance": design_info["maintenance"],
        "advantages": design_info["advantages"],
        "limitations": design_info["limitations"],
        "note": note
    }


# =============================================================================
# COMPLETE VENT SYSTEM DESIGN
# =============================================================================

def design_venting_system(
    melt_flow_rate_cc_s: float,
    material: str,
    num_gates: int = 1,
    has_bosses: bool = False,
    has_ribs: bool = False,
    aesthetic_parting_line: bool = False,
    vent_length_mm: float = 3.0,
    vent_width_mm: float = 10.0
) -> Dict[str, Any]:
    """
    Complete venting system design.
    
    Args:
        melt_flow_rate_cc_s: Melt injection rate (cc/s)
        material: Material name
        num_gates: Number of gates
        has_bosses: Part has bosses
        has_ribs: Part has ribs
        aesthetic_parting_line: Aesthetic surface at parting line
        vent_length_mm: Standard vent length
        vent_width_mm: Standard vent width
    
    Returns:
        Complete venting system specification
    """
    # Air flow rate ≈ melt flow rate
    air_flow_cc_s = melt_flow_rate_cc_s
    
    # Get material recommendation
    material_rec = get_vent_thickness_recommendation(material)
    
    # Calculate minimum thickness
    h_min = calculate_min_vent_thickness(
        flow_rate_cc_s=air_flow_cc_s,
        length_mm=vent_length_mm,
        width_mm=vent_width_mm
    )
    
    # Calculate maximum thickness (flash prevention)
    t_solid = estimate_flash_solidification_time(material_rec["recommended_max_mm"])
    P_melt = calculate_melt_pressure_at_vent(solidification_time_s=t_solid)
    h_max = calculate_max_vent_thickness(
        flash_length_mm=0.2,
        melt_viscosity_pa_s=10.0,
        melt_pressure_pa=P_melt["melt_pressure_pa"],
        solidification_time_s=t_solid,
        length_mm=vent_length_mm,
        width_mm=vent_width_mm
    )
    
    # Identify locations
    locations = identify_vent_locations(
        has_parting_line_edges=True,
        num_gates=num_gates,
        has_bosses=has_bosses,
        has_ribs=has_ribs,
        complex_geometry=(num_gates > 2 or (has_bosses and has_ribs))
    )
    
    # Select designs for each location type
    designs = []
    for loc in locations["locations"]:
        design = select_vent_design(
            location_type=loc["type"],
            aesthetic_surface=aesthetic_parting_line and loc["type"] == "parting_plane"
        )
        design["location"] = loc
        designs.append(design)
    
    # Recommended thickness
    recommended_thickness = max(
        h_min["recommended_mm"],
        material_rec["recommended_min_mm"]
    )
    recommended_thickness = min(
        recommended_thickness,
        h_max["recommended_mm"],
        material_rec["recommended_max_mm"]
    )
    
    # Verify pressure drop at recommended thickness
    pressure_check = calculate_vent_pressure_drop(
        flow_rate_cc_s=air_flow_cc_s,
        length_mm=vent_length_mm,
        width_mm=vent_width_mm,
        thickness_mm=recommended_thickness
    )
    
    return {
        "material": material,
        "air_flow_rate_cc_s": air_flow_cc_s,
        "thickness_analysis": {
            "minimum_mm": h_min["h_min_mm"],
            "maximum_mm": h_max["h_max_mm"],
            "recommended_mm": round(recommended_thickness, 3),
            "material_range_mm": f"{material_rec['recommended_min_mm']}-{material_rec['recommended_max_mm']}"
        },
        "pressure_drop": pressure_check,
        "vent_locations": locations,
        "vent_designs": designs,
        "total_vent_count": locations["total_vent_count"],
        "dimensions": {
            "length_mm": vent_length_mm,
            "width_mm": vent_width_mm,
            "thickness_mm": round(recommended_thickness, 3),
            "relief_channel_mm": 2.0
        },
        "recommendations": [
            f"Use {round(recommended_thickness, 3)}mm thickness for {material}",
            "Start with HIGH priority vents only",
            "Add additional vents post-trialing if needed",
            "Monitor for burn marks and short shots"
        ]
    }
