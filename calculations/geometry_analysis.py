"""
Geometry analysis and injection feasibility calculations.

This module provides functions for analyzing part geometry, validating L/t ratios,
calculating injection feasibility scores, and adjusting parameters for multi-cavity molds.

Based on injection molding science research and validated against GRAFORM 2424 data.
"""

from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional, Any
import math


class LtRatioCategory(str, Enum):
    """L/t ratio categories based on flow difficulty."""
    EASY = "easy"  # L/t < 100
    STANDARD = "standard"  # 100 <= L/t <= 150
    CHALLENGING = "challenging"  # L/t > 150


class InjectionFeasibility(str, Enum):
    """Injection feasibility levels."""
    EXCELLENT = "excellent"  # score >= 0.8
    GOOD = "good"  # 0.6 <= score < 0.8
    ACCEPTABLE = "acceptable"  # 0.4 <= score < 0.6
    CHALLENGING = "challenging"  # 0.2 <= score < 0.4
    DIFFICULT = "difficult"  # score < 0.2


@dataclass
class LtRatioResult:
    """Results from L/t ratio analysis."""
    flow_length_mm: float
    wall_thickness_mm: float
    lt_ratio: float
    category: LtRatioCategory
    pressure_increase_percent: float
    temperature_increase_c: float
    recommendations: List[str]
    is_feasible: bool


@dataclass
class GeometryAnalysisResult:
    """Results from comprehensive geometry analysis."""
    lt_ratio_analysis: LtRatioResult
    wall_thickness_uniformity: float  # 0.0-1.0
    potential_weld_lines: int
    potential_sink_marks: List[str]
    flow_balance_score: float  # 0.0-1.0 for multi-gate
    feasibility_issues: List[str]
    recommendations: List[str]


@dataclass
class InjectionFeasibilityResult:
    """Results from injection feasibility scoring."""
    overall_score: float  # 0.0-1.0
    feasibility_level: InjectionFeasibility
    lt_ratio_score: float
    geometry_score: float
    gate_config_score: float
    material_score: float
    breakdown: Dict[str, Any]
    recommendations: List[str]


@dataclass
class MultiCavityAdjustment:
    """Parameter adjustments for multi-cavity molds."""
    cavity_count: int
    is_sequential: bool
    injection_pressure_increase_percent: float
    cycle_time_increase_percent: float
    filling_imbalance_risk: float  # 0.0-1.0
    sequential_gating_time_ms: Optional[float]
    recommendations: List[str]


# =============================================================================
# L/T RATIO VALIDATION
# =============================================================================

