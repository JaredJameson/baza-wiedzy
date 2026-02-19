"""
Cooling System Calculations for Injection Molds
================================================

Moduł zawiera funkcje obliczeniowe dla systemu chłodzenia form wtryskowych.

UWAGA: Dane materiałowe są pobierane z modułu material_database.py
       który zawiera 97 materiałów z pełnymi właściwościami.

Tematy IMD (Injection Mold Design):
- IMD-12: Cooling Time Calculation (Ballman-Shusman equation)
- IMD-13: Heat Transfer in Cooling System
- IMD-14: Reynolds Number and Flow Regime
- IMD-15: Nusselt Number and Convective Heat Transfer
- IMD-16: Cooling Channel Layout Design
- IMD-17: Required Coolant Flow Rate
- IMD-18: Heat Removal Calculations

Źródła:
- Kazmer, D. - "Injection Mold Design Engineering"
- Menges/Mohren - "How to Make Injection Molds"
- Burger & Brown - "Scientific Cooling"
- MISUMI Technical Data
- Moldex3D Technical Reference

Wersja: 2.0.0 - Zintegrowana z material_database.py
"""

import math
from typing import Optional, Dict, Tuple, List, Any
from dataclasses import dataclass
from enum import Enum
import logging
from functools import lru_cache

logger = logging.getLogger(__name__)

# Import zintegrowanej bazy materiałów
from .material_database import (
    MATERIAL_DATABASE,
    get_material,
    get_thermal_properties,
    get_processing_parameters,
    list_all_materials,
    resolve_material_alias,
    MaterialCategory,
    Morphology,
)


# =============================================================================
# KONWERSJA DANYCH Z MATERIAL_DATABASE
# =============================================================================

def _build_plastic_thermal_properties() -> Dict[str, Dict[str, float]]:
    """
    Buduje słownik PLASTIC_THERMAL_PROPERTIES z danych material_database.
    
    Zachowuje kompatybilność wsteczną z poprzednią strukturą danych.
    
    Returns:
        Dict zgodny z poprzednią strukturą PLASTIC_THERMAL_PROPERTIES
    """
    result = {}
    
    for code, data in MATERIAL_DATABASE.items():
        thermal = data.get('thermal', {})
        processing = data.get('processing', {})
        
        # Pobierz właściwości termiczne
        k = thermal.get('k')
        Cp = thermal.get('Cp')
        rho = thermal.get('rho')
        alpha = thermal.get('alpha')
        
        # Pobierz temperatury przetwórstwa
        melt_temp = processing.get('melt_temp', {})
        mold_temp = processing.get('mold_temp', {})
        ejection_temp = processing.get('ejection_temp')
        
        # Sprawdź czy mamy wszystkie wymagane dane
        if not all([k, Cp, rho, alpha]):
            continue
        
        T_melt = melt_temp.get('typical') if isinstance(melt_temp, dict) else melt_temp
        T_mold = mold_temp.get('typical') if isinstance(mold_temp, dict) else mold_temp
        T_eject = ejection_temp
        
        if not all([T_melt, T_mold, T_eject]):
            continue
        
        # Określ czy materiał jest krystaliczny
        crystalline = data.get('crystalline', False)
        if crystalline is None:
            morphology = data.get('morphology')
            crystalline = morphology in [Morphology.SEMI_CRYSTALLINE, Morphology.CRYSTALLINE]
        
        result[code] = {
            'k': k,
            'Cp': Cp,
            'rho': rho,
            'alpha': alpha,
            'T_melt': T_melt,
            'T_mold': T_mold,
            'T_eject': T_eject,
            'crystalline': crystalline,
        }
    
    return result


# =============================================================================
# BAZY DANYCH
# =============================================================================

# Właściwości termiczne tworzyw - generowane z material_database
# k = przewodność cieplna [W/m·K]
# Cp = ciepło właściwe [J/kg·K]
# rho = gęstość [kg/m³]
# alpha = dyfuzyjność termiczna [m²/s] = k / (rho * Cp)
# T_melt = temperatura wtrysku [°C]
# T_eject = temperatura wypychania [°C]
# T_mold = zalecana temperatura formy [°C]

PLASTIC_THERMAL_PROPERTIES: Dict[str, Dict[str, float]] = _build_plastic_thermal_properties()


# Właściwości termofizyczne wody
# T [°C]: rho [kg/m³], Cp [J/kg·K], k [W/m·K], mu [Pa·s], nu [m²/s], Pr [-]
WATER_PROPERTIES: Dict[int, Dict[str, float]] = {
    10: {
        "rho": 999.7,
        "Cp": 4192,
        "k": 0.580,
        "mu": 1.307e-3,
        "nu": 1.307e-6,
        "Pr": 9.45,
    },
    15: {
        "rho": 999.1,
        "Cp": 4186,
        "k": 0.589,
        "mu": 1.138e-3,
        "nu": 1.139e-6,
        "Pr": 8.09,
    },
    20: {
        "rho": 998.2,
        "Cp": 4182,
        "k": 0.598,
        "mu": 1.002e-3,
        "nu": 1.004e-6,
        "Pr": 7.01,
    },
    25: {
        "rho": 997.0,
        "Cp": 4180,
        "k": 0.607,
        "mu": 0.890e-3,
        "nu": 0.893e-6,
        "Pr": 6.14,
    },
    30: {
        "rho": 995.7,
        "Cp": 4178,
        "k": 0.615,
        "mu": 0.798e-3,
        "nu": 0.801e-6,
        "Pr": 5.42,
    },
    40: {
        "rho": 992.2,
        "Cp": 4179,
        "k": 0.631,
        "mu": 0.653e-3,
        "nu": 0.658e-6,
        "Pr": 4.32,
    },
    50: {
        "rho": 988.1,
        "Cp": 4181,
        "k": 0.644,
        "mu": 0.547e-3,
        "nu": 0.554e-6,
        "Pr": 3.55,
    },
    60: {
        "rho": 983.2,
        "Cp": 4185,
        "k": 0.654,
        "mu": 0.467e-3,
        "nu": 0.475e-6,
        "Pr": 2.99,
    },
    70: {
        "rho": 977.8,
        "Cp": 4190,
        "k": 0.663,
        "mu": 0.404e-3,
        "nu": 0.413e-6,
        "Pr": 2.55,
    },
    80: {
        "rho": 971.8,
        "Cp": 4196,
        "k": 0.670,
        "mu": 0.354e-3,
        "nu": 0.364e-6,
        "Pr": 2.21,
    },
    90: {
        "rho": 965.3,
        "Cp": 4205,
        "k": 0.675,
        "mu": 0.315e-3,
        "nu": 0.326e-6,
        "Pr": 1.96,
    },
}


