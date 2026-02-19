"""
Integrated Material Database for Injection Molding
===================================================

Zintegrowana baza danych materiałów łącząca:
- Właściwości termiczne (do obliczeń chłodzenia)
- Parametry przetwórstwa (temperatury, ciśnienia, suszenie)
- Właściwości mechaniczne
- Informacje aplikacyjne

Źródła danych:
- Kazmer, D. - "Injection Mold Design Engineering"
- Menges/Mohren - "How to Make Injection Molds"
- Professional Plastics Technical Data
- Materiały producentów tworzyw
- thermoplastics_enhanced.json (dane użytkownika)

Autor: Mold Engineering Knowledge Base
Wersja: 2.0.0
Data: 2024
"""

from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from enum import Enum
from functools import lru_cache
import math
import logging

logger = logging.getLogger(__name__)


# =============================================================================
# ENUMERACJE I KLASY POMOCNICZE
# =============================================================================

class MaterialCategory(Enum):
    """Kategorie materiałów"""
    COMMODITY = "commodity"
    ENGINEERING = "engineering"
    HIGH_PERFORMANCE = "high_performance"
    ELASTOMER = "elastomer"
    BIO_PLASTIC = "bio_plastic"
    FLUOROPOLYMER = "fluoropolymer"


class Morphology(Enum):
    """Morfologia polimeru"""
    AMORPHOUS = "amorphous"
    SEMI_CRYSTALLINE = "semi_crystalline"
    CRYSTALLINE = "crystalline"


@dataclass
class ThermalProperties:
    """Właściwości termiczne materiału"""
    thermal_conductivity: float      # k [W/m·K]
    specific_heat: float             # Cp [J/kg·K]
    density: float                   # rho [kg/m³]
    thermal_diffusivity: float       # alpha [m²/s]
    
    def validate(self) -> bool:
        """Weryfikacja spójności danych termicznych"""
        calculated_alpha = self.thermal_conductivity / (self.density * self.specific_heat)
        relative_error = abs(calculated_alpha - self.thermal_diffusivity) / self.thermal_diffusivity
        return relative_error < 0.15  # 15% tolerancja


@dataclass
class ProcessingTemperatures:
    """Temperatury przetwórstwa"""
    melt_temp_min: float
    melt_temp_max: float
    mold_temp_min: float
    mold_temp_max: float
    ejection_temp: float
    
    @property
    def melt_temp_typical(self) -> float:
        return (self.melt_temp_min + self.melt_temp_max) / 2
    
    @property
    def mold_temp_typical(self) -> float:
        return (self.mold_temp_min + self.mold_temp_max) / 2


@dataclass
class DryingParameters:
    """Parametry suszenia"""
    temperature: float      # °C
    time: float            # godziny
    max_moisture: float    # % dopuszczalna wilgotność
    required: bool = True  # czy suszenie wymagane


@dataclass
class InjectionParameters:
    """Parametry wtrysku"""
    pressure_min: float        # bar
    pressure_max: float        # bar
    back_pressure_min: float   # bar
    back_pressure_max: float   # bar
    
    @property
    def pressure_typical(self) -> float:
        return (self.pressure_min + self.pressure_max) / 2


# =============================================================================
# GŁÓWNA BAZA DANYCH MATERIAŁÓW
# =============================================================================

