"""
Flow Analysis Tools.

LangChain tools for flow and filling calculations in injection molding.
"""

import math
from typing import Optional, Dict, Any
from langchain_core.tools import tool


# =============================================================================
# MATERIAL FLOW DATA
# =============================================================================

MATERIAL_VISCOSITY = {
    "PA66": {"viscosity": 300, "n": 0.35, "activation_energy": 45000},
    "PA66_GF30": {"viscosity": 500, "n": 0.30, "activation_energy": 50000},
    "PA6": {"viscosity": 250, "n": 0.38, "activation_energy": 42000},
    "PP": {"viscosity": 200, "n": 0.40, "activation_energy": 38000},
    "PE": {"viscosity": 180, "n": 0.42, "activation_energy": 35000},
    "ABS": {"viscosity": 350, "n": 0.32, "activation_energy": 48000},
    "PC": {"viscosity": 450, "n": 0.28, "activation_energy": 55000},
    "POM": {"viscosity": 280, "n": 0.35, "activation_energy": 46000},
    "PBT": {"viscosity": 320, "n": 0.33, "activation_energy": 47000},
    "PS": {"viscosity": 400, "n": 0.30, "activation_energy": 52000},
}


# =============================================================================
# TOOLS
# =============================================================================

@tool
def calculate_filling_pressure(
    flow_length: float,
    wall_thickness: float,
    material: str = "PP",
    melt_temperature: float = 230,
    mold_temperature: float = 40,
    injection_speed: float = 100
) -> Dict[str, Any]:
    """
    Calculate required filling pressure using flow analysis.

    Use this tool to estimate the injection pressure
    needed to fill a part based on geometry and material.

    Args:
        flow_length: Maximum flow path length in mm
        wall_thickness: Minimum wall thickness in mm
        material: Material type for viscosity data
        melt_temperature: Melt temperature in °C (default 230)
        mold_temperature: Mold surface temperature in °C (default 40)
        injection_speed: Injection speed in mm/s (default 100)

    Returns:
        Filling pressure analysis with recommendations.

    Example:
        calculate_filling_pressure(150, 2.0, "PA66_GF30", 285, 80, 80)
    """
    mat_key = material.upper().replace("-", "_").replace(" ", "_")
    props = MATERIAL_VISCOSITY.get(mat_key, MATERIAL_VISCOSITY["PP"])

    base_viscosity = props["viscosity"]  # Pa.s
    n = props["n"]  # Power-law index

    # Temperature-corrected viscosity (Arrhenius)
    T_ref = 200 + 273  # Reference temp in K
    T_melt = melt_temperature + 273  # Actual temp in K
    E_a = props["activation_energy"]  # J/mol
    R = 8.314  # Gas constant

    temp_factor = math.exp(E_a / R * (1/T_melt - 1/T_ref))
    viscosity = base_viscosity * temp_factor

    # Flow ratio
    flow_ratio = flow_length / wall_thickness

    # Shear rate estimation
    # γ = 6Q / (w × h²) simplified to γ ≈ 4v/h for slit flow
    shear_rate = 4 * injection_speed / wall_thickness

    # Power-law viscosity correction
    apparent_viscosity = viscosity * (shear_rate ** (n - 1))

    # Simplified pressure drop (Hagen-Poiseuille for slit)
    # ΔP = 12 × μ × L × v / h²
    pressure_drop = 12 * apparent_viscosity * flow_length * injection_speed / (wall_thickness ** 2)
    pressure_bar = pressure_drop / 1e5  # Convert Pa to bar

    # Gate pressure loss (typically 30-50 bar)
    gate_pressure = 40

    # Total filling pressure
    total_pressure = pressure_bar + gate_pressure

    # Machine pressure requirement (with safety factor)
    required_machine_pressure = total_pressure * 1.3

    # Feasibility assessment
    if flow_ratio < 100:
        feasibility = "Łatwe wypełnienie"
    elif flow_ratio < 200:
        feasibility = "Standardowe wypełnienie"
    elif flow_ratio < 300:
        feasibility = "Trudne wypełnienie"
    else:
        feasibility = "Bardzo trudne - wymaga optymalizacji"

    warnings = []
    recommendations = []

    if flow_ratio > 150:
        warnings.append("Wysoki stosunek drogi płynięcia")
        recommendations.append("Rozważ dodatkowe punkty wtrysku")
    if total_pressure > 1500:
        warnings.append("Bardzo wysokie ciśnienie wypełniania")
        recommendations.append("Zwiększ grubość ścianki lub zmniejsz długość płynięcia")
    if shear_rate > 50000:
        warnings.append("Wysokie naprężenia ścinające - ryzyko degradacji")
        recommendations.append("Zmniejsz prędkość wtrysku")

    recommendations.append("Użyj symulacji przepływu dla dokładniejszej analizy")

    return {
        "status": "success",
        "filling_pressure_bar": round(total_pressure, 0),
        "required_machine_pressure_bar": round(required_machine_pressure, 0),
        "pressure_breakdown": {
            "flow_pressure_bar": round(pressure_bar, 0),
            "gate_pressure_bar": gate_pressure
        },
        "flow_analysis": {
            "flow_ratio": round(flow_ratio, 1),
            "feasibility": feasibility,
            "shear_rate_1_s": round(shear_rate, 0),
            "viscosity_Pa_s": round(apparent_viscosity, 0)
        },
        "inputs": {
            "flow_length_mm": flow_length,
            "wall_thickness_mm": wall_thickness,
            "material": material,
            "melt_temp_C": melt_temperature,
            "mold_temp_C": mold_temperature,
            "injection_speed_mm_s": injection_speed
        },
        "warnings": warnings,
        "recommendations": recommendations,
        "recommendation_pl": f"Ciśnienie wypełniania: {round(total_pressure, 0)} bar "
                            f"(stosunek L/t: {round(flow_ratio, 0)}, {feasibility})"
    }


