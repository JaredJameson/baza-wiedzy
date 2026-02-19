"""
UNIT CONVERTER MODULE
=====================

Kompleksowy konwerter jednostek dla przemysłu wtryskowego.

Obsługuje:
- Ciśnienia (bar, psi, MPa, kg/cm²)
- Temperatury (°C, °F, K)
- Prędkości wtrysku (mm/s, cm³/s, in/s)
- Siły (kN, ton, US ton, lb)
- Objętości (cm³, in³, oz)
- Masy (g, kg, lb, oz)
- Długości (mm, cm, in)
- Przepływy (l/min, gal/min)

Dodatkowe funkcje:
- Przeliczanie specyficzne dla maszyn (ENGEL, KraussMaffei, Haitian)
- Formatowanie z odpowiednią precyzją
- Walidacja zakresów

Author: ARGUS System
Version: 1.0
"""

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple, Any, Union
from enum import Enum
import math
import logging

logger = logging.getLogger(__name__)


# =============================================================================
# UNIT ENUMERATIONS
# =============================================================================

class PressureUnit(str, Enum):
    """Jednostki ciśnienia."""
    BAR = "bar"
    PSI = "psi"
    MPA = "MPa"
    KG_CM2 = "kg/cm²"
    ATM = "atm"
    KPA = "kPa"


class TemperatureUnit(str, Enum):
    """Jednostki temperatury."""
    CELSIUS = "°C"
    FAHRENHEIT = "°F"
    KELVIN = "K"


class VelocityUnit(str, Enum):
    """Jednostki prędkości wtrysku."""
    MM_S = "mm/s"
    CM_S = "cm/s"
    IN_S = "in/s"
    M_S = "m/s"


class VolumetricFlowUnit(str, Enum):
    """Jednostki przepływu objętościowego (prędkość wtrysku objętościowa)."""
    CM3_S = "cm³/s"
    IN3_S = "in³/s"
    L_MIN = "l/min"
    GAL_MIN = "gal/min"


class ForceUnit(str, Enum):
    """Jednostki siły (siła zwarcia)."""
    KN = "kN"
    TON_METRIC = "ton"
    TON_US = "US ton"
    TON_UK = "UK ton"
    LBF = "lbf"
    N = "N"


class VolumeUnit(str, Enum):
    """Jednostki objętości (shot size)."""
    CM3 = "cm³"
    IN3 = "in³"
    OZ = "oz"
    ML = "ml"
    L = "l"


class MassUnit(str, Enum):
    """Jednostki masy."""
    G = "g"
    KG = "kg"
    LB = "lb"
    OZ = "oz"


class LengthUnit(str, Enum):
    """Jednostki długości."""
    MM = "mm"
    CM = "cm"
    M = "m"
    IN = "in"
    FT = "ft"


class FlowRateUnit(str, Enum):
    """Jednostki przepływu chłodziwa."""
    L_MIN = "l/min"
    GAL_MIN = "gal/min"
    M3_H = "m³/h"
    L_H = "l/h"


# =============================================================================
# CONVERSION FACTORS (to base unit)
# =============================================================================

# Ciśnienie - baza: bar
PRESSURE_TO_BAR: Dict[PressureUnit, float] = {
    PressureUnit.BAR: 1.0,
    PressureUnit.PSI: 0.0689476,
    PressureUnit.MPA: 10.0,
    PressureUnit.KG_CM2: 0.980665,
    PressureUnit.ATM: 1.01325,
    PressureUnit.KPA: 0.01,
}

# Temperatura - specjalne przeliczenie (nie mnożnikowe)
# Obsługiwane osobno w funkcji

# Prędkość liniowa - baza: mm/s
VELOCITY_TO_MM_S: Dict[VelocityUnit, float] = {
    VelocityUnit.MM_S: 1.0,
    VelocityUnit.CM_S: 10.0,
    VelocityUnit.IN_S: 25.4,
    VelocityUnit.M_S: 1000.0,
}

