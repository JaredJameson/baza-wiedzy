"""
Economic Calculation Tools.

LangChain tools for cost, ROI, and efficiency calculations in injection molding.
"""

import math
from typing import Optional, Dict, Any, List
from langchain_core.tools import tool


# =============================================================================
# TOOLS
# =============================================================================

@tool
def calculate_mold_amortization(
    mold_cost: float,
    annual_production: int,
    product_lifetime_years: int = 5,
    interest_rate: float = 5.0
) -> Dict[str, Any]:
    """
    Calculate mold amortization cost per part.

    Use this tool to determine the mold cost contribution
    to each produced part.

    Args:
        mold_cost: Total mold cost in USD/EUR
        annual_production: Expected annual production quantity
        product_lifetime_years: Expected product lifetime in years (default 5)
        interest_rate: Interest/discount rate in % (default 5.0)

    Returns:
        Amortization breakdown and cost per part.

    Example:
        calculate_mold_amortization(50000, 100000, 5, 6.0)
    """
    # Total production over lifetime
    total_production = annual_production * product_lifetime_years

    # Simple amortization (cost per part)
    simple_cost_per_part = mold_cost / total_production

    # Present value amortization with interest
    # Annuity factor: A = P × [r(1+r)^n] / [(1+r)^n - 1]
    r = interest_rate / 100
    n = product_lifetime_years

    if r > 0:
        annuity_factor = (r * (1 + r) ** n) / ((1 + r) ** n - 1)
        annual_payment = mold_cost * annuity_factor
        pv_cost_per_part = annual_payment / annual_production
    else:
        annual_payment = mold_cost / n
        pv_cost_per_part = simple_cost_per_part

    # Depreciation schedule (straight line)
    annual_depreciation = mold_cost / product_lifetime_years
    book_value_schedule = [
        {
            "year": i + 1,
            "depreciation": round(annual_depreciation, 2),
            "book_value": round(mold_cost - annual_depreciation * (i + 1), 2)
        }
        for i in range(product_lifetime_years)
    ]

    # Break-even analysis
    break_even_parts = mold_cost / (pv_cost_per_part if pv_cost_per_part > 0 else 0.01)

    recommendations = []
    if simple_cost_per_part > 1.0:
        recommendations.append("Wysoki koszt formy na sztukę - rozważ wyższą produkcję")
    if product_lifetime_years < 3:
        recommendations.append("Krótki okres życia produktu - rozważ formę prototypową")

    return {
        "status": "success",
        "cost_per_part": {
            "simple_USD": round(simple_cost_per_part, 4),
            "with_interest_USD": round(pv_cost_per_part, 4)
        },
        "annual_payment_USD": round(annual_payment, 2),
        "annual_depreciation_USD": round(annual_depreciation, 2),
        "total_production": total_production,
        "depreciation_schedule": book_value_schedule[:3],  # First 3 years
        "inputs": {
            "mold_cost_USD": mold_cost,
            "annual_production": annual_production,
            "lifetime_years": product_lifetime_years,
            "interest_rate_percent": interest_rate
        },
        "recommendations": recommendations,
        "recommendation_pl": f"Koszt formy na sztukę: {round(pv_cost_per_part, 3)} USD "
                            f"({round(simple_cost_per_part, 4)} USD bez odsetek)"
    }


