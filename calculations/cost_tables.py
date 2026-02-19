"""
Cost Estimation Tables.

Coefficient tables for mold cost estimation.
Source: Injection Mold Design Engineering, Chapter 3
"""

from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from enum import Enum


# =============================================================================
# TABLE 3.2 - MOLD MAINTENANCE COEFFICIENT
# =============================================================================

class MoldMaterialType(str, Enum):
    """Mold material types for maintenance calculation."""
    ALUMINUM = "aluminum"
    P20 = "p20"
    H13 = "h13"


class PlasticType(str, Enum):
    """Plastic types affecting mold wear."""
    THERMOPLASTIC = "thermoplastic"
    THERMOSET = "thermoset"


MAINTENANCE_COEFFICIENTS: Dict[str, Dict[str, float]] = {
    # Mold material -> Plastic type -> Coefficient
    "aluminum": {"thermoplastic": 0.25, "thermoset": 0.50},
    "p20": {"thermoplastic": 0.30, "thermoset": 0.60},
    "h13": {"thermoplastic": 0.02, "thermoset": 0.04},
}


def get_maintenance_coefficient(
    mold_material: str,
    plastic_type: str = "thermoplastic"
) -> float:
    """
    Get mold maintenance coefficient.
    
    Args:
        mold_material: Mold material (aluminum, p20, h13)
        plastic_type: thermoplastic or thermoset
    
    Returns:
        Maintenance coefficient (multiplier for mold cost)
    """
    mat = mold_material.lower().replace("-", "").replace(" ", "")
    ptype = plastic_type.lower()
    
    if mat in MAINTENANCE_COEFFICIENTS:
        return MAINTENANCE_COEFFICIENTS[mat].get(ptype, 0.30)
    
    # Default P20 thermoplastic
    return 0.30


# =============================================================================
# TABLE 3.3 - MATERIAL WASTE COEFFICIENT
# =============================================================================

class FeedSystemType(str, Enum):
    """Feed system types affecting material waste."""
    COLD_RUNNER = "cold_runner"
    HOT_RUNNER_THERMAL = "hot_runner_thermal"
    HOT_RUNNER_VALVE = "hot_runner_valve"


WASTE_COEFFICIENTS: Dict[str, Dict[str, Any]] = {
    "cold_runner": {
        "coefficient": 1.25,
        "waste_percent": 25,
        "notes": "25% waste from runners, sprues, and defects"
    },
    "hot_runner_thermal": {
        "coefficient": 1.05,
        "waste_percent": 5,
        "notes": "5% waste primarily from startup and defects"
    },
    "hot_runner_valve": {
        "coefficient": 1.02,
        "waste_percent": 2,
        "notes": "2% waste - most efficient system"
    },
}


def get_waste_coefficient(feed_system: str) -> float:
    """Get material waste coefficient for feed system type."""
    key = feed_system.lower().replace(" ", "_").replace("-", "_")
    
    if key in WASTE_COEFFICIENTS:
        return WASTE_COEFFICIENTS[key]["coefficient"]
    
    # Default cold runner
    return 1.25


# =============================================================================
# TABLE 3.4 - CYCLE EFFICIENCY COEFFICIENT
# =============================================================================

class MoldingMode(str, Enum):
    """Molding automation levels."""
    MANUAL = "manual"
    SEMI_AUTOMATIC = "semi_automatic"
    FULLY_AUTOMATIC = "fully_automatic"
    ROBOTIC = "robotic"


EFFICIENCY_COEFFICIENTS: Dict[str, Dict[str, Any]] = {
    "manual": {
        "coefficient": 2.0,
        "efficiency_percent": 50,
        "notes": "Manual operation with significant downtime"
    },
    "semi_automatic": {
        "coefficient": 1.5,
        "efficiency_percent": 67,
        "notes": "Operator present but some automation"
    },
    "fully_automatic": {
        "coefficient": 1.2,
        "efficiency_percent": 83,
        "notes": "Fully automated with minimal supervision"
    },
    "robotic": {
        "coefficient": 1.1,
        "efficiency_percent": 91,
        "notes": "Robotic automation with continuous operation"
    },
}