# Przepływ objętościowy - baza: cm³/s
VOLUMETRIC_FLOW_TO_CM3_S: Dict[VolumetricFlowUnit, float] = {
    VolumetricFlowUnit.CM3_S: 1.0,
    VolumetricFlowUnit.IN3_S: 16.387064,
    VolumetricFlowUnit.L_MIN: 16.6667,  # 1 l/min = 1000/60 cm³/s
    VolumetricFlowUnit.GAL_MIN: 63.0902,  # US gallon
}

# Siła - baza: kN
FORCE_TO_KN: Dict[ForceUnit, float] = {
    ForceUnit.KN: 1.0,
    ForceUnit.TON_METRIC: 9.80665,
    ForceUnit.TON_US: 8.89644,  # US short ton = 2000 lb
    ForceUnit.TON_UK: 9.96402,  # UK long ton = 2240 lb
    ForceUnit.LBF: 0.00444822,
    ForceUnit.N: 0.001,
}

# Objętość - baza: cm³
VOLUME_TO_CM3: Dict[VolumeUnit, float] = {
    VolumeUnit.CM3: 1.0,
    VolumeUnit.IN3: 16.387064,
    VolumeUnit.OZ: 29.5735,  # US fluid ounce
    VolumeUnit.ML: 1.0,
    VolumeUnit.L: 1000.0,
}

# Masa - baza: g
MASS_TO_G: Dict[MassUnit, float] = {
    MassUnit.G: 1.0,
    MassUnit.KG: 1000.0,
    MassUnit.LB: 453.592,
    MassUnit.OZ: 28.3495,
}

# Długość - baza: mm
LENGTH_TO_MM: Dict[LengthUnit, float] = {
    LengthUnit.MM: 1.0,
    LengthUnit.CM: 10.0,
    LengthUnit.M: 1000.0,
    LengthUnit.IN: 25.4,
    LengthUnit.FT: 304.8,
}

# Przepływ chłodziwa - baza: l/min
FLOW_RATE_TO_L_MIN: Dict[FlowRateUnit, float] = {
    FlowRateUnit.L_MIN: 1.0,
    FlowRateUnit.GAL_MIN: 3.78541,  # US gallon
    FlowRateUnit.M3_H: 16.6667,  # 1 m³/h = 1000/60 l/min
    FlowRateUnit.L_H: 0.0166667,
}


# =============================================================================
# CONVERSION FUNCTIONS
# =============================================================================

def convert_pressure(
    value: float,
    from_unit: PressureUnit,
    to_unit: PressureUnit
) -> float:
    """
    Konwertuje ciśnienie między jednostkami.
    
    Args:
        value: Wartość do konwersji
        from_unit: Jednostka źródłowa
        to_unit: Jednostka docelowa
    
    Returns:
        Skonwertowana wartość
    
    Example:
        >>> convert_pressure(100, PressureUnit.BAR, PressureUnit.PSI)
        1450.38
    """
    # Konwertuj do bar (baza)
    value_in_bar = value * PRESSURE_TO_BAR[from_unit]
    # Konwertuj do jednostki docelowej
    return value_in_bar / PRESSURE_TO_BAR[to_unit]


def convert_temperature(
    value: float,
    from_unit: TemperatureUnit,
    to_unit: TemperatureUnit
) -> float:
    """
    Konwertuje temperaturę między jednostkami.
    
    Args:
        value: Wartość do konwersji
        from_unit: Jednostka źródłowa
        to_unit: Jednostka docelowa
    
    Returns:
        Skonwertowana wartość
    """
    # Najpierw konwertuj do Celsjusza
    if from_unit == TemperatureUnit.CELSIUS:
        celsius = value
    elif from_unit == TemperatureUnit.FAHRENHEIT:
        celsius = (value - 32) * 5 / 9
    elif from_unit == TemperatureUnit.KELVIN:
        celsius = value - 273.15
    else:
        celsius = value
    
    # Następnie konwertuj do jednostki docelowej
    if to_unit == TemperatureUnit.CELSIUS:
        return celsius
    elif to_unit == TemperatureUnit.FAHRENHEIT:
        return celsius * 9 / 5 + 32
    elif to_unit == TemperatureUnit.KELVIN:
        return celsius + 273.15
    else:
        return celsius