@tool
def calculate_reynolds_number(
    flow_velocity: float,
    channel_diameter: float,
    material: str = "PP",
    melt_temperature: float = 230
) -> Dict[str, Any]:
    """
    Calculate Reynolds number for flow characterization.

    Use this tool to determine flow regime (laminar/turbulent)
    in runners and cooling channels.

    Args:
        flow_velocity: Flow velocity in mm/s
        channel_diameter: Channel/runner diameter in mm
        material: Material type for viscosity (for melt) or use 'water' for cooling
        melt_temperature: Melt temperature in °C (default 230, ignored for water)

    Returns:
        Reynolds number with flow regime classification.

    Example:
        calculate_reynolds_number(100, 6, "PA66", 280)
        calculate_reynolds_number(2000, 8, "water", 20)
    """
    # Check if this is for cooling water
    if material.lower() == "water":
        # Water properties at ~20°C
        density = 1000  # kg/m³
        kinematic_viscosity = 1e-6  # m²/s
        dynamic_viscosity = 0.001  # Pa.s
    else:
        mat_key = material.upper().replace("-", "_").replace(" ", "_")
        props = MATERIAL_VISCOSITY.get(mat_key, MATERIAL_VISCOSITY["PP"])

        # Polymer melt properties
        density = 1050  # kg/m³ (approximate)
        dynamic_viscosity = props["viscosity"]  # Pa.s
        kinematic_viscosity = dynamic_viscosity / density

    # Convert to SI units
    velocity_m_s = flow_velocity / 1000
    diameter_m = channel_diameter / 1000

    # Reynolds number: Re = ρvD/μ = vD/ν
    reynolds = density * velocity_m_s * diameter_m / dynamic_viscosity

    # Flow regime classification
    if reynolds < 2300:
        flow_regime = "Laminarny"
        regime_description = "Stabilny, uporządkowany przepływ"
    elif reynolds < 4000:
        flow_regime = "Przejściowy"
        regime_description = "Niestabilny, może przechodzić w turbulentny"
    else:
        flow_regime = "Turbulentny"
        regime_description = "Chaotyczny, dobra wymiana ciepła ale wyższe straty"

    # Critical velocity for transition
    critical_velocity = 2300 * kinematic_viscosity / diameter_m * 1000  # back to mm/s

    # For polymers, laminar flow is typical and desired
    if material.lower() != "water":
        if reynolds > 100:
            recommendations = ["Dla stopów polimerowych Re>100 może powodować ślady płynięcia"]
        else:
            recommendations = ["Przepływ laminarny - typowy dla przetwórstwa polimerów"]
    else:
        if reynolds > 4000:
            recommendations = ["Przepływ turbulentny - dobra wymiana ciepła w chłodzeniu"]
        else:
            recommendations = ["Rozważ zwiększenie prędkości dla lepszego chłodzenia"]

    return {
        "status": "success",
        "reynolds_number": round(reynolds, 1),
        "flow_regime": flow_regime,
        "regime_description": regime_description,
        "critical_velocity_mm_s": round(critical_velocity, 1),
        "fluid_properties": {
            "density_kg_m3": density,
            "dynamic_viscosity_Pa_s": dynamic_viscosity,
            "kinematic_viscosity_m2_s": kinematic_viscosity
        },
        "inputs": {
            "flow_velocity_mm_s": flow_velocity,
            "channel_diameter_mm": channel_diameter,
            "material": material
        },
        "recommendations": recommendations,
        "recommendation_pl": f"Re = {round(reynolds, 0)} - przepływ {flow_regime.lower()}"
    }


