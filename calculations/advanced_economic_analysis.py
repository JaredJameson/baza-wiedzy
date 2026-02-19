"""
Advanced Economic and Engineering Analysis Calculations

Based on PLASTWISE calculator_migration formulas.
Implements:
- Optimal cavity count optimization (1-32 cavities)
- ROI analysis with NPV/IRR
- Lateral forces for slides/lifters
- Compression molding calculations
"""

import math
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime


# ============================================================================
# DATA MODELS
# ============================================================================

@dataclass
class OptimalCavitiesResult:
    """Result from optimal cavity analysis."""
    optimal_cavities: int
    cost_per_part: float
    total_annual_cost: float
    machine_hours_required: float
    capacity_utilization: float

    # Analysis table
    analysis_table: List[Dict[str, Any]] = field(default_factory=list)

    # Recommendations
    recommendations: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

    # Artifact
    artifact_markdown: str = ""


@dataclass
class ROIAnalysisResult:
    """Result from ROI/NPV/IRR analysis."""
    simple_roi_percentage: float
    payback_period_years: float
    npv: float
    irr_percentage: float
    annual_profit: float
    total_profit: float
    profit_margin_percentage: float

    # Cash flow projections
    cash_flow_projections: List[Dict[str, float]] = field(default_factory=list)

    # Recommendations
    recommendations: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

    # Artifact
    artifact_markdown: str = ""


@dataclass
class LateralForcesResult:
    """Result from lateral forces calculation."""
    lateral_force_kN: float
    friction_force_kN: float
    total_lateral_force_kN: float
    normal_force_kN: float
    required_locking_force_kN: float

    # Hydraulic sizing
    recommended_cylinder_diameter_mm: float
    hydraulic_pressure_bar: float

    # Safety
    safety_factor: float

    # Recommendations
    recommendations: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

    # Artifact
    artifact_markdown: str = ""


@dataclass
class CompressionMoldingResult:
    """Result from compression molding calculation."""
    compression_force_kN: float
    press_tonnage: float
    pressure_MPa: float
    force_per_cm2: float

    # Cycle time estimation
    estimated_cycle_time_s: float
    cure_time_s: float

    # Recommendations
    recommendations: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

    # Artifact
    artifact_markdown: str = ""


# ============================================================================
# OPTIMAL CAVITIES CALCULATION
# ============================================================================