MATERIAL_DATABASE: Dict[str, Dict[str, Any]] = {
    
    # =========================================================================
    # POLIOLEFINY (Polyolefins) - Commodity Plastics
    # =========================================================================
    
    "PP": {
        "name_pl": "Polipropylen",
        "name_en": "Polypropylene",
        "category": MaterialCategory.COMMODITY,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.15,
            "Cp": 1800,
            "rho": 905,
            "alpha": 9.2e-8,
        },
        "processing": {
            "melt_temp": {"min": 220, "max": 260, "typical": 240},
            "mold_temp": {"min": 20, "max": 60, "typical": 40},
            "ejection_temp": 90,
            "injection_pressure": {"min": 800, "max": 1400, "typical": 1100},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 80, "time": 2, "moisture": 0.1, "required": False},
        },
        "mechanical": {
            "tensile_strength": 35,
            "tensile_modulus": 1500,
            "flexural_modulus": 1500,
            "impact_strength": 5,
            "elongation": 150,
            "hardness": "Shore D 70",
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 60,
            "melting_point": 165,
            "glass_transition": -10,
            "vicat_softening": 90,
            "coefficient_thermal_expansion": 100,
        },
        "other": {
            "shrinkage": {"min": 1.0, "max": 2.0, "typical": 1.5},
            "water_absorption": 0.02,
            "density": 0.905,
        },
        "applications": [
            "Opakowania",
            "Części samochodowe",
            "AGD",
            "Meble ogrodowe",
            "Pojemniki spożywcze",
        ],
        "advantages": [
            "Niska gęstość",
            "Odporność chemiczna",
            "Dobra wytrzymałość zmęczeniowa",
            "Niski koszt",
        ],
        "disadvantages": [
            "Wrażliwość na UV",
            "Wysoki skurcz",
            "Kruchy w niskich temperaturach",
        ],
        "trade_names": ["Moplen", "Hostalen PP", "Sabic PP", "Borealis", "Braskem"],
    },
    
    "PP_COPOLYMER": {
        "name_pl": "Polipropylen kopolimer",
        "name_en": "PP Copolymer",
        "category": MaterialCategory.COMMODITY,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.14,
            "Cp": 1900,
            "rho": 900,
            "alpha": 8.2e-8,
        },
        "processing": {
            "melt_temp": {"min": 200, "max": 250, "typical": 225},
            "mold_temp": {"min": 20, "max": 50, "typical": 35},
            "ejection_temp": 85,
            "injection_pressure": {"min": 700, "max": 1300, "typical": 1000},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 80, "time": 2, "moisture": 0.1, "required": False},
        },
        "mechanical": {
            "tensile_strength": 28,
            "flexural_modulus": 1200,
            "impact_strength": 12,
            "elongation": 400,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 50,
            "melting_point": 150,
            "glass_transition": -20,
        },
        "other": {
            "shrinkage": {"min": 1.5, "max": 2.2, "typical": 1.8},
            "water_absorption": 0.02,
        },
        "applications": ["Pojemniki spożywcze", "Opakowania elastyczne", "Wieczka"],
        "trade_names": ["Moplen", "Hostalen"],
    },
    
    "PP_GF20": {
        "name_pl": "PP + 20% włókno szklane",
        "name_en": "PP GF20",
        "category": MaterialCategory.COMMODITY,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.20,
            "Cp": 1500,
            "rho": 1040,
            "alpha": 1.3e-7,
        },
        "processing": {
            "melt_temp": {"min": 230, "max": 270, "typical": 250},
            "mold_temp": {"min": 30, "max": 70, "typical": 50},
            "ejection_temp": 100,
            "injection_pressure": {"min": 900, "max": 1500, "typical": 1200},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 80, "time": 2, "moisture": 0.1, "required": False},
        },
        "mechanical": {
            "tensile_strength": 70,
            "flexural_modulus": 4500,
            "impact_strength": 8,
            "elongation": 4,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 140,
            "melting_point": 165,
        },
        "other": {
            "shrinkage": {"min": 0.3, "max": 0.7, "typical": 0.5},
            "water_absorption": 0.03,
        },
        "applications": ["Części konstrukcyjne", "Automotive", "AGD"],
        "trade_names": ["Hostacom", "Celstran"],
    },
    
    "PP_GF30": {
        "name_pl": "PP + 30% włókno szklane",
        "name_en": "PP GF30",
        "category": MaterialCategory.COMMODITY,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.24,
            "Cp": 1400,
            "rho": 1120,
            "alpha": 1.5e-7,
        },
        "processing": {
            "melt_temp": {"min": 240, "max": 280, "typical": 260},
            "mold_temp": {"min": 30, "max": 80, "typical": 55},
            "ejection_temp": 110,
            "injection_pressure": {"min": 1000, "max": 1600, "typical": 1300},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 80, "time": 2, "moisture": 0.1, "required": False},
        },
        "mechanical": {
            "tensile_strength": 85,
            "flexural_modulus": 6000,
            "impact_strength": 10,
            "elongation": 3,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 150,
            "melting_point": 165,
        },
        "other": {
            "shrinkage": {"min": 0.2, "max": 0.6, "typical": 0.4},
            "water_absorption": 0.03,
        },
        "applications": ["Części strukturalne", "Under-hood automotive"],
        "trade_names": ["Hostacom", "Celstran", "Stamax"],
    },
    
    "PP_TALC20": {
        "name_pl": "PP + 20% talk",
        "name_en": "PP Talc 20%",
        "category": MaterialCategory.COMMODITY,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.25,
            "Cp": 1600,
            "rho": 1050,
            "alpha": 1.5e-7,
        },
        "processing": {
            "melt_temp": {"min": 220, "max": 260, "typical": 240},
            "mold_temp": {"min": 25, "max": 60, "typical": 42},
            "ejection_temp": 95,
            "injection_pressure": {"min": 800, "max": 1400, "typical": 1100},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 80, "time": 2, "moisture": 0.1, "required": False},
        },
        "mechanical": {
            "tensile_strength": 32,
            "flexural_modulus": 2800,
            "impact_strength": 4,
            "elongation": 15,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 90,
            "melting_point": 165,
        },
        "other": {
            "shrinkage": {"min": 0.6, "max": 1.0, "typical": 0.8},
            "water_absorption": 0.02,
        },
        "applications": ["Wnętrza samochodowe", "AGD", "Opakowania"],
        "trade_names": ["Hostacom", "Moplen"],
    },
    
    "PP_TALC40": {
        "name_pl": "PP + 40% talk",
        "name_en": "PP Talc 40%",
        "category": MaterialCategory.COMMODITY,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.35,
            "Cp": 1400,
            "rho": 1200,
            "alpha": 2.1e-7,
        },
        "processing": {
            "melt_temp": {"min": 220, "max": 260, "typical": 240},
            "mold_temp": {"min": 30, "max": 70, "typical": 50},
            "ejection_temp": 100,
            "injection_pressure": {"min": 900, "max": 1500, "typical": 1200},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 80, "time": 2, "moisture": 0.1, "required": False},
        },
        "mechanical": {
            "tensile_strength": 28,
            "flexural_modulus": 4500,
            "impact_strength": 3,
            "elongation": 5,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 110,
            "melting_point": 165,
        },
        "other": {
            "shrinkage": {"min": 0.4, "max": 0.8, "typical": 0.6},
            "water_absorption": 0.02,
        },
        "applications": ["Deski rozdzielcze", "Panele wewnętrzne"],
        "trade_names": ["Hostacom"],
    },
    
    "PP_LGF40": {
        "name_pl": "PP + 40% długie włókno szklane",
        "name_en": "PP LGF40",
        "category": MaterialCategory.COMMODITY,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.30,
            "Cp": 1300,
            "rho": 1230,
            "alpha": 1.9e-7,
        },
        "processing": {
            "melt_temp": {"min": 250, "max": 290, "typical": 270},
            "mold_temp": {"min": 40, "max": 90, "typical": 65},
            "ejection_temp": 120,
            "injection_pressure": {"min": 1000, "max": 1600, "typical": 1300},
            "back_pressure": {"min": 30, "max": 100, "typical": 65},
            "drying": {"temp": 80, "time": 3, "moisture": 0.1, "required": False},
        },
        "mechanical": {
            "tensile_strength": 110,
            "flexural_modulus": 8000,
            "impact_strength": 25,
            "elongation": 2,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 155,
            "melting_point": 165,
        },
        "other": {
            "shrinkage": {"min": 0.2, "max": 0.4, "typical": 0.3},
            "water_absorption": 0.03,
        },
        "applications": ["Frontend carriers", "Structural parts", "Underbody shields"],
        "trade_names": ["Celstran", "Stamax", "Compel"],
    },
    
    "HDPE": {
        "name_pl": "Polietylen wysokiej gęstości",
        "name_en": "High Density Polyethylene",
        "category": MaterialCategory.COMMODITY,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.48,
            "Cp": 1900,
            "rho": 960,
            "alpha": 2.6e-7,
        },
        "processing": {
            "melt_temp": {"min": 200, "max": 280, "typical": 240},
            "mold_temp": {"min": 10, "max": 60, "typical": 35},
            "ejection_temp": 80,
            "injection_pressure": {"min": 600, "max": 1200, "typical": 900},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"required": False},
        },
        "mechanical": {
            "tensile_strength": 25,
            "flexural_modulus": 1000,
            "impact_strength": 10,
            "elongation": 600,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 75,
            "melting_point": 130,
            "vicat_softening": 125,
        },
        "other": {
            "shrinkage": {"min": 2.0, "max": 3.0, "typical": 2.5},
            "water_absorption": 0.01,
            "density": 0.96,
        },
        "applications": ["Butelki", "Pojemniki", "Rury", "Zabawki", "Kanistry"],
        "advantages": ["Odporność chemiczna", "Niska cena", "Łatwe przetwórstwo"],
        "disadvantages": ["Wysoki skurcz", "Wrażliwość na UV", "Niska sztywność"],
        "trade_names": ["Hostalen", "Lupolen", "Marlex", "Rigidex"],
    },
    
    "LDPE": {
        "name_pl": "Polietylen niskiej gęstości",
        "name_en": "Low Density Polyethylene",
        "category": MaterialCategory.COMMODITY,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.33,
            "Cp": 2100,
            "rho": 920,
            "alpha": 1.7e-7,
        },
        "processing": {
            "melt_temp": {"min": 180, "max": 240, "typical": 210},
            "mold_temp": {"min": 10, "max": 50, "typical": 30},
            "ejection_temp": 70,
            "injection_pressure": {"min": 500, "max": 1000, "typical": 750},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"required": False},
        },
        "mechanical": {
            "tensile_strength": 12,
            "flexural_modulus": 250,
            "impact_strength": 40,
            "elongation": 500,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 45,
            "melting_point": 110,
        },
        "other": {
            "shrinkage": {"min": 2.5, "max": 3.5, "typical": 3.0},
            "water_absorption": 0.01,
            "density": 0.92,
        },
        "applications": ["Folie", "Worki", "Pojemniki elastyczne", "Squeeze bottles"],
        "trade_names": ["Lupolen", "Riblene"],
    },
    
    "LLDPE": {
        "name_pl": "Liniowy polietylen niskiej gęstości",
        "name_en": "Linear Low Density Polyethylene",
        "category": MaterialCategory.COMMODITY,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.35,
            "Cp": 2000,
            "rho": 930,
            "alpha": 1.9e-7,
        },
        "processing": {
            "melt_temp": {"min": 190, "max": 250, "typical": 220},
            "mold_temp": {"min": 15, "max": 55, "typical": 35},
            "ejection_temp": 75,
            "injection_pressure": {"min": 600, "max": 1100, "typical": 850},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"required": False},
        },
        "mechanical": {
            "tensile_strength": 18,
            "flexural_modulus": 400,
            "impact_strength": 50,
            "elongation": 700,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 50,
            "melting_point": 120,
        },
        "other": {
            "shrinkage": {"min": 2.3, "max": 3.3, "typical": 2.8},
            "water_absorption": 0.01,
        },
        "applications": ["Folie stretch", "Opakowania", "Worki"],
        "trade_names": ["Dowlex", "Exceed"],
    },
    
    "UHMWPE": {
        "name_pl": "Polietylen o ultra wysokiej masie cząsteczkowej",
        "name_en": "Ultra High Molecular Weight PE",
        "category": MaterialCategory.ENGINEERING,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.42,
            "Cp": 1900,
            "rho": 940,
            "alpha": 2.4e-7,
        },
        "processing": {
            "melt_temp": {"min": 180, "max": 220, "typical": 200},
            "mold_temp": {"min": 20, "max": 60, "typical": 40},
            "ejection_temp": 80,
            "injection_pressure": {"min": 1000, "max": 2000, "typical": 1500},
            "back_pressure": {"min": 100, "max": 200, "typical": 150},
            "drying": {"required": False},
        },
        "mechanical": {
            "tensile_strength": 40,
            "flexural_modulus": 700,
            "impact_strength": 150,
            "elongation": 400,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 80,
            "melting_point": 135,
        },
        "other": {
            "shrinkage": {"min": 3.0, "max": 4.0, "typical": 3.5},
            "water_absorption": 0.01,
        },
        "applications": ["Implanty medyczne", "Prowadnice", "Łożyska", "Endoprotezy"],
        "advantages": ["Najwyższa odporność na ścieranie", "Biokompatybilność"],
        "trade_names": ["GUR", "Tivar", "UTEC"],
    },
    
    "EVA": {
        "name_pl": "Kopolimer etylen-octan winylu",
        "name_en": "Ethylene Vinyl Acetate",
        "category": MaterialCategory.COMMODITY,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.23,
            "Cp": 2300,
            "rho": 940,
            "alpha": 1.1e-7,
        },
        "processing": {
            "melt_temp": {"min": 150, "max": 200, "typical": 175},
            "mold_temp": {"min": 10, "max": 40, "typical": 25},
            "ejection_temp": 60,
            "injection_pressure": {"min": 400, "max": 800, "typical": 600},
            "back_pressure": {"min": 30, "max": 100, "typical": 65},
            "drying": {"required": False},
        },
        "mechanical": {
            "tensile_strength": 18,
            "flexural_modulus": 50,
            "elongation": 700,
        },
        "thermal_mechanical": {
            "melting_point": 90,
        },
        "other": {
            "shrinkage": {"min": 1.5, "max": 2.5, "typical": 2.0},
            "water_absorption": 0.05,
        },
        "applications": ["Podeszwy butów", "Pianki", "Kleje topliwe", "Folie"],
        "trade_names": ["Elvax", "Escorene", "Evatane"],
    },
    
    "COC": {
        "name_pl": "Cykloolefinowy kopolimer",
        "name_en": "Cyclic Olefin Copolymer",
        "category": MaterialCategory.ENGINEERING,
        "morphology": Morphology.AMORPHOUS,
        "crystalline": False,
        "thermal": {
            "k": 0.15,
            "Cp": 1300,
            "rho": 1010,
            "alpha": 1.1e-7,
        },
        "processing": {
            "melt_temp": {"min": 250, "max": 300, "typical": 275},
            "mold_temp": {"min": 60, "max": 100, "typical": 80},
            "ejection_temp": 100,
            "injection_pressure": {"min": 800, "max": 1400, "typical": 1100},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 100, "time": 4, "moisture": 0.05, "required": True},
        },
        "mechanical": {
            "tensile_strength": 60,
            "flexural_modulus": 2600,
            "elongation": 3,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 130,
            "glass_transition": 140,
        },
        "other": {
            "shrinkage": {"min": 0.4, "max": 0.8, "typical": 0.6},
            "water_absorption": 0.01,
        },
        "applications": ["Optyka", "Opakowania farmaceutyczne", "Diagnostyka", "Soczewki"],
        "advantages": ["Transparentność optyczna", "Niska absorpcja wilgoci", "Biokompatybilność"],
        "trade_names": ["Topas", "Zeonex", "Zeonor", "Apel"],
    },
    
    # =========================================================================
    # STYRENY (Styrenics)
    # =========================================================================
    
    "PS": {
        "name_pl": "Polistyren",
        "name_en": "Polystyrene",
        "category": MaterialCategory.COMMODITY,
        "morphology": Morphology.AMORPHOUS,
        "crystalline": False,
        "thermal": {
            "k": 0.12,
            "Cp": 1200,
            "rho": 1050,
            "alpha": 9.5e-8,
        },
        "processing": {
            "melt_temp": {"min": 180, "max": 260, "typical": 220},
            "mold_temp": {"min": 20, "max": 60, "typical": 40},
            "ejection_temp": 85,
            "injection_pressure": {"min": 600, "max": 1200, "typical": 900},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 70, "time": 2, "moisture": 0.1, "required": False},
        },
        "mechanical": {
            "tensile_strength": 45,
            "flexural_modulus": 3200,
            "impact_strength": 2,
            "elongation": 2,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 85,
            "glass_transition": 100,
            "vicat_softening": 95,
        },
        "other": {
            "shrinkage": {"min": 0.3, "max": 0.7, "typical": 0.5},
            "water_absorption": 0.05,
            "density": 1.05,
        },
        "applications": ["Opakowania", "Jednorazowe sztućce", "Modele", "CD cases"],
        "advantages": ["Transparentność", "Łatwe przetwórstwo", "Niska cena"],
        "disadvantages": ["Kruchość", "Wrażliwość na rozpuszczalniki"],
        "trade_names": ["Polystyrol", "Styron", "Edistir"],
    },
    
    "HIPS": {
        "name_pl": "Polistyren wysokoudarowy",
        "name_en": "High Impact Polystyrene",
        "category": MaterialCategory.COMMODITY,
        "morphology": Morphology.AMORPHOUS,
        "crystalline": False,
        "thermal": {
            "k": 0.14,
            "Cp": 1200,
            "rho": 1040,
            "alpha": 1.1e-7,
        },
        "processing": {
            "melt_temp": {"min": 180, "max": 250, "typical": 215},
            "mold_temp": {"min": 20, "max": 60, "typical": 40},
            "ejection_temp": 80,
            "injection_pressure": {"min": 600, "max": 1200, "typical": 900},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 70, "time": 2, "moisture": 0.1, "required": False},
        },
        "mechanical": {
            "tensile_strength": 25,
            "flexural_modulus": 2000,
            "impact_strength": 8,
            "elongation": 40,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 80,
            "glass_transition": 95,
        },
        "other": {
            "shrinkage": {"min": 0.3, "max": 0.7, "typical": 0.5},
            "water_absorption": 0.05,
        },
        "applications": ["Obudowy elektroniki", "Wnętrza lodówek", "Zabawki", "Opakowania"],
        "trade_names": ["Polystyrol", "Styron", "Lacqrene"],
    },
    
    "SAN": {
        "name_pl": "Styren-akrylonitryl",
        "name_en": "Styrene Acrylonitrile",
        "category": MaterialCategory.COMMODITY,
        "morphology": Morphology.AMORPHOUS,
        "crystalline": False,
        "thermal": {
            "k": 0.15,
            "Cp": 1400,
            "rho": 1080,
            "alpha": 9.9e-8,
        },
        "processing": {
            "melt_temp": {"min": 200, "max": 260, "typical": 230},
            "mold_temp": {"min": 40, "max": 80, "typical": 60},
            "ejection_temp": 85,
            "injection_pressure": {"min": 800, "max": 1400, "typical": 1100},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 80, "time": 3, "moisture": 0.1, "required": True},
        },
        "mechanical": {
            "tensile_strength": 75,
            "flexural_modulus": 3800,
            "impact_strength": 2.5,
            "elongation": 3,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 95,
            "glass_transition": 110,
        },
        "other": {
            "shrinkage": {"min": 0.3, "max": 0.7, "typical": 0.5},
            "water_absorption": 0.2,
        },
        "applications": ["Przybory kuchenne", "Pojemniki transparentne", "Kosmetyki"],
        "advantages": ["Transparentność", "Wyższa odporność chemiczna niż PS"],
        "trade_names": ["Luran", "Tyril", "Lustran SAN"],
    },
    
    "ABS": {
        "name_pl": "Akrylonitryl-butadien-styren",
        "name_en": "ABS",
        "category": MaterialCategory.ENGINEERING,
        "morphology": Morphology.AMORPHOUS,
        "crystalline": False,
        "thermal": {
            "k": 0.17,
            "Cp": 1400,
            "rho": 1050,
            "alpha": 1.2e-7,
        },
        "processing": {
            "melt_temp": {"min": 230, "max": 260, "typical": 245},
            "mold_temp": {"min": 40, "max": 80, "typical": 60},
            "ejection_temp": 90,
            "injection_pressure": {"min": 800, "max": 1400, "typical": 1100},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 80, "time": 4, "moisture": 0.1, "required": True},
        },
        "mechanical": {
            "tensile_strength": 45,
            "tensile_modulus": 2300,
            "flexural_modulus": 2300,
            "impact_strength": 20,
            "elongation": 20,
            "hardness": "Rockwell R 105",
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 95,
            "glass_transition": 105,
            "vicat_softening": 100,
            "coefficient_thermal_expansion": 85,
        },
        "other": {
            "shrinkage": {"min": 0.4, "max": 0.8, "typical": 0.6},
            "water_absorption": 0.2,
            "density": 1.05,
        },
        "applications": [
            "Obudowy elektroniki",
            "Elementy AGD",
            "Części samochodowe",
            "Zabawki",
            "Klocki LEGO",
        ],
        "advantages": [
            "Dobra wytrzymałość udarowa",
            "Łatwość obróbki",
            "Dobry wygląd powierzchni",
            "Możliwość galwanizacji",
        ],
        "disadvantages": [
            "Wrażliwość na UV",
            "Ograniczona odporność chemiczna",
            "Żółknięcie",
        ],
        "trade_names": ["Terluran", "Cycolac", "Lustran", "Novodur", "Magnum"],
    },
    
    "ABS_GF20": {
        "name_pl": "ABS + 20% włókno szklane",
        "name_en": "ABS GF20",
        "category": MaterialCategory.ENGINEERING,
        "morphology": Morphology.AMORPHOUS,
        "crystalline": False,
        "thermal": {
            "k": 0.22,
            "Cp": 1300,
            "rho": 1210,
            "alpha": 1.4e-7,
        },
        "processing": {
            "melt_temp": {"min": 240, "max": 270, "typical": 255},
            "mold_temp": {"min": 50, "max": 90, "typical": 70},
            "ejection_temp": 100,
            "injection_pressure": {"min": 900, "max": 1500, "typical": 1200},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 80, "time": 4, "moisture": 0.1, "required": True},
        },
        "mechanical": {
            "tensile_strength": 75,
            "flexural_modulus": 5500,
            "impact_strength": 8,
            "elongation": 3,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 105,
            "glass_transition": 105,
        },
        "other": {
            "shrinkage": {"min": 0.2, "max": 0.4, "typical": 0.3},
            "water_absorption": 0.15,
        },
        "applications": ["Części konstrukcyjne", "Elementy nośne"],
        "trade_names": ["Terluran", "Cycolac GF"],
    },
    
    "ASA": {
        "name_pl": "Akrylonitryl-styren-akrylan",
        "name_en": "ASA",
        "category": MaterialCategory.ENGINEERING,
        "morphology": Morphology.AMORPHOUS,
        "crystalline": False,
        "thermal": {
            "k": 0.18,
            "Cp": 1500,
            "rho": 1070,
            "alpha": 1.1e-7,
        },
        "processing": {
            "melt_temp": {"min": 230, "max": 270, "typical": 250},
            "mold_temp": {"min": 40, "max": 80, "typical": 60},
            "ejection_temp": 90,
            "injection_pressure": {"min": 800, "max": 1400, "typical": 1100},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 80, "time": 4, "moisture": 0.1, "required": True},
        },
        "mechanical": {
            "tensile_strength": 42,
            "flexural_modulus": 2200,
            "impact_strength": 15,
            "elongation": 25,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 95,
            "glass_transition": 105,
        },
        "other": {
            "shrinkage": {"min": 0.4, "max": 0.8, "typical": 0.6},
            "water_absorption": 0.2,
        },
        "applications": ["Elementy zewnętrzne", "Automotive outdoor", "Budownictwo", "Ogrodzenia"],
        "advantages": ["Odporność na UV", "Odporność na warunki atmosferyczne", "Stabilność koloru"],
        "trade_names": ["Luran S", "Geloy", "Centrex"],
    },
    
    "MABS": {
        "name_pl": "Metakrylan-ABS (transparentny)",
        "name_en": "MABS",
        "category": MaterialCategory.ENGINEERING,
        "morphology": Morphology.AMORPHOUS,
        "crystalline": False,
        "thermal": {
            "k": 0.16,
            "Cp": 1400,
            "rho": 1080,
            "alpha": 1.1e-7,
        },
        "processing": {
            "melt_temp": {"min": 230, "max": 260, "typical": 245},
            "mold_temp": {"min": 50, "max": 80, "typical": 65},
            "ejection_temp": 85,
            "injection_pressure": {"min": 800, "max": 1400, "typical": 1100},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 80, "time": 3, "moisture": 0.1, "required": True},
        },
        "mechanical": {
            "tensile_strength": 50,
            "flexural_modulus": 2000,
            "impact_strength": 10,
            "elongation": 30,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 80,
            "glass_transition": 100,
        },
        "other": {
            "shrinkage": {"min": 0.4, "max": 0.8, "typical": 0.6},
            "water_absorption": 0.2,
        },
        "applications": ["Kosmetyki", "Opakowania transparentne", "Medyczne", "Wyroby sanitarne"],
        "advantages": ["Transparentność", "Udarność lepsza niż PMMA"],
        "trade_names": ["Terlux", "Zylar"],
    },
    
    # =========================================================================
    # POLIAMIDY (Polyamides / Nylons)
    # =========================================================================
    
    "PA6": {
        "name_pl": "Poliamid 6",
        "name_en": "PA6 / Nylon 6",
        "category": MaterialCategory.ENGINEERING,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.29,
            "Cp": 1700,
            "rho": 1130,
            "alpha": 1.5e-7,
        },
        "processing": {
            "melt_temp": {"min": 230, "max": 260, "typical": 245},
            "mold_temp": {"min": 60, "max": 90, "typical": 75},
            "ejection_temp": 100,
            "injection_pressure": {"min": 800, "max": 1400, "typical": 1100},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 80, "time": 4, "moisture": 0.2, "required": True},
        },
        "mechanical": {
            "tensile_strength": 80,
            "tensile_modulus": 2800,
            "flexural_modulus": 2700,
            "impact_strength": 5,
            "elongation": 50,
            "hardness": "Rockwell R 118",
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 80,
            "melting_point": 223,
            "glass_transition": 50,
            "coefficient_thermal_expansion": 85,
        },
        "other": {
            "shrinkage": {"min": 0.8, "max": 1.5, "typical": 1.2},
            "water_absorption": 2.5,
            "density": 1.13,
        },
        "applications": [
            "Łożyska ślizgowe",
            "Koła zębate",
            "Elementy samochodowe",
            "Obudowy narzędzi",
            "Złącza elektryczne",
        ],
        "advantages": [
            "Wysoka wytrzymałość",
            "Odporność na ścieranie",
            "Samosmarność",
            "Dobra odporność chemiczna",
        ],
        "disadvantages": [
            "Wysoka absorpcja wilgoci",
            "Wymaga suszenia",
            "Zmiany wymiarowe od wilgoci",
        ],
        "trade_names": ["Ultramid B", "Akulon", "Zytel", "Technyl", "Durethan B"],
    },
    
    "PA6_GF15": {
        "name_pl": "PA6 + 15% włókno szklane",
        "name_en": "PA6 GF15",
        "category": MaterialCategory.ENGINEERING,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.26,
            "Cp": 1500,
            "rho": 1230,
            "alpha": 1.4e-7,
        },
        "processing": {
            "melt_temp": {"min": 240, "max": 270, "typical": 255},
            "mold_temp": {"min": 70, "max": 100, "typical": 85},
            "ejection_temp": 110,
            "injection_pressure": {"min": 900, "max": 1500, "typical": 1200},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 80, "time": 4, "moisture": 0.2, "required": True},
        },
        "mechanical": {
            "tensile_strength": 110,
            "flexural_modulus": 4500,
            "impact_strength": 7,
            "elongation": 5,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 200,
            "melting_point": 223,
        },
        "other": {
            "shrinkage": {"min": 0.4, "max": 0.8, "typical": 0.6},
            "water_absorption": 1.8,
        },
        "applications": ["Części konstrukcyjne", "Obudowy"],
        "trade_names": ["Ultramid", "Akulon"],
    },
    
    "PA6_GF30": {
        "name_pl": "PA6 + 30% włókno szklane",
        "name_en": "PA6 GF30",
        "category": MaterialCategory.ENGINEERING,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.28,
            "Cp": 1400,
            "rho": 1350,
            "alpha": 1.5e-7,
        },
        "processing": {
            "melt_temp": {"min": 250, "max": 280, "typical": 265},
            "mold_temp": {"min": 70, "max": 100, "typical": 85},
            "ejection_temp": 120,
            "injection_pressure": {"min": 1000, "max": 1600, "typical": 1300},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 80, "time": 4, "moisture": 0.2, "required": True},
        },
        "mechanical": {
            "tensile_strength": 144,
            "tensile_modulus": 9000,
            "flexural_modulus": 7000,
            "impact_strength": 3.5,
            "elongation": 15,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 210,
            "melting_point": 220,
            "glass_transition": 47,
        },
        "other": {
            "shrinkage": {"min": 0.2, "max": 0.6, "typical": 0.4},
            "water_absorption": 1.5,
        },
        "applications": ["Części strukturalne", "Automotive", "Elektronika"],
        "trade_names": ["Ultramid", "Akulon", "Zytel 70G30"],
    },
    
    "PA6_GF50": {
        "name_pl": "PA6 + 50% włókno szklane",
        "name_en": "PA6 GF50",
        "category": MaterialCategory.ENGINEERING,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.32,
            "Cp": 1200,
            "rho": 1530,
            "alpha": 1.7e-7,
        },
        "processing": {
            "melt_temp": {"min": 260, "max": 290, "typical": 275},
            "mold_temp": {"min": 80, "max": 110, "typical": 95},
            "ejection_temp": 130,
            "injection_pressure": {"min": 1100, "max": 1700, "typical": 1400},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 80, "time": 6, "moisture": 0.15, "required": True},
        },
        "mechanical": {
            "tensile_strength": 180,
            "flexural_modulus": 11000,
            "impact_strength": 12,
            "elongation": 2,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 220,
            "melting_point": 220,
        },
        "other": {
            "shrinkage": {"min": 0.15, "max": 0.35, "typical": 0.25},
            "water_absorption": 1.0,
        },
        "applications": ["Elementy strukturalne wysokoobciążone"],
        "trade_names": ["Ultramid", "Akulon"],
    },
    
    "PA6_GF70": {
        "name_pl": "PA6 + 70% włókno szklane",
        "name_en": "PA6 GF70",
        "category": MaterialCategory.ENGINEERING,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.38,
            "Cp": 1100,
            "rho": 1750,
            "alpha": 2.0e-7,
        },
        "processing": {
            "melt_temp": {"min": 270, "max": 300, "typical": 285},
            "mold_temp": {"min": 90, "max": 120, "typical": 105},
            "ejection_temp": 140,
            "injection_pressure": {"min": 1200, "max": 1800, "typical": 1500},
            "back_pressure": {"min": 40, "max": 120, "typical": 80},
            "drying": {"temp": 80, "time": 6, "moisture": 0.1, "required": True},
        },
        "mechanical": {
            "tensile_strength": 210,
            "flexural_modulus": 16000,
            "impact_strength": 15,
            "elongation": 1.5,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 225,
            "melting_point": 220,
        },
        "other": {
            "shrinkage": {"min": 0.1, "max": 0.2, "typical": 0.15},
            "water_absorption": 0.7,
        },
        "applications": ["Zamienniki metali", "Elementy ultrawytrzymałe"],
        "trade_names": ["Ultramid", "Zytel HTN"],
    },
    
    "PA6_LGF40": {
        "name_pl": "PA6 + 40% długie włókno szklane",
        "name_en": "PA6 LGF40",
        "category": MaterialCategory.ENGINEERING,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.30,
            "Cp": 1300,
            "rho": 1420,
            "alpha": 1.6e-7,
        },
        "processing": {
            "melt_temp": {"min": 260, "max": 290, "typical": 275},
            "mold_temp": {"min": 80, "max": 110, "typical": 95},
            "ejection_temp": 125,
            "injection_pressure": {"min": 1000, "max": 1600, "typical": 1300},
            "back_pressure": {"min": 30, "max": 100, "typical": 65},
            "drying": {"temp": 80, "time": 5, "moisture": 0.15, "required": True},
        },
        "mechanical": {
            "tensile_strength": 160,
            "flexural_modulus": 9500,
            "impact_strength": 30,
            "elongation": 2.5,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 215,
            "melting_point": 220,
        },
        "other": {
            "shrinkage": {"min": 0.2, "max": 0.4, "typical": 0.3},
            "water_absorption": 1.2,
        },
        "applications": ["Frontend carriers", "Structural brackets", "Pedały"],
        "advantages": ["Wysoka udarność przy wysokiej sztywności"],
        "trade_names": ["Celstran PA6", "Stamax PA6"],
    },
    
    "PA66": {
        "name_pl": "Poliamid 66",
        "name_en": "PA66 / Nylon 66",
        "category": MaterialCategory.ENGINEERING,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.28,
            "Cp": 1670,
            "rho": 1140,
            "alpha": 1.5e-7,
        },
        "processing": {
            "melt_temp": {"min": 260, "max": 290, "typical": 275},
            "mold_temp": {"min": 70, "max": 100, "typical": 85},
            "ejection_temp": 110,
            "injection_pressure": {"min": 800, "max": 1400, "typical": 1100},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 80, "time": 4, "moisture": 0.2, "required": True},
        },
        "mechanical": {
            "tensile_strength": 85,
            "tensile_modulus": 3000,
            "flexural_modulus": 2900,
            "impact_strength": 5.5,
            "elongation": 40,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 85,
            "melting_point": 261,
            "glass_transition": 68,
            "coefficient_thermal_expansion": 40,
        },
        "other": {
            "shrinkage": {"min": 0.8, "max": 1.5, "typical": 1.2},
            "water_absorption": 2.0,
            "density": 1.14,
        },
        "applications": [
            "Części pod maską",
            "Elementy konstrukcyjne",
            "Złącza elektryczne",
            "Zbiorniki płynów",
        ],
        "advantages": [
            "Wyższa temp. pracy niż PA6",
            "Wysoka wytrzymałość",
            "Odporność chemiczna",
        ],
        "disadvantages": [
            "Absorpcja wilgoci",
            "Wymaga suszenia",
            "Wyższy koszt niż PA6",
        ],
        "trade_names": ["Ultramid A", "Zytel", "Technyl A", "Durethan A"],
    },
    
    "PA66_GF15": {
        "name_pl": "PA66 + 15% włókno szklane",
        "name_en": "PA66 GF15",
        "category": MaterialCategory.ENGINEERING,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.26,
            "Cp": 1500,
            "rho": 1240,
            "alpha": 1.4e-7,
        },
        "processing": {
            "melt_temp": {"min": 270, "max": 300, "typical": 285},
            "mold_temp": {"min": 70, "max": 100, "typical": 85},
            "ejection_temp": 115,
            "injection_pressure": {"min": 900, "max": 1500, "typical": 1200},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 80, "time": 4, "moisture": 0.2, "required": True},
        },
        "mechanical": {
            "tensile_strength": 115,
            "flexural_modulus": 5000,
            "impact_strength": 7,
            "elongation": 5,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 240,
            "melting_point": 261,
        },
        "other": {
            "shrinkage": {"min": 0.4, "max": 0.8, "typical": 0.6},
            "water_absorption": 1.6,
        },
        "applications": ["Części konstrukcyjne"],
        "trade_names": ["Ultramid A", "Zytel"],
    },
    
    "PA66_GF30": {
        "name_pl": "PA66 + 30% włókno szklane",
        "name_en": "PA66 GF30",
        "category": MaterialCategory.ENGINEERING,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.28,
            "Cp": 1400,
            "rho": 1370,
            "alpha": 1.5e-7,
        },
        "processing": {
            "melt_temp": {"min": 275, "max": 300, "typical": 288},
            "mold_temp": {"min": 80, "max": 110, "typical": 95},
            "ejection_temp": 120,
            "injection_pressure": {"min": 1000, "max": 1600, "typical": 1300},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 80, "time": 4, "moisture": 0.2, "required": True},
        },
        "mechanical": {
            "tensile_strength": 170,
            "flexural_modulus": 9000,
            "impact_strength": 10,
            "elongation": 3,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 250,
            "melting_point": 261,
        },
        "other": {
            "shrinkage": {"min": 0.2, "max": 0.5, "typical": 0.35},
            "water_absorption": 1.3,
        },
        "applications": ["Automotive under-hood", "Structural parts"],
        "trade_names": ["Ultramid A3WG6", "Zytel 70G30"],
    },
    
    "PA66_GF50": {
        "name_pl": "PA66 + 50% włókno szklane",
        "name_en": "PA66 GF50",
        "category": MaterialCategory.ENGINEERING,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.32,
            "Cp": 1200,
            "rho": 1540,
            "alpha": 1.7e-7,
        },
        "processing": {
            "melt_temp": {"min": 280, "max": 310, "typical": 295},
            "mold_temp": {"min": 90, "max": 120, "typical": 105},
            "ejection_temp": 130,
            "injection_pressure": {"min": 1100, "max": 1700, "typical": 1400},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 80, "time": 6, "moisture": 0.15, "required": True},
        },
        "mechanical": {
            "tensile_strength": 210,
            "flexural_modulus": 14000,
            "impact_strength": 12,
            "elongation": 2,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 255,
            "melting_point": 261,
        },
        "other": {
            "shrinkage": {"min": 0.1, "max": 0.3, "typical": 0.2},
            "water_absorption": 0.9,
        },
        "applications": ["Metal replacement", "High-load structural"],
        "trade_names": ["Ultramid", "Zytel"],
    },
    
    "PA11": {
        "name_pl": "Poliamid 11",
        "name_en": "PA11",
        "category": MaterialCategory.ENGINEERING,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.23,
            "Cp": 1800,
            "rho": 1030,
            "alpha": 1.2e-7,
        },
        "processing": {
            "melt_temp": {"min": 200, "max": 240, "typical": 220},
            "mold_temp": {"min": 40, "max": 80, "typical": 60},
            "ejection_temp": 90,
            "injection_pressure": {"min": 700, "max": 1300, "typical": 1000},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 80, "time": 4, "moisture": 0.1, "required": True},
        },
        "mechanical": {
            "tensile_strength": 50,
            "flexural_modulus": 1400,
            "impact_strength": 8,
            "elongation": 200,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 50,
            "melting_point": 186,
        },
        "other": {
            "shrinkage": {"min": 1.2, "max": 1.8, "typical": 1.5},
            "water_absorption": 0.3,
        },
        "applications": ["Rury paliwowe", "Pneumatyka", "Sport", "Kabularnie"],
        "advantages": ["Bio-based (rycyna)", "Niska absorpcja wilgoci", "Elastyczność"],
        "trade_names": ["Rilsan"],
    },
    
    "PA12": {
        "name_pl": "Poliamid 12",
        "name_en": "PA12",
        "category": MaterialCategory.ENGINEERING,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.22,
            "Cp": 1800,
            "rho": 1020,
            "alpha": 1.2e-7,
        },
        "processing": {
            "melt_temp": {"min": 220, "max": 250, "typical": 235},
            "mold_temp": {"min": 40, "max": 80, "typical": 60},
            "ejection_temp": 85,
            "injection_pressure": {"min": 800, "max": 1400, "typical": 1100},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 80, "time": 3, "moisture": 0.1, "required": True},
        },
        "mechanical": {
            "tensile_strength": 55,
            "tensile_modulus": 1700,
            "flexural_modulus": 1400,
            "impact_strength": 6,
            "elongation": 30,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 55,
            "melting_point": 178,
            "glass_transition": 37,
        },
        "other": {
            "shrinkage": {"min": 0.8, "max": 1.5, "typical": 1.2},
            "water_absorption": 0.25,
            "chemical_resistance": "Excellent",
        },
        "applications": ["Przewody paliwowe", "Pneumatyka", "3D printing SLS", "Opakowania"],
        "advantages": ["Najniższa absorpcja wilgoci wśród PA", "Odporność chemiczna"],
        "trade_names": ["Grilamid", "Vestamid", "Rilsamid"],
    },
    
    "PA12_GF30": {
        "name_pl": "PA12 + 30% włókno szklane",
        "name_en": "PA12 GF30",
        "category": MaterialCategory.ENGINEERING,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.26,
            "Cp": 1500,
            "rho": 1300,
            "alpha": 1.3e-7,
        },
        "processing": {
            "melt_temp": {"min": 230, "max": 260, "typical": 245},
            "mold_temp": {"min": 50, "max": 90, "typical": 70},
            "ejection_temp": 100,
            "injection_pressure": {"min": 900, "max": 1500, "typical": 1200},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 80, "time": 4, "moisture": 0.1, "required": True},
        },
        "mechanical": {
            "tensile_strength": 110,
            "flexural_modulus": 6500,
            "impact_strength": 10,
            "elongation": 4,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 150,
            "melting_point": 178,
        },
        "other": {
            "shrinkage": {"min": 0.3, "max": 0.5, "typical": 0.4},
            "water_absorption": 0.2,
        },
        "applications": ["Automotive structural", "Precision parts"],
        "trade_names": ["Grilamid", "Vestamid"],
    },
    
    "PA46": {
        "name_pl": "Poliamid 46",
        "name_en": "PA46 (Stanyl)",
        "category": MaterialCategory.ENGINEERING,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.30,
            "Cp": 1600,
            "rho": 1180,
            "alpha": 1.6e-7,
        },
        "processing": {
            "melt_temp": {"min": 295, "max": 320, "typical": 308},
            "mold_temp": {"min": 90, "max": 130, "typical": 110},
            "ejection_temp": 140,
            "injection_pressure": {"min": 1000, "max": 1600, "typical": 1300},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 100, "time": 6, "moisture": 0.1, "required": True},
        },
        "mechanical": {
            "tensile_strength": 100,
            "flexural_modulus": 3500,
            "impact_strength": 6,
            "elongation": 20,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 160,
            "melting_point": 295,
        },
        "other": {
            "shrinkage": {"min": 0.8, "max": 1.2, "typical": 1.0},
            "water_absorption": 3.5,
        },
        "applications": ["Koła zębate wysokotemperaturowe", "Automotive powertrain"],
        "advantages": ["Najwyższa temp. pracy wśród PA", "Odporność na zmęczenie"],
        "trade_names": ["Stanyl"],
    },
    
    "PA46_GF30": {
        "name_pl": "PA46 + 30% włókno szklane",
        "name_en": "PA46 GF30",
        "category": MaterialCategory.ENGINEERING,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.33,
            "Cp": 1400,
            "rho": 1410,
            "alpha": 1.7e-7,
        },
        "processing": {
            "melt_temp": {"min": 300, "max": 330, "typical": 315},
            "mold_temp": {"min": 100, "max": 140, "typical": 120},
            "ejection_temp": 150,
            "injection_pressure": {"min": 1100, "max": 1700, "typical": 1400},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 100, "time": 6, "moisture": 0.1, "required": True},
        },
        "mechanical": {
            "tensile_strength": 185,
            "flexural_modulus": 11000,
            "impact_strength": 12,
            "elongation": 3,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 285,
            "melting_point": 295,
        },
        "other": {
            "shrinkage": {"min": 0.3, "max": 0.5, "typical": 0.4},
            "water_absorption": 2.0,
        },
        "applications": ["High-temp automotive", "Electrical connectors"],
        "trade_names": ["Stanyl TW"],
    },
    
    "PA9T": {
        "name_pl": "Poliamid 9T (semi-aromatyczny)",
        "name_en": "PA9T (Genestar)",
        "category": MaterialCategory.HIGH_PERFORMANCE,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.28,
            "Cp": 1400,
            "rho": 1140,
            "alpha": 1.8e-7,
        },
        "processing": {
            "melt_temp": {"min": 300, "max": 330, "typical": 315},
            "mold_temp": {"min": 100, "max": 140, "typical": 120},
            "ejection_temp": 145,
            "injection_pressure": {"min": 1000, "max": 1600, "typical": 1300},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 120, "time": 6, "moisture": 0.1, "required": True},
        },
        "mechanical": {
            "tensile_strength": 95,
            "flexural_modulus": 3200,
            "impact_strength": 5,
            "elongation": 15,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 120,
            "melting_point": 306,
        },
        "other": {
            "shrinkage": {"min": 0.3, "max": 0.7, "typical": 0.5},
            "water_absorption": 0.3,
        },
        "applications": ["Elektronika", "Automotive electrical", "LED reflektory"],
        "advantages": ["Niska absorpcja wilgoci", "Wysoka HDT", "Dobra płynność"],
        "trade_names": ["Genestar"],
    },
    
    "PA6T_GF30": {
        "name_pl": "PA6T + 30% włókno szklane",
        "name_en": "PA6T GF30",
        "category": MaterialCategory.HIGH_PERFORMANCE,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.30,
            "Cp": 1300,
            "rho": 1420,
            "alpha": 1.6e-7,
        },
        "processing": {
            "melt_temp": {"min": 310, "max": 340, "typical": 325},
            "mold_temp": {"min": 110, "max": 150, "typical": 130},
            "ejection_temp": 150,
            "injection_pressure": {"min": 1100, "max": 1700, "typical": 1400},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 120, "time": 6, "moisture": 0.1, "required": True},
        },
        "mechanical": {
            "tensile_strength": 180,
            "flexural_modulus": 10500,
            "impact_strength": 10,
            "elongation": 3,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 280,
            "melting_point": 310,
        },
        "other": {
            "shrinkage": {"min": 0.2, "max": 0.4, "typical": 0.3},
            "water_absorption": 0.8,
        },
        "applications": ["High-temp connectors", "Automotive ECU housing"],
        "trade_names": ["Arlen", "Zytel HTN"],
    },
    
    "PPA": {
        "name_pl": "Poliftalamid",
        "name_en": "PPA (Polyphthalamide)",
        "category": MaterialCategory.HIGH_PERFORMANCE,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.28,
            "Cp": 1350,
            "rho": 1180,
            "alpha": 1.8e-7,
        },
        "processing": {
            "melt_temp": {"min": 310, "max": 340, "typical": 325},
            "mold_temp": {"min": 120, "max": 160, "typical": 140},
            "ejection_temp": 150,
            "injection_pressure": {"min": 1000, "max": 1600, "typical": 1300},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 120, "time": 6, "moisture": 0.1, "required": True},
        },
        "mechanical": {
            "tensile_strength": 90,
            "flexural_modulus": 3800,
            "impact_strength": 5,
            "elongation": 10,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 130,
            "melting_point": 310,
        },
        "other": {
            "shrinkage": {"min": 0.5, "max": 1.0, "typical": 0.8},
            "water_absorption": 0.4,
        },
        "applications": ["LED housing", "Automotive sensors"],
        "trade_names": ["Amodel", "Genestar"],
    },
    
    "PPA_GF33": {
        "name_pl": "PPA + 33% włókno szklane",
        "name_en": "PPA GF33",
        "category": MaterialCategory.HIGH_PERFORMANCE,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.32,
            "Cp": 1250,
            "rho": 1450,
            "alpha": 1.8e-7,
        },
        "processing": {
            "melt_temp": {"min": 320, "max": 350, "typical": 335},
            "mold_temp": {"min": 130, "max": 170, "typical": 150},
            "ejection_temp": 155,
            "injection_pressure": {"min": 1100, "max": 1700, "typical": 1400},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 120, "time": 6, "moisture": 0.1, "required": True},
        },
        "mechanical": {
            "tensile_strength": 195,
            "flexural_modulus": 12000,
            "impact_strength": 10,
            "elongation": 2.5,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 290,
            "melting_point": 310,
        },
        "other": {
            "shrinkage": {"min": 0.15, "max": 0.35, "typical": 0.25},
            "water_absorption": 0.3,
        },
        "applications": ["Automotive powertrain", "High-temp connectors"],
        "trade_names": ["Amodel", "Zytel HTN"],
    },
    
    # =========================================================================
    # POLIWĘGLANY I BLENDY (Polycarbonates & Blends)
    # =========================================================================
    
    "PC": {
        "name_pl": "Poliwęglan",
        "name_en": "Polycarbonate",
        "category": MaterialCategory.ENGINEERING,
        "morphology": Morphology.AMORPHOUS,
        "crystalline": False,
        "thermal": {
            "k": 0.20,
            "Cp": 1200,
            "rho": 1200,
            "alpha": 1.4e-7,
        },
        "processing": {
            "melt_temp": {"min": 280, "max": 320, "typical": 300},
            "mold_temp": {"min": 80, "max": 120, "typical": 100},
            "ejection_temp": 120,
            "injection_pressure": {"min": 800, "max": 1400, "typical": 1100},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 120, "time": 4, "moisture": 0.02, "required": True},
        },
        "mechanical": {
            "tensile_strength": 65,
            "flexural_modulus": 2300,
            "impact_strength": 60,
            "elongation": 100,
            "hardness": "Rockwell M 70",
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 135,
            "glass_transition": 145,
            "vicat_softening": 148,
            "coefficient_thermal_expansion": 68,
        },
        "other": {
            "shrinkage": {"min": 0.5, "max": 0.7, "typical": 0.6},
            "water_absorption": 0.15,
            "density": 1.20,
        },
        "applications": [
            "Szyby",
            "Obudowy elektroniki",
            "Światła samochodowe",
            "CD/DVD",
            "Osłony maszyn",
        ],
        "advantages": [
            "Transparentność",
            "Najwyższa udarność wśród amorficznych",
            "Stabilność wymiarowa",
            "Samogasnący",
        ],
        "disadvantages": [
            "Wrażliwość na zarysowania",
            "Hydroliza w wysokich temp.",
            "Wrażliwość na rozpuszczalniki",
        ],
        "trade_names": ["Makrolon", "Lexan", "Calibre", "Tarflon"],
    },
    
    "PC_GF10": {
        "name_pl": "PC + 10% włókno szklane",
        "name_en": "PC GF10",
        "category": MaterialCategory.ENGINEERING,
        "morphology": Morphology.AMORPHOUS,
        "crystalline": False,
        "thermal": {
            "k": 0.22,
            "Cp": 1150,
            "rho": 1280,
            "alpha": 1.5e-7,
        },
        "processing": {
            "melt_temp": {"min": 290, "max": 320, "typical": 305},
            "mold_temp": {"min": 80, "max": 120, "typical": 100},
            "ejection_temp": 125,
            "injection_pressure": {"min": 900, "max": 1500, "typical": 1200},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 120, "time": 4, "moisture": 0.02, "required": True},
        },
        "mechanical": {
            "tensile_strength": 80,
            "flexural_modulus": 4000,
            "impact_strength": 15,
            "elongation": 4,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 140,
            "glass_transition": 145,
        },
        "other": {
            "shrinkage": {"min": 0.25, "max": 0.45, "typical": 0.35},
            "water_absorption": 0.12,
        },
        "applications": ["Obudowy", "Części strukturalne"],
        "trade_names": ["Makrolon", "Lexan"],
    },
    
    "PC_GF20": {
        "name_pl": "PC + 20% włókno szklane",
        "name_en": "PC GF20",
        "category": MaterialCategory.ENGINEERING,
        "morphology": Morphology.AMORPHOUS,
        "crystalline": False,
        "thermal": {
            "k": 0.24,
            "Cp": 1100,
            "rho": 1350,
            "alpha": 1.6e-7,
        },
        "processing": {
            "melt_temp": {"min": 295, "max": 325, "typical": 310},
            "mold_temp": {"min": 85, "max": 120, "typical": 102},
            "ejection_temp": 130,
            "injection_pressure": {"min": 1000, "max": 1600, "typical": 1300},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 120, "time": 4, "moisture": 0.02, "required": True},
        },
        "mechanical": {
            "tensile_strength": 100,
            "flexural_modulus": 5500,
            "impact_strength": 10,
            "elongation": 3,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 145,
            "glass_transition": 145,
        },
        "other": {
            "shrinkage": {"min": 0.15, "max": 0.35, "typical": 0.25},
            "water_absorption": 0.1,
        },
        "applications": ["Strukturalne", "Elektronika"],
        "trade_names": ["Makrolon", "Lexan"],
    },
    
    "PC_GF30": {
        "name_pl": "PC + 30% włókno szklane",
        "name_en": "PC GF30",
        "category": MaterialCategory.ENGINEERING,
        "morphology": Morphology.AMORPHOUS,
        "crystalline": False,
        "thermal": {
            "k": 0.26,
            "Cp": 1080,
            "rho": 1430,
            "alpha": 1.7e-7,
        },
        "processing": {
            "melt_temp": {"min": 300, "max": 330, "typical": 315},
            "mold_temp": {"min": 90, "max": 125, "typical": 107},
            "ejection_temp": 130,
            "injection_pressure": {"min": 1100, "max": 1700, "typical": 1400},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 120, "time": 4, "moisture": 0.02, "required": True},
        },
        "mechanical": {
            "tensile_strength": 120,
            "flexural_modulus": 7500,
            "impact_strength": 8,
            "elongation": 2,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 150,
            "glass_transition": 145,
        },
        "other": {
            "shrinkage": {"min": 0.1, "max": 0.3, "typical": 0.2},
            "water_absorption": 0.08,
        },
        "applications": ["High-stiffness parts", "Metal replacement"],
        "trade_names": ["Makrolon", "Lexan"],
    },
    
    "PC_ABS": {
        "name_pl": "PC/ABS blend",
        "name_en": "PC/ABS",
        "category": MaterialCategory.ENGINEERING,
        "morphology": Morphology.AMORPHOUS,
        "crystalline": False,
        "thermal": {
            "k": 0.19,
            "Cp": 1350,
            "rho": 1130,
            "alpha": 1.2e-7,
        },
        "processing": {
            "melt_temp": {"min": 250, "max": 280, "typical": 265},
            "mold_temp": {"min": 60, "max": 90, "typical": 75},
            "ejection_temp": 100,
            "injection_pressure": {"min": 800, "max": 1400, "typical": 1100},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 100, "time": 4, "moisture": 0.05, "required": True},
        },
        "mechanical": {
            "tensile_strength": 55,
            "flexural_modulus": 2200,
            "impact_strength": 40,
            "elongation": 80,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 105,
            "glass_transition": 125,
        },
        "other": {
            "shrinkage": {"min": 0.5, "max": 0.7, "typical": 0.6},
            "water_absorption": 0.12,
        },
        "applications": ["Wnętrza samochodowe", "Obudowy", "Elektronika", "Laptopy"],
        "advantages": ["Łatwiejsze przetwórstwo niż PC", "Dobra udarność niskotemperaturowa"],
        "trade_names": ["Bayblend", "Cycoloy", "Pulse"],
    },
    
    "PC_ABS_GF20": {
        "name_pl": "PC/ABS + 20% włókno szklane",
        "name_en": "PC/ABS GF20",
        "category": MaterialCategory.ENGINEERING,
        "morphology": Morphology.AMORPHOUS,
        "crystalline": False,
        "thermal": {
            "k": 0.24,
            "Cp": 1200,
            "rho": 1300,
            "alpha": 1.5e-7,
        },
        "processing": {
            "melt_temp": {"min": 260, "max": 290, "typical": 275},
            "mold_temp": {"min": 70, "max": 100, "typical": 85},
            "ejection_temp": 110,
            "injection_pressure": {"min": 900, "max": 1500, "typical": 1200},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 100, "time": 4, "moisture": 0.05, "required": True},
        },
        "mechanical": {
            "tensile_strength": 90,
            "flexural_modulus": 5000,
            "impact_strength": 12,
            "elongation": 3,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 125,
            "glass_transition": 125,
        },
        "other": {
            "shrinkage": {"min": 0.2, "max": 0.4, "typical": 0.3},
            "water_absorption": 0.1,
        },
        "applications": ["Strukturalne automotive", "Obudowy wzmocnione"],
        "trade_names": ["Bayblend", "Cycoloy"],
    },
    
    "PC_PBT": {
        "name_pl": "PC/PBT blend",
        "name_en": "PC/PBT",
        "category": MaterialCategory.ENGINEERING,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.21,
            "Cp": 1250,
            "rho": 1220,
            "alpha": 1.4e-7,
        },
        "processing": {
            "melt_temp": {"min": 250, "max": 280, "typical": 265},
            "mold_temp": {"min": 60, "max": 90, "typical": 75},
            "ejection_temp": 110,
            "injection_pressure": {"min": 800, "max": 1400, "typical": 1100},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 110, "time": 4, "moisture": 0.02, "required": True},
        },
        "mechanical": {
            "tensile_strength": 55,
            "flexural_modulus": 2100,
            "impact_strength": 50,
            "elongation": 100,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 110,
            "melting_point": 225,
        },
        "other": {
            "shrinkage": {"min": 0.8, "max": 1.2, "typical": 1.0},
            "water_absorption": 0.1,
        },
        "applications": ["Zderzaki", "Zewnętrzne części auto", "Panele"],
        "advantages": ["Odporność chemiczna", "Malowanie online"],
        "trade_names": ["Xenoy", "Makroblend"],
    },
    
    "PC_ASA": {
        "name_pl": "PC/ASA blend",
        "name_en": "PC/ASA",
        "category": MaterialCategory.ENGINEERING,
        "morphology": Morphology.AMORPHOUS,
        "crystalline": False,
        "thermal": {
            "k": 0.19,
            "Cp": 1350,
            "rho": 1130,
            "alpha": 1.2e-7,
        },
        "processing": {
            "melt_temp": {"min": 255, "max": 285, "typical": 270},
            "mold_temp": {"min": 60, "max": 95, "typical": 77},
            "ejection_temp": 95,
            "injection_pressure": {"min": 800, "max": 1400, "typical": 1100},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 100, "time": 4, "moisture": 0.05, "required": True},
        },
        "mechanical": {
            "tensile_strength": 52,
            "flexural_modulus": 2300,
            "impact_strength": 35,
            "elongation": 60,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 100,
            "glass_transition": 120,
        },
        "other": {
            "shrinkage": {"min": 0.5, "max": 0.7, "typical": 0.6},
            "water_absorption": 0.12,
        },
        "applications": ["Zewnętrzne części auto", "Outdoor applications"],
        "advantages": ["Odporność na UV", "Stabilność koloru"],
        "trade_names": ["Luran SC", "Geloy"],
    },
    
    # =========================================================================
    # ACETALE (Polyacetals / POM)
    # =========================================================================
    
    "POM": {
        "name_pl": "Polioksymetylen (Acetal)",
        "name_en": "POM / Acetal",
        "category": MaterialCategory.ENGINEERING,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.23,
            "Cp": 1500,
            "rho": 1410,
            "alpha": 1.1e-7,
        },
        "processing": {
            "melt_temp": {"min": 190, "max": 220, "typical": 205},
            "mold_temp": {"min": 70, "max": 100, "typical": 85},
            "ejection_temp": 100,
            "injection_pressure": {"min": 800, "max": 1400, "typical": 1100},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 80, "time": 2, "moisture": 0.2, "required": False},
        },
        "mechanical": {
            "tensile_strength": 70,
            "flexural_modulus": 2800,
            "impact_strength": 8,
            "elongation": 25,
            "hardness": "Rockwell M 94",
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 110,
            "melting_point": 165,
            "glass_transition": -60,
        },
        "other": {
            "shrinkage": {"min": 1.5, "max": 2.5, "typical": 2.0},
            "water_absorption": 0.2,
            "density": 1.41,
        },
        "applications": [
            "Koła zębate",
            "Łożyska",
            "Elementy precyzyjne",
            "Zawory",
            "Zamki",
            "Zawiasy",
        ],
        "advantages": [
            "Wysoka sztywność",
            "Niski współczynnik tarcia",
            "Stabilność wymiarowa",
            "Odporność na zmęczenie",
        ],
        "disadvantages": [
            "Wrażliwość na kwasy i zasady",
            "Palność",
            "Emisja formaldehydu",
        ],
        "trade_names": ["Delrin", "Hostaform", "Ultraform", "Kepital", "Tenac"],
    },
    
    "POM_GF20": {
        "name_pl": "POM + 20% włókno szklane",
        "name_en": "POM GF20",
        "category": MaterialCategory.ENGINEERING,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.27,
            "Cp": 1350,
            "rho": 1560,
            "alpha": 1.3e-7,
        },
        "processing": {
            "melt_temp": {"min": 195, "max": 225, "typical": 210},
            "mold_temp": {"min": 80, "max": 110, "typical": 95},
            "ejection_temp": 105,
            "injection_pressure": {"min": 900, "max": 1500, "typical": 1200},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 80, "time": 3, "moisture": 0.15, "required": False},
        },
        "mechanical": {
            "tensile_strength": 100,
            "flexural_modulus": 6500,
            "impact_strength": 5,
            "elongation": 3,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 155,
            "melting_point": 165,
        },
        "other": {
            "shrinkage": {"min": 0.5, "max": 1.0, "typical": 0.8},
            "water_absorption": 0.15,
        },
        "applications": ["Wysokoobciążone koła zębate", "Precyzyjne elementy"],
        "trade_names": ["Hostaform", "Ultraform"],
    },
    
    "POM_GF30": {
        "name_pl": "POM + 30% włókno szklane",
        "name_en": "POM GF30",
        "category": MaterialCategory.ENGINEERING,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.30,
            "Cp": 1250,
            "rho": 1650,
            "alpha": 1.5e-7,
        },
        "processing": {
            "melt_temp": {"min": 200, "max": 230, "typical": 215},
            "mold_temp": {"min": 85, "max": 115, "typical": 100},
            "ejection_temp": 110,
            "injection_pressure": {"min": 1000, "max": 1600, "typical": 1300},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 80, "time": 3, "moisture": 0.12, "required": False},
        },
        "mechanical": {
            "tensile_strength": 120,
            "flexural_modulus": 9000,
            "impact_strength": 4,
            "elongation": 2,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 160,
            "melting_point": 165,
        },
        "other": {
            "shrinkage": {"min": 0.3, "max": 0.7, "typical": 0.5},
            "water_absorption": 0.12,
        },
        "applications": ["Metal replacement", "High-stiffness gears"],
        "trade_names": ["Hostaform", "Ultraform"],
    },
    
    # =========================================================================
    # PVC (Polyvinyl Chloride)
    # =========================================================================
    
    "PVC_RIGID": {
        "name_pl": "PVC sztywny",
        "name_en": "Rigid PVC (PVC-U)",
        "category": MaterialCategory.COMMODITY,
        "morphology": Morphology.AMORPHOUS,
        "crystalline": False,
        "thermal": {
            "k": 0.16,
            "Cp": 1000,
            "rho": 1400,
            "alpha": 1.1e-7,
        },
        "processing": {
            "melt_temp": {"min": 170, "max": 210, "typical": 190},
            "mold_temp": {"min": 30, "max": 60, "typical": 45},
            "ejection_temp": 70,
            "injection_pressure": {"min": 800, "max": 1400, "typical": 1100},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 70, "time": 2, "moisture": 0.1, "required": False},
        },
        "mechanical": {
            "tensile_strength": 50,
            "flexural_modulus": 3000,
            "impact_strength": 3,
            "elongation": 30,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 70,
            "glass_transition": 80,
        },
        "other": {
            "shrinkage": {"min": 0.2, "max": 0.6, "typical": 0.4},
            "water_absorption": 0.05,
        },
        "applications": ["Rury", "Profile okienne", "Opakowania", "Karty kredytowe"],
        "advantages": ["Samogasnący", "Niska cena", "Odporność chemiczna"],
        "disadvantages": ["Wąskie okno przetwórcze", "HCl przy degradacji"],
        "trade_names": ["Vestolit", "Geon", "Vinnolit"],
    },
    
    "PVC_FLEXIBLE": {
        "name_pl": "PVC miękki",
        "name_en": "Flexible PVC (PVC-P)",
        "category": MaterialCategory.COMMODITY,
        "morphology": Morphology.AMORPHOUS,
        "crystalline": False,
        "thermal": {
            "k": 0.14,
            "Cp": 1200,
            "rho": 1250,
            "alpha": 9.3e-8,
        },
        "processing": {
            "melt_temp": {"min": 160, "max": 200, "typical": 180},
            "mold_temp": {"min": 20, "max": 50, "typical": 35},
            "ejection_temp": 55,
            "injection_pressure": {"min": 600, "max": 1200, "typical": 900},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 70, "time": 2, "moisture": 0.1, "required": False},
        },
        "mechanical": {
            "tensile_strength": 15,
            "flexural_modulus": 20,
            "elongation": 300,
        },
        "thermal_mechanical": {
            "glass_transition": -20,
        },
        "other": {
            "shrinkage": {"min": 1.0, "max": 2.0, "typical": 1.5},
            "water_absorption": 0.1,
        },
        "applications": ["Węże", "Izolacja kabli", "Folie", "Uszczelki"],
        "trade_names": ["Vestolit", "Geon"],
    },
    
    "CPVC": {
        "name_pl": "Chlorowany PVC",
        "name_en": "CPVC",
        "category": MaterialCategory.ENGINEERING,
        "morphology": Morphology.AMORPHOUS,
        "crystalline": False,
        "thermal": {
            "k": 0.14,
            "Cp": 1100,
            "rho": 1550,
            "alpha": 8.2e-8,
        },
        "processing": {
            "melt_temp": {"min": 190, "max": 230, "typical": 210},
            "mold_temp": {"min": 40, "max": 80, "typical": 60},
            "ejection_temp": 85,
            "injection_pressure": {"min": 900, "max": 1500, "typical": 1200},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 80, "time": 2, "moisture": 0.1, "required": False},
        },
        "mechanical": {
            "tensile_strength": 55,
            "flexural_modulus": 3200,
            "impact_strength": 3,
            "elongation": 20,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 100,
            "glass_transition": 100,
        },
        "other": {
            "shrinkage": {"min": 0.3, "max": 0.7, "typical": 0.5},
            "water_absorption": 0.04,
        },
        "applications": ["Rury gorącej wody", "Przemysł chemiczny"],
        "advantages": ["Wyższa odporność termiczna niż PVC"],
        "trade_names": ["Corzan", "TempRite"],
    },
    
    # =========================================================================
    # POLIESTRY (Polyesters)
    # =========================================================================
    
    "PET": {
        "name_pl": "Politereftalan etylenu",
        "name_en": "PET",
        "category": MaterialCategory.ENGINEERING,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.24,
            "Cp": 1200,
            "rho": 1370,
            "alpha": 1.5e-7,
        },
        "processing": {
            "melt_temp": {"min": 260, "max": 290, "typical": 275},
            "mold_temp": {"min": 20, "max": 140, "typical": 80},
            "ejection_temp": 100,
            "injection_pressure": {"min": 800, "max": 1400, "typical": 1100},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 140, "time": 4, "moisture": 0.02, "required": True},
        },
        "mechanical": {
            "tensile_strength": 80,
            "flexural_modulus": 2800,
            "impact_strength": 3,
            "elongation": 70,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 70,
            "melting_point": 255,
            "glass_transition": 75,
        },
        "other": {
            "shrinkage": {"min": 1.2, "max": 2.5, "typical": 1.8},
            "water_absorption": 0.2,
        },
        "applications": ["Butelki", "Folie", "Włókna", "Części techniczne"],
        "advantages": ["Recyklowalność", "Barierowość", "Transparentność"],
        "trade_names": ["Rynite", "Arnite"],
    },
    
    "PET_GF30": {
        "name_pl": "PET + 30% włókno szklane",
        "name_en": "PET GF30",
        "category": MaterialCategory.ENGINEERING,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.30,
            "Cp": 1100,
            "rho": 1560,
            "alpha": 1.7e-7,
        },
        "processing": {
            "melt_temp": {"min": 270, "max": 300, "typical": 285},
            "mold_temp": {"min": 100, "max": 140, "typical": 120},
            "ejection_temp": 110,
            "injection_pressure": {"min": 1000, "max": 1600, "typical": 1300},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 140, "time": 4, "moisture": 0.02, "required": True},
        },
        "mechanical": {
            "tensile_strength": 150,
            "flexural_modulus": 9500,
            "impact_strength": 8,
            "elongation": 2,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 220,
            "melting_point": 255,
        },
        "other": {
            "shrinkage": {"min": 0.2, "max": 0.4, "typical": 0.3},
            "water_absorption": 0.1,
        },
        "applications": ["Structural parts", "Electrical connectors"],
        "trade_names": ["Rynite", "Arnite"],
    },
    
    "PETG": {
        "name_pl": "PET modyfikowany glikolem",
        "name_en": "PETG",
        "category": MaterialCategory.ENGINEERING,
        "morphology": Morphology.AMORPHOUS,
        "crystalline": False,
        "thermal": {
            "k": 0.20,
            "Cp": 1300,
            "rho": 1270,
            "alpha": 1.2e-7,
        },
        "processing": {
            "melt_temp": {"min": 230, "max": 270, "typical": 250},
            "mold_temp": {"min": 20, "max": 70, "typical": 45},
            "ejection_temp": 80,
            "injection_pressure": {"min": 700, "max": 1300, "typical": 1000},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 70, "time": 4, "moisture": 0.02, "required": True},
        },
        "mechanical": {
            "tensile_strength": 50,
            "flexural_modulus": 2000,
            "impact_strength": 10,
            "elongation": 100,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 70,
            "glass_transition": 80,
        },
        "other": {
            "shrinkage": {"min": 0.3, "max": 0.7, "typical": 0.5},
            "water_absorption": 0.2,
        },
        "applications": ["Opakowania transparentne", "POS displays", "3D printing", "Karty"],
        "advantages": ["Transparentność", "Łatwe przetwórstwo", "Nie krystalizuje"],
        "trade_names": ["Eastar", "Skygreen", "Spectar"],
    },
    
    "PBT": {
        "name_pl": "Politereftalan butylenu",
        "name_en": "PBT",
        "category": MaterialCategory.ENGINEERING,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.21,
            "Cp": 1200,
            "rho": 1310,
            "alpha": 1.3e-7,
        },
        "processing": {
            "melt_temp": {"min": 240, "max": 270, "typical": 255},
            "mold_temp": {"min": 40, "max": 80, "typical": 60},
            "ejection_temp": 100,
            "injection_pressure": {"min": 800, "max": 1400, "typical": 1100},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 120, "time": 4, "moisture": 0.02, "required": True},
        },
        "mechanical": {
            "tensile_strength": 55,
            "flexural_modulus": 2500,
            "impact_strength": 5,
            "elongation": 50,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 60,
            "melting_point": 225,
            "glass_transition": 50,
        },
        "other": {
            "shrinkage": {"min": 1.5, "max": 2.2, "typical": 1.8},
            "water_absorption": 0.1,
        },
        "applications": ["Złącza elektryczne", "Obudowy", "Automotive", "Przekaźniki"],
        "advantages": ["Szybka krystalizacja", "Krótkie cykle", "Odporność chemiczna"],
        "trade_names": ["Ultradur", "Crastin", "Valox", "Celanex"],
    },
    
    "PBT_GF15": {
        "name_pl": "PBT + 15% włókno szklane",
        "name_en": "PBT GF15",
        "category": MaterialCategory.ENGINEERING,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.24,
            "Cp": 1150,
            "rho": 1430,
            "alpha": 1.5e-7,
        },
        "processing": {
            "melt_temp": {"min": 250, "max": 275, "typical": 262},
            "mold_temp": {"min": 50, "max": 90, "typical": 70},
            "ejection_temp": 105,
            "injection_pressure": {"min": 900, "max": 1500, "typical": 1200},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 120, "time": 4, "moisture": 0.02, "required": True},
        },
        "mechanical": {
            "tensile_strength": 90,
            "flexural_modulus": 5500,
            "impact_strength": 6,
            "elongation": 3,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 200,
            "melting_point": 225,
        },
        "other": {
            "shrinkage": {"min": 0.4, "max": 0.8, "typical": 0.6},
            "water_absorption": 0.08,
        },
        "applications": ["Złącza", "Obudowy lamp"],
        "trade_names": ["Ultradur", "Crastin"],
    },
    
    "PBT_GF30": {
        "name_pl": "PBT + 30% włókno szklane",
        "name_en": "PBT GF30",
        "category": MaterialCategory.ENGINEERING,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.28,
            "Cp": 1100,
            "rho": 1530,
            "alpha": 1.7e-7,
        },
        "processing": {
            "melt_temp": {"min": 255, "max": 280, "typical": 267},
            "mold_temp": {"min": 60, "max": 100, "typical": 80},
            "ejection_temp": 110,
            "injection_pressure": {"min": 1000, "max": 1600, "typical": 1300},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 120, "time": 4, "moisture": 0.02, "required": True},
        },
        "mechanical": {
            "tensile_strength": 130,
            "flexural_modulus": 9000,
            "impact_strength": 8,
            "elongation": 2,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 210,
            "melting_point": 225,
        },
        "other": {
            "shrinkage": {"min": 0.3, "max": 0.5, "typical": 0.4},
            "water_absorption": 0.06,
        },
        "applications": ["Structural automotive", "Electrical housings"],
        "trade_names": ["Ultradur B4300G6", "Crastin"],
    },
    
    "PCT_GF30": {
        "name_pl": "PCT + 30% włókno szklane",
        "name_en": "PCT GF30",
        "category": MaterialCategory.ENGINEERING,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.28,
            "Cp": 1050,
            "rho": 1470,
            "alpha": 1.8e-7,
        },
        "processing": {
            "melt_temp": {"min": 285, "max": 315, "typical": 300},
            "mold_temp": {"min": 100, "max": 140, "typical": 120},
            "ejection_temp": 130,
            "injection_pressure": {"min": 1000, "max": 1600, "typical": 1300},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 140, "time": 4, "moisture": 0.02, "required": True},
        },
        "mechanical": {
            "tensile_strength": 140,
            "flexural_modulus": 10000,
            "impact_strength": 7,
            "elongation": 2,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 250,
            "melting_point": 285,
        },
        "other": {
            "shrinkage": {"min": 0.2, "max": 0.4, "typical": 0.3},
            "water_absorption": 0.05,
        },
        "applications": ["High-temp connectors", "SMT components"],
        "advantages": ["Wyższa HDT niż PBT", "Reflow soldering"],
        "trade_names": ["Thermx"],
    },
    
    # =========================================================================
    # AKRYLE (Acrylics)
    # =========================================================================
    
    "PMMA": {
        "name_pl": "Polimetakrylan metylu",
        "name_en": "PMMA / Acrylic",
        "category": MaterialCategory.ENGINEERING,
        "morphology": Morphology.AMORPHOUS,
        "crystalline": False,
        "thermal": {
            "k": 0.18,
            "Cp": 1450,
            "rho": 1180,
            "alpha": 1.1e-7,
        },
        "processing": {
            "melt_temp": {"min": 220, "max": 260, "typical": 240},
            "mold_temp": {"min": 50, "max": 80, "typical": 65},
            "ejection_temp": 85,
            "injection_pressure": {"min": 800, "max": 1400, "typical": 1100},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 80, "time": 4, "moisture": 0.1, "required": True},
        },
        "mechanical": {
            "tensile_strength": 70,
            "flexural_modulus": 3000,
            "impact_strength": 2,
            "elongation": 5,
            "hardness": "Rockwell M 95",
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 95,
            "glass_transition": 105,
            "vicat_softening": 100,
        },
        "other": {
            "shrinkage": {"min": 0.3, "max": 0.7, "typical": 0.5},
            "water_absorption": 0.3,
            "light_transmission": 92,
        },
        "applications": ["Światła samochodowe", "Szyby", "Displays", "Optyka", "Soczewki"],
        "advantages": ["Transparentność 92%", "Odporność na UV", "Twardość powierzchni"],
        "disadvantages": ["Kruchość", "Wrażliwość na rozpuszczalniki"],
        "trade_names": ["Plexiglas", "Altuglas", "Lucite", "Perspex"],
    },
    
    "PMMA_HI": {
        "name_pl": "PMMA wysokoudarowy",
        "name_en": "High Impact PMMA",
        "category": MaterialCategory.ENGINEERING,
        "morphology": Morphology.AMORPHOUS,
        "crystalline": False,
        "thermal": {
            "k": 0.17,
            "Cp": 1500,
            "rho": 1170,
            "alpha": 9.7e-8,
        },
        "processing": {
            "melt_temp": {"min": 225, "max": 265, "typical": 245},
            "mold_temp": {"min": 45, "max": 75, "typical": 60},
            "ejection_temp": 80,
            "injection_pressure": {"min": 800, "max": 1400, "typical": 1100},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 80, "time": 4, "moisture": 0.1, "required": True},
        },
        "mechanical": {
            "tensile_strength": 50,
            "flexural_modulus": 2400,
            "impact_strength": 5,
            "elongation": 15,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 90,
            "glass_transition": 100,
        },
        "other": {
            "shrinkage": {"min": 0.3, "max": 0.7, "typical": 0.5},
            "water_absorption": 0.3,
        },
        "applications": ["Obudowy podświetlane", "Displays zewnętrzne"],
        "trade_names": ["Plexiglas HI", "Altuglas HT"],
    },
    
    # =========================================================================
    # PPO/PPE (Polyphenylene Oxide/Ether)
    # =========================================================================
    
    "PPO": {
        "name_pl": "Polifenylenoeter modyfikowany",
        "name_en": "Modified PPO/PPE",
        "category": MaterialCategory.ENGINEERING,
        "morphology": Morphology.AMORPHOUS,
        "crystalline": False,
        "thermal": {
            "k": 0.22,
            "Cp": 1350,
            "rho": 1060,
            "alpha": 1.5e-7,
        },
        "processing": {
            "melt_temp": {"min": 260, "max": 300, "typical": 280},
            "mold_temp": {"min": 60, "max": 100, "typical": 80},
            "ejection_temp": 110,
            "injection_pressure": {"min": 800, "max": 1400, "typical": 1100},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 100, "time": 3, "moisture": 0.05, "required": True},
        },
        "mechanical": {
            "tensile_strength": 55,
            "flexural_modulus": 2500,
            "impact_strength": 15,
            "elongation": 50,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 115,
            "glass_transition": 145,
        },
        "other": {
            "shrinkage": {"min": 0.5, "max": 0.7, "typical": 0.6},
            "water_absorption": 0.06,
        },
        "applications": ["Pompy", "Obudowy", "Automotive interior", "Elektronika"],
        "advantages": ["Niska absorpcja wilgoci", "Stabilność wymiarowa", "Właściwości elektryczne"],
        "trade_names": ["Noryl"],
    },
    
    "PPO_GF30": {
        "name_pl": "PPO + 30% włókno szklane",
        "name_en": "PPO GF30",
        "category": MaterialCategory.ENGINEERING,
        "morphology": Morphology.AMORPHOUS,
        "crystalline": False,
        "thermal": {
            "k": 0.28,
            "Cp": 1150,
            "rho": 1300,
            "alpha": 1.9e-7,
        },
        "processing": {
            "melt_temp": {"min": 280, "max": 320, "typical": 300},
            "mold_temp": {"min": 80, "max": 120, "typical": 100},
            "ejection_temp": 125,
            "injection_pressure": {"min": 1000, "max": 1600, "typical": 1300},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 100, "time": 4, "moisture": 0.05, "required": True},
        },
        "mechanical": {
            "tensile_strength": 100,
            "flexural_modulus": 7500,
            "impact_strength": 8,
            "elongation": 3,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 145,
            "glass_transition": 145,
        },
        "other": {
            "shrinkage": {"min": 0.15, "max": 0.35, "typical": 0.25},
            "water_absorption": 0.05,
        },
        "applications": ["Structural parts", "Pump impellers"],
        "trade_names": ["Noryl GFN"],
    },
    
    # =========================================================================
    # WYSOKOWYDAJNE - PPS (Polyphenylene Sulfide)
    # =========================================================================
    
    "PPS": {
        "name_pl": "Polisiarczek fenylenu",
        "name_en": "PPS",
        "category": MaterialCategory.HIGH_PERFORMANCE,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.30,
            "Cp": 1100,
            "rho": 1350,
            "alpha": 2.0e-7,
        },
        "processing": {
            "melt_temp": {"min": 290, "max": 330, "typical": 310},
            "mold_temp": {"min": 120, "max": 150, "typical": 135},
            "ejection_temp": 140,
            "injection_pressure": {"min": 800, "max": 1400, "typical": 1100},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 140, "time": 4, "moisture": 0.02, "required": True},
        },
        "mechanical": {
            "tensile_strength": 80,
            "flexural_modulus": 3800,
            "impact_strength": 2,
            "elongation": 3,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 135,
            "melting_point": 285,
            "glass_transition": 90,
        },
        "other": {
            "shrinkage": {"min": 0.8, "max": 1.2, "typical": 1.0},
            "water_absorption": 0.02,
        },
        "applications": ["Elektronika", "Automotive under-hood", "Przemysł chemiczny"],
        "advantages": ["Odporność chemiczna", "Odporność termiczna", "Samogasnący"],
        "disadvantages": ["Kruchość unfilled", "Wysoka cena"],
        "trade_names": ["Ryton", "Fortron", "Torelina"],
    },
    
    "PPS_GF30": {
        "name_pl": "PPS + 30% włókno szklane",
        "name_en": "PPS GF30",
        "category": MaterialCategory.HIGH_PERFORMANCE,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.28,
            "Cp": 1050,
            "rho": 1550,
            "alpha": 1.7e-7,
        },
        "processing": {
            "melt_temp": {"min": 300, "max": 340, "typical": 320},
            "mold_temp": {"min": 125, "max": 155, "typical": 140},
            "ejection_temp": 145,
            "injection_pressure": {"min": 900, "max": 1500, "typical": 1200},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 140, "time": 4, "moisture": 0.02, "required": True},
        },
        "mechanical": {
            "tensile_strength": 145,
            "flexural_modulus": 11000,
            "impact_strength": 5,
            "elongation": 1.5,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 260,
            "melting_point": 285,
        },
        "other": {
            "shrinkage": {"min": 0.3, "max": 0.5, "typical": 0.4},
            "water_absorption": 0.02,
        },
        "applications": ["Pump impellers", "Electrical connectors", "Under-hood"],
        "trade_names": ["Ryton", "Fortron"],
    },
    
    "PPS_GF40": {
        "name_pl": "PPS + 40% włókno szklane",
        "name_en": "PPS GF40",
        "category": MaterialCategory.HIGH_PERFORMANCE,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.30,
            "Cp": 1000,
            "rho": 1650,
            "alpha": 1.8e-7,
        },
        "processing": {
            "melt_temp": {"min": 310, "max": 345, "typical": 328},
            "mold_temp": {"min": 130, "max": 160, "typical": 145},
            "ejection_temp": 150,
            "injection_pressure": {"min": 1000, "max": 1600, "typical": 1300},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 140, "time": 5, "moisture": 0.02, "required": True},
        },
        "mechanical": {
            "tensile_strength": 170,
            "flexural_modulus": 14000,
            "impact_strength": 6,
            "elongation": 1.2,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 265,
            "melting_point": 285,
        },
        "other": {
            "shrinkage": {"min": 0.2, "max": 0.4, "typical": 0.3},
            "water_absorption": 0.02,
        },
        "applications": ["Structural automotive", "Electrical housings"],
        "trade_names": ["Ryton R-4", "Fortron 1140L4"],
    },
    
    # =========================================================================
    # WYSOKOWYDAJNE - POLYSULFONES
    # =========================================================================
    
    "PSU": {
        "name_pl": "Polisulfon",
        "name_en": "PSU (Polysulfone)",
        "category": MaterialCategory.HIGH_PERFORMANCE,
        "morphology": Morphology.AMORPHOUS,
        "crystalline": False,
        "thermal": {
            "k": 0.26,
            "Cp": 1300,
            "rho": 1240,
            "alpha": 1.6e-7,
        },
        "processing": {
            "melt_temp": {"min": 340, "max": 380, "typical": 360},
            "mold_temp": {"min": 100, "max": 160, "typical": 130},
            "ejection_temp": 160,
            "injection_pressure": {"min": 800, "max": 1400, "typical": 1100},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 120, "time": 4, "moisture": 0.1, "required": True},
        },
        "mechanical": {
            "tensile_strength": 70,
            "flexural_modulus": 2700,
            "impact_strength": 7,
            "elongation": 50,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 175,
            "glass_transition": 185,
        },
        "other": {
            "shrinkage": {"min": 0.5, "max": 0.9, "typical": 0.7},
            "water_absorption": 0.3,
        },
        "applications": ["Medyczne", "Membrany", "Automotive electrical"],
        "advantages": ["Transparentność", "Stabilność hydrolityczna", "Autoklawowalność"],
        "trade_names": ["Udel"],
    },
    
    "PES": {
        "name_pl": "Polietersulfon",
        "name_en": "PES (PESU)",
        "category": MaterialCategory.HIGH_PERFORMANCE,
        "morphology": Morphology.AMORPHOUS,
        "crystalline": False,
        "thermal": {
            "k": 0.18,
            "Cp": 1200,
            "rho": 1370,
            "alpha": 1.1e-7,
        },
        "processing": {
            "melt_temp": {"min": 350, "max": 390, "typical": 370},
            "mold_temp": {"min": 120, "max": 170, "typical": 145},
            "ejection_temp": 170,
            "injection_pressure": {"min": 900, "max": 1500, "typical": 1200},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 150, "time": 4, "moisture": 0.1, "required": True},
        },
        "mechanical": {
            "tensile_strength": 85,
            "flexural_modulus": 2800,
            "impact_strength": 8,
            "elongation": 40,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 200,
            "glass_transition": 220,
        },
        "other": {
            "shrinkage": {"min": 0.4, "max": 0.8, "typical": 0.6},
            "water_absorption": 0.4,
        },
        "applications": ["Membrany", "Medyczne", "Lotnictwo"],
        "trade_names": ["Veradel", "Ultrason E"],
    },
    
    "PPSU": {
        "name_pl": "Polifenylosulfon",
        "name_en": "PPSU",
        "category": MaterialCategory.HIGH_PERFORMANCE,
        "morphology": Morphology.AMORPHOUS,
        "crystalline": False,
        "thermal": {
            "k": 0.30,
            "Cp": 1200,
            "rho": 1290,
            "alpha": 1.9e-7,
        },
        "processing": {
            "melt_temp": {"min": 360, "max": 400, "typical": 380},
            "mold_temp": {"min": 130, "max": 175, "typical": 152},
            "ejection_temp": 175,
            "injection_pressure": {"min": 900, "max": 1500, "typical": 1200},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 150, "time": 4, "moisture": 0.1, "required": True},
        },
        "mechanical": {
            "tensile_strength": 70,
            "flexural_modulus": 2400,
            "impact_strength": 65,
            "elongation": 60,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 205,
            "glass_transition": 220,
        },
        "other": {
            "shrinkage": {"min": 0.5, "max": 0.9, "typical": 0.7},
            "water_absorption": 0.3,
        },
        "applications": ["Instrumenty chirurgiczne", "Lotnictwo", "Tace sterylizacyjne"],
        "advantages": ["Najwyższa udarność wśród PSU", "Autoklawowalność", "Odporność chemiczna"],
        "trade_names": ["Radel"],
    },
    
    # =========================================================================
    # WYSOKOWYDAJNE - PEEK Family
    # =========================================================================
    
    "PEEK": {
        "name_pl": "Polieteroeteroketon",
        "name_en": "PEEK",
        "category": MaterialCategory.HIGH_PERFORMANCE,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.25,
            "Cp": 1340,
            "rho": 1300,
            "alpha": 1.4e-7,
        },
        "processing": {
            "melt_temp": {"min": 360, "max": 400, "typical": 380},
            "mold_temp": {"min": 150, "max": 190, "typical": 170},
            "ejection_temp": 200,
            "injection_pressure": {"min": 800, "max": 1400, "typical": 1100},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 150, "time": 4, "moisture": 0.02, "required": True},
        },
        "mechanical": {
            "tensile_strength": 100,
            "flexural_modulus": 4000,
            "impact_strength": 8,
            "elongation": 30,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 160,
            "melting_point": 343,
            "glass_transition": 143,
        },
        "other": {
            "shrinkage": {"min": 1.0, "max": 1.4, "typical": 1.2},
            "water_absorption": 0.1,
        },
        "applications": ["Aerospace", "Implanty medyczne", "Automotive high-temp", "Oil&Gas"],
        "advantages": ["Najwyższa wydajność", "Odporność chemiczna", "Biokompatybilność"],
        "disadvantages": ["Bardzo wysoka cena", "Wysokie temperatury przetwórstwa"],
        "trade_names": ["Victrex PEEK", "KetaSpire", "VESTAKEEP"],
    },
    
    "PEEK_GF30": {
        "name_pl": "PEEK + 30% włókno szklane",
        "name_en": "PEEK GF30",
        "category": MaterialCategory.HIGH_PERFORMANCE,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.32,
            "Cp": 1150,
            "rho": 1510,
            "alpha": 1.8e-7,
        },
        "processing": {
            "melt_temp": {"min": 370, "max": 410, "typical": 390},
            "mold_temp": {"min": 160, "max": 200, "typical": 180},
            "ejection_temp": 180,
            "injection_pressure": {"min": 900, "max": 1500, "typical": 1200},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 150, "time": 5, "moisture": 0.02, "required": True},
        },
        "mechanical": {
            "tensile_strength": 155,
            "flexural_modulus": 11000,
            "impact_strength": 6,
            "elongation": 2,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 315,
            "melting_point": 343,
        },
        "other": {
            "shrinkage": {"min": 0.2, "max": 0.4, "typical": 0.3},
            "water_absorption": 0.08,
        },
        "applications": ["Aerospace structural", "Pump components"],
        "trade_names": ["Victrex 450GL30", "KetaSpire"],
    },
    
    "PEEK_CF30": {
        "name_pl": "PEEK + 30% włókno węglowe",
        "name_en": "PEEK CF30",
        "category": MaterialCategory.HIGH_PERFORMANCE,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.55,
            "Cp": 1100,
            "rho": 1430,
            "alpha": 3.5e-7,
        },
        "processing": {
            "melt_temp": {"min": 375, "max": 415, "typical": 395},
            "mold_temp": {"min": 165, "max": 200, "typical": 182},
            "ejection_temp": 185,
            "injection_pressure": {"min": 900, "max": 1500, "typical": 1200},
            "back_pressure": {"min": 40, "max": 120, "typical": 80},
            "drying": {"temp": 150, "time": 5, "moisture": 0.02, "required": True},
        },
        "mechanical": {
            "tensile_strength": 210,
            "flexural_modulus": 21000,
            "impact_strength": 4,
            "elongation": 1.5,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 320,
            "melting_point": 343,
        },
        "other": {
            "shrinkage": {"min": 0.1, "max": 0.3, "typical": 0.2},
            "water_absorption": 0.06,
        },
        "applications": ["Aerospace primary", "Racing", "Metal replacement"],
        "advantages": ["Najwyższa sztywność", "Przewodność cieplna"],
        "trade_names": ["Victrex 450CA30", "KetaSpire"],
    },
    
    # =========================================================================
    # WYSOKOWYDAJNE - Polyimides
    # =========================================================================
    
    "PEI": {
        "name_pl": "Polieteroimid",
        "name_en": "PEI (Ultem)",
        "category": MaterialCategory.HIGH_PERFORMANCE,
        "morphology": Morphology.AMORPHOUS,
        "crystalline": False,
        "thermal": {
            "k": 0.22,
            "Cp": 2000,
            "rho": 1270,
            "alpha": 8.7e-8,
        },
        "processing": {
            "melt_temp": {"min": 340, "max": 380, "typical": 360},
            "mold_temp": {"min": 100, "max": 150, "typical": 125},
            "ejection_temp": 160,
            "injection_pressure": {"min": 800, "max": 1400, "typical": 1100},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 150, "time": 6, "moisture": 0.02, "required": True},
        },
        "mechanical": {
            "tensile_strength": 105,
            "flexural_modulus": 3300,
            "impact_strength": 5,
            "elongation": 60,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 200,
            "glass_transition": 217,
        },
        "other": {
            "shrinkage": {"min": 0.4, "max": 0.8, "typical": 0.6},
            "water_absorption": 0.25,
        },
        "applications": ["Reflektory świateł", "Elektryczne", "Lotnictwo", "Medyczne"],
        "advantages": ["Transparentność bursztynowa", "Wysoka HDT", "FST lotnicze"],
        "trade_names": ["Ultem"],
    },
    
    "PEI_GF30": {
        "name_pl": "PEI + 30% włókno szklane",
        "name_en": "PEI GF30",
        "category": MaterialCategory.HIGH_PERFORMANCE,
        "morphology": Morphology.AMORPHOUS,
        "crystalline": False,
        "thermal": {
            "k": 0.28,
            "Cp": 1400,
            "rho": 1510,
            "alpha": 1.3e-7,
        },
        "processing": {
            "melt_temp": {"min": 350, "max": 390, "typical": 370},
            "mold_temp": {"min": 110, "max": 160, "typical": 135},
            "ejection_temp": 170,
            "injection_pressure": {"min": 900, "max": 1500, "typical": 1200},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 150, "time": 6, "moisture": 0.02, "required": True},
        },
        "mechanical": {
            "tensile_strength": 160,
            "flexural_modulus": 9000,
            "impact_strength": 8,
            "elongation": 3,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 210,
            "glass_transition": 217,
        },
        "other": {
            "shrinkage": {"min": 0.15, "max": 0.35, "typical": 0.25},
            "water_absorption": 0.15,
        },
        "applications": ["Aerospace structural", "Automotive structural"],
        "trade_names": ["Ultem 2300"],
    },
    
    "PAI": {
        "name_pl": "Poliamidoimid",
        "name_en": "PAI (Torlon)",
        "category": MaterialCategory.HIGH_PERFORMANCE,
        "morphology": Morphology.AMORPHOUS,
        "crystalline": False,
        "thermal": {
            "k": 0.26,
            "Cp": 1000,
            "rho": 1400,
            "alpha": 1.9e-7,
        },
        "processing": {
            "melt_temp": {"min": 350, "max": 385, "typical": 367},
            "mold_temp": {"min": 150, "max": 200, "typical": 175},
            "ejection_temp": 180,
            "injection_pressure": {"min": 1000, "max": 1600, "typical": 1300},
            "back_pressure": {"min": 50, "max": 150, "typical": 100},
            "drying": {"temp": 180, "time": 8, "moisture": 0.01, "required": True},
        },
        "mechanical": {
            "tensile_strength": 185,
            "flexural_modulus": 5000,
            "impact_strength": 7,
            "elongation": 12,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 280,
            "glass_transition": 280,
        },
        "other": {
            "shrinkage": {"min": 0.3, "max": 0.7, "typical": 0.5},
            "water_absorption": 0.2,
        },
        "applications": ["Aerospace bearings", "Seals", "Valves", "Pistons"],
        "advantages": ["Najwyższa wytrzymałość wśród polimerów", "Odporność na zużycie"],
        "disadvantages": ["Wymaga post-curing", "Bardzo drogi"],
        "trade_names": ["Torlon"],
    },
    
    # =========================================================================
    # WYSOKOWYDAJNE - LCP (Liquid Crystal Polymer)
    # =========================================================================
    
    "LCP": {
        "name_pl": "Ciekłokrystaliczny polimer",
        "name_en": "LCP",
        "category": MaterialCategory.HIGH_PERFORMANCE,
        "morphology": Morphology.CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.30,
            "Cp": 1200,
            "rho": 1400,
            "alpha": 1.8e-7,
        },
        "processing": {
            "melt_temp": {"min": 280, "max": 320, "typical": 300},
            "mold_temp": {"min": 70, "max": 120, "typical": 95},
            "ejection_temp": 150,
            "injection_pressure": {"min": 600, "max": 1200, "typical": 900},
            "back_pressure": {"min": 30, "max": 100, "typical": 65},
            "drying": {"temp": 140, "time": 8, "moisture": 0.02, "required": True},
        },
        "mechanical": {
            "tensile_strength": 180,
            "flexural_modulus": 10000,
            "impact_strength": 3,
            "elongation": 2,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 180,
            "melting_point": 280,
        },
        "other": {
            "shrinkage": {"min": 0.0, "max": 0.2, "typical": 0.1},
            "water_absorption": 0.02,
        },
        "applications": ["SMT connectors", "Miniaturyzacja elektroniki", "Wysokie częstotliwości"],
        "advantages": ["Ultra-niska lepkość", "Najniższy skurcz", "Doskonała płynność"],
        "disadvantages": ["Anizotropia", "Słabe linie łączenia"],
        "trade_names": ["Vectra", "Zenite", "Xydar", "Siveras"],
    },
    
    "LCP_GF30": {
        "name_pl": "LCP + 30% włókno szklane",
        "name_en": "LCP GF30",
        "category": MaterialCategory.HIGH_PERFORMANCE,
        "morphology": Morphology.CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.40,
            "Cp": 1050,
            "rho": 1620,
            "alpha": 2.4e-7,
        },
        "processing": {
            "melt_temp": {"min": 290, "max": 330, "typical": 310},
            "mold_temp": {"min": 80, "max": 130, "typical": 105},
            "ejection_temp": 160,
            "injection_pressure": {"min": 700, "max": 1300, "typical": 1000},
            "back_pressure": {"min": 30, "max": 100, "typical": 65},
            "drying": {"temp": 140, "time": 8, "moisture": 0.02, "required": True},
        },
        "mechanical": {
            "tensile_strength": 170,
            "flexural_modulus": 13000,
            "impact_strength": 5,
            "elongation": 1.5,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 280,
            "melting_point": 280,
        },
        "other": {
            "shrinkage": {"min": 0.0, "max": 0.2, "typical": 0.1},
            "water_absorption": 0.02,
        },
        "applications": ["Fine-pitch connectors", "Camera modules"],
        "trade_names": ["Vectra", "Zenite"],
    },
    
    # =========================================================================
    # TPE / TPU (Thermoplastic Elastomers)
    # =========================================================================
    
    "TPU": {
        "name_pl": "Termoplastyczny poliuretan",
        "name_en": "TPU",
        "category": MaterialCategory.ELASTOMER,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.25,
            "Cp": 1800,
            "rho": 1150,
            "alpha": 1.2e-7,
        },
        "processing": {
            "melt_temp": {"min": 190, "max": 230, "typical": 210},
            "mold_temp": {"min": 20, "max": 60, "typical": 40},
            "ejection_temp": 70,
            "injection_pressure": {"min": 600, "max": 1200, "typical": 900},
            "back_pressure": {"min": 30, "max": 100, "typical": 65},
            "drying": {"temp": 100, "time": 3, "moisture": 0.02, "required": True},
        },
        "mechanical": {
            "tensile_strength": 40,
            "flexural_modulus": 50,
            "elongation": 500,
            "hardness": "Shore A 85",
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 60,
            "melting_point": 180,
            "glass_transition": -40,
        },
        "other": {
            "shrinkage": {"min": 0.8, "max": 1.5, "typical": 1.2},
            "water_absorption": 0.3,
        },
        "applications": [
            "Podeszwy obuwia",
            "Koła rolek",
            "Uszczelki",
            "Osłony kabli",
            "Opaski zegarków",
            "Etui telefonów",
        ],
        "advantages": [
            "Wysoka odporność na ścieranie",
            "Elastyczność w niskich temp.",
            "Odporność na oleje",
            "Możliwość recyklingu",
        ],
        "disadvantages": [
            "Absorpcja wilgoci",
            "Wymaga suszenia",
            "Ograniczona odporność termiczna",
        ],
        "trade_names": ["Elastollan", "Desmopan", "Pellethane", "Estane"],
    },
    
    "TPU_SOFT": {
        "name_pl": "TPU miękki (Shore A 70)",
        "name_en": "TPU Soft",
        "category": MaterialCategory.ELASTOMER,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.22,
            "Cp": 1900,
            "rho": 1100,
            "alpha": 1.1e-7,
        },
        "processing": {
            "melt_temp": {"min": 180, "max": 220, "typical": 200},
            "mold_temp": {"min": 15, "max": 50, "typical": 32},
            "ejection_temp": 60,
            "injection_pressure": {"min": 500, "max": 1000, "typical": 750},
            "back_pressure": {"min": 20, "max": 80, "typical": 50},
            "drying": {"temp": 100, "time": 3, "moisture": 0.02, "required": True},
        },
        "mechanical": {
            "tensile_strength": 25,
            "elongation": 700,
            "hardness": "Shore A 70",
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 50,
            "melting_point": 165,
            "glass_transition": -45,
        },
        "other": {
            "shrinkage": {"min": 1.0, "max": 2.0, "typical": 1.5},
            "water_absorption": 0.4,
        },
        "applications": ["Soft-touch grips", "Gaskets", "Protective cases"],
        "trade_names": ["Elastollan", "Desmopan"],
    },
    
    "TPU_HARD": {
        "name_pl": "TPU twardy (Shore D 60)",
        "name_en": "TPU Hard",
        "category": MaterialCategory.ELASTOMER,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.28,
            "Cp": 1700,
            "rho": 1200,
            "alpha": 1.4e-7,
        },
        "processing": {
            "melt_temp": {"min": 200, "max": 240, "typical": 220},
            "mold_temp": {"min": 30, "max": 70, "typical": 50},
            "ejection_temp": 80,
            "injection_pressure": {"min": 700, "max": 1300, "typical": 1000},
            "back_pressure": {"min": 40, "max": 120, "typical": 80},
            "drying": {"temp": 100, "time": 4, "moisture": 0.02, "required": True},
        },
        "mechanical": {
            "tensile_strength": 55,
            "flexural_modulus": 200,
            "elongation": 350,
            "hardness": "Shore D 60",
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 70,
            "melting_point": 200,
            "glass_transition": -35,
        },
        "other": {
            "shrinkage": {"min": 0.6, "max": 1.2, "typical": 0.9},
            "water_absorption": 0.25,
        },
        "applications": ["Ski boots", "Roller blade frames", "Industrial wheels"],
        "trade_names": ["Elastollan", "Desmopan"],
    },
    
    "TPE_S": {
        "name_pl": "TPE-S (styrenowy)",
        "name_en": "TPE-S (SBS/SEBS)",
        "category": MaterialCategory.ELASTOMER,
        "morphology": Morphology.AMORPHOUS,
        "crystalline": False,
        "thermal": {
            "k": 0.20,
            "Cp": 1800,
            "rho": 950,
            "alpha": 1.2e-7,
        },
        "processing": {
            "melt_temp": {"min": 170, "max": 230, "typical": 200},
            "mold_temp": {"min": 20, "max": 50, "typical": 35},
            "ejection_temp": 55,
            "injection_pressure": {"min": 400, "max": 900, "typical": 650},
            "back_pressure": {"min": 20, "max": 80, "typical": 50},
            "drying": {"required": False},
        },
        "mechanical": {
            "tensile_strength": 8,
            "elongation": 600,
            "hardness": "Shore A 40-90",
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 45,
            "glass_transition": -60,
        },
        "other": {
            "shrinkage": {"min": 1.5, "max": 3.0, "typical": 2.2},
            "water_absorption": 0.1,
        },
        "applications": ["Uchwyty narzędzi", "Soft-touch overmolding", "Zabawki", "Uszczelki"],
        "advantages": ["Niska cena", "Łatwe barwienie", "Nie wymaga suszenia"],
        "disadvantages": ["Niska odporność termiczna", "Słaba odporność na oleje"],
        "trade_names": ["Kraton", "Thermolast", "Dryflex"],
    },
    
    "TPE_V": {
        "name_pl": "TPE-V (wulkanizat dynamiczny)",
        "name_en": "TPE-V (TPV)",
        "category": MaterialCategory.ELASTOMER,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.22,
            "Cp": 1700,
            "rho": 970,
            "alpha": 1.3e-7,
        },
        "processing": {
            "melt_temp": {"min": 190, "max": 240, "typical": 215},
            "mold_temp": {"min": 30, "max": 70, "typical": 50},
            "ejection_temp": 70,
            "injection_pressure": {"min": 600, "max": 1200, "typical": 900},
            "back_pressure": {"min": 30, "max": 100, "typical": 65},
            "drying": {"temp": 70, "time": 2, "moisture": 0.1, "required": False},
        },
        "mechanical": {
            "tensile_strength": 10,
            "elongation": 450,
            "hardness": "Shore A 35-95",
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 70,
            "melting_point": 165,
        },
        "other": {
            "shrinkage": {"min": 1.5, "max": 2.5, "typical": 2.0},
            "water_absorption": 0.1,
        },
        "applications": ["Uszczelki samochodowe", "Osłony", "Profile", "Przewody"],
        "advantages": ["Odporność na warunki atmosferyczne", "Odporność na ciepło", "Zamiennik EPDM"],
        "trade_names": ["Santoprene", "Sarlink", "Forprene"],
    },
    
    "TPE_O": {
        "name_pl": "TPE-O (olefinowy)",
        "name_en": "TPE-O (TPO)",
        "category": MaterialCategory.ELASTOMER,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.18,
            "Cp": 1900,
            "rho": 900,
            "alpha": 1.1e-7,
        },
        "processing": {
            "melt_temp": {"min": 200, "max": 250, "typical": 225},
            "mold_temp": {"min": 25, "max": 60, "typical": 42},
            "ejection_temp": 65,
            "injection_pressure": {"min": 500, "max": 1100, "typical": 800},
            "back_pressure": {"min": 30, "max": 100, "typical": 65},
            "drying": {"required": False},
        },
        "mechanical": {
            "tensile_strength": 12,
            "flexural_modulus": 150,
            "elongation": 500,
            "hardness": "Shore A 60-90",
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 60,
            "melting_point": 165,
        },
        "other": {
            "shrinkage": {"min": 1.2, "max": 2.0, "typical": 1.6},
            "water_absorption": 0.02,
        },
        "applications": ["Zderzaki samochodowe", "Panele nadwozia", "Wnętrza samochodów"],
        "advantages": ["Niska gęstość", "Malowalność", "Dobra udarność niskotemperaturowa"],
        "trade_names": ["Engage", "Hifax", "Softell"],
    },
    
    "TPE_E": {
        "name_pl": "TPE-E (estrowy / kopoliester)",
        "name_en": "TPE-E (COPE / TPC)",
        "category": MaterialCategory.ELASTOMER,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.20,
            "Cp": 1600,
            "rho": 1150,
            "alpha": 1.1e-7,
        },
        "processing": {
            "melt_temp": {"min": 200, "max": 250, "typical": 225},
            "mold_temp": {"min": 20, "max": 60, "typical": 40},
            "ejection_temp": 80,
            "injection_pressure": {"min": 500, "max": 1100, "typical": 800},
            "back_pressure": {"min": 30, "max": 100, "typical": 65},
            "drying": {"temp": 100, "time": 4, "moisture": 0.02, "required": True},
        },
        "mechanical": {
            "tensile_strength": 35,
            "flexural_modulus": 100,
            "elongation": 500,
            "hardness": "Shore D 40-72",
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 75,
            "melting_point": 210,
            "glass_transition": -40,
        },
        "other": {
            "shrinkage": {"min": 1.0, "max": 2.0, "typical": 1.5},
            "water_absorption": 0.4,
        },
        "applications": ["Osłony kabli", "Mieszki", "Sprzęgła elastyczne", "Sport"],
        "advantages": ["Wysoka wytrzymałość", "Odporność na oleje", "Odporność zmęczeniowa"],
        "trade_names": ["Hytrel", "Arnitel", "Riteflex"],
    },
    
    "TPE_A": {
        "name_pl": "TPE-A (amidowy / PEBA)",
        "name_en": "TPE-A (PEBA)",
        "category": MaterialCategory.ELASTOMER,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.24,
            "Cp": 1700,
            "rho": 1010,
            "alpha": 1.4e-7,
        },
        "processing": {
            "melt_temp": {"min": 190, "max": 250, "typical": 220},
            "mold_temp": {"min": 15, "max": 50, "typical": 32},
            "ejection_temp": 70,
            "injection_pressure": {"min": 500, "max": 1000, "typical": 750},
            "back_pressure": {"min": 30, "max": 100, "typical": 65},
            "drying": {"temp": 80, "time": 4, "moisture": 0.1, "required": True},
        },
        "mechanical": {
            "tensile_strength": 45,
            "flexural_modulus": 50,
            "elongation": 500,
            "hardness": "Shore D 25-72",
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 55,
            "melting_point": 175,
            "glass_transition": -60,
        },
        "other": {
            "shrinkage": {"min": 0.8, "max": 1.5, "typical": 1.2},
            "water_absorption": 1.0,
        },
        "applications": ["Obuwie sportowe", "Sprzęt narciarski", "Medyczne", "Sport wyczynowy"],
        "advantages": ["Elastyczność niskotemperaturowa", "Niski histerezis", "Dynamiczne właściwości"],
        "disadvantages": ["Wysoka cena", "Absorpcja wilgoci"],
        "trade_names": ["Pebax", "Vestamid E", "Grilamid ELY"],
    },
    
    # =========================================================================
    # FLUOROPOLIMERY (Fluoropolymers)
    # =========================================================================
    
    "PVDF": {
        "name_pl": "Polifluorek winylidenu",
        "name_en": "PVDF",
        "category": MaterialCategory.FLUOROPOLYMER,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.19,
            "Cp": 1200,
            "rho": 1780,
            "alpha": 8.9e-8,
        },
        "processing": {
            "melt_temp": {"min": 210, "max": 260, "typical": 235},
            "mold_temp": {"min": 50, "max": 100, "typical": 75},
            "ejection_temp": 110,
            "injection_pressure": {"min": 700, "max": 1300, "typical": 1000},
            "back_pressure": {"min": 30, "max": 100, "typical": 65},
            "drying": {"temp": 80, "time": 2, "moisture": 0.02, "required": False},
        },
        "mechanical": {
            "tensile_strength": 50,
            "flexural_modulus": 2000,
            "impact_strength": 15,
            "elongation": 50,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 85,
            "melting_point": 170,
            "glass_transition": -40,
        },
        "other": {
            "shrinkage": {"min": 2.0, "max": 3.5, "typical": 2.8},
            "water_absorption": 0.02,
        },
        "applications": ["Przemysł chemiczny", "Membrany", "Izolacja kablowa", "Baterie litowe"],
        "advantages": ["Odporność chemiczna", "Piezoelektryczność", "Odporność UV"],
        "trade_names": ["Kynar", "Solef", "Hylar"],
    },
    
    "ETFE": {
        "name_pl": "Etylen-tetrafluoroetylen",
        "name_en": "ETFE",
        "category": MaterialCategory.FLUOROPOLYMER,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.24,
            "Cp": 1100,
            "rho": 1700,
            "alpha": 1.3e-7,
        },
        "processing": {
            "melt_temp": {"min": 290, "max": 330, "typical": 310},
            "mold_temp": {"min": 60, "max": 120, "typical": 90},
            "ejection_temp": 130,
            "injection_pressure": {"min": 500, "max": 1000, "typical": 750},
            "back_pressure": {"min": 20, "max": 80, "typical": 50},
            "drying": {"temp": 120, "time": 2, "moisture": 0.01, "required": False},
        },
        "mechanical": {
            "tensile_strength": 45,
            "flexural_modulus": 1200,
            "impact_strength": 50,
            "elongation": 300,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 100,
            "melting_point": 267,
        },
        "other": {
            "shrinkage": {"min": 3.0, "max": 5.0, "typical": 4.0},
            "water_absorption": 0.01,
        },
        "applications": ["Izolacja kablowa", "Folie architektoniczne", "Chemiczne", "Lotnictwo"],
        "advantages": ["Wysoka wytrzymałość mechaniczna", "Odporność radiacyjna"],
        "trade_names": ["Tefzel", "Fluon ETFE"],
    },
    
    "FEP": {
        "name_pl": "Fluorowany etylen-propylen",
        "name_en": "FEP",
        "category": MaterialCategory.FLUOROPOLYMER,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.25,
            "Cp": 1100,
            "rho": 2150,
            "alpha": 1.1e-7,
        },
        "processing": {
            "melt_temp": {"min": 340, "max": 380, "typical": 360},
            "mold_temp": {"min": 80, "max": 150, "typical": 115},
            "ejection_temp": 150,
            "injection_pressure": {"min": 300, "max": 700, "typical": 500},
            "back_pressure": {"min": 10, "max": 50, "typical": 30},
            "drying": {"required": False},
        },
        "mechanical": {
            "tensile_strength": 25,
            "flexural_modulus": 600,
            "elongation": 300,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 70,
            "melting_point": 260,
        },
        "other": {
            "shrinkage": {"min": 3.5, "max": 6.0, "typical": 4.8},
            "water_absorption": 0.01,
        },
        "applications": ["Izolacja kablowa", "Laboratoryjne", "Antyadhezyjne powłoki"],
        "advantages": ["Właściwości jak PTFE ale przetwarzalny", "Transparentność"],
        "trade_names": ["Teflon FEP", "Neoflon FEP"],
    },
    
    "PFA": {
        "name_pl": "Perfluoroalkoksy",
        "name_en": "PFA",
        "category": MaterialCategory.FLUOROPOLYMER,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.25,
            "Cp": 1050,
            "rho": 2150,
            "alpha": 1.1e-7,
        },
        "processing": {
            "melt_temp": {"min": 350, "max": 400, "typical": 375},
            "mold_temp": {"min": 100, "max": 170, "typical": 135},
            "ejection_temp": 160,
            "injection_pressure": {"min": 300, "max": 700, "typical": 500},
            "back_pressure": {"min": 10, "max": 50, "typical": 30},
            "drying": {"required": False},
        },
        "mechanical": {
            "tensile_strength": 28,
            "flexural_modulus": 600,
            "elongation": 300,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 75,
            "melting_point": 305,
        },
        "other": {
            "shrinkage": {"min": 3.5, "max": 6.0, "typical": 4.8},
            "water_absorption": 0.01,
        },
        "applications": ["Półprzewodniki", "Laboratoryjne", "Chemiczne wysokotemperaturowe"],
        "advantages": ["Wyższa temp. pracy niż FEP", "Ultra-czyste zastosowania"],
        "trade_names": ["Teflon PFA", "Neoflon PFA"],
    },
    
    # =========================================================================
    # BIOPOLIMERY (Bioplastics)
    # =========================================================================
    
    "PLA": {
        "name_pl": "Polilaktyd",
        "name_en": "PLA (Polylactic Acid)",
        "category": MaterialCategory.BIO_PLASTIC,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.13,
            "Cp": 1800,
            "rho": 1240,
            "alpha": 5.8e-8,
        },
        "processing": {
            "melt_temp": {"min": 180, "max": 220, "typical": 200},
            "mold_temp": {"min": 25, "max": 60, "typical": 42},
            "ejection_temp": 55,
            "injection_pressure": {"min": 600, "max": 1200, "typical": 900},
            "back_pressure": {"min": 30, "max": 100, "typical": 65},
            "drying": {"temp": 80, "time": 4, "moisture": 0.025, "required": True},
        },
        "mechanical": {
            "tensile_strength": 60,
            "flexural_modulus": 3500,
            "impact_strength": 2.5,
            "elongation": 4,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 55,
            "melting_point": 170,
            "glass_transition": 60,
        },
        "other": {
            "shrinkage": {"min": 0.3, "max": 0.5, "typical": 0.4},
            "water_absorption": 0.5,
            "biodegradable": True,
        },
        "applications": ["Opakowania", "3D printing", "Jednorazówki", "Medyczne resorbowalne"],
        "advantages": ["Bio-based (kukurydza)", "Biodegradowalny", "Transparentność", "Dobra drukowalność 3D"],
        "disadvantages": ["Niska HDT", "Kruchość", "Wolna krystalizacja"],
        "trade_names": ["Ingeo", "Luminy", "Natureworks"],
    },
    
    "PHA": {
        "name_pl": "Polihydroksyalkanoat",
        "name_en": "PHA",
        "category": MaterialCategory.BIO_PLASTIC,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.15,
            "Cp": 1900,
            "rho": 1250,
            "alpha": 6.3e-8,
        },
        "processing": {
            "melt_temp": {"min": 160, "max": 180, "typical": 170},
            "mold_temp": {"min": 20, "max": 50, "typical": 35},
            "ejection_temp": 50,
            "injection_pressure": {"min": 500, "max": 1000, "typical": 750},
            "back_pressure": {"min": 30, "max": 100, "typical": 65},
            "drying": {"temp": 60, "time": 4, "moisture": 0.02, "required": True},
        },
        "mechanical": {
            "tensile_strength": 25,
            "flexural_modulus": 1500,
            "elongation": 10,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 50,
            "melting_point": 160,
        },
        "other": {
            "shrinkage": {"min": 1.5, "max": 2.5, "typical": 2.0},
            "water_absorption": 0.2,
            "biodegradable": True,
            "marine_biodegradable": True,
        },
        "applications": ["Opakowania morskie", "Jednorazówki", "Rolnictwo", "Medyczne"],
        "advantages": ["Biodegradacja morska", "Bio-based", "Biokompatybilność"],
        "disadvantages": ["Wysoka cena", "Wąskie okno przetwórcze"],
        "trade_names": ["Mirel", "Nodax", "Biomer"],
    },
    
    "PBS": {
        "name_pl": "Polibursztynian butylenu",
        "name_en": "PBS (Polybutylene Succinate)",
        "category": MaterialCategory.BIO_PLASTIC,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.18,
            "Cp": 1800,
            "rho": 1260,
            "alpha": 8.0e-8,
        },
        "processing": {
            "melt_temp": {"min": 140, "max": 160, "typical": 150},
            "mold_temp": {"min": 20, "max": 40, "typical": 30},
            "ejection_temp": 45,
            "injection_pressure": {"min": 500, "max": 1000, "typical": 750},
            "back_pressure": {"min": 30, "max": 100, "typical": 65},
            "drying": {"temp": 60, "time": 4, "moisture": 0.02, "required": True},
        },
        "mechanical": {
            "tensile_strength": 35,
            "flexural_modulus": 700,
            "elongation": 300,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 90,
            "melting_point": 114,
        },
        "other": {
            "shrinkage": {"min": 1.5, "max": 2.5, "typical": 2.0},
            "water_absorption": 0.3,
            "biodegradable": True,
        },
        "applications": ["Folie mulczowe", "Torby", "Opakowania żywności", "Jednorazówki"],
        "advantages": ["Biodegradowalny", "Elastyczny", "Dobra wytrzymałość termiczna"],
        "trade_names": ["BioPBS", "GS Pla"],
    },
    
    "PBAT": {
        "name_pl": "Polibursztynian adipinian tereftalanu butylenu",
        "name_en": "PBAT",
        "category": MaterialCategory.BIO_PLASTIC,
        "morphology": Morphology.SEMI_CRYSTALLINE,
        "crystalline": True,
        "thermal": {
            "k": 0.18,
            "Cp": 1800,
            "rho": 1260,
            "alpha": 8.0e-8,
        },
        "processing": {
            "melt_temp": {"min": 130, "max": 160, "typical": 145},
            "mold_temp": {"min": 20, "max": 40, "typical": 30},
            "ejection_temp": 40,
            "injection_pressure": {"min": 400, "max": 900, "typical": 650},
            "back_pressure": {"min": 20, "max": 80, "typical": 50},
            "drying": {"temp": 60, "time": 4, "moisture": 0.02, "required": True},
        },
        "mechanical": {
            "tensile_strength": 20,
            "flexural_modulus": 100,
            "elongation": 700,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 50,
            "melting_point": 120,
            "glass_transition": -30,
        },
        "other": {
            "shrinkage": {"min": 2.0, "max": 3.5, "typical": 2.8},
            "water_absorption": 0.3,
            "biodegradable": True,
            "compostable": True,
        },
        "applications": ["Folie do kompostowania", "Torby na odpady bio", "Mulcze"],
        "advantages": ["Biodegradowalny", "Bardzo elastyczny", "Kompostowalny"],
        "trade_names": ["Ecoflex", "Biomax"],
    },
    
    "CA": {
        "name_pl": "Octan celulozy",
        "name_en": "CA (Cellulose Acetate)",
        "category": MaterialCategory.BIO_PLASTIC,
        "morphology": Morphology.AMORPHOUS,
        "crystalline": False,
        "thermal": {
            "k": 0.16,
            "Cp": 1500,
            "rho": 1300,
            "alpha": 8.2e-8,
        },
        "processing": {
            "melt_temp": {"min": 185, "max": 220, "typical": 202},
            "mold_temp": {"min": 40, "max": 70, "typical": 55},
            "ejection_temp": 70,
            "injection_pressure": {"min": 600, "max": 1200, "typical": 900},
            "back_pressure": {"min": 30, "max": 100, "typical": 65},
            "drying": {"temp": 70, "time": 3, "moisture": 0.2, "required": True},
        },
        "mechanical": {
            "tensile_strength": 30,
            "flexural_modulus": 2000,
            "impact_strength": 15,
            "elongation": 25,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 65,
            "glass_transition": 105,
        },
        "other": {
            "shrinkage": {"min": 0.4, "max": 0.8, "typical": 0.6},
            "water_absorption": 2.0,
        },
        "applications": ["Oprawki okularowe", "Narzędzia", "Uchwyty", "Folie", "Tekstylia"],
        "advantages": ["Bio-based (celuloza)", "Transparentność", "Przyjemny dotyk"],
        "disadvantages": ["Wysoka absorpcja wilgoci", "Ograniczona odporność termiczna"],
        "trade_names": ["Tenite", "Eastman CA"],
    },
    
    "CAB": {
        "name_pl": "Octan-maślan celulozy",
        "name_en": "CAB (Cellulose Acetate Butyrate)",
        "category": MaterialCategory.BIO_PLASTIC,
        "morphology": Morphology.AMORPHOUS,
        "crystalline": False,
        "thermal": {
            "k": 0.17,
            "Cp": 1600,
            "rho": 1200,
            "alpha": 8.9e-8,
        },
        "processing": {
            "melt_temp": {"min": 170, "max": 210, "typical": 190},
            "mold_temp": {"min": 35, "max": 65, "typical": 50},
            "ejection_temp": 65,
            "injection_pressure": {"min": 600, "max": 1200, "typical": 900},
            "back_pressure": {"min": 30, "max": 100, "typical": 65},
            "drying": {"temp": 70, "time": 3, "moisture": 0.15, "required": True},
        },
        "mechanical": {
            "tensile_strength": 35,
            "flexural_modulus": 1800,
            "impact_strength": 20,
            "elongation": 40,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 60,
            "glass_transition": 95,
        },
        "other": {
            "shrinkage": {"min": 0.4, "max": 0.8, "typical": 0.6},
            "water_absorption": 1.5,
        },
        "applications": ["Uchwyty narzędzi", "Automotive interior trim", "Pędzle"],
        "advantages": ["Lepsza odporność na wilgoć niż CA", "UV stabilny"],
        "trade_names": ["Tenite Butyrate", "Eastman CAB"],
    },
    
    "CAP": {
        "name_pl": "Octan-propionian celulozy",
        "name_en": "CAP (Cellulose Acetate Propionate)",
        "category": MaterialCategory.BIO_PLASTIC,
        "morphology": Morphology.AMORPHOUS,
        "crystalline": False,
        "thermal": {
            "k": 0.17,
            "Cp": 1550,
            "rho": 1220,
            "alpha": 9.0e-8,
        },
        "processing": {
            "melt_temp": {"min": 180, "max": 220, "typical": 200},
            "mold_temp": {"min": 40, "max": 70, "typical": 55},
            "ejection_temp": 70,
            "injection_pressure": {"min": 600, "max": 1200, "typical": 900},
            "back_pressure": {"min": 30, "max": 100, "typical": 65},
            "drying": {"temp": 70, "time": 3, "moisture": 0.12, "required": True},
        },
        "mechanical": {
            "tensile_strength": 38,
            "flexural_modulus": 2100,
            "impact_strength": 12,
            "elongation": 35,
        },
        "thermal_mechanical": {
            "heat_deflection_temp": 70,
            "glass_transition": 110,
        },
        "other": {
            "shrinkage": {"min": 0.4, "max": 0.8, "typical": 0.6},
            "water_absorption": 1.2,
        },
        "applications": ["Oprawki okularów wysokiej klasy", "Uchwyty", "Dekoracje"],
        "advantages": ["Najlepsza stabilność wymiarowa wśród celulozowych", "Połysk"],
        "trade_names": ["Tenite Propionate", "Eastman CAP"],
    },
}