# Przewodność cieplna stali narzędziowych [W/m·K]
STEEL_THERMAL_CONDUCTIVITY: Dict[str, float] = {
    "P20": 29.0,            # Standard mold steel
    "H13": 24.3,            # Hot work steel
    "S136": 20.0,           # Stainless mold steel
    "NAK80": 41.0,          # Pre-hardened
    "420SS": 24.9,          # Stainless
    "S7": 41.0,             # Shock resistant
    "AMPCO_18": 62.0,       # Copper alloy
    "AMPCO_940": 208.0,     # High conductivity Cu alloy
    "Cu-Be": 105.0,         # Beryllium copper
    "Al_7075": 130.0,       # Aluminum alloy
    "1.2311": 34.0,         # DIN 40CrMnMo7
    "1.2312": 34.0,         # DIN 40CrMnMoS8-6
    "1.2738": 34.0,         # DIN 40CrMnNiMo8-6-4
    "1.2343": 25.0,         # DIN X38CrMoV5-1 (H11)
    "1.2344": 24.0,         # DIN X40CrMoV5-1 (H13)
    "1.2083": 16.7,         # DIN X40Cr14 (420 SS)
    "1.2316": 15.0,         # DIN X36CrMo17
}


# =============================================================================
# ENUMY I DATACLASSES
# =============================================================================

class FlowRegime(Enum):
    """Reżim przepływu chłodziwa."""
    LAMINAR = "laminar"           # Re < 2300
    TRANSITION = "transition"     # 2300 <= Re < 4000
    TURBULENT = "turbulent"       # Re >= 4000


@dataclass
class CoolingTimeResult:
    """Wyniki obliczeń czasu chłodzenia."""
    cooling_time: float           # Czas chłodzenia [s]
    wall_thickness: float         # Grubość ścianki [mm]
    thermal_diffusivity: float    # Dyfuzyjność termiczna [m²/s]
    T_melt: float                 # Temperatura stopu [°C]
    T_mold: float                 # Temperatura formy [°C]
    T_eject: float                # Temperatura wypychania [°C]
    material: str                 # Materiał
    formula_used: str             # Użyty wzór


@dataclass
class ReynoldsResult:
    """Wyniki obliczeń liczby Reynoldsa."""
    reynolds_number: float        # Liczba Reynoldsa [-]
    flow_regime: FlowRegime       # Reżim przepływu
    velocity: float               # Prędkość przepływu [m/s]
    channel_diameter: float       # Średnica kanału [mm]
    kinematic_viscosity: float    # Lepkość kinematyczna [m²/s]
    is_optimal: bool              # Czy w optymalnym zakresie (4000-8000)
    recommendation: str           # Zalecenie


@dataclass
class HeatTransferResult:
    """Wyniki obliczeń transferu ciepła."""
    nusselt_number: float         # Liczba Nusselta [-]
    heat_transfer_coeff: float    # Współczynnik h [W/m²·K]
    reynolds_number: float        # Liczba Reynoldsa [-]
    prandtl_number: float         # Liczba Prandtla [-]
    formula_used: str             # Użyty wzór


@dataclass
class CoolingChannelResult:
    """Wyniki projektowania kanałów chłodzących."""
    channel_diameter: float       # Średnica kanału [mm]
    channel_depth: float          # Głębokość od powierzchni [mm]
    channel_pitch: float          # Rozstaw kanałów [mm]
    total_length: float           # Całkowita długość [mm]
    number_of_channels: int       # Liczba kanałów
    heat_transfer_area: float     # Powierzchnia wymiany [cm²]
    required_flow_rate: float     # Wymagany przepływ [l/min]


# =============================================================================
# FUNKCJE OBLICZENIOWE - CZAS CHŁODZENIA
# =============================================================================