def convert_velocity(
    value: float,
    from_unit: VelocityUnit,
    to_unit: VelocityUnit
) -> float:
    """Konwertuje prędkość liniową między jednostkami."""
    value_in_mm_s = value * VELOCITY_TO_MM_S[from_unit]
    return value_in_mm_s / VELOCITY_TO_MM_S[to_unit]


def convert_volumetric_flow(
    value: float,
    from_unit: VolumetricFlowUnit,
    to_unit: VolumetricFlowUnit
) -> float:
    """Konwertuje przepływ objętościowy między jednostkami."""
    value_in_cm3_s = value * VOLUMETRIC_FLOW_TO_CM3_S[from_unit]
    return value_in_cm3_s / VOLUMETRIC_FLOW_TO_CM3_S[to_unit]


def convert_force(
    value: float,
    from_unit: ForceUnit,
    to_unit: ForceUnit
) -> float:
    """Konwertuje siłę między jednostkami."""
    value_in_kn = value * FORCE_TO_KN[from_unit]
    return value_in_kn / FORCE_TO_KN[to_unit]


def convert_volume(
    value: float,
    from_unit: VolumeUnit,
    to_unit: VolumeUnit
) -> float:
    """Konwertuje objętość między jednostkami."""
    value_in_cm3 = value * VOLUME_TO_CM3[from_unit]
    return value_in_cm3 / VOLUME_TO_CM3[to_unit]


def convert_mass(
    value: float,
    from_unit: MassUnit,
    to_unit: MassUnit
) -> float:
    """Konwertuje masę między jednostkami."""
    value_in_g = value * MASS_TO_G[from_unit]
    return value_in_g / MASS_TO_G[to_unit]


def convert_length(
    value: float,
    from_unit: LengthUnit,
    to_unit: LengthUnit
) -> float:
    """Konwertuje długość między jednostkami."""
    value_in_mm = value * LENGTH_TO_MM[from_unit]
    return value_in_mm / LENGTH_TO_MM[to_unit]


def convert_flow_rate(
    value: float,
    from_unit: FlowRateUnit,
    to_unit: FlowRateUnit
) -> float:
    """Konwertuje przepływ chłodziwa między jednostkami."""
    value_in_l_min = value * FLOW_RATE_TO_L_MIN[from_unit]
    return value_in_l_min / FLOW_RATE_TO_L_MIN[to_unit]


# =============================================================================
# INJECTION MOLDING SPECIFIC CONVERSIONS
# =============================================================================

def linear_to_volumetric_speed(
    linear_speed_mm_s: float,
    screw_diameter_mm: float
) -> float:
    """
    Konwertuje prędkość liniową ślimaka na prędkość objętościową.
    
    Args:
        linear_speed_mm_s: Prędkość liniowa [mm/s]
        screw_diameter_mm: Średnica ślimaka [mm]
    
    Returns:
        Prędkość objętościowa [cm³/s]
    
    Formula:
        Q = v × A = v × π × (d/2)²
    """
    radius_mm = screw_diameter_mm / 2
    area_mm2 = math.pi * radius_mm ** 2
    volume_mm3_s = linear_speed_mm_s * area_mm2
    return volume_mm3_s / 1000  # mm³/s → cm³/s


def volumetric_to_linear_speed(
    volumetric_speed_cm3_s: float,
    screw_diameter_mm: float
) -> float:
    """
    Konwertuje prędkość objętościową na prędkość liniową ślimaka.
    
    Args:
        volumetric_speed_cm3_s: Prędkość objętościowa [cm³/s]
        screw_diameter_mm: Średnica ślimaka [mm]
    
    Returns:
        Prędkość liniowa [mm/s]
    """
    radius_mm = screw_diameter_mm / 2
    area_mm2 = math.pi * radius_mm ** 2
    volume_mm3_s = volumetric_speed_cm3_s * 1000  # cm³/s → mm³/s
    return volume_mm3_s / area_mm2


