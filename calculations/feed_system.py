"""
Feed System Design.

Runner sizing, pressure drop, and feed system optimization.
Source: Injection Mold Design Engineering, Chapter 6

Key calculations:
- Pressure drop (Eq 6.3, 6.5) - Newtonian and Power-law
- Runner diameter sizing (Eq 6.8) - Constraint-based
- Pressure allocation (Eq 6.9) - Length-proportional
- Feed system volume (Eq 6.6)
- Hot runner turnover (Eq 6.10-6.11)
- Runner cross-section efficiency (Eq 6.12-6.13)
"""

import math
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum


# =============================================================================
# FEED SYSTEM TYPE SELECTION
# =============================================================================

class FeedSystemType(str, Enum):
    """Feed system types with properties."""
    TWO_PLATE = "two_plate"
    THREE_PLATE = "three_plate"
    INSULATED = "insulated"
    HOT_RUNNER = "hot_runner"
    STACK_MOLD = "stack_mold"


@dataclass
class FeedSystemProperties:
    """Properties of feed system type."""
    name: str
    cost_multiplier: float  # vs two-plate baseline
    material_efficiency: str  # low/moderate/high
    cycle_efficiency: str  # lowest/low/moderate/high/highest
    productivity_multiplier: float  # vs baseline
    typical_use: str


FEED_SYSTEM_TYPES: Dict[FeedSystemType, FeedSystemProperties] = {
    FeedSystemType.TWO_PLATE: FeedSystemProperties(
        "Two-plate cold runner", 1.0, "low", "lowest", 1.0,
        "Prototypes, low volumes, simple parts"
    ),
    FeedSystemType.THREE_PLATE: FeedSystemProperties(
        "Three-plate cold runner", 1.35, "low", "low", 0.9,
        "Gating flexibility, automatic separation"
    ),
    FeedSystemType.INSULATED: FeedSystemProperties(
        "Insulated runner", 1.75, "moderate", "moderate", 1.1,
        "Semicrystalline polymers, moderate volumes"
    ),
    FeedSystemType.HOT_RUNNER: FeedSystemProperties(
        "Hot runner", 2.5, "high", "high", 1.2,
        "High volumes, cycle/material efficiency critical"
    ),
    FeedSystemType.STACK_MOLD: FeedSystemProperties(
        "Stack mold", 7.5, "high", "highest", 3.0,
        "Maximum productivity, same clamp tonnage"
    ),
}


def select_feed_system_type(
    production_volume: str = "medium",  # low, medium, high, very_high
    material_efficiency_priority: bool = False,
    cycle_time_priority: bool = False,
    budget_constrained: bool = True
) -> Dict[str, Any]:
    """
    Recommend feed system type based on requirements.
    
    Args:
        production_volume: Expected production volume
        material_efficiency_priority: Minimize scrap
        cycle_time_priority: Minimize cycle time
        budget_constrained: Limit upfront investment
    
    Returns:
        Recommendation with reasoning
    """
    if production_volume == "low" or budget_constrained:
        recommended = FeedSystemType.TWO_PLATE
        reasoning = "Lowest cost, simplest design"
    elif production_volume == "very_high" and not budget_constrained:
        recommended = FeedSystemType.STACK_MOLD
        reasoning = "Maximum productivity with same clamp force"
    elif material_efficiency_priority or cycle_time_priority:
        recommended = FeedSystemType.HOT_RUNNER
        reasoning = "20% faster cycles, 20% less scrap"
    else:
        recommended = FeedSystemType.TWO_PLATE
        reasoning = "Default choice for medium volumes"
    
    props = FEED_SYSTEM_TYPES[recommended]
    
    return {
        "recommended_type": recommended.value,
        "name": props.name,
        "cost_multiplier": props.cost_multiplier,
        "material_efficiency": props.material_efficiency,
        "cycle_efficiency": props.cycle_efficiency,
        "productivity_multiplier": props.productivity_multiplier,
        "typical_use": props.typical_use,
        "reasoning": reasoning
    }


# =============================================================================
# RUNNER CROSS-SECTION EFFICIENCY
# Source: Table 6.3
# =============================================================================

class RunnerSection(str, Enum):
    """Runner cross-section types."""
    FULL_ROUND = "full_round"
    ROUND_BOTTOM_TRAPEZOID = "round_bottom_trapezoid"
    TRAPEZOID = "trapezoid"
    HALF_ROUND = "half_round"