def calculate_cooling_time(
    wall_thickness_mm: float,
    material: str = "PP",
    T_melt: Optional[float] = None,
    T_mold: Optional[float] = None,
    T_eject: Optional[float] = None,
    thermal_diffusivity: Optional[float] = None,
    correction_factor: float = 1.0
) -> CoolingTimeResult:
    """
    Oblicza czas chłodzenia wypraski metodą Ballman-Shusman.
    
    IMD-12: Cooling Time Calculation
    
    Wzór (dla płyty płaskiej, chłodzenie z obu stron):
        t_cool = (h²) / (π² × α) × ln[(4/π) × (T_melt - T_mold) / (T_eject - T_mold)]
    
    Gdzie:
        t_cool = czas chłodzenia [s]
        h = połowa grubości ścianki [m] (dla chłodzenia z obu stron)
        α = dyfuzyjność termiczna [m²/s]
        T_melt = temperatura stopu [°C]
        T_mold = temperatura formy [°C]
        T_eject = temperatura wypychania [°C]
    
    Dla chłodzenia jednostronnego używamy pełnej grubości h.
    
    Args:
        wall_thickness_mm: Grubość ścianki [mm]
        material: Kod materiału z PLASTIC_THERMAL_PROPERTIES lub alias
        T_melt: Temperatura stopu [°C] (opcjonalnie, z bazy danych)
        T_mold: Temperatura formy [°C] (opcjonalnie, z bazy danych)
        T_eject: Temperatura wypychania [°C] (opcjonalnie, z bazy danych)
        thermal_diffusivity: Dyfuzyjność termiczna [m²/s] (opcjonalnie)
        correction_factor: Współczynnik korekcyjny (1.0-1.5 dla złożonych kształtów)
    
    Returns:
        CoolingTimeResult z czasem chłodzenia i parametrami
    
    Example:
        >>> result = calculate_cooling_time(2.5, "PP")
        >>> print(f"Czas chłodzenia: {result.cooling_time:.1f} s")
        Czas chłodzenia: 8.2 s
    
    References:
        - Ballman, R.L., Shusman, T. (1959) "Easy Way to Calculate Injection Molding Set-up Time"
        - Kazmer, D. - "Injection Mold Design Engineering", Chapter 7
    """
    # Rozwiąż alias materiału
    material = resolve_material_alias(material)
    
    # Pobierz właściwości materiału
    if material not in PLASTIC_THERMAL_PROPERTIES:
        available = ", ".join(sorted(PLASTIC_THERMAL_PROPERTIES.keys())[:20]) + "..."
        raise ValueError(f"Nieznany materiał: {material}. Dostępnych: {len(PLASTIC_THERMAL_PROPERTIES)}. Przykładowe: {available}")
    
    props = PLASTIC_THERMAL_PROPERTIES[material]
    
    # Użyj podanych wartości lub domyślnych z bazy
    alpha = thermal_diffusivity if thermal_diffusivity else props["alpha"]
    t_melt = T_melt if T_melt is not None else props["T_melt"]
    t_mold = T_mold if T_mold is not None else props["T_mold"]
    t_eject = T_eject if T_eject is not None else props["T_eject"]
    
    # Konwersja grubości na metry (połowa dla chłodzenia dwustronnego)
    h = (wall_thickness_mm / 2) / 1000  # m
    
    # Sprawdzenie warunku temperaturowego
    if t_eject <= t_mold:
        raise ValueError(f"Temperatura wypychania ({t_eject}°C) musi być większa niż temperatura formy ({t_mold}°C)")
    
    if t_melt <= t_eject:
        raise ValueError(f"Temperatura stopu ({t_melt}°C) musi być większa niż temperatura wypychania ({t_eject}°C)")
    
    # Wzór Ballman-Shusman
    temp_ratio = (4 / math.pi) * (t_melt - t_mold) / (t_eject - t_mold)
    cooling_time = (h**2 / (math.pi**2 * alpha)) * math.log(temp_ratio) * correction_factor
    
    formula = "t = (h²/π²α) × ln[(4/π)(Tm-Tw)/(Te-Tw)]"
    
    return CoolingTimeResult(
        cooling_time=cooling_time,
        wall_thickness=wall_thickness_mm,
        thermal_diffusivity=alpha,
        T_melt=t_melt,
        T_mold=t_mold,
        T_eject=t_eject,
        material=material,
        formula_used=formula
    )


def estimate_cooling_time_empirical(
    wall_thickness_mm: float,
    material_type: str = "crystalline"
) -> Tuple[float, float]:
    """
    Szybkie empiryczne oszacowanie czasu chłodzenia.
    
    Wzory empiryczne:
        - Materiały krystaliczne: t = 2.0-2.5 × h²
        - Materiały amorficzne: t = 1.5-2.0 × h²
    
    Gdzie h = grubość ścianki [mm]
    
    Args:
        wall_thickness_mm: Grubość ścianki [mm]
        material_type: "crystalline" lub "amorphous"
    
    Returns:
        Tuple (min_time, max_time) w sekundach
    
    Example:
        >>> min_t, max_t = estimate_cooling_time_empirical(2.5, "crystalline")
        >>> print(f"Szacowany czas: {min_t:.1f} - {max_t:.1f} s")
    """
    h = wall_thickness_mm
    
    if material_type.lower() in ["crystalline", "semi-crystalline", "semicrystalline", "krystaliczny"]:
        return (2.0 * h**2, 2.5 * h**2)
    else:
        return (1.5 * h**2, 2.0 * h**2)


def calculate_cooling_time_cylinder(
    diameter_mm: float,
    material: str = "PP",
    T_melt: Optional[float] = None,
    T_mold: Optional[float] = None,
    T_eject: Optional[float] = None,
) -> CoolingTimeResult:
    """
    Oblicza czas chłodzenia dla geometrii cylindrycznej (rdzenie, tuleje).
    
    Wzór dla cylindra (chłodzenie z zewnątrz):
        t_cool = (D²) / (23.14 × α) × ln[(0.692) × (T_melt - T_mold) / (T_eject - T_mold)]
    
    Args:
        diameter_mm: Średnica cylindra [mm]
        material: Kod materiału
        T_melt, T_mold, T_eject: Temperatury [°C]
    
    Returns:
        CoolingTimeResult
    """
    material = resolve_material_alias(material)
    
    if material not in PLASTIC_THERMAL_PROPERTIES:
        raise ValueError(f"Nieznany materiał: {material}")
    
    props = PLASTIC_THERMAL_PROPERTIES[material]
    alpha = props["alpha"]
    t_melt = T_melt if T_melt is not None else props["T_melt"]
    t_mold = T_mold if T_mold is not None else props["T_mold"]
    t_eject = T_eject if T_eject is not None else props["T_eject"]
    
    D = diameter_mm / 1000  # m
    
    temp_ratio = 0.692 * (t_melt - t_mold) / (t_eject - t_mold)
    cooling_time = (D**2 / (23.14 * alpha)) * math.log(temp_ratio)
    
    return CoolingTimeResult(
        cooling_time=max(0, cooling_time),
        wall_thickness=diameter_mm,
        thermal_diffusivity=alpha,
        T_melt=t_melt,
        T_mold=t_mold,
        T_eject=t_eject,
        material=material,
        formula_used="t = (D²/23.14α) × ln[0.692(Tm-Tw)/(Te-Tw)] [cylinder]"
    )