def hydraulic_to_plastic_pressure(
    hydraulic_pressure_bar: float,
    intensification_ratio: float
) -> float:
    """
    Konwertuje ciśnienie hydrauliczne na ciśnienie plastyczne (w dyszy).
    
    Args:
        hydraulic_pressure_bar: Ciśnienie hydrauliczne [bar]
        intensification_ratio: Współczynnik intensyfikacji (typowo 8-12)
    
    Returns:
        Ciśnienie plastyczne [bar]
    
    Note:
        Współczynnik intensyfikacji = (średnica cylindra hyd.)² / (średnica ślimaka)²
    """
    return hydraulic_pressure_bar * intensification_ratio


def plastic_to_hydraulic_pressure(
    plastic_pressure_bar: float,
    intensification_ratio: float
) -> float:
    """Konwertuje ciśnienie plastyczne na hydrauliczne."""
    return plastic_pressure_bar / intensification_ratio


def calculate_intensification_ratio(
    hydraulic_cylinder_diameter_mm: float,
    screw_diameter_mm: float
) -> float:
    """
    Oblicza współczynnik intensyfikacji.
    
    Args:
        hydraulic_cylinder_diameter_mm: Średnica cylindra hydraulicznego [mm]
        screw_diameter_mm: Średnica ślimaka [mm]
    
    Returns:
        Współczynnik intensyfikacji
    """
    return (hydraulic_cylinder_diameter_mm / screw_diameter_mm) ** 2


def calculate_shot_volume_from_stroke(
    stroke_mm: float,
    screw_diameter_mm: float
) -> float:
    """
    Oblicza objętość strzału na podstawie skoku i średnicy ślimaka.
    
    Args:
        stroke_mm: Skok ślimaka [mm]
        screw_diameter_mm: Średnica ślimaka [mm]
    
    Returns:
        Objętość strzału [cm³]
    """
    radius_mm = screw_diameter_mm / 2
    volume_mm3 = math.pi * radius_mm ** 2 * stroke_mm
    return volume_mm3 / 1000  # mm³ → cm³


def calculate_stroke_from_shot_volume(
    shot_volume_cm3: float,
    screw_diameter_mm: float
) -> float:
    """
    Oblicza skok ślimaka dla danej objętości strzału.
    
    Args:
        shot_volume_cm3: Objętość strzału [cm³]
        screw_diameter_mm: Średnica ślimaka [mm]
    
    Returns:
        Skok ślimaka [mm]
    """
    radius_mm = screw_diameter_mm / 2
    area_mm2 = math.pi * radius_mm ** 2
    volume_mm3 = shot_volume_cm3 * 1000  # cm³ → mm³
    return volume_mm3 / area_mm2


def clamping_force_from_area_and_pressure(
    projected_area_cm2: float,
    cavity_pressure_bar: float,
    safety_factor: float = 1.2,
    use_corrected_formula: bool = True
) -> float:
    """
    Oblicza wymaganą siłę zwarcia.

    Args:
        projected_area_cm2: Powierzchnia rzutowana [cm²]
        cavity_pressure_bar: Ciśnienie w gnieździe [bar]
        safety_factor: Współczynnik bezpieczeństwa (domyślnie 1.2)
        use_corrected_formula: Use corrected formula v2 (default True)

    Returns:
        Siła zwarcia [kN]

    Formula (v2 - CORRECTED):
        F [kN] = A [cm²] × P [bar] × SF / 100

        Physical derivation:
        - 1 bar = 10 N/cm²
        - F [N] = A [cm²] × P [bar] × 10
        - F [kN] = (A × P × 10) / 1000 = A × P / 100

    Formula (v1 - LEGACY, deprecated):
        F = A × P × SF / 10  (incorrect, 10x too high)

    References:
        - Keyence: https://www.keyence.com/.../injection-molding.jsp
        - Industry standard: F [ton] = A × P / 1000
    """
    if use_corrected_formula:
        # CORRECTED v2: Divide by 100 for kN
        return projected_area_cm2 * cavity_pressure_bar * safety_factor / 100
    else:
        # LEGACY v1: Old incorrect formula (10x too high)
        logger.warning("Using legacy clamping force formula (v1) - results will be 10x too high!")
        return projected_area_cm2 * cavity_pressure_bar * safety_factor / 10