def get_efficiency_coefficient(molding_mode: str) -> float:
    """Get cycle efficiency coefficient for molding mode."""
    key = molding_mode.lower().replace(" ", "_").replace("-", "_")
    
    if key in EFFICIENCY_COEFFICIENTS:
        return EFFICIENCY_COEFFICIENTS[key]["coefficient"]
    
    # Default fully automatic
    return 1.2


# =============================================================================
# TABLE 3.6 - CAVITY DISCOUNT FACTOR (Learning Curve)
# =============================================================================

CAVITY_DISCOUNT_FACTORS: Dict[int, float] = {
    1: 1.00,   # Single cavity - no discount
    2: 0.90,   # 10% discount
    4: 0.85,   # 15% discount
    8: 0.80,   # 20% discount
    16: 0.75,  # 25% discount
}


def get_cavity_discount(num_cavities: int) -> float:
    """
    Get discount factor for multiple cavities (learning curve).
    
    Args:
        num_cavities: Number of identical cavities
    
    Returns:
        Discount factor (0.75-1.0)
    """
    if num_cavities >= 16:
        return 0.75
    elif num_cavities >= 8:
        return 0.80
    elif num_cavities >= 4:
        return 0.85
    elif num_cavities >= 2:
        return 0.90
    else:
        return 1.00


# =============================================================================
# TABLE 3.7 - FINISHING RATES (SPI Standards)
# =============================================================================

FINISHING_RATES: Dict[str, Dict[str, Any]] = {
    # SPI Level -> rate in m²/h and in²/h
    "A1": {"rate_m2_h": 0.0005, "rate_in2_h": 0.775, "description": "#3 diamond polish"},
    "A2": {"rate_m2_h": 0.001, "rate_in2_h": 1.55, "description": "#6 diamond polish"},
    "A3": {"rate_m2_h": 0.002, "rate_in2_h": 3.1, "description": "#15 diamond polish"},
    "B1": {"rate_m2_h": 0.003, "rate_in2_h": 4.65, "description": "#600 grit cloth"},
    "B2": {"rate_m2_h": 0.004, "rate_in2_h": 6.2, "description": "#400 grit cloth"},
    "B3": {"rate_m2_h": 0.006, "rate_in2_h": 9.3, "description": "#320 grit cloth"},
    "C1": {"rate_m2_h": 0.008, "rate_in2_h": 12.4, "description": "#600 stone"},
    "C2": {"rate_m2_h": 0.01, "rate_in2_h": 15.5, "description": "#400 stone"},
    "C3": {"rate_m2_h": 0.012, "rate_in2_h": 18.6, "description": "#320 stone"},
    "D1": {"rate_m2_h": 0.015, "rate_in2_h": 23.25, "description": "#600 oxide blast"},
    "D2": {"rate_m2_h": 0.018, "rate_in2_h": 27.9, "description": "#240 oxide blast"},
    "D3": {"rate_m2_h": 0.02, "rate_in2_h": 31.0, "description": "#24 oxide blast"},
}


def get_finishing_rate(spi_level: str) -> float:
    """
    Get finishing rate in m²/h for SPI level.
    
    Args:
        spi_level: SPI finish level (A1, A2, ... D3)
    
    Returns:
        Finishing rate in m²/h
    """
    key = spi_level.upper().replace("-", "").replace(" ", "")
    
    if key in FINISHING_RATES:
        return FINISHING_RATES[key]["rate_m2_h"]
    
    # Default C3
    return 0.012


def calculate_finishing_time(surface_area_m2: float, spi_level: str) -> float:
    """
    Calculate finishing time for a surface.
    
    Args:
        surface_area_m2: Surface area in m²
        spi_level: SPI finish level
    
    Returns:
        Finishing time in hours
    """
    rate = get_finishing_rate(spi_level)
    return surface_area_m2 / rate