def validate_lt_ratio(
    flow_length_mm: float,
    wall_thickness_mm: float,
    material_viscosity: str = "medium"
) -> LtRatioResult:
    """
    Validate L/t ratio and calculate flow difficulty adjustments.
    
    Critical thresholds:
    - L/t < 100: Easy flow
    - L/t 100-150: Standard flow
    - L/t > 150: Challenging flow (+50% pressure, +10-20°C temperature)
    
    Args:
        flow_length_mm: Maximum flow length from gate to furthest point
        wall_thickness_mm: Nominal wall thickness
        material_viscosity: "low" (PP, PE), "medium" (ABS, PC), "high" (PA, POM)
    
    Returns:
        LtRatioResult with category, adjustments, and recommendations
    """
    # Calculate L/t ratio
    lt_ratio = flow_length_mm / wall_thickness_mm
    
    # Categorize
    if lt_ratio < 100:
        category = LtRatioCategory.EASY
        pressure_increase = 0.0
        temp_increase = 0.0
        is_feasible = True
    elif lt_ratio <= 150:
        category = LtRatioCategory.STANDARD
        # Linear interpolation: 0% at L/t=100, 25% at L/t=150
        pressure_increase = ((lt_ratio - 100) / 50) * 25
        temp_increase = ((lt_ratio - 100) / 50) * 10
        is_feasible = True
    else:
        category = LtRatioCategory.CHALLENGING
        # Base increases + additional for extreme ratios
        base_pressure = 50.0
        base_temp = 15.0
        
        # Additional increases for L/t > 200
        if lt_ratio > 200:
            extra_factor = min((lt_ratio - 200) / 100, 1.0)  # Cap at 100% extra
            pressure_increase = base_pressure + (base_pressure * extra_factor)
            temp_increase = base_temp + (base_temp * extra_factor)
        else:
            pressure_increase = base_pressure
            temp_increase = base_temp
        
        is_feasible = lt_ratio <= 250  # Feasible up to L/t=250
    
    # Material viscosity adjustments
    viscosity_factors = {
        "low": 0.8,  # PP, PE - easier to fill
        "medium": 1.0,  # ABS, PC - standard
        "high": 1.3  # PA, POM - harder to fill
    }
    viscosity_factor = viscosity_factors.get(material_viscosity, 1.0)
    pressure_increase *= viscosity_factor
    temp_increase *= viscosity_factor
    
    # Generate recommendations
    recommendations = []
    
    if category == LtRatioCategory.EASY:
        recommendations.append("L/t ratio is excellent - part should fill easily")
        recommendations.append("Standard processing conditions should work well")
    
    elif category == LtRatioCategory.STANDARD:
        recommendations.append(f"L/t ratio is acceptable - increase injection pressure by {pressure_increase:.0f}%")
        recommendations.append(f"Increase melt temperature by {temp_increase:.0f}°C for better flow")
        if lt_ratio > 130:
            recommendations.append("Consider adding venting at flow length extremes")
    
    else:  # CHALLENGING
        recommendations.append(f"⚠️ High L/t ratio - increase injection pressure by {pressure_increase:.0f}%")
        recommendations.append(f"⚠️ Increase melt temperature by {temp_increase:.0f}°C")
        recommendations.append("⚠️ Use high injection speed to prevent premature freezing")
        recommendations.append("Consider adding gate closer to thin sections")
        
        if lt_ratio > 200:
            recommendations.append("🚨 CRITICAL: L/t ratio exceeds 200 - short shots likely")
            recommendations.append("🚨 Strongly recommend redesign or additional gates")
        
        if not is_feasible:
            recommendations.append("🚨 L/t ratio exceeds 250 - part likely not manufacturable")
            recommendations.append("🚨 Redesign required or use hot runner multi-gate")
    
    # Material-specific recommendations
    if material_viscosity == "high" and lt_ratio > 120:
        recommendations.append("High-viscosity material - consider hot runner system")
    
    return LtRatioResult(
        flow_length_mm=flow_length_mm,
        wall_thickness_mm=wall_thickness_mm,
        lt_ratio=lt_ratio,
        category=category,
        pressure_increase_percent=pressure_increase,
        temperature_increase_c=temp_increase,
        recommendations=recommendations,
        is_feasible=is_feasible
    )


# =============================================================================
# GEOMETRY ANALYSIS
# =============================================================================