@tool
def calculate_production_efficiency(
    planned_cycle_time: float,
    actual_cycle_time: float,
    planned_production_hours: float,
    actual_production_hours: float,
    total_parts_produced: int,
    good_parts: int
) -> Dict[str, Any]:
    """
    Calculate OEE (Overall Equipment Effectiveness) and efficiency metrics.

    Use this tool to analyze production efficiency with
    Availability, Performance, and Quality metrics.

    Args:
        planned_cycle_time: Planned/theoretical cycle time in seconds
        actual_cycle_time: Actual average cycle time in seconds
        planned_production_hours: Planned production hours
        actual_production_hours: Actual running hours
        total_parts_produced: Total parts produced (good + bad)
        good_parts: Number of good parts

    Returns:
        OEE breakdown with improvement recommendations.

    Example:
        calculate_production_efficiency(30, 33, 8, 7.2, 800, 760)
    """
    # Availability = Actual run time / Planned time
    availability = actual_production_hours / planned_production_hours if planned_production_hours > 0 else 0

    # Theoretical output based on planned cycle
    theoretical_output = (actual_production_hours * 3600) / planned_cycle_time

    # Performance = (Total parts × Actual cycle) / (Actual time × 3600)
    # Or: Actual output / Theoretical output
    performance = total_parts_produced / theoretical_output if theoretical_output > 0 else 0

    # Quality = Good parts / Total parts
    quality = good_parts / total_parts_produced if total_parts_produced > 0 else 0

    # OEE = Availability × Performance × Quality
    oee = availability * performance * quality

    # Cycle efficiency
    cycle_efficiency = planned_cycle_time / actual_cycle_time if actual_cycle_time > 0 else 0

    # Reject rate
    reject_rate = (total_parts_produced - good_parts) / total_parts_produced if total_parts_produced > 0 else 0

    # Losses analysis
    availability_loss = (1 - availability) * 100
    performance_loss = (1 - performance) * 100
    quality_loss = (1 - quality) * 100

    # OEE World Class benchmark is 85%
    oee_class = "World Class" if oee >= 0.85 else "Dobry" if oee >= 0.70 else "Do poprawy" if oee >= 0.50 else "Słaby"

    warnings = []
    recommendations = []

    if availability < 0.90:
        warnings.append("Niska dostępność maszyny")
        recommendations.append("Analiza przyczyn przestojów (MTTR, MTBF)")
    if performance < 0.90:
        warnings.append("Niska wydajność cyklu")
        recommendations.append("Optymalizacja parametrów procesu")
    if quality < 0.98:
        warnings.append("Wysoki współczynnik odrzutów")
        recommendations.append("Analiza przyczyn wad jakościowych")

    return {
        "status": "success",
        "oee": {
            "value": round(oee * 100, 1),
            "unit": "%",
            "class": oee_class
        },
        "components": {
            "availability": round(availability * 100, 1),
            "performance": round(performance * 100, 1),
            "quality": round(quality * 100, 1)
        },
        "losses_percent": {
            "availability_loss": round(availability_loss, 1),
            "performance_loss": round(performance_loss, 1),
            "quality_loss": round(quality_loss, 1)
        },
        "cycle_efficiency_percent": round(cycle_efficiency * 100, 1),
        "reject_rate_percent": round(reject_rate * 100, 2),
        "production_summary": {
            "total_parts": total_parts_produced,
            "good_parts": good_parts,
            "rejected_parts": total_parts_produced - good_parts,
            "theoretical_output": round(theoretical_output, 0)
        },
        "inputs": {
            "planned_cycle_time_s": planned_cycle_time,
            "actual_cycle_time_s": actual_cycle_time,
            "planned_hours": planned_production_hours,
            "actual_hours": actual_production_hours
        },
        "warnings": warnings,
        "recommendations": recommendations,
        "recommendation_pl": f"OEE: {round(oee * 100, 1)}% ({oee_class}) - "
                            f"A:{round(availability * 100)}% P:{round(performance * 100)}% Q:{round(quality * 100)}%"
    }


