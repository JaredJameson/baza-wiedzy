"""
STARTUP PARAMETERS MODULE
=========================

Parametry startowe procesu wtrysku dla różnych kombinacji:
- Materiał + grubość ścianki
- Typ części (thin-wall, standard, thick-wall)
- Zalecane ustawienia maszyny

Źródła:
- Arburg Practical Guide to Injection Moulding
- LANXESS Processing Data for Injection Moulders
- Scientific Molding Principles (RJG, Paulson)
- Material supplier datasheets (BASF, DuPont, SABIC)

Author: ARGUS System
Version: 1.0
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any
from enum import Enum
import math
import logging

logger = logging.getLogger(__name__)


# =============================================================================
# ENUMERATIONS
# =============================================================================

class WallThicknessCategory(str, Enum):
    """Kategorie grubości ścianki."""
    THIN_WALL = "thin_wall"      # < 1.5mm - packaging, caps
    STANDARD = "standard"         # 1.5 - 3.0mm - most parts
    THICK_WALL = "thick_wall"     # > 3.0mm - structural parts


class PartComplexity(str, Enum):
    """Złożoność geometrii części."""
    SIMPLE = "simple"             # Box, cylinder - short flow
    MODERATE = "moderate"         # Ribs, bosses, moderate flow
    COMPLEX = "complex"           # Long flow, thin ribs, tight tolerances


class SurfaceRequirement(str, Enum):
    """Wymagania powierzchniowe."""
    TECHNICAL = "technical"       # Functional, no visual requirements
    STANDARD = "standard"         # General visual appearance
    HIGH_GLOSS = "high_gloss"     # Optical, cosmetic, Class A
    TEXTURED = "textured"         # Grain, matte finish


# =============================================================================
# DATA CLASSES
# =============================================================================

@dataclass
class WallThicknessRange:
    """Zalecane grubości ścianki dla materiału."""
    material_id: str
    min_mm: float           # Minimalna grubość [mm]
    recommended_mm: float   # Zalecana grubość [mm]
    max_mm: float           # Maksymalna grubość [mm]
    thin_wall_limit_mm: float  # Granica thin-wall [mm]
    notes: str = ""


@dataclass
class StartupParameters:
    """Kompletne parametry startowe procesu."""
    
    # Identyfikacja
    material_id: str
    wall_thickness_mm: float
    wall_category: WallThicknessCategory
    
    # Temperatury [°C]
    melt_temp_c: float
    melt_temp_range: Tuple[float, float]
    mold_temp_c: float
    mold_temp_range: Tuple[float, float]
    
    # Profile temperatur cylindra [°C] (strefa 1 = podajnik → dysza)
    barrel_zone_1_c: float  # Feed zone
    barrel_zone_2_c: float
    barrel_zone_3_c: float
    barrel_zone_4_c: float  # Metering zone
    nozzle_temp_c: float
    
    # Prędkości [mm/s lub %]
    injection_speed_mm_s: float
    injection_speed_range: Tuple[float, float]
    injection_speed_profile: str  # "constant", "slow-fast", "slow-fast-slow"
    screw_rpm: int
    screw_rpm_range: Tuple[int, int]
    
    # Ciśnienia [bar]
    injection_pressure_bar: float
    injection_pressure_max_bar: float
    holding_pressure_bar: float
    holding_pressure_percent: float  # % ciśnienia wtrysku
    back_pressure_bar: float
    
    # Czasy [s]
    injection_time_s: float
    holding_time_s: float
    cooling_time_s: float
    cycle_time_s: float
    
    # V/P Switchover
    vp_switchover_percent: float  # % napełnienia gniazda
    cushion_mm: float
    cushion_range: Tuple[float, float]
    
    # Notatki
    notes: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


@dataclass
class CoolingTimeFactors:
    """Współczynniki do obliczania czasu chłodzenia."""
    material_factor: float      # Zależny od materiału (0.8-2.0)
    thermal_diffusivity: float  # mm²/s
    ejection_temp_c: float      # Temperatura wypychania


# =============================================================================
# WALL THICKNESS DATABASE
# =============================================================================

WALL_THICKNESS_RANGES: Dict[str, WallThicknessRange] = {
    # Amorficzne
    "ABS": WallThicknessRange("ABS", 1.14, 2.5, 3.56, 1.5, 
        "Dobra płynność, uniwersalny"),
    "PC": WallThicknessRange("PC", 1.02, 2.5, 3.81, 1.5, 
        "Wysoka lepkość, wymaga wyższych ciśnień"),
    "PC_ABS": WallThicknessRange("PC_ABS", 1.14, 2.5, 3.56, 1.5, 
        "Kompromis między PC i ABS"),
    "PMMA": WallThicknessRange("PMMA", 0.64, 2.5, 6.35, 1.5, 
        "Optyczne, wrażliwy na naprężenia"),
    "PS": WallThicknessRange("PS", 0.89, 2.0, 3.81, 1.2, 
        "Kruchy, dobra płynność"),
    "SAN": WallThicknessRange("SAN", 0.89, 2.0, 3.81, 1.2, 
        "Podobny do PS"),
    
    # Częściowo krystaliczne
    "PP": WallThicknessRange("PP", 0.64, 2.0, 3.81, 1.0, 
        "Bardzo dobra płynność, wysoki skurcz"),
    "PE_HD": WallThicknessRange("PE_HD", 0.76, 2.0, 5.08, 1.2, 
        "Wysoki skurcz, łatwy w przetwórstwie"),
    "PE_LD": WallThicknessRange("PE_LD", 0.64, 2.0, 5.08, 1.0, 
        "Bardzo dobra płynność"),
    "POM": WallThicknessRange("POM", 0.76, 2.0, 3.05, 1.2, 
        "Wysoka precyzja, średnia płynność"),
    "PBT": WallThicknessRange("PBT", 0.76, 2.0, 3.05, 1.2, 
        "Szybka krystalizacja"),
    "PET": WallThicknessRange("PET", 0.64, 2.0, 4.0, 1.0, 
        "Bardzo wrażliwy na wilgoć"),
    
    # Poliamidy
    "PA6": WallThicknessRange("PA6", 0.76, 2.0, 2.92, 1.2, 
        "Higroskopijny! Suszenie obowiązkowe"),
    "PA66": WallThicknessRange("PA66", 0.76, 2.0, 2.92, 1.2, 
        "Wyższa temp. przetwórstwa niż PA6"),
    "PA6_GF30": WallThicknessRange("PA6_GF30", 0.76, 2.5, 3.5, 1.5, 
        "Anizotropowy skurcz, zużycie ślimaka"),
    "PA66_GF30": WallThicknessRange("PA66_GF30", 0.76, 2.5, 3.5, 1.5, 
        "Słabe linie łączenia"),
    
    # Elastomery
    "TPE": WallThicknessRange("TPE", 1.0, 2.5, 5.0, 1.5,
        "Zależne od twardości Shore"),
    "TPU": WallThicknessRange("TPU", 1.0, 2.5, 4.0, 1.5,
        "Higroskopijny, elastyczny"),
    "TPE_E": WallThicknessRange("TPE_E", 1.0, 2.5, 4.5, 1.5,
        "Hytrel - poliester TPE, odporny chemicznie"),

    # Materiały wysokowydajne (MOLDWISE integration)
    "ASA": WallThicknessRange("ASA", 1.14, 2.5, 3.56, 1.5,
        "Jak ABS ale odporny na UV, zewnętrzne"),
    "PC_HT": WallThicknessRange("PC_HT", 1.02, 2.5, 3.5, 1.5,
        "PC wysokotemperaturowy, do 150°C użytkowania"),
    "PC_PBT": WallThicknessRange("PC_PBT", 1.0, 2.5, 3.5, 1.5,
        "Blend PC/PBT, automotive, odporny chemicznie"),
    "PPE_PS": WallThicknessRange("PPE_PS", 1.0, 2.5, 3.5, 1.5,
        "Noryl - PPE/PS, hydroliticznie stabilny"),
    "POM_CO": WallThicknessRange("POM_CO", 0.76, 2.0, 3.05, 1.2,
        "POM kopolimer - lepsza stabilność termiczna niż homo"),
    "PEI": WallThicknessRange("PEI", 1.0, 2.5, 4.0, 1.5,
        "Ultem - wysokotemperaturowy, wymaga suszenia 150°C"),
    "PES": WallThicknessRange("PES", 1.0, 2.5, 4.0, 1.5,
        "Polietersulfon - do 200°C użytkowania, higroskopijny"),
}


# =============================================================================
# COOLING TIME FACTORS
# =============================================================================

COOLING_TIME_FACTORS: Dict[str, CoolingTimeFactors] = {
    # Amorficzne (szybsze chłodzenie)
    "ABS": CoolingTimeFactors(1.0, 0.083, 90),
    "PC": CoolingTimeFactors(1.5, 0.073, 120),
    "PC_ABS": CoolingTimeFactors(1.2, 0.078, 100),
    "PMMA": CoolingTimeFactors(1.1, 0.080, 85),
    "PS": CoolingTimeFactors(0.9, 0.090, 80),
    
    # Częściowo krystaliczne (wolniejsze - krystalizacja)
    "PP": CoolingTimeFactors(0.9, 0.092, 90),
    "PE_HD": CoolingTimeFactors(0.85, 0.095, 80),
    "POM": CoolingTimeFactors(1.1, 0.085, 100),
    "PBT": CoolingTimeFactors(1.2, 0.080, 120),
    
    # Poliamidy (wymagają wyższej temp. formy)
    "PA6": CoolingTimeFactors(1.3, 0.075, 100),
    "PA66": CoolingTimeFactors(1.4, 0.072, 120),
    "PA6_GF30": CoolingTimeFactors(1.2, 0.080, 100),
    "PA66_GF30": CoolingTimeFactors(1.3, 0.078, 120),

    # Elastomery
    "TPE": CoolingTimeFactors(1.0, 0.085, 60),
    "TPU": CoolingTimeFactors(1.1, 0.080, 70),
    "TPE_E": CoolingTimeFactors(1.1, 0.082, 70),

    # Wysokowydajne (MOLDWISE integration)
    "ASA": CoolingTimeFactors(1.0, 0.083, 90),      # Podobne do ABS
    "PC_HT": CoolingTimeFactors(1.6, 0.070, 140),   # Wolniejsze, wyższa temp. wypychania
    "PC_PBT": CoolingTimeFactors(1.3, 0.076, 110),  # Między PC a PBT
    "PPE_PS": CoolingTimeFactors(1.2, 0.078, 100),  # Umiarkowane
    "POM_CO": CoolingTimeFactors(1.0, 0.087, 100),  # Szybszy niż homo
    "PEI": CoolingTimeFactors(1.8, 0.065, 180),     # Wolny, bardzo wysoka temp.
    "PES": CoolingTimeFactors(1.7, 0.068, 170),     # Wolny, wysoka temp.
    "SAN": CoolingTimeFactors(0.95, 0.088, 85),     # Jak PS
    "PE_LD": CoolingTimeFactors(0.80, 0.098, 70),   # Szybkie chłodzenie
    "PET": CoolingTimeFactors(1.25, 0.077, 110),    # Umiarkowane
}


# =============================================================================
# INJECTION SPEED GUIDELINES
# =============================================================================

# Prędkość wtrysku [mm/s] w zależności od grubości i materiału
INJECTION_SPEED_GUIDELINES: Dict[str, Dict[WallThicknessCategory, Tuple[float, float, float]]] = {
    # Format: (min, typical, max) mm/s
    
    # Materiały o dobrej płynności
    "PP": {
        WallThicknessCategory.THIN_WALL: (150, 200, 300),
        WallThicknessCategory.STANDARD: (80, 120, 180),
        WallThicknessCategory.THICK_WALL: (30, 50, 80),
    },
    "PE_HD": {
        WallThicknessCategory.THIN_WALL: (150, 200, 280),
        WallThicknessCategory.STANDARD: (80, 120, 180),
        WallThicknessCategory.THICK_WALL: (30, 50, 80),
    },
    
    # Materiały standardowe
    "ABS": {
        WallThicknessCategory.THIN_WALL: (100, 150, 200),
        WallThicknessCategory.STANDARD: (50, 80, 120),
        WallThicknessCategory.THICK_WALL: (20, 40, 60),
    },
    "PS": {
        WallThicknessCategory.THIN_WALL: (120, 160, 220),
        WallThicknessCategory.STANDARD: (60, 100, 150),
        WallThicknessCategory.THICK_WALL: (25, 45, 70),
    },
    
    # Materiały o wyższej lepkości
    "PC": {
        WallThicknessCategory.THIN_WALL: (80, 120, 180),
        WallThicknessCategory.STANDARD: (40, 70, 100),
        WallThicknessCategory.THICK_WALL: (15, 30, 50),
    },
    "PMMA": {
        WallThicknessCategory.THIN_WALL: (60, 100, 150),
        WallThicknessCategory.STANDARD: (30, 60, 90),
        WallThicknessCategory.THICK_WALL: (10, 25, 45),
    },
    
    # Poliamidy
    "PA6": {
        WallThicknessCategory.THIN_WALL: (100, 140, 200),
        WallThicknessCategory.STANDARD: (50, 80, 120),
        WallThicknessCategory.THICK_WALL: (20, 40, 60),
    },
    "PA66": {
        WallThicknessCategory.THIN_WALL: (100, 140, 200),
        WallThicknessCategory.STANDARD: (50, 80, 120),
        WallThicknessCategory.THICK_WALL: (20, 40, 60),
    },
    "PA66_GF30": {
        WallThicknessCategory.THIN_WALL: (80, 120, 160),
        WallThicknessCategory.STANDARD: (40, 70, 100),
        WallThicknessCategory.THICK_WALL: (15, 35, 55),
    },
    
    # POM
    "POM": {
        WallThicknessCategory.THIN_WALL: (80, 120, 160),
        WallThicknessCategory.STANDARD: (40, 70, 100),
        WallThicknessCategory.THICK_WALL: (15, 35, 55),
    },

    # Elastomery
    "TPE": {
        WallThicknessCategory.THIN_WALL: (60, 100, 150),
        WallThicknessCategory.STANDARD: (30, 60, 100),
        WallThicknessCategory.THICK_WALL: (15, 30, 50),
    },
    "TPU": {
        WallThicknessCategory.THIN_WALL: (60, 100, 150),
        WallThicknessCategory.STANDARD: (30, 60, 100),
        WallThicknessCategory.THICK_WALL: (15, 30, 50),
    },
    "TPE_E": {
        WallThicknessCategory.THIN_WALL: (70, 110, 160),
        WallThicknessCategory.STANDARD: (35, 70, 110),
        WallThicknessCategory.THICK_WALL: (15, 35, 55),
    },

    # Wysokowydajne (MOLDWISE integration)
    "ASA": {
        WallThicknessCategory.THIN_WALL: (100, 150, 200),
        WallThicknessCategory.STANDARD: (50, 80, 120),
        WallThicknessCategory.THICK_WALL: (20, 40, 60),
    },
    "PC_HT": {
        WallThicknessCategory.THIN_WALL: (70, 100, 150),
        WallThicknessCategory.STANDARD: (35, 60, 90),
        WallThicknessCategory.THICK_WALL: (15, 25, 45),
    },
    "PC_PBT": {
        WallThicknessCategory.THIN_WALL: (80, 120, 170),
        WallThicknessCategory.STANDARD: (40, 70, 100),
        WallThicknessCategory.THICK_WALL: (15, 30, 50),
    },
    "PPE_PS": {
        WallThicknessCategory.THIN_WALL: (90, 130, 180),
        WallThicknessCategory.STANDARD: (45, 75, 110),
        WallThicknessCategory.THICK_WALL: (20, 35, 55),
    },
    "POM_CO": {
        WallThicknessCategory.THIN_WALL: (80, 120, 160),
        WallThicknessCategory.STANDARD: (40, 70, 100),
        WallThicknessCategory.THICK_WALL: (15, 35, 55),
    },
    "PEI": {
        WallThicknessCategory.THIN_WALL: (50, 80, 120),
        WallThicknessCategory.STANDARD: (25, 50, 80),
        WallThicknessCategory.THICK_WALL: (10, 20, 40),
    },
    "PES": {
        WallThicknessCategory.THIN_WALL: (50, 80, 120),
        WallThicknessCategory.STANDARD: (25, 50, 80),
        WallThicknessCategory.THICK_WALL: (10, 20, 40),
    },
    "SAN": {
        WallThicknessCategory.THIN_WALL: (120, 160, 220),
        WallThicknessCategory.STANDARD: (60, 100, 150),
        WallThicknessCategory.THICK_WALL: (25, 45, 70),
    },
    "PE_LD": {
        WallThicknessCategory.THIN_WALL: (160, 220, 300),
        WallThicknessCategory.STANDARD: (90, 140, 200),
        WallThicknessCategory.THICK_WALL: (35, 60, 90),
    },
    "PET": {
        WallThicknessCategory.THIN_WALL: (100, 140, 180),
        WallThicknessCategory.STANDARD: (50, 80, 120),
        WallThicknessCategory.THICK_WALL: (20, 40, 60),
    },
    "PBT": {
        WallThicknessCategory.THIN_WALL: (100, 140, 180),
        WallThicknessCategory.STANDARD: (50, 80, 120),
        WallThicknessCategory.THICK_WALL: (20, 40, 60),
    },
}


# =============================================================================
# HOLDING PRESSURE GUIDELINES
# =============================================================================

# Ciśnienie docisku jako % ciśnienia wtrysku
HOLDING_PRESSURE_PERCENT: Dict[str, Dict[WallThicknessCategory, Tuple[float, float]]] = {
    # Format: (min%, max%) of injection pressure
    
    # Amorficzne - niższy docisk (redukcja naprężeń)
    "ABS": {
        WallThicknessCategory.THIN_WALL: (35, 50),
        WallThicknessCategory.STANDARD: (40, 55),
        WallThicknessCategory.THICK_WALL: (45, 60),
    },
    "PC": {
        WallThicknessCategory.THIN_WALL: (30, 45),
        WallThicknessCategory.STANDARD: (35, 50),
        WallThicknessCategory.THICK_WALL: (40, 55),
    },
    "PMMA": {
        WallThicknessCategory.THIN_WALL: (30, 45),
        WallThicknessCategory.STANDARD: (35, 50),
        WallThicknessCategory.THICK_WALL: (40, 55),
    },
    
    # Częściowo krystaliczne - wyższy docisk (pełna krystalizacja)
    "PP": {
        WallThicknessCategory.THIN_WALL: (40, 55),
        WallThicknessCategory.STANDARD: (45, 60),
        WallThicknessCategory.THICK_WALL: (50, 70),
    },
    "PA6": {
        WallThicknessCategory.THIN_WALL: (45, 60),
        WallThicknessCategory.STANDARD: (50, 65),
        WallThicknessCategory.THICK_WALL: (55, 75),
    },
    "PA66": {
        WallThicknessCategory.THIN_WALL: (45, 60),
        WallThicknessCategory.STANDARD: (50, 65),
        WallThicknessCategory.THICK_WALL: (55, 75),
    },
    "POM": {
        WallThicknessCategory.THIN_WALL: (45, 60),
        WallThicknessCategory.STANDARD: (50, 65),
        WallThicknessCategory.THICK_WALL: (55, 70),
    },

    # Elastomery - niższy docisk
    "TPE": {
        WallThicknessCategory.THIN_WALL: (30, 45),
        WallThicknessCategory.STANDARD: (35, 50),
        WallThicknessCategory.THICK_WALL: (40, 55),
    },
    "TPU": {
        WallThicknessCategory.THIN_WALL: (30, 45),
        WallThicknessCategory.STANDARD: (35, 50),
        WallThicknessCategory.THICK_WALL: (40, 55),
    },
    "TPE_E": {
        WallThicknessCategory.THIN_WALL: (35, 50),
        WallThicknessCategory.STANDARD: (40, 55),
        WallThicknessCategory.THICK_WALL: (45, 60),
    },

    # Wysokowydajne (MOLDWISE integration)
    "ASA": {
        WallThicknessCategory.THIN_WALL: (35, 50),
        WallThicknessCategory.STANDARD: (40, 55),
        WallThicknessCategory.THICK_WALL: (45, 60),
    },
    "PC_HT": {
        WallThicknessCategory.THIN_WALL: (30, 45),
        WallThicknessCategory.STANDARD: (35, 50),
        WallThicknessCategory.THICK_WALL: (40, 55),
    },
    "PC_PBT": {
        WallThicknessCategory.THIN_WALL: (40, 55),
        WallThicknessCategory.STANDARD: (45, 60),
        WallThicknessCategory.THICK_WALL: (50, 65),
    },
    "PPE_PS": {
        WallThicknessCategory.THIN_WALL: (35, 50),
        WallThicknessCategory.STANDARD: (40, 55),
        WallThicknessCategory.THICK_WALL: (45, 60),
    },
    "POM_CO": {
        WallThicknessCategory.THIN_WALL: (45, 60),
        WallThicknessCategory.STANDARD: (50, 65),
        WallThicknessCategory.THICK_WALL: (55, 70),
    },
    "PEI": {
        WallThicknessCategory.THIN_WALL: (30, 45),
        WallThicknessCategory.STANDARD: (35, 50),
        WallThicknessCategory.THICK_WALL: (40, 55),
    },
    "PES": {
        WallThicknessCategory.THIN_WALL: (30, 45),
        WallThicknessCategory.STANDARD: (35, 50),
        WallThicknessCategory.THICK_WALL: (40, 55),
    },
    "SAN": {
        WallThicknessCategory.THIN_WALL: (35, 50),
        WallThicknessCategory.STANDARD: (40, 55),
        WallThicknessCategory.THICK_WALL: (45, 60),
    },
    "PE_LD": {
        WallThicknessCategory.THIN_WALL: (35, 50),
        WallThicknessCategory.STANDARD: (40, 55),
        WallThicknessCategory.THICK_WALL: (45, 60),
    },
    "PET": {
        WallThicknessCategory.THIN_WALL: (45, 60),
        WallThicknessCategory.STANDARD: (50, 65),
        WallThicknessCategory.THICK_WALL: (55, 70),
    },
    "PBT": {
        WallThicknessCategory.THIN_WALL: (45, 60),
        WallThicknessCategory.STANDARD: (50, 65),
        WallThicknessCategory.THICK_WALL: (55, 70),
    },
}


# =============================================================================
# MATERIAL TEMPERATURE DATABASE
# =============================================================================

MATERIAL_TEMPERATURES: Dict[str, Dict[str, Any]] = {
    "ABS": {
        "melt_temp_range": (220, 260),
        "melt_temp_optimal": 240,
        "mold_temp_range": (40, 80),
        "mold_temp_standard": 60,
        "mold_temp_high_gloss": 80,
        "barrel_profile": [200, 220, 235, 240],  # Zone 1-4
        "nozzle_temp": 235,
    },
    "PC": {
        "melt_temp_range": (280, 320),
        "melt_temp_optimal": 300,
        "mold_temp_range": (80, 120),
        "mold_temp_standard": 90,
        "mold_temp_high_gloss": 120,
        "barrel_profile": [260, 280, 295, 300],
        "nozzle_temp": 295,
    },
    "PC_ABS": {
        "melt_temp_range": (250, 280),
        "melt_temp_optimal": 265,
        "mold_temp_range": (60, 90),
        "mold_temp_standard": 75,
        "mold_temp_high_gloss": 90,
        "barrel_profile": [230, 250, 260, 265],
        "nozzle_temp": 260,
    },
    "PP": {
        "melt_temp_range": (200, 280),
        "melt_temp_optimal": 230,
        "mold_temp_range": (20, 60),
        "mold_temp_standard": 40,
        "mold_temp_high_gloss": 60,
        "barrel_profile": [190, 210, 225, 230],
        "nozzle_temp": 225,
    },
    "PE_HD": {
        "melt_temp_range": (200, 280),
        "melt_temp_optimal": 230,
        "mold_temp_range": (20, 60),
        "mold_temp_standard": 40,
        "mold_temp_high_gloss": 55,
        "barrel_profile": [180, 200, 220, 230],
        "nozzle_temp": 220,
    },
    "PA6": {
        "melt_temp_range": (230, 280),
        "melt_temp_optimal": 255,
        "mold_temp_range": (40, 90),
        "mold_temp_standard": 70,
        "mold_temp_high_gloss": 90,
        "barrel_profile": [220, 240, 250, 255],
        "nozzle_temp": 250,
    },
    "PA66": {
        "melt_temp_range": (270, 300),
        "melt_temp_optimal": 285,
        "mold_temp_range": (60, 100),
        "mold_temp_standard": 80,
        "mold_temp_high_gloss": 100,
        "barrel_profile": [260, 275, 280, 285],
        "nozzle_temp": 280,
    },
    "PA66_GF30": {
        "melt_temp_range": (280, 310),
        "melt_temp_optimal": 295,
        "mold_temp_range": (80, 120),
        "mold_temp_standard": 100,
        "mold_temp_high_gloss": 120,
        "barrel_profile": [270, 285, 290, 295],
        "nozzle_temp": 290,
    },
    "POM": {
        "melt_temp_range": (190, 210),
        "melt_temp_optimal": 200,
        "mold_temp_range": (60, 120),
        "mold_temp_standard": 90,
        "mold_temp_high_gloss": 110,
        "barrel_profile": [175, 185, 195, 200],
        "nozzle_temp": 195,
    },
    "PMMA": {
        "melt_temp_range": (220, 260),
        "melt_temp_optimal": 240,
        "mold_temp_range": (40, 80),
        "mold_temp_standard": 60,
        "mold_temp_high_gloss": 80,
        "barrel_profile": [200, 220, 235, 240],
        "nozzle_temp": 235,
    },
    "PBT": {
        "melt_temp_range": (240, 270),
        "melt_temp_optimal": 255,
        "mold_temp_range": (40, 80),
        "mold_temp_standard": 60,
        "mold_temp_high_gloss": 80,
        "barrel_profile": [230, 245, 250, 255],
        "nozzle_temp": 250,
    },
    "PS": {
        "melt_temp_range": (180, 260),
        "melt_temp_optimal": 220,
        "mold_temp_range": (20, 60),
        "mold_temp_standard": 40,
        "mold_temp_high_gloss": 60,
        "barrel_profile": [180, 200, 215, 220],
        "nozzle_temp": 215,
    },

    # Elastomery
    "TPE": {
        "melt_temp_range": (180, 240),
        "melt_temp_optimal": 210,
        "mold_temp_range": (20, 50),
        "mold_temp_standard": 35,
        "mold_temp_high_gloss": 50,
        "barrel_profile": [170, 190, 205, 210],
        "nozzle_temp": 205,
    },
    "TPU": {
        "melt_temp_range": (190, 230),
        "melt_temp_optimal": 210,
        "mold_temp_range": (20, 60),
        "mold_temp_standard": 40,
        "mold_temp_high_gloss": 55,
        "barrel_profile": [180, 195, 205, 210],
        "nozzle_temp": 205,
    },
    "TPE_E": {
        "melt_temp_range": (200, 250),
        "melt_temp_optimal": 225,
        "mold_temp_range": (30, 60),
        "mold_temp_standard": 45,
        "mold_temp_high_gloss": 60,
        "barrel_profile": [190, 210, 220, 225],
        "nozzle_temp": 220,
    },

    # Wysokowydajne (MOLDWISE integration)
    "ASA": {
        "melt_temp_range": (230, 270),
        "melt_temp_optimal": 250,
        "mold_temp_range": (50, 90),
        "mold_temp_standard": 70,
        "mold_temp_high_gloss": 90,
        "barrel_profile": [210, 235, 245, 250],
        "nozzle_temp": 245,
    },
    "SAN": {
        "melt_temp_range": (200, 260),
        "melt_temp_optimal": 230,
        "mold_temp_range": (30, 70),
        "mold_temp_standard": 50,
        "mold_temp_high_gloss": 70,
        "barrel_profile": [190, 210, 225, 230],
        "nozzle_temp": 225,
    },
    "PE_LD": {
        "melt_temp_range": (160, 240),
        "melt_temp_optimal": 200,
        "mold_temp_range": (15, 50),
        "mold_temp_standard": 30,
        "mold_temp_high_gloss": 45,
        "barrel_profile": [150, 175, 190, 200],
        "nozzle_temp": 195,
    },
    "PET": {
        "melt_temp_range": (260, 290),
        "melt_temp_optimal": 275,
        "mold_temp_range": (20, 100),
        "mold_temp_standard": 30,
        "mold_temp_high_gloss": 90,
        "barrel_profile": [250, 265, 270, 275],
        "nozzle_temp": 270,
    },
    "PC_HT": {
        "melt_temp_range": (300, 350),
        "melt_temp_optimal": 325,
        "mold_temp_range": (100, 140),
        "mold_temp_standard": 120,
        "mold_temp_high_gloss": 140,
        "barrel_profile": [280, 305, 320, 325],
        "nozzle_temp": 320,
    },
    "PC_PBT": {
        "melt_temp_range": (250, 280),
        "melt_temp_optimal": 265,
        "mold_temp_range": (60, 100),
        "mold_temp_standard": 80,
        "mold_temp_high_gloss": 100,
        "barrel_profile": [235, 255, 260, 265],
        "nozzle_temp": 260,
    },
    "PPE_PS": {
        "melt_temp_range": (260, 320),
        "melt_temp_optimal": 290,
        "mold_temp_range": (60, 110),
        "mold_temp_standard": 85,
        "mold_temp_high_gloss": 100,
        "barrel_profile": [250, 275, 285, 290],
        "nozzle_temp": 285,
    },
    "POM_CO": {
        "melt_temp_range": (190, 220),
        "melt_temp_optimal": 205,
        "mold_temp_range": (60, 110),
        "mold_temp_standard": 85,
        "mold_temp_high_gloss": 105,
        "barrel_profile": [175, 190, 200, 205],
        "nozzle_temp": 200,
    },
    "PEI": {
        "melt_temp_range": (340, 400),
        "melt_temp_optimal": 370,
        "mold_temp_range": (100, 175),
        "mold_temp_standard": 140,
        "mold_temp_high_gloss": 170,
        "barrel_profile": [330, 355, 365, 370],
        "nozzle_temp": 365,
    },
    "PES": {
        "melt_temp_range": (330, 380),
        "melt_temp_optimal": 355,
        "mold_temp_range": (120, 180),
        "mold_temp_standard": 150,
        "mold_temp_high_gloss": 175,
        "barrel_profile": [320, 340, 350, 355],
        "nozzle_temp": 350,
    },
    "PA6_GF30": {
        "melt_temp_range": (240, 290),
        "melt_temp_optimal": 265,
        "mold_temp_range": (60, 100),
        "mold_temp_standard": 80,
        "mold_temp_high_gloss": 95,
        "barrel_profile": [230, 250, 260, 265],
        "nozzle_temp": 260,
    },
}


# =============================================================================
# CALCULATION FUNCTIONS
# =============================================================================

def classify_wall_thickness(
    material_id: str,
    wall_thickness_mm: float
) -> WallThicknessCategory:
    """
    Klasyfikuje grubość ścianki dla danego materiału.
    
    Args:
        material_id: Identyfikator materiału
        wall_thickness_mm: Grubość ścianki [mm]
    
    Returns:
        Kategoria grubości ścianki
    """
    # Pobierz granice dla materiału lub użyj domyślnych
    if material_id in WALL_THICKNESS_RANGES:
        thin_limit = WALL_THICKNESS_RANGES[material_id].thin_wall_limit_mm
    else:
        thin_limit = 1.5  # Domyślna granica thin-wall
    
    if wall_thickness_mm < thin_limit:
        return WallThicknessCategory.THIN_WALL
    elif wall_thickness_mm <= 3.0:
        return WallThicknessCategory.STANDARD
    else:
        return WallThicknessCategory.THICK_WALL


def calculate_cooling_time(
    material_id: str,
    wall_thickness_mm: float,
    melt_temp_c: float,
    mold_temp_c: float
) -> float:
    """
    Oblicza teoretyczny czas chłodzenia.
    
    Formuła: t = (s² / π²α) × ln(4/π × (Tm - Tw)/(Te - Tw))
    
    gdzie:
    - s = grubość ścianki [mm]
    - α = dyfuzyjność termiczna [mm²/s]
    - Tm = temperatura stopu [°C]
    - Tw = temperatura formy [°C]
    - Te = temperatura wypychania [°C]
    
    Args:
        material_id: Identyfikator materiału
        wall_thickness_mm: Grubość ścianki [mm]
        melt_temp_c: Temperatura stopu [°C]
        mold_temp_c: Temperatura formy [°C]
    
    Returns:
        Czas chłodzenia [s]
    """
    # Pobierz współczynniki materiału
    if material_id in COOLING_TIME_FACTORS:
        factors = COOLING_TIME_FACTORS[material_id]
    else:
        # Domyślne wartości
        factors = CoolingTimeFactors(1.0, 0.08, 90)
    
    alpha = factors.thermal_diffusivity  # mm²/s
    ejection_temp = factors.ejection_temp_c
    material_factor = factors.material_factor
    
    # Zabezpieczenie przed dzieleniem przez zero
    temp_diff_denom = ejection_temp - mold_temp_c
    if temp_diff_denom <= 0:
        temp_diff_denom = 10  # Minimalna różnica
    
    temp_ratio = (4 / math.pi) * (melt_temp_c - mold_temp_c) / temp_diff_denom
    
    if temp_ratio <= 0:
        temp_ratio = 1.1  # Zabezpieczenie
    
    # Podstawowa formuła
    cooling_time = (wall_thickness_mm ** 2 / (math.pi ** 2 * alpha)) * math.log(temp_ratio)
    
    # Zastosuj współczynnik materiału
    cooling_time *= material_factor
    
    # Dodaj 20% marginesu bezpieczeństwa
    cooling_time *= 1.2
    
    return max(cooling_time, 2.0)  # Minimum 2 sekundy


def calculate_holding_time(
    wall_thickness_mm: float,
    material_id: str
) -> float:
    """
    Oblicza zalecany czas docisku (do zamrożenia wlewu).
    
    Reguła praktyczna: holding_time ≈ 1.5-2.5 × wall_thickness
    
    Args:
        wall_thickness_mm: Grubość ścianki [mm]
        material_id: Identyfikator materiału
    
    Returns:
        Czas docisku [s]
    """
    # Współczynnik zależny od materiału
    multipliers = {
        "PP": 1.5,
        "PE_HD": 1.5,
        "ABS": 2.0,
        "PC": 2.5,
        "PA6": 2.0,
        "PA66": 2.0,
        "POM": 2.0,
        "PMMA": 2.2,
    }
    
    multiplier = multipliers.get(material_id, 2.0)
    
    holding_time = wall_thickness_mm * multiplier
    
    return max(holding_time, 1.0)  # Minimum 1 sekunda


def calculate_injection_time(
    wall_thickness_mm: float,
    flow_length_mm: float,
    injection_speed_mm_s: float
) -> float:
    """
    Szacuje czas wtrysku.
    
    Args:
        wall_thickness_mm: Grubość ścianki [mm]
        flow_length_mm: Długość drogi płynięcia [mm]
        injection_speed_mm_s: Prędkość wtrysku [mm/s]
    
    Returns:
        Czas wtrysku [s]
    """
    if injection_speed_mm_s <= 0:
        injection_speed_mm_s = 50  # Domyślna prędkość
    
    # Podstawowe oszacowanie na podstawie drogi przepływu
    base_time = flow_length_mm / injection_speed_mm_s
    
    # Korekta dla grubości ścianki (cieńsze = większy opór)
    thickness_factor = max(0.5, 2.0 / wall_thickness_mm)
    
    injection_time = base_time * thickness_factor
    
    return max(injection_time, 0.3)  # Minimum 0.3 sekundy


def get_startup_parameters(
    material_id: str,
    wall_thickness_mm: float,
    flow_length_mm: float = 100.0,
    surface_requirement: SurfaceRequirement = SurfaceRequirement.STANDARD,
    part_complexity: PartComplexity = PartComplexity.MODERATE
) -> StartupParameters:
    """
    Generuje kompletne parametry startowe procesu.
    
    Args:
        material_id: Identyfikator materiału (np. "PA66_GF30")
        wall_thickness_mm: Nominalna grubość ścianki [mm]
        flow_length_mm: Przybliżona długość drogi płynięcia [mm]
        surface_requirement: Wymagania powierzchniowe
        part_complexity: Złożoność geometrii
    
    Returns:
        StartupParameters z kompletnymi ustawieniami
    """
    # Klasyfikacja grubości
    wall_category = classify_wall_thickness(material_id, wall_thickness_mm)
    
    # Pobierz dane materiału (z domyślnymi jeśli brak)
    mat_temps = MATERIAL_TEMPERATURES.get(material_id, MATERIAL_TEMPERATURES.get("ABS"))
    
    # --- TEMPERATURY ---
    
    # Temperatura stopu
    melt_temp_range = mat_temps["melt_temp_range"]
    melt_temp = mat_temps["melt_temp_optimal"]
    
    # Dostosuj temperaturę stopu dla thin-wall (wyższa dla lepszego płynięcia)
    if wall_category == WallThicknessCategory.THIN_WALL:
        melt_temp = min(melt_temp + 10, melt_temp_range[1])
    elif wall_category == WallThicknessCategory.THICK_WALL:
        melt_temp = max(melt_temp - 5, melt_temp_range[0])
    
    # Temperatura formy
    mold_temp_range = mat_temps["mold_temp_range"]
    if surface_requirement == SurfaceRequirement.HIGH_GLOSS:
        mold_temp = mat_temps["mold_temp_high_gloss"]
    else:
        mold_temp = mat_temps["mold_temp_standard"]
    
    # Profile cylindra
    barrel_profile = mat_temps["barrel_profile"]
    nozzle_temp = mat_temps["nozzle_temp"]
    
    # --- PRĘDKOŚCI ---
    
    # Prędkość wtrysku
    speed_data = INJECTION_SPEED_GUIDELINES.get(
        material_id,
        INJECTION_SPEED_GUIDELINES.get("ABS")
    )
    
    if wall_category in speed_data:
        speed_min, speed_typ, speed_max = speed_data[wall_category]
    else:
        speed_min, speed_typ, speed_max = (50, 80, 120)
    
    injection_speed = speed_typ
    
    # Profil prędkości
    if wall_category == WallThicknessCategory.THIN_WALL:
        speed_profile = "constant"  # Stała wysoka prędkość
    elif wall_category == WallThicknessCategory.THICK_WALL:
        speed_profile = "slow-fast-slow"  # Wolno na początku i końcu
    else:
        speed_profile = "slow-fast"  # Wolno przy wlewie, szybko dalej
    
    # Obroty ślimaka
    screw_rpm = 80
    if wall_category == WallThicknessCategory.THIN_WALL:
        screw_rpm = 100
    elif wall_category == WallThicknessCategory.THICK_WALL:
        screw_rpm = 60
    
    # --- CIŚNIENIA ---
    
    # Ciśnienie wtrysku (bazowe)
    injection_pressure = 800  # bar
    injection_pressure_max = 1200
    
    if material_id.startswith("PC"):
        injection_pressure = 1000
        injection_pressure_max = 1500
    elif material_id.startswith("PA"):
        injection_pressure = 900
        injection_pressure_max = 1400
    
    # Dostosuj dla thin-wall (wyższe ciśnienia)
    if wall_category == WallThicknessCategory.THIN_WALL:
        injection_pressure *= 1.2
        injection_pressure_max *= 1.2
    
    # Ciśnienie docisku
    holding_data = HOLDING_PRESSURE_PERCENT.get(
        material_id,
        HOLDING_PRESSURE_PERCENT.get("ABS")
    )
    
    if wall_category in holding_data:
        hold_min, hold_max = holding_data[wall_category]
    else:
        hold_min, hold_max = (40, 60)
    
    holding_pressure_percent = (hold_min + hold_max) / 2
    holding_pressure = injection_pressure * holding_pressure_percent / 100
    
    # Przeciwciśnienie
    back_pressure = 50  # bar - standardowe
    if "GF" in material_id:
        back_pressure = 30  # Niższe dla włókna szklanego
    
    # --- CZASY ---
    
    # Czas chłodzenia
    cooling_time = calculate_cooling_time(
        material_id, wall_thickness_mm, melt_temp, mold_temp
    )
    
    # Czas docisku
    holding_time = calculate_holding_time(wall_thickness_mm, material_id)
    
    # Czas wtrysku
    injection_time = calculate_injection_time(
        wall_thickness_mm, flow_length_mm, injection_speed
    )
    
    # Czas cyklu (przybliżony)
    cycle_time = injection_time + holding_time + cooling_time + 5.0  # +5s na otwarcie/zamknięcie
    
    # --- V/P SWITCHOVER ---
    
    # Punkt przełączenia
    if wall_category == WallThicknessCategory.THIN_WALL:
        vp_switchover = 98  # Prawie pełne dla thin-wall
    else:
        vp_switchover = 95  # Standardowe 95%
    
    # Poduszka
    cushion = 5.0  # mm - standardowa
    cushion_range = (2.0, 8.0)
    
    # --- NOTATKI I OSTRZEŻENIA ---
    
    notes = []
    warnings = []
    
    # Specyficzne dla materiału
    if material_id.startswith("PA"):
        warnings.append("SUSZENIE OBOWIĄZKOWE! Sprawdź wilgotność przed startem.")
        notes.append(f"Suszenie: 80°C / 4h / max 0.2% wilgotności")
    
    if material_id.startswith("PC"):
        warnings.append("Materiał wrażliwy na wilgoć - sprawdź suszenie")
        notes.append("Suszenie: 120°C / 4h / max 0.02% wilgotności")
    
    if "GF" in material_id:
        notes.append("Włókno szklane: uwaga na zużycie ślimaka i cylindra")
        notes.append("Słabe linie łączenia (40-60% wytrzymałości)")
    
    # Specyficzne dla grubości
    if wall_category == WallThicknessCategory.THIN_WALL:
        notes.append("Thin-wall: wysoka prędkość wtrysku krytyczna")
        notes.append("Monitoruj ciśnienie gniazda - ryzyko short shot")
    
    if wall_category == WallThicknessCategory.THICK_WALL:
        warnings.append("Grube ścianki: ryzyko zapadnięć i pustych miejsc")
        notes.append("Rozważ profil wolno-szybko-wolno")
        notes.append("Dłuższy docisk dla kompensacji skurczu")
    
    return StartupParameters(
        material_id=material_id,
        wall_thickness_mm=wall_thickness_mm,
        wall_category=wall_category,
        
        melt_temp_c=melt_temp,
        melt_temp_range=melt_temp_range,
        mold_temp_c=mold_temp,
        mold_temp_range=mold_temp_range,
        
        barrel_zone_1_c=barrel_profile[0],
        barrel_zone_2_c=barrel_profile[1],
        barrel_zone_3_c=barrel_profile[2],
        barrel_zone_4_c=barrel_profile[3],
        nozzle_temp_c=nozzle_temp,
        
        injection_speed_mm_s=injection_speed,
        injection_speed_range=(speed_min, speed_max),
        injection_speed_profile=speed_profile,
        screw_rpm=screw_rpm,
        screw_rpm_range=(40, 120),
        
        injection_pressure_bar=injection_pressure,
        injection_pressure_max_bar=injection_pressure_max,
        holding_pressure_bar=holding_pressure,
        holding_pressure_percent=holding_pressure_percent,
        back_pressure_bar=back_pressure,
        
        injection_time_s=round(injection_time, 1),
        holding_time_s=round(holding_time, 1),
        cooling_time_s=round(cooling_time, 1),
        cycle_time_s=round(cycle_time, 1),
        
        vp_switchover_percent=vp_switchover,
        cushion_mm=cushion,
        cushion_range=cushion_range,
        
        notes=notes,
        warnings=warnings,
    )


def get_wall_thickness_recommendations(material_id: str) -> Dict[str, Any]:
    """
    Pobiera zalecenia dotyczące grubości ścianki dla materiału.
    
    Args:
        material_id: Identyfikator materiału
    
    Returns:
        Słownik z zaleceniami
    """
    if material_id in WALL_THICKNESS_RANGES:
        wt = WALL_THICKNESS_RANGES[material_id]
        return {
            "material_id": material_id,
            "min_wall_mm": wt.min_mm,
            "recommended_wall_mm": wt.recommended_mm,
            "max_wall_mm": wt.max_mm,
            "thin_wall_limit_mm": wt.thin_wall_limit_mm,
            "notes": wt.notes,
            "categories": {
                "thin_wall": f"< {wt.thin_wall_limit_mm} mm",
                "standard": f"{wt.thin_wall_limit_mm} - 3.0 mm",
                "thick_wall": "> 3.0 mm",
            }
        }
    else:
        # Domyślne wartości
        return {
            "material_id": material_id,
            "min_wall_mm": 1.0,
            "recommended_wall_mm": 2.0,
            "max_wall_mm": 4.0,
            "thin_wall_limit_mm": 1.5,
            "notes": "Brak specyficznych danych - użyto wartości domyślnych",
            "categories": {
                "thin_wall": "< 1.5 mm",
                "standard": "1.5 - 3.0 mm",
                "thick_wall": "> 3.0 mm",
            }
        }


# =============================================================================
# EXPORT FUNCTIONS
# =============================================================================

def export_startup_parameters_to_dict(params: StartupParameters) -> Dict[str, Any]:
    """Eksportuje parametry do słownika (JSON-serializable)."""
    return {
        "identification": {
            "material_id": params.material_id,
            "wall_thickness_mm": params.wall_thickness_mm,
            "wall_category": params.wall_category.value,
        },
        "temperatures": {
            "melt_temp_c": params.melt_temp_c,
            "melt_temp_range_c": list(params.melt_temp_range),
            "mold_temp_c": params.mold_temp_c,
            "mold_temp_range_c": list(params.mold_temp_range),
            "barrel_zones_c": [
                params.barrel_zone_1_c,
                params.barrel_zone_2_c,
                params.barrel_zone_3_c,
                params.barrel_zone_4_c,
            ],
            "nozzle_temp_c": params.nozzle_temp_c,
        },
        "injection": {
            "speed_mm_s": params.injection_speed_mm_s,
            "speed_range_mm_s": list(params.injection_speed_range),
            "speed_profile": params.injection_speed_profile,
            "pressure_bar": params.injection_pressure_bar,
            "pressure_max_bar": params.injection_pressure_max_bar,
        },
        "holding": {
            "pressure_bar": params.holding_pressure_bar,
            "pressure_percent": params.holding_pressure_percent,
            "time_s": params.holding_time_s,
        },
        "screw": {
            "rpm": params.screw_rpm,
            "rpm_range": list(params.screw_rpm_range),
            "back_pressure_bar": params.back_pressure_bar,
        },
        "timing": {
            "injection_time_s": params.injection_time_s,
            "holding_time_s": params.holding_time_s,
            "cooling_time_s": params.cooling_time_s,
            "cycle_time_s": params.cycle_time_s,
        },
        "vp_switchover": {
            "percent": params.vp_switchover_percent,
            "cushion_mm": params.cushion_mm,
            "cushion_range_mm": list(params.cushion_range),
        },
        "notes": params.notes,
        "warnings": params.warnings,
    }


# =============================================================================
# MAIN (TEST)
# =============================================================================

if __name__ == "__main__":
    # Test generowania parametrów
    test_cases = [
        ("PA66_GF30", 2.5),
        ("ABS", 1.2),
        ("PP", 0.8),
        ("PC", 3.5),
    ]
    
    for material, thickness in test_cases:
        logger.info(f"\n{'='*60}")
        logger.info(f"Material: {material}, Wall: {thickness}mm")
        logger.info('='*60)
        
        params = get_startup_parameters(material, thickness)
        
        logger.info(f"Category: {params.wall_category.value}")
        logger.info(f"\nTemperatures:")
        logger.info(f"  Melt: {params.melt_temp_c}°C ({params.melt_temp_range[0]}-{params.melt_temp_range[1]}°C)")
        logger.info(f"  Mold: {params.mold_temp_c}°C ({params.mold_temp_range[0]}-{params.mold_temp_range[1]}°C)")
        logger.info(f"  Barrel: {params.barrel_zone_1_c}/{params.barrel_zone_2_c}/{params.barrel_zone_3_c}/{params.barrel_zone_4_c}°C")
        
        logger.info(f"\nInjection:")
        logger.info(f"  Speed: {params.injection_speed_mm_s} mm/s (profile: {params.injection_speed_profile})")
        logger.info(f"  Pressure: {params.injection_pressure_bar} bar (max: {params.injection_pressure_max_bar})")
        
        logger.info(f"\nHolding:")
        logger.info(f"  Pressure: {params.holding_pressure_bar} bar ({params.holding_pressure_percent}%)")
        logger.info(f"  Time: {params.holding_time_s}s")
        
        logger.info(f"\nTiming:")
        logger.info(f"  Cooling: {params.cooling_time_s}s")
        logger.info(f"  Cycle: {params.cycle_time_s}s")
        
        if params.warnings:
            logger.info(f"\n⚠️ WARNINGS:")
            for w in params.warnings:
                logger.info(f"  - {w}")