# =============================================================================
# FUNKCJE POMOCNICZE
# =============================================================================

@lru_cache(maxsize=500)
def get_material(material_code: str) -> Optional[Dict[str, Any]]:
    """
    Pobierz dane materiału po kodzie (cached).

    Args:
        material_code: Kod materiału (np. 'ABS', 'PA66_GF30')

    Returns:
        Słownik z danymi materiału lub None jeśli nie znaleziono

    Example:
        >>> material = get_material('ABS')
        >>> print(material['thermal']['k'])
        0.17

    Note:
        Wyniki są cache'owane (maxsize=500) dla poprawy wydajności.
    """
    return MATERIAL_DATABASE.get(material_code.upper())


@lru_cache(maxsize=500)
def get_thermal_properties(material_code: str) -> Optional[Dict[str, float]]:
    """
    Pobierz właściwości termiczne materiału (cached).

    Args:
        material_code: Kod materiału

    Returns:
        Słownik z k, Cp, rho, alpha lub None

    Example:
        >>> props = get_thermal_properties('PP')
        >>> print(f"k = {props['k']} W/m·K")

    Note:
        Cache'owane (maxsize=500) dla szybszego dostępu.
    """
    material = get_material(material_code)
    if material:
        return material.get('thermal')
    return None


@lru_cache(maxsize=500)
def get_processing_parameters(material_code: str) -> Optional[Dict[str, Any]]:
    """
    Pobierz parametry przetwórstwa materiału (cached).

    Args:
        material_code: Kod materiału

    Returns:
        Słownik z temperaturami, ciśnieniami, parametrami suszenia

    Example:
        >>> params = get_processing_parameters('PC')
        >>> print(f"Temp. formy: {params['mold_temp']['typical']}°C")

    Note:
        Cache'owane (maxsize=500) dla szybszego dostępu.
    """
    material = get_material(material_code)
    if material:
        return material.get('processing')
    return None