@tool
def calculate_optimal_cavities(
    annual_demand: int,
    part_price: float,
    cycle_time: float = 30,
    machine_hour_rate: float = 50,
    mold_cost_per_cavity: float = 5000,
    max_cavities: int = 16
) -> Dict[str, Any]:
    """
    Calculate optimal number of cavities based on economics.

    Use this tool to determine the most cost-effective number
    of cavities for a given production demand.

    Args:
        annual_demand: Annual production quantity
        part_price: Selling price per part in USD
        cycle_time: Base cycle time per cavity in seconds (default 30)
        machine_hour_rate: Machine cost per hour in USD (default 50)
        mold_cost_per_cavity: Additional mold cost per cavity in USD (default 5000)
        max_cavities: Maximum cavities to analyze (default 16)

    Returns:
        Optimal cavity analysis with cost comparisons.

    Example:
        calculate_optimal_cavities(500000, 0.50, 25, 45, 4000, 8)
    """
    results = []
    available_hours = 8000  # Typical annual machine hours

    for n_cavities in [1, 2, 4, 8, max_cavities]:
        if n_cavities > max_cavities:
            continue

        # Production capacity
        parts_per_hour = (3600 / cycle_time) * n_cavities
        hours_needed = annual_demand / parts_per_hour
        can_produce = hours_needed <= available_hours

        # Costs
        mold_cost = mold_cost_per_cavity * n_cavities * (1 + 0.1 * n_cavities)  # Non-linear scaling
        machine_cost = hours_needed * machine_hour_rate

        # Amortization (5 years)
        mold_amortization = mold_cost / 5
        total_annual_cost = machine_cost + mold_amortization

        cost_per_part = total_annual_cost / annual_demand

        # Revenue and profit
        revenue = annual_demand * part_price
        profit = revenue - total_annual_cost
        roi = (profit / mold_cost) * 100 if mold_cost > 0 else 0

        results.append({
            "cavities": n_cavities,
            "hours_needed": round(hours_needed, 0),
            "can_produce": can_produce,
            "mold_cost_USD": round(mold_cost, 0),
            "annual_machine_cost_USD": round(machine_cost, 0),
            "annual_total_cost_USD": round(total_annual_cost, 0),
            "cost_per_part_USD": round(cost_per_part, 4),
            "annual_profit_USD": round(profit, 0),
            "roi_percent": round(roi, 1)
        })

    # Find optimal
    feasible = [r for r in results if r["can_produce"]]
    if feasible:
        optimal = min(feasible, key=lambda x: x["cost_per_part_USD"])
    else:
        optimal = results[-1]  # Max cavities

    recommendations = []
    if not all(r["can_produce"] for r in results[:2]):
        recommendations.append("Popyt wymaga formy wielogniazdowej")
    if optimal["roi_percent"] < 20:
        recommendations.append("Niski ROI - rozważ wyższą cenę lub optymalizację kosztów")

    return {
        "status": "success",
        "optimal_cavities": optimal["cavities"],
        "optimal_cost_per_part_USD": optimal["cost_per_part_USD"],
        "analysis": results,
        "summary": {
            "annual_demand": annual_demand,
            "part_price_USD": part_price,
            "best_profit_USD": optimal["annual_profit_USD"],
            "best_roi_percent": optimal["roi_percent"]
        },
        "inputs": {
            "annual_demand": annual_demand,
            "part_price_USD": part_price,
            "cycle_time_s": cycle_time,
            "machine_hour_rate_USD": machine_hour_rate
        },
        "recommendations": recommendations,
        "recommendation_pl": f"Optymalna liczba gniazd: {optimal['cavities']} "
                            f"(koszt/szt: {optimal['cost_per_part_USD']} USD, ROI: {optimal['roi_percent']}%)"
    }


@tool
def calculate_cost_breakdown(
    part_weight: float,
    material_price: float,
    cycle_time: float,
    num_cavities: int = 1,
    machine_hour_rate: float = 50,
    labor_hour_rate: float = 25,
    runner_percentage: float = 15,
    scrap_rate: float = 2,
    energy_cost_per_kg: float = 0.15
) -> Dict[str, Any]:
    """
    Calculate detailed part cost breakdown.

    Use this tool to analyze all cost components
    contributing to part manufacturing cost.

    Args:
        part_weight: Single part weight in grams
        material_price: Material price in USD/kg
        cycle_time: Cycle time in seconds
        num_cavities: Number of cavities (default 1)
        machine_hour_rate: Machine cost per hour in USD (default 50)
        labor_hour_rate: Labor cost per hour in USD (default 25)
        runner_percentage: Runner weight as % of part (default 15)
        scrap_rate: Scrap rate in % (default 2)
        energy_cost_per_kg: Energy cost per kg processed (default 0.15)

    Returns:
        Detailed cost breakdown per part.

    Example:
        calculate_cost_breakdown(45, 2.50, 28, 4, 55, 30, 12, 3, 0.18)
    """
    # Parts per hour
    parts_per_hour = (3600 / cycle_time) * num_cavities

    # Material cost
    total_weight = part_weight * (1 + runner_percentage / 100)  # g
    material_with_scrap = total_weight * (1 + scrap_rate / 100)  # g
    material_cost = (material_with_scrap / 1000) * material_price  # USD

    # Machine cost per part
    machine_cost = machine_hour_rate / parts_per_hour

    # Labor cost (assuming 1 operator per machine)
    labor_cost = labor_hour_rate / parts_per_hour

    # Energy cost
    energy_cost = (material_with_scrap / 1000) * energy_cost_per_kg

    # Overhead (typically 30-50% of direct costs)
    overhead_rate = 0.35
    direct_costs = material_cost + machine_cost + labor_cost + energy_cost
    overhead_cost = direct_costs * overhead_rate

    # Total cost
    total_cost = direct_costs + overhead_cost

    # Cost breakdown percentages
    percentages = {
        "material_pct": round(material_cost / total_cost * 100, 1),
        "machine_pct": round(machine_cost / total_cost * 100, 1),
        "labor_pct": round(labor_cost / total_cost * 100, 1),
        "energy_pct": round(energy_cost / total_cost * 100, 1),
        "overhead_pct": round(overhead_cost / total_cost * 100, 1)
    }

    warnings = []
    recommendations = []

    if percentages["material_pct"] > 50:
        warnings.append("Materiał dominuje w kosztach")
        recommendations.append("Rozważ optymalizację grubości ścianek lub tańszy materiał")
    if percentages["labor_pct"] > 15:
        recommendations.append("Rozważ automatyzację pakowania")
    if scrap_rate > 3:
        recommendations.append("Wysoki odpad - optymalizuj proces")

    return {
        "status": "success",
        "total_cost_USD": round(total_cost, 4),
        "cost_breakdown_USD": {
            "material": round(material_cost, 4),
            "machine": round(machine_cost, 4),
            "labor": round(labor_cost, 4),
            "energy": round(energy_cost, 4),
            "overhead": round(overhead_cost, 4)
        },
        "cost_percentages": percentages,
        "production_metrics": {
            "parts_per_hour": round(parts_per_hour, 0),
            "material_per_part_g": round(material_with_scrap, 2),
            "runner_weight_g": round(part_weight * runner_percentage / 100, 2)
        },
        "inputs": {
            "part_weight_g": part_weight,
            "material_price_USD_kg": material_price,
            "cycle_time_s": cycle_time,
            "num_cavities": num_cavities
        },
        "warnings": warnings,
        "recommendations": recommendations,
        "recommendation_pl": f"Koszt produkcji: {round(total_cost, 3)} USD/szt "
                            f"(materiał: {percentages['material_pct']}%, "
                            f"maszyna: {percentages['machine_pct']}%)"
    }