def calculate_optimal_cavities(
    production_volume: int,
    machine_rate: float,
    cavity_cost: float,
    cycle_time_base: float,
    working_hours_per_year: int = 6000,
    max_cavities: int = 32,
    cycle_time_increase_pct: float = 5.0
) -> OptimalCavitiesResult:
    """
    Calculate optimal number of cavities for economic production.

    Tests cavity counts from 1 to max_cavities and finds minimum cost/part.

    Formula:
        Cost/Part = (Machine_Cost/Hour / Parts/Hour) + (Cavity_Investment / Total_Production)
        Cycle_Time(n) = Base_Time × (1 + increase% × n / 100)
        Parts/Hour = 3600 / Cycle_Time × Cavities

    Args:
        production_volume: Annual production volume (parts/year)
        machine_rate: Machine hour rate ($/hour)
        cavity_cost: Cost per additional cavity ($)
        cycle_time_base: Base cycle time for 1 cavity (seconds)
        working_hours_per_year: Available machine hours/year (default: 6000)
        max_cavities: Maximum cavities to test (default: 32)
        cycle_time_increase_pct: % increase in cycle time per cavity (default: 5%)

    Returns:
        OptimalCavitiesResult with optimal configuration and analysis
    """

    analysis_table = []
    min_cost = float('inf')
    optimal_n = 1

    for n_cavities in range(1, max_cavities + 1):
        # Cycle time increases with more cavities (filling time, balance)
        cycle_time_factor = 1 + (cycle_time_increase_pct * (n_cavities - 1) / 100)
        cycle_time = cycle_time_base * cycle_time_factor

        # Production rate
        parts_per_hour = (3600 / cycle_time) * n_cavities
        parts_per_year = parts_per_hour * working_hours_per_year

        # Costs
        machine_hours_needed = production_volume / parts_per_hour
        machine_cost_total = machine_hours_needed * machine_rate
        cavity_investment_total = cavity_cost * n_cavities

        # Cost per part
        machine_cost_per_part = machine_cost_total / production_volume
        cavity_cost_per_part = cavity_investment_total / production_volume
        total_cost_per_part = machine_cost_per_part + cavity_cost_per_part

        # Capacity utilization
        capacity_utilization_pct = (production_volume / parts_per_year) * 100 if parts_per_year > production_volume else 100.0

        # Store analysis
        analysis_table.append({
            "cavities": n_cavities,
            "cycle_time_s": round(cycle_time, 1),
            "parts_per_hour": int(parts_per_hour),
            "machine_cost_per_part": round(machine_cost_per_part, 4),
            "cavity_investment_per_part": round(cavity_cost_per_part, 4),
            "total_cost_per_part": round(total_cost_per_part, 4),
            "capacity_utilization_pct": round(capacity_utilization_pct, 1),
            "machine_hours_needed": round(machine_hours_needed, 1),
            "cavity_investment": cavity_investment_total
        })

        # Track minimum
        if total_cost_per_part < min_cost:
            min_cost = total_cost_per_part
            optimal_n = n_cavities

    # Get optimal row
    optimal_row = next(r for r in analysis_table if r["cavities"] == optimal_n)

    # Generate recommendations
    recommendations = []
    warnings = []

    recommendations.append(
        f"**{optimal_n} cavities** is optimal with cost/part of ${optimal_row['total_cost_per_part']:.4f}"
    )

    # Payback analysis
    if optimal_n > 1:
        single_cavity_cost = analysis_table[0]["total_cost_per_part"]
        savings_per_part = single_cavity_cost - optimal_row["total_cost_per_part"]
        payback_parts = optimal_row["cavity_investment"] / savings_per_part
        payback_years = payback_parts / production_volume
        recommendations.append(
            f"Payback period: {payback_years:.1f} years ({int(payback_parts):,} parts)"
        )

    # Capacity warning
    if optimal_row["capacity_utilization_pct"] > 90:
        warnings.append(
            f"High capacity utilization ({optimal_row['capacity_utilization_pct']:.0f}%) - consider buffer capacity"
        )

    # Machine size warning
    projected_area_estimate = 100 * optimal_n  # Rough estimate
    clamping_force_tons = projected_area_estimate * 4 / 100  # 400 kg/cm² = 4 tons/cm²
    if clamping_force_tons > 500:
        warnings.append(
            f"Estimated clamping force ~{int(clamping_force_tons)} tons - verify machine availability"
        )

    # Investment warning
    if optimal_row["cavity_investment"] > 100000:
        warnings.append(
            f"High mold investment (${optimal_row['cavity_investment']:,}) - consider financial risk"
        )

    # Generate artifact markdown
    artifact_md = _generate_optimal_cavities_artifact(
        production_volume=production_volume,
        machine_rate=machine_rate,
        cavity_cost=cavity_cost,
        cycle_time_base=cycle_time_base,
        analysis_table=analysis_table,
        optimal_n=optimal_n,
        recommendations=recommendations,
        warnings=warnings
    )

    return OptimalCavitiesResult(
        optimal_cavities=optimal_n,
        cost_per_part=optimal_row["total_cost_per_part"],
        total_annual_cost=optimal_row["total_cost_per_part"] * production_volume,
        machine_hours_required=optimal_row["machine_hours_needed"],
        capacity_utilization=optimal_row["capacity_utilization_pct"],
        analysis_table=analysis_table,
        recommendations=recommendations,
        warnings=warnings,
        artifact_markdown=artifact_md
    )