# =============================================================================
# FUNKCJE OBLICZENIOWE - PRZEPŁYW I TRANSFER CIEPŁA
# =============================================================================

def calculate_reynolds_number(
    flow_rate_lpm: float,
    channel_diameter_mm: float,
    water_temp_C: int = 25
) -> ReynoldsResult:
    """
    Oblicza liczbę Reynoldsa dla przepływu chłodziwa w kanale.
    
    IMD-14: Reynolds Number Calculation
    
    Wzór:
        Re = (4 × Q) / (π × D × ν)
    
    Lub równoważnie:
        Re = (V × D) / ν
    
    Gdzie:
        Q = natężenie przepływu [m³/s]
        D = średnica kanału [m]
        ν = lepkość kinematyczna [m²/s]
        V = prędkość przepływu [m/s]
    
    Reżimy przepływu:
        - Re < 2300: laminarny (słaby transfer ciepła)
        - 2300 ≤ Re < 4000: przejściowy
        - Re ≥ 4000: turbulentny (dobry transfer ciepła)
        - Re = 4000-8000: optymalny zakres
    
    Args:
        flow_rate_lpm: Natężenie przepływu [l/min]
        channel_diameter_mm: Średnica kanału [mm]
        water_temp_C: Temperatura wody [°C]
    
    Returns:
        ReynoldsResult z liczbą Re i charakterystyką przepływu
    
    Example:
        >>> result = calculate_reynolds_number(4.0, 10.0, 25)
        >>> print(f"Re = {result.reynolds_number:.0f}, {result.flow_regime.value}")
    """
    # Pobierz właściwości wody
    water_props = get_water_properties(water_temp_C)
    nu = water_props["nu"]  # Lepkość kinematyczna [m²/s]
    
    # Konwersje jednostek
    Q = flow_rate_lpm / (60 * 1000)  # l/min -> m³/s
    D = channel_diameter_mm / 1000    # mm -> m
    
    # Prędkość przepływu
    A = math.pi * (D/2)**2  # Pole przekroju [m²]
    V = Q / A               # Prędkość [m/s]
    
    # Liczba Reynoldsa
    Re = (V * D) / nu
    
    # Określ reżim przepływu
    if Re < 2300:
        regime = FlowRegime.LAMINAR
        is_optimal = False
        recommendation = f"Zwiększ przepływ do min. {calculate_required_flow_rate(4000, channel_diameter_mm, water_temp_C):.1f} l/min dla Re=4000"
    elif Re < 4000:
        regime = FlowRegime.TRANSITION
        is_optimal = False
        recommendation = f"Zwiększ przepływ do {calculate_required_flow_rate(4000, channel_diameter_mm, water_temp_C):.1f} l/min dla optymalnego Re=4000"
    else:
        regime = FlowRegime.TURBULENT
        is_optimal = 4000 <= Re <= 8000
        if Re > 10000:
            recommendation = "Bardzo wysoki Re - zwiększone straty ciśnienia"
        elif Re > 8000:
            recommendation = "Re powyżej optymalnego zakresu 4000-8000"
        else:
            recommendation = "Optymalny zakres Re dla transferu ciepła"
    
    return ReynoldsResult(
        reynolds_number=Re,
        flow_regime=regime,
        velocity=V,
        channel_diameter=channel_diameter_mm,
        kinematic_viscosity=nu,
        is_optimal=is_optimal,
        recommendation=recommendation
    )


def calculate_required_flow_rate(
    target_reynolds: float,
    channel_diameter_mm: float,
    water_temp_C: int = 25
) -> float:
    """
    Oblicza wymagany przepływ dla osiągnięcia docelowej liczby Re.
    
    Args:
        target_reynolds: Docelowa liczba Reynoldsa
        channel_diameter_mm: Średnica kanału [mm]
        water_temp_C: Temperatura wody [°C]
    
    Returns:
        Wymagany przepływ [l/min]
    
    Example:
        >>> flow = calculate_required_flow_rate(5000, 10.0, 25)
        >>> print(f"Wymagany przepływ: {flow:.2f} l/min")
    """
    water_props = get_water_properties(water_temp_C)
    nu = water_props["nu"]
    
    D = channel_diameter_mm / 1000  # m
    
    # Re = (4*Q)/(π*D*ν) -> Q = (Re*π*D*ν)/4
    Q = (target_reynolds * math.pi * D * nu) / 4  # m³/s
    
    return Q * 60 * 1000  # l/min