@lru_cache(maxsize=200)
def get_shrinkage(material_code: str) -> Optional[Dict[str, float]]:
    """
    Pobierz dane o skurczu materiału (cached).

    Args:
        material_code: Kod materiału

    Returns:
        Słownik z min, max, typical [%]

    Example:
        >>> shrinkage = get_shrinkage('POM')
        >>> print(f"Skurcz: {shrinkage['typical']}%")

    Note:
        Cache'owane (maxsize=200) dla szybszego dostępu.
    """
    material = get_material(material_code)
    if material and 'other' in material:
        return material['other'].get('shrinkage')
    return None


@lru_cache(maxsize=200)
def get_drying_parameters(material_code: str) -> Optional[Dict[str, Any]]:
    """
    Pobierz parametry suszenia materiału (cached).

    Args:
        material_code: Kod materiału

    Returns:
        Słownik z temp, time, moisture, required

    Example:
        >>> drying = get_drying_parameters('PA66')
        >>> if drying['required']:
        ...     logger.info(f"Suszyć {drying['time']}h w {drying['temp']}°C")

    Note:
        Cache'owane (maxsize=200) dla szybszego dostępu.
    """
    material = get_material(material_code)
    if material and 'processing' in material:
        return material['processing'].get('drying')
    return None


def search_materials(
    category: Optional[MaterialCategory] = None,
    morphology: Optional[Morphology] = None,
    min_hdt: Optional[float] = None,
    max_shrinkage: Optional[float] = None,
    keyword: Optional[str] = None,
    glass_filled: Optional[bool] = None,
    biodegradable: Optional[bool] = None,
) -> List[str]:
    """
    Wyszukaj materiały spełniające kryteria.
    
    Args:
        category: Kategoria materiału (COMMODITY, ENGINEERING, etc.)
        morphology: Morfologia (AMORPHOUS, SEMI_CRYSTALLINE)
        min_hdt: Minimalna HDT [°C]
        max_shrinkage: Maksymalny skurcz [%]
        keyword: Słowo kluczowe w nazwie lub zastosowaniach
        glass_filled: Czy wzmocniony włóknem szklanym
        biodegradable: Czy biodegradowalny
        
    Returns:
        Lista kodów materiałów spełniających kryteria
        
    Example:
        >>> # Znajdź engineering plastics z HDT > 100°C
        >>> materials = search_materials(
        ...     category=MaterialCategory.ENGINEERING,
        ...     min_hdt=100
        ... )
    """
    results = []
    
    for code, data in MATERIAL_DATABASE.items():
        # Filtr kategorii
        if category and data.get('category') != category:
            continue
            
        # Filtr morfologii
        if morphology and data.get('morphology') != morphology:
            continue
            
        # Filtr HDT
        if min_hdt:
            thermal_mech = data.get('thermal_mechanical', {})
            hdt = thermal_mech.get('heat_deflection_temp', 0)
            if hdt < min_hdt:
                continue
                
        # Filtr skurczu
        if max_shrinkage:
            other = data.get('other', {})
            shrinkage = other.get('shrinkage', {})
            if isinstance(shrinkage, dict):
                typical = shrinkage.get('typical', 999)
            else:
                typical = shrinkage
            if typical > max_shrinkage:
                continue
                
        # Filtr słowa kluczowego
        if keyword:
            keyword_lower = keyword.lower()
            found = False
            
            # Szukaj w nazwach
            if keyword_lower in data.get('name_pl', '').lower():
                found = True
            if keyword_lower in data.get('name_en', '').lower():
                found = True
            if keyword_lower in code.lower():
                found = True
                
            # Szukaj w zastosowaniach
            for app in data.get('applications', []):
                if keyword_lower in app.lower():
                    found = True
                    break
                    
            # Szukaj w zaletach
            for adv in data.get('advantages', []):
                if keyword_lower in adv.lower():
                    found = True
                    break
                    
            if not found:
                continue
                
        # Filtr włókna szklanego
        if glass_filled is not None:
            has_gf = 'GF' in code or 'glass' in data.get('name_en', '').lower()
            if glass_filled != has_gf:
                continue
                
        # Filtr biodegradowalności
        if biodegradable is not None:
            is_bio = data.get('other', {}).get('biodegradable', False)
            if biodegradable != is_bio:
                continue
        
        results.append(code)
    
    return sorted(results)