def clamping_force_v2(
    projected_area_cm2: float,
    cavity_pressure_bar: float,
    safety_factor: float = 1.2
) -> float:
    """
    Oblicza wymaganą siłę zwarcia - CORRECTED FORMULA.

    This is the physically correct version. Use this for all new code.

    Args:
        projected_area_cm2: Powierzchnia rzutowana [cm²]
        cavity_pressure_bar: Ciśnienie w gnieździe [bar]
        safety_factor: Współczynnik bezpieczeństwa (domyślnie 1.2)

    Returns:
        Siła zwarcia [kN]

    Formula:
        F [kN] = A [cm²] × P [bar] × SF / 100

        Physical verification:
        - 1 bar = 10^5 Pa = 10^5 N/m²
        - 1 m² = 10^4 cm²
        - 1 bar = 10 N/cm²
        - F [N] = A [cm²] × P [bar] × 10
        - F [kN] = A × P × SF × 10 / 1000 = A × P × SF / 100

    Example:
        A = 600 cm² (4 cavities × 150 cm²)
        P = 500 bar (PA66)
        SF = 1.1
        F = 600 × 500 × 1.1 / 100 = 3,300 kN = 330 ton ✓
    """
    return projected_area_cm2 * cavity_pressure_bar * safety_factor / 100


# =============================================================================
# MACHINE-SPECIFIC CONVERSIONS
# =============================================================================

@dataclass
class MachineUnitSystem:
    """Definicja systemu jednostek dla maszyny."""
    manufacturer: str
    pressure_unit: PressureUnit
    temperature_unit: TemperatureUnit
    velocity_unit: VelocityUnit
    force_unit: ForceUnit
    volume_unit: VolumeUnit
    length_unit: LengthUnit


# Typowe systemy jednostek dla różnych producentów
MACHINE_UNIT_SYSTEMS: Dict[str, MachineUnitSystem] = {
    "ENGEL": MachineUnitSystem(
        "ENGEL",
        PressureUnit.BAR,
        TemperatureUnit.CELSIUS,
        VelocityUnit.MM_S,
        ForceUnit.KN,
        VolumeUnit.CM3,
        LengthUnit.MM,
    ),
    "KraussMaffei": MachineUnitSystem(
        "KraussMaffei",
        PressureUnit.BAR,
        TemperatureUnit.CELSIUS,
        VelocityUnit.MM_S,
        ForceUnit.KN,
        VolumeUnit.CM3,
        LengthUnit.MM,
    ),
    "Haitian": MachineUnitSystem(
        "Haitian",
        PressureUnit.BAR,
        TemperatureUnit.CELSIUS,
        VelocityUnit.MM_S,
        ForceUnit.KN,
        VolumeUnit.CM3,
        LengthUnit.MM,
    ),
    "Sumitomo_Demag": MachineUnitSystem(
        "Sumitomo Demag",
        PressureUnit.BAR,
        TemperatureUnit.CELSIUS,
        VelocityUnit.MM_S,
        ForceUnit.KN,
        VolumeUnit.CM3,
        LengthUnit.MM,
    ),
    "Toyo_Metric": MachineUnitSystem(
        "Toyo (Metric)",
        PressureUnit.MPA,
        TemperatureUnit.CELSIUS,
        VelocityUnit.MM_S,
        ForceUnit.TON_METRIC,
        VolumeUnit.CM3,
        LengthUnit.MM,
    ),
    "Toyo_Imperial": MachineUnitSystem(
        "Toyo (Imperial)",
        PressureUnit.PSI,
        TemperatureUnit.FAHRENHEIT,
        VelocityUnit.IN_S,
        ForceUnit.TON_US,
        VolumeUnit.IN3,
        LengthUnit.IN,
    ),
    "Cincinnati": MachineUnitSystem(
        "Cincinnati Milacron",
        PressureUnit.PSI,
        TemperatureUnit.FAHRENHEIT,
        VelocityUnit.IN_S,
        ForceUnit.TON_US,
        VolumeUnit.OZ,
        LengthUnit.IN,
    ),
    "Husky": MachineUnitSystem(
        "Husky",
        PressureUnit.BAR,
        TemperatureUnit.CELSIUS,
        VelocityUnit.MM_S,
        ForceUnit.TON_METRIC,
        VolumeUnit.CM3,
        LengthUnit.MM,
    ),
    "Arburg": MachineUnitSystem(
        "Arburg",
        PressureUnit.BAR,
        TemperatureUnit.CELSIUS,
        VelocityUnit.MM_S,
        ForceUnit.KN,
        VolumeUnit.CM3,
        LengthUnit.MM,
    ),
    "Fanuc": MachineUnitSystem(
        "Fanuc",
        PressureUnit.MPA,
        TemperatureUnit.CELSIUS,
        VelocityUnit.MM_S,
        ForceUnit.TON_METRIC,
        VolumeUnit.CM3,
        LengthUnit.MM,
    ),
}