# =============================================================================
# TABLE 3.8 - FEED SYSTEM COST COEFFICIENTS
# =============================================================================

FEED_SYSTEM_COEFFICIENTS: Dict[str, Dict[str, Any]] = {
    "cold_runner_2plate": {
        "cavity_coefficient": 0.0,
        "mold_coefficient": 0.0,
        "notes": "Simple 2-plate cold runner, baseline"
    },
    "cold_runner_3plate": {
        "cavity_coefficient": 0.0,
        "mold_coefficient": 0.3,
        "notes": "3-plate cold runner with auto-degating"
    },
    "hot_runner_thermal": {
        "cavity_coefficient": 0.1,
        "mold_coefficient": 0.5,
        "notes": "Hot runner with thermal gates"
    },
    "hot_runner_valve": {
        "cavity_coefficient": 0.2,
        "mold_coefficient": 0.8,
        "notes": "Hot runner with valve gates"
    },
    "stack_mold_cold": {
        "cavity_coefficient": 0.0,
        "mold_coefficient": 1.5,
        "notes": "Stack mold with cold runners"
    },
    "stack_mold_hot": {
        "cavity_coefficient": 0.2,
        "mold_coefficient": 2.0,
        "notes": "Stack mold with hot runners"
    },
}


# =============================================================================
# TABLE 3.9 - COOLING SYSTEM COST COEFFICIENTS
# =============================================================================

COOLING_SYSTEM_COEFFICIENTS: Dict[str, Dict[str, Any]] = {
    "straight_lines": {
        "cavity_coefficient": 0.0,
        "mold_coefficient": 0.1,
        "notes": "Simple straight cooling lines"
    },
    "baffles": {
        "cavity_coefficient": 0.05,
        "mold_coefficient": 0.15,
        "notes": "Baffled cooling for better flow"
    },
    "bubblers": {
        "cavity_coefficient": 0.1,
        "mold_coefficient": 0.2,
        "notes": "Bubbler tubes for deep cooling"
    },
    "conformal_simple": {
        "cavity_coefficient": 0.3,
        "mold_coefficient": 0.3,
        "notes": "Simple conformal cooling channels"
    },
    "conformal_complex": {
        "cavity_coefficient": 0.5,
        "mold_coefficient": 0.5,
        "notes": "Complex 3D conformal cooling"
    },
}


# =============================================================================
# TABLE 3.10 - EJECTOR SYSTEM COST COEFFICIENTS
# =============================================================================

EJECTOR_SYSTEM_COEFFICIENTS: Dict[str, Dict[str, Any]] = {
    "round_pins": {
        "cavity_coefficient": 0.0,
        "mold_coefficient": 0.0,
        "notes": "Standard round ejector pins"
    },
    "blade_pins": {
        "cavity_coefficient": 0.05,
        "mold_coefficient": 0.05,
        "notes": "Blade ejector pins for ribs"
    },
    "sleeve_ejectors": {
        "cavity_coefficient": 0.1,
        "mold_coefficient": 0.1,
        "notes": "Sleeve ejectors for bosses"
    },
    "stripper_plate": {
        "cavity_coefficient": 0.2,
        "mold_coefficient": 0.3,
        "notes": "Stripper plate ejection"
    },
    "slides": {
        "cavity_coefficient": 0.3,
        "mold_coefficient": 0.4,
        "notes": "Cam-actuated slides for undercuts"
    },
    "lifters": {
        "cavity_coefficient": 0.3,
        "mold_coefficient": 0.4,
        "notes": "Angled lifters for undercuts"
    },
    "actuated_core_pull": {
        "cavity_coefficient": 0.4,
        "mold_coefficient": 0.5,
        "notes": "Hydraulic/pneumatic core pull"
    },
    "reverse_ejection": {
        "cavity_coefficient": 0.5,
        "mold_coefficient": 1.0,
        "notes": "Part stays on core side"
    },
}