def analyze_part_geometry(
    flow_length_mm: float,
    wall_thickness_nominal_mm: float,
    wall_thickness_min_mm: Optional[float] = None,
    wall_thickness_max_mm: Optional[float] = None,
    gate_count: int = 1,
    gate_locations: Optional[Dict[str, Any]] = None,
    material_family: str = "PP",
    projected_area_cm2: Optional[float] = None
) -> GeometryAnalysisResult:
    """
    Comprehensive part geometry analysis for injection molding feasibility.
    
    Analyzes:
    - L/t ratio and flow difficulty
    - Wall thickness uniformity
    - Potential weld lines (multi-gate)
    - Potential sink marks (thick sections)
    - Flow balance (multi-gate)
    
    Args:
        flow_length_mm: Maximum flow length
        wall_thickness_nominal_mm: Nominal wall thickness
        wall_thickness_min_mm: Minimum wall thickness (optional)
        wall_thickness_max_mm: Maximum wall thickness (optional)
        gate_count: Number of gates
        gate_locations: Gate configuration dict
        material_family: Material family for viscosity
        projected_area_cm2: Projected area for pressure calculations
    
    Returns:
        GeometryAnalysisResult with comprehensive analysis
    """
    # Material viscosity mapping
    viscosity_map = {
        "PP": "low", "PE": "low", "PE_HD": "low", "PE_LD": "low",
        "ABS": "medium", "PC": "medium", "PC_ABS": "medium", "PMMA": "medium",
        "PA6": "high", "PA66": "high", "PA6_GF30": "high", "PA66_GF30": "high",
        "POM": "high", "PBT": "high", "PEEK": "high", "PEI": "high"
    }
    material_viscosity = viscosity_map.get(material_family, "medium")
    
    # L/t ratio analysis
    lt_ratio_analysis = validate_lt_ratio(
        flow_length_mm=flow_length_mm,
        wall_thickness_mm=wall_thickness_nominal_mm,
        material_viscosity=material_viscosity
    )
    
    # Wall thickness uniformity
    if wall_thickness_min_mm and wall_thickness_max_mm:
        thickness_range = wall_thickness_max_mm - wall_thickness_min_mm
        uniformity = 1.0 - min(thickness_range / wall_thickness_nominal_mm, 1.0)
    else:
        uniformity = 1.0  # Assume uniform if no data
    
    # Potential weld lines (multi-gate analysis)
    potential_weld_lines = 0
    if gate_count > 1:
        # Estimate weld lines: typically (gate_count - 1) to gate_count depending on layout
        potential_weld_lines = gate_count - 1
        
        # Check gate layout if provided
        if gate_locations and "gates" in gate_locations:
            gates = gate_locations["gates"]
            if len(gates) >= 2:
                # Simple distance-based estimate
                # Weld lines form where flow fronts meet
                potential_weld_lines = max(1, gate_count - 1)
    
    # Potential sink marks (thick section analysis)
    potential_sink_marks = []
    if wall_thickness_max_mm:
        if wall_thickness_max_mm > 4.0:
            potential_sink_marks.append("thick_sections_>4mm")
        if thickness_range > 2.0:
            potential_sink_marks.append("high_thickness_variation")
        if wall_thickness_max_mm / wall_thickness_nominal_mm > 1.5:
            potential_sink_marks.append("thickness_ratio_>1.5")
    
    # Flow balance score (multi-gate)
    flow_balance_score = 1.0
    if gate_count > 1 and gate_locations and "gates" in gate_locations:
        gates = gate_locations["gates"]
        
        # Check gate diameter consistency
        diameters = [g.get("diameter_mm", 0) for g in gates]
        if diameters and max(diameters) > 0:
            diameter_variance = (max(diameters) - min(diameters)) / max(diameters)
            flow_balance_score = max(0.0, 1.0 - diameter_variance)
        
        # Check gate distribution (simplified - would need actual part geometry)
        # For now, assume good balance if diameters are consistent
    
    # Feasibility issues
    feasibility_issues = []
    recommendations = []
    
    if not lt_ratio_analysis.is_feasible:
        feasibility_issues.append("L/t ratio exceeds feasible limits")
    
    if uniformity < 0.7:
        feasibility_issues.append("Poor wall thickness uniformity - high sink mark risk")
        recommendations.append("⚠️ Redesign to improve wall thickness uniformity (target >0.8)")
    
    if potential_weld_lines > 0:
        if potential_weld_lines > 3:
            feasibility_issues.append("Multiple weld lines - structural weakness risk")
            recommendations.append(f"⚠️ {potential_weld_lines} potential weld lines - verify part strength")
        else:
            recommendations.append(f"ℹ️ {potential_weld_lines} potential weld lines - normal for {gate_count}-gate")
    
    if potential_sink_marks:
        if "thick_sections_>4mm" in potential_sink_marks:
            recommendations.append("⚠️ Thick sections >4mm - use gas assist or reduce thickness")
        if "high_thickness_variation" in potential_sink_marks:
            recommendations.append("⚠️ High thickness variation - sink marks likely")
    
    if flow_balance_score < 0.8:
        feasibility_issues.append("Poor flow balance between gates")
        recommendations.append("⚠️ Adjust gate diameters for balanced filling")
    
    # Add L/t recommendations
    recommendations.extend(lt_ratio_analysis.recommendations)
    
    # Overall assessment
    if not feasibility_issues:
        recommendations.insert(0, "✅ Geometry analysis looks good - no critical issues")
    
    return GeometryAnalysisResult(
        lt_ratio_analysis=lt_ratio_analysis,
        wall_thickness_uniformity=uniformity,
        potential_weld_lines=potential_weld_lines,
        potential_sink_marks=potential_sink_marks,
        flow_balance_score=flow_balance_score,
        feasibility_issues=feasibility_issues,
        recommendations=recommendations
    )


# =============================================================================
# INJECTION FEASIBILITY SCORING
# =============================================================================

