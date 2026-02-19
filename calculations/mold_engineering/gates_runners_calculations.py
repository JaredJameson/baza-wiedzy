"""
Gates and Runners Calculations for Injection Mold Design
=========================================================

Moduł zawiera obliczenia inżynierskie dla projektowania:
- Przewężek (gates) - różne typy i rozmiary
- Kanałów wlewowych (runners) - cold runner, balansowanie
- Strat ciśnienia w systemie wlewowym
- Współczynników ścinania i L/T ratio

Źródła:
- Fattori, J. - "How to Properly Size Gates, Runners and Sprues" (Plastics Technology, 2020-2022)
- Beaumont, J. - "Runner and Gating Design Handbook" (Hanser, 2004)
- Hatch, B. - "The Troubleshooter: Sizing Runners/Gates" (Plastics Today)
- TORAY - "Gate Design Technical Manual" (Amilan)
- Kazmer, D. - "Injection Mold Design Engineering" (Hanser, 2007)
- Menges/Mohren - "How to Make Injection Molds" (3rd ed.)
- Material suppliers: BASF, DuPont, Bayer - Processing Guidelines

Tematy IMD: 46-49, 129-139, 179

Autor: Mold Engineering Knowledge Base
Wersja: 1.0.0
Data: 2024
"""

from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass, field
from enum import Enum
import math
import logging

logger = logging.getLogger(__name__)

# =============================================================================
# ENUMERACJE
# =============================================================================

class GateType(Enum):
    """Typy przewężek wtryskowych"""
    EDGE = "edge"                      # Przewężka krawędziowa (prostokątna)
    TAB = "tab"                        # Przewężka zakładkowa
    FAN = "fan"                        # Przewężka wachlarzowa
    FILM = "film"                      # Przewężka filmowa (flash gate)
    DIAPHRAGM = "diaphragm"            # Przewężka membranowa
    RING = "ring"                      # Przewężka pierścieniowa (disc gate)
    SPOKE = "spoke"                    # Przewężka szprychowa (4-point)
    PIN_POINT = "pin_point"            # Przewężka punktowa (3-plate mold)
    SUBMARINE = "submarine"            # Przewężka tunelowa (sub-gate)
    CASHEW = "cashew"                  # Przewężka nerkowcowa (banana gate)
    HOT_TIP = "hot_tip"                # Hot tip (gorącokanałowa otwarta)
    VALVE_GATE = "valve_gate"          # Valve gate (gorącokanałowa z zaworem)
    DIRECT = "direct"                  # Wlew bezpośredni (sprue gate)


class RunnerShape(Enum):
    """Kształty przekroju kanałów wlewowych"""
    FULL_ROUND = "full_round"          # Okrągły (pełny) - najlepszy
    TRAPEZOID = "trapezoid"            # Trapezowy (modified trapezoid)
    HALF_ROUND = "half_round"          # Półokrągły
    PARABOLIC = "parabolic"            # Paraboliczny
    RECTANGULAR = "rectangular"        # Prostokątny (nie zalecany)


class RunnerLayout(Enum):
    """Układy kanałów wlewowych"""
    LINEAR = "linear"                  # Liniowy (w jednym rzędzie)
    H_PATTERN = "h_pattern"            # Wzór H (naturalnie zbalansowany)
    X_PATTERN = "x_pattern"            # Wzór X (4 gniazda)
    FISHBONE = "fishbone"              # Ość ryby (nie zalecany)
    RADIAL = "radial"                  # Promienisty (od środka)


class MaterialFlowGroup(Enum):
    """Grupy płynięcia materiałów (do doboru przewężek)"""
    EASY_FLOW = "easy_flow"            # Łatwo płynące (PE, PP, PS)
    MEDIUM_FLOW = "medium_flow"        # Średnio płynące (ABS, SAN, PA)
    DIFFICULT_FLOW = "difficult_flow"  # Trudno płynące (PC, PMMA, POM)
    VERY_DIFFICULT = "very_difficult"  # Bardzo trudne (PVC rigid, PC-GF)


class SubmarineGateShape(Enum):
    """Kształty przekroju przewężki tunelowej"""
    ELLIPTICAL = "elliptical"          # Eliptyczny (najczęstszy)
    D_SHAPE = "d_shape"                # D-kształtny
    CHISEL = "chisel"                  # Dłutowy (najlepsza wytrzymałość)
    BALL = "ball"                      # Kulowy


# =============================================================================
# DATACLASSES - STRUKTURY DANYCH
# =============================================================================

@dataclass
class GateDesignResult:
    """Wynik projektowania przewężki"""
    gate_type: GateType
    width_mm: float                    # Szerokość [mm]
    height_mm: float                   # Wysokość (grubość) [mm]
    depth_mm: Optional[float] = None   # Głębokość (dla submarine) [mm]
    land_length_mm: float = 0.8        # Długość strefy przewężki [mm]
    diameter_mm: Optional[float] = None  # Średnica (dla pin point) [mm]
    angle_deg: Optional[float] = None  # Kąt (dla submarine) [°]
    taper_deg: Optional[float] = None  # Zbieżność [°]
    flow_area_mm2: float = 0.0         # Pole przekroju przepływu [mm²]
    shear_rate_1_s: Optional[float] = None  # Szybkość ścinania [1/s]
    notes: List[str] = field(default_factory=list)


@dataclass
class RunnerDesignResult:
    """Wynik projektowania kanału wlewowego"""
    runner_shape: RunnerShape
    diameter_mm: float                 # Średnica/wymiar główny [mm]
    hydraulic_diameter_mm: float       # Średnica hydrauliczna [mm]
    length_mm: float                   # Długość [mm]
    flow_area_mm2: float               # Pole przekroju [mm²]
    volume_mm3: float                  # Objętość [mm³]
    efficiency: float                  # Wydajność przepływu (0-1)
    pressure_drop_mpa: Optional[float] = None
    notes: List[str] = field(default_factory=list)


@dataclass
class FeedSystemResult:
    """Wynik projektowania całego systemu zasilania"""
    sprue_diameter_mm: float
    primary_runner: RunnerDesignResult
    secondary_runners: List[RunnerDesignResult]
    gates: List[GateDesignResult]
    total_volume_mm3: float
    total_projected_area_mm2: float
    runner_to_part_ratio: float        # Stosunek objętości kanałów do części
    is_balanced: bool
    estimated_fill_time_s: float
    notes: List[str] = field(default_factory=list)


@dataclass
class ShearRateResult:
    """Wynik obliczeń szybkości ścinania"""
    shear_rate_1_s: float              # Szybkość ścinania [1/s]
    max_allowed_1_s: float             # Maksymalna dozwolona [1/s]
    is_acceptable: bool                # Czy w dopuszczalnym zakresie
    flow_velocity_m_s: float           # Prędkość przepływu [m/s]
    volumetric_flow_rate_mm3_s: float  # Natężenie objętościowe [mm³/s]
    notes: List[str] = field(default_factory=list)


@dataclass
class LTRatioResult:
    """Wynik analizy L/T ratio (Flow Length / Thickness)"""
    lt_ratio: float                    # Obliczony stosunek L/T
    max_lt_ratio: float                # Maksymalny dla materiału
    is_feasible: bool                  # Czy wypełnienie możliwe
    flow_length_mm: float              # Długość drogi płynięcia [mm]
    wall_thickness_mm: float           # Grubość ścianki [mm]
    recommended_gates: int             # Zalecana liczba przewężek
    notes: List[str] = field(default_factory=list)


# =============================================================================
# BAZY DANYCH MATERIAŁOWE
# =============================================================================

# Współczynniki głębokości przewężki (% grubości ścianki)
GATE_DEPTH_FACTORS: Dict[str, Dict[str, float]] = {
    # Material: {min_factor, typical_factor, max_factor}
    # Łatwo płynące - semicrystalline
    "PE-LD": {"min": 0.40, "typical": 0.50, "max": 0.60},
    "PE-HD": {"min": 0.40, "typical": 0.50, "max": 0.60},
    "PP": {"min": 0.40, "typical": 0.50, "max": 0.60},
    "PA6": {"min": 0.40, "typical": 0.50, "max": 0.60},
    "PA66": {"min": 0.40, "typical": 0.50, "max": 0.60},
    "PBT": {"min": 0.40, "typical": 0.50, "max": 0.60},
    # Średnio płynące - amorphous
    "PS": {"min": 0.60, "typical": 0.75, "max": 0.80},
    "ABS": {"min": 0.60, "typical": 0.75, "max": 0.80},
    "SAN": {"min": 0.60, "typical": 0.75, "max": 0.80},
    "ASA": {"min": 0.60, "typical": 0.75, "max": 0.80},
    "POM": {"min": 0.60, "typical": 0.75, "max": 0.80},
    "PMMA": {"min": 0.60, "typical": 0.75, "max": 0.85},
    # Trudno płynące - high viscosity
    "PC": {"min": 0.80, "typical": 0.90, "max": 0.95},
    "PC-ABS": {"min": 0.75, "typical": 0.85, "max": 0.90},
    "PVC-rigid": {"min": 0.70, "typical": 0.80, "max": 0.90},
    "PPO": {"min": 0.70, "typical": 0.80, "max": 0.90},
    "PSU": {"min": 0.75, "typical": 0.85, "max": 0.95},
    "PEI": {"min": 0.80, "typical": 0.90, "max": 0.95},
    "PEEK": {"min": 0.80, "typical": 0.90, "max": 0.95},
}