@tool
def calculate_roi(
    initial_investment: float,
    annual_revenue: float,
    annual_costs: float,
    project_lifetime: int = 5,
    discount_rate: float = 10
) -> Dict[str, Any]:
    """
    Calculate ROI, NPV, IRR and payback period for investment.

    Use this tool to evaluate the financial viability
    of mold investment or equipment purchase.

    Args:
        initial_investment: Initial investment cost in USD
        annual_revenue: Expected annual revenue in USD
        annual_costs: Expected annual operating costs in USD
        project_lifetime: Project lifetime in years (default 5)
        discount_rate: Discount rate in % (default 10)

    Returns:
        Complete investment analysis with ROI, NPV, IRR, payback.

    Example:
        calculate_roi(100000, 80000, 40000, 5, 8)
    """
    # Annual profit
    annual_profit = annual_revenue - annual_costs

    # Total profit over lifetime
    total_profit = annual_profit * project_lifetime

    # Simple ROI
    simple_roi = ((total_profit - initial_investment) / initial_investment) * 100

    # Payback period
    if annual_profit > 0:
        payback_period = initial_investment / annual_profit
    else:
        payback_period = float('inf')

    # NPV calculation
    r = discount_rate / 100
    npv = -initial_investment
    cash_flows = []

    for year in range(1, project_lifetime + 1):
        discounted_cf = annual_profit / ((1 + r) ** year)
        npv += discounted_cf
        cash_flows.append({
            "year": year,
            "cash_flow": round(annual_profit, 0),
            "discounted_cf": round(discounted_cf, 0),
            "cumulative_npv": round(npv + initial_investment, 0)
        })

    # IRR approximation using Newton-Raphson
    def npv_at_rate(rate):
        val = -initial_investment
        for year in range(1, project_lifetime + 1):
            val += annual_profit / ((1 + rate) ** year)
        return val

    # Binary search for IRR
    low, high = 0.0, 1.0
    for _ in range(50):
        mid = (low + high) / 2
        if npv_at_rate(mid) > 0:
            low = mid
        else:
            high = mid
    irr = mid * 100

    # Profit margin
    profit_margin = (annual_profit / annual_revenue) * 100 if annual_revenue > 0 else 0

    # Investment decision
    if npv > 0 and irr > discount_rate:
        decision = "Rekomendowany"
        decision_reason = "NPV dodatnie, IRR > stopa dyskontowa"
    elif npv > 0:
        decision = "Akceptowalny"
        decision_reason = "NPV dodatnie, ale niski zwrot"
    else:
        decision = "Nie rekomendowany"
        decision_reason = "NPV ujemne - inwestycja nieopłacalna"

    warnings = []
    recommendations = []

    if payback_period > project_lifetime:
        warnings.append("Okres zwrotu przekracza czas życia projektu!")
    if simple_roi < 20:
        warnings.append("Niski ROI - rozważ alternatywy")
    if irr < discount_rate:
        recommendations.append("IRR poniżej stopy dyskontowej - ryzykowne")

    return {
        "status": "success",
        "investment_metrics": {
            "simple_roi_percent": round(simple_roi, 1),
            "payback_period_years": round(payback_period, 1) if payback_period != float('inf') else "N/A",
            "npv_USD": round(npv, 0),
            "irr_percent": round(irr, 1),
            "profit_margin_percent": round(profit_margin, 1)
        },
        "financials": {
            "annual_profit_USD": round(annual_profit, 0),
            "total_profit_USD": round(total_profit, 0),
            "initial_investment_USD": initial_investment
        },
        "decision": {
            "recommendation": decision,
            "reason": decision_reason
        },
        "cash_flow_table": cash_flows[:3],  # First 3 years
        "inputs": {
            "initial_investment_USD": initial_investment,
            "annual_revenue_USD": annual_revenue,
            "annual_costs_USD": annual_costs,
            "project_lifetime_years": project_lifetime,
            "discount_rate_percent": discount_rate
        },
        "warnings": warnings,
        "recommendations": recommendations,
        "recommendation_pl": f"ROI: {round(simple_roi, 1)}%, "
                            f"zwrot w {round(payback_period, 1)} lat, "
                            f"NPV: {round(npv, 0)} USD ({decision})"
    }


