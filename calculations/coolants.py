"""
Coolants Database.

Properties of mold coolants for injection mold cooling system design.
Source: Injection Mold Design Engineering, Appendix C
"""

from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from enum import Enum
import math


class CoolantType(str, Enum):
    """Types of mold coolants."""
    WATER = "water"
    ETHYLENE_GLYCOL = "ethylene_glycol"
    OIL = "oil"


@dataclass
class Coolant:
    """Coolant properties."""
    name: str
    coolant_type: CoolantType
    formulation: str
    description: str
    cost_per_liter: float
    temp_min: float  # °C
    temp_max: float  # °C
    density: float  # kg/m³
    specific_heat: float  # J/kg°C
    thermal_conductivity: float  # W/m°C
    thermal_diffusivity: float  # m²/s
    viscosity_50c: float  # Pa·s
    viscosity_100c: float  # Pa·s
    
    @property
    def cooling_efficiency(self) -> str:
        """Relative cooling efficiency rating."""
        # Based on thermal conductivity and specific heat
        efficiency = self.thermal_conductivity * self.specific_heat / 1000
        if efficiency > 2000:
            return "excellent"
        elif efficiency > 500:
            return "good"
        else:
            return "moderate"
    
    def get_viscosity(self, temperature: float) -> float:
        """
        Estimate viscosity at given temperature.
        
        Uses linear interpolation between 50°C and 100°C data points.
        """
        if temperature <= 50:
            return self.viscosity_50c
        elif temperature >= 100:
            return self.viscosity_100c
        else:
            # Linear interpolation
            t_ratio = (temperature - 50) / 50
            return self.viscosity_50c + t_ratio * (self.viscosity_100c - self.viscosity_50c)
    
    def in_temperature_range(self, temperature: float) -> bool:
        """Check if coolant is suitable for given temperature."""
        return self.temp_min <= temperature <= self.temp_max


# =============================================================================
# COOLANTS DATABASE
# Source: Injection Mold Design Engineering, Appendix C
# =============================================================================

COOLANTS: Dict[CoolantType, Coolant] = {
    CoolantType.WATER: Coolant(
        name="Water",
        coolant_type=CoolantType.WATER,
        formulation="100% H₂O",
        description="Typical plant water, possibly contaminated with corroded metals",
        cost_per_liter=0.0,
        temp_min=1,
        temp_max=100,
        density=1000,
        specific_heat=4187,
        thermal_conductivity=0.6,
        thermal_diffusivity=1.43e-07,
        viscosity_50c=0.0010,
        viscosity_100c=0.0002
    ),
    CoolantType.ETHYLENE_GLYCOL: Coolant(
        name="Ethylene Glycol",
        coolant_type=CoolantType.ETHYLENE_GLYCOL,
        formulation="100% C₂H₆O₂",
        description="Undiluted ethylene glycol with corrosion inhibitors",
        cost_per_liter=7.0,
        temp_min=-56,
        temp_max=134,
        density=800,
        specific_heat=2261,
        thermal_conductivity=0.18,
        thermal_diffusivity=9.95e-08,
        viscosity_50c=4.8,
        viscosity_100c=3.4
    ),
    CoolantType.OIL: Coolant(
        name="Oil (ISO 32)",
        coolant_type=CoolantType.OIL,
        formulation="(CH₄)ₙ",
        description="ISO grade 32 oil, lower viscosity oil for circulating systems",
        cost_per_liter=3.0,
        temp_min=32,
        temp_max=288,
        density=900,
        specific_heat=1842,
        thermal_conductivity=0.16,
        thermal_diffusivity=9.65e-08,
        viscosity_50c=23.5,
        viscosity_100c=4.6
    )
}


# =============================================================================
# QUERY FUNCTIONS
# =============================================================================

def get_coolant(coolant_type: CoolantType) -> Coolant:
    """Get coolant by type."""
    return COOLANTS[coolant_type]


def get_coolant_by_name(name: str) -> Optional[Coolant]:
    """Get coolant by name string."""
    name_lower = name.lower()
    
    if "water" in name_lower:
        return COOLANTS[CoolantType.WATER]
    elif "glycol" in name_lower or "ethylene" in name_lower:
        return COOLANTS[CoolantType.ETHYLENE_GLYCOL]
    elif "oil" in name_lower:
        return COOLANTS[CoolantType.OIL]
    
    return None