@lru_cache(maxsize=1)
def list_all_materials() -> List[str]:
    """
    Zwróć listę wszystkich kodów materiałów (cached).

    Returns:
        Posortowana lista kodów materiałów

    Example:
        >>> all_materials = list_all_materials()
        >>> print(f"Baza zawiera {len(all_materials)} materiałów")

    Note:
        Cache'owane (maxsize=1) - stałe dane.
    """
    return sorted(MATERIAL_DATABASE.keys())


@lru_cache(maxsize=1)
def get_materials_by_category() -> Dict[MaterialCategory, List[str]]:
    """
    Zwróć materiały pogrupowane według kategorii (cached).

    Returns:
        Słownik {kategoria: [lista kodów]}

    Example:
        >>> by_cat = get_materials_by_category()
        >>> print(f"Engineering plastics: {len(by_cat[MaterialCategory.ENGINEERING])}")

    Note:
        Cache'owane (maxsize=1) - stałe dane.
    """
    result = {cat: [] for cat in MaterialCategory}

    for code, data in MATERIAL_DATABASE.items():
        category = data.get('category')
        if category:
            result[category].append(code)

    for cat in result:
        result[cat] = sorted(result[cat])

    return result


def compare_materials(material_codes: List[str]) -> Dict[str, Dict[str, Any]]:
    """
    Porównaj właściwości kilku materiałów.
    
    Args:
        material_codes: Lista kodów materiałów do porównania
        
    Returns:
        Słownik z właściwościami do porównania
        
    Example:
        >>> comparison = compare_materials(['ABS', 'PC', 'PA66'])
        >>> for code, props in comparison.items():
        ...     logger.info(f"{code}: HDT={props['hdt']}°C")
    """
    result = {}
    
    for code in material_codes:
        material = get_material(code)
        if not material:
            continue
            
        thermal = material.get('thermal', {})
        processing = material.get('processing', {})
        thermal_mech = material.get('thermal_mechanical', {})
        other = material.get('other', {})
        
        shrinkage = other.get('shrinkage', {})
        if isinstance(shrinkage, dict):
            shrinkage_val = shrinkage.get('typical')
        else:
            shrinkage_val = shrinkage
        
        result[code] = {
            'name': material.get('name_en', code),
            'category': material.get('category', MaterialCategory.COMMODITY).value,
            'morphology': material.get('morphology', Morphology.AMORPHOUS).value,
            'k': thermal.get('k'),
            'Cp': thermal.get('Cp'),
            'rho': thermal.get('rho'),
            'melt_temp': processing.get('melt_temp', {}).get('typical'),
            'mold_temp': processing.get('mold_temp', {}).get('typical'),
            'hdt': thermal_mech.get('heat_deflection_temp'),
            'Tg': thermal_mech.get('glass_transition'),
            'Tm': thermal_mech.get('melting_point'),
            'shrinkage': shrinkage_val,
            'water_absorption': other.get('water_absorption'),
        }
    
    return result