# Współczynniki szerokości przewężki (dla wzoru W = n × √A / 30)
GATE_WIDTH_FACTORS: Dict[str, float] = {
    # Easy flow (n = 0.6)
    "PE-LD": 0.6, "PE-HD": 0.6, "PS": 0.6,
    # Medium flow (n = 0.7)
    "PP": 0.7, "POM": 0.7, "PA6": 0.7, "PA66": 0.7,
    # Higher viscosity (n = 0.8)
    "ABS": 0.8, "SAN": 0.8, "CA": 0.8,
    # High viscosity (n = 0.9)
    "PC": 0.9, "PMMA": 0.9, "PVC-rigid": 0.9,
}

# Maksymalne szybkości ścinania [1/s] - przekroczenie powoduje degradację
MAX_SHEAR_RATES: Dict[str, float] = {
    "POM": 20000,
    "CA": 20000,
    "PVC-rigid": 20000,
    "PVC-flex": 30000,
    "PC": 40000,
    "PS": 40000,
    "ABS": 50000,
    "SAN": 50000,
    "PMMA": 40000,
    "PA6": 60000,
    "PA66": 60000,
    "PBT": 50000,
    "PET": 50000,
    "PP": 100000,
    "PE-LD": 100000,
    "PE-HD": 100000,
    "TPE": 40000,
    "TPU": 30000,
    "PSU": 30000,
    "PEI": 30000,
    "PEEK": 25000,
}

# L/T Ratio - maksymalne wartości przy standardowym ciśnieniu wtrysku
# (przy grubości ścianki 1mm, ciśnienie ~900 kgf/cm²)
LT_RATIOS: Dict[str, Dict[str, float]] = {
    # Material: {min_lt, typical_lt, max_lt}
    "PE-LD": {"min": 250, "typical": 270, "max": 300},
    "PE-HD": {"min": 200, "typical": 230, "max": 260},
    "PP": {"min": 220, "typical": 250, "max": 280},
    "PS": {"min": 180, "typical": 210, "max": 240},
    "ABS": {"min": 160, "typical": 190, "max": 220},
    "SAN": {"min": 150, "typical": 180, "max": 200},
    "PC": {"min": 70, "typical": 90, "max": 110},
    "PC-ABS": {"min": 100, "typical": 130, "max": 160},
    "PMMA": {"min": 120, "typical": 150, "max": 180},
    "POM": {"min": 130, "typical": 150, "max": 170},
    "PA6": {"min": 150, "typical": 170, "max": 200},
    "PA66": {"min": 140, "typical": 160, "max": 180},
    "PBT": {"min": 120, "typical": 140, "max": 160},
    "PET": {"min": 100, "typical": 120, "max": 140},
    "PVC-rigid": {"min": 80, "typical": 100, "max": 120},
    "PPO": {"min": 80, "typical": 100, "max": 120},
    "TPE": {"min": 120, "typical": 150, "max": 180},
}

# Współczynniki lepkości dla korekty średnicy kanałów
VISCOSITY_CORRECTION_FACTORS: Dict[str, float] = {
    # Low viscosity (semicrystalline) - no adjustment
    "PE-LD": 1.00, "PE-HD": 1.00, "PP": 1.00, "PA6": 1.00, "PA66": 1.00,
    # Medium viscosity (amorphous) - +10% flow area
    "PS": 1.05, "ABS": 1.05, "SAN": 1.05,  # sqrt(1.10) ≈ 1.05 for diameter
    # High viscosity - +20% flow area
    "PC": 1.10, "PMMA": 1.10, "PVC-rigid": 1.10,  # sqrt(1.20) ≈ 1.10
    "POM": 1.05,
}

# Wydajność przepływu dla różnych kształtów kanałów
# (stosunek pola przekroju do obwodu - wyższy = lepszy)
RUNNER_SHAPE_EFFICIENCY: Dict[RunnerShape, float] = {
    RunnerShape.FULL_ROUND: 1.00,      # Referencyjna wydajność
    RunnerShape.PARABOLIC: 0.95,
    RunnerShape.TRAPEZOID: 0.90,
    RunnerShape.HALF_ROUND: 0.80,
    RunnerShape.RECTANGULAR: 0.70,
}

# Typowe zakresy wymiarów dla różnych typów przewężek [mm]
GATE_DIMENSION_RANGES: Dict[GateType, Dict[str, Tuple[float, float]]] = {
    GateType.EDGE: {
        "width": (1.5, 12.0),
        "height": (0.5, 3.0),
        "land": (0.5, 1.5),
    },
    GateType.PIN_POINT: {
        "diameter": (0.5, 2.0),
        "land": (0.7, 1.5),
        "taper": (15.0, 20.0),
    },
    GateType.SUBMARINE: {
        "diameter": (0.8, 2.5),
        "angle": (20.0, 50.0),
        "taper": (15.0, 25.0),
    },
    GateType.CASHEW: {
        "diameter": (0.8, 3.5),
        "angle": (30.0, 60.0),
    },
    GateType.FAN: {
        "width": (6.0, 50.0),
        "height": (0.5, 2.0),
        "land": (0.5, 1.0),
    },
    GateType.FILM: {
        "width": (10.0, 200.0),
        "height": (0.2, 1.0),
        "land": (0.5, 1.0),
    },
    GateType.VALVE_GATE: {
        "diameter": (0.8, 6.0),
    },
    GateType.HOT_TIP: {
        "diameter": (0.8, 3.0),
    },
    GateType.DIRECT: {
        "diameter": (3.0, 12.0),
        "taper": (1.0, 3.0),
    },
    GateType.RING: {
        "thickness": (0.25, 1.6),
    },
    GateType.SPOKE: {
        "width": (1.6, 6.4),
        "height": (0.8, 4.8),
    },
}


# =============================================================================
# FUNKCJE OBLICZENIOWE - PRZEWĘŻKI (GATES)
# =============================================================================

def calculate_edge_gate_dimensions(
    wall_thickness_mm: float,
    cavity_surface_area_mm2: float,
    material: str = "ABS",
    part_size: str = "medium"
) -> GateDesignResult:
    """
    Oblicza wymiary przewężki krawędziowej (edge gate).
    
    Metodologia:
    1. Głębokość = % grubości ścianki (zależny od materiału)
    2. Szerokość = n × √A / 30 (wzór empiryczny)
    3. Land = 0.5 × głębokość, max 0.76mm
    
    Źródło: Jim Fattori - "How to Properly Size Gates" (Plastics Technology)
    
    Args:
        wall_thickness_mm: Grubość ścianki przy przewężce [mm]
        cavity_surface_area_mm2: Powierzchnia gniazda [mm²]
        material: Kod materiału (np. "ABS", "PC", "PP")
        part_size: Rozmiar części ("small", "medium", "large")
        
    Returns:
        GateDesignResult z wymiarami przewężki
    """
    notes = []
    
    # Pobierz współczynnik głębokości
    if material in GATE_DEPTH_FACTORS:
        depth_factor = GATE_DEPTH_FACTORS[material]["typical"]
    else:
        depth_factor = 0.65  # Domyślny dla nieznanych materiałów
        notes.append(f"Użyto domyślnego współczynnika głębokości 0.65 dla materiału {material}")
    
    # Oblicz głębokość (wysokość) przewężki
    gate_height = wall_thickness_mm * depth_factor
    
    # Pobierz współczynnik szerokości
    width_factor = GATE_WIDTH_FACTORS.get(material, 0.75)
    
    # Konwersja powierzchni na cale² (wzór wymaga cali)
    cavity_area_in2 = cavity_surface_area_mm2 / 645.16
    
    # Oblicz szerokość przewężki [cale] -> [mm]
    gate_width_in = width_factor * math.sqrt(cavity_area_in2) / 30
    gate_width = gate_width_in * 25.4  # konwersja na mm
    
    # Korekta szerokości według rozmiaru części
    if part_size == "small":
        gate_width = max(gate_width, gate_height)  # Min szerokość = głębokość
    elif part_size == "large":
        gate_width = max(gate_width, gate_height * 3)  # Min 3× głębokość
    
    # Oblicz długość land (strefy przewężki)
    land_length = min(gate_height * 0.5, 0.76)  # Max 0.76mm (0.030")
    land_length = max(land_length, 0.5)  # Min 0.5mm
    
    # Pole przekroju przepływu
    flow_area = gate_width * gate_height
    
    # Sprawdź zakresy
    ranges = GATE_DIMENSION_RANGES[GateType.EDGE]
    if gate_width < ranges["width"][0]:
        notes.append(f"Szerokość {gate_width:.2f}mm poniżej minimum {ranges['width'][0]}mm")
    if gate_height < ranges["height"][0]:
        notes.append(f"Wysokość {gate_height:.2f}mm poniżej minimum {ranges['height'][0]}mm")
    
    return GateDesignResult(
        gate_type=GateType.EDGE,
        width_mm=round(gate_width, 2),
        height_mm=round(gate_height, 2),
        land_length_mm=round(land_length, 2),
        flow_area_mm2=round(flow_area, 2),
        notes=notes
    )