def _generate_optimal_cavities_artifact(
    production_volume: int,
    machine_rate: float,
    cavity_cost: float,
    cycle_time_base: float,
    analysis_table: List[Dict],
    optimal_n: int,
    recommendations: List[str],
    warnings: List[str]
) -> str:
    """Generate markdown artifact for optimal cavities analysis."""

    md = f"""## Optimal Cavity Analysis

### Input Parameters
- Production Volume: **{production_volume:,} parts/year**
- Machine Rate: **${machine_rate:.2f}/hour**
- Cavity Cost: **${cavity_cost:,}/cavity**
- Base Cycle Time: **{cycle_time_base:.1f} seconds**

### Analysis Results

| Cavities | Cycle Time | Parts/Hour | Machine $/part | Cavity $/part | **Total $/part** | Utilization |
|----------|------------|------------|----------------|---------------|------------------|-------------|
"""

    # Add top 8 rows centered around optimal
    start_idx = max(0, optimal_n - 4)
    end_idx = min(len(analysis_table), optimal_n + 4)

    for row in analysis_table[start_idx:end_idx]:
        is_optimal = row["cavities"] == optimal_n
        prefix = "**" if is_optimal else ""
        suffix = " ⭐**" if is_optimal else ""

        md += f"| {prefix}{row['cavities']}{suffix}"
        md += f" | {prefix}{row['cycle_time_s']:.0f}s{suffix}"
        md += f" | {prefix}{row['parts_per_hour']:,}{suffix}"
        md += f" | {prefix}${row['machine_cost_per_part']:.4f}{suffix}"
        md += f" | {prefix}${row['cavity_investment_per_part']:.4f}{suffix}"
        md += f" | {prefix}${row['total_cost_per_part']:.4f}{suffix}"
        md += f" | {prefix}{row['capacity_utilization_pct']:.0f}%{suffix} |\\n"

    md += "\\n### ⭐ Recommendations\\n\\n"
    for rec in recommendations:
        md += f"- {rec}\\n"

    if warnings:
        md += "\\n### ⚠️ Warnings\\n\\n"
        for warn in warnings:
            md += f"- {warn}\\n"

    md += """
### Formula Used

```
Cost/Part = (Machine_Rate / Parts_Per_Hour) + (Cavity_Cost × N / Production_Volume)
Cycle_Time(N) = Base_Time × (1 + 0.05 × (N-1))  # 5% increase per cavity
Parts/Hour = 3600 / Cycle_Time × N
```
"""

    return md


# ============================================================================
# ROI / NPV / IRR ANALYSIS
# ============================================================================

def calculate_roi_analysis(
    initial_investment: float,
    annual_revenue: float,
    annual_costs: float,
    project_lifetime_years: int,
    discount_rate: float = 0.10
) -> ROIAnalysisResult:
    """
    Calculate Return on Investment with NPV and IRR.

    Formulas:
        Simple ROI = ((Total_Profit - Investment) / Investment) × 100
        NPV = Σ(Cash_Flow_t / (1 + r)^t) - Initial_Investment
        IRR = Rate where NPV = 0 (solved iteratively)
        Payback = Years until cumulative cash flow > 0

    Args:
        initial_investment: Initial capital investment ($)
        annual_revenue: Expected annual revenue ($)
        annual_costs: Annual operating costs ($)
        project_lifetime_years: Project lifetime (years)
        discount_rate: Discount rate for NPV (default: 10%)

    Returns:
        ROIAnalysisResult with financial metrics
    """

    # Annual profit
    annual_profit = annual_revenue - annual_costs

    # Simple ROI
    total_profit = annual_profit * project_lifetime_years
    simple_roi_pct = ((total_profit - initial_investment) / initial_investment) * 100 if initial_investment > 0 else 0

    # Profit margin
    profit_margin_pct = (annual_profit / annual_revenue) * 100 if annual_revenue > 0 else 0

    # NPV calculation
    npv = -initial_investment
    for year in range(1, project_lifetime_years + 1):
        discounted_cash_flow = annual_profit / math.pow(1 + discount_rate, year)
        npv += discounted_cash_flow

    # IRR calculation (Newton-Raphson method)
    irr_pct = _calculate_irr(initial_investment, annual_profit, project_lifetime_years)

    # Payback period
    payback_years = initial_investment / annual_profit if annual_profit > 0 else float('inf')

    # Cash flow projections
    cash_flow_projections = []
    cumulative_cash_flow = -initial_investment

    for year in range(project_lifetime_years + 1):
        if year == 0:
            cash_flow_projections.append({
                "year": 0,
                "cash_flow": -initial_investment,
                "cumulative": cumulative_cash_flow,
                "discounted_value": -initial_investment
            })
        else:
            discounted = annual_profit / math.pow(1 + discount_rate, year)
            cumulative_cash_flow += annual_profit
            cash_flow_projections.append({
                "year": year,
                "cash_flow": annual_profit,
                "cumulative": cumulative_cash_flow,
                "discounted_value": discounted
            })

    # Recommendations
    recommendations = []
    warnings = []

    if simple_roi_pct > 100:
        recommendations.append(f"Excellent ROI ({simple_roi_pct:.0f}%) - strong investment")
    elif simple_roi_pct > 50:
        recommendations.append(f"Good ROI ({simple_roi_pct:.0f}%) - acceptable investment")
    elif simple_roi_pct > 0:
        warnings.append(f"Low ROI ({simple_roi_pct:.0f}%) - marginal investment")
    else:
        warnings.append(f"Negative ROI ({simple_roi_pct:.0f}%) - investment will lose money")

    if npv > 0:
        recommendations.append(f"Positive NPV (${npv:,.0f}) - creates value")
    else:
        warnings.append(f"Negative NPV (${npv:,.0f}) - destroys value")

    if payback_years < 2:
        recommendations.append(f"Fast payback ({payback_years:.1f} years)")
    elif payback_years > 5:
        warnings.append(f"Long payback period ({payback_years:.1f} years)")

    if irr_pct > discount_rate * 100:
        recommendations.append(f"IRR ({irr_pct:.1f}%) exceeds hurdle rate ({discount_rate*100:.0f}%)")
    else:
        warnings.append(f"IRR ({irr_pct:.1f}%) below hurdle rate ({discount_rate*100:.0f}%)")

    # Generate artifact
    artifact_md = _generate_roi_artifact(
        initial_investment=initial_investment,
        annual_revenue=annual_revenue,
        annual_costs=annual_costs,
        annual_profit=annual_profit,
        project_lifetime_years=project_lifetime_years,
        discount_rate=discount_rate,
        simple_roi_pct=simple_roi_pct,
        npv=npv,
        irr_pct=irr_pct,
        payback_years=payback_years,
        profit_margin_pct=profit_margin_pct,
        cash_flow_projections=cash_flow_projections,
        recommendations=recommendations,
        warnings=warnings
    )

    return ROIAnalysisResult(
        simple_roi_percentage=simple_roi_pct,
        payback_period_years=payback_years,
        npv=npv,
        irr_percentage=irr_pct,
        annual_profit=annual_profit,
        total_profit=total_profit,
        profit_margin_percentage=profit_margin_pct,
        cash_flow_projections=cash_flow_projections,
        recommendations=recommendations,
        warnings=warnings,
        artifact_markdown=artifact_md
    )


