"""
Thermal Calculation Tools.

LangChain tools for thermal calculations in injection molding.
"""

import math
from typing import Optional, Dict, Any
from langchain_core.tools import tool


# =============================================================================
# MATERIAL THERMAL DATA
# =============================================================================

MATERIAL_THERMAL_DATA = {
    "PA66": {"cp": 2.0, "rho": 1.14, "k": 0.25, "t_melt": 270, "h_fusion": 55},
    "PA66_GF30": {"cp": 1.5, "rho": 1.35, "k": 0.35, "t_melt": 285, "h_fusion": 40},
    "PA6": {"cp": 2.1, "rho": 1.13, "k": 0.24, "t_melt": 250, "h_fusion": 50},
    "PP": {"cp": 2.0, "rho": 0.91, "k": 0.22, "t_melt": 230, "h_fusion": 90},
    "PE": {"cp": 2.3, "rho": 0.95, "k": 0.33, "t_melt": 220, "h_fusion": 120},
    "ABS": {"cp": 1.4, "rho": 1.05, "k": 0.17, "t_melt": 240, "h_fusion": 0},
    "PC": {"cp": 1.2, "rho": 1.20, "k": 0.20, "t_melt": 300, "h_fusion": 0},
    "POM": {"cp": 1.5, "rho": 1.41, "k": 0.31, "t_melt": 205, "h_fusion": 70},
    "PBT": {"cp": 1.3, "rho": 1.31, "k": 0.22, "t_melt": 250, "h_fusion": 45},
    "PS": {"cp": 1.3, "rho": 1.05, "k": 0.14, "t_melt": 220, "h_fusion": 0},
}


# =============================================================================
# TOOLS
# =============================================================================

@tool
def calculate_heating_power(
    barrel_volume: float,
    material: str = "PP",
    heating_time: float = 45,
    ambient_temp: float = 25
) -> Dict[str, Any]:
    """
    Calculate required barrel heating power.

    Use this tool to determine heating power needed to bring
    the barrel and material to processing temperature.

    Args:
        barrel_volume: Barrel/plasticizing unit volume in cm³
        material: Material type for thermal properties
        heating_time: Target heating time in minutes (default 45)
        ambient_temp: Starting ambient temperature in °C (default 25)

    Returns:
        Heating power requirements with zone recommendations.

    Example:
        calculate_heating_power(500, "PA66_GF30", 60, 20)
    """
    mat_key = material.upper().replace("-", "_").replace(" ", "_")
    props = MATERIAL_THERMAL_DATA.get(mat_key, MATERIAL_THERMAL_DATA["PP"])

    t_melt = props["t_melt"]
    cp = props["cp"]  # kJ/(kg·K)
    rho = props["rho"]  # g/cm³
    h_fusion = props.get("h_fusion", 0)  # kJ/kg

    # Mass of material in barrel
    mass_kg = barrel_volume * rho / 1000

    # Steel barrel mass estimate (barrel ≈ 3× material mass)
    barrel_steel_mass = mass_kg * 3
    cp_steel = 0.5  # kJ/(kg·K)

    # Heat required for material
    delta_T = t_melt - ambient_temp
    Q_material = mass_kg * cp * delta_T + mass_kg * h_fusion  # kJ

    # Heat required for barrel steel
    Q_barrel = barrel_steel_mass * cp_steel * delta_T  # kJ

    # Total heat with losses (30% losses)
    Q_total = (Q_material + Q_barrel) * 1.3

    # Power required
    heating_time_s = heating_time * 60
    power_kW = Q_total / heating_time_s

    # Zone recommendations (typical 3-5 zones)
    zones = 4
    power_per_zone = power_kW / zones

    # Heater band sizing
    heater_band_power = power_per_zone * 1.2  # 20% safety margin

    warnings = []
    recommendations = []

    if heating_time < 30:
        warnings.append("Krótki czas nagrzewania - wysokie obciążenie grzałek")
    if power_kW > 20:
        recommendations.append("Rozważ stopniowe nagrzewanie strefami")

    recommendations.append(f"Zalecana moc grzałek na strefę: {round(heater_band_power, 1)} kW")

    return {
        "status": "success",
        "total_heating_power_kW": round(power_kW, 2),
        "power_per_zone_kW": round(power_per_zone, 2),
        "recommended_heater_power_kW": round(heater_band_power, 2),
        "heat_breakdown": {
            "material_heat_kJ": round(Q_material, 1),
            "barrel_heat_kJ": round(Q_barrel, 1),
            "losses_kJ": round((Q_material + Q_barrel) * 0.3, 1),
            "total_heat_kJ": round(Q_total, 1)
        },
        "zones_recommended": zones,
        "inputs": {
            "barrel_volume_cm3": barrel_volume,
            "material": material,
            "heating_time_min": heating_time,
            "target_temp_C": t_melt
        },
        "warnings": warnings,
        "recommendations": recommendations,
        "recommendation_pl": f"Wymagana całkowita moc grzania: {round(power_kW, 1)} kW "
                            f"({zones} strefy po {round(power_per_zone, 1)} kW)"
    }