def calculate_thermal_diffusivity(material_code: str) -> Optional[float]:
    """
    Oblicz dyfuzyjność termiczną z właściwości materiału.
    
    Args:
        material_code: Kod materiału
        
    Returns:
        Obliczona dyfuzyjność alpha [m²/s] lub None
        
    Formula:
        alpha = k / (rho * Cp)
    """
    thermal = get_thermal_properties(material_code)
    if not thermal:
        return None
    
    k = thermal.get('k')
    rho = thermal.get('rho')
    Cp = thermal.get('Cp')
    
    if k and rho and Cp:
        return k / (rho * Cp)
    return None


def validate_thermal_data(material_code: str, tolerance: float = 0.15) -> Tuple[bool, str]:
    """
    Sprawdź spójność danych termicznych materiału.
    
    Args:
        material_code: Kod materiału
        tolerance: Dopuszczalny błąd względny (domyślnie 15%)
        
    Returns:
        Tuple (czy_poprawne, komunikat)
        
    Example:
        >>> valid, msg = validate_thermal_data('ABS')
        >>> if not valid:
        ...     logger.info(f"Błąd: {msg}")
    """
    thermal = get_thermal_properties(material_code)
    if not thermal:
        return False, f"Materiał {material_code} nie znaleziony"
    
    k = thermal.get('k')
    rho = thermal.get('rho')
    Cp = thermal.get('Cp')
    alpha_given = thermal.get('alpha')
    
    if not all([k, rho, Cp]):
        return False, "Brak wymaganych właściwości (k, rho, Cp)"
    
    if not alpha_given:
        return False, "Brak podanej wartości alpha"
    
    alpha_calc = k / (rho * Cp)
    relative_error = abs(alpha_calc - alpha_given) / alpha_given
    
    if relative_error > tolerance:
        return False, (
            f"Niespójność alpha: podane={alpha_given:.2e}, "
            f"obliczone={alpha_calc:.2e}, błąd={relative_error*100:.1f}%"
        )
    
    return True, "Dane termiczne spójne"