def _calculate_irr(investment: float, annual_cash_flow: float, years: int, max_iterations: int = 100) -> float:
    """Calculate Internal Rate of Return using Newton-Raphson method."""

    # Initial guess: 10%
    rate = 0.10
    tolerance = 0.0001

    for _ in range(max_iterations):
        # NPV at current rate
        npv = -investment
        npv_derivative = 0

        for year in range(1, years + 1):
            npv += annual_cash_flow / math.pow(1 + rate, year)
            npv_derivative -= year * annual_cash_flow / math.pow(1 + rate, year + 1)

        # Newton-Raphson update
        if abs(npv_derivative) < 1e-10:
            break

        rate_new = rate - npv / npv_derivative

        if abs(rate_new - rate) < tolerance:
            return rate_new * 100

        rate = rate_new

        # Keep rate reasonable
        if rate < -0.99 or rate > 10:
            break

    return rate * 100


def _generate_roi_artifact(
    initial_investment: float,
    annual_revenue: float,
    annual_costs: float,
    annual_profit: float,
    project_lifetime_years: int,
    discount_rate: float,
    simple_roi_pct: float,
    npv: float,
    irr_pct: float,
    payback_years: float,
    profit_margin_pct: float,
    cash_flow_projections: List[Dict],
    recommendations: List[str],
    warnings: List[str]
) -> str:
    """Generate markdown artifact for ROI analysis."""

    md = f"""## ROI & Financial Analysis

### Investment Summary
- **Initial Investment**: ${initial_investment:,.0f}
- **Annual Revenue**: ${annual_revenue:,.0f}
- **Annual Costs**: ${annual_costs:,.0f}
- **Annual Profit**: ${annual_profit:,.0f}
- **Project Lifetime**: {project_lifetime_years} years
- **Discount Rate**: {discount_rate*100:.0f}%

### Key Metrics

| Metric | Value | Interpretation |
|--------|-------|----------------|
| **Simple ROI** | {simple_roi_pct:.1f}% | {'🟢 Excellent' if simple_roi_pct > 100 else '🟡 Good' if simple_roi_pct > 50 else '🔴 Poor'} |
| **NPV** | ${npv:,.0f} | {'🟢 Value-creating' if npv > 0 else '🔴 Value-destroying'} |
| **IRR** | {irr_pct:.1f}% | {'🟢 Above hurdle' if irr_pct > discount_rate*100 else '🔴 Below hurdle'} |
| **Payback Period** | {payback_years:.1f} years | {'🟢 Fast' if payback_years < 3 else '🟡 Moderate' if payback_years < 5 else '🔴 Slow'} |
| **Profit Margin** | {profit_margin_pct:.1f}% | Based on revenue |

### Cash Flow Projections

| Year | Annual Cash Flow | Cumulative | Discounted Value |
|------|------------------|------------|------------------|
"""

    for cf in cash_flow_projections:
        year_label = "Initial" if cf["year"] == 0 else f"Year {cf['year']}"
        md += f"| {year_label} | ${cf['cash_flow']:,.0f} | ${cf['cumulative']:,.0f} | ${cf['discounted_value']:,.0f} |\\n"

    md += "\\n### ⭐ Recommendations\\n\\n"
    for rec in recommendations:
        md += f"- {rec}\\n"

    if warnings:
        md += "\\n### ⚠️ Warnings\\n\\n"
        for warn in warnings:
            md += f"- {warn}\\n"

    md += f"""
### Formulas Used

```
Simple ROI = ((Total_Profit - Investment) / Investment) × 100
Total Profit = Annual_Profit × Years = ${annual_profit:,.0f} × {project_lifetime_years} = ${annual_profit * project_lifetime_years:,.0f}

NPV = Σ(Cash_Flow_t / (1 + r)^t) - Investment
    = ${npv:,.0f} (discounted at {discount_rate*100:.0f}%)

IRR = Discount rate where NPV = 0
    = {irr_pct:.1f}% (solved iteratively)

Payback Period = Investment / Annual_Profit
               = ${initial_investment:,.0f} / ${annual_profit:,.0f}
               = {payback_years:.1f} years
```
"""

    return md