# =============================================================================
# ADVANCED CALCULATION TOOLS WITH ARTIFACTS
# =============================================================================

@tool
def calculate_optimal_cavities_advanced(
    production_volume: int,
    machine_rate: float,
    cavity_cost: float,
    cycle_time_base: float,
    working_hours_per_year: int = 6000,
    max_cavities: int = 32,
    cycle_time_increase_pct: float = 5.0
) -> Dict[str, Any]:
    """
    Calculate optimal number of cavities with comprehensive economic analysis.

    Advanced version with detailed artifact showing formulas, tables, warnings, and recommendations.
    Tests cavity counts from 1 to max_cavities and finds minimum cost/part.

    Use this tool for critical economic decisions when you need to show
    detailed analysis to the user with all calculations visible.

    Args:
        production_volume: Annual production volume (parts/year)
        machine_rate: Machine hour rate ($/hour)
        cavity_cost: Cost per additional cavity ($)
        cycle_time_base: Base cycle time for single cavity (seconds)
        working_hours_per_year: Available machine hours per year (default 6000)
        max_cavities: Maximum cavities to analyze (default 32)
        cycle_time_increase_pct: Cycle time increase per cavity (%, default 5.0)

    Returns:
        Complete analysis with optimal_cavities, cost_per_part, artifact markdown.

    Example:
        calculate_optimal_cavities_advanced(1000000, 75, 5000, 30, 6000, 16, 5.0)
    """
    from argus.calculations.advanced_economic_analysis import calculate_optimal_cavities as calc_func

    result = calc_func(
        production_volume=production_volume,
        machine_rate=machine_rate,
        cavity_cost=cavity_cost,
        cycle_time_base=cycle_time_base,
        working_hours_per_year=working_hours_per_year,
        max_cavities=max_cavities,
        cycle_time_increase_pct=cycle_time_increase_pct
    )

    return {
        "status": "success",
        "optimal_cavities": result.optimal_cavities,
        "optimal_cost_per_part": result.cost_per_part,
        "total_annual_cost": result.total_annual_cost,
        "machine_hours_required": result.machine_hours_required,
        "capacity_utilization": result.capacity_utilization,
        "analysis_table": result.analysis_table,
        "recommendations": result.recommendations,
        "warnings": result.warnings,
        "artifact": result.artifact_markdown,  # Full markdown artifact
        "inputs": {
            "production_volume": production_volume,
            "machine_rate": machine_rate,
            "cavity_cost": cavity_cost,
            "cycle_time_base": cycle_time_base
        },
        "recommendation_pl": f"Optymalna liczba gniazd: {result.optimal_cavities} "
                            f"(koszt/szt: ${result.cost_per_part:.3f}, "
                            f"wykorzystanie: {result.capacity_utilization:.0f}%)"
    }