def calculate_nusselt_number(
    reynolds_number: float,
    prandtl_number: float,
    channel_length_mm: float = 100,
    channel_diameter_mm: float = 10
) -> Tuple[float, str]:
    """
    Oblicza liczbę Nusselta dla przepływu w rurze.
    
    IMD-15: Nusselt Number Calculation
    
    Wzory:
        - Przepływ laminarny (Re < 2300):
          Nu = 3.66 (stała temp. ścianki) lub
          Nu = 4.36 (stały strumień ciepła)
        
        - Przepływ turbulentny (Re > 4000):
          Dittus-Boelter: Nu = 0.023 × Re^0.8 × Pr^0.4
          
        - Przepływ przejściowy (2300 < Re < 4000):
          Interpolacja liniowa
    
    Args:
        reynolds_number: Liczba Reynoldsa
        prandtl_number: Liczba Prandtla
        channel_length_mm: Długość kanału [mm]
        channel_diameter_mm: Średnica kanału [mm]
    
    Returns:
        Tuple (Nu, formula_used)
    """
    L_D = channel_length_mm / channel_diameter_mm
    
    if reynolds_number < 2300:
        # Laminarny - Sieder-Tate dla rozwijającego się przepływu
        if L_D < 20:
            # Krótki kanał - wyższy Nu
            Nu = 1.86 * (reynolds_number * prandtl_number * channel_diameter_mm / channel_length_mm)**(1/3)
            Nu = max(Nu, 3.66)
            formula = "Nu = 1.86(Re×Pr×D/L)^(1/3) [laminar, developing]"
        else:
            Nu = 3.66
            formula = "Nu = 3.66 [laminar, fully developed]"
            
    elif reynolds_number > 4000:
        # Turbulentny - Dittus-Boelter
        Nu = 0.023 * reynolds_number**0.8 * prandtl_number**0.4
        formula = "Nu = 0.023×Re^0.8×Pr^0.4 [Dittus-Boelter]"
        
    else:
        # Przejściowy - interpolacja
        Nu_lam = 3.66
        Nu_turb = 0.023 * 4000**0.8 * prandtl_number**0.4
        fraction = (reynolds_number - 2300) / (4000 - 2300)
        Nu = Nu_lam + fraction * (Nu_turb - Nu_lam)
        formula = "Nu = interpolacja laminarna/turbulentna [transition]"
    
    return Nu, formula


def calculate_convective_heat_transfer_coeff(
    flow_rate_lpm: float,
    channel_diameter_mm: float,
    water_temp_C: int = 25,
    channel_length_mm: float = 100
) -> HeatTransferResult:
    """
    Oblicza współczynnik przejmowania ciepła dla przepływu w kanale.
    
    IMD-15: Convective Heat Transfer Coefficient
    
    Wzór:
        h = (Nu × k) / D
    
    Gdzie:
        h = współczynnik przejmowania ciepła [W/m²·K]
        Nu = liczba Nusselta [-]
        k = przewodność cieplna wody [W/m·K]
        D = średnica kanału [m]
    
    Args:
        flow_rate_lpm: Przepływ [l/min]
        channel_diameter_mm: Średnica kanału [mm]
        water_temp_C: Temperatura wody [°C]
        channel_length_mm: Długość kanału [mm]
    
    Returns:
        HeatTransferResult z Nu, h i parametrami
    
    Example:
        >>> result = calculate_convective_heat_transfer_coeff(4.0, 10.0, 25)
        >>> print(f"h = {result.heat_transfer_coeff:.0f} W/m²·K")
    """
    # Oblicz Re
    re_result = calculate_reynolds_number(flow_rate_lpm, channel_diameter_mm, water_temp_C)
    Re = re_result.reynolds_number
    
    # Pobierz właściwości wody
    water_props = get_water_properties(water_temp_C)
    Pr = water_props["Pr"]
    k_water = water_props["k"]
    
    # Oblicz Nu
    Nu, formula = calculate_nusselt_number(Re, Pr, channel_length_mm, channel_diameter_mm)
    
    # Oblicz h
    D = channel_diameter_mm / 1000  # m
    h = (Nu * k_water) / D
    
    return HeatTransferResult(
        nusselt_number=Nu,
        heat_transfer_coeff=h,
        reynolds_number=Re,
        prandtl_number=Pr,
        formula_used=formula
    )


# =============================================================================
# FUNKCJE OBLICZENIOWE - BILANS CIEPLNY
# =============================================================================

def calculate_heat_to_remove(
    shot_weight_g: float,
    material: str,
    cycle_time_s: float,
    efficiency: float = 0.95
) -> Dict[str, float]:
    """
    Oblicza ilość ciepła do usunięcia z formy.
    
    IMD-18: Heat Removal Calculation
    
    Wzór:
        Q = m × Cp × ΔT
        P = Q / t_cycle
    
    Args:
        shot_weight_g: Masa wtrysku [g]
        material: Kod materiału
        cycle_time_s: Czas cyklu [s]
        efficiency: Sprawność (0.9-1.0) - część ciepła oddawana przez formę
    
    Returns:
        Dict z:
            - delta_T: Różnica temperatur [°C]
            - heat_per_shot_J: Ciepło na wtrysk [J]
            - heat_per_shot_kJ: Ciepło na wtrysk [kJ]
            - heat_rate_W: Moc cieplna [W]
            - heat_rate_kW: Moc cieplna [kW]
    """
    material = resolve_material_alias(material)
    
    if material not in PLASTIC_THERMAL_PROPERTIES:
        raise ValueError(f"Nieznany materiał: {material}")
    
    props = PLASTIC_THERMAL_PROPERTIES[material]
    
    Cp = props["Cp"]       # J/kg·K
    T_melt = props["T_melt"]
    T_eject = props["T_eject"]
    
    delta_T = T_melt - T_eject
    mass_kg = shot_weight_g / 1000
    
    # Ciepło do usunięcia
    Q = mass_kg * Cp * delta_T * efficiency
    
    # Moc cieplna
    P = Q / cycle_time_s
    
    return {
        "delta_T": delta_T,
        "heat_per_shot_J": Q,
        "heat_per_shot_kJ": Q / 1000,
        "heat_rate_W": P,
        "heat_rate_kW": P / 1000,
    }


def calculate_coolant_temperature_rise(
    heat_rate_W: float,
    flow_rate_lpm: float,
    water_temp_C: int = 25
) -> float:
    """
    Oblicza wzrost temperatury chłodziwa przy przepływie przez formę.
    
    Wzór:
        ΔT = Q / (ṁ × Cp)
    
    Gdzie:
        Q = moc cieplna [W]
        ṁ = masowy przepływ [kg/s]
        Cp = ciepło właściwe wody [J/kg·K]
    
    Zalecany wzrost: ΔT ≤ 3-5°C
    
    Args:
        heat_rate_W: Moc cieplna do odprowadzenia [W]
        flow_rate_lpm: Przepływ chłodziwa [l/min]
        water_temp_C: Temperatura wody [°C]
    
    Returns:
        Wzrost temperatury chłodziwa [°C]
    """
    water_props = get_water_properties(water_temp_C)
    rho = water_props["rho"]  # kg/m³
    Cp = water_props["Cp"]    # J/kg·K
    
    # Przepływ masowy
    Q_vol = flow_rate_lpm / (60 * 1000)  # m³/s
    m_dot = rho * Q_vol                   # kg/s
    
    # Wzrost temperatury
    delta_T = heat_rate_W / (m_dot * Cp)
    
    return delta_T