# =============================================================================
# TABLE 3.11 - STRUCTURAL SYSTEM COST COEFFICIENTS
# =============================================================================

STRUCTURAL_SYSTEM_COEFFICIENTS: Dict[str, Dict[str, Any]] = {
    "planar_parting": {
        "cavity_coefficient": 0.0,
        "mold_coefficient": 0.0,
        "notes": "Simple flat parting line"
    },
    "stepped_parting": {
        "cavity_coefficient": 0.2,
        "mold_coefficient": 0.0,
        "notes": "Stepped parting surface"
    },
    "contoured_parting": {
        "cavity_coefficient": 0.4,
        "mold_coefficient": 0.2,
        "notes": "3D contoured parting surface"
    },
    "support_pillars": {
        "cavity_coefficient": 0.0,
        "mold_coefficient": 0.1,
        "notes": "Support pillars for large molds"
    },
    "interlocks": {
        "cavity_coefficient": 0.1,
        "mold_coefficient": 0.2,
        "notes": "Interlocks prevent parting shift"
    },
    "split_cavity": {
        "cavity_coefficient": 0.5,
        "mold_coefficient": 1.0,
        "notes": "Split cavity for complex geometry"
    },
}


# =============================================================================
# TABLE 3.12 - OTHER CUSTOMIZATION COEFFICIENTS
# =============================================================================

OTHER_CUSTOMIZATION_COEFFICIENTS: Dict[str, Dict[str, Any]] = {
    "temperature_sensors": {
        "cavity_coefficient": 0.05,
        "mold_coefficient": 0.1,
        "notes": "Thermocouples for monitoring"
    },
    "pressure_sensors": {
        "cavity_coefficient": 0.05,
        "mold_coefficient": 0.1,
        "notes": "Cavity pressure transducers"
    },
    "gas_assist": {
        "cavity_coefficient": 0.2,
        "mold_coefficient": 0.5,
        "notes": "Gas injection for hollow sections"
    },
    "runner_shutoffs": {
        "cavity_coefficient": 0.0,
        "mold_coefficient": 0.1,
        "notes": "Sequential filling shut-offs"
    },
    "dynamic_melt_control": {
        "cavity_coefficient": 0.2,
        "mold_coefficient": 1.0,
        "notes": "Active flow control systems"
    },
    "insert_molding": {
        "cavity_coefficient": 0.4,
        "mold_coefficient": 0.4,
        "notes": "Molding around metal inserts"
    },
    "in_mold_labeling": {
        "cavity_coefficient": 0.4,
        "mold_coefficient": 0.4,
        "notes": "Label insertion system"
    },
    "two_shot": {
        "cavity_coefficient": 2.0,
        "mold_coefficient": 4.0,
        "notes": "Two-shot/two-material molding"
    },
    "three_shot": {
        "cavity_coefficient": 3.0,
        "mold_coefficient": 6.0,
        "notes": "Three-shot molding"
    },
}


# =============================================================================
# MACHINING FACTORS
# =============================================================================

MACHINING_FACTORS: Dict[str, float] = {
    "turning": 1.0,
    "drilling": 1.2,
    "milling": 1.5,
    "grinding": 2.0,
    "edm": 3.0,
    "wire_edm": 2.5,
}


def get_machining_factor(process: str) -> float:
    """Get machining factor for process type."""
    key = process.lower().replace(" ", "_").replace("-", "_")
    return MACHINING_FACTORS.get(key, 1.5)


# =============================================================================
# MACHINE HOURLY RATES
# =============================================================================

# Legacy rates (pre-2024) - kept for reference
MACHINE_RATES_LEGACY: Dict[str, float] = {
    # Machine size (tons) -> hourly rate (USD/h)
    "50t": 35,
    "100t": 45,
    "200t": 55,
    "300t": 70,
    "500t": 90,
    "750t": 120,
    "1000t": 150,
    "1500t": 200,
    "2000t": 280,
}