@tool
def calculate_cooling_power(
    part_weight: float,
    material: str = "PP",
    cycle_time: float = 30,
    num_cavities: int = 1,
    mold_temp: float = 60
) -> Dict[str, Any]:
    """
    Calculate cooling power required for the mold.

    Use this tool to determine the heat that must be removed
    from the mold during each cycle.

    Args:
        part_weight: Single part weight in grams
        material: Material type for thermal properties
        cycle_time: Cycle time in seconds (default 30)
        num_cavities: Number of cavities (default 1)
        mold_temp: Target mold temperature in °C (default 60)

    Returns:
        Cooling power requirements for mold temperature control.

    Example:
        calculate_cooling_power(50, "PA66_GF30", 25, 4, 80)
    """
    mat_key = material.upper().replace("-", "_").replace(" ", "_")
    props = MATERIAL_THERMAL_DATA.get(mat_key, MATERIAL_THERMAL_DATA["PP"])

    t_melt = props["t_melt"]
    cp = props["cp"]  # kJ/(kg·K)
    h_fusion = props.get("h_fusion", 0)  # kJ/kg

    # Total shot weight
    total_weight_kg = part_weight * num_cavities / 1000

    # Heat to remove per cycle
    delta_T = t_melt - mold_temp
    Q_sensible = total_weight_kg * cp * delta_T  # kJ
    Q_latent = total_weight_kg * h_fusion  # kJ
    Q_total = Q_sensible + Q_latent  # kJ per cycle

    # Cooling power (with 20% safety margin)
    cycles_per_hour = 3600 / cycle_time
    cooling_power_kW = Q_total * cycles_per_hour / 3600 * 1.2

    # Water flow estimation
    # Q = m × cp × ΔT, assuming ΔT water = 5°C
    cp_water = 4.18  # kJ/(kg·K)
    delta_T_water = 5  # °C
    water_flow_kg_s = cooling_power_kW / (cp_water * delta_T_water)
    water_flow_l_min = water_flow_kg_s * 60

    # Chiller capacity recommendation
    chiller_capacity = cooling_power_kW * 1.5  # 50% margin

    warnings = []
    recommendations = []

    if cooling_power_kW > 10:
        warnings.append("Wysokie zapotrzebowanie na chłodzenie")
        recommendations.append("Rozważ chłodzenie konforemne")
    if mold_temp > 100:
        recommendations.append("Przy wysokiej temp. formy rozważ olej termalny")

    return {
        "status": "success",
        "cooling_power_kW": round(cooling_power_kW, 2),
        "heat_per_cycle_kJ": round(Q_total, 2),
        "heat_breakdown": {
            "sensible_heat_kJ": round(Q_sensible, 2),
            "latent_heat_kJ": round(Q_latent, 2)
        },
        "water_requirements": {
            "flow_rate_l_min": round(water_flow_l_min, 1),
            "delta_T_C": delta_T_water
        },
        "chiller_recommendation": {
            "capacity_kW": round(chiller_capacity, 1),
            "capacity_kcal_h": round(chiller_capacity * 860, 0)
        },
        "inputs": {
            "part_weight_g": part_weight,
            "num_cavities": num_cavities,
            "cycle_time_s": cycle_time,
            "mold_temp_C": mold_temp,
            "material": material
        },
        "warnings": warnings,
        "recommendations": recommendations,
        "recommendation_pl": f"Wymagana moc chłodzenia: {round(cooling_power_kW, 1)} kW, "
                            f"przepływ wody: {round(water_flow_l_min, 1)} l/min"
    }