RUNNER_EFFICIENCY: Dict[RunnerSection, float] = {
    RunnerSection.FULL_ROUND: 1.000,
    RunnerSection.ROUND_BOTTOM_TRAPEZOID: 0.879,
    RunnerSection.TRAPEZOID: 0.785,
    RunnerSection.HALF_ROUND: 0.612,
}


def get_runner_efficiency(section_type: RunnerSection) -> Dict[str, Any]:
    """
    Get runner cross-section efficiency.
    
    Efficiency = (D_full_round / D_section)^4
    
    Args:
        section_type: Runner cross-section type
    
    Returns:
        Efficiency and design notes
    """
    efficiency = RUNNER_EFFICIENCY.get(section_type, 1.0)
    
    # Diameter multiplier needed for same pressure drop
    diameter_factor = (1 / efficiency) ** 0.25
    
    # Volume factor (proportional to D²)
    volume_factor = diameter_factor ** 2
    
    notes = {
        RunnerSection.FULL_ROUND: "Most efficient, requires machining both halves",
        RunnerSection.ROUND_BOTTOM_TRAPEZOID: "Best compromise - single-side machining, good efficiency",
        RunnerSection.TRAPEZOID: "Simple machining, moderate efficiency",
        RunnerSection.HALF_ROUND: "Avoid - very inefficient, large diameter required"
    }
    
    return {
        "section_type": section_type.value,
        "efficiency_percent": round(efficiency * 100, 1),
        "diameter_factor": round(diameter_factor, 3),
        "volume_factor": round(volume_factor, 2),
        "recommendation": notes.get(section_type, "")
    }


# =============================================================================
# PRESSURE DROP CALCULATIONS
# =============================================================================

def calculate_shear_rate_pipe(
    flow_rate_m3_s: float,
    radius_m: float
) -> float:
    """
    Eq 6.4: Wall shear rate in circular pipe.
    
    γ̇ = 4Q / (πR³)
    """
    return (4 * flow_rate_m3_s) / (math.pi * radius_m ** 3)


def calculate_pressure_drop_newtonian(
    viscosity_pa_s: float,
    length_m: float,
    flow_rate_m3_s: float,
    radius_m: float
) -> Dict[str, Any]:
    """
    Eq 6.3: Hagen-Poiseuille equation (Newtonian fluid).
    
    ΔP = 8μLQ / (πR⁴)
    
    Args:
        viscosity_pa_s: Apparent viscosity in Pa·s
        length_m: Runner length in m
        flow_rate_m3_s: Flow rate in m³/s
        radius_m: Runner radius in m
    
    Returns:
        Pressure drop calculation
    """
    delta_P = (8 * viscosity_pa_s * length_m * flow_rate_m3_s) / (math.pi * radius_m ** 4)
    
    # Shear rate for viscosity verification
    shear_rate = calculate_shear_rate_pipe(flow_rate_m3_s, radius_m)
    
    return {
        "pressure_drop_pa": delta_P,
        "pressure_drop_mpa": round(delta_P / 1e6, 2),
        "shear_rate_s": round(shear_rate, 0),
        "method": "Newtonian (Hagen-Poiseuille)",
        "notes": "Verify viscosity at calculated shear rate"
    }


def calculate_pressure_drop_power_law(
    k: float,  # Pa·s^n
    n: float,  # power-law index
    length_m: float,
    flow_rate_m3_s: float,
    radius_m: float
) -> Dict[str, Any]:
    """
    Eq 6.5: Power-law pressure drop (PREFERRED).
    
    ΔP = [8k(n+3)/(πn)] × [LQ^n / R^(3n+1)]
    
    Args:
        k: Consistency index in Pa·s^n
        n: Power-law index (typically 0.2-0.4)
        length_m: Runner length in m
        flow_rate_m3_s: Flow rate in m³/s
        radius_m: Runner radius in m
    
    Returns:
        Pressure drop calculation
    """
    # Power-law formula
    coefficient = (8 * k * (n + 3)) / (math.pi * n)
    geometry_term = (length_m * (flow_rate_m3_s ** n)) / (radius_m ** (3 * n + 1))
    
    delta_P = coefficient * geometry_term
    
    return {
        "pressure_drop_pa": delta_P,
        "pressure_drop_mpa": round(delta_P / 1e6, 2),
        "power_law_k": k,
        "power_law_n": n,
        "method": "Power-law (PREFERRED)",
        "notes": "Single-step calculation, no viscosity iteration needed"
    }