def calculate_pin_point_gate_dimensions(
    wall_thickness_mm: float,
    part_weight_g: float,
    material: str = "ABS",
    num_gates: int = 1
) -> GateDesignResult:
    """
    Oblicza wymiary przewężki punktowej (pin point gate) dla form 3-płytowych.
    
    Charakterystyka:
    - Bardzo mała średnica (0.5-2.0mm)
    - Automatyczne odcinanie przy otwieraniu formy
    - Minimalna pozostałość na wyprasce
    - Wymaga formy 3-płytowej
    
    Źródło: TORAY Gate Design Manual, Moldchina Guidelines
    
    Args:
        wall_thickness_mm: Grubość ścianki [mm]
        part_weight_g: Masa wypraski [g]
        material: Kod materiału
        num_gates: Liczba przewężek
        
    Returns:
        GateDesignResult z wymiarami przewężki punktowej
    """
    notes = []
    
    # Podstawowa średnica = 50-75% grubości ścianki
    if material in GATE_DEPTH_FACTORS:
        factor = GATE_DEPTH_FACTORS[material]["typical"]
        base_diameter = wall_thickness_mm * factor * 0.8  # Mniejsza dla pin gate
    else:
        base_diameter = wall_thickness_mm * 0.6
    
    # Korekta na masę części
    weight_per_gate = part_weight_g / num_gates
    if weight_per_gate > 50:
        base_diameter *= 1.2
        notes.append("Zwiększono średnicę ze względu na dużą masę części")
    elif weight_per_gate < 5:
        base_diameter *= 0.8
        notes.append("Zmniejszono średnicę dla małej części")
    
    # Ogranicz do zakresu
    ranges = GATE_DIMENSION_RANGES[GateType.PIN_POINT]
    diameter = max(ranges["diameter"][0], min(base_diameter, ranges["diameter"][1]))
    
    # Land length
    land_length = max(0.7, min(diameter, 1.5))
    
    # Kąt zbieżności
    taper_angle = 18.0  # Typowy
    
    # Pole przekroju
    flow_area = math.pi * (diameter / 2) ** 2
    
    if diameter < 0.8:
        notes.append("UWAGA: Bardzo mała średnica - trudne wypełnienie")
    
    return GateDesignResult(
        gate_type=GateType.PIN_POINT,
        width_mm=round(diameter, 2),  # Dla spójności
        height_mm=round(diameter, 2),
        diameter_mm=round(diameter, 2),
        land_length_mm=round(land_length, 2),
        taper_deg=taper_angle,
        flow_area_mm2=round(flow_area, 2),
        notes=notes
    )


def calculate_submarine_gate_dimensions(
    wall_thickness_mm: float,
    part_weight_g: float,
    material: str = "ABS",
    gate_shape: SubmarineGateShape = SubmarineGateShape.ELLIPTICAL,
    preferred_angle_deg: Optional[float] = None
) -> GateDesignResult:
    """
    Oblicza wymiary przewężki tunelowej (submarine/tunnel gate).
    
    Charakterystyka:
    - Automatyczne odcinanie podczas wyrzutu
    - Ukrycie śladu pod linią podziału
    - Kąt 20-50° (typowo 30-45°)
    - Zbieżność 15-25°
    
    Źródła:
    - Jim Fattori - "Tunnel Gates for Mold Designers" (Plastics Technology)
    - Moldchina Guidelines
    
    Args:
        wall_thickness_mm: Grubość ścianki [mm]
        part_weight_g: Masa wypraski [g]
        material: Kod materiału
        gate_shape: Kształt przekroju przewężki
        preferred_angle_deg: Preferowany kąt (opcjonalnie)
        
    Returns:
        GateDesignResult z wymiarami przewężki tunelowej
    """
    notes = []
    
    # Podstawowa średnica = 50-80% grubości ścianki
    if material in GATE_DEPTH_FACTORS:
        factor = GATE_DEPTH_FACTORS[material]["typical"]
        base_diameter = wall_thickness_mm * factor * 0.7
    else:
        base_diameter = wall_thickness_mm * 0.6
    
    # Korekta na masę
    if part_weight_g > 100:
        base_diameter *= 1.3
        notes.append("Zwiększono średnicę dla dużej części")
    
    # Ogranicz do zakresu
    ranges = GATE_DIMENSION_RANGES[GateType.SUBMARINE]
    diameter = max(ranges["diameter"][0], min(base_diameter, ranges["diameter"][1]))
    
    # Kąt przewężki
    if preferred_angle_deg:
        angle = max(ranges["angle"][0], min(preferred_angle_deg, ranges["angle"][1]))
    else:
        # Domyślnie 40° - kompromis między łatwością wyrzutu a jettingiem
        angle = 40.0
    
    # Zbieżność
    taper = 20.0  # Typowa wartość
    
    # Głębokość tunelu (przybliżenie geometryczne)
    tunnel_depth = diameter / math.sin(math.radians(angle)) * 1.5
    
    # Pole przekroju (dla eliptycznego - większa oś = średnica)
    if gate_shape == SubmarineGateShape.ELLIPTICAL:
        # Elipsa: mniejsza oś ~ 0.7 × większa oś
        flow_area = math.pi * (diameter / 2) * (diameter * 0.7 / 2)
    elif gate_shape == SubmarineGateShape.CHISEL:
        # Dłuto: prostokątny z zaokrągleniami
        flow_area = diameter * diameter * 0.5
    else:
        flow_area = math.pi * (diameter / 2) ** 2
    
    # Ostrzeżenia
    if angle > 45:
        notes.append("UWAGA: Duży kąt może powodować jetting")
    if diameter > 2.0:
        notes.append("UWAGA: Duża średnica - trudniejsze automatyczne odcinanie")
    if gate_shape == SubmarineGateShape.ELLIPTICAL and angle > 45:
        notes.append("UWAGA: Eliptyczne przewężki przy dużym kącie - ryzyko łuszczenia")
    
    return GateDesignResult(
        gate_type=GateType.SUBMARINE,
        width_mm=round(diameter, 2),
        height_mm=round(diameter * 0.7, 2),  # Mniejszy wymiar dla elipsy
        diameter_mm=round(diameter, 2),
        depth_mm=round(tunnel_depth, 2),
        angle_deg=round(angle, 1),
        taper_deg=taper,
        flow_area_mm2=round(flow_area, 2),
        notes=notes
    )


def calculate_fan_gate_dimensions(
    wall_thickness_mm: float,
    part_width_mm: float,
    material: str = "PC",
    coverage_ratio: float = 0.5
) -> GateDesignResult:
    """
    Oblicza wymiary przewężki wachlarzowej (fan gate).
    
    Charakterystyka:
    - Szeroka strefa wlewu - równomierny przepływ
    - Idealna dla płaskich, szerokich części
    - Zmniejsza orientację włókien i naprężenia
    - Dobra dla materiałów wrażliwych na ścinanie (PC, PMMA)
    
    Źródło: ScienceDirect - Gate Thickness Overview
    
    Args:
        wall_thickness_mm: Grubość ścianki [mm]
        part_width_mm: Szerokość części przy przewężce [mm]
        material: Kod materiału
        coverage_ratio: Stosunek szerokości przewężki do szerokości części (0.3-0.8)
        
    Returns:
        GateDesignResult z wymiarami przewężki wachlarzowej
    """
    notes = []
    
    # Szerokość przewężki = część szerokości wypraski
    coverage_ratio = max(0.3, min(coverage_ratio, 0.8))
    gate_width = part_width_mm * coverage_ratio
    
    # Wysokość (grubość) = 50-75% grubości ścianki
    if material in GATE_DEPTH_FACTORS:
        factor = GATE_DEPTH_FACTORS[material]["typical"]
        gate_height = wall_thickness_mm * factor * 0.7
    else:
        gate_height = wall_thickness_mm * 0.5
    
    # Ogranicz do zakresu
    ranges = GATE_DIMENSION_RANGES[GateType.FAN]
    gate_width = max(ranges["width"][0], min(gate_width, ranges["width"][1]))
    gate_height = max(ranges["height"][0], min(gate_height, ranges["height"][1]))
    
    # Land bardzo krótki dla fan gate
    land_length = min(1.0, gate_height)
    
    # Pole przekroju
    flow_area = gate_width * gate_height
    
    if gate_width > 30:
        notes.append("Szeroka przewężka - zapewnij równomierne chłodzenie")
    
    return GateDesignResult(
        gate_type=GateType.FAN,
        width_mm=round(gate_width, 2),
        height_mm=round(gate_height, 2),
        land_length_mm=round(land_length, 2),
        flow_area_mm2=round(flow_area, 2),
        notes=notes
    )


def calculate_valve_gate_dimensions(
    wall_thickness_mm: float,
    shot_weight_g: float,
    fill_time_s: float = 1.0,
    material: str = "ABS"
) -> GateDesignResult:
    """
    Oblicza wymiary przewężki zaworowej (valve gate) dla hot runner.
    
    Charakterystyka:
    - Mechaniczne zamykanie - brak pozostałości
    - Większe średnice możliwe (pin zamyka)
    - Lepsza kontrola procesu
    - Brak drooling/stringing
    
    Źródła:
    - Mold-Masters Gating Style Guide
    - Seiki Valve Gate System
    
    Args:
        wall_thickness_mm: Grubość ścianki [mm]
        shot_weight_g: Masa wtrysku na gniazdo [g]
        fill_time_s: Czas wypełniania [s]
        material: Kod materiału
        
    Returns:
        GateDesignResult z wymiarami przewężki zaworowej
    """
    notes = []
    
    # Valve gate może być większy niż cold runner gates
    # Podstawowa średnica = 1.0-1.5 × grubość ścianki
    base_diameter = wall_thickness_mm * 1.2
    
    # Korekta na masę i czas wypełniania
    flow_rate = shot_weight_g / fill_time_s  # g/s
    if flow_rate > 50:
        base_diameter *= 1.3
        notes.append("Zwiększono średnicę dla dużego przepływu")
    
    # Korekta na materiał
    if material in ["PC", "PMMA", "PVC-rigid"]:
        base_diameter *= 1.1  # Większa dla trudno płynących
        notes.append("Zwiększono średnicę dla trudno płynącego materiału")
    
    # Ogranicz do zakresu
    ranges = GATE_DIMENSION_RANGES[GateType.VALVE_GATE]
    diameter = max(ranges["diameter"][0], min(base_diameter, ranges["diameter"][1]))
    
    # Pole przekroju
    flow_area = math.pi * (diameter / 2) ** 2
    
    notes.append("Valve gate - minimalna pozostałość, lepsza kontrola procesu")
    
    return GateDesignResult(
        gate_type=GateType.VALVE_GATE,
        width_mm=round(diameter, 2),
        height_mm=round(diameter, 2),
        diameter_mm=round(diameter, 2),
        flow_area_mm2=round(flow_area, 2),
        notes=notes
    )