@tool
def calculate_cooling_flow_rate(
    cooling_power: float,
    inlet_temp: float = 12,
    outlet_temp: float = 18,
    channel_diameter: float = 8
) -> Dict[str, Any]:
    """
    Calculate cooling water flow rate for given heat load.

    Use this tool to determine water flow requirements
    based on cooling power and temperature difference.

    Args:
        cooling_power: Heat to remove in kW
        inlet_temp: Cooling water inlet temperature in °C (default 12)
        outlet_temp: Desired outlet temperature in °C (default 18)
        channel_diameter: Cooling channel diameter in mm (default 8)

    Returns:
        Flow rate calculations with velocity recommendations.

    Example:
        calculate_cooling_flow_rate(5.5, 15, 20, 10)
    """
    # Temperature difference
    delta_T = outlet_temp - inlet_temp
    if delta_T <= 0:
        return {
            "status": "error",
            "message": "Temperatura wylotowa musi być wyższa od wlotowej"
        }

    # Water properties
    cp_water = 4.18  # kJ/(kg·K)
    rho_water = 1.0  # kg/L

    # Mass flow rate
    mass_flow_kg_s = cooling_power / (cp_water * delta_T)
    volume_flow_l_min = mass_flow_kg_s * 60 / rho_water
    volume_flow_l_s = mass_flow_kg_s / rho_water

    # Flow velocity in channel
    channel_area_mm2 = math.pi * (channel_diameter / 2) ** 2
    channel_area_m2 = channel_area_mm2 / 1e6
    velocity_m_s = (volume_flow_l_s / 1000) / channel_area_m2

    # Reynolds number for turbulent flow check
    kinematic_viscosity = 1e-6  # m²/s for water at ~15°C
    Re = velocity_m_s * (channel_diameter / 1000) / kinematic_viscosity

    # Pressure drop estimation (simplified Darcy-Weisbach)
    # Assume 1m channel length, friction factor ~0.02
    f = 0.02
    L = 1.0  # m
    pressure_drop_per_m = f * (L / (channel_diameter / 1000)) * (rho_water * 1000 * velocity_m_s ** 2) / 2
    pressure_drop_bar = pressure_drop_per_m / 1e5

    warnings = []
    recommendations = []

    if velocity_m_s < 1.0:
        warnings.append("Niska prędkość przepływu - ryzyko osadzania")
    if velocity_m_s > 3.0:
        warnings.append("Wysoka prędkość - zwiększone straty ciśnienia")
    if Re < 4000:
        recommendations.append("Przepływ laminarny - mniejsza wymiana ciepła")
    else:
        recommendations.append("Przepływ turbulentny - dobra wymiana ciepła")

    # Optimal velocity range
    if 1.5 <= velocity_m_s <= 2.5:
        flow_quality = "Optymalna"
    elif 1.0 <= velocity_m_s <= 3.0:
        flow_quality = "Akceptowalna"
    else:
        flow_quality = "Do korekty"

    return {
        "status": "success",
        "flow_rate_l_min": round(volume_flow_l_min, 1),
        "flow_rate_l_s": round(volume_flow_l_s, 3),
        "mass_flow_kg_s": round(mass_flow_kg_s, 3),
        "flow_velocity_m_s": round(velocity_m_s, 2),
        "reynolds_number": round(Re, 0),
        "flow_regime": "Turbulentny" if Re > 4000 else "Laminarny/przejściowy",
        "flow_quality": flow_quality,
        "pressure_drop_bar_per_m": round(pressure_drop_bar, 3),
        "inputs": {
            "cooling_power_kW": cooling_power,
            "inlet_temp_C": inlet_temp,
            "outlet_temp_C": outlet_temp,
            "delta_T_C": delta_T,
            "channel_diameter_mm": channel_diameter
        },
        "warnings": warnings,
        "recommendations": recommendations,
        "recommendation_pl": f"Przepływ: {round(volume_flow_l_min, 1)} l/min, "
                            f"prędkość: {round(velocity_m_s, 2)} m/s ({flow_quality})"
    }