# =============================================================================
# RUNNER DIAMETER OPTIMIZATION
# =============================================================================

def calculate_runner_diameter_from_pressure(
    k: float,
    n: float,
    length_m: float,
    flow_rate_m3_s: float,
    max_pressure_drop_pa: float
) -> Dict[str, Any]:
    """
    Eq 6.8: Runner diameter from pressure constraint (PREFERRED).
    
    D = 2 × [(8(n+3)/(πn)) × (kLQ^n / ΔP_max)]^(1/(n+3))
    
    Args:
        k: Consistency index in Pa·s^n
        n: Power-law index
        length_m: Runner length in m
        flow_rate_m3_s: Flow rate in m³/s
        max_pressure_drop_pa: Maximum allowable pressure drop in Pa
    
    Returns:
        Optimal runner diameter
    """
    coefficient = (8 * (n + 3)) / (math.pi * n)
    flow_term = k * length_m * (flow_rate_m3_s ** n) / max_pressure_drop_pa
    
    radius = (coefficient * flow_term) ** (1 / (n + 3))
    diameter_m = 2 * radius
    diameter_mm = diameter_m * 1000
    
    # Standard sizes for steel-safe rounding
    standard_sizes_mm = [2, 3, 4, 4.5, 5, 6, 8, 10, 12]
    steel_safe_diameter = max([s for s in standard_sizes_mm if s <= diameter_mm], default=2)
    
    return {
        "optimal_diameter_mm": round(diameter_mm, 2),
        "steel_safe_diameter_mm": steel_safe_diameter,
        "max_pressure_drop_mpa": max_pressure_drop_pa / 1e6,
        "length_m": length_m,
        "flow_rate_cc_s": flow_rate_m3_s * 1e6,
        "notes": "Steel-safe: round DOWN for easy enlargement"
    }


def allocate_pressure_by_length(
    segment_lengths_m: List[float],
    max_total_pressure_drop_pa: float
) -> Dict[str, Any]:
    """
    Eq 6.9: Length-proportional pressure drop allocation.
    
    ΔP_i = ΔP_max × (L_i / ΣL_j)
    
    Args:
        segment_lengths_m: List of runner segment lengths
        max_total_pressure_drop_pa: Maximum total pressure drop
    
    Returns:
        Allocated pressure drops per segment
    """
    total_length = sum(segment_lengths_m)
    
    allocations = []
    for i, L in enumerate(segment_lengths_m):
        delta_P = max_total_pressure_drop_pa * (L / total_length)
        allocations.append({
            "segment": i + 1,
            "length_m": L,
            "length_mm": L * 1000,
            "pressure_drop_pa": delta_P,
            "pressure_drop_mpa": round(delta_P / 1e6, 2),
            "proportion": round(L / total_length, 3)
        })
    
    return {
        "total_length_m": total_length,
        "max_pressure_drop_mpa": max_total_pressure_drop_pa / 1e6,
        "allocations": allocations,
        "method": "Length-proportional (optimal)"
    }


# =============================================================================
# FEED SYSTEM VOLUME CALCULATIONS
# =============================================================================

def calculate_feed_system_volume(
    segments: List[Dict[str, float]]
) -> Dict[str, Any]:
    """
    Eq 6.6: Total feed system volume.
    
    V_total = Σ N_j × π × R_j² × L_j
    
    Args:
        segments: List of dicts with 'count', 'diameter_mm', 'length_mm'
    
    Returns:
        Total volume calculation
    """
    total_volume_mm3 = 0
    segment_details = []
    
    for i, seg in enumerate(segments):
        n = seg.get("count", 1)
        d = seg.get("diameter_mm", 5)
        L = seg.get("length_mm", 50)
        
        r = d / 2
        volume = n * math.pi * r ** 2 * L
        total_volume_mm3 += volume
        
        segment_details.append({
            "segment": i + 1,
            "count": n,
            "diameter_mm": d,
            "length_mm": L,
            "volume_mm3": round(volume, 1),
            "volume_cc": round(volume / 1000, 3)
        })
    
    return {
        "total_volume_mm3": round(total_volume_mm3, 1),
        "total_volume_cc": round(total_volume_mm3 / 1000, 2),
        "segments": segment_details
    }