def calculate_injection_feasibility(
    geometry_analysis: GeometryAnalysisResult,
    material_family: str = "PP",
    gate_count: int = 1,
    runner_type: str = "cold",
    machine_tonnage: Optional[int] = None,
    projected_area_cm2: Optional[float] = None
) -> InjectionFeasibilityResult:
    """
    Calculate overall injection feasibility score (0.0-1.0).
    
    Scoring factors:
    - L/t ratio score (35%): Based on flow difficulty
    - Geometry score (30%): Wall uniformity, sink mark risk
    - Gate configuration score (20%): Gate count, type, balance
    - Material score (15%): Material processability
    
    Args:
        geometry_analysis: Results from analyze_part_geometry()
        material_family: Material family
        gate_count: Number of gates
        runner_type: "hot" or "cold"
        machine_tonnage: Available machine tonnage
        projected_area_cm2: Projected area for clamping force check
    
    Returns:
        InjectionFeasibilityResult with overall score and breakdown
    """
    # L/t ratio score (35% weight)
    lt = geometry_analysis.lt_ratio_analysis.lt_ratio
    if lt < 100:
        lt_score = 1.0
    elif lt <= 150:
        lt_score = 1.0 - ((lt - 100) / 50) * 0.3  # 1.0 → 0.7
    elif lt <= 200:
        lt_score = 0.7 - ((lt - 150) / 50) * 0.4  # 0.7 → 0.3
    elif lt <= 250:
        lt_score = 0.3 - ((lt - 200) / 50) * 0.3  # 0.3 → 0.0
    else:
        lt_score = 0.0
    
    # Geometry score (30% weight)
    uniformity = geometry_analysis.wall_thickness_uniformity
    sink_mark_penalty = len(geometry_analysis.potential_sink_marks) * 0.1
    geometry_score = max(0.0, uniformity - sink_mark_penalty)
    
    # Gate configuration score (20% weight)
    gate_score = 1.0
    
    # Hot runner bonus
    if runner_type == "hot":
        gate_score = min(1.0, gate_score + 0.2)
    
    # Flow balance for multi-gate
    if gate_count > 1:
        gate_score = geometry_analysis.flow_balance_score
    
    # Penalty for too many gates without hot runner
    if gate_count > 4 and runner_type != "hot":
        gate_score *= 0.8
    
    # Material score (15% weight)
    # Easy materials: PP, PE (1.0)
    # Medium materials: ABS, PC (0.9)
    # Difficult materials: PA, PEEK (0.7)
    material_scores = {
        "PP": 1.0, "PE": 1.0, "PE_HD": 1.0, "PE_LD": 1.0,
        "ABS": 0.9, "PC": 0.9, "PC_ABS": 0.9, "PMMA": 0.9,
        "PA6": 0.7, "PA66": 0.7, "PA6_GF30": 0.65, "PA66_GF30": 0.65,
        "POM": 0.7, "PBT": 0.75, "PEEK": 0.5, "PEI": 0.5
    }
    material_score = material_scores.get(material_family, 0.8)
    
    # Machine capability check (bonus/penalty)
    machine_capability_score = 1.0
    if machine_tonnage and projected_area_cm2:
        # Rough clamping force estimate (will be refined by clamping_calculations)
        material_pressures = {
            "PP": 200, "PE": 200, "ABS": 350, "PC": 500,
            "PA6": 450, "PA66": 500, "PA66_GF30": 550, "PEEK": 700
        }
        estimated_pressure = material_pressures.get(material_family, 350)
        required_tonnage = (projected_area_cm2 * estimated_pressure * 1.1) / 1000
        
        if required_tonnage <= machine_tonnage * 0.7:
            machine_capability_score = 1.0  # Good margin
        elif required_tonnage <= machine_tonnage:
            machine_capability_score = 0.9  # Adequate
        else:
            machine_capability_score = 0.5  # Undersized
    
    # Overall score
    overall_score = (
        lt_score * 0.35 +
        geometry_score * 0.30 +
        gate_score * 0.20 +
        material_score * 0.15
    ) * machine_capability_score
    
    overall_score = max(0.0, min(1.0, overall_score))
    
    # Feasibility level
    if overall_score >= 0.8:
        level = InjectionFeasibility.EXCELLENT
    elif overall_score >= 0.6:
        level = InjectionFeasibility.GOOD
    elif overall_score >= 0.4:
        level = InjectionFeasibility.ACCEPTABLE
    elif overall_score >= 0.2:
        level = InjectionFeasibility.CHALLENGING
    else:
        level = InjectionFeasibility.DIFFICULT
    
    # Recommendations
    recommendations = []
    
    if level == InjectionFeasibility.EXCELLENT:
        recommendations.append("✅ Excellent injection feasibility - no concerns")
    elif level == InjectionFeasibility.GOOD:
        recommendations.append("✅ Good injection feasibility - minor optimization possible")
    elif level == InjectionFeasibility.ACCEPTABLE:
        recommendations.append("⚠️ Acceptable feasibility - some process challenges expected")
    elif level == InjectionFeasibility.CHALLENGING:
        recommendations.append("⚠️ Challenging feasibility - significant process optimization needed")
    else:
        recommendations.append("🚨 Difficult feasibility - redesign strongly recommended")
    
    # Specific recommendations based on scores
    if lt_score < 0.5:
        recommendations.append("🚨 L/t ratio is primary concern - add gates or reduce flow length")
    
    if geometry_score < 0.6:
        recommendations.append("⚠️ Geometry issues - improve wall thickness uniformity")
    
    if gate_score < 0.7:
        recommendations.append("⚠️ Gate configuration suboptimal - balance gate sizes")
    
    if material_score < 0.7:
        recommendations.append("ℹ️ Material is challenging to process - use hot runner if possible")
    
    if machine_capability_score < 0.9:
        recommendations.append("⚠️ Machine may be undersized - verify clamping force")
    
    # Add geometry-specific recommendations
    recommendations.extend(geometry_analysis.recommendations)
    
    breakdown = {
        "lt_ratio_score": round(lt_score, 3),
        "lt_ratio_weight": 0.35,
        "geometry_score": round(geometry_score, 3),
        "geometry_weight": 0.30,
        "gate_score": round(gate_score, 3),
        "gate_weight": 0.20,
        "material_score": round(material_score, 3),
        "material_weight": 0.15,
        "machine_capability_score": round(machine_capability_score, 3),
        "lt_ratio": geometry_analysis.lt_ratio_analysis.lt_ratio,
        "wall_uniformity": geometry_analysis.wall_thickness_uniformity,
        "flow_balance": geometry_analysis.flow_balance_score
    }
    
    return InjectionFeasibilityResult(
        overall_score=overall_score,
        feasibility_level=level,
        lt_ratio_score=lt_score,
        geometry_score=geometry_score,
        gate_config_score=gate_score,
        material_score=material_score,
        breakdown=breakdown,
        recommendations=recommendations
    )