# ============================================================================
# LATERAL FORCES (Slides / Lifters)
# ============================================================================

def calculate_lateral_forces(
    core_area_cm2: float,
    injection_pressure_bar: float,
    slide_angle_degrees: float,
    friction_coefficient: float = 0.15,
    safety_factor: float = 1.5,
    hydraulic_pressure_bar: float = 200.0
) -> LateralForcesResult:
    """
    Calculate lateral forces on slides and lifters.

    Formulas:
        Normal_Force = Core_Area × Injection_Pressure
        Lateral_Force = Normal_Force × tan(angle)
        Friction_Force = Normal_Force × μ
        Total_Lateral_Force = Lateral_Force + Friction_Force
        Required_Locking_Force = Total_Lateral_Force × Safety_Factor

    Args:
        core_area_cm2: Slide/lifter core area (cm²)
        injection_pressure_bar: Injection pressure (bar)
        slide_angle_degrees: Angle of slide movement (degrees)
        friction_coefficient: Friction coefficient (default: 0.15 for steel-on-steel)
        safety_factor: Safety factor for locking force (default: 1.5)
        hydraulic_pressure_bar: Hydraulic system pressure (default: 200 bar)

    Returns:
        LateralForcesResult with force calculations
    """

    # Convert angle to radians
    angle_rad = math.radians(slide_angle_degrees)

    # Normal force from injection pressure
    # 1 bar = 0.1 kgf/cm² → Force in kgf, convert to kN
    normal_force_kgf = core_area_cm2 * injection_pressure_bar * 0.1
    normal_force_kN = normal_force_kgf * 0.00980665  # kgf to kN

    # Lateral force component
    lateral_force_kN = normal_force_kN * math.tan(angle_rad)

    # Friction force
    friction_force_kN = normal_force_kN * friction_coefficient

    # Total lateral force
    total_lateral_kN = lateral_force_kN + friction_force_kN

    # Required locking force with safety factor
    required_locking_kN = total_lateral_kN * safety_factor

    # Hydraulic cylinder sizing
    # Force = Pressure × Area → Area = Force / Pressure
    # Area in cm² = Force_kN × 1000 / (Pressure_bar × 10)
    cylinder_area_cm2 = (required_locking_kN * 1000) / (hydraulic_pressure_bar * 10)
    cylinder_diameter_mm = math.sqrt(cylinder_area_cm2 * 4 / math.pi) * 10

    # Recommendations
    recommendations = []
    warnings = []

    # Standard cylinder sizes: 40, 50, 63, 80, 100, 125, 160, 200 mm
    standard_sizes = [40, 50, 63, 80, 100, 125, 160, 200, 250, 320]
    recommended_size = next((size for size in standard_sizes if size >= cylinder_diameter_mm), standard_sizes[-1])

    recommendations.append(
        f"Recommended hydraulic cylinder: Ø{recommended_size}mm @ {hydraulic_pressure_bar} bar"
    )

    if slide_angle_degrees > 30:
        warnings.append(
            f"High slide angle ({slide_angle_degrees}°) - increases lateral force significantly"
        )

    if total_lateral_kN > 50:
        warnings.append(
            f"High lateral force ({total_lateral_kN:.1f} kN) - verify mold base strength"
        )

    if safety_factor < 1.3:
        warnings.append(
            f"Low safety factor ({safety_factor}) - recommend minimum 1.5 for safety"
        )

    # Generate artifact
    artifact_md = _generate_lateral_forces_artifact(
        core_area_cm2=core_area_cm2,
        injection_pressure_bar=injection_pressure_bar,
        slide_angle_degrees=slide_angle_degrees,
        friction_coefficient=friction_coefficient,
        safety_factor=safety_factor,
        normal_force_kN=normal_force_kN,
        lateral_force_kN=lateral_force_kN,
        friction_force_kN=friction_force_kN,
        total_lateral_kN=total_lateral_kN,
        required_locking_kN=required_locking_kN,
        cylinder_diameter_mm=cylinder_diameter_mm,
        recommended_size=recommended_size,
        hydraulic_pressure_bar=hydraulic_pressure_bar,
        recommendations=recommendations,
        warnings=warnings
    )

    return LateralForcesResult(
        lateral_force_kN=lateral_force_kN,
        friction_force_kN=friction_force_kN,
        total_lateral_force_kN=total_lateral_kN,
        normal_force_kN=normal_force_kN,
        required_locking_force_kN=required_locking_kN,
        recommended_cylinder_diameter_mm=recommended_size,
        hydraulic_pressure_bar=hydraulic_pressure_bar,
        safety_factor=safety_factor,
        recommendations=recommendations,
        warnings=warnings,
        artifact_markdown=artifact_md
    )