class MachineRegion(str, Enum):
    """Geographic regions for machine rate calculation."""
    WESTERN_EUROPE = "western_europe"  # Germany, Switzerland, France, Austria
    EASTERN_EUROPE = "eastern_europe"  # Poland, Czech Republic, Hungary
    USA = "usa"
    ASIA = "asia"  # China, Vietnam, Thailand (estimated)


# 2026 Machine Rates - Updated based on industry research
# Source: Industry surveys 2026, energy cost adjustments, Industry 4.0 impact
MACHINE_RATES_2026: Dict[int, Dict[str, float]] = {
    # Tonnage -> {region: hourly_rate}
    # Micro machines (15-50 ton)
    15: {"eur_western": 45, "eur_eastern": 30, "usd_usa": 50, "usd_asia": 20},
    25: {"eur_western": 50, "eur_eastern": 35, "usd_usa": 55, "usd_asia": 22},
    35: {"eur_western": 55, "eur_eastern": 38, "usd_usa": 60, "usd_asia": 25},
    # Small machines (50-150 ton)
    50: {"eur_western": 60, "eur_eastern": 40, "usd_usa": 65, "usd_asia": 28},
    80: {"eur_western": 65, "eur_eastern": 45, "usd_usa": 75, "usd_asia": 32},
    100: {"eur_western": 70, "eur_eastern": 50, "usd_usa": 80, "usd_asia": 35},
    # Medium machines (150-500 ton)
    150: {"eur_western": 75, "eur_eastern": 55, "usd_usa": 85, "usd_asia": 38},
    250: {"eur_western": 80, "eur_eastern": 60, "usd_usa": 95, "usd_asia": 42},
    350: {"eur_western": 85, "eur_eastern": 65, "usd_usa": 100, "usd_asia": 45},
    # Large machines (500-1500 ton)
    500: {"eur_western": 100, "eur_eastern": 70, "usd_usa": 115, "usd_asia": 50},
    650: {"eur_western": 110, "eur_eastern": 80, "usd_usa": 130, "usd_asia": 58},
    1000: {"eur_western": 125, "eur_eastern": 90, "usd_usa": 145, "usd_asia": 65},
    # Extra large machines (1500-5500 ton)
    1500: {"eur_western": 155, "eur_eastern": 110, "usd_usa": 175, "usd_asia": 80},
    2000: {"eur_western": 170, "eur_eastern": 120, "usd_usa": 195, "usd_asia": 90},
    3000: {"eur_western": 200, "eur_eastern": 140, "usd_usa": 230, "usd_asia": 105},
    4000: {"eur_western": 225, "eur_eastern": 155, "usd_usa": 260, "usd_asia": 120},
    5500: {"eur_western": 250, "eur_eastern": 170, "usd_usa": 280, "usd_asia": 135},
}

# Machine categories with typical applications
MACHINE_CATEGORIES: Dict[str, Dict[str, Any]] = {
    "micro": {
        "tonnage_range": [15, 50],
        "typical_applications": ["Medical devices", "Precision parts", "Micro components"],
        "technology_notes": "Often electric or servo-hybrid for precision"
    },
    "small": {
        "tonnage_range": [50, 150],
        "typical_applications": ["Small consumer products", "Electronics", "Toys"],
        "technology_notes": "Mix of electric, servo-hybrid, hydraulic"
    },
    "medium": {
        "tonnage_range": [150, 500],
        "typical_applications": ["Automotive parts", "Packaging", "Household items"],
        "technology_notes": "Increasingly servo-hybrid for energy efficiency"
    },
    "large": {
        "tonnage_range": [500, 1500],
        "typical_applications": ["Automotive bumpers", "Large containers", "Crates"],
        "technology_notes": "Mostly hydraulic or servo-hybrid, energy efficiency critical"
    },
    "extra_large": {
        "tonnage_range": [1500, 5500],
        "typical_applications": ["Automotive body panels", "Large industrial parts", "Pallets"],
        "technology_notes": "Large hydraulic presses, Industry 4.0 monitoring standard"
    },
}