def calculate_required_flow_for_delta_T(
    heat_rate_W: float,
    target_delta_T: float,
    water_temp_C: int = 25
) -> float:
    """
    Oblicza wymagany przepływ dla zadanego wzrostu temperatury.
    
    Args:
        heat_rate_W: Moc cieplna [W]
        target_delta_T: Docelowy wzrost temperatury [°C]
        water_temp_C: Temperatura wody [°C]
    
    Returns:
        Wymagany przepływ [l/min]
    """
    water_props = get_water_properties(water_temp_C)
    rho = water_props["rho"]
    Cp = water_props["Cp"]
    
    # ṁ = Q / (Cp × ΔT)
    m_dot = heat_rate_W / (Cp * target_delta_T)  # kg/s
    Q_vol = m_dot / rho  # m³/s
    
    return Q_vol * 60 * 1000  # l/min


# =============================================================================
# FUNKCJE OBLICZENIOWE - PROJEKTOWANIE KANAŁÓW
# =============================================================================

def design_cooling_channels(
    part_surface_area_cm2: float,
    projected_area_cm2: float,
    wall_thickness_mm: float,
    material: str = "PP",
    channel_diameter_mm: Optional[float] = None,
    target_delta_T: float = 5.0,
    water_temp_C: int = 25,
    cycle_time_s: Optional[float] = None
) -> CoolingChannelResult:
    """
    Projektuje układ kanałów chłodzących dla formy.
    
    IMD-16: Cooling Channel Layout Design
    
    Zasady projektowania:
        1. Średnica kanału: D = (1.5-2.0) × grubość ścianki, min 6mm
        2. Głębokość: 1.5D - 2.0D od powierzchni
        3. Rozstaw: 3D - 5D między osiami
    
    Args:
        part_surface_area_cm2: Powierzchnia wypraski [cm²]
        projected_area_cm2: Rzutowana powierzchnia [cm²]
        wall_thickness_mm: Grubość ścianki [mm]
        material: Kod materiału
        channel_diameter_mm: Średnica kanału [mm] (opcjonalnie)
        target_delta_T: Docelowy wzrost temp. chłodziwa [°C]
        water_temp_C: Temperatura wody [°C]
        cycle_time_s: Czas cyklu [s] (opcjonalnie, szacowany jeśli brak)
    
    Returns:
        CoolingChannelResult z parametrami układu
    """
    material = resolve_material_alias(material)
    
    # Dobór średnicy kanału
    if channel_diameter_mm is None:
        # Reguła: D = 1.5-2.0 × grubość, min 6mm, max 14mm
        D = max(6, min(14, 1.8 * wall_thickness_mm))
        D = round(D)  # Zaokrąglij do całości
    else:
        D = channel_diameter_mm
    
    # Głębokość i rozstaw
    depth = 1.8 * D      # Głębokość od powierzchni
    pitch = 3.5 * D      # Rozstaw między kanałami
    
    # Oszacuj czas cyklu jeśli nie podano
    if cycle_time_s is None:
        try:
            cool_result = calculate_cooling_time(wall_thickness_mm, material)
            cycle_time_s = cool_result.cooling_time + 8  # +8s na wtrysk, otwarcie, etc.
        except (ValueError, KeyError, TypeError) as e:
            logger.info(f"Warning: Failed to calculate cooling time ({e}), using default 20s")
            cycle_time_s = 20  # Domyślnie
    
    # Oszacuj masę wtrysku (zakładając płytę)
    if material in PLASTIC_THERMAL_PROPERTIES:
        props = PLASTIC_THERMAL_PROPERTIES[material]
        rho = props["rho"]  # kg/m³
    else:
        rho = 1000  # Domyślna gęstość
    
    volume_cm3 = part_surface_area_cm2 * (wall_thickness_mm / 10)  # cm³
    mass_g = volume_cm3 * rho / 1000
    
    # Ciepło do odprowadzenia
    heat_data = calculate_heat_to_remove(mass_g, material, cycle_time_s)
    heat_rate = heat_data["heat_rate_W"]
    
    # Wymagany przepływ
    flow_rate = calculate_required_flow_for_delta_T(heat_rate, target_delta_T, water_temp_C)
    
    # Liczba kanałów
    # Zakładamy szerokość formy ≈ sqrt(projected_area)
    mold_width = math.sqrt(projected_area_cm2) * 10  # mm
    n_channels = max(2, int(mold_width / pitch))
    
    # Długość kanałów
    total_length = mold_width * n_channels  # mm
    
    # Powierzchnia wymiany ciepła
    heat_transfer_area = math.pi * D * total_length / 100  # cm²
    
    return CoolingChannelResult(
        channel_diameter=D,
        channel_depth=round(depth, 1),
        channel_pitch=round(pitch, 1),
        total_length=total_length,
        number_of_channels=n_channels,
        heat_transfer_area=round(heat_transfer_area, 1),
        required_flow_rate=round(flow_rate, 2)
    )