def _generate_lateral_forces_artifact(
    core_area_cm2: float,
    injection_pressure_bar: float,
    slide_angle_degrees: float,
    friction_coefficient: float,
    safety_factor: float,
    normal_force_kN: float,
    lateral_force_kN: float,
    friction_force_kN: float,
    total_lateral_kN: float,
    required_locking_kN: float,
    cylinder_diameter_mm: float,
    recommended_size: float,
    hydraulic_pressure_bar: float,
    recommendations: List[str],
    warnings: List[str]
) -> str:
    """Generate markdown artifact for lateral forces."""

    md = f"""## Lateral Forces Analysis (Slides/Lifters)

### Input Parameters
- **Core Area**: {core_area_cm2:.1f} cm²
- **Injection Pressure**: {injection_pressure_bar:.0f} bar
- **Slide Angle**: {slide_angle_degrees}°
- **Friction Coefficient**: {friction_coefficient} (steel-on-steel)
- **Safety Factor**: {safety_factor}
- **Hydraulic Pressure**: {hydraulic_pressure_bar} bar

### Force Analysis

| Component | Value | Description |
|-----------|-------|-------------|
| **Normal Force** | {normal_force_kN:.2f} kN | Force perpendicular to slide |
| **Lateral Force** | {lateral_force_kN:.2f} kN | Force parallel to slide motion |
| **Friction Force** | {friction_force_kN:.2f} kN | Resistance from friction |
| **Total Lateral Force** | {total_lateral_kN:.2f} kN | Lateral + Friction |
| **Required Locking Force** | {required_locking_kN:.2f} kN | With safety factor {safety_factor} |

### Hydraulic Cylinder Sizing

- **Calculated Diameter**: {cylinder_diameter_mm:.1f} mm
- **Recommended Standard Size**: **Ø{recommended_size} mm**
- **Operating Pressure**: {hydraulic_pressure_bar} bar
- **Available Force**: {(math.pi * (recommended_size/2)**2 * hydraulic_pressure_bar / 1000):.2f} kN

### ⭐ Recommendations

"""

    for rec in recommendations:
        md += f"- {rec}\\n"

    if warnings:
        md += "\\n### ⚠️ Warnings\\n\\n"
        for warn in warnings:
            md += f"- {warn}\\n"

    md += f"""
### Formulas Used

```
Normal_Force = Core_Area × Injection_Pressure
             = {core_area_cm2} cm² × {injection_pressure_bar} bar × 0.1 kgf/cm²/bar
             = {normal_force_kN:.2f} kN

Lateral_Force = Normal_Force × tan(angle)
              = {normal_force_kN:.2f} kN × tan({slide_angle_degrees}°)
              = {lateral_force_kN:.2f} kN

Friction_Force = Normal_Force × μ
               = {normal_force_kN:.2f} kN × {friction_coefficient}
               = {friction_force_kN:.2f} kN

Total_Lateral_Force = {lateral_force_kN:.2f} + {friction_force_kN:.2f} = {total_lateral_kN:.2f} kN

Required_Locking_Force = Total × Safety_Factor
                       = {total_lateral_kN:.2f} kN × {safety_factor}
                       = {required_locking_kN:.2f} kN

Cylinder_Area = Force / Pressure
              = {required_locking_kN:.2f} kN / {hydraulic_pressure_bar} bar
Cylinder_Diameter = {cylinder_diameter_mm:.1f} mm → Standard: Ø{recommended_size} mm
```
"""

    return md