def select_coolant(
    mold_temperature: float,
    requires_sub_zero: bool = False,
    requires_high_temp: bool = False,
    minimize_cost: bool = True
) -> Dict[str, Any]:
    """
    Select appropriate coolant for mold temperature.
    
    Args:
        mold_temperature: Required mold temperature in °C
        requires_sub_zero: Need sub-zero cooling capability
        requires_high_temp: Need >100°C capability
        minimize_cost: Prefer lower cost options
    
    Returns:
        Recommended coolant with reasoning
    """
    
    candidates = []
    
    for coolant_type, coolant in COOLANTS.items():
        score = 50
        reasons = []
        suitable = True
        
        # Temperature range check
        if not coolant.in_temperature_range(mold_temperature):
            suitable = False
            reasons.append(f"Outside temp range ({coolant.temp_min}°C to {coolant.temp_max}°C)")
        else:
            score += 20
            reasons.append(f"Temp {mold_temperature}°C within range")
        
        # Sub-zero requirement
        if requires_sub_zero:
            if coolant.temp_min < 0:
                score += 30
                reasons.append(f"Sub-zero capable (min {coolant.temp_min}°C)")
            else:
                suitable = False
                reasons.append("Cannot achieve sub-zero temperatures")
        
        # High-temp requirement
        if requires_high_temp:
            if coolant.temp_max > 100:
                score += 30
                reasons.append(f"High-temp capable (max {coolant.temp_max}°C)")
            else:
                suitable = False
                reasons.append("Cannot achieve >100°C")
        
        # Cost scoring
        if minimize_cost:
            if coolant.cost_per_liter == 0:
                score += 20
                reasons.append("Zero material cost")
            elif coolant.cost_per_liter < 5:
                score += 10
                reasons.append("Low material cost")
        
        # Cooling efficiency
        if coolant.cooling_efficiency == "excellent":
            score += 25
            reasons.append("Excellent cooling efficiency")
        elif coolant.cooling_efficiency == "good":
            score += 15
            reasons.append("Good cooling efficiency")
        
        # Viscosity (lower is better for flow)
        viscosity = coolant.get_viscosity(mold_temperature)
        if viscosity < 0.01:
            score += 15
            reasons.append(f"Low viscosity ({viscosity:.4f} Pa·s)")
        
        if suitable:
            candidates.append({
                "coolant": coolant.name,
                "type": coolant_type.value,
                "score": score,
                "reasons": reasons,
                "temp_range": f"{coolant.temp_min}°C to {coolant.temp_max}°C",
                "cost_per_liter": coolant.cost_per_liter,
                "efficiency": coolant.cooling_efficiency,
                "viscosity_at_temp": round(viscosity, 4)
            })
    
    # Sort by score
    candidates.sort(key=lambda x: x["score"], reverse=True)
    
    if candidates:
        return {
            "recommended": candidates[0],
            "alternatives": candidates[1:],
            "mold_temperature": mold_temperature
        }
    else:
        return {
            "error": "No suitable coolant found",
            "mold_temperature": mold_temperature,
            "suggestion": "Consider specialized cooling systems for extreme temperatures"
        }


def calculate_coolant_flow_rate(
    heat_to_remove: float,  # Watts
    coolant_type: CoolantType,
    temp_in: float,  # °C
    temp_out: float  # °C
) -> Dict[str, Any]:
    """
    Calculate required coolant flow rate.
    
    Q = m_dot * Cp * ΔT
    m_dot = Q / (Cp * ΔT)
    
    Args:
        heat_to_remove: Heat to remove in Watts (J/s)
        coolant_type: Type of coolant
        temp_in: Coolant inlet temperature °C
        temp_out: Coolant outlet temperature °C
    
    Returns:
        Required flow rate and related parameters
    """
    
    coolant = COOLANTS[coolant_type]
    
    delta_t = temp_out - temp_in
    
    if delta_t <= 0:
        return {"error": "Outlet temperature must be higher than inlet"}
    
    # Mass flow rate: m_dot = Q / (Cp * ΔT) [kg/s]
    mass_flow_rate = heat_to_remove / (coolant.specific_heat * delta_t)
    
    # Volumetric flow rate: V_dot = m_dot / density [m³/s]
    volumetric_flow_rate_m3s = mass_flow_rate / coolant.density
    volumetric_flow_rate_lpm = volumetric_flow_rate_m3s * 60000  # L/min
    
    # Reynolds number estimate for typical 10mm channel
    channel_diameter = 0.010  # m (10mm typical)
    avg_temp = (temp_in + temp_out) / 2
    viscosity = coolant.get_viscosity(avg_temp)
    
    velocity = volumetric_flow_rate_m3s / (math.pi * (channel_diameter/2)**2)
    reynolds = coolant.density * velocity * channel_diameter / viscosity
    
    flow_regime = "turbulent" if reynolds > 4000 else "transitional" if reynolds > 2300 else "laminar"
    
    return {
        "coolant": coolant.name,
        "heat_to_remove_w": heat_to_remove,
        "temp_rise_c": delta_t,
        "mass_flow_rate_kg_s": round(mass_flow_rate, 4),
        "volumetric_flow_rate_lpm": round(volumetric_flow_rate_lpm, 2),
        "velocity_m_s": round(velocity, 2),
        "reynolds_number": round(reynolds, 0),
        "flow_regime": flow_regime,
        "recommendation": "Turbulent flow (Re > 4000) recommended for best heat transfer"
    }


def compare_coolants(mold_temperature: float = 50) -> List[Dict[str, Any]]:
    """
    Compare all coolants at given temperature.
    
    Args:
        mold_temperature: Operating temperature for comparison
    
    Returns:
        Comparison table of all coolants
    """
    
    comparison = []
    
    for coolant_type, coolant in COOLANTS.items():
        suitable = coolant.in_temperature_range(mold_temperature)
        viscosity = coolant.get_viscosity(mold_temperature) if suitable else None
        
        comparison.append({
            "coolant": coolant.name,
            "type": coolant_type.value,
            "suitable_at_temp": suitable,
            "temp_range": f"{coolant.temp_min}°C - {coolant.temp_max}°C",
            "thermal_conductivity": coolant.thermal_conductivity,
            "specific_heat": coolant.specific_heat,
            "density": coolant.density,
            "viscosity_at_temp": round(viscosity, 4) if viscosity else "N/A",
            "cost_per_liter": coolant.cost_per_liter,
            "efficiency": coolant.cooling_efficiency
        })
    
    return comparison