def calculate_direct_sprue_gate_dimensions(
    wall_thickness_mm: float,
    sprue_length_mm: float,
    material: str = "ABS"
) -> GateDesignResult:
    """
    Oblicza wymiary wlewu bezpośredniego (direct/sprue gate).
    
    Charakterystyka:
    - Najniższa strata ciśnienia
    - Duża pozostałość na wyprasce
    - Dla form jednogniazdowych
    - Idealne dla głębokich, kubkowych części
    
    Args:
        wall_thickness_mm: Grubość ścianki przy wlewie [mm]
        sprue_length_mm: Długość tulei wlewowej [mm]
        material: Kod materiału
        
    Returns:
        GateDesignResult z wymiarami wlewu bezpośredniego
    """
    notes = []
    
    # Średnica wylotowa = 1.5 × grubość ścianki (idealna)
    outlet_diameter = wall_thickness_mm * 1.5
    outlet_diameter = max(3.0, min(outlet_diameter, 12.0))
    
    # Zbieżność tulei = 1-3° na stronę (typowo 1.5-2°)
    taper_angle = 2.0  # stopnie na stronę
    
    # Średnica wlotowa (przy dyszy)
    # Δd = 2 × L × tan(α)
    diameter_increase = 2 * sprue_length_mm * math.tan(math.radians(taper_angle))
    inlet_diameter = outlet_diameter - diameter_increase
    
    if inlet_diameter < 2.5:
        inlet_diameter = 2.5
        notes.append("Skorygowano średnicę wlotową do minimum 2.5mm")
    
    # Pole przekroju (przy wyprasce)
    flow_area = math.pi * (outlet_diameter / 2) ** 2
    
    notes.append("Wlew bezpośredni - wymaga obróbki pozostałości")
    notes.append(f"Średnica wlotowa (przy dyszy): {inlet_diameter:.2f}mm")
    
    return GateDesignResult(
        gate_type=GateType.DIRECT,
        width_mm=round(outlet_diameter, 2),
        height_mm=round(outlet_diameter, 2),
        diameter_mm=round(outlet_diameter, 2),
        depth_mm=round(sprue_length_mm, 2),
        taper_deg=taper_angle,
        flow_area_mm2=round(flow_area, 2),
        notes=notes
    )


def convert_edge_gate_to_submarine(
    edge_gate: GateDesignResult
) -> GateDesignResult:
    """
    Konwertuje wymiary przewężki krawędziowej na równoważną tunelową.
    
    Zachowuje równoważne pole przekroju przepływu.
    
    Wzór: D_submarine = √(W × H × 4 / π)
    
    Args:
        edge_gate: Wynik projektu przewężki krawędziowej
        
    Returns:
        GateDesignResult z wymiarami przewężki tunelowej
    """
    # Oblicz równoważną średnicę
    equivalent_diameter = math.sqrt(
        edge_gate.width_mm * edge_gate.height_mm * 4 / math.pi
    )
    
    return GateDesignResult(
        gate_type=GateType.SUBMARINE,
        width_mm=round(equivalent_diameter, 2),
        height_mm=round(equivalent_diameter, 2),
        diameter_mm=round(equivalent_diameter, 2),
        angle_deg=40.0,
        taper_deg=20.0,
        flow_area_mm2=edge_gate.flow_area_mm2,
        notes=[f"Skonwertowano z edge gate {edge_gate.width_mm}×{edge_gate.height_mm}mm"]
    )


# =============================================================================
# FUNKCJE OBLICZENIOWE - KANAŁY WLEWOWE (RUNNERS)
# =============================================================================

def calculate_runner_diameter(
    wall_thickness_mm: float,
    fill_time_s: float = 1.0,
    runner_length_mm: float = 50.0,
    material: str = "ABS",
    is_primary: bool = True
) -> RunnerDesignResult:
    """
    Oblicza średnicę kanału wlewowego (cold runner).
    
    Metodologia (Jim Fattori):
    1. Bazowa średnica = 1.5 × grubość ścianki
    2. Korekta na czas wypełniania: +19% pola na każdą sekundę > 1s
    3. Korekta na długość: +10-30% dla długich kanałów
    4. Korekta na lepkość materiału: 0-20%
    
    Źródła:
    - Jim Fattori - "How to Properly Size Gates, Runners and Sprues Part 3"
    - Beaumont - "How to Properly Size a Runner System"
    
    Args:
        wall_thickness_mm: Grubość ścianki części [mm]
        fill_time_s: Czas wypełniania [s]
        runner_length_mm: Długość kanału [mm]
        material: Kod materiału
        is_primary: Czy kanał główny (True) czy wtórny (False)
        
    Returns:
        RunnerDesignResult z wymiarami kanału
    """
    notes = []
    
    # 1. Bazowa średnica
    base_diameter = wall_thickness_mm * 1.5
    
    # 2. Korekta na czas wypełniania
    # +19% pola przekroju na każdą sekundę > 1s
    if fill_time_s > 1.0:
        fill_time_factor = 1.0 + 0.19 * (fill_time_s - 1.0)
        # Konwersja współczynnika pola na współczynnik średnicy: sqrt
        diameter_factor = math.sqrt(fill_time_factor)
        base_diameter *= diameter_factor
        notes.append(f"Korekta na czas wypełniania: ×{diameter_factor:.2f}")
    
    # 3. Korekta na długość kanału
    # Długie kanały (>100mm) wymagają większej średnicy
    if runner_length_mm > 100:
        length_factor = 1.0 + min(0.3, (runner_length_mm - 100) / 500)
        base_diameter *= length_factor
        notes.append(f"Korekta na długość: ×{length_factor:.2f}")
    
    # 4. Korekta na lepkość materiału
    viscosity_factor = VISCOSITY_CORRECTION_FACTORS.get(material, 1.05)
    base_diameter *= viscosity_factor
    if viscosity_factor > 1.0:
        notes.append(f"Korekta na lepkość {material}: ×{viscosity_factor:.2f}")
    
    # Zaokrąglij do standardowych przyrostów (0.5mm lub 1/32")
    # Typowe przyrosty: 0.635mm (0.025") lub 1.0mm
    diameter = round(base_diameter * 2) / 2  # Zaokrąglenie do 0.5mm
    
    # Minimalna i maksymalna średnica
    diameter = max(2.0, min(diameter, 12.0))
    
    # Oblicz parametry
    flow_area = math.pi * (diameter / 2) ** 2
    volume = flow_area * runner_length_mm
    hydraulic_diameter = diameter  # Dla okrągłego Dh = D
    
    return RunnerDesignResult(
        runner_shape=RunnerShape.FULL_ROUND,
        diameter_mm=round(diameter, 2),
        hydraulic_diameter_mm=round(hydraulic_diameter, 2),
        length_mm=runner_length_mm,
        flow_area_mm2=round(flow_area, 2),
        volume_mm3=round(volume, 2),
        efficiency=RUNNER_SHAPE_EFFICIENCY[RunnerShape.FULL_ROUND],
        notes=notes
    )


def calculate_branch_runner_diameter(
    feed_runner_diameter_mm: float,
    num_branches: int = 2
) -> float:
    """
    Oblicza średnicę kanałów rozgałęzionych.
    
    Wzór: D_branch = D_feed / N^(1/3)
    
    gdzie N = liczba rozgałęzień
    
    Źródło: Jim Fattori - "Sizing Gates, Runners and Sprues Part 3"
    
    UWAGA: Nie stosować reguły "suma pól przekroju" - daje zbyt duże kanały!
    
    Args:
        feed_runner_diameter_mm: Średnica kanału zasilającego [mm]
        num_branches: Liczba rozgałęzień (typowo 2 lub 4)
        
    Returns:
        Średnica kanału rozgałęzionego [mm]
    """
    if num_branches <= 0:
        raise ValueError("Liczba rozgałęzień musi być > 0")
    
    branch_diameter = feed_runner_diameter_mm / (num_branches ** (1/3))
    
    # Zaokrąglij do 0.5mm
    return round(branch_diameter * 2) / 2


def calculate_graduated_runner_system(
    wall_thickness_mm: float,
    num_cavities: int,
    runner_lengths_mm: List[float],
    fill_time_s: float = 1.0,
    material: str = "ABS"
) -> List[RunnerDesignResult]:
    """
    Oblicza wymiary systemu kanałów o zmiennej średnicy (graduated runner).
    
    Rozpoczyna od kanału przy przewężce i zwiększa średnicę
    w kierunku tulei wlewowej.
    
    Args:
        wall_thickness_mm: Grubość ścianki części [mm]
        num_cavities: Liczba gniazd
        runner_lengths_mm: Długości poszczególnych odcinków [mm]
        fill_time_s: Czas wypełniania [s]
        material: Kod materiału
        
    Returns:
        Lista RunnerDesignResult od przewężki do tulei
    """
    results = []
    
    # Oblicz PRD (Packing Runner Diameter) - najmniejszy kanał przy przewężce
    prd_result = calculate_runner_diameter(
        wall_thickness_mm=wall_thickness_mm,
        fill_time_s=fill_time_s,
        runner_length_mm=runner_lengths_mm[0] if runner_lengths_mm else 50.0,
        material=material,
        is_primary=False
    )
    
    current_diameter = prd_result.diameter_mm
    results.append(prd_result)
    
    # Oblicz liczbę poziomów rozgałęzień dla danej liczby gniazd
    # 2 gniazda = 1 poziom, 4 = 2 poziomy, 8 = 3 poziomy, 16 = 4 poziomy
    num_levels = max(1, int(math.log2(num_cavities)))
    
    # Dla każdego kolejnego poziomu zwiększ średnicę
    for i in range(1, min(num_levels, len(runner_lengths_mm))):
        # Zwiększ średnicę o współczynnik N^(1/3) gdzie N=2
        current_diameter = current_diameter * (2 ** (1/3))
        
        # Zaokrąglij
        current_diameter = round(current_diameter * 2) / 2
        
        flow_area = math.pi * (current_diameter / 2) ** 2
        volume = flow_area * runner_lengths_mm[i]
        
        results.append(RunnerDesignResult(
            runner_shape=RunnerShape.FULL_ROUND,
            diameter_mm=current_diameter,
            hydraulic_diameter_mm=current_diameter,
            length_mm=runner_lengths_mm[i],
            flow_area_mm2=round(flow_area, 2),
            volume_mm3=round(volume, 2),
            efficiency=1.0,
            notes=[f"Poziom {i+1} kanałów"]
        ))
    
    return results