# ============================================================================
# COMPRESSION MOLDING
# ============================================================================

def calculate_compression_molding(
    part_area_cm2: float,
    compression_pressure_bar: float,
    material_thickness_mm: float,
    material_type: str = "SMC",
    cure_temperature_c: float = 150.0,
    cure_time_multiplier: float = 1.0
) -> CompressionMoldingResult:
    """
    Calculate compression molding force and cycle time.

    Used for thermoset materials: SMC, BMC, phenolic, melamine, etc.

    Formulas:
        Compression_Force = Part_Area × Compression_Pressure
        Press_Tonnage = Compression_Force / 9.807 (kN to tons)
        Cure_Time = Material_Thickness × Multiplier (material-dependent)

    Args:
        part_area_cm2: Part projected area (cm²)
        compression_pressure_bar: Compression pressure (bar), typical 50-200 bar
        material_thickness_mm: Material thickness (mm)
        material_type: Material type (SMC, BMC, phenolic, etc.)
        cure_temperature_c: Cure temperature (°C)
        cure_time_multiplier: Cure time factor (default: 1.0)

    Returns:
        CompressionMoldingResult with force and cycle time
    """

    # Force calculation
    # 1 bar = 0.1 kgf/cm² → Force in kgf, convert to kN
    force_kgf = part_area_cm2 * compression_pressure_bar * 0.1
    force_kN = force_kgf * 0.00980665
    press_tonnage = force_kN / 9.807

    # Pressure in MPa
    pressure_MPa = compression_pressure_bar / 10.0
    force_per_cm2 = compression_pressure_bar * 0.1  # kgf/cm²

    # Cure time estimation (rule of thumb)
    # Typical: 30-60 seconds per mm for SMC, 60-120 seconds per mm for BMC
    if material_type.upper() == "SMC":
        base_cure_time = 45  # seconds per mm
    elif material_type.upper() == "BMC":
        base_cure_time = 90  # seconds per mm
    elif material_type.upper() in ["PHENOLIC", "MELAMINE"]:
        base_cure_time = 60  # seconds per mm
    else:
        base_cure_time = 60  # default

    cure_time_s = material_thickness_mm * base_cure_time * cure_time_multiplier

    # Cycle time = Loading + Compression + Cure + Ejection
    loading_time_s = 5.0
    compression_time_s = 3.0
    ejection_time_s = 3.0
    total_cycle_time_s = loading_time_s + compression_time_s + cure_time_s + ejection_time_s

    # Recommendations
    recommendations = []
    warnings = []

    if press_tonnage < 100:
        recommendations.append(f"Small press sufficient: {press_tonnage:.0f}-ton press")
    elif press_tonnage < 500:
        recommendations.append(f"Medium press required: {press_tonnage:.0f}-ton press")
    else:
        recommendations.append(f"Large press required: {press_tonnage:.0f}-ton press")
        warnings.append(f"Large press ({press_tonnage:.0f} tons) - verify availability")

    if compression_pressure_bar < 50:
        warnings.append(f"Low compression pressure ({compression_pressure_bar} bar) - may not fill completely")
    elif compression_pressure_bar > 200:
        warnings.append(f"High compression pressure ({compression_pressure_bar} bar) - risk of flash")

    if cure_time_s > 300:
        warnings.append(f"Long cure time ({cure_time_s:.0f}s = {cure_time_s/60:.1f} min) - affects productivity")

    if material_thickness_mm > 25:
        warnings.append(f"Thick part ({material_thickness_mm} mm) - cure time may be excessive")

    # Generate artifact
    artifact_md = _generate_compression_molding_artifact(
        part_area_cm2=part_area_cm2,
        compression_pressure_bar=compression_pressure_bar,
        material_thickness_mm=material_thickness_mm,
        material_type=material_type,
        cure_temperature_c=cure_temperature_c,
        force_kN=force_kN,
        press_tonnage=press_tonnage,
        pressure_MPa=pressure_MPa,
        force_per_cm2=force_per_cm2,
        cure_time_s=cure_time_s,
        total_cycle_time_s=total_cycle_time_s,
        recommendations=recommendations,
        warnings=warnings
    )

    return CompressionMoldingResult(
        compression_force_kN=force_kN,
        press_tonnage=press_tonnage,
        pressure_MPa=pressure_MPa,
        force_per_cm2=force_per_cm2,
        estimated_cycle_time_s=total_cycle_time_s,
        cure_time_s=cure_time_s,
        recommendations=recommendations,
        warnings=warnings,
        artifact_markdown=artifact_md
    )