# Energy cost considerations 2026
ENERGY_COST_NOTES: Dict[str, str] = {
    "general": "Energy costs increased 2-3x since 2012, significantly impacting machine rates",
    "electric_vs_hydraulic": "Electric machines: 30-50% lower energy consumption than hydraulic",
    "servo_hybrid": "Servo-hybrid: 20-35% lower energy than pure hydraulic",
    "cost_premium": "Electric machines command 10-20% higher hourly rates due to precision/efficiency",
    "germany_energy": "€0.25-0.35/kWh industrial",
    "poland_energy": "€0.15-0.22/kWh industrial",
    "usa_energy": "$0.08-0.20/kWh by state",
}

# Industry 4.0 premium (for operations with full monitoring)
INDUSTRY_4_0_PREMIUM: float = 1.20  # 20% premium for full Industry 4.0 integration


def get_machine_rate(
    tonnage: int,
    region: str = "usa",
    use_2026_rates: bool = True,
    industry_4_0: bool = False
) -> float:
    """
    Get machine hourly rate based on tonnage and region.

    Args:
        tonnage: Machine clamping force in tons
        region: Geographic region (western_europe, eastern_europe, usa, asia)
        use_2026_rates: Use updated 2026 rates (default True)
        industry_4_0: Apply Industry 4.0 premium (default False)

    Returns:
        Hourly rate in local currency (EUR for Europe, USD for USA/Asia)
    """
    if not use_2026_rates:
        # Legacy rates (USD)
        if tonnage <= 50:
            return 35
        elif tonnage <= 100:
            return 45
        elif tonnage <= 200:
            return 55
        elif tonnage <= 300:
            return 70
        elif tonnage <= 500:
            return 90
        elif tonnage <= 750:
            return 120
        elif tonnage <= 1000:
            return 150
        elif tonnage <= 1500:
            return 200
        else:
            return 280

    # 2026 rates with regional pricing
    region_key = {
        "western_europe": "eur_western",
        "eur_western": "eur_western",
        "germany": "eur_western",
        "switzerland": "eur_western",
        "france": "eur_western",
        "austria": "eur_western",
        "eastern_europe": "eur_eastern",
        "eur_eastern": "eur_eastern",
        "poland": "eur_eastern",
        "czech": "eur_eastern",
        "hungary": "eur_eastern",
        "usa": "usd_usa",
        "usd_usa": "usd_usa",
        "asia": "usd_asia",
        "usd_asia": "usd_asia",
        "china": "usd_asia",
    }.get(region.lower(), "usd_usa")

    # Find closest tonnage bracket
    tonnages = sorted(MACHINE_RATES_2026.keys())

    # Find the bracket
    selected_tonnage = tonnages[0]
    for t in tonnages:
        if tonnage >= t:
            selected_tonnage = t
        else:
            break

    # Get rate for region
    rate = MACHINE_RATES_2026[selected_tonnage].get(region_key, 80)

    # Apply Industry 4.0 premium if applicable
    if industry_4_0:
        rate *= INDUSTRY_4_0_PREMIUM

    return round(rate, 2)


def get_machine_rate_comparison(tonnage: int) -> Dict[str, Any]:
    """
    Get machine rate comparison across all regions.

    Args:
        tonnage: Machine clamping force in tons

    Returns:
        Comparison of rates across regions with notes
    """
    return {
        "tonnage": tonnage,
        "rates_2026": {
            "western_europe_eur": get_machine_rate(tonnage, "western_europe"),
            "eastern_europe_eur": get_machine_rate(tonnage, "eastern_europe"),
            "usa_usd": get_machine_rate(tonnage, "usa"),
            "asia_usd": get_machine_rate(tonnage, "asia"),
        },
        "rates_legacy_usd": get_machine_rate(tonnage, use_2026_rates=False),
        "rate_increase_pct": round(
            (get_machine_rate(tonnage, "usa") / get_machine_rate(tonnage, use_2026_rates=False) - 1) * 100,
            1
        ),
        "notes": {
            "western_europe": "Germany, Switzerland, France - highest rates",
            "eastern_europe": "Poland, Czech, Hungary - 30-40% lower than Western",
            "usa": "Varies by region and operation type",
            "asia": "Significantly lower (estimated, not included in primary dataset)"
        },
        "industry_4_0_premium": f"+{int((INDUSTRY_4_0_PREMIUM - 1) * 100)}% for full Industry 4.0 integration"
    }