def convert_parameters_between_machines(
    parameters: Dict[str, float],
    from_machine: str,
    to_machine: str
) -> Dict[str, float]:
    """
    Konwertuje parametry między systemami jednostek różnych maszyn.
    
    Args:
        parameters: Słownik parametrów (z kluczami określającymi typ)
        from_machine: Nazwa maszyny źródłowej
        to_machine: Nazwa maszyny docelowej
    
    Returns:
        Skonwertowane parametry
    """
    from_system = MACHINE_UNIT_SYSTEMS.get(from_machine)
    to_system = MACHINE_UNIT_SYSTEMS.get(to_machine)
    
    if not from_system or not to_system:
        raise ValueError(f"Unknown machine: {from_machine} or {to_machine}")
    
    converted = {}
    
    for key, value in parameters.items():
        key_lower = key.lower()
        
        if "pressure" in key_lower or "bar" in key_lower or "psi" in key_lower:
            converted[key] = convert_pressure(value, from_system.pressure_unit, to_system.pressure_unit)
        
        elif "temp" in key_lower:
            converted[key] = convert_temperature(value, from_system.temperature_unit, to_system.temperature_unit)
        
        elif "speed" in key_lower or "velocity" in key_lower:
            converted[key] = convert_velocity(value, from_system.velocity_unit, to_system.velocity_unit)
        
        elif "force" in key_lower or "clamp" in key_lower:
            converted[key] = convert_force(value, from_system.force_unit, to_system.force_unit)
        
        elif "volume" in key_lower or "shot" in key_lower:
            converted[key] = convert_volume(value, from_system.volume_unit, to_system.volume_unit)
        
        elif "stroke" in key_lower or "position" in key_lower or "cushion" in key_lower:
            converted[key] = convert_length(value, from_system.length_unit, to_system.length_unit)
        
        else:
            # Nie konwertuj nierozpoznanych parametrów
            converted[key] = value
    
    return converted


# =============================================================================
# FORMATTING FUNCTIONS
# =============================================================================

def format_pressure(value: float, unit: PressureUnit, decimals: int = 1) -> str:
    """Formatuje ciśnienie z jednostką."""
    return f"{value:.{decimals}f} {unit.value}"


def format_temperature(value: float, unit: TemperatureUnit, decimals: int = 0) -> str:
    """Formatuje temperaturę z jednostką."""
    return f"{value:.{decimals}f}{unit.value}"


def format_velocity(value: float, unit: VelocityUnit, decimals: int = 1) -> str:
    """Formatuje prędkość z jednostką."""
    return f"{value:.{decimals}f} {unit.value}"


def format_force(value: float, unit: ForceUnit, decimals: int = 0) -> str:
    """Formatuje siłę z jednostką."""
    return f"{value:.{decimals}f} {unit.value}"


def format_volume(value: float, unit: VolumeUnit, decimals: int = 1) -> str:
    """Formatuje objętość z jednostką."""
    return f"{value:.{decimals}f} {unit.value}"


def format_mass(value: float, unit: MassUnit, decimals: int = 2) -> str:
    """Formatuje masę z jednostką."""
    return f"{value:.{decimals}f} {unit.value}"


def format_length(value: float, unit: LengthUnit, decimals: int = 2) -> str:
    """Formatuje długość z jednostką."""
    return f"{value:.{decimals}f} {unit.value}"


# =============================================================================
# QUICK CONVERSION HELPERS
# =============================================================================