def check_cold_runner_volume(
    runner_volume_cc: float,
    cavity_volume_cc: float
) -> Dict[str, Any]:
    """
    Check cold runner volume constraint.
    
    Rule: Cold runner ≤ 30% of cavity volume (regrind limit)
    
    Args:
        runner_volume_cc: Feed system volume in cc
        cavity_volume_cc: Total cavity volume in cc
    
    Returns:
        Volume ratio check
    """
    ratio = runner_volume_cc / cavity_volume_cc
    max_ratio = 0.30
    
    status = "OK" if ratio <= max_ratio else "EXCEEDS LIMIT"
    
    return {
        "runner_volume_cc": runner_volume_cc,
        "cavity_volume_cc": cavity_volume_cc,
        "volume_ratio": round(ratio, 3),
        "max_allowed_ratio": max_ratio,
        "status": status,
        "regrind_limit_percent": 30,
        "notes": "Reduce runner diameter if ratio exceeds 30%" if ratio > max_ratio else "Within regrind limit"
    }


# =============================================================================
# HOT RUNNER PERFORMANCE
# =============================================================================

def calculate_hot_runner_turnover(
    hot_runner_volume_cc: float,
    cavity_volume_cc: float
) -> Dict[str, Any]:
    """
    Eq 6.10: Hot runner turnover (number of cycles).
    
    N_turns = V_hot_runner / V_cavities
    
    Target: 1-4 cycles (optimal ≈ 1)
    
    Args:
        hot_runner_volume_cc: Hot runner manifold volume
        cavity_volume_cc: Total cavity volume per shot
    
    Returns:
        Turnover analysis
    """
    n_turns = hot_runner_volume_cc / cavity_volume_cc
    
    if n_turns < 0.5:
        status = "TOO SMALL - increase manifold volume"
    elif n_turns <= 1.0:
        status = "OPTIMAL - minimal degradation, fast color change"
    elif n_turns <= 4.0:
        status = "ACCEPTABLE - moderate residence time"
    else:
        status = "TOO LARGE - risk of degradation, slow color change"
    
    return {
        "turnover_cycles": round(n_turns, 2),
        "hot_runner_volume_cc": hot_runner_volume_cc,
        "cavity_volume_cc": cavity_volume_cc,
        "target_range": "1-4 cycles",
        "optimal": "≈1 cycle",
        "status": status
    }


def calculate_residence_time(
    turnover_cycles: float,
    cycle_time_s: float,
    max_stability_time_s: float = 900  # 15 min typical
) -> Dict[str, Any]:
    """
    Eq 6.11: Hot runner residence time.
    
    t_residence = N_turns × t_cycle
    
    Target: t_residence << 15 min (typical polymer stability limit)
    
    Args:
        turnover_cycles: Number of cycles for complete turnover
        cycle_time_s: Cycle time in seconds
        max_stability_time_s: Maximum safe residence time
    
    Returns:
        Residence time analysis
    """
    t_residence = turnover_cycles * cycle_time_s
    
    ratio = t_residence / max_stability_time_s
    
    if ratio < 0.25:
        status = "EXCELLENT - well within stability limit"
    elif ratio < 0.5:
        status = "GOOD - adequate margin"
    elif ratio < 1.0:
        status = "WARNING - approaching stability limit"
    else:
        status = "CRITICAL - exceeds stability limit, risk of degradation"
    
    return {
        "residence_time_s": round(t_residence, 1),
        "residence_time_min": round(t_residence / 60, 2),
        "cycle_time_s": cycle_time_s,
        "turnover_cycles": turnover_cycles,
        "max_stability_time_min": max_stability_time_s / 60,
        "utilization_percent": round(ratio * 100, 1),
        "status": status
    }


# =============================================================================
# COMPLETE FEED SYSTEM DESIGN
# =============================================================================