@tool
def calculate_roi_advanced(
    initial_investment: float,
    annual_revenue: float,
    annual_costs: float,
    project_lifetime_years: int = 5,
    discount_rate: float = 10.0
) -> Dict[str, Any]:
    """
    Calculate comprehensive ROI analysis with NPV, IRR, and payback period.

    Advanced version with Newton-Raphson IRR solver and detailed artifact
    showing cash flow projections, formulas, and investment recommendations.

    Use this tool for investment decisions when you need to show complete
    financial analysis with all calculations and formulas visible to user.

    Args:
        initial_investment: Initial investment cost ($)
        annual_revenue: Expected annual revenue ($)
        annual_costs: Expected annual operating costs ($)
        project_lifetime_years: Project lifetime in years (default 5)
        discount_rate: Discount rate in % (default 10.0)

    Returns:
        Complete ROI analysis with NPV, IRR, payback, artifact markdown.

    Example:
        calculate_roi_advanced(100000, 80000, 40000, 5, 8.0)
    """
    from argus.calculations.advanced_economic_analysis import calculate_roi_analysis as calc_func

    result = calc_func(
        initial_investment=initial_investment,
        annual_revenue=annual_revenue,
        annual_costs=annual_costs,
        project_lifetime_years=project_lifetime_years,
        discount_rate=discount_rate
    )

    return {
        "status": "success",
        "simple_roi_percentage": result.simple_roi_percentage,
        "npv": result.npv,
        "irr_percentage": result.irr_percentage,
        "payback_period_years": result.payback_period_years,
        "annual_profit": result.annual_profit,
        "total_profit": result.total_profit,
        "profit_margin_percentage": result.profit_margin_percentage,
        "cash_flow_projections": result.cash_flow_projections,
        "recommendations": result.recommendations,
        "warnings": result.warnings,
        "artifact": result.artifact_markdown,  # Full markdown artifact
        "inputs": {
            "initial_investment": initial_investment,
            "annual_revenue": annual_revenue,
            "annual_costs": annual_costs,
            "project_lifetime_years": project_lifetime_years,
            "discount_rate": discount_rate
        },
        "recommendation_pl": f"ROI: {result.simple_roi_percentage:.1f}%, NPV: ${result.npv:,.0f}, "
                            f"IRR: {result.irr_percentage:.1f}%, zwrot w {result.payback_period_years:.1f} lat"
    }


@tool
def calculate_lateral_forces(
    core_area_cm2: float,
    injection_pressure_bar: float,
    slide_angle_degrees: float,
    friction_coefficient: float = 0.15,
    safety_factor: float = 1.5,
    hydraulic_pressure_bar: float = 200.0
) -> Dict[str, Any]:
    """
    Calculate lateral forces on slides and lifters with hydraulic cylinder sizing.

    Advanced tool for mold design with detailed artifact showing force calculations,
    friction analysis, locking requirements, and hydraulic cylinder recommendations.

    Use this tool when designing molds with slides, lifters, or lateral cores
    to ensure proper force calculations and safety factors.

    Args:
        core_area_cm2: Projected area of core in cm²
        injection_pressure_bar: Injection cavity pressure (bar)
        slide_angle_degrees: Slide angle from vertical (degrees, 0-45°)
        friction_coefficient: Coefficient of friction (default 0.15 for steel)
        safety_factor: Safety factor for locking (default 1.5)
        hydraulic_pressure_bar: Available hydraulic pressure (bar, default 200)

    Returns:
        Force analysis with lateral_force, locking_force, cylinder sizing, artifact.

    Example:
        calculate_lateral_forces(50, 600, 15, 0.15, 1.5, 200)
    """
    from argus.calculations.advanced_economic_analysis import calculate_lateral_forces as calc_func

    result = calc_func(
        core_area_cm2=core_area_cm2,
        injection_pressure_bar=injection_pressure_bar,
        slide_angle_degrees=slide_angle_degrees,
        friction_coefficient=friction_coefficient,
        safety_factor=safety_factor,
        hydraulic_pressure_bar=hydraulic_pressure_bar
    )

    return {
        "status": "success",
        "normal_force_kN": result.normal_force_kN,
        "lateral_force_kN": result.lateral_force_kN,
        "friction_force_kN": result.friction_force_kN,
        "total_lateral_force_kN": result.total_lateral_force_kN,
        "required_locking_force_kN": result.required_locking_force_kN,
        "recommended_cylinder_diameter_mm": result.recommended_cylinder_diameter_mm,
        "hydraulic_pressure_bar": result.hydraulic_pressure_bar,
        "safety_factor": result.safety_factor,
        "recommendations": result.recommendations,
        "warnings": result.warnings,
        "artifact": result.artifact_markdown,  # Full markdown artifact
        "inputs": {
            "core_area_cm2": core_area_cm2,
            "injection_pressure_bar": injection_pressure_bar,
            "slide_angle_degrees": slide_angle_degrees,
            "friction_coefficient": friction_coefficient,
            "safety_factor": safety_factor
        },
        "recommendation_pl": f"Siła boczna: {result.total_lateral_force_kN:.1f} kN, "
                            f"wymagana siła blokująca: {result.required_locking_force_kN:.1f} kN, "
                            f"zalecany cylinder: Ø{result.recommended_cylinder_diameter_mm:.0f}mm"
    }