def get_recommended_cooling_time(
    material_code: str,
    wall_thickness: float,
    safety_factor: float = 1.2
) -> Optional[float]:
    """
    Oszacuj czas chłodzenia dla danego materiału i grubości ścianki.
    
    Args:
        material_code: Kod materiału
        wall_thickness: Grubość ścianki [mm]
        safety_factor: Współczynnik bezpieczeństwa (domyślnie 1.2)
        
    Returns:
        Szacowany czas chłodzenia [s] lub None
        
    Note:
        Używa uproszczonego wzoru: t = (s²/π²α) * ln(4(Tm-Tw)/(π(Te-Tw)))
        gdzie s=grubość, α=dyfuzyjność, Tm=temp.masy, Tw=temp.formy, Te=temp.wypychania
    """
    material = get_material(material_code)
    if not material:
        return None
    
    thermal = material.get('thermal', {})
    processing = material.get('processing', {})
    
    alpha = thermal.get('alpha')
    if not alpha:
        # Oblicz jeśli brak
        k = thermal.get('k')
        rho = thermal.get('rho')
        Cp = thermal.get('Cp')
        if k and rho and Cp:
            alpha = k / (rho * Cp)
        else:
            return None
    
    melt_temp = processing.get('melt_temp', {}).get('typical')
    mold_temp = processing.get('mold_temp', {}).get('typical')
    ejection_temp = processing.get('ejection_temp')
    
    if not all([melt_temp, mold_temp, ejection_temp]):
        return None
    
    # Konwersja grubości na metry
    s = wall_thickness / 1000
    
    # Wzór uproszczony
    import math
    
    Tm, Tw, Te = melt_temp, mold_temp, ejection_temp
    
    if Te <= Tw:
        return None
    
    arg = (4 * (Tm - Tw)) / (math.pi * (Te - Tw))
    if arg <= 0:
        return None
    
    cooling_time = (s**2 / (math.pi**2 * alpha)) * math.log(arg)
    
    return cooling_time * safety_factor