def bar_to_psi(bar: float) -> float:
    """Szybka konwersja bar → psi."""
    return bar * 14.5038


def psi_to_bar(psi: float) -> float:
    """Szybka konwersja psi → bar."""
    return psi * 0.0689476


def bar_to_mpa(bar: float) -> float:
    """Szybka konwersja bar → MPa."""
    return bar * 0.1


def mpa_to_bar(mpa: float) -> float:
    """Szybka konwersja MPa → bar."""
    return mpa * 10.0


def celsius_to_fahrenheit(celsius: float) -> float:
    """Szybka konwersja °C → °F."""
    return celsius * 9 / 5 + 32


def fahrenheit_to_celsius(fahrenheit: float) -> float:
    """Szybka konwersja °F → °C."""
    return (fahrenheit - 32) * 5 / 9


def mm_to_inch(mm: float) -> float:
    """Szybka konwersja mm → inch."""
    return mm / 25.4


def inch_to_mm(inch: float) -> float:
    """Szybka konwersja inch → mm."""
    return inch * 25.4


def kn_to_ton(kn: float) -> float:
    """Szybka konwersja kN → ton (metryczna)."""
    return kn / 9.80665


def ton_to_kn(ton: float) -> float:
    """Szybka konwersja ton → kN."""
    return ton * 9.80665


def g_to_oz(g: float) -> float:
    """Szybka konwersja g → oz."""
    return g / 28.3495


def oz_to_g(oz: float) -> float:
    """Szybka konwersja oz → g."""
    return oz * 28.3495


# =============================================================================
# CONVERSION TABLE GENERATOR
# =============================================================================

def generate_pressure_table(
    start: float,
    end: float,
    step: float,
    from_unit: PressureUnit = PressureUnit.BAR
) -> List[Dict[str, float]]:
    """
    Generuje tabelę konwersji ciśnień.
    
    Args:
        start: Wartość początkowa
        end: Wartość końcowa
        step: Krok
        from_unit: Jednostka źródłowa
    
    Returns:
        Lista słowników z konwersjami
    """
    table = []
    value = start
    while value <= end:
        row = {
            "bar": convert_pressure(value, from_unit, PressureUnit.BAR),
            "psi": convert_pressure(value, from_unit, PressureUnit.PSI),
            "MPa": convert_pressure(value, from_unit, PressureUnit.MPA),
            "kg/cm²": convert_pressure(value, from_unit, PressureUnit.KG_CM2),
        }
        table.append(row)
        value += step
    return table


def generate_temperature_table(
    start: float,
    end: float,
    step: float,
    from_unit: TemperatureUnit = TemperatureUnit.CELSIUS
) -> List[Dict[str, float]]:
    """Generuje tabelę konwersji temperatur."""
    table = []
    value = start
    while value <= end:
        row = {
            "°C": convert_temperature(value, from_unit, TemperatureUnit.CELSIUS),
            "°F": convert_temperature(value, from_unit, TemperatureUnit.FAHRENHEIT),
            "K": convert_temperature(value, from_unit, TemperatureUnit.KELVIN),
        }
        table.append(row)
        value += step
    return table


# =============================================================================
# EXPORT
# =============================================================================

def get_all_conversion_factors() -> Dict[str, Any]:
    """Zwraca wszystkie współczynniki konwersji."""
    return {
        "pressure": {
            "base_unit": "bar",
            "factors": {k.value: v for k, v in PRESSURE_TO_BAR.items()},
        },
        "velocity": {
            "base_unit": "mm/s",
            "factors": {k.value: v for k, v in VELOCITY_TO_MM_S.items()},
        },
        "volumetric_flow": {
            "base_unit": "cm³/s",
            "factors": {k.value: v for k, v in VOLUMETRIC_FLOW_TO_CM3_S.items()},
        },
        "force": {
            "base_unit": "kN",
            "factors": {k.value: v for k, v in FORCE_TO_KN.items()},
        },
        "volume": {
            "base_unit": "cm³",
            "factors": {k.value: v for k, v in VOLUME_TO_CM3.items()},
        },
        "mass": {
            "base_unit": "g",
            "factors": {k.value: v for k, v in MASS_TO_G.items()},
        },
        "length": {
            "base_unit": "mm",
            "factors": {k.value: v for k, v in LENGTH_TO_MM.items()},
        },
        "flow_rate": {
            "base_unit": "l/min",
            "factors": {k.value: v for k, v in FLOW_RATE_TO_L_MIN.items()},
        },
    }