@tool
def calculate_flow_path(
    part_length: float,
    part_width: float,
    wall_thickness: float,
    gate_location: str = "center",
    num_gates: int = 1
) -> Dict[str, Any]:
    """
    Calculate optimal flow path and gate placement.

    Use this tool to analyze filling patterns and
    determine optimal gate locations.

    Args:
        part_length: Part length in mm
        part_width: Part width in mm
        wall_thickness: Wall thickness in mm
        gate_location: Gate position - 'center', 'edge', 'corner' (default 'center')
        num_gates: Number of gates (default 1)

    Returns:
        Flow path analysis with gate recommendations.

    Example:
        calculate_flow_path(200, 100, 2.5, "edge", 2)
    """
    # Calculate max flow length based on gate location
    if gate_location.lower() == "center":
        # Flow from center to corners
        max_flow_length = math.sqrt(part_length**2 + part_width**2) / 2
        balanced = True
    elif gate_location.lower() == "edge":
        # Flow from one edge
        max_flow_length = max(part_length, part_width)
        balanced = False
    elif gate_location.lower() == "corner":
        # Flow from corner (worst case)
        max_flow_length = math.sqrt(part_length**2 + part_width**2)
        balanced = False
    else:
        max_flow_length = max(part_length, part_width)
        balanced = False

    # Adjust for multiple gates
    if num_gates > 1:
        max_flow_length = max_flow_length / math.sqrt(num_gates)

    # Flow ratio
    flow_ratio = max_flow_length / wall_thickness

    # Feasibility classification
    if flow_ratio < 80:
        feasibility = "Bardzo łatwe"
        color = "green"
    elif flow_ratio < 150:
        feasibility = "Łatwe"
        color = "green"
    elif flow_ratio < 200:
        feasibility = "Standardowe"
        color = "yellow"
    elif flow_ratio < 300:
        feasibility = "Trudne"
        color = "orange"
    else:
        feasibility = "Bardzo trudne"
        color = "red"

    # Recommended number of gates
    if flow_ratio > 250:
        recommended_gates = max(2, int(flow_ratio / 150) + 1)
    elif flow_ratio > 150:
        recommended_gates = max(1, int(flow_ratio / 150))
    else:
        recommended_gates = 1

    # Estimated fill time (rough approximation)
    avg_velocity = 100  # mm/s typical
    fill_time = max_flow_length / avg_velocity

    # Weld line risk
    weld_line_risk = "Wysoki" if num_gates > 1 else "Niski"

    warnings = []
    recommendations = []

    if flow_ratio > 200:
        warnings.append("Wysoki stosunek drogi płynięcia")
        if num_gates < recommended_gates:
            recommendations.append(f"Zwiększ liczbę wlewów do {recommended_gates}")
    if not balanced and num_gates == 1:
        warnings.append("Niezbalansowane wypełnianie")
        recommendations.append("Rozważ wlew centralny lub kaskadowy")
    if num_gates > 2:
        warnings.append("Wiele wlewów = wiele linii łączenia")
        recommendations.append("Zoptymalizuj pozycje wlewów dla minimalizacji widocznych linii")

    recommendations.append(f"Optymalna lokalizacja wlewu: "
                          f"{'środek' if recommended_gates == 1 else 'rozmieszczone równomiernie'}")

    return {
        "status": "success",
        "max_flow_length_mm": round(max_flow_length, 1),
        "flow_ratio": round(flow_ratio, 1),
        "feasibility": feasibility,
        "is_balanced": balanced,
        "fill_time_estimate_s": round(fill_time, 2),
        "gate_analysis": {
            "current_gates": num_gates,
            "recommended_gates": recommended_gates,
            "current_location": gate_location,
            "weld_line_risk": weld_line_risk
        },
        "flow_pattern": {
            "part_dimensions": f"{part_length} × {part_width} mm",
            "wall_thickness_mm": wall_thickness
        },
        "inputs": {
            "part_length_mm": part_length,
            "part_width_mm": part_width,
            "wall_thickness_mm": wall_thickness,
            "gate_location": gate_location,
            "num_gates": num_gates
        },
        "warnings": warnings,
        "recommendations": recommendations,
        "recommendation_pl": f"L/t = {round(flow_ratio, 0)} ({feasibility}), "
                            f"zalecane wlewy: {recommended_gates}"
    }