def calculate_hydraulic_diameter(
    runner_shape: RunnerShape,
    dimension1_mm: float,
    dimension2_mm: Optional[float] = None
) -> float:
    """
    Oblicza średnicę hydrauliczną dla różnych kształtów kanałów.
    
    Średnica hydrauliczna: Dh = 4 × Area / Perimeter
    
    Dla porównania wydajności różnych kształtów przy tym samym Dh.
    
    Args:
        runner_shape: Kształt przekroju
        dimension1_mm: Główny wymiar (średnica lub szerokość) [mm]
        dimension2_mm: Drugi wymiar (wysokość dla trapezoid) [mm]
        
    Returns:
        Średnica hydrauliczna [mm]
    """
    if runner_shape == RunnerShape.FULL_ROUND:
        # Dh = D
        return dimension1_mm
    
    elif runner_shape == RunnerShape.HALF_ROUND:
        # Półkole: Area = πr²/2, Perimeter = πr + 2r
        r = dimension1_mm / 2
        area = math.pi * r**2 / 2
        perimeter = math.pi * r + 2 * r
        return 4 * area / perimeter
    
    elif runner_shape == RunnerShape.TRAPEZOID:
        # Trapez (modified): przybliżenie
        # Typowy trapez: górna podstawa = 0.6 × dolna, wysokość = 0.9 × dolna
        if dimension2_mm is None:
            dimension2_mm = dimension1_mm * 0.9  # Domyślna wysokość
        width_top = dimension1_mm * 0.6
        width_bottom = dimension1_mm
        height = dimension2_mm
        
        area = (width_top + width_bottom) / 2 * height
        # Obwód = górna + dolna + 2 × boki
        side_length = math.sqrt(((width_bottom - width_top)/2)**2 + height**2)
        perimeter = width_top + width_bottom + 2 * side_length
        return 4 * area / perimeter
    
    elif runner_shape == RunnerShape.PARABOLIC:
        # Paraboliczny: przybliżenie jako pół-elipsy
        width = dimension1_mm
        height = dimension1_mm * 0.8 if dimension2_mm is None else dimension2_mm
        area = math.pi * width * height / 4
        # Przybliżony obwód elipsy (Ramanujan)
        a, b = width/2, height/2
        perimeter_approx = math.pi * (3*(a+b) - math.sqrt((3*a+b)*(a+3*b))) / 2 + width
        return 4 * area / perimeter_approx
    
    elif runner_shape == RunnerShape.RECTANGULAR:
        # Prostokątny (nie zalecany)
        width = dimension1_mm
        height = dimension1_mm * 0.8 if dimension2_mm is None else dimension2_mm
        area = width * height
        perimeter = 2 * (width + height)
        return 4 * area / perimeter
    
    return dimension1_mm  # Fallback