@tool
def calculate_heat_removal(
    shot_weight: float,
    material: str = "PP",
    melt_temp: float = 230,
    mold_temp: float = 40,
    cycle_time: float = 30
) -> Dict[str, Any]:
    """
    Calculate total heat removal from shot to mold.

    Use this tool to determine how much heat must be
    transferred from the plastic to the mold.

    Args:
        shot_weight: Total shot weight in grams (parts + runner)
        material: Material type
        melt_temp: Melt temperature in °C (default 230)
        mold_temp: Mold surface temperature in °C (default 40)
        cycle_time: Cycle time in seconds (default 30)

    Returns:
        Heat removal breakdown and rate.

    Example:
        calculate_heat_removal(120, "PA66", 280, 80, 35)
    """
    mat_key = material.upper().replace("-", "_").replace(" ", "_")
    props = MATERIAL_THERMAL_DATA.get(mat_key, MATERIAL_THERMAL_DATA["PP"])

    cp = props["cp"]  # kJ/(kg·K)
    h_fusion = props.get("h_fusion", 0)  # kJ/kg

    mass_kg = shot_weight / 1000

    # Sensible heat (cooling from melt to mold temp)
    delta_T = melt_temp - mold_temp
    Q_sensible = mass_kg * cp * delta_T  # kJ

    # Latent heat (crystallization)
    Q_latent = mass_kg * h_fusion  # kJ

    # Total heat per shot
    Q_total = Q_sensible + Q_latent  # kJ

    # Heat removal rate
    heat_rate_kW = Q_total / cycle_time
    heat_rate_kcal_h = heat_rate_kW * 860

    # Cycles per hour
    cycles_per_hour = 3600 / cycle_time
    hourly_heat_kWh = Q_total * cycles_per_hour / 3600

    recommendations = []

    if Q_latent / Q_total > 0.3:
        recommendations.append("Wysoka ciepła krzepnięcia - rozważ dłuższe chłodzenie")
    if heat_rate_kW > 5:
        recommendations.append("Wysokie obciążenie termiczne - sprawdź wydajność chłodzenia")

    return {
        "status": "success",
        "total_heat_per_shot_kJ": round(Q_total, 2),
        "heat_breakdown": {
            "sensible_heat_kJ": round(Q_sensible, 2),
            "sensible_percent": round(Q_sensible / Q_total * 100, 1),
            "latent_heat_kJ": round(Q_latent, 2),
            "latent_percent": round(Q_latent / Q_total * 100, 1) if Q_total > 0 else 0
        },
        "heat_removal_rate": {
            "rate_kW": round(heat_rate_kW, 3),
            "rate_kcal_h": round(heat_rate_kcal_h, 1)
        },
        "hourly_heat_kWh": round(hourly_heat_kWh, 2),
        "inputs": {
            "shot_weight_g": shot_weight,
            "material": material,
            "melt_temp_C": melt_temp,
            "mold_temp_C": mold_temp,
            "delta_T_C": delta_T,
            "cycle_time_s": cycle_time
        },
        "recommendations": recommendations,
        "recommendation_pl": f"Ciepło do odprowadzenia: {round(Q_total, 1)} kJ/cykl, "
                            f"moc: {round(heat_rate_kW, 2)} kW"
    }