# =============================================================================
# MULTI-CAVITY ADJUSTMENTS
# =============================================================================

def adjust_for_multicavity(
    cavity_count: int,
    is_sequential: bool = False,
    base_injection_pressure_bar: float = 1000,
    base_cycle_time_s: float = 30,
    gate_locations: Optional[Dict[str, Any]] = None,
    runner_type: str = "cold"
) -> MultiCavityAdjustment:
    """
    Calculate parameter adjustments for multi-cavity molds.
    
    Multi-cavity considerations:
    - Increased injection pressure (10-20% for 2-4 cavities, 20-30% for 8+ cavities)
    - Increased cycle time (filling imbalance, longer cooling)
    - Sequential gating timing calculations
    - Filling imbalance risk assessment
    
    Args:
        cavity_count: Number of cavities
        is_sequential: Sequential valve gating enabled
        base_injection_pressure_bar: Base injection pressure
        base_cycle_time_s: Base cycle time
        gate_locations: Gate configuration for balance analysis
        runner_type: "hot" or "cold"
    
    Returns:
        MultiCavityAdjustment with parameter changes and recommendations
    """
    recommendations = []
    
    # Pressure increase based on cavity count
    if cavity_count <= 2:
        pressure_increase = 10.0
    elif cavity_count <= 4:
        pressure_increase = 15.0
    elif cavity_count <= 8:
        pressure_increase = 25.0
    else:
        pressure_increase = 30.0
    
    # Hot runner reduces pressure increase
    if runner_type == "hot":
        pressure_increase *= 0.7
        recommendations.append("✅ Hot runner reduces multi-cavity pressure increase")
    
    # Cycle time increase
    # Base increase for multi-cavity (cooling time longer due to heat from adjacent cavities)
    if cavity_count <= 2:
        cycle_time_increase = 5.0
    elif cavity_count <= 4:
        cycle_time_increase = 10.0
    elif cavity_count <= 8:
        cycle_time_increase = 15.0
    else:
        cycle_time_increase = 20.0
    
    # Sequential gating timing
    sequential_gating_time_ms = None
    if is_sequential:
        # Typical delay: 0.1-0.3 seconds per cavity
        sequential_gating_time_ms = cavity_count * 200  # 200ms per cavity
        recommendations.append(f"ℹ️ Sequential gating: {sequential_gating_time_ms}ms total delay")
        # Sequential gating increases cycle time
        cycle_time_increase += (sequential_gating_time_ms / 1000) / base_cycle_time_s * 100
    
    # Filling imbalance risk
    filling_imbalance_risk = 0.0
    
    if gate_locations and "gates" in gate_locations:
        gates = gate_locations["gates"]
        
        # Check gate diameter consistency
        diameters = [g.get("diameter_mm", 0) for g in gates if g.get("diameter_mm")]
        if len(diameters) >= 2:
            diameter_variance = (max(diameters) - min(diameters)) / max(diameters)
            filling_imbalance_risk = diameter_variance
            
            if diameter_variance > 0.2:
                recommendations.append("🚨 High gate diameter variation - filling imbalance likely")
            elif diameter_variance > 0.1:
                recommendations.append("⚠️ Moderate gate diameter variation - monitor filling")
        
        # Check for runner length balance (simplified - would need full runner geometry)
        # For now, assume natural balance layout if hot runner
        if runner_type == "hot":
            filling_imbalance_risk *= 0.5
            recommendations.append("✅ Hot runner improves cavity-to-cavity balance")
    else:
        # No gate data - assume moderate risk
        filling_imbalance_risk = 0.3
        recommendations.append("⚠️ No gate data - verify cavity balance during setup")
    
    # Cavity count specific recommendations
    if cavity_count == 1:
        recommendations.insert(0, "ℹ️ Single cavity - no multi-cavity adjustments needed")
    elif cavity_count <= 4:
        recommendations.insert(0, f"✅ {cavity_count} cavities - standard multi-cavity setup")
        recommendations.append(f"Increase injection pressure by {pressure_increase:.0f}%")
    elif cavity_count <= 8:
        recommendations.insert(0, f"⚠️ {cavity_count} cavities - careful balancing required")
        recommendations.append(f"Increase injection pressure by {pressure_increase:.0f}%")
        recommendations.append("Use hot runner for better balance if not already present")
    else:
        recommendations.insert(0, f"🚨 {cavity_count} cavities - high complexity mold")
        recommendations.append(f"Increase injection pressure by {pressure_increase:.0f}%")
        recommendations.append("🚨 Hot runner with flow balancing essential")
        recommendations.append("Consider sequential valve gating for better control")
    
    # Sequential gating specific recommendations
    if is_sequential:
        recommendations.append("✅ Sequential gating improves filling control")
        recommendations.append("Monitor gate-to-gate timing during setup")
    elif cavity_count > 4 and filling_imbalance_risk > 0.3:
        recommendations.append("💡 Consider sequential valve gating for better balance")
    
    return MultiCavityAdjustment(
        cavity_count=cavity_count,
        is_sequential=is_sequential,
        injection_pressure_increase_percent=pressure_increase,
        cycle_time_increase_percent=cycle_time_increase,
        filling_imbalance_risk=filling_imbalance_risk,
        sequential_gating_time_ms=sequential_gating_time_ms,
        recommendations=recommendations
    )


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def format_geometry_analysis_for_db(analysis: GeometryAnalysisResult) -> Dict[str, Any]:
    """
    Format GeometryAnalysisResult for database storage (JSONB).
    
    Args:
        analysis: GeometryAnalysisResult from analyze_part_geometry()
    
    Returns:
        Dictionary suitable for molds.geometry_analysis_result JSONB field
    """
    return {
        "lt_ratio": analysis.lt_ratio_analysis.lt_ratio,
        "lt_category": analysis.lt_ratio_analysis.category.value,
        "lt_pressure_increase_percent": analysis.lt_ratio_analysis.pressure_increase_percent,
        "lt_temperature_increase_c": analysis.lt_ratio_analysis.temperature_increase_c,
        "wall_thickness_uniformity": analysis.wall_thickness_uniformity,
        "potential_weld_lines": analysis.potential_weld_lines,
        "potential_sink_marks": analysis.potential_sink_marks,
        "flow_balance_score": analysis.flow_balance_score,
        "feasibility_issues": analysis.feasibility_issues,
        "recommendations": analysis.recommendations
    }


def estimate_material_viscosity(material_family: str) -> str:
    """
    Estimate material viscosity category from material family.
    
    Args:
        material_family: Material family code (PP, ABS, PA66, etc.)
    
    Returns:
        "low", "medium", or "high"
    """
    viscosity_map = {
        "PP": "low", "PE": "low", "PE_HD": "low", "PE_LD": "low",
        "ABS": "medium", "PC": "medium", "PC_ABS": "medium", "PMMA": "medium",
        "PA6": "high", "PA66": "high", "PA6_GF30": "high", "PA66_GF30": "high",
        "POM": "high", "PBT": "high", "PEEK": "high", "PEI": "high"
    }
    return viscosity_map.get(material_family, "medium")