def calculate_cooling_channel_length(
    heat_rate_W: float,
    channel_diameter_mm: float,
    flow_rate_lpm: float,
    T_mold_surface: float,
    T_coolant_inlet: float,
    water_temp_C: int = 25
) -> Dict[str, float]:
    """
    Oblicza wymaganą długość kanałów chłodzących.
    
    Wzór:
        L = Q / (h × π × D × LMTD)
    
    Gdzie:
        Q = moc cieplna [W]
        h = współczynnik przejmowania ciepła [W/m²·K]
        D = średnica kanału [m]
        LMTD = logarytmiczna średnia różnica temperatur [°C]
    
    Args:
        heat_rate_W: Moc cieplna do odprowadzenia [W]
        channel_diameter_mm: Średnica kanału [mm]
        flow_rate_lpm: Przepływ chłodziwa [l/min]
        T_mold_surface: Temperatura powierzchni formy [°C]
        T_coolant_inlet: Temperatura chłodziwa na wejściu [°C]
        water_temp_C: Temperatura wody do obliczeń właściwości [°C]
    
    Returns:
        Dict z wymaganą długością i parametrami
    """
    # Oblicz współczynnik h
    ht_result = calculate_convective_heat_transfer_coeff(
        flow_rate_lpm, channel_diameter_mm, water_temp_C
    )
    h = ht_result.heat_transfer_coeff
    
    # Oblicz wzrost temperatury chłodziwa
    dT_coolant = calculate_coolant_temperature_rise(heat_rate_W, flow_rate_lpm, water_temp_C)
    T_coolant_outlet = T_coolant_inlet + dT_coolant
    
    # LMTD - logarytmiczna średnia różnica temperatur
    dT1 = T_mold_surface - T_coolant_inlet  # Różnica na wejściu
    dT2 = T_mold_surface - T_coolant_outlet  # Różnica na wyjściu
    
    if dT1 <= 0 or dT2 <= 0:
        raise ValueError("Temperatura chłodziwa nie może być wyższa niż temperatura formy")
    
    if abs(dT1 - dT2) < 0.1:
        LMTD = (dT1 + dT2) / 2
    else:
        LMTD = (dT1 - dT2) / math.log(dT1 / dT2)
    
    # Wymagana długość kanału
    D = channel_diameter_mm / 1000  # m
    L = heat_rate_W / (h * math.pi * D * LMTD)  # m
    
    return {
        "required_length_m": L,
        "required_length_mm": L * 1000,
        "heat_transfer_coeff": h,
        "lmtd": LMTD,
        "coolant_temp_rise": dT_coolant,
        "coolant_outlet_temp": T_coolant_outlet
    }


# =============================================================================
# FUNKCJE POMOCNICZE
# =============================================================================

@lru_cache(maxsize=50)
def get_water_properties(temperature_C: int) -> Dict[str, float]:
    """
    Zwraca właściwości wody dla danej temperatury (cached).

    Args:
        temperature_C: Temperatura [°C]

    Returns:
        Dict z właściwościami wody
    """
    if temperature_C not in WATER_PROPERTIES:
        available = list(WATER_PROPERTIES.keys())
        temperature_C = min(available, key=lambda x: abs(x - temperature_C))

    return WATER_PROPERTIES[temperature_C].copy()


@lru_cache(maxsize=500)
def get_plastic_thermal_properties(material: str) -> Dict[str, float]:
    """
    Zwraca właściwości termiczne tworzywa (cached).

    Args:
        material: Kod materiału lub alias

    Returns:
        Dict z właściwościami materiału
    """
    material = resolve_material_alias(material)

    if material not in PLASTIC_THERMAL_PROPERTIES:
        available = ", ".join(sorted(PLASTIC_THERMAL_PROPERTIES.keys())[:15]) + "..."
        raise ValueError(f"Nieznany materiał: {material}. Dostępnych: {len(PLASTIC_THERMAL_PROPERTIES)}. Przykładowe: {available}")

    return PLASTIC_THERMAL_PROPERTIES[material].copy()


@lru_cache(maxsize=1)
def list_available_materials() -> List[str]:
    """Zwraca listę dostępnych materiałów (cached)."""
    return sorted(PLASTIC_THERMAL_PROPERTIES.keys())


def calculate_thermal_diffusivity(
    thermal_conductivity: float,
    density: float,
    specific_heat: float
) -> float:
    """
    Oblicza dyfuzyjność termiczną materiału.
    
    α = k / (ρ × Cp)
    
    Args:
        thermal_conductivity: Przewodność cieplna k [W/m·K]
        density: Gęstość ρ [kg/m³]
        specific_heat: Ciepło właściwe Cp [J/kg·K]
    
    Returns:
        Dyfuzyjność termiczna α [m²/s]
    """
    return thermal_conductivity / (density * specific_heat)


def get_material_info(material: str) -> Dict[str, Any]:
    """
    Zwraca pełne informacje o materiale z material_database.
    
    Args:
        material: Kod materiału lub alias
        
    Returns:
        Pełny słownik danych materiału
    """
    material = resolve_material_alias(material)
    data = get_material(material)
    if data is None:
        raise ValueError(f"Nieznany materiał: {material}")
    return data


# =============================================================================
# PRZYKŁADY UŻYCIA
# =============================================================================

