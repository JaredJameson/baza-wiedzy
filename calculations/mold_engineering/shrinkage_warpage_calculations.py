"""
Shrinkage and Warpage Calculations for Injection Mold Design
=============================================================

Moduł zawiera obliczenia inżynierskie dla:
- Skurczu formowania (molding shrinkage) - liniowy i objętościowy
- Wymiarów gniazda z kompensacją skurczu
- Odkształceń (warpage) - przyczyny i predykcja
- Śladów zapadnięć (sink marks) - predykcja głębokości
- Wpływu parametrów procesu na skurcz
- Analizy PVT (Pressure-Volume-Temperature)

Źródła:
- Covestro - "The Fundamentals of Shrinkage in Thermoplastics"
- Kazmer, D. - "Injection Mold Design Engineering" (Hanser, 2007)
- KEYENCE - Injection Molding Formula Collection
- Moldex3D - Warpage Analysis Technical Reference
- ICOMold - Shrinkage Calculation Guidelines
- MISUMI Technical Tutorial
- Wang, J. et al. - "PVT Properties of Polymers for Injection Molding"

Tematy IMD: 110, 141, 143, 144, 145, 181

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

class PolymerType(Enum):
    """Typ polimeru - wpływa na charakterystykę skurczu"""
    AMORPHOUS = "amorphous"              # Amorficzny (ABS, PC, PS, PMMA)
    SEMI_CRYSTALLINE = "semi_crystalline"  # Częściowo krystaliczny (PP, PE, PA, POM)
    CRYSTALLINE = "crystalline"          # Wysoko krystaliczny (HDPE, POM)


class ShrinkagePhase(Enum):
    """Fazy skurczu w procesie wtrysku"""
    IN_MOLD = "in_mold"                  # Skurcz w formie (podczas chłodzenia)
    DEMOLDING = "demolding"              # Skurcz przy wyjmowaniu
    POST_MOLD = "post_mold"              # Skurcz po wyjęciu (do 24-48h)
    TOTAL = "total"                      # Skurcz całkowity


class ShrinkageDirection(Enum):
    """Kierunki skurczu"""
    FLOW = "flow"                        # W kierunku płynięcia (MD)
    TRANSVERSE = "transverse"            # Poprzeczny do płynięcia (TD)
    THICKNESS = "thickness"              # W kierunku grubości
    ISOTROPIC = "isotropic"              # Izotropowy (równomierny)


class WarpageType(Enum):
    """Typy odkształceń (warpage)"""
    DIFFERENTIAL_SHRINKAGE = "differential_shrinkage"  # Różnicowy skurcz
    DIFFERENTIAL_COOLING = "differential_cooling"      # Różnicowe chłodzenie
    ORIENTATION = "orientation"                        # Orientacja molekularna
    FIBER_ORIENTATION = "fiber_orientation"            # Orientacja włókien (GF)
    RESIDUAL_STRESS = "residual_stress"                # Naprężenia resztkowe
    CORNER_EFFECT = "corner_effect"                    # Efekt naroża


class SinkMarkRisk(Enum):
    """Poziom ryzyka zapadnięć (sink marks)"""
    NONE = "none"                        # Brak ryzyka
    LOW = "low"                          # Niskie ryzyko
    MODERATE = "moderate"                # Średnie ryzyko
    HIGH = "high"                        # Wysokie ryzyko
    SEVERE = "severe"                    # Bardzo wysokie ryzyko


# =============================================================================
# BAZA DANYCH SKURCZU MATERIAŁÓW
# =============================================================================

# Dane skurczu dla najpopularniejszych tworzyw
# Wartości w % (np. 0.5 = 0.5%)
# flow = kierunek płynięcia (MD), transverse = poprzeczny (TD)
MATERIAL_SHRINKAGE_DATA: Dict[str, Dict[str, Any]] = {
    # ==================== AMORFICZNE ====================
    "ABS": {
        "type": PolymerType.AMORPHOUS,
        "shrinkage_min": 0.4,
        "shrinkage_max": 0.7,
        "shrinkage_typical": 0.5,
        "flow_shrinkage": (0.4, 0.7),
        "transverse_shrinkage": (0.4, 0.8),
        "anisotropy_ratio": 1.0,  # Transverse/Flow ratio
        "post_shrinkage": 0.05,   # Dodatkowy % po wyjęciu
        "crystallinity": 0,
        "notes": "Bardzo przewidywalny, niski skurcz izotropowy"
    },
    "PS": {
        "type": PolymerType.AMORPHOUS,
        "shrinkage_min": 0.2,
        "shrinkage_max": 0.6,
        "shrinkage_typical": 0.4,
        "flow_shrinkage": (0.2, 0.5),
        "transverse_shrinkage": (0.3, 0.6),
        "anisotropy_ratio": 1.1,
        "post_shrinkage": 0.02,
        "crystallinity": 0,
        "notes": "Bardzo niski skurcz, wysoka stabilność wymiarowa"
    },
    "HIPS": {
        "type": PolymerType.AMORPHOUS,
        "shrinkage_min": 0.4,
        "shrinkage_max": 0.8,
        "shrinkage_typical": 0.5,
        "flow_shrinkage": (0.4, 0.7),
        "transverse_shrinkage": (0.4, 0.8),
        "anisotropy_ratio": 1.1,
        "post_shrinkage": 0.03,
        "crystallinity": 0,
        "notes": "Podobny do PS, lekko wyższy przez dodatek kauczuku"
    },
    "SAN": {
        "type": PolymerType.AMORPHOUS,
        "shrinkage_min": 0.3,
        "shrinkage_max": 0.7,
        "shrinkage_typical": 0.5,
        "flow_shrinkage": (0.3, 0.6),
        "transverse_shrinkage": (0.4, 0.7),
        "anisotropy_ratio": 1.1,
        "post_shrinkage": 0.03,
        "crystallinity": 0,
        "notes": "Stabilny wymiarowo, niski skurcz"
    },
    "PC": {
        "type": PolymerType.AMORPHOUS,
        "shrinkage_min": 0.5,
        "shrinkage_max": 0.7,
        "shrinkage_typical": 0.6,
        "flow_shrinkage": (0.5, 0.7),
        "transverse_shrinkage": (0.5, 0.7),
        "anisotropy_ratio": 1.0,
        "post_shrinkage": 0.05,
        "crystallinity": 0,
        "notes": "Izotropowy, wyższa temp. formy zmniejsza skurcz"
    },
    "PMMA": {
        "type": PolymerType.AMORPHOUS,
        "shrinkage_min": 0.2,
        "shrinkage_max": 0.8,
        "shrinkage_typical": 0.5,
        "flow_shrinkage": (0.2, 0.7),
        "transverse_shrinkage": (0.3, 0.8),
        "anisotropy_ratio": 1.1,
        "post_shrinkage": 0.03,
        "crystallinity": 0,
        "notes": "Niski skurcz, wrażliwy na wilgoć"
    },
    "PVC_RIGID": {
        "type": PolymerType.AMORPHOUS,
        "shrinkage_min": 0.2,
        "shrinkage_max": 0.5,
        "shrinkage_typical": 0.4,
        "flow_shrinkage": (0.1, 0.5),
        "transverse_shrinkage": (0.2, 0.5),
        "anisotropy_ratio": 1.0,
        "post_shrinkage": 0.02,
        "crystallinity": 0,
        "notes": "Bardzo niski skurcz, doskonała stabilność"
    },
    "PVC_FLEXIBLE": {
        "type": PolymerType.AMORPHOUS,
        "shrinkage_min": 0.8,
        "shrinkage_max": 2.1,
        "shrinkage_typical": 1.5,
        "flow_shrinkage": (0.8, 2.0),
        "transverse_shrinkage": (1.0, 2.1),
        "anisotropy_ratio": 1.1,
        "post_shrinkage": 0.1,
        "crystallinity": 0,
        "notes": "Wyższy skurcz przez plastyfikatory"
    },
    "PC_ABS": {
        "type": PolymerType.AMORPHOUS,
        "shrinkage_min": 0.4,
        "shrinkage_max": 0.7,
        "shrinkage_typical": 0.5,
        "flow_shrinkage": (0.4, 0.6),
        "transverse_shrinkage": (0.4, 0.7),
        "anisotropy_ratio": 1.05,
        "post_shrinkage": 0.04,
        "crystallinity": 0,
        "notes": "Blend, łączy właściwości PC i ABS"
    },
    
    # ==================== CZĘŚCIOWO KRYSTALICZNE ====================
    "PP": {
        "type": PolymerType.SEMI_CRYSTALLINE,
        "shrinkage_min": 1.0,
        "shrinkage_max": 2.5,
        "shrinkage_typical": 1.5,
        "flow_shrinkage": (1.0, 2.0),
        "transverse_shrinkage": (1.2, 2.5),
        "anisotropy_ratio": 1.25,
        "post_shrinkage": 0.2,
        "crystallinity": 50,  # %
        "notes": "Wysoki anizotropowy skurcz, kontynuuje 24-48h"
    },
    "PP_GF30": {
        "type": PolymerType.SEMI_CRYSTALLINE,
        "shrinkage_min": 0.3,
        "shrinkage_max": 0.8,
        "shrinkage_typical": 0.5,
        "flow_shrinkage": (0.2, 0.5),
        "transverse_shrinkage": (0.6, 1.2),
        "anisotropy_ratio": 2.4,  # Wysoka anizotropia przez włókna!
        "post_shrinkage": 0.1,
        "crystallinity": 40,
        "notes": "Włókna szklane dramatycznie redukują skurcz MD, zwiększają anizotropię"
    },
    "HDPE": {
        "type": PolymerType.CRYSTALLINE,
        "shrinkage_min": 1.5,
        "shrinkage_max": 4.0,
        "shrinkage_typical": 2.5,
        "flow_shrinkage": (1.5, 3.5),
        "transverse_shrinkage": (2.0, 4.0),
        "anisotropy_ratio": 1.15,
        "post_shrinkage": 0.3,
        "crystallinity": 75,
        "notes": "Bardzo wysoki skurcz, wymaga kompensacji"
    },
    "LDPE": {
        "type": PolymerType.SEMI_CRYSTALLINE,
        "shrinkage_min": 1.5,
        "shrinkage_max": 5.0,
        "shrinkage_typical": 3.0,
        "flow_shrinkage": (1.5, 4.0),
        "transverse_shrinkage": (2.0, 5.0),
        "anisotropy_ratio": 1.25,
        "post_shrinkage": 0.4,
        "crystallinity": 45,
        "notes": "Najwyższy skurcz, nie do precyzyjnych części"
    },
    "LLDPE": {
        "type": PolymerType.SEMI_CRYSTALLINE,
        "shrinkage_min": 1.5,
        "shrinkage_max": 3.0,
        "shrinkage_typical": 2.0,
        "flow_shrinkage": (1.5, 2.5),
        "transverse_shrinkage": (1.8, 3.0),
        "anisotropy_ratio": 1.2,
        "post_shrinkage": 0.25,
        "crystallinity": 40,
        "notes": "Bardziej równomierny niż LDPE"
    },
    "PA6": {
        "type": PolymerType.SEMI_CRYSTALLINE,
        "shrinkage_min": 0.7,
        "shrinkage_max": 2.0,
        "shrinkage_typical": 1.5,
        "flow_shrinkage": (0.7, 1.5),
        "transverse_shrinkage": (1.0, 2.0),
        "anisotropy_ratio": 1.3,
        "post_shrinkage": 0.2,
        "crystallinity": 40,
        "notes": "Post-shrinkage przez absorpcję wilgoci!"
    },
    "PA66": {
        "type": PolymerType.SEMI_CRYSTALLINE,
        "shrinkage_min": 0.8,
        "shrinkage_max": 2.5,
        "shrinkage_typical": 1.5,
        "flow_shrinkage": (0.8, 2.0),
        "transverse_shrinkage": (1.2, 2.5),
        "anisotropy_ratio": 1.25,
        "post_shrinkage": 0.25,
        "crystallinity": 45,
        "notes": "Podobny do PA6, wyższa krystaliczność"
    },
    "PA66_GF30": {
        "type": PolymerType.SEMI_CRYSTALLINE,
        "shrinkage_min": 0.2,
        "shrinkage_max": 0.8,
        "shrinkage_typical": 0.4,
        "flow_shrinkage": (0.2, 0.4),
        "transverse_shrinkage": (0.6, 1.2),
        "anisotropy_ratio": 3.0,  # Bardzo wysoka anizotropia!
        "post_shrinkage": 0.1,
        "crystallinity": 35,
        "notes": "Włókna dramatycznie zmniejszają MD, warpage przez anizotropię"
    },
    "POM": {
        "type": PolymerType.CRYSTALLINE,
        "shrinkage_min": 1.8,
        "shrinkage_max": 3.5,
        "shrinkage_typical": 2.2,
        "flow_shrinkage": (1.6, 2.5),
        "transverse_shrinkage": (1.7, 3.5),
        "anisotropy_ratio": 1.2,
        "post_shrinkage": 0.15,
        "crystallinity": 75,
        "notes": "Wysoki krystaliczny skurcz, POM-C nieco niższy"
    },
    "POM_COPOLYMER": {
        "type": PolymerType.CRYSTALLINE,
        "shrinkage_min": 1.6,
        "shrinkage_max": 2.5,
        "shrinkage_typical": 2.0,
        "flow_shrinkage": (1.6, 2.0),
        "transverse_shrinkage": (1.6, 2.5),
        "anisotropy_ratio": 1.15,
        "post_shrinkage": 0.12,
        "crystallinity": 70,
        "notes": "Bardziej przewidywalny niż homopolimer"
    },
    "PBT": {
        "type": PolymerType.SEMI_CRYSTALLINE,
        "shrinkage_min": 1.0,
        "shrinkage_max": 2.5,
        "shrinkage_typical": 1.5,
        "flow_shrinkage": (1.0, 2.0),
        "transverse_shrinkage": (1.2, 2.5),
        "anisotropy_ratio": 1.25,
        "post_shrinkage": 0.15,
        "crystallinity": 35,
        "notes": "Typowy krystaliczny, GF znacznie redukuje"
    },
    "PBT_GF30": {
        "type": PolymerType.SEMI_CRYSTALLINE,
        "shrinkage_min": 0.3,
        "shrinkage_max": 1.0,
        "shrinkage_typical": 0.5,
        "flow_shrinkage": (0.2, 0.5),
        "transverse_shrinkage": (0.8, 1.5),
        "anisotropy_ratio": 3.0,
        "post_shrinkage": 0.08,
        "crystallinity": 30,
        "notes": "Niska MD, wysoka anizotropia"
    },
    "PET": {
        "type": PolymerType.SEMI_CRYSTALLINE,
        "shrinkage_min": 0.2,
        "shrinkage_max": 2.5,
        "shrinkage_typical": 1.5,
        "flow_shrinkage": (0.2, 2.0),
        "transverse_shrinkage": (0.5, 2.5),
        "anisotropy_ratio": 1.25,
        "post_shrinkage": 0.2,
        "crystallinity": 35,
        "notes": "Szeroki zakres zależny od chłodzenia"
    },
    
    # ==================== WYSOKOWYDAJNE ====================
    "PEEK": {
        "type": PolymerType.SEMI_CRYSTALLINE,
        "shrinkage_min": 1.0,
        "shrinkage_max": 1.5,
        "shrinkage_typical": 1.2,
        "flow_shrinkage": (1.0, 1.4),
        "transverse_shrinkage": (1.0, 1.5),
        "anisotropy_ratio": 1.05,
        "post_shrinkage": 0.1,
        "crystallinity": 35,
        "notes": "Stosunkowo niski dla krystalicznego, wysoka temp formy"
    },
    "PPS_GF40": {
        "type": PolymerType.SEMI_CRYSTALLINE,
        "shrinkage_min": 0.2,
        "shrinkage_max": 0.5,
        "shrinkage_typical": 0.3,
        "flow_shrinkage": (0.1, 0.3),
        "transverse_shrinkage": (0.4, 0.8),
        "anisotropy_ratio": 2.7,
        "post_shrinkage": 0.05,
        "crystallinity": 30,
        "notes": "Bardzo niski MD, wysoka anizotropia"
    },
    "PEI": {
        "type": PolymerType.AMORPHOUS,
        "shrinkage_min": 0.5,
        "shrinkage_max": 0.7,
        "shrinkage_typical": 0.6,
        "flow_shrinkage": (0.5, 0.7),
        "transverse_shrinkage": (0.5, 0.7),
        "anisotropy_ratio": 1.0,
        "post_shrinkage": 0.03,
        "crystallinity": 0,
        "notes": "Amorficzny, stabilny wymiarowo"
    },
    
    # ==================== TPE/TPU ====================
    "TPU": {
        "type": PolymerType.SEMI_CRYSTALLINE,
        "shrinkage_min": 0.5,
        "shrinkage_max": 2.0,
        "shrinkage_typical": 1.0,
        "flow_shrinkage": (0.5, 1.5),
        "transverse_shrinkage": (0.8, 2.0),
        "anisotropy_ratio": 1.3,
        "post_shrinkage": 0.2,
        "crystallinity": 20,
        "notes": "Zależny od twardości (Shore)"
    },
    "TPE": {
        "type": PolymerType.SEMI_CRYSTALLINE,
        "shrinkage_min": 0.5,
        "shrinkage_max": 2.5,
        "shrinkage_typical": 1.5,
        "flow_shrinkage": (0.5, 2.0),
        "transverse_shrinkage": (0.8, 2.5),
        "anisotropy_ratio": 1.25,
        "post_shrinkage": 0.25,
        "crystallinity": 15,
        "notes": "Szeroki zakres zależny od typu"
    },
}


# =============================================================================
# DATACLASSES - STRUKTURY DANYCH
# =============================================================================

@dataclass
class ShrinkageResult:
    """Wynik obliczeń skurczu"""
    material: str
    polymer_type: PolymerType
    shrinkage_percent: float           # Średni skurcz [%]
    shrinkage_range: Tuple[float, float]  # Zakres (min, max) [%]
    flow_shrinkage: Tuple[float, float]   # Skurcz MD [%]
    transverse_shrinkage: Tuple[float, float]  # Skurcz TD [%]
    anisotropy_ratio: float            # Stosunek TD/MD
    post_shrinkage_percent: float      # Skurcz po wyjęciu [%]
    total_shrinkage_percent: float     # Całkowity skurcz [%]
    is_anisotropic: bool               # Czy anizotropowy (ratio > 1.2)
    notes: List[str] = field(default_factory=list)


@dataclass
class CavityDimensionResult:
    """Wynik obliczeń wymiarów gniazda"""
    part_dimension_mm: float           # Wymiar nominalny części [mm]
    shrinkage_percent: float           # Zastosowany skurcz [%]
    cavity_dimension_mm: float         # Wymiar gniazda [mm]
    cavity_tolerance_mm: float         # Tolerancja gniazda [mm]
    cavity_min_mm: float               # Min wymiar gniazda [mm]
    cavity_max_mm: float               # Max wymiar gniazda [mm]
    expansion_factor: float            # Współczynnik powiększenia
    is_hole: bool                      # Czy otwór (rdzeń)
    notes: List[str] = field(default_factory=list)


@dataclass
class VolumetricShrinkageResult:
    """Wynik obliczeń skurczu objętościowego"""
    linear_shrinkage_percent: float    # Skurcz liniowy [%]
    volumetric_shrinkage_percent: float  # Skurcz objętościowy [%]
    specific_volume_melt: float        # Objętość właściwa stopu [cm³/g]
    specific_volume_solid: float       # Objętość właściwa stałego [cm³/g]
    density_increase_percent: float    # Wzrost gęstości [%]
    notes: List[str] = field(default_factory=list)


@dataclass
class SinkMarkResult:
    """Wynik analizy ryzyka zapadnięć (sink marks)"""
    wall_thickness_mm: float           # Grubość ścianki [mm]
    rib_thickness_mm: float            # Grubość żebra [mm]
    rib_to_wall_ratio: float           # Stosunek żebro/ścianka
    sink_risk: SinkMarkRisk            # Poziom ryzyka
    estimated_depth_mm: Optional[float]  # Szacowana głębokość [mm]
    root_diameter_mm: float            # Średnica nasady żebra [mm]
    max_ratio_recommended: float       # Max zalecany stosunek
    correction_needed: bool            # Czy wymaga korekty
    recommendations: List[str] = field(default_factory=list)


@dataclass
class WarpageAnalysisResult:
    """Wynik analizy odkształceń (warpage)"""
    primary_cause: WarpageType         # Główna przyczyna
    risk_level: str                    # "low", "moderate", "high"
    differential_shrinkage_percent: float  # Różnica skurczu [%]
    flow_shrinkage_percent: float      # Skurcz MD [%]
    transverse_shrinkage_percent: float  # Skurcz TD [%]
    estimated_deflection_mm: Optional[float]  # Szacowane odkształcenie [mm]
    contributing_factors: List[WarpageType]  # Czynniki współwystępujące
    recommendations: List[str] = field(default_factory=list)


@dataclass
class ProcessShrinkageEffect:
    """Wpływ parametrów procesu na skurcz"""
    parameter: str                     # Nazwa parametru
    direction: str                     # "increase" lub "decrease"
    shrinkage_effect: str              # Wpływ na skurcz
    magnitude: str                     # "small", "moderate", "large"
    notes: str


@dataclass
class PVTAnalysisResult:
    """Wynik analizy PVT"""
    melt_temperature_C: float          # Temperatura stopu [°C]
    mold_temperature_C: float          # Temperatura formy [°C]
    packing_pressure_MPa: float        # Ciśnienie docisku [MPa]
    specific_volume_at_injection: float  # V przy wtrysku [cm³/g]
    specific_volume_at_ejection: float   # V przy wyjmowaniu [cm³/g]
    specific_volume_at_equilibrium: float  # V równowagi [cm³/g]
    in_mold_shrinkage_percent: float   # Skurcz w formie [%]
    post_mold_shrinkage_percent: float # Skurcz po wyjęciu [%]
    total_volumetric_shrinkage_percent: float  # Całkowity [%]
    notes: List[str] = field(default_factory=list)


# =============================================================================
# FUNKCJE - SKURCZ PODSTAWOWY
# =============================================================================

def get_material_shrinkage(material: str) -> ShrinkageResult:
    """
    Pobiera dane skurczu dla danego materiału.
    
    Args:
        material: Nazwa materiału (np. "ABS", "PP", "PA66_GF30")
        
    Returns:
        ShrinkageResult z pełnymi danymi skurczu
        
    Raises:
        ValueError: Jeśli materiał nie jest w bazie
    """
    material_upper = material.upper().replace(" ", "_").replace("-", "_")
    
    if material_upper not in MATERIAL_SHRINKAGE_DATA:
        available = list(MATERIAL_SHRINKAGE_DATA.keys())
        raise ValueError(f"Materiał '{material}' nie znaleziony. Dostępne: {available}")
    
    data = MATERIAL_SHRINKAGE_DATA[material_upper]
    
    notes = [data.get("notes", "")]
    
    # Analiza anizotropii
    aniso_ratio = data["anisotropy_ratio"]
    is_anisotropic = aniso_ratio > 1.2
    
    if is_anisotropic:
        notes.append(f"UWAGA: Anizotropia {aniso_ratio:.2f} - różny skurcz MD/TD")
    
    if data["type"] == PolymerType.SEMI_CRYSTALLINE:
        notes.append("Semi-krystaliczny: skurcz zależy od szybkości chłodzenia")
    
    if data["post_shrinkage"] > 0.15:
        notes.append(f"Znaczny post-shrinkage {data['post_shrinkage']}% - stabilizuj 24-48h")
    
    total_shrinkage = data["shrinkage_typical"] + data["post_shrinkage"]
    
    return ShrinkageResult(
        material=material_upper,
        polymer_type=data["type"],
        shrinkage_percent=data["shrinkage_typical"],
        shrinkage_range=(data["shrinkage_min"], data["shrinkage_max"]),
        flow_shrinkage=data["flow_shrinkage"],
        transverse_shrinkage=data["transverse_shrinkage"],
        anisotropy_ratio=aniso_ratio,
        post_shrinkage_percent=data["post_shrinkage"],
        total_shrinkage_percent=total_shrinkage,
        is_anisotropic=is_anisotropic,
        notes=notes
    )


def calculate_shrinkage_rate(
    mold_dimension_mm: float,
    part_dimension_mm: float
) -> float:
    """
    Oblicza rzeczywisty współczynnik skurczu z wymiarów.
    
    WZÓR (KEYENCE):
    S (%) = ((Dm - Dp) / Dm) × 100
    
    Gdzie:
    - Dm: wymiar formy (gniazda) [mm]
    - Dp: wymiar części [mm]
    - S: współczynnik skurczu [%]
    
    Args:
        mold_dimension_mm: Wymiar gniazda formy [mm]
        part_dimension_mm: Wymiar gotowej części [mm]
        
    Returns:
        Współczynnik skurczu [%]
    """
    if mold_dimension_mm <= 0:
        raise ValueError("Wymiar formy musi być dodatni")
    
    shrinkage = ((mold_dimension_mm - part_dimension_mm) / mold_dimension_mm) * 100
    return round(shrinkage, 4)


def calculate_cavity_dimension(
    part_dimension_mm: float,
    shrinkage_percent: float,
    part_tolerance_mm: float = 0.1,
    is_hole: bool = False,
    material: Optional[str] = None
) -> CavityDimensionResult:
    """
    Oblicza wymiar gniazda z kompensacją skurczu.
    
    WZÓR:
    Dm = Dp × (1 + S/100)
    
    Lub alternatywnie:
    Dm = Dp / (1 - S/100)
    
    Gdzie:
    - Dm: wymiar gniazda [mm]
    - Dp: wymiar nominalny części [mm]
    - S: współczynnik skurczu [%]
    
    TOLERANCJE GNIAZDA:
    - Typowo 1/3 tolerancji części
    - Dla otworów: wymiar większy (część kurczy się na rdzeń)
    - Dla zewnętrznych: wymiar z połową tolerancji
    
    Args:
        part_dimension_mm: Wymiar nominalny części [mm]
        shrinkage_percent: Współczynnik skurczu [%]
        part_tolerance_mm: Tolerancja części [mm]
        is_hole: True dla otworów (rdzeni), False dla wymiarów zewnętrznych
        material: Nazwa materiału (opcjonalnie dla dodatkowych zaleceń)
        
    Returns:
        CavityDimensionResult z wymiarami gniazda
    """
    notes = []
    
    # Konwersja % na współczynnik
    shrinkage_factor = shrinkage_percent / 100
    
    # Wymiar nominalny gniazda
    # Używamy wzoru: Dm = Dp × (1 + S)
    expansion_factor = 1 + shrinkage_factor
    cavity_nominal = part_dimension_mm * expansion_factor
    
    # Tolerancja gniazda = 1/3 tolerancji części (zasada praktyczna)
    cavity_tolerance = part_tolerance_mm / 3
    
    if is_hole:
        # Dla otworów (rdzeni) - część kurczy się NA rdzeń
        # Rdzeń musi być WIĘKSZY, tolerancja w górę
        cavity_min = cavity_nominal
        cavity_max = cavity_nominal + cavity_tolerance
        notes.append("Otwór (rdzeń): część kurczy się na rdzeń, wymiar w górę")
    else:
        # Dla wymiarów zewnętrznych - część kurczy się OD gniazda
        # Tolerancja symetryczna
        cavity_min = cavity_nominal - cavity_tolerance / 2
        cavity_max = cavity_nominal + cavity_tolerance / 2
        notes.append("Wymiar zewnętrzny: tolerancja symetryczna")
    
    # Dodatkowe zalecenia na podstawie materiału
    if material:
        try:
            mat_data = MATERIAL_SHRINKAGE_DATA.get(material.upper(), {})
            if mat_data.get("anisotropy_ratio", 1.0) > 1.2:
                notes.append(f"UWAGA: {material} ma anizotropowy skurcz - rozważ różne wymiary MD/TD")
            if mat_data.get("post_shrinkage", 0) > 0.1:
                notes.append(f"UWAGA: {material} ma znaczny post-shrinkage - wymiary mogą się zmieniać")
        except (KeyError, AttributeError) as e:
            logger.info(f"Warning: Could not get material shrinkage data for {material}: {e}")
    
    # Praktyczna rada
    if shrinkage_percent > 2.0:
        notes.append("Wysoki skurcz >2% - rozważ próbki przed produkcją")
    
    return CavityDimensionResult(
        part_dimension_mm=part_dimension_mm,
        shrinkage_percent=shrinkage_percent,
        cavity_dimension_mm=round(cavity_nominal, 4),
        cavity_tolerance_mm=round(cavity_tolerance, 4),
        cavity_min_mm=round(cavity_min, 4),
        cavity_max_mm=round(cavity_max, 4),
        expansion_factor=round(expansion_factor, 6),
        is_hole=is_hole,
        notes=notes
    )


def calculate_volumetric_from_linear_shrinkage(
    linear_shrinkage_percent: float,
    is_isotropic: bool = True
) -> VolumetricShrinkageResult:
    """
    Oblicza skurcz objętościowy z liniowego.
    
    WZÓR dla izotropowego:
    Sv ≈ 3 × SL (dla małych wartości)
    
    Dokładny wzór:
    Sv = 1 - (1 - SL)³
    
    Gdzie:
    - Sv: skurcz objętościowy [%]
    - SL: skurcz liniowy [%]
    
    RELACJA:
    - Skurcz objętościowy ~ 3× skurcz liniowy (dla małych wartości)
    - Skurcz objętościowy może sięgać 20% dla niektórych polimerów
    
    Args:
        linear_shrinkage_percent: Skurcz liniowy [%]
        is_isotropic: Czy skurcz jest izotropowy
        
    Returns:
        VolumetricShrinkageResult z konwersją
    """
    notes = []
    
    # Konwersja
    sl = linear_shrinkage_percent / 100
    
    if is_isotropic:
        # Dokładny wzór: Sv = 1 - (1 - SL)³
        sv = 1 - ((1 - sl) ** 3)
        notes.append("Wzór izotropowy: Sv = 1 - (1 - SL)³")
    else:
        # Przybliżenie dla anizotropowego
        sv = 3 * sl
        notes.append("Przybliżenie anizotropowe: Sv ≈ 3 × SL")
    
    volumetric_percent = sv * 100
    
    # Oblicz zmianę gęstości
    # ρ_solid / ρ_melt = 1 / (1 - Sv)
    density_ratio = 1 / (1 - sv)
    density_increase = (density_ratio - 1) * 100
    
    # Typowe wartości objętości właściwej
    # Dla większości polimerów: ~0.9-1.2 cm³/g w stanie stopionym
    # i ~0.85-1.1 cm³/g w stanie stałym
    v_melt = 1.05  # typowa wartość
    v_solid = v_melt * (1 - sv)
    
    notes.append(f"Wzrost gęstości przy krzepnięciu: {density_increase:.1f}%")
    
    if volumetric_percent > 15:
        notes.append("UWAGA: Bardzo wysoki skurcz objętościowy - ryzyko pustek")
    
    return VolumetricShrinkageResult(
        linear_shrinkage_percent=linear_shrinkage_percent,
        volumetric_shrinkage_percent=round(volumetric_percent, 2),
        specific_volume_melt=round(v_melt, 4),
        specific_volume_solid=round(v_solid, 4),
        density_increase_percent=round(density_increase, 2),
        notes=notes
    )


# =============================================================================
# FUNKCJE - SINK MARKS (ZAPADNIĘCIA)
# =============================================================================

def analyze_sink_mark_risk(
    wall_thickness_mm: float,
    rib_thickness_mm: float,
    rib_fillet_radius_mm: float = 0.0,
    material: str = "ABS"
) -> SinkMarkResult:
    """
    Analizuje ryzyko zapadnięć (sink marks) przy żebrach.
    
    ZASADY PROJEKTOWE:
    - Grubość żebra: 40-60% grubości ścianki (minimalizacja sink)
    - Grubość żebra: 60-80% grubości ścianki (maksymalizacja wytrzymałości)
    - Promień nasady: 0.25-0.5× grubość ścianki
    - Średnica nasady (rib + fillet): max 125% grubości ścianki
    
    RYZYKO SINK MARKS:
    - Ratio < 40%: bardzo niskie ryzyko, niska wytrzymałość
    - Ratio 40-60%: niskie ryzyko, dobry kompromis
    - Ratio 60-80%: średnie ryzyko, wysoka wytrzymałość
    - Ratio 80-100%: wysokie ryzyko
    - Ratio > 100%: bardzo wysokie ryzyko
    
    Args:
        wall_thickness_mm: Grubość ścianki bazowej [mm]
        rib_thickness_mm: Grubość żebra [mm]
        rib_fillet_radius_mm: Promień zaokrąglenia nasady [mm]
        material: Nazwa materiału
        
    Returns:
        SinkMarkResult z analizą ryzyka
    """
    recommendations = []
    
    # Oblicz stosunek żebro/ścianka
    ratio = rib_thickness_mm / wall_thickness_mm
    ratio_percent = ratio * 100
    
    # Oblicz średnicę nasady (inscribed circle at rib root)
    # Przybliżenie: root_diameter ≈ rib_thickness + 2×fillet
    root_diameter = rib_thickness_mm + 2 * rib_fillet_radius_mm
    root_to_wall_ratio = root_diameter / wall_thickness_mm
    
    # Określ ryzyko
    if ratio_percent < 40:
        risk = SinkMarkRisk.NONE
        recommendations.append("Bardzo niskie ryzyko sink, ale niska wytrzymałość żebra")
    elif ratio_percent <= 60:
        risk = SinkMarkRisk.LOW
        recommendations.append("Optymalny zakres - dobry kompromis sink/wytrzymałość")
    elif ratio_percent <= 80:
        risk = SinkMarkRisk.MODERATE
        recommendations.append("Średnie ryzyko sink - akceptowalne dla powierzchni technicznych")
    elif ratio_percent <= 100:
        risk = SinkMarkRisk.HIGH
        recommendations.append("Wysokie ryzyko sink - widoczne na powierzchniach kosmetycznych")
    else:
        risk = SinkMarkRisk.SEVERE
        recommendations.append("BARDZO WYSOKIE ryzyko - prawie pewne zapadnięcia")
    
    # Sprawdź średnicę nasady
    if root_to_wall_ratio > 1.25:
        risk = SinkMarkRisk.SEVERE if risk != SinkMarkRisk.SEVERE else risk
        recommendations.append(f"Średnica nasady {root_diameter:.2f}mm > 125% ścianki - zmniejsz promień!")
    
    # Oszacuj głębokość zapadnięcia (empiryczne)
    # Przybliżony wzór: depth ≈ wall × (ratio - 0.5)² × material_factor
    material_factor = 1.0
    if material.upper() in MATERIAL_SHRINKAGE_DATA:
        mat_data = MATERIAL_SHRINKAGE_DATA[material.upper()]
        # Materiały krystaliczne mają większe zapadnięcia
        material_factor = 1.0 + (mat_data.get("shrinkage_typical", 0.5) / 5)
    
    if ratio > 0.5:
        estimated_depth = wall_thickness_mm * ((ratio - 0.5) ** 2) * material_factor * 0.1
    else:
        estimated_depth = None
    
    # Zalecenia poprawcze
    correction_needed = risk in [SinkMarkRisk.HIGH, SinkMarkRisk.SEVERE]
    
    if correction_needed:
        target_rib = wall_thickness_mm * 0.5
        recommendations.append(f"Zalecana grubość żebra: {target_rib:.2f}mm (50% ścianki)")
        
        if rib_fillet_radius_mm > wall_thickness_mm * 0.5:
            recommendations.append(f"Zmniejsz promień nasady do max {wall_thickness_mm * 0.5:.2f}mm")
    
    # Dodatkowe zalecenia
    if rib_fillet_radius_mm < 0.5:
        recommendations.append("Dodaj promień nasady min 0.5mm dla zmniejszenia koncentracji naprężeń")
    
    max_recommended = 0.6 if "GF" in material.upper() else 0.5
    
    return SinkMarkResult(
        wall_thickness_mm=wall_thickness_mm,
        rib_thickness_mm=rib_thickness_mm,
        rib_to_wall_ratio=round(ratio, 3),
        sink_risk=risk,
        estimated_depth_mm=round(estimated_depth, 3) if estimated_depth else None,
        root_diameter_mm=round(root_diameter, 2),
        max_ratio_recommended=max_recommended,
        correction_needed=correction_needed,
        recommendations=recommendations
    )


def calculate_boss_sink_risk(
    wall_thickness_mm: float,
    boss_od_mm: float,
    boss_id_mm: float,
    boss_height_mm: float
) -> SinkMarkResult:
    """
    Analizuje ryzyko zapadnięć przy tulejkach (bossach).
    
    ZASADY DLA BOSSÓW:
    - Grubość ścianki bossa: 40-60% grubości bazowej
    - OD bossa: 2-3× ID (średnica otworu)
    - Rowek redukcyjny: 30% głębokości, 30° kąt
    
    Args:
        wall_thickness_mm: Grubość ścianki bazowej [mm]
        boss_od_mm: Średnica zewnętrzna bossa [mm]
        boss_id_mm: Średnica wewnętrzna (otworu) [mm]
        boss_height_mm: Wysokość bossa [mm]
        
    Returns:
        SinkMarkResult z analizą
    """
    recommendations = []
    
    # Grubość ścianki bossa
    boss_wall = (boss_od_mm - boss_id_mm) / 2
    ratio = boss_wall / wall_thickness_mm
    
    # Stosunek OD/ID
    od_id_ratio = boss_od_mm / boss_id_mm if boss_id_mm > 0 else float('inf')
    
    # Określ ryzyko
    if ratio <= 0.5 and od_id_ratio >= 2.0:
        risk = SinkMarkRisk.LOW
        recommendations.append("Boss w optymalnym zakresie")
    elif ratio <= 0.7:
        risk = SinkMarkRisk.MODERATE
        recommendations.append("Rozważ dodanie rowka redukcyjnego wokół bossa")
    else:
        risk = SinkMarkRisk.HIGH
        recommendations.append("Wysoki stosunek grubości - widoczne zapadnięcie")
    
    # Sprawdź proporcje
    if od_id_ratio < 2.0:
        recommendations.append(f"Zwiększ OD do min {boss_id_mm * 2:.1f}mm (2× ID)")
    elif od_id_ratio > 3.0:
        recommendations.append("OD > 3× ID - niepotrzebnie gruby boss")
    
    # Sprawdź wysokość
    if boss_height_mm > boss_od_mm * 3:
        recommendations.append("Wysokość > 3× OD - rozważ wsparcie żebrem")
    
    # Zalecenia poprawcze
    correction_needed = risk in [SinkMarkRisk.HIGH, SinkMarkRisk.SEVERE]
    
    if correction_needed:
        target_wall = wall_thickness_mm * 0.5
        target_od = boss_id_mm * 2.5
        recommendations.append(f"Zalecane: OD={target_od:.1f}mm, grubość ścianki={target_wall:.2f}mm")
        recommendations.append("Dodaj rowek 30% głębokości, 30° wokół bossa")
    
    return SinkMarkResult(
        wall_thickness_mm=wall_thickness_mm,
        rib_thickness_mm=boss_wall,
        rib_to_wall_ratio=round(ratio, 3),
        sink_risk=risk,
        estimated_depth_mm=None,
        root_diameter_mm=boss_od_mm,
        max_ratio_recommended=0.6,
        correction_needed=correction_needed,
        recommendations=recommendations
    )


# =============================================================================
# FUNKCJE - WARPAGE (ODKSZTAŁCENIA)
# =============================================================================

def analyze_warpage_risk(
    material: str,
    wall_thickness_mm: float,
    part_length_mm: float,
    part_width_mm: float,
    has_ribs: bool = False,
    has_glass_fiber: bool = False,
    estimated_cooling_differential_C: float = 5.0
) -> WarpageAnalysisResult:
    """
    Analizuje ryzyko odkształceń (warpage) części.
    
    PRZYCZYNY WARPAGE:
    1. Differential Shrinkage - różny skurcz MD vs TD
    2. Differential Cooling - różna temp. cavity vs core
    3. Orientation - orientacja molekularna przy przepływie
    4. Fiber Orientation - orientacja włókien w GF
    5. Residual Stress - naprężenia resztkowe
    
    ZASADA:
    Warpage = f(różnica skurczu, geometria, materiał, proces)
    
    Args:
        material: Nazwa materiału
        wall_thickness_mm: Grubość ścianki [mm]
        part_length_mm: Długość części [mm]
        part_width_mm: Szerokość części [mm]
        has_ribs: Czy ma żebra usztywniające
        has_glass_fiber: Czy materiał z włóknem szklanym
        estimated_cooling_differential_C: Różnica temp. chłodzenia cavity/core [°C]
        
    Returns:
        WarpageAnalysisResult z analizą
    """
    recommendations = []
    contributing_factors = []
    
    # Pobierz dane materiału
    material_upper = material.upper().replace(" ", "_").replace("-", "_")
    mat_data = MATERIAL_SHRINKAGE_DATA.get(material_upper, {})
    
    if not mat_data:
        # Domyślne wartości
        flow_shrink = (0.5, 1.0)
        trans_shrink = (0.5, 1.0)
        aniso_ratio = 1.0
        polymer_type = PolymerType.AMORPHOUS
    else:
        flow_shrink = mat_data.get("flow_shrinkage", (0.5, 1.0))
        trans_shrink = mat_data.get("transverse_shrinkage", (0.5, 1.0))
        aniso_ratio = mat_data.get("anisotropy_ratio", 1.0)
        polymer_type = mat_data.get("type", PolymerType.AMORPHOUS)
    
    # Użyj średnich wartości
    flow_shrinkage = (flow_shrink[0] + flow_shrink[1]) / 2
    trans_shrinkage = (trans_shrink[0] + trans_shrink[1]) / 2
    
    # Oblicz różnicę skurczu
    differential_shrinkage = abs(trans_shrinkage - flow_shrinkage)
    
    # Określ główną przyczynę
    if has_glass_fiber or aniso_ratio > 2.0:
        primary_cause = WarpageType.FIBER_ORIENTATION
        contributing_factors.append(WarpageType.DIFFERENTIAL_SHRINKAGE)
        recommendations.append("Materiał GF: orientacja włókien główną przyczyną warpage")
        recommendations.append("Rozważ zmianę lokalizacji przewężki dla kontroli orientacji")
    elif aniso_ratio > 1.3:
        primary_cause = WarpageType.DIFFERENTIAL_SHRINKAGE
        contributing_factors.append(WarpageType.ORIENTATION)
        recommendations.append(f"Anizotropia {aniso_ratio:.2f}: różny skurcz MD/TD")
    elif estimated_cooling_differential_C > 10:
        primary_cause = WarpageType.DIFFERENTIAL_COOLING
        contributing_factors.append(WarpageType.RESIDUAL_STRESS)
        recommendations.append("Duża różnica temperatur: wyrównaj chłodzenie cavity/core")
    else:
        primary_cause = WarpageType.ORIENTATION
        recommendations.append("Orientacja molekularna - normalne dla wtrysku")
    
    # Oszacuj poziom ryzyka
    if differential_shrinkage < 0.2 and aniso_ratio < 1.2:
        risk_level = "low"
    elif differential_shrinkage < 0.5 or aniso_ratio < 1.5:
        risk_level = "moderate"
    else:
        risk_level = "high"
    
    # Dodaj czynniki współwystępujące
    if estimated_cooling_differential_C > 5:
        contributing_factors.append(WarpageType.DIFFERENTIAL_COOLING)
    
    if polymer_type == PolymerType.SEMI_CRYSTALLINE:
        contributing_factors.append(WarpageType.RESIDUAL_STRESS)
        recommendations.append("Semi-krystaliczny: wolniejsze chłodzenie zmniejsza warpage")
    
    # Oszacuj odkształcenie (bardzo przybliżone)
    # Empiryczny wzór: deflection ≈ L² × Δε / (8 × t)
    # gdzie Δε = differential strain ≈ differential_shrinkage/100
    aspect_ratio = part_length_mm / part_width_mm if part_width_mm > 0 else 1.0
    
    if aspect_ratio > 3 or part_length_mm > 200:
        delta_epsilon = differential_shrinkage / 100
        estimated_deflection = (part_length_mm ** 2) * delta_epsilon / (8 * wall_thickness_mm)
        estimated_deflection = min(estimated_deflection, part_length_mm * 0.05)  # Cap at 5% długości
    else:
        estimated_deflection = None
    
    # Dodatkowe zalecenia
    if has_ribs:
        recommendations.append("Żebra mogą zwiększyć lub zmniejszyć warpage zależnie od orientacji")
    
    if risk_level == "high":
        recommendations.append("Rozważ symulację CAE (Moldflow/Moldex3D) przed produkcją")
        recommendations.append("Optymalizuj: temp. formy, ciśnienie docisku, czas chłodzenia")
    
    return WarpageAnalysisResult(
        primary_cause=primary_cause,
        risk_level=risk_level,
        differential_shrinkage_percent=round(differential_shrinkage, 3),
        flow_shrinkage_percent=round(flow_shrinkage, 3),
        transverse_shrinkage_percent=round(trans_shrinkage, 3),
        estimated_deflection_mm=round(estimated_deflection, 2) if estimated_deflection else None,
        contributing_factors=contributing_factors,
        recommendations=recommendations
    )


# =============================================================================
# FUNKCJE - WPŁYW PROCESU NA SKURCZ
# =============================================================================

def get_process_shrinkage_effects() -> List[ProcessShrinkageEffect]:
    """
    Zwraca listę wpływów parametrów procesu na skurcz.
    
    ZASADY OGÓLNE:
    - Wyższe ciśnienie docisku → niższy skurcz
    - Wyższa temp. stopu → wyższy skurcz (dla krystalicznych)
    - Wyższa temp. formy → wyższy skurcz (dla krystalicznych)
    - Dłuższy czas docisku → niższy skurcz
    - Szybsze chłodzenie → niższy skurcz (dla krystalicznych)
    
    Returns:
        Lista ProcessShrinkageEffect
    """
    effects = [
        ProcessShrinkageEffect(
            parameter="Ciśnienie docisku (holding pressure)",
            direction="increase",
            shrinkage_effect="decrease",
            magnitude="large",
            notes="Wyższe ciśnienie = większa gęstość upakowania = mniejszy skurcz"
        ),
        ProcessShrinkageEffect(
            parameter="Czas docisku (holding time)",
            direction="increase",
            shrinkage_effect="decrease",
            magnitude="moderate",
            notes="Dłuższy czas = więcej materiału dopakowanego do kompensacji"
        ),
        ProcessShrinkageEffect(
            parameter="Temperatura stopu (melt temp)",
            direction="increase",
            shrinkage_effect="increase",
            magnitude="moderate",
            notes="Wyższa temp = większa zmiana objętości przy chłodzeniu (krystaliczne)"
        ),
        ProcessShrinkageEffect(
            parameter="Temperatura formy (mold temp)",
            direction="increase",
            shrinkage_effect="increase",
            magnitude="moderate",
            notes="Wyższa temp = wolniejsze chłodzenie = wyższa krystaliczność = większy skurcz"
        ),
        ProcessShrinkageEffect(
            parameter="Czas chłodzenia (cooling time)",
            direction="increase",
            shrinkage_effect="decrease",
            magnitude="small",
            notes="Więcej skurczu następuje w formie = mniej post-shrinkage"
        ),
        ProcessShrinkageEffect(
            parameter="Prędkość wtrysku (injection speed)",
            direction="increase",
            shrinkage_effect="decrease",
            magnitude="small",
            notes="Szybszy wtrysk = wyższa orientacja = mniejszy skurcz MD"
        ),
        ProcessShrinkageEffect(
            parameter="Rozmiar przewężki (gate size)",
            direction="increase",
            shrinkage_effect="decrease",
            magnitude="moderate",
            notes="Większa przewężka = dłuższe utrzymanie ciśnienia = mniejszy skurcz"
        ),
        ProcessShrinkageEffect(
            parameter="Grubość ścianki (wall thickness)",
            direction="increase",
            shrinkage_effect="increase",
            magnitude="large",
            notes="Grubsze ścianki = wolniejsze chłodzenie = większy skurcz"
        ),
    ]
    return effects


def estimate_shrinkage_with_process(
    material: str,
    base_shrinkage_percent: float,
    packing_pressure_percent: float = 80,
    mold_temp_deviation_C: float = 0,
    wall_thickness_mm: float = 2.5
) -> Tuple[float, List[str]]:
    """
    Szacuje skurcz z uwzględnieniem parametrów procesu.
    
    KOREKTY (empiryczne):
    - Ciśnienie docisku: każde +10% ciśnienia = -2% skurczu (od bazowego)
    - Temp. formy: każde +10°C = +5% skurczu (dla krystalicznych)
    - Grubość: każdy +1mm = +10% skurczu
    
    Args:
        material: Nazwa materiału
        base_shrinkage_percent: Bazowy skurcz z karty materiałowej [%]
        packing_pressure_percent: Ciśnienie docisku [% ciśnienia wtrysku]
        mold_temp_deviation_C: Odchylenie temp. formy od zalecanej [°C]
        wall_thickness_mm: Grubość ścianki [mm]
        
    Returns:
        Tuple[adjusted_shrinkage, notes]
    """
    notes = []
    adjusted = base_shrinkage_percent
    
    # Pobierz dane materiału
    mat_data = MATERIAL_SHRINKAGE_DATA.get(material.upper(), {})
    is_crystalline = mat_data.get("type") in [PolymerType.SEMI_CRYSTALLINE, PolymerType.CRYSTALLINE]
    
    # Korekta ciśnienia docisku
    # Baseline = 80%, każde +10% = -2% skurczu
    pressure_factor = 1 - (packing_pressure_percent - 80) / 10 * 0.02
    adjusted *= pressure_factor
    if packing_pressure_percent != 80:
        notes.append(f"Korekta ciśnienia {packing_pressure_percent}%: ×{pressure_factor:.3f}")
    
    # Korekta temperatury formy (głównie dla krystalicznych)
    if is_crystalline and mold_temp_deviation_C != 0:
        temp_factor = 1 + (mold_temp_deviation_C / 10) * 0.05
        adjusted *= temp_factor
        notes.append(f"Korekta temp. formy {mold_temp_deviation_C:+.0f}°C: ×{temp_factor:.3f}")
    
    # Korekta grubości (od bazowej 2.5mm)
    if wall_thickness_mm != 2.5:
        thickness_factor = 1 + (wall_thickness_mm - 2.5) * 0.10
        thickness_factor = max(0.8, min(thickness_factor, 1.5))  # Limit 0.8-1.5
        adjusted *= thickness_factor
        notes.append(f"Korekta grubości {wall_thickness_mm}mm: ×{thickness_factor:.3f}")
    
    notes.append(f"Skorygowany skurcz: {adjusted:.3f}% (baza: {base_shrinkage_percent:.3f}%)")
    
    return round(adjusted, 3), notes


# =============================================================================
# FUNKCJE - ANALIZA PVT
# =============================================================================

def estimate_pvt_shrinkage(
    material: str,
    melt_temp_C: float,
    mold_temp_C: float,
    packing_pressure_MPa: float = 50,
    ejection_temp_C: Optional[float] = None
) -> PVTAnalysisResult:
    """
    Szacuje skurcz na podstawie analizy PVT.
    
    TEORIA PVT:
    - Skurcz = zmiana objętości właściwej podczas chłodzenia
    - V przy wtrysku (wysokie P, wysokie T) → V przy wyrzucie (niskie P, średnie T)
    - In-mold shrinkage: Vm - Ve (w formie pod ciśnieniem)
    - Post-mold shrinkage: Ve - Vf (po wyrzucie, swobodne chłodzenie)
    
    PRZYBLIŻENIE:
    ΔV/V ≈ β × ΔT - κ × ΔP
    
    Gdzie:
    - β: współczynnik rozszerzalności termicznej [1/°C]
    - κ: ściśliwość izotermiczna [1/MPa]
    
    Args:
        material: Nazwa materiału
        melt_temp_C: Temperatura stopu [°C]
        mold_temp_C: Temperatura formy [°C]
        packing_pressure_MPa: Ciśnienie docisku [MPa]
        ejection_temp_C: Temperatura wyrzutu [°C] (jeśli None, szacowana)
        
    Returns:
        PVTAnalysisResult z analizą
    """
    notes = []
    
    # Pobierz dane materiału
    mat_data = MATERIAL_SHRINKAGE_DATA.get(material.upper(), {})
    
    if not mat_data:
        notes.append(f"Materiał {material} nie w bazie - użyto wartości domyślnych")
        base_shrinkage = 1.0
        beta = 6e-5  # Typowy współczynnik [1/°C]
    else:
        base_shrinkage = mat_data.get("shrinkage_typical", 1.0)
        # Szacowanie beta na podstawie typu polimeru
        if mat_data.get("type") == PolymerType.AMORPHOUS:
            beta = 5e-5
        else:
            beta = 8e-5  # Krystaliczne mają wyższy
    
    # Szacuj temperaturę wyrzutu jeśli nie podana
    if ejection_temp_C is None:
        # Typowo: Teject = Tmold + (Tmelt - Tmold) × 0.3
        ejection_temp_C = mold_temp_C + (melt_temp_C - mold_temp_C) * 0.3
    
    # Temperatura równowagi (pokojowa)
    equilibrium_temp_C = 23
    
    # Typowe wartości objętości właściwej (cm³/g)
    # V przy wysokiej temp ≈ 1.05-1.15 dla większości polimerów
    # V przy pokojowej ≈ 0.90-1.05
    v_at_injection = 1.10  # Przybliżenie
    
    # Kompresja przez ciśnienie: ΔV ≈ -κ × P × V
    # κ ≈ 0.0005 1/MPa dla polimerów
    kappa = 0.0005
    v_compressed = v_at_injection * (1 - kappa * packing_pressure_MPa)
    
    # Chłodzenie w formie: ΔV ≈ -β × ΔT × V
    delta_T_in_mold = melt_temp_C - ejection_temp_C
    v_at_ejection = v_compressed * (1 - beta * delta_T_in_mold)
    
    # Chłodzenie po wyrzucie
    delta_T_post = ejection_temp_C - equilibrium_temp_C
    v_at_equilibrium = v_at_ejection * (1 - beta * delta_T_post)
    
    # Oblicz skurcz
    in_mold_shrinkage = (v_at_injection - v_at_ejection) / v_at_injection * 100
    post_mold_shrinkage = (v_at_ejection - v_at_equilibrium) / v_at_ejection * 100
    total_volumetric = (v_at_injection - v_at_equilibrium) / v_at_injection * 100
    
    # Notatki
    notes.append(f"Analiza PVT dla {material}")
    notes.append(f"ΔT w formie: {delta_T_in_mold:.0f}°C, ΔT po wyrzucie: {delta_T_post:.0f}°C")
    notes.append(f"Skurcz objętościowy ≈ 3× skurcz liniowy")
    
    if packing_pressure_MPa < 40:
        notes.append("UWAGA: Niskie ciśnienie docisku - większy skurcz")
    
    return PVTAnalysisResult(
        melt_temperature_C=melt_temp_C,
        mold_temperature_C=mold_temp_C,
        packing_pressure_MPa=packing_pressure_MPa,
        specific_volume_at_injection=round(v_at_injection, 4),
        specific_volume_at_ejection=round(v_at_ejection, 4),
        specific_volume_at_equilibrium=round(v_at_equilibrium, 4),
        in_mold_shrinkage_percent=round(in_mold_shrinkage, 2),
        post_mold_shrinkage_percent=round(post_mold_shrinkage, 2),
        total_volumetric_shrinkage_percent=round(total_volumetric, 2),
        notes=notes
    )


# =============================================================================
# FUNKCJE POMOCNICZE
# =============================================================================

def get_all_materials() -> List[str]:
    """Zwraca listę wszystkich materiałów w bazie."""
    return list(MATERIAL_SHRINKAGE_DATA.keys())


def get_materials_by_shrinkage_range(
    max_shrinkage_percent: float = 1.0
) -> List[Tuple[str, float]]:
    """
    Zwraca materiały z skurczem poniżej podanego limitu.
    
    Args:
        max_shrinkage_percent: Maksymalny dopuszczalny skurcz [%]
        
    Returns:
        Lista krotek (material, typical_shrinkage)
    """
    results = []
    for mat, data in MATERIAL_SHRINKAGE_DATA.items():
        if data["shrinkage_typical"] <= max_shrinkage_percent:
            results.append((mat, data["shrinkage_typical"]))
    
    return sorted(results, key=lambda x: x[1])


def get_isotropic_materials() -> List[str]:
    """Zwraca materiały o izotropowym skurczu (anisotropy < 1.2)."""
    return [
        mat for mat, data in MATERIAL_SHRINKAGE_DATA.items()
        if data.get("anisotropy_ratio", 1.0) < 1.2
    ]


def compare_materials_shrinkage(materials: List[str]) -> Dict[str, Dict[str, Any]]:
    """
    Porównuje skurcz wielu materiałów.
    
    Args:
        materials: Lista nazw materiałów
        
    Returns:
        Słownik z porównaniem
    """
    comparison = {}
    for mat in materials:
        mat_upper = mat.upper()
        if mat_upper in MATERIAL_SHRINKAGE_DATA:
            data = MATERIAL_SHRINKAGE_DATA[mat_upper]
            comparison[mat_upper] = {
                "typical": data["shrinkage_typical"],
                "range": (data["shrinkage_min"], data["shrinkage_max"]),
                "anisotropy": data["anisotropy_ratio"],
                "type": data["type"].value
            }
    return comparison


# =============================================================================
# PRZYKŁADY UŻYCIA
# =============================================================================

if __name__ == "__main__":
    logger.info("=" * 70)
    logger.info("MODUŁ SKURCZU I ODKSZTAŁCEŃ - PRZYKŁADY")
    logger.info("=" * 70)
    
    # Przykład 1: Pobierz dane skurczu materiału
    logger.info("\n1. DANE SKURCZU DLA ABS:")
    result = get_material_shrinkage("ABS")
    logger.info(f"   Typ: {result.polymer_type.value}")
    logger.info(f"   Skurcz typowy: {result.shrinkage_percent}%")
    logger.info(f"   Zakres: {result.shrinkage_range[0]}-{result.shrinkage_range[1]}%")
    logger.info(f"   Anizotropia: {result.anisotropy_ratio}")
    logger.info(f"   Post-shrinkage: {result.post_shrinkage_percent}%")
    
    # Przykład 2: Oblicz wymiar gniazda
    logger.info("\n2. WYMIAR GNIAZDA DLA CZĘŚCI 100mm:")
    cavity = calculate_cavity_dimension(
        part_dimension_mm=100.0,
        shrinkage_percent=0.6,
        part_tolerance_mm=0.1,
        is_hole=False,
        material="ABS"
    )
    logger.info(f"   Wymiar gniazda: {cavity.cavity_dimension_mm}mm")
    logger.info(f"   Zakres: {cavity.cavity_min_mm} - {cavity.cavity_max_mm}mm")
    logger.info(f"   Współczynnik: {cavity.expansion_factor}")
    
    # Przykład 3: Analiza sink marks
    logger.info("\n3. ANALIZA SINK MARKS (żebro):")
    sink = analyze_sink_mark_risk(
        wall_thickness_mm=2.5,
        rib_thickness_mm=1.5,  # 60% ścianki
        rib_fillet_radius_mm=0.5,
        material="PP"
    )
    logger.info(f"   Stosunek żebro/ścianka: {sink.rib_to_wall_ratio:.2f} ({sink.rib_to_wall_ratio*100:.0f}%)")
    logger.info(f"   Ryzyko: {sink.sink_risk.value}")
    logger.info(f"   Korekta potrzebna: {sink.correction_needed}")
    for rec in sink.recommendations[:2]:
        logger.info(f"   → {rec}")
    
    # Przykład 4: Analiza warpage dla materiału GF
    logger.info("\n4. ANALIZA WARPAGE (PA66 GF30):")
    warp = analyze_warpage_risk(
        material="PA66_GF30",
        wall_thickness_mm=2.0,
        part_length_mm=150,
        part_width_mm=50,
        has_glass_fiber=True
    )
    logger.info(f"   Główna przyczyna: {warp.primary_cause.value}")
    logger.info(f"   Poziom ryzyka: {warp.risk_level}")
    logger.info(f"   Różnica skurczu MD/TD: {warp.differential_shrinkage_percent}%")
    if warp.estimated_deflection_mm:
        logger.info(f"   Szacowane odkształcenie: {warp.estimated_deflection_mm}mm")
    for rec in warp.recommendations[:2]:
        logger.info(f"   → {rec}")
    
    # Przykład 5: Konwersja skurcz liniowy → objętościowy
    logger.info("\n5. KONWERSJA SKURCZU:")
    vol = calculate_volumetric_from_linear_shrinkage(1.5, is_isotropic=True)
    logger.info(f"   Skurcz liniowy: {vol.linear_shrinkage_percent}%")
    logger.info(f"   Skurcz objętościowy: {vol.volumetric_shrinkage_percent}%")
    logger.info(f"   Wzrost gęstości: {vol.density_increase_percent}%")
    
    # Przykład 6: Materiały o niskim skurczu
    logger.info("\n6. MATERIAŁY O NISKIM SKURCZU (<1%):")
    low_shrink = get_materials_by_shrinkage_range(1.0)
    for mat, shrink in low_shrink[:5]:
        logger.info(f"   {mat}: {shrink}%")
    
    # Przykład 7: Analiza PVT
    logger.info("\n7. ANALIZA PVT (PP):")
    pvt = estimate_pvt_shrinkage(
        material="PP",
        melt_temp_C=230,
        mold_temp_C=40,
        packing_pressure_MPa=60
    )
    logger.info(f"   V przy wtrysku: {pvt.specific_volume_at_injection} cm³/g")
    logger.info(f"   V przy wyrzucie: {pvt.specific_volume_at_ejection} cm³/g")
    logger.info(f"   Skurcz w formie: {pvt.in_mold_shrinkage_percent}%")
    logger.info(f"   Post-shrinkage: {pvt.post_mold_shrinkage_percent}%")
    logger.info(f"   Całkowity: {pvt.total_volumetric_shrinkage_percent}%")