def get_material_for_cooling_calculation(material_code: str) -> Optional[Dict[str, float]]:
    """
    Pobierz dane materiału w formacie wymaganym przez cooling_calculations.py
    
    Args:
        material_code: Kod materiału
        
    Returns:
        Słownik kompatybilny z THERMAL_MATERIALS w cooling_calculations.py
        
    Example:
        >>> data = get_material_for_cooling_calculation('ABS')
        >>> # Użycie w cooling_calculations:
        >>> # THERMAL_MATERIALS['ABS'] = data
    """
    material = get_material(material_code)
    if not material:
        return None
    
    thermal = material.get('thermal', {})
    processing = material.get('processing', {})
    thermal_mech = material.get('thermal_mechanical', {})
    
    return {
        'k': thermal.get('k'),
        'Cp': thermal.get('Cp'),
        'rho': thermal.get('rho'),
        'alpha': thermal.get('alpha'),
        'Tmelt': processing.get('melt_temp', {}).get('typical'),
        'Tmold': processing.get('mold_temp', {}).get('typical'),
        'Teject': processing.get('ejection_temp'),
        'crystalline': material.get('crystalline', False),
        'Tg': thermal_mech.get('glass_transition'),
        'Tm': thermal_mech.get('melting_point'),
    }


def export_to_cooling_calculations_format() -> Dict[str, Dict[str, float]]:
    """
    Eksportuj całą bazę do formatu cooling_calculations.py
    
    Returns:
        Słownik THERMAL_MATERIALS gotowy do użycia
        
    Example:
        >>> THERMAL_MATERIALS = export_to_cooling_calculations_format()
    """
    result = {}
    
    for code in MATERIAL_DATABASE:
        data = get_material_for_cooling_calculation(code)
        if data:
            result[code] = data
    
    return result


def suggest_alternatives(material_code: str, reason: str = 'general') -> List[str]:
    """
    Zasugeruj alternatywne materiały.
    
    Args:
        material_code: Kod materiału bazowego
        reason: Powód szukania alternatywy:
            - 'higher_temp': wyższa temp. pracy
            - 'lower_cost': niższy koszt
            - 'better_impact': lepsza udarność
            - 'lower_shrinkage': niższy skurcz
            - 'general': ogólne podobne
            
    Returns:
        Lista kodów alternatywnych materiałów
        
    Example:
        >>> alts = suggest_alternatives('ABS', 'higher_temp')
        >>> print(f"Alternatywy dla ABS z wyższą HDT: {alts}")
    """
    material = get_material(material_code)
    if not material:
        return []
    
    category = material.get('category')
    morphology = material.get('morphology')
    thermal_mech = material.get('thermal_mechanical', {})
    current_hdt = thermal_mech.get('heat_deflection_temp', 0)
    
    alternatives = []
    
    # Definicje grup podobnych materiałów
    material_families = {
        'styrenics': ['PS', 'HIPS', 'SAN', 'ABS', 'ASA', 'MABS'],
        'polyamides': ['PA6', 'PA66', 'PA11', 'PA12', 'PA46', 'PA9T', 'PPA'],
        'polycarbonates': ['PC', 'PC_ABS', 'PC_PBT', 'PC_ASA'],
        'polyesters': ['PET', 'PETG', 'PBT', 'PCT_GF30'],
        'polyolefins': ['PP', 'HDPE', 'LDPE', 'LLDPE'],
        'high_performance': ['PPS', 'PEEK', 'PEI', 'PAI', 'LCP', 'PSU', 'PES', 'PPSU'],
        'elastomers': ['TPU', 'TPE_S', 'TPE_V', 'TPE_O', 'TPE_E', 'TPE_A'],
    }
    
    # Znajdź rodzinę materiału
    current_family = None
    for family, members in material_families.items():
        base_code = material_code.split('_')[0]
        if base_code in members or material_code in members:
            current_family = family
            break
    
    if reason == 'higher_temp':
        # Materiały z wyższą HDT
        for code, data in MATERIAL_DATABASE.items():
            if code == material_code:
                continue
            tm = data.get('thermal_mechanical', {})
            hdt = tm.get('heat_deflection_temp', 0)
            if hdt > current_hdt:
                # Preferuj tę samą kategorię
                if data.get('category') == category:
                    alternatives.append((code, hdt))
        alternatives.sort(key=lambda x: x[1], reverse=True)
        return [x[0] for x in alternatives[:5]]
    
    elif reason == 'lower_shrinkage':
        current_shrinkage = material.get('other', {}).get('shrinkage', {})
        if isinstance(current_shrinkage, dict):
            current_shrinkage = current_shrinkage.get('typical', 2.0)
        
        for code, data in MATERIAL_DATABASE.items():
            if code == material_code:
                continue
            shrinkage = data.get('other', {}).get('shrinkage', {})
            if isinstance(shrinkage, dict):
                shrinkage = shrinkage.get('typical', 999)
            if shrinkage < current_shrinkage:
                if data.get('category') == category:
                    alternatives.append((code, shrinkage))
        alternatives.sort(key=lambda x: x[1])
        return [x[0] for x in alternatives[:5]]
    
    elif reason == 'better_impact':
        current_impact = material.get('mechanical', {}).get('impact_strength', 0)
        
        for code, data in MATERIAL_DATABASE.items():
            if code == material_code:
                continue
            impact = data.get('mechanical', {}).get('impact_strength', 0)
            if impact > current_impact:
                if data.get('category') == category:
                    alternatives.append((code, impact))
        alternatives.sort(key=lambda x: x[1], reverse=True)
        return [x[0] for x in alternatives[:5]]
    
    else:  # general
        # Zwróć materiały z tej samej rodziny
        if current_family:
            family_members = material_families[current_family]
            return [m for m in family_members if m != material_code and m in MATERIAL_DATABASE][:5]
        else:
            # Zwróć materiały z tej samej kategorii i morfologii
            return search_materials(category=category, morphology=morphology)[:5]


def print_material_datasheet(material_code: str) -> str:
    """
    Generuj tekstową kartę materiałową.
    
    Args:
        material_code: Kod materiału
        
    Returns:
        Sformatowany tekst z danymi materiału
        
    Example:
        >>> print(print_material_datasheet('ABS'))
    """
    material = get_material(material_code)
    if not material:
        return f"Materiał {material_code} nie znaleziony w bazie."
    
    lines = []
    lines.append("=" * 70)
    lines.append(f"KARTA MATERIAŁOWA: {material_code}")
    lines.append("=" * 70)
    
    lines.append(f"\nNazwa (PL): {material.get('name_pl', 'N/A')}")
    lines.append(f"Nazwa (EN): {material.get('name_en', 'N/A')}")
    
    category = material.get('category')
    if category:
        lines.append(f"Kategoria: {category.value}")
    
    morphology = material.get('morphology')
    if morphology:
        lines.append(f"Morfologia: {morphology.value}")
    
    # Właściwości termiczne
    thermal = material.get('thermal', {})
    if thermal:
        lines.append("\n--- WŁAŚCIWOŚCI TERMICZNE ---")
        lines.append(f"Przewodność cieplna (k):     {thermal.get('k', 'N/A')} W/m·K")
        lines.append(f"Ciepło właściwe (Cp):        {thermal.get('Cp', 'N/A')} J/kg·K")
        lines.append(f"Gęstość (rho):               {thermal.get('rho', 'N/A')} kg/m³")
        alpha = thermal.get('alpha')
        if alpha:
            lines.append(f"Dyfuzyjność (alpha):         {alpha:.2e} m²/s")
    
    # Parametry przetwórstwa
    processing = material.get('processing', {})
    if processing:
        lines.append("\n--- PARAMETRY PRZETWÓRSTWA ---")
        
        melt = processing.get('melt_temp', {})
        if melt:
            lines.append(f"Temp. masy:     {melt.get('min', 'N/A')}-{melt.get('max', 'N/A')}°C (typ. {melt.get('typical', 'N/A')}°C)")
        
        mold = processing.get('mold_temp', {})
        if mold:
            lines.append(f"Temp. formy:    {mold.get('min', 'N/A')}-{mold.get('max', 'N/A')}°C (typ. {mold.get('typical', 'N/A')}°C)")
        
        lines.append(f"Temp. wypychania: {processing.get('ejection_temp', 'N/A')}°C")
        
        pressure = processing.get('injection_pressure', {})
        if pressure:
            lines.append(f"Ciśnienie wtrysku: {pressure.get('min', 'N/A')}-{pressure.get('max', 'N/A')} bar")
        
        drying = processing.get('drying', {})
        if drying:
            if drying.get('required', True):
                lines.append(f"Suszenie: {drying.get('temp', 'N/A')}°C / {drying.get('time', 'N/A')}h")
                lines.append(f"Max wilgotność: {drying.get('moisture', 'N/A')}%")
            else:
                lines.append("Suszenie: Nie wymagane")
    
    # Właściwości mechaniczne
    mechanical = material.get('mechanical', {})
    if mechanical:
        lines.append("\n--- WŁAŚCIWOŚCI MECHANICZNE ---")
        if 'tensile_strength' in mechanical:
            lines.append(f"Wytrzymałość na rozciąganie: {mechanical['tensile_strength']} MPa")
        if 'flexural_modulus' in mechanical:
            lines.append(f"Moduł zginania:              {mechanical['flexural_modulus']} MPa")
        if 'impact_strength' in mechanical:
            lines.append(f"Udarność (Charpy):           {mechanical['impact_strength']} kJ/m²")
        if 'elongation' in mechanical:
            lines.append(f"Wydłużenie przy zerwaniu:    {mechanical['elongation']}%")
        if 'hardness' in mechanical:
            lines.append(f"Twardość:                    {mechanical['hardness']}")
    
    # Właściwości termomechaniczne
    thermal_mech = material.get('thermal_mechanical', {})
    if thermal_mech:
        lines.append("\n--- WŁAŚCIWOŚCI TERMOMECHANICZNE ---")
        if 'heat_deflection_temp' in thermal_mech:
            lines.append(f"HDT (1.8 MPa):       {thermal_mech['heat_deflection_temp']}°C")
        if 'melting_point' in thermal_mech:
            lines.append(f"Temp. topnienia:     {thermal_mech['melting_point']}°C")
        if 'glass_transition' in thermal_mech:
            lines.append(f"Temp. zeszklenia:    {thermal_mech['glass_transition']}°C")
        if 'vicat_softening' in thermal_mech:
            lines.append(f"Vicat:               {thermal_mech['vicat_softening']}°C")
    
    # Inne właściwości
    other = material.get('other', {})
    if other:
        lines.append("\n--- INNE WŁAŚCIWOŚCI ---")
        shrinkage = other.get('shrinkage', {})
        if isinstance(shrinkage, dict):
            lines.append(f"Skurcz: {shrinkage.get('min', 'N/A')}-{shrinkage.get('max', 'N/A')}% (typ. {shrinkage.get('typical', 'N/A')}%)")
        if 'water_absorption' in other:
            lines.append(f"Absorpcja wody: {other['water_absorption']}%")
    
    # Zastosowania
    applications = material.get('applications', [])
    if applications:
        lines.append("\n--- ZASTOSOWANIA ---")
        for app in applications:
            lines.append(f"  • {app}")
    
    # Zalety
    advantages = material.get('advantages', [])
    if advantages:
        lines.append("\n--- ZALETY ---")
        for adv in advantages:
            lines.append(f"  + {adv}")
    
    # Wady
    disadvantages = material.get('disadvantages', [])
    if disadvantages:
        lines.append("\n--- WADY ---")
        for dis in disadvantages:
            lines.append(f"  - {dis}")
    
    # Nazwy handlowe
    trade_names = material.get('trade_names', [])
    if trade_names:
        lines.append(f"\nNazwy handlowe: {', '.join(trade_names)}")
    
    lines.append("\n" + "=" * 70)
    
    return "\n".join(lines)


# =============================================================================
# MAPOWANIE NAZW ALTERNATYWNYCH
# =============================================================================

MATERIAL_ALIASES = {
    # Poliolefiny
    'POLYPROPYLENE': 'PP',
    'PP_HOMO': 'PP',
    'PP_COPO': 'PP_COPOLYMER',
    'PP_HOMOPOLYMER': 'PP',
    'POLYETHYLENE': 'HDPE',
    'PE_HD': 'HDPE',
    'PE_LD': 'LDPE',
    'PE_LLD': 'LLDPE',
    
    # Styreny
    'POLYSTYRENE': 'PS',
    'GPPS': 'PS',
    'PS_GP': 'PS',
    'PS_HIPS': 'HIPS',
    'PS_HI': 'HIPS',
    
    # Poliamidy
    'NYLON6': 'PA6',
    'NYLON66': 'PA66',
    'NYLON_6': 'PA6',
    'NYLON_66': 'PA66',
    'POLYAMIDE6': 'PA6',
    'POLYAMIDE66': 'PA66',
    
    # PVC
    'PVC_U': 'PVC_RIGID',
    'PVC_P': 'PVC_FLEXIBLE',
    'UPVC': 'PVC_RIGID',
    'RPVC': 'PVC_RIGID',
    
    # Poliwęglany
    'POLYCARBONATE': 'PC',
    
    # Acetale
    'ACETAL': 'POM',
    'DELRIN': 'POM',
    'POLYACETAL': 'POM',
    'POLYOXYMETHYLENE': 'POM',
    
    # Poliestry
    'POLYESTER': 'PET',
    
    # Akryle
    'ACRYLIC': 'PMMA',
    'PLEXIGLAS': 'PMMA',
    'PERSPEX': 'PMMA',
    
    # Elastomery
    'POLYURETHANE': 'TPU',
    
    # Wysokowydajne
    'ULTEM': 'PEI',
    'TORLON': 'PAI',
}


@lru_cache(maxsize=500)
def resolve_material_alias(name: str) -> str:
    """
    Rozwiąż alias nazwy materiału do kodu standardowego (cached).

    Args:
        name: Nazwa lub alias materiału

    Returns:
        Standardowy kod materiału

    Example:
        >>> resolve_material_alias('NYLON66')
        'PA66'
        >>> resolve_material_alias('DELRIN')
        'POM'

    Note:
        Cache'owane (maxsize=500) dla szybszego dostępu.
    """
    upper_name = name.upper().replace('-', '_').replace(' ', '_')

    # Sprawdź czy już jest kodem
    if upper_name in MATERIAL_DATABASE:
        return upper_name

    # Sprawdź aliasy
    return MATERIAL_ALIASES.get(upper_name, upper_name)


# =============================================================================
# STATYSTYKI BAZY
# =============================================================================

def get_database_stats() -> Dict[str, Any]:
    """
    Pobierz statystyki bazy danych materiałów.
    
    Returns:
        Słownik ze statystykami
        
    Example:
        >>> stats = get_database_stats()
        >>> print(f"Materiałów: {stats['total_count']}")
    """
    total = len(MATERIAL_DATABASE)
    
    by_category = {}
    by_morphology = {}
    glass_filled = 0
    carbon_filled = 0
    
    for code, data in MATERIAL_DATABASE.items():
        # Kategorie
        cat = data.get('category')
        if cat:
            cat_name = cat.value
            by_category[cat_name] = by_category.get(cat_name, 0) + 1
        
        # Morfologia
        morph = data.get('morphology')
        if morph:
            morph_name = morph.value
            by_morphology[morph_name] = by_morphology.get(morph_name, 0) + 1
        
        # Wzmocnienia
        if 'GF' in code:
            glass_filled += 1
        if 'CF' in code:
            carbon_filled += 1
    
    return {
        'total_count': total,
        'by_category': by_category,
        'by_morphology': by_morphology,
        'glass_filled_count': glass_filled,
        'carbon_filled_count': carbon_filled,
        'unfilled_count': total - glass_filled - carbon_filled,
    }


# =============================================================================
# GŁÓWNA FUNKCJA TESTOWA
# =============================================================================

if __name__ == "__main__":
    logger.info("=" * 70)
    logger.info("ZINTEGROWANA BAZA DANYCH MATERIAŁÓW - TEST")
    logger.info("=" * 70)
    
    # Statystyki
    stats = get_database_stats()
    logger.info(f"\nLiczba materiałów w bazie: {stats['total_count']}")
    logger.info("\nPo kategoriach:")
    for cat, count in stats['by_category'].items():
        logger.info(f"  {cat}: {count}")
    logger.info("\nPo morfologii:")
    for morph, count in stats['by_morphology'].items():
        logger.info(f"  {morph}: {count}")
    logger.info(f"\nWzmocnione włóknem szklanym: {stats['glass_filled_count']}")
    logger.info(f"Wzmocnione włóknem węglowym: {stats['carbon_filled_count']}")
    
    # Test pojedynczego materiału
    logger.info("\n" + "=" * 70)
    logger.info("PRZYKŁADOWA KARTA MATERIAŁOWA:")
    logger.info(print_material_datasheet('ABS'))
    
    # Test wyszukiwania
    logger.info("\n" + "=" * 70)
    logger.info("TEST WYSZUKIWANIA: Engineering plastics z HDT > 150°C")
    results = search_materials(
        category=MaterialCategory.ENGINEERING,
        min_hdt=150
    )
    logger.info(f"Znaleziono {len(results)} materiałów: {results[:10]}...")
    
    # Test porównania
    logger.info("\n" + "=" * 70)
    logger.info("PORÓWNANIE ABS vs PC vs PA66:")
    comparison = compare_materials(['ABS', 'PC', 'PA66'])
    for code, props in comparison.items():
        logger.info(f"\n{code}:")
        logger.info(f"  HDT: {props['hdt']}°C")
        logger.info(f"  Skurcz: {props['shrinkage']}%")
        logger.info(f"  k: {props['k']} W/m·K")
    
    # Test czasu chłodzenia
    logger.info("\n" + "=" * 70)
    logger.info("SZACOWANY CZAS CHŁODZENIA (grubość 3mm):")
    for mat in ['PP', 'ABS', 'PC', 'PA66']:
        ct = get_recommended_cooling_time(mat, 3.0)
        if ct:
            logger.info(f"  {mat}: {ct:.1f} s")
    
    logger.info("\n" + "=" * 70)
    logger.info("BAZA DANYCH GOTOWA DO UŻYCIA")
    logger.info("=" * 70)