def _generate_compression_molding_artifact(
    part_area_cm2: float,
    compression_pressure_bar: float,
    material_thickness_mm: float,
    material_type: str,
    cure_temperature_c: float,
    force_kN: float,
    press_tonnage: float,
    pressure_MPa: float,
    force_per_cm2: float,
    cure_time_s: float,
    total_cycle_time_s: float,
    recommendations: List[str],
    warnings: List[str]
) -> str:
    """Generate markdown artifact for compression molding."""

    parts_per_hour = 3600 / total_cycle_time_s if total_cycle_time_s > 0 else 0

    md = f"""## Compression Molding Analysis

### Input Parameters
- **Part Area**: {part_area_cm2:.0f} cm²
- **Compression Pressure**: {compression_pressure_bar:.0f} bar ({pressure_MPa:.1f} MPa)
- **Material Thickness**: {material_thickness_mm:.1f} mm
- **Material Type**: {material_type}
- **Cure Temperature**: {cure_temperature_c:.0f}°C

### Force Requirements

| Parameter | Value | Description |
|-----------|-------|-------------|
| **Compression Force** | {force_kN:.1f} kN | Total force required |
| **Press Tonnage** | {press_tonnage:.0f} tons | Press capacity needed |
| **Pressure (MPa)** | {pressure_MPa:.1f} MPa | Molding pressure |
| **Force per cm²** | {force_per_cm2:.1f} kgf/cm² | Unit area force |

### Cycle Time Breakdown

| Phase | Time (s) | Percentage |
|-------|----------|------------|
| Loading | 5.0 | {5.0/total_cycle_time_s*100:.0f}% |
| Compression | 3.0 | {3.0/total_cycle_time_s*100:.0f}% |
| **Curing** | **{cure_time_s:.0f}** | **{cure_time_s/total_cycle_time_s*100:.0f}%** |
| Ejection | 3.0 | {3.0/total_cycle_time_s*100:.0f}% |
| **Total** | **{total_cycle_time_s:.0f}** ({total_cycle_time_s/60:.1f} min) | **100%** |

### Production Rate
- **Parts per hour**: {parts_per_hour:.0f}
- **Parts per 8-hour shift**: {parts_per_hour * 8:.0f}

### ⭐ Recommendations

"""

    for rec in recommendations:
        md += f"- {rec}\\n"

    if warnings:
        md += "\\n### ⚠️ Warnings\\n\\n"
        for warn in warnings:
            md += f"- {warn}\\n"

    md += f"""
### Formulas Used

```
Compression_Force = Part_Area × Compression_Pressure
                  = {part_area_cm2:.0f} cm² × {compression_pressure_bar} bar × 0.1 kgf/cm²/bar
                  = {force_kN:.1f} kN

Press_Tonnage = Compression_Force / 9.807
              = {force_kN:.1f} kN / 9.807
              = {press_tonnage:.0f} tons

Cure_Time = Material_Thickness × Cure_Rate
          = {material_thickness_mm:.1f} mm × base_rate ({material_type})
          = {cure_time_s:.0f} seconds

Total_Cycle_Time = Loading + Compression + Cure + Ejection
                 = 5 + 3 + {cure_time_s:.0f} + 3 = {total_cycle_time_s:.0f} seconds
```

### Material Notes ({material_type})
- Typical cure rate: 30-120 seconds per mm depending on material
- Cure temperature affects cycle time significantly
- Higher pressure improves fiber wetting and part density
"""

    return md