# =============================================================================
# MAIN (TEST)
# =============================================================================

if __name__ == "__main__":
    logger.info("=" * 60)
    logger.info("UNIT CONVERTER - TESTY")
    logger.info("=" * 60)
    
    # Test konwersji ciśnienia
    logger.info("\n--- CIŚNIENIE ---")
    logger.info(f"100 bar = {convert_pressure(100, PressureUnit.BAR, PressureUnit.PSI):.1f} psi")
    logger.info(f"100 bar = {convert_pressure(100, PressureUnit.BAR, PressureUnit.MPA):.1f} MPa")
    logger.info(f"1000 psi = {convert_pressure(1000, PressureUnit.PSI, PressureUnit.BAR):.1f} bar")
    
    # Test konwersji temperatury
    logger.info("\n--- TEMPERATURA ---")
    logger.info(f"260°C = {convert_temperature(260, TemperatureUnit.CELSIUS, TemperatureUnit.FAHRENHEIT):.0f}°F")
    logger.info(f"500°F = {convert_temperature(500, TemperatureUnit.FAHRENHEIT, TemperatureUnit.CELSIUS):.0f}°C")
    
    # Test konwersji siły
    logger.info("\n--- SIŁA ZWARCIA ---")
    logger.info(f"1000 kN = {convert_force(1000, ForceUnit.KN, ForceUnit.TON_METRIC):.1f} ton")
    logger.info(f"200 ton = {convert_force(200, ForceUnit.TON_METRIC, ForceUnit.TON_US):.1f} US ton")
    
    # Test konwersji prędkości wtrysku
    logger.info("\n--- PRĘDKOŚĆ WTRYSKU ---")
    logger.info(f"100 mm/s = {convert_velocity(100, VelocityUnit.MM_S, VelocityUnit.IN_S):.2f} in/s")
    
    # Test konwersji liniowa → objętościowa
    logger.info("\n--- PRĘDKOŚĆ LINIOWA → OBJĘTOŚCIOWA ---")
    vol_speed = linear_to_volumetric_speed(100, 45)  # 100 mm/s, ślimak Ø45
    logger.info(f"100 mm/s @ Ø45mm ślimak = {vol_speed:.1f} cm³/s")
    
    # Test konwersji ciśnienia hydrauliczne → plastyczne
    logger.info("\n--- CIŚNIENIE HYD. → PLASTYCZNE ---")
    plastic = hydraulic_to_plastic_pressure(140, 10)  # 140 bar, ratio 10
    logger.info(f"140 bar hyd. @ ratio 10 = {plastic:.0f} bar plastyczne")
    
    # Test systemu jednostek maszyn
    logger.info("\n--- KONWERSJA MIĘDZY MASZYNAMI ---")
    params = {
        "injection_pressure": 1200,  # bar
        "melt_temp": 280,  # °C
        "injection_speed": 100,  # mm/s
        "clamping_force": 2000,  # kN
    }
    
    logger.info("Parametry ENGEL (metryczne):", params)
    
    converted = convert_parameters_between_machines(params, "ENGEL", "Cincinnati")
    logger.info("Parametry Cincinnati (imperialne):")
    for k, v in converted.items():
        logger.info(f"  {k}: {v:.2f}")
    
    # Tabela konwersji
    logger.info("\n--- TABELA KONWERSJI CIŚNIEŃ ---")
    table = generate_pressure_table(100, 200, 20)
    logger.info(f"{'bar':>8} {'psi':>10} {'MPa':>8} {'kg/cm²':>10}")
    logger.info("-" * 40)
    for row in table:
        logger.info(f"{row['bar']:>8.0f} {row['psi']:>10.1f} {row['MPa']:>8.1f} {row['kg/cm²']:>10.1f}")