def get_machine_category(tonnage: int) -> Dict[str, Any]:
    """
    Get machine category information based on tonnage.

    Args:
        tonnage: Machine clamping force in tons

    Returns:
        Category information with typical applications
    """
    for cat_name, cat_data in MACHINE_CATEGORIES.items():
        min_t, max_t = cat_data["tonnage_range"]
        if min_t <= tonnage <= max_t:
            return {
                "category": cat_name,
                "tonnage_range": cat_data["tonnage_range"],
                "typical_applications": cat_data["typical_applications"],
                "technology_notes": cat_data["technology_notes"],
                "energy_notes": ENERGY_COST_NOTES
            }

    # Default to extra_large for anything above
    return {
        "category": "extra_large",
        **MACHINE_CATEGORIES["extra_large"],
        "energy_notes": ENERGY_COST_NOTES
    }


# =============================================================================
# LABOR RATES
# =============================================================================

LABOR_RATES: Dict[str, float] = {
    "machinist": 45,  # USD/h
    "toolmaker": 55,  # USD/h
    "polisher": 40,   # USD/h
    "designer": 60,   # USD/h
    "operator": 25,   # USD/h
}


def get_labor_rate(role: str) -> float:
    """Get labor hourly rate for role."""
    key = role.lower().replace(" ", "_")
    return LABOR_RATES.get(key, 45)


# =============================================================================
# COMPLEXITY FACTORS
# =============================================================================

@dataclass
class ComplexityFactors:
    """Part complexity assessment."""
    geometric: float = 1.0  # 1.0-2.0
    tolerance: float = 1.0  # 1.0-1.5
    surface: float = 1.0    # 1.0-2.0
    undercuts: float = 1.0  # 1.0-2.0
    
    @property
    def total(self) -> float:
        """Total complexity factor."""
        return self.geometric * self.tolerance * self.surface * self.undercuts


def estimate_complexity(
    num_features: int = 10,
    tolerance_tight: bool = False,
    surface_finish: str = "C3",
    num_undercuts: int = 0
) -> ComplexityFactors:
    """
    Estimate part complexity factors.
    
    Args:
        num_features: Number of distinct geometric features
        tolerance_tight: True if tight tolerances required
        surface_finish: SPI finish level
        num_undercuts: Number of undercut features
    
    Returns:
        ComplexityFactors with all multipliers
    """
    # Geometric complexity
    if num_features <= 5:
        geometric = 1.0
    elif num_features <= 15:
        geometric = 1.2
    elif num_features <= 30:
        geometric = 1.5
    else:
        geometric = 2.0
    
    # Tolerance complexity
    tolerance = 1.3 if tolerance_tight else 1.0
    
    # Surface finish complexity
    if surface_finish.upper().startswith("A"):
        surface = 1.8
    elif surface_finish.upper().startswith("B"):
        surface = 1.3
    elif surface_finish.upper().startswith("C"):
        surface = 1.1
    else:
        surface = 1.0
    
    # Undercut complexity
    if num_undercuts == 0:
        undercuts = 1.0
    elif num_undercuts <= 2:
        undercuts = 1.3
    elif num_undercuts <= 4:
        undercuts = 1.6
    else:
        undercuts = 2.0
    
    return ComplexityFactors(
        geometric=geometric,
        tolerance=tolerance,
        surface=surface,
        undercuts=undercuts
    )