if __name__ == "__main__":
    logger.info("=" * 70)
    logger.info("MODUŁ OBLICZEŃ SYSTEMU CHŁODZENIA - WERSJA 2.0")
    logger.info("Zintegrowany z material_database.py")
    logger.info("=" * 70)
    
    logger.info(f"\nDostępnych materiałów: {len(PLASTIC_THERMAL_PROPERTIES)}")
    
    # Przykład 1: Czas chłodzenia
    logger.info("\n1. CZAS CHŁODZENIA (Ballman-Shusman)")
    logger.info("-" * 50)
    
    result1 = calculate_cooling_time(2.5, "ABS")
    logger.info(f"   Materiał: {result1.material}")
    logger.info(f"   Grubość ścianki: {result1.wall_thickness} mm")
    logger.info(f"   Temperatury: T_melt={result1.T_melt}°C, T_mold={result1.T_mold}°C, T_eject={result1.T_eject}°C")
    logger.info(f"   Czas chłodzenia: {result1.cooling_time:.1f} s")
    logger.info(f"   Wzór: {result1.formula_used}")
    
    # Porównanie materiałów
    logger.info("\n   Porównanie dla h=3.0mm:")
    for mat in ["PP", "ABS", "PC", "PA66", "PEEK"]:
        r = calculate_cooling_time(3.0, mat)
        logger.info(f"   {mat:8s}: t_cool = {r.cooling_time:.1f} s")
    
    # Przykład 2: Szybkie szacowanie
    logger.info("\n2. SZYBKIE SZACOWANIE CZASU CHŁODZENIA")
    logger.info("-" * 50)
    
    min_t, max_t = estimate_cooling_time_empirical(2.5, "amorphous")
    logger.info(f"   Grubość: 2.5mm, materiał amorficzny")
    logger.info(f"   Szacowany czas: {min_t:.1f} - {max_t:.1f} s")
    
    min_t, max_t = estimate_cooling_time_empirical(2.5, "crystalline")
    logger.info(f"   Grubość: 2.5mm, materiał krystaliczny")
    logger.info(f"   Szacowany czas: {min_t:.1f} - {max_t:.1f} s")
    
    # Przykład 3: Liczba Reynoldsa
    logger.info("\n3. LICZBA REYNOLDSA I REŻIM PRZEPŁYWU")
    logger.info("-" * 50)
    
    result3 = calculate_reynolds_number(4.0, 10.0, 25)
    logger.info(f"   Przepływ: 4.0 l/min, Ø kanału: 10mm, T_wody: 25°C")
    logger.info(f"   Re = {result3.reynolds_number:.0f}")
    logger.info(f"   Reżim: {result3.flow_regime.value}")
    logger.info(f"   Prędkość: {result3.velocity:.2f} m/s")
    logger.info(f"   Optymalny (4000-8000): {result3.is_optimal}")
    logger.info(f"   Zalecenie: {result3.recommendation}")
    
    # Przykład 4: Transfer ciepła
    logger.info("\n4. WSPÓŁCZYNNIK PRZEJMOWANIA CIEPŁA")
    logger.info("-" * 50)
    
    result4 = calculate_convective_heat_transfer_coeff(4.0, 10.0, 25)
    logger.info(f"   Przepływ: 4.0 l/min, Ø10mm")
    logger.info(f"   Re = {result4.reynolds_number:.0f}")
    logger.info(f"   Pr = {result4.prandtl_number:.2f}")
    logger.info(f"   Nu = {result4.nusselt_number:.1f}")
    logger.info(f"   h = {result4.heat_transfer_coeff:.0f} W/m²·K")
    
    # Przykład 5: Ciepło do usunięcia
    logger.info("\n5. CIEPŁO DO USUNIĘCIA Z FORMY")
    logger.info("-" * 50)
    
    result5 = calculate_heat_to_remove(80.0, "PP", 18.0)
    logger.info(f"   Masa wtrysku: 80g, Materiał: PP, Cykl: 18s")
    logger.info(f"   ΔT = {result5['delta_T']}°C")
    logger.info(f"   Ciepło/wtrysk: {result5['heat_per_shot_kJ']:.1f} kJ")
    logger.info(f"   Moc cieplna: {result5['heat_rate_W']:.0f} W = {result5['heat_rate_kW']:.2f} kW")
    
    # Przykład 6: Projektowanie kanałów
    logger.info("\n6. PROJEKTOWANIE KANAŁÓW CHŁODZĄCYCH")
    logger.info("-" * 50)
    
    result6 = design_cooling_channels(250, 120, 2.5, "ABS")
    logger.info(f"   Powierzchnia części: 250 cm², Rzut: 120 cm²")
    logger.info(f"   Średnica kanału: Ø{result6.channel_diameter}mm")
    logger.info(f"   Głębokość od powierzchni: {result6.channel_depth}mm")
    logger.info(f"   Rozstaw kanałów: {result6.channel_pitch}mm")
    logger.info(f"   Liczba kanałów: {result6.number_of_channels}")
    logger.info(f"   Całkowita długość: {result6.total_length:.0f}mm")
    logger.info(f"   Powierzchnia wymiany: {result6.heat_transfer_area:.0f} cm²")
    logger.info(f"   Wymagany przepływ: {result6.required_flow_rate:.1f} l/min")
    
    # Test aliasów
    logger.info("\n7. TEST ALIASÓW MATERIAŁÓW")
    logger.info("-" * 50)
    
    aliases = ["NYLON66", "DELRIN", "ACRYLIC", "POLYCARBONATE"]
    for alias in aliases:
        resolved = resolve_material_alias(alias)
        logger.info(f"   {alias} -> {resolved}")
    
    logger.info("\n" + "=" * 70)
    logger.info("PODSUMOWANIE")
    logger.info("=" * 70)
    logger.info(f"\nMATERIAŁY TWORZYW: {len(PLASTIC_THERMAL_PROPERTIES)}")
    logger.info(f"WŁAŚCIWOŚCI WODY: temperatury {list(WATER_PROPERTIES.keys())}°C")
    logger.info(f"STALE NARZĘDZIOWE: {len(STEEL_THERMAL_CONDUCTIVITY)}")
    
    # Pokaż kilka przykładowych materiałów
    logger.info("\nPrzykładowe materiały:")
    sample_materials = ["PP", "ABS", "PC", "PA66", "POM", "PEEK", "TPU", "PLA"]
    for mat in sample_materials:
        if mat in PLASTIC_THERMAL_PROPERTIES:
            props = PLASTIC_THERMAL_PROPERTIES[mat]
            logger.info(f"  {mat:8s}: k={props['k']:.2f} W/m·K, T_melt={props['T_melt']}°C, T_mold={props['T_mold']}°C")