def design_feed_system(
    cavity_volume_cc: float,
    flow_length_mm: float,
    fill_time_s: float = 2.0,
    num_cavities: int = 2,
    k: float = 15000,  # Pa·s^n typical
    n: float = 0.35,   # power-law index
    max_pressure_drop_mpa: float = 50,
    feed_system_type: str = "cold_runner"
) -> Dict[str, Any]:
    """
    Complete feed system design.
    
    Args:
        cavity_volume_cc: Volume per cavity in cc
        flow_length_mm: Flow length (sprue to end) in mm
        fill_time_s: Target fill time in seconds
        num_cavities: Number of cavities
        k: Power-law consistency index
        n: Power-law index
        max_pressure_drop_mpa: Maximum allowable pressure drop
        feed_system_type: cold_runner or hot_runner
    
    Returns:
        Complete feed system specification
    """
    # Total cavity volume
    total_cavity_cc = cavity_volume_cc * num_cavities
    
    # Flow rate
    flow_rate_cc_s = total_cavity_cc / fill_time_s
    flow_rate_m3_s = flow_rate_cc_s * 1e-6
    
    # Runner length estimate (sprue + primary + secondary for 2-cavity)
    sprue_length_mm = 50
    primary_length_mm = 30
    secondary_length_mm = flow_length_mm - sprue_length_mm - primary_length_mm
    
    # Pressure allocation
    total_length = (sprue_length_mm + primary_length_mm + secondary_length_mm) / 1000
    max_pressure_drop_pa = max_pressure_drop_mpa * 1e6
    
    # Design sprue (full flow)
    sprue_design = calculate_runner_diameter_from_pressure(
        k=k, n=n,
        length_m=sprue_length_mm / 1000,
        flow_rate_m3_s=flow_rate_m3_s,
        max_pressure_drop_pa=max_pressure_drop_pa * 0.4  # 40% for sprue
    )
    
    # Design primary runner (split flow)
    primary_design = calculate_runner_diameter_from_pressure(
        k=k, n=n,
        length_m=primary_length_mm / 1000,
        flow_rate_m3_s=flow_rate_m3_s / 2,  # Split
        max_pressure_drop_pa=max_pressure_drop_pa * 0.3  # 30%
    )
    
    # Design secondary runner
    secondary_design = calculate_runner_diameter_from_pressure(
        k=k, n=n,
        length_m=secondary_length_mm / 1000,
        flow_rate_m3_s=flow_rate_m3_s / num_cavities,
        max_pressure_drop_pa=max_pressure_drop_pa * 0.3  # 30%
    )
    
    # Calculate feed system volume
    segments = [
        {"count": 1, "diameter_mm": sprue_design["steel_safe_diameter_mm"], "length_mm": sprue_length_mm},
        {"count": 2, "diameter_mm": primary_design["steel_safe_diameter_mm"], "length_mm": primary_length_mm},
        {"count": num_cavities, "diameter_mm": secondary_design["steel_safe_diameter_mm"], "length_mm": secondary_length_mm},
    ]
    volume = calculate_feed_system_volume(segments)
    
    # Volume check
    if feed_system_type == "cold_runner":
        volume_check = check_cold_runner_volume(volume["total_volume_cc"], total_cavity_cc)
    else:
        volume_check = calculate_hot_runner_turnover(volume["total_volume_cc"], total_cavity_cc)
    
    return {
        "input_parameters": {
            "cavity_volume_cc": cavity_volume_cc,
            "num_cavities": num_cavities,
            "total_cavity_cc": total_cavity_cc,
            "flow_length_mm": flow_length_mm,
            "fill_time_s": fill_time_s,
            "flow_rate_cc_s": round(flow_rate_cc_s, 1)
        },
        "runner_design": {
            "sprue": {
                "diameter_mm": sprue_design["steel_safe_diameter_mm"],
                "length_mm": sprue_length_mm,
                "pressure_allocation_percent": 40
            },
            "primary": {
                "diameter_mm": primary_design["steel_safe_diameter_mm"],
                "length_mm": primary_length_mm,
                "count": 2,
                "pressure_allocation_percent": 30
            },
            "secondary": {
                "diameter_mm": secondary_design["steel_safe_diameter_mm"],
                "length_mm": secondary_length_mm,
                "count": num_cavities,
                "pressure_allocation_percent": 30
            }
        },
        "volume_analysis": {
            "total_volume_cc": volume["total_volume_cc"],
            "segments": volume["segments"]
        },
        "volume_check": volume_check,
        "max_pressure_drop_mpa": max_pressure_drop_mpa,
        "feed_system_type": feed_system_type
    }