@tool
def calculate_hot_runner_expansion(
    manifold_length: float,
    cold_temp: float = 25,
    operating_temp: float = 280,
    material_type: str = "steel"
) -> Dict[str, Any]:
    """
    Calculate thermal expansion of hot runner manifold.

    Use this tool to determine manifold expansion for
    proper nozzle alignment and stress analysis.

    Args:
        manifold_length: Manifold length in mm
        cold_temp: Cold/assembly temperature in °C (default 25)
        operating_temp: Operating temperature in °C (default 280)
        material_type: Manifold material - steel, h13, beryllium_copper (default steel)

    Returns:
        Thermal expansion calculations for hot runner design.

    Example:
        calculate_hot_runner_expansion(400, 20, 300, "h13")
    """
    # Thermal expansion coefficients (1/°C × 10^-6)
    expansion_coefficients = {
        "steel": 12.0,
        "h13": 11.5,
        "stainless": 16.0,
        "beryllium_copper": 17.0,
        "aluminum": 23.0
    }

    mat_type = material_type.lower().replace(" ", "_")
    alpha = expansion_coefficients.get(mat_type, 12.0)

    # Temperature change
    delta_T = operating_temp - cold_temp

    # Linear expansion: ΔL = L × α × ΔT
    expansion_mm = manifold_length * (alpha * 1e-6) * delta_T

    # Per meter expansion
    expansion_per_meter = 1000 * (alpha * 1e-6) * delta_T

    # Percentage expansion
    expansion_percent = (expansion_mm / manifold_length) * 100

    # Nozzle offset recommendation (from center)
    nozzle_offset = expansion_mm / 2

    # Stress if constrained (rough estimate)
    E_steel = 200000  # MPa
    thermal_stress = E_steel * (alpha * 1e-6) * delta_T

    warnings = []
    recommendations = []

    if expansion_mm > 1.0:
        warnings.append("Znacząca rozszerzalność - zapewnić luz montażowy")
    if thermal_stress > 100:
        recommendations.append("Rozważ kompensatory rozszerzalności termicznej")

    recommendations.append(f"Przewidzieć luz {round(expansion_mm + 0.1, 2)} mm na rozszerzalność")

    return {
        "status": "success",
        "total_expansion_mm": round(expansion_mm, 3),
        "expansion_per_meter_mm": round(expansion_per_meter, 2),
        "expansion_percent": round(expansion_percent, 4),
        "nozzle_offset_mm": round(nozzle_offset, 3),
        "thermal_stress_MPa": round(thermal_stress, 1),
        "expansion_coefficient": alpha,
        "inputs": {
            "manifold_length_mm": manifold_length,
            "cold_temp_C": cold_temp,
            "operating_temp_C": operating_temp,
            "delta_T_C": delta_T,
            "material_type": material_type
        },
        "formula": "ΔL = L × α × ΔT",
        "warnings": warnings,
        "recommendations": recommendations,
        "recommendation_pl": f"Rozszerzalność kolektora: {round(expansion_mm, 2)} mm, "
                            f"offset dysz: ±{round(nozzle_offset, 2)} mm"
    }


# =============================================================================
# TOOL LIST EXPORT
# =============================================================================

THERMAL_TOOLS = [
    calculate_heating_power,
    calculate_cooling_power,
    calculate_cooling_flow_rate,
    calculate_heat_removal,
    calculate_hot_runner_expansion,
]