@tool
def calculate_compression_molding(
    part_area_cm2: float,
    compression_pressure_bar: float,
    material_thickness_mm: float,
    material_type: str = "SMC",
    cure_temperature_c: float = 150.0,
    cure_time_multiplier: float = 1.0
) -> Dict[str, Any]:
    """
    Calculate compression molding force and cycle time for thermoset materials.

    Advanced tool for compression molding with detailed artifact showing
    force calculations, press tonnage requirements, cure time analysis,
    and material-specific recommendations.

    Use this tool for thermoset materials (SMC, BMC, phenolic, melamine)
    when calculating press requirements and cycle times.

    Args:
        part_area_cm2: Part projected area (cm²)
        compression_pressure_bar: Required compression pressure (bar)
        material_thickness_mm: Material thickness (mm)
        material_type: Material type: SMC, BMC, phenolic, melamine, urea (default SMC)
        cure_temperature_c: Cure temperature (°C, default 150)
        cure_time_multiplier: Cure time adjustment (default 1.0)

    Returns:
        Compression analysis with force, tonnage, cycle_time, artifact.

    Example:
        calculate_compression_molding(200, 80, 3.5, "SMC", 150, 1.0)
    """
    from argus.calculations.advanced_economic_analysis import calculate_compression_molding as calc_func

    result = calc_func(
        part_area_cm2=part_area_cm2,
        compression_pressure_bar=compression_pressure_bar,
        material_thickness_mm=material_thickness_mm,
        material_type=material_type,
        cure_temperature_c=cure_temperature_c,
        cure_time_multiplier=cure_time_multiplier
    )

    return {
        "status": "success",
        "compression_force_kN": result.compression_force_kN,
        "press_tonnage": result.press_tonnage,
        "pressure_MPa": result.pressure_MPa,
        "force_per_cm2": result.force_per_cm2,
        "cure_time_s": result.cure_time_s,
        "estimated_cycle_time_s": result.estimated_cycle_time_s,
        "recommendations": result.recommendations,
        "warnings": result.warnings,
        "artifact": result.artifact_markdown,  # Full markdown artifact
        "inputs": {
            "part_area_cm2": part_area_cm2,
            "compression_pressure_bar": compression_pressure_bar,
            "material_thickness_mm": material_thickness_mm,
            "material_type": material_type,
            "cure_temperature_c": cure_temperature_c
        },
        "recommendation_pl": f"Wymagana siła: {result.compression_force_kN:.0f} kN "
                            f"({result.press_tonnage:.0f} ton), "
                            f"czas cyklu: {result.estimated_cycle_time_s:.0f}s, "
                            f"materiał: {material_type}"
    }


# =============================================================================
# TOOL LIST EXPORT
# =============================================================================

ECONOMIC_TOOLS = [
    # Basic tools (backward compatibility)
    calculate_mold_amortization,
    calculate_production_efficiency,
    calculate_optimal_cavities,
    calculate_cost_breakdown,
    calculate_roi,
    # Advanced tools with artifacts
    calculate_optimal_cavities_advanced,
    calculate_roi_advanced,
    calculate_lateral_forces,
    calculate_compression_molding,
]