def calculate_runner_volume(
    runner_results: List[RunnerDesignResult],
    num_cavities: int
) -> float:
    """
    Oblicza całkowitą objętość systemu kanałów.
    
    Args:
        runner_results: Lista wyników projektowania kanałów
        num_cavities: Liczba gniazd
        
    Returns:
        Całkowita objętość kanałów [mm³]
    """
    total_volume = 0.0
    
    # Zakładamy układ H-pattern lub podobny zbalansowany
    # Liczba odcinków każdego poziomu zależy od liczby gniazd
    
    for i, runner in enumerate(runner_results):
        # Dla pierwszego poziomu (przy gniazdach) = num_cavities odcinków
        # Każdy kolejny poziom = poprzedni / 2
        num_segments = max(1, num_cavities // (2 ** i))
        total_volume += runner.volume_mm3 * num_segments
    
    return total_volume


# =============================================================================
# FUNKCJE OBLICZENIOWE - SZYBKOŚĆ ŚCINANIA
# =============================================================================

def calculate_shear_rate_circular(
    volumetric_flow_rate_mm3_s: float,
    diameter_mm: float,
    power_law_index: float = 0.3
) -> ShearRateResult:
    """
    Oblicza szybkość ścinania w kanale o przekroju kołowym.
    
    Wzór dla płynu newtonowskiego:
    γ = 32Q / (π × d³)
    
    Korekta dla płynu pseudoplastycznego (power-law):
    γ_apparent = γ × (3n + 1) / (4n)
    
    gdzie n = power law index (0.2-0.5 dla polimerów)
    
    Args:
        volumetric_flow_rate_mm3_s: Natężenie przepływu [mm³/s]
        diameter_mm: Średnica kanału [mm]
        power_law_index: Wykładnik potęgowy (domyślnie 0.3)
        
    Returns:
        ShearRateResult z obliczeniami
    """
    # Szybkość ścinania dla płynu newtonowskiego
    shear_rate_newtonian = (32 * volumetric_flow_rate_mm3_s) / (math.pi * diameter_mm**3)
    
    # Korekta dla pseudoplastycznego
    n = power_law_index
    rabinowitsch_correction = (3*n + 1) / (4*n)
    shear_rate_apparent = shear_rate_newtonian * rabinowitsch_correction
    
    # Prędkość przepływu
    area = math.pi * (diameter_mm / 2)**2
    flow_velocity = volumetric_flow_rate_mm3_s / area / 1000  # mm/s -> m/s
    
    return ShearRateResult(
        shear_rate_1_s=round(shear_rate_apparent, 0),
        max_allowed_1_s=0,  # Będzie uzupełnione przez wywołującego
        is_acceptable=True,
        flow_velocity_m_s=round(flow_velocity, 3),
        volumetric_flow_rate_mm3_s=volumetric_flow_rate_mm3_s,
        notes=[f"Power law index n={n}", f"Rabinowitsch correction: {rabinowitsch_correction:.2f}"]
    )


def calculate_shear_rate_rectangular(
    volumetric_flow_rate_mm3_s: float,
    width_mm: float,
    height_mm: float,
    power_law_index: float = 0.3
) -> ShearRateResult:
    """
    Oblicza szybkość ścinania w kanale o przekroju prostokątnym.
    
    Wzór:
    γ = 6Q / (W × H²)
    
    Stosowany dla: edge gate, film gate, fan gate
    
    Args:
        volumetric_flow_rate_mm3_s: Natężenie przepływu [mm³/s]
        width_mm: Szerokość kanału [mm]
        height_mm: Wysokość (grubość) kanału [mm]
        power_law_index: Wykładnik potęgowy
        
    Returns:
        ShearRateResult z obliczeniami
    """
    # Szybkość ścinania
    shear_rate = (6 * volumetric_flow_rate_mm3_s) / (width_mm * height_mm**2)
    
    # Korekta dla pseudoplastycznego
    n = power_law_index
    rabinowitsch_correction = (2*n + 1) / (3*n)
    shear_rate_apparent = shear_rate * rabinowitsch_correction
    
    # Prędkość przepływu
    area = width_mm * height_mm
    flow_velocity = volumetric_flow_rate_mm3_s / area / 1000  # mm/s -> m/s
    
    return ShearRateResult(
        shear_rate_1_s=round(shear_rate_apparent, 0),
        max_allowed_1_s=0,
        is_acceptable=True,
        flow_velocity_m_s=round(flow_velocity, 3),
        volumetric_flow_rate_mm3_s=volumetric_flow_rate_mm3_s,
        notes=[f"Rectangular channel {width_mm}×{height_mm}mm"]
    )


def check_shear_rate_limit(
    shear_rate_result: ShearRateResult,
    material: str
) -> ShearRateResult:
    """
    Sprawdza czy szybkość ścinania mieści się w dopuszczalnym zakresie.
    
    Args:
        shear_rate_result: Wynik obliczeń szybkości ścinania
        material: Kod materiału
        
    Returns:
        ShearRateResult z uzupełnioną informacją o limicie
    """
    max_shear = MAX_SHEAR_RATES.get(material, 50000)
    
    result = ShearRateResult(
        shear_rate_1_s=shear_rate_result.shear_rate_1_s,
        max_allowed_1_s=max_shear,
        is_acceptable=shear_rate_result.shear_rate_1_s <= max_shear,
        flow_velocity_m_s=shear_rate_result.flow_velocity_m_s,
        volumetric_flow_rate_mm3_s=shear_rate_result.volumetric_flow_rate_mm3_s,
        notes=shear_rate_result.notes.copy()
    )
    
    if not result.is_acceptable:
        excess = (result.shear_rate_1_s / max_shear - 1) * 100
        result.notes.append(
            f"⚠️ PRZEKROCZONO LIMIT: {result.shear_rate_1_s:.0f} > {max_shear:.0f} 1/s ({excess:.0f}%)"
        )
        result.notes.append("Rozwiązania: zwiększ przekrój, zmniejsz prędkość wtrysku")
    else:
        margin = (1 - result.shear_rate_1_s / max_shear) * 100
        result.notes.append(f"✓ OK: Margines do limitu: {margin:.0f}%")
    
    return result


def calculate_volumetric_flow_rate(
    shot_volume_mm3: float,
    fill_time_s: float,
    num_cavities: int = 1,
    num_gates_per_cavity: int = 1
) -> float:
    """
    Oblicza natężenie przepływu objętościowego przez pojedynczą przewężkę.
    
    Args:
        shot_volume_mm3: Objętość wtrysku (część + kanały) [mm³]
        fill_time_s: Czas wypełniania [s]
        num_cavities: Liczba gniazd
        num_gates_per_cavity: Liczba przewężek na gniazdo
        
    Returns:
        Natężenie przepływu przez jedną przewężkę [mm³/s]
    """
    total_flow_rate = shot_volume_mm3 / fill_time_s
    flow_per_gate = total_flow_rate / (num_cavities * num_gates_per_cavity)
    return flow_per_gate


# =============================================================================
# FUNKCJE OBLICZENIOWE - L/T RATIO
# =============================================================================

def calculate_lt_ratio(
    flow_length_mm: float,
    wall_thickness_mm: float,
    material: str = "ABS",
    runner_length_mm: float = 0,
    runner_diameter_mm: float = 0
) -> LTRatioResult:
    """
    Oblicza i ocenia współczynnik L/T (Flow Length / Thickness).
    
    L/T określa maksymalną odległość przepływu dla danej grubości.
    Przekroczenie oznacza ryzyko niepełnego wypełnienia.
    
    Wzór całkowity:
    L/T(total) = L1/T1(runner) + L2/T2(part)
    
    Źródła:
    - MISUMI Technical Tutorial #007
    - FirstMold Wall Thickness Guidelines
    
    Args:
        flow_length_mm: Długość drogi przepływu w części [mm]
        wall_thickness_mm: Grubość ścianki części [mm]
        material: Kod materiału
        runner_length_mm: Długość kanału wlewowego [mm]
        runner_diameter_mm: Średnica kanału [mm]
        
    Returns:
        LTRatioResult z oceną wykonalności
    """
    notes = []
    
    # L/T dla części
    lt_part = flow_length_mm / wall_thickness_mm
    
    # L/T dla kanału (jeśli podano)
    lt_runner = 0
    if runner_length_mm > 0 and runner_diameter_mm > 0:
        lt_runner = runner_length_mm / runner_diameter_mm
    
    # Całkowite L/T
    lt_total = lt_runner + lt_part
    
    # Pobierz maksymalne L/T dla materiału
    if material in LT_RATIOS:
        max_lt = LT_RATIOS[material]["typical"]
    else:
        max_lt = 150  # Domyślna wartość
        notes.append(f"Użyto domyślnej wartości max L/T dla materiału {material}")
    
    # Ocena
    is_feasible = lt_total <= max_lt
    
    # Zalecana liczba przewężek
    if lt_total > max_lt:
        recommended_gates = math.ceil(lt_total / max_lt)
        notes.append(f"⚠️ L/T={lt_total:.0f} > max {max_lt} - zwiększ liczbę przewężek")
    else:
        recommended_gates = 1
        margin = (1 - lt_total / max_lt) * 100
        notes.append(f"✓ L/T={lt_total:.0f} ≤ max {max_lt} (margines {margin:.0f}%)")
    
    if lt_runner > 0:
        notes.append(f"L/T runner: {lt_runner:.0f}, L/T part: {lt_part:.0f}")
    
    return LTRatioResult(
        lt_ratio=round(lt_total, 1),
        max_lt_ratio=max_lt,
        is_feasible=is_feasible,
        flow_length_mm=flow_length_mm,
        wall_thickness_mm=wall_thickness_mm,
        recommended_gates=recommended_gates,
        notes=notes
    )


def estimate_number_of_gates(
    part_length_mm: float,
    part_width_mm: float,
    wall_thickness_mm: float,
    material: str = "ABS"
) -> Dict[str, Any]:
    """
    Szacuje optymalną liczbę przewężek dla danej geometrii.
    
    Args:
        part_length_mm: Długość części [mm]
        part_width_mm: Szerokość części [mm]
        wall_thickness_mm: Grubość ścianki [mm]
        material: Kod materiału
        
    Returns:
        Słownik z zaleceniami
    """
    # Maksymalna droga przepływu (od przewężki do najdalszego punktu)
    # Zakładamy przewężkę na środku krótszego boku
    max_flow_length = math.sqrt((part_length_mm/2)**2 + (part_width_mm/2)**2)
    
    # Sprawdź L/T
    lt_result = calculate_lt_ratio(
        flow_length_mm=max_flow_length,
        wall_thickness_mm=wall_thickness_mm,
        material=material
    )
    
    # Dla 1 przewężki na środku
    single_gate_flow = max_flow_length
    
    # Dla 2 przewężek (na przeciwnych końcach)
    dual_gate_flow = max(part_length_mm/2, part_width_mm/2)
    
    # Dla 4 przewężek (w rogach)
    quad_gate_flow = math.sqrt((part_length_mm/4)**2 + (part_width_mm/4)**2)
    
    recommendations = {
        "material": material,
        "part_dimensions_mm": {"length": part_length_mm, "width": part_width_mm},
        "wall_thickness_mm": wall_thickness_mm,
        "max_lt_ratio": lt_result.max_lt_ratio,
        "configurations": []
    }
    
    for num_gates, flow_length in [(1, single_gate_flow), (2, dual_gate_flow), (4, quad_gate_flow)]:
        lt = flow_length / wall_thickness_mm
        is_feasible = lt <= lt_result.max_lt_ratio
        
        recommendations["configurations"].append({
            "num_gates": num_gates,
            "max_flow_length_mm": round(flow_length, 1),
            "lt_ratio": round(lt, 0),
            "is_feasible": is_feasible,
            "comment": "✓ OK" if is_feasible else "⚠️ Ryzyko niepełnego wypełnienia"
        })
    
    return recommendations


# =============================================================================
# FUNKCJE OBLICZENIOWE - STRATA CIŚNIENIA
# =============================================================================

def calculate_pressure_drop_runner(
    volumetric_flow_rate_mm3_s: float,
    runner_length_mm: float,
    runner_diameter_mm: float,
    melt_viscosity_pa_s: float = 200
) -> float:
    """
    Oblicza spadek ciśnienia w kanale wlewowym.
    
    Wzór Hagen-Poiseuille (dla płynu Newtonowskiego):
    ΔP = 128 × η × Q × L / (π × d⁴)
    
    gdzie:
    - η = lepkość [Pa·s]
    - Q = natężenie przepływu [m³/s]
    - L = długość [m]
    - d = średnica [m]
    
    UWAGA: To uproszczony wzór. Rzeczywisty spadek ciśnienia
    zależy od charakterystyki reologicznej materiału.
    
    Args:
        volumetric_flow_rate_mm3_s: Natężenie przepływu [mm³/s]
        runner_length_mm: Długość kanału [mm]
        runner_diameter_mm: Średnica kanału [mm]
        melt_viscosity_pa_s: Lepkość stopu [Pa·s] (typowo 100-500)
        
    Returns:
        Spadek ciśnienia [MPa]
    """
    # Konwersja jednostek na SI
    Q = volumetric_flow_rate_mm3_s * 1e-9  # mm³/s -> m³/s
    L = runner_length_mm * 1e-3  # mm -> m
    d = runner_diameter_mm * 1e-3  # mm -> m
    eta = melt_viscosity_pa_s
    
    # Wzór Hagen-Poiseuille
    delta_p = (128 * eta * Q * L) / (math.pi * d**4)
    
    # Konwersja Pa -> MPa
    return delta_p / 1e6


def calculate_pressure_drop_gate(
    volumetric_flow_rate_mm3_s: float,
    gate_width_mm: float,
    gate_height_mm: float,
    gate_land_mm: float,
    melt_viscosity_pa_s: float = 200
) -> float:
    """
    Oblicza spadek ciśnienia w przewężce prostokątnej.
    
    Wzór dla kanału prostokątnego:
    ΔP = 12 × η × Q × L / (W × H³)
    
    Args:
        volumetric_flow_rate_mm3_s: Natężenie przepływu [mm³/s]
        gate_width_mm: Szerokość przewężki [mm]
        gate_height_mm: Wysokość przewężki [mm]
        gate_land_mm: Długość strefy przewężki [mm]
        melt_viscosity_pa_s: Lepkość stopu [Pa·s]
        
    Returns:
        Spadek ciśnienia [MPa]
    """
    # Konwersja jednostek
    Q = volumetric_flow_rate_mm3_s * 1e-9  # m³/s
    L = gate_land_mm * 1e-3  # m
    W = gate_width_mm * 1e-3  # m
    H = gate_height_mm * 1e-3  # m
    eta = melt_viscosity_pa_s
    
    # Wzór
    delta_p = (12 * eta * Q * L) / (W * H**3)
    
    return delta_p / 1e6


# =============================================================================
# FUNKCJE POMOCNICZE I WALIDACYJNE
# =============================================================================

def get_gate_type_recommendation(
    part_type: str,
    aesthetic_surface: bool = False,
    automatic_degating: bool = True,
    material: str = "ABS",
    num_cavities: int = 1
) -> List[Tuple[GateType, str]]:
    """
    Rekomenduje typy przewężek dla danej aplikacji.
    
    Args:
        part_type: Typ części ("flat", "box", "cylindrical", "technical")
        aesthetic_surface: Czy wymagana powierzchnia estetyczna
        automatic_degating: Czy wymagane automatyczne odcinanie
        material: Kod materiału
        num_cavities: Liczba gniazd
        
    Returns:
        Lista krotek (GateType, uzasadnienie) posortowana od najlepszej
    """
    recommendations = []
    
    # Logika rekomendacji
    if part_type == "flat" or part_type == "panel":
        if aesthetic_surface:
            recommendations.append((GateType.SUBMARINE, "Ukryty ślad, automatyczne odcinanie"))
            recommendations.append((GateType.CASHEW, "Ślad na niewidocznej stronie"))
        else:
            recommendations.append((GateType.EDGE, "Prosty, ekonomiczny, dobra kontrola pakowania"))
            recommendations.append((GateType.FAN, "Równomierny przepływ dla szerokich części"))
    
    elif part_type == "box" or part_type == "housing":
        if aesthetic_surface:
            recommendations.append((GateType.SUBMARINE, "Ukryty ślad wewnątrz"))
            recommendations.append((GateType.VALVE_GATE, "Minimalna pozostałość, hot runner"))
        else:
            recommendations.append((GateType.EDGE, "Na krawędzi wewnętrznej"))
            recommendations.append((GateType.DIRECT, "Dla głębokich części"))
    
    elif part_type == "cylindrical":
        recommendations.append((GateType.DIAPHRAGM, "Równomierny przepływ, okrągłość"))
        recommendations.append((GateType.RING, "Dla części cylindrycznych otwartych"))
        recommendations.append((GateType.SPOKE, "Dla kół zębatych, wałków"))
    
    elif part_type == "technical":
        if num_cavities > 4:
            recommendations.append((GateType.PIN_POINT, "Dla form 3-płytowych wielogniazdowych"))
            recommendations.append((GateType.VALVE_GATE, "Dla hot runner wielogniazdowych"))
        else:
            recommendations.append((GateType.SUBMARINE, "Automatyczne odcinanie"))
            recommendations.append((GateType.EDGE, "Kontrola pakowania"))
    
    # Korekty dla materiału
    if material in ["PC", "PMMA", "PVC-rigid"]:
        # Trudno płynące - większe przewężki
        if GateType.PIN_POINT in [r[0] for r in recommendations]:
            recommendations = [(r[0], r[1] + " (zwiększ średnicę dla PC/PMMA)") 
                             if r[0] == GateType.PIN_POINT else r 
                             for r in recommendations]
    
    # Automatyczne odcinanie
    if automatic_degating:
        # Priorytet dla przewężek z automatycznym odcinaniem
        auto_gates = [GateType.SUBMARINE, GateType.CASHEW, GateType.PIN_POINT, GateType.VALVE_GATE]
        recommendations.sort(key=lambda x: 0 if x[0] in auto_gates else 1)
    
    return recommendations[:3]  # Top 3 rekomendacje


def validate_gate_design(
    gate: GateDesignResult,
    wall_thickness_mm: float,
    material: str,
    part_weight_g: float,
    fill_time_s: float = 1.0
) -> Dict[str, Any]:
    """
    Waliduje projekt przewężki pod kątem ograniczeń procesowych.
    
    Args:
        gate: Wynik projektowania przewężki
        wall_thickness_mm: Grubość ścianki [mm]
        material: Kod materiału
        part_weight_g: Masa części [g]
        fill_time_s: Czas wypełniania [s]
        
    Returns:
        Słownik z wynikami walidacji
    """
    issues = []
    warnings = []
    
    # Sprawdź stosunek głębokości do grubości ścianki
    if gate.height_mm:
        depth_ratio = gate.height_mm / wall_thickness_mm
        
        if material in GATE_DEPTH_FACTORS:
            min_ratio = GATE_DEPTH_FACTORS[material]["min"]
            max_ratio = GATE_DEPTH_FACTORS[material]["max"]
            
            if depth_ratio < min_ratio:
                issues.append(
                    f"Głębokość przewężki zbyt mała: {depth_ratio:.0%} < min {min_ratio:.0%}"
                )
            elif depth_ratio > max_ratio:
                warnings.append(
                    f"Głębokość przewężki > typowa: {depth_ratio:.0%} > {max_ratio:.0%}"
                )
    
    # Sprawdź szybkość ścinania
    if gate.flow_area_mm2 > 0:
        # Przybliżona gęstość tworzywa
        density = 1.1  # g/cm³ średnia
        volume_mm3 = part_weight_g / density * 1000
        flow_rate = volume_mm3 / fill_time_s
        
        if gate.gate_type in [GateType.EDGE, GateType.FAN, GateType.FILM]:
            shear_result = calculate_shear_rate_rectangular(
                volumetric_flow_rate_mm3_s=flow_rate,
                width_mm=gate.width_mm,
                height_mm=gate.height_mm
            )
        else:
            diameter = gate.diameter_mm or gate.width_mm
            shear_result = calculate_shear_rate_circular(
                volumetric_flow_rate_mm3_s=flow_rate,
                diameter_mm=diameter
            )
        
        shear_result = check_shear_rate_limit(shear_result, material)
        
        if not shear_result.is_acceptable:
            issues.append(
                f"Przekroczona szybkość ścinania: {shear_result.shear_rate_1_s:.0f} > "
                f"{shear_result.max_allowed_1_s:.0f} 1/s"
            )
    
    # Sprawdź zakresy wymiarów
    if gate.gate_type in GATE_DIMENSION_RANGES:
        ranges = GATE_DIMENSION_RANGES[gate.gate_type]
        
        if "width" in ranges and gate.width_mm:
            if gate.width_mm < ranges["width"][0]:
                issues.append(f"Szerokość poniżej minimum: {gate.width_mm} < {ranges['width'][0]}mm")
            elif gate.width_mm > ranges["width"][1]:
                warnings.append(f"Szerokość powyżej typowej: {gate.width_mm} > {ranges['width'][1]}mm")
        
        if "diameter" in ranges and gate.diameter_mm:
            if gate.diameter_mm < ranges["diameter"][0]:
                issues.append(f"Średnica poniżej minimum: {gate.diameter_mm} < {ranges['diameter'][0]}mm")
            elif gate.diameter_mm > ranges["diameter"][1]:
                warnings.append(f"Średnica powyżej typowej: {gate.diameter_mm} > {ranges['diameter'][1]}mm")
    
    return {
        "is_valid": len(issues) == 0,
        "issues": issues,
        "warnings": warnings,
        "gate_dimensions": {
            "width_mm": gate.width_mm,
            "height_mm": gate.height_mm,
            "diameter_mm": gate.diameter_mm,
            "flow_area_mm2": gate.flow_area_mm2
        }
    }


def design_complete_feed_system(
    num_cavities: int,
    wall_thickness_mm: float,
    part_weight_g: float,
    part_surface_area_mm2: float,
    cavity_spacing_mm: float,
    material: str = "ABS",
    gate_type: GateType = GateType.EDGE,
    fill_time_s: float = 1.0,
    runner_layout: RunnerLayout = RunnerLayout.H_PATTERN
) -> FeedSystemResult:
    """
    Projektuje kompletny system zasilania (sprue + runners + gates).
    
    Args:
        num_cavities: Liczba gniazd
        wall_thickness_mm: Grubość ścianki części [mm]
        part_weight_g: Masa części [g]
        part_surface_area_mm2: Powierzchnia części [mm²]
        cavity_spacing_mm: Rozstaw gniazd [mm]
        material: Kod materiału
        gate_type: Typ przewężki
        fill_time_s: Czas wypełniania [s]
        runner_layout: Układ kanałów
        
    Returns:
        FeedSystemResult z kompletnym projektem
    """
    notes = []
    
    # 1. Zaprojektuj przewężki
    if gate_type == GateType.EDGE:
        gate = calculate_edge_gate_dimensions(
            wall_thickness_mm=wall_thickness_mm,
            cavity_surface_area_mm2=part_surface_area_mm2,
            material=material
        )
    elif gate_type == GateType.SUBMARINE:
        gate = calculate_submarine_gate_dimensions(
            wall_thickness_mm=wall_thickness_mm,
            part_weight_g=part_weight_g,
            material=material
        )
    elif gate_type == GateType.PIN_POINT:
        gate = calculate_pin_point_gate_dimensions(
            wall_thickness_mm=wall_thickness_mm,
            part_weight_g=part_weight_g,
            material=material
        )
    else:
        # Domyślnie edge
        gate = calculate_edge_gate_dimensions(
            wall_thickness_mm=wall_thickness_mm,
            cavity_surface_area_mm2=part_surface_area_mm2,
            material=material
        )
    
    gates = [gate] * num_cavities
    
    # 2. Oblicz długości kanałów dla danego layoutu
    if runner_layout == RunnerLayout.H_PATTERN:
        # Dla H-pattern
        num_levels = max(1, int(math.log2(num_cavities)))
        runner_lengths = []
        
        for level in range(num_levels):
            if level == 0:
                # Ostatni poziom - od rozgałęzienia do gniazda
                length = cavity_spacing_mm / 2
            else:
                # Wcześniejsze poziomy
                length = cavity_spacing_mm * (2 ** (level - 1))
            runner_lengths.append(length)
    else:
        # Uproszczenie dla innych layoutów
        runner_lengths = [cavity_spacing_mm / 2] * max(1, int(math.log2(num_cavities)))
    
    # 3. Zaprojektuj kanały
    runners = calculate_graduated_runner_system(
        wall_thickness_mm=wall_thickness_mm,
        num_cavities=num_cavities,
        runner_lengths_mm=runner_lengths,
        fill_time_s=fill_time_s,
        material=material
    )
    
    primary_runner = runners[-1] if runners else calculate_runner_diameter(
        wall_thickness_mm=wall_thickness_mm,
        fill_time_s=fill_time_s,
        material=material
    )
    secondary_runners = runners[:-1] if len(runners) > 1 else []
    
    # 4. Oblicz średnicę tulei wlewowej
    # Sprue outlet ≈ 1.5 × średnica kanału głównego
    sprue_diameter = primary_runner.diameter_mm * 1.25
    sprue_diameter = max(sprue_diameter, 4.0)  # Min 4mm
    
    # 5. Oblicz objętości
    runner_volume = calculate_runner_volume(runners, num_cavities)
    
    # Objętość tulei (stożkowa, przybliżenie)
    sprue_length = 50.0  # Typowa długość [mm]
    sprue_inlet = sprue_diameter - 2 * sprue_length * math.tan(math.radians(1.5))
    sprue_volume = math.pi * sprue_length / 3 * (
        (sprue_diameter/2)**2 + (sprue_inlet/2)**2 + (sprue_diameter/2)*(sprue_inlet/2)
    )
    
    total_volume = runner_volume + sprue_volume
    
    # 6. Oblicz stosunek kanałów do części
    part_volume_total = part_weight_g / 1.1 * 1000 * num_cavities  # Przybliżenie
    runner_to_part_ratio = total_volume / part_volume_total
    
    if runner_to_part_ratio > 0.25:
        notes.append(f"⚠️ Stosunek kanałów/części wysoki: {runner_to_part_ratio:.0%} > 25%")
    
    # 7. Pole rzutowane
    runner_projected_area = sum(r.diameter_mm * r.length_mm for r in runners) * num_cavities / (2 ** int(math.log2(max(1, num_cavities))))
    
    # 8. Sprawdź balans
    is_balanced = runner_layout in [RunnerLayout.H_PATTERN, RunnerLayout.X_PATTERN]
    
    return FeedSystemResult(
        sprue_diameter_mm=round(sprue_diameter, 2),
        primary_runner=primary_runner,
        secondary_runners=secondary_runners,
        gates=gates,
        total_volume_mm3=round(total_volume, 1),
        total_projected_area_mm2=round(runner_projected_area, 1),
        runner_to_part_ratio=round(runner_to_part_ratio, 3),
        is_balanced=is_balanced,
        estimated_fill_time_s=fill_time_s,
        notes=notes
    )


# =============================================================================
# FUNKCJE EKSPORTOWE
# =============================================================================

def get_all_functions() -> Dict[str, callable]:
    """Zwraca słownik wszystkich funkcji obliczeniowych modułu."""
    return {
        # Gates
        "calculate_edge_gate_dimensions": calculate_edge_gate_dimensions,
        "calculate_pin_point_gate_dimensions": calculate_pin_point_gate_dimensions,
        "calculate_submarine_gate_dimensions": calculate_submarine_gate_dimensions,
        "calculate_fan_gate_dimensions": calculate_fan_gate_dimensions,
        "calculate_valve_gate_dimensions": calculate_valve_gate_dimensions,
        "calculate_direct_sprue_gate_dimensions": calculate_direct_sprue_gate_dimensions,
        "convert_edge_gate_to_submarine": convert_edge_gate_to_submarine,
        
        # Runners
        "calculate_runner_diameter": calculate_runner_diameter,
        "calculate_branch_runner_diameter": calculate_branch_runner_diameter,
        "calculate_graduated_runner_system": calculate_graduated_runner_system,
        "calculate_hydraulic_diameter": calculate_hydraulic_diameter,
        "calculate_runner_volume": calculate_runner_volume,
        
        # Shear rate
        "calculate_shear_rate_circular": calculate_shear_rate_circular,
        "calculate_shear_rate_rectangular": calculate_shear_rate_rectangular,
        "check_shear_rate_limit": check_shear_rate_limit,
        "calculate_volumetric_flow_rate": calculate_volumetric_flow_rate,
        
        # L/T ratio
        "calculate_lt_ratio": calculate_lt_ratio,
        "estimate_number_of_gates": estimate_number_of_gates,
        
        # Pressure drop
        "calculate_pressure_drop_runner": calculate_pressure_drop_runner,
        "calculate_pressure_drop_gate": calculate_pressure_drop_gate,
        
        # Design helpers
        "get_gate_type_recommendation": get_gate_type_recommendation,
        "validate_gate_design": validate_gate_design,
        "design_complete_feed_system": design_complete_feed_system,
    }


def get_databases() -> Dict[str, Any]:
    """Zwraca słownik wszystkich baz danych modułu."""
    return {
        "GATE_DEPTH_FACTORS": GATE_DEPTH_FACTORS,
        "GATE_WIDTH_FACTORS": GATE_WIDTH_FACTORS,
        "MAX_SHEAR_RATES": MAX_SHEAR_RATES,
        "LT_RATIOS": LT_RATIOS,
        "VISCOSITY_CORRECTION_FACTORS": VISCOSITY_CORRECTION_FACTORS,
        "RUNNER_SHAPE_EFFICIENCY": RUNNER_SHAPE_EFFICIENCY,
        "GATE_DIMENSION_RANGES": GATE_DIMENSION_RANGES,
    }


# =============================================================================
# PRZYKŁADY UŻYCIA
# =============================================================================

if __name__ == "__main__":
    logger.info("=" * 70)
    logger.info("GATES AND RUNNERS CALCULATIONS - PRZYKŁADY")
    logger.info("=" * 70)
    
    # Przykład 1: Edge gate dla ABS
    logger.info("\n1. EDGE GATE dla ABS:")
    logger.info("-" * 40)
    gate = calculate_edge_gate_dimensions(
        wall_thickness_mm=2.5,
        cavity_surface_area_mm2=10000,  # 100cm²
        material="ABS",
        part_size="medium"
    )
    logger.info(f"   Szerokość: {gate.width_mm}mm")
    logger.info(f"   Wysokość:  {gate.height_mm}mm")
    logger.info(f"   Land:      {gate.land_length_mm}mm")
    logger.info(f"   Pole:      {gate.flow_area_mm2}mm²")
    
    # Przykład 2: Submarine gate dla PC
    logger.info("\n2. SUBMARINE GATE dla PC:")
    logger.info("-" * 40)
    sub_gate = calculate_submarine_gate_dimensions(
        wall_thickness_mm=2.0,
        part_weight_g=50,
        material="PC",
        gate_shape=SubmarineGateShape.CHISEL
    )
    logger.info(f"   Średnica:  {sub_gate.diameter_mm}mm")
    logger.info(f"   Kąt:       {sub_gate.angle_deg}°")
    logger.info(f"   Głębokość: {sub_gate.depth_mm}mm")
    logger.info(f"   Pole:      {sub_gate.flow_area_mm2}mm²")
    
    # Przykład 3: Runner system dla 8 gniazd
    logger.info("\n3. RUNNER SYSTEM dla 8 gniazd:")
    logger.info("-" * 40)
    runners = calculate_graduated_runner_system(
        wall_thickness_mm=2.0,
        num_cavities=8,
        runner_lengths_mm=[30, 50, 80],
        fill_time_s=1.5,
        material="ABS"
    )
    for i, runner in enumerate(runners):
        logger.info(f"   Poziom {i+1}: Ø{runner.diameter_mm}mm × {runner.length_mm}mm")
    
    # Przykład 4: Szybkość ścinania
    logger.info("\n4. SZYBKOŚĆ ŚCINANIA:")
    logger.info("-" * 40)
    shear = calculate_shear_rate_circular(
        volumetric_flow_rate_mm3_s=5000,  # 5 cm³/s
        diameter_mm=3.0
    )
    shear = check_shear_rate_limit(shear, "ABS")
    logger.info(f"   Shear rate: {shear.shear_rate_1_s} 1/s")
    logger.info(f"   Max limit:  {shear.max_allowed_1_s} 1/s")
    logger.info(f"   Status:     {'✓ OK' if shear.is_acceptable else '⚠️ PRZEKROCZONO'}")
    
    # Przykład 5: L/T ratio
    logger.info("\n5. L/T RATIO:")
    logger.info("-" * 40)
    lt = calculate_lt_ratio(
        flow_length_mm=150,
        wall_thickness_mm=2.0,
        material="PC",
        runner_length_mm=80,
        runner_diameter_mm=5
    )
    logger.info(f"   L/T total: {lt.lt_ratio}")
    logger.info(f"   Max L/T:   {lt.max_lt_ratio}")
    logger.info(f"   Status:    {'✓ Wykonalne' if lt.is_feasible else '⚠️ Ryzyko'}")
    logger.info(f"   Zalecane przewężki: {lt.recommended_gates}")
    
    # Przykład 6: Kompletny system zasilania
    logger.info("\n6. KOMPLETNY SYSTEM ZASILANIA:")
    logger.info("-" * 40)
    system = design_complete_feed_system(
        num_cavities=4,
        wall_thickness_mm=2.5,
        part_weight_g=30,
        part_surface_area_mm2=8000,
        cavity_spacing_mm=100,
        material="ABS",
        gate_type=GateType.EDGE,
        fill_time_s=1.2
    )
    logger.info(f"   Sprue:        Ø{system.sprue_diameter_mm}mm")
    logger.info(f"   Primary:      Ø{system.primary_runner.diameter_mm}mm")
    logger.info(f"   Objętość:     {system.total_volume_mm3:.0f}mm³")
    logger.info(f"   Runner/Part:  {system.runner_to_part_ratio:.1%}")
    logger.info(f"   Zbalansowany: {'Tak' if system.is_balanced else 'Nie'}")
    
    logger.info("\n" + "=" * 70)
    logger.info(f"Moduł zawiera {len(get_all_functions())} funkcji obliczeniowych")
    logger.info(f"i {len(get_databases())} baz danych materiałowych")
    logger.info("=" * 70)