@tool
def calculate_runner_diameter(
    part_weight: float,
    runner_length: float,
    num_cavities: int = 1,
    material: str = "PP",
    runner_type: str = "round"
) -> Dict[str, Any]:
    """
    Calculate optimal runner diameter for balanced filling.

    Use this tool to determine proper runner sizing
    for efficient material distribution.

    Args:
        part_weight: Single part weight in grams
        runner_length: Total runner length to cavity in mm
        num_cavities: Number of cavities (default 1)
        material: Material type
        runner_type: Runner cross-section - 'round', 'trapezoidal', 'half_round'

    Returns:
        Runner sizing with pressure drop analysis.

    Example:
        calculate_runner_diameter(35, 80, 4, "PA66_GF30", "round")
    """
    # Base diameter calculation (empirical formula)
    # D = k × ∜(W × L × n)
    k_factor = 0.25  # Empirical constant

    total_weight = part_weight * num_cavities
    base_diameter = k_factor * (total_weight * runner_length * num_cavities) ** 0.25

    # Material adjustment (high viscosity = larger runner)
    mat_key = material.upper().replace("-", "_").replace(" ", "_")
    props = MATERIAL_VISCOSITY.get(mat_key, {"viscosity": 300})
    viscosity_factor = (props["viscosity"] / 300) ** 0.25

    adjusted_diameter = base_diameter * viscosity_factor

    # Runner type efficiency factor
    type_factors = {
        "round": 1.0,
        "trapezoidal": 1.15,
        "half_round": 1.20,
        "rectangular": 1.25
    }
    type_factor = type_factors.get(runner_type.lower(), 1.0)

    optimal_diameter = adjusted_diameter * type_factor

    # Standard sizes (round up to nearest 0.5mm)
    standard_diameter = math.ceil(optimal_diameter * 2) / 2
    standard_diameter = max(3.0, min(standard_diameter, 12.0))  # Clamp to 3-12mm

    # Calculate runner volume and weight
    if runner_type.lower() == "round":
        runner_area = math.pi * (standard_diameter / 2) ** 2
    else:
        runner_area = standard_diameter ** 2 * 0.75  # Approximate for non-round

    runner_volume = runner_area * runner_length / 1000  # cm³

    # Estimate runner weight (assume density ~1.0)
    runner_weight = runner_volume * 1.05  # g

    # Runner percentage
    runner_percentage = (runner_weight / (total_weight + runner_weight)) * 100

    # Pressure drop estimation
    # ΔP ∝ L / D⁴ for round runners
    pressure_factor = runner_length / (standard_diameter ** 4)
    relative_pressure_drop = pressure_factor * 0.001  # Normalized

    warnings = []
    recommendations = []

    if runner_percentage > 20:
        warnings.append("Wysoki udział kanałów wlewowych")
        recommendations.append("Rozważ gorący kanał dla zmniejszenia odpadu")
    if standard_diameter > 10:
        warnings.append("Duża średnica kanału - długi czas chłodzenia")
    if standard_diameter < 4:
        recommendations.append("Mała średnica - sprawdź wypełnianie przy wysokich prędkościach")

    recommendations.append("Dla form wielogniazdowych zapewnij balans przepływu")

    return {
        "status": "success",
        "optimal_diameter_mm": round(optimal_diameter, 2),
        "standard_diameter_mm": standard_diameter,
        "runner_geometry": {
            "type": runner_type,
            "cross_section_mm2": round(runner_area, 2),
            "length_mm": runner_length,
            "volume_cm3": round(runner_volume, 2)
        },
        "material_usage": {
            "runner_weight_g": round(runner_weight, 1),
            "runner_percentage": round(runner_percentage, 1),
            "total_shot_g": round(total_weight + runner_weight, 1)
        },
        "inputs": {
            "part_weight_g": part_weight,
            "runner_length_mm": runner_length,
            "num_cavities": num_cavities,
            "material": material
        },
        "warnings": warnings,
        "recommendations": recommendations,
        "recommendation_pl": f"Średnica kanału: {standard_diameter} mm "
                            f"(odpad: {round(runner_percentage, 1)}%)"
    }


# =============================================================================
# TOOL LIST EXPORT
# =============================================================================

FLOW_TOOLS = [
    calculate_filling_pressure,
    calculate_reynolds_number,
    calculate_flow_path,
    calculate_runner_diameter,
]
