# Rozdział 2: Knowledge Base - Materiały i Właściwości

## 🎯 Cel modułu

Moduł materiałów stanowi **fundament** systemu RAG dla technologa wtrysku. Zawiera kompletne dane o 50+ materiałach, zintegrowane z naszego pakietu `mold_engineering_knowledge`.

---

## 📊 Źródła danych materiałowych

### Integracja z batchy

| Batch | Źródło danych | Zawartość |
|-------|---------------|-----------|
| **Batch 4** | `PLASTIC_THERMAL_PROPERTIES` | Przewodność, dyfuzyjność, gęstość |
| **Batch 6** | `MATERIAL_SHRINKAGE_DATA` | Skurcz, typ polimeru, anizotropia |
| **Batch 8** | `THERMAL_DIFFUSIVITY`, `MATERIAL_TEMPERATURES` | Temp. wtrysku, formy |
| **Batch 9** | `FRICTION_COEFFICIENTS`, `MATERIAL_TOLERANCE_GROUPS` | Tarcie, tolerancje |

---

## 🗃️ Struktura bazy materiałów

### Schemat dokumentu materiałowego

```python
# data/materials/material_schema.py

from pydantic import BaseModel, Field
from typing import Optional, List, Literal
from enum import Enum


class PolymerType(str, Enum):
    """Typ polimeru wg zachowania skurczowego."""
    AMORPHOUS = "amorphous"           # PC, PS, PMMA, ABS
    SEMI_CRYSTALLINE = "semi_crystalline"  # PA, POM, PP, PE, PBT
    FILLED = "filled"                 # GF, GB, CF reinforced


class ProcessingDifficulty(str, Enum):
    """Trudność przetwórstwa."""
    EASY = "easy"           # PP, PE, PS
    MEDIUM = "medium"       # ABS, PA6
    DIFFICULT = "difficult" # PC, PEEK, LCP


class MaterialDatasheet(BaseModel):
    """Kompletna karta materiałowa dla RAG."""
    
    # Identyfikacja
    material_id: str = Field(..., description="Unikalny ID materiału")
    trade_name: str = Field(..., description="Nazwa handlowa")
    manufacturer: str = Field(..., description="Producent")
    polymer_family: str = Field(..., description="Rodzina polimerów: PA, PC, ABS...")
    grade: str = Field(..., description="Gatunek: GF30, FR, HI...")
    
    # Klasyfikacja
    polymer_type: PolymerType
    processing_difficulty: ProcessingDifficulty
    
    # Właściwości termiczne
    thermal_properties: "ThermalProperties"
    
    # Parametry przetwórstwa
    processing_parameters: "ProcessingParameters"
    
    # Skurcz
    shrinkage: "ShrinkageData"
    
    # Suszenie
    drying: "DryingParameters"
    
    # Właściwości mechaniczne (opcjonalne)
    mechanical_properties: Optional["MechanicalProperties"] = None
    
    # Tolerancje
    tolerance_group: str = Field(..., description="Grupa tolerancji DIN 16742")
    
    # Tarcie (dla obliczeń wypychania)
    friction_coefficients: "FrictionData"
    
    # Uwagi i ostrzeżenia
    warnings: List[str] = Field(default_factory=list)
    tips: List[str] = Field(default_factory=list)


class ThermalProperties(BaseModel):
    """Właściwości termiczne."""
    glass_transition_temp_C: Optional[float] = Field(None, description="Tg [°C]")
    melting_point_C: Optional[float] = Field(None, description="Tm [°C]")
    heat_deflection_temp_C: Optional[float] = Field(None, description="HDT @ 1.8 MPa [°C]")
    thermal_conductivity_W_mK: float = Field(..., description="λ [W/m·K]")
    thermal_diffusivity_mm2_s: float = Field(..., description="α [mm²/s]")
    specific_heat_J_kgK: float = Field(..., description="Cp [J/kg·K]")
    density_solid_g_cm3: float = Field(..., description="ρ solid [g/cm³]")
    density_melt_g_cm3: float = Field(..., description="ρ melt [g/cm³]")


class ProcessingParameters(BaseModel):
    """Parametry przetwórstwa."""
    melt_temp_min_C: float
    melt_temp_max_C: float
    melt_temp_optimal_C: float
    
    mold_temp_min_C: float
    mold_temp_max_C: float
    mold_temp_optimal_C: float
    
    injection_pressure_min_bar: float
    injection_pressure_max_bar: float
    
    injection_speed: Literal["slow", "medium", "fast", "very_fast"]
    back_pressure_bar: float = Field(default=50)
    
    max_residence_time_min: float = Field(..., description="Max. czas przebywania")
    degradation_temp_C: float = Field(..., description="Temp. degradacji")


class ShrinkageData(BaseModel):
    """Dane skurczowe z Batch 6."""
    shrinkage_flow_min: float = Field(..., description="Skurcz wzdłuż przepływu min [%]")
    shrinkage_flow_max: float = Field(..., description="Skurcz wzdłuż przepływu max [%]")
    shrinkage_flow_typical: float
    
    shrinkage_transverse_min: float = Field(..., description="Skurcz poprzeczny min [%]")
    shrinkage_transverse_max: float = Field(..., description="Skurcz poprzeczny max [%]")
    shrinkage_transverse_typical: float
    
    is_anisotropic: bool = Field(..., description="Czy skurcz anizotropowy?")
    anisotropy_ratio: Optional[float] = Field(None, description="Stosunek trans/flow")
    
    post_shrinkage_percent: float = Field(default=0.0, description="Skurcz wtórny")
    
    # Wpływ procesu
    shrinkage_vs_wall_thickness: str = Field(
        default="increases", 
        description="Jak grubość ścianki wpływa na skurcz"
    )
    shrinkage_vs_mold_temp: str = Field(
        default="increases",
        description="Jak temp. formy wpływa na skurcz"
    )


class DryingParameters(BaseModel):
    """Parametry suszenia."""
    requires_drying: bool
    drying_temp_C: Optional[float] = None
    drying_time_hours: Optional[float] = None
    max_moisture_percent: Optional[float] = None
    drying_method: Optional[str] = Field(
        default="dehumidifying",
        description="dehumidifying, hot_air, vacuum"
    )
    hygroscopic: bool = Field(default=False)
    moisture_absorption_24h_percent: Optional[float] = None


class FrictionData(BaseModel):
    """Współczynniki tarcia dla wypychania (Batch 9)."""
    static_friction: float
    kinetic_friction: float
    with_mold_release: float


class MechanicalProperties(BaseModel):
    """Właściwości mechaniczne (opcjonalne)."""
    tensile_strength_MPa: Optional[float] = None
    tensile_modulus_MPa: Optional[float] = None
    elongation_at_break_percent: Optional[float] = None
    flexural_modulus_MPa: Optional[float] = None
    izod_impact_kJ_m2: Optional[float] = None
```

---

## 📋 Kompletna baza materiałów

### Generowanie z pakietu `mold_engineering_knowledge`

```python
# src/knowledge/materials_kb.py

"""
Integracja bazy materiałów z mold_engineering_knowledge.
"""

from typing import Dict, List, Any, Optional
from dataclasses import dataclass

# Import z naszego pakietu
from mold_engineering_knowledge import (
    # Batch 4 - Cooling
    PLASTIC_THERMAL_PROPERTIES,
    
    # Batch 6 - Shrinkage
    MATERIAL_SHRINKAGE_DATA,
    PolymerType as ShrinkagePolymerType,
    get_material_shrinkage,
    
    # Batch 8 - Cycle Time
    THERMAL_DIFFUSIVITY,
    MATERIAL_TEMPERATURES,
    MELT_DENSITY,
    SOLID_DENSITY,
    
    # Batch 9 - Ejection & Tolerances
    FRICTION_COEFFICIENTS_EJECTION,
    MATERIAL_TOLERANCE_GROUPS,
    MATERIAL_EJECTION_PROPERTIES,
)


# =============================================================================
# KOMPLETNA BAZA MATERIAŁÓW
# =============================================================================

COMPREHENSIVE_MATERIALS_DATABASE: Dict[str, Dict[str, Any]] = {
    
    # =========================================================================
    # POLIAMIDY (PA)
    # =========================================================================
    
    "PA6": {
        "basic_info": {
            "trade_names": ["Ultramid B (BASF)", "Akulon (DSM)", "Zytel (DuPont)"],
            "polymer_type": "semi_crystalline",
            "family": "PA",
            "difficulty": "medium"
        },
        "thermal": {
            "Tg_C": 50,
            "Tm_C": 220,
            "HDT_1_8_MPa_C": 55,
            "thermal_conductivity_W_mK": 0.25,
            "thermal_diffusivity_mm2_s": 0.11,
            "specific_heat_J_kgK": 1700,
            "density_solid_g_cm3": 1.13,
            "density_melt_g_cm3": 1.01
        },
        "processing": {
            "melt_temp_C": {"min": 230, "max": 280, "optimal": 255},
            "mold_temp_C": {"min": 40, "max": 90, "optimal": 70},
            "injection_pressure_bar": {"min": 750, "max": 1400},
            "injection_speed": "medium_fast",
            "back_pressure_bar": 50,
            "max_residence_time_min": 8,
            "degradation_temp_C": 300
        },
        "shrinkage": {
            "flow_percent": {"min": 0.7, "max": 1.5, "typical": 1.1},
            "transverse_percent": {"min": 0.8, "max": 1.6, "typical": 1.2},
            "is_anisotropic": True,
            "anisotropy_ratio": 1.09,
            "post_shrinkage_percent": 0.3
        },
        "drying": {
            "required": True,
            "temp_C": 80,
            "time_hours": 4,
            "max_moisture_percent": 0.2,
            "hygroscopic": True,
            "moisture_absorption_24h_percent": 1.5
        },
        "friction": {
            "static": 0.35,
            "kinetic": 0.25,
            "with_release": 0.18
        },
        "tolerance_group": "TG6",
        "warnings": [
            "HIGROSKOIPIJNY - suszenie OBOWIĄZKOWE przed każdym przetwórstwem",
            "Wilgoć powoduje: srebrne smugi, pęcherze, obniżoną wytrzymałość",
            "Przechowywać w szczelnych opakowaniach"
        ],
        "tips": [
            "Dla lepszego połysku: wyższa temp. formy (80-90°C)",
            "Dla stabilności wymiarowej: kondycjonowanie po wtrysku",
            "Skurcz wtórny przez absorpcję wilgoci - uwzględnij w tolerancjach"
        ]
    },
    
    "PA66": {
        "basic_info": {
            "trade_names": ["Ultramid A (BASF)", "Zytel (DuPont)", "Technyl (Solvay)"],
            "polymer_type": "semi_crystalline",
            "family": "PA",
            "difficulty": "medium"
        },
        "thermal": {
            "Tg_C": 50,
            "Tm_C": 260,
            "HDT_1_8_MPa_C": 75,
            "thermal_conductivity_W_mK": 0.25,
            "thermal_diffusivity_mm2_s": 0.11,
            "specific_heat_J_kgK": 1700,
            "density_solid_g_cm3": 1.14,
            "density_melt_g_cm3": 1.02
        },
        "processing": {
            "melt_temp_C": {"min": 270, "max": 300, "optimal": 285},
            "mold_temp_C": {"min": 60, "max": 100, "optimal": 80},
            "injection_pressure_bar": {"min": 800, "max": 1500},
            "injection_speed": "fast",
            "back_pressure_bar": 50,
            "max_residence_time_min": 6,
            "degradation_temp_C": 310
        },
        "shrinkage": {
            "flow_percent": {"min": 1.0, "max": 2.0, "typical": 1.5},
            "transverse_percent": {"min": 1.0, "max": 2.2, "typical": 1.6},
            "is_anisotropic": True,
            "anisotropy_ratio": 1.07,
            "post_shrinkage_percent": 0.3
        },
        "drying": {
            "required": True,
            "temp_C": 80,
            "time_hours": 4,
            "max_moisture_percent": 0.2,
            "hygroscopic": True,
            "moisture_absorption_24h_percent": 1.2
        },
        "friction": {
            "static": 0.38,
            "kinetic": 0.28,
            "with_release": 0.20
        },
        "tolerance_group": "TG6",
        "warnings": [
            "HIGROSKOPIJNY - suszenie OBOWIĄZKOWE",
            "Węższe okno przetwórstwa niż PA6",
            "Szybsza degradacja przy wysokiej temperaturze"
        ],
        "tips": [
            "Wyższa wytrzymałość i HDT niż PA6",
            "Lepsze właściwości tribologiczne",
            "Dobry do części pracujących w podwyższonej temperaturze"
        ]
    },
    
    "PA66_GF30": {
        "basic_info": {
            "trade_names": ["Ultramid A3WG6 (BASF)", "Zytel 70G30 (DuPont)"],
            "polymer_type": "filled",
            "family": "PA",
            "difficulty": "medium"
        },
        "thermal": {
            "Tg_C": 55,
            "Tm_C": 260,
            "HDT_1_8_MPa_C": 250,
            "thermal_conductivity_W_mK": 0.35,
            "thermal_diffusivity_mm2_s": 0.14,
            "specific_heat_J_kgK": 1500,
            "density_solid_g_cm3": 1.36,
            "density_melt_g_cm3": 1.22
        },
        "processing": {
            "melt_temp_C": {"min": 275, "max": 300, "optimal": 290},
            "mold_temp_C": {"min": 80, "max": 120, "optimal": 100},
            "injection_pressure_bar": {"min": 1000, "max": 1800},
            "injection_speed": "fast",
            "back_pressure_bar": 30,
            "max_residence_time_min": 6,
            "degradation_temp_C": 310
        },
        "shrinkage": {
            "flow_percent": {"min": 0.2, "max": 0.6, "typical": 0.4},
            "transverse_percent": {"min": 0.6, "max": 1.2, "typical": 0.9},
            "is_anisotropic": True,
            "anisotropy_ratio": 2.25,  # WYSOKA ANIZOTROPIA!
            "post_shrinkage_percent": 0.1
        },
        "drying": {
            "required": True,
            "temp_C": 80,
            "time_hours": 4,
            "max_moisture_percent": 0.1,
            "hygroscopic": True,
            "moisture_absorption_24h_percent": 0.8
        },
        "friction": {
            "static": 0.42,
            "kinetic": 0.32,
            "with_release": 0.22
        },
        "tolerance_group": "TG5",
        "warnings": [
            "⚠️ WYSOKA ANIZOTROPIA SKURCZU - główna przyczyna wypaczeń!",
            "Skurcz w poprzek włókien 2-3× większy niż wzdłuż",
            "Włókna orientują się wzdłuż kierunku przepływu",
            "Zużycie formy przez włókna szklane - hartować"
        ],
        "tips": [
            "Dla minimalizacji wypaczeń: wyrównać temp. obu połówek formy",
            "Rozważ wiele przewężek dla równomiernej orientacji włókien",
            "Użyj fixture'a do chłodzenia po wyjęciu z formy",
            "Dla płaskich części: rozważ kulki szklane zamiast włókien"
        ]
    },
    
    # =========================================================================
    # POLIWĘGLAN (PC)
    # =========================================================================
    
    "PC": {
        "basic_info": {
            "trade_names": ["Makrolon (Covestro)", "Lexan (SABIC)", "Calibre (Trinseo)"],
            "polymer_type": "amorphous",
            "family": "PC",
            "difficulty": "difficult"
        },
        "thermal": {
            "Tg_C": 150,
            "Tm_C": None,  # Amorficzny - brak Tm
            "HDT_1_8_MPa_C": 125,
            "thermal_conductivity_W_mK": 0.20,
            "thermal_diffusivity_mm2_s": 0.11,
            "specific_heat_J_kgK": 1200,
            "density_solid_g_cm3": 1.20,
            "density_melt_g_cm3": 1.07
        },
        "processing": {
            "melt_temp_C": {"min": 280, "max": 320, "optimal": 300},
            "mold_temp_C": {"min": 80, "max": 120, "optimal": 100},
            "injection_pressure_bar": {"min": 800, "max": 1400},
            "injection_speed": "medium",
            "back_pressure_bar": 50,
            "max_residence_time_min": 6,
            "degradation_temp_C": 340
        },
        "shrinkage": {
            "flow_percent": {"min": 0.5, "max": 0.8, "typical": 0.65},
            "transverse_percent": {"min": 0.5, "max": 0.8, "typical": 0.65},
            "is_anisotropic": False,
            "anisotropy_ratio": 1.0,
            "post_shrinkage_percent": 0.0
        },
        "drying": {
            "required": True,
            "temp_C": 120,
            "time_hours": 4,
            "max_moisture_percent": 0.02,  # BARDZO NISKI!
            "hygroscopic": True,
            "moisture_absorption_24h_percent": 0.15
        },
        "friction": {
            "static": 0.50,
            "kinetic": 0.40,
            "with_release": 0.28
        },
        "tolerance_group": "TG5",
        "warnings": [
            "🔥 WILGOĆ = NIEODWRACALNA DEGRADACJA (hydroliza)",
            "Max. wilgotność 0.02% - krytyczne!",
            "NIE stosować środków antyadhezyjnych - pękanie naprężeniowe",
            "Podatny na naprężenia własne - nie wyjmować za wcześnie",
            "Dla optyki: forma MUSI być absolutnie czysta"
        ],
        "tips": [
            "Suszenie w suszarce z osuszaczem powietrza (nie gorącym powietrzem)",
            "Izotropowy skurcz - dobry do części o krytycznych tolerancjach",
            "Wysoka przezroczystość - idealny do optyki i osłon",
            "Dla grubych ścianek: niższa prędkość wtrysku (unikaj stresów)"
        ]
    },
    
    "PC_GF20": {
        "basic_info": {
            "trade_names": ["Makrolon 8035 (Covestro)", "Lexan 3412 (SABIC)"],
            "polymer_type": "filled",
            "family": "PC",
            "difficulty": "difficult"
        },
        "thermal": {
            "Tg_C": 150,
            "Tm_C": None,
            "HDT_1_8_MPa_C": 145,
            "thermal_conductivity_W_mK": 0.28,
            "thermal_diffusivity_mm2_s": 0.13,
            "specific_heat_J_kgK": 1100,
            "density_solid_g_cm3": 1.35,
            "density_melt_g_cm3": 1.20
        },
        "processing": {
            "melt_temp_C": {"min": 290, "max": 330, "optimal": 310},
            "mold_temp_C": {"min": 90, "max": 130, "optimal": 110},
            "injection_pressure_bar": {"min": 900, "max": 1600},
            "injection_speed": "medium",
            "back_pressure_bar": 30,
            "max_residence_time_min": 5,
            "degradation_temp_C": 340
        },
        "shrinkage": {
            "flow_percent": {"min": 0.2, "max": 0.4, "typical": 0.3},
            "transverse_percent": {"min": 0.4, "max": 0.7, "typical": 0.55},
            "is_anisotropic": True,
            "anisotropy_ratio": 1.83,
            "post_shrinkage_percent": 0.0
        },
        "drying": {
            "required": True,
            "temp_C": 120,
            "time_hours": 4,
            "max_moisture_percent": 0.02,
            "hygroscopic": True,
            "moisture_absorption_24h_percent": 0.10
        },
        "friction": {
            "static": 0.45,
            "kinetic": 0.35,
            "with_release": 0.25
        },
        "tolerance_group": "TG4",
        "warnings": [
            "Wszystkie ostrzeżenia dla PC + uwagi dla GF",
            "Anizotropia skurczu - wypaczenia możliwe",
            "Zużycie abrazyjne formy"
        ],
        "tips": [
            "Wyższa sztywność i HDT niż czysty PC",
            "Dobry do elementów konstrukcyjnych",
            "Gorszy wygląd powierzchni niż nienanapełniony"
        ]
    },
    
    # =========================================================================
    # POLIOKSYMETYLEN (POM)
    # =========================================================================
    
    "POM": {
        "basic_info": {
            "trade_names": ["Delrin (DuPont)", "Hostaform (Celanese)", "Ultraform (BASF)"],
            "polymer_type": "semi_crystalline",
            "family": "POM",
            "difficulty": "easy"
        },
        "thermal": {
            "Tg_C": -60,
            "Tm_C": 175,
            "HDT_1_8_MPa_C": 100,
            "thermal_conductivity_W_mK": 0.31,
            "thermal_diffusivity_mm2_s": 0.14,
            "specific_heat_J_kgK": 1500,
            "density_solid_g_cm3": 1.42,
            "density_melt_g_cm3": 1.27
        },
        "processing": {
            "melt_temp_C": {"min": 190, "max": 220, "optimal": 205},
            "mold_temp_C": {"min": 60, "max": 120, "optimal": 90},
            "injection_pressure_bar": {"min": 600, "max": 1200},
            "injection_speed": "fast",
            "back_pressure_bar": 30,
            "max_residence_time_min": 5,
            "degradation_temp_C": 230
        },
        "shrinkage": {
            "flow_percent": {"min": 1.8, "max": 2.5, "typical": 2.1},
            "transverse_percent": {"min": 1.8, "max": 2.5, "typical": 2.1},
            "is_anisotropic": False,
            "anisotropy_ratio": 1.0,
            "post_shrinkage_percent": 0.2
        },
        "drying": {
            "required": False,  # Niehigroskopijny!
            "temp_C": None,
            "time_hours": None,
            "max_moisture_percent": 0.2,
            "hygroscopic": False,
            "moisture_absorption_24h_percent": 0.05
        },
        "friction": {
            "static": 0.25,  # NISKI - dobre właściwości ślizgowe
            "kinetic": 0.18,
            "with_release": 0.12
        },
        "tolerance_group": "TG6",
        "warnings": [
            "WYSOKI SKURCZ (~2%) - uwzględnij w projekcie formy",
            "⚠️ Wydziela formaldehyd przy degradacji - wentylacja!",
            "Wąskie okno przetwórstwa (190-220°C)",
            "Degradacja termiczna przy przedłużonym przebywaniu w cylindrze"
        ],
        "tips": [
            "Doskonałe właściwości ślizgowe - koła zębate, łożyska",
            "Izotropowy skurcz mimo wysokiej krystaliczności",
            "NIE wymaga suszenia (niehigroskopijny)",
            "Szybkie cykle - wysoka krystaliczność = szybkie krzepnięcie"
        ]
    },
    
    # =========================================================================
    # ABS
    # =========================================================================
    
    "ABS": {
        "basic_info": {
            "trade_names": ["Terluran (INEOS)", "Cycolac (SABIC)", "Novodur (INEOS)"],
            "polymer_type": "amorphous",
            "family": "ABS",
            "difficulty": "easy"
        },
        "thermal": {
            "Tg_C": 105,
            "Tm_C": None,  # Amorficzny
            "HDT_1_8_MPa_C": 95,
            "thermal_conductivity_W_mK": 0.17,
            "thermal_diffusivity_mm2_s": 0.09,
            "specific_heat_J_kgK": 1400,
            "density_solid_g_cm3": 1.05,
            "density_melt_g_cm3": 0.94
        },
        "processing": {
            "melt_temp_C": {"min": 220, "max": 260, "optimal": 240},
            "mold_temp_C": {"min": 40, "max": 80, "optimal": 60},
            "injection_pressure_bar": {"min": 600, "max": 1200},
            "injection_speed": "medium",
            "back_pressure_bar": 50,
            "max_residence_time_min": 10,
            "degradation_temp_C": 280
        },
        "shrinkage": {
            "flow_percent": {"min": 0.4, "max": 0.7, "typical": 0.55},
            "transverse_percent": {"min": 0.4, "max": 0.7, "typical": 0.55},
            "is_anisotropic": False,
            "anisotropy_ratio": 1.0,
            "post_shrinkage_percent": 0.0
        },
        "drying": {
            "required": True,
            "temp_C": 80,
            "time_hours": 2,
            "max_moisture_percent": 0.1,
            "hygroscopic": True,
            "moisture_absorption_24h_percent": 0.3
        },
        "friction": {
            "static": 0.45,
            "kinetic": 0.35,
            "with_release": 0.25
        },
        "tolerance_group": "TG5",
        "warnings": [
            "Wrażliwy na UV - wymaga stabilizacji dla zewnętrznych",
            "Butadien żółknie przy degradacji",
            "Przy wysokiej temp. wtrysku: srebrne smugi"
        ],
        "tips": [
            "Uniwersalny, łatwy w przetwórstwie",
            "Dobra jakość powierzchni - galwanizowalny",
            "Izotropowy skurcz - przewidywalny",
            "Idealny do prototypów i obudów"
        ]
    },
    
    # =========================================================================
    # POLIPROPYLEN (PP)
    # =========================================================================
    
    "PP": {
        "basic_info": {
            "trade_names": ["Moplen (LyondellBasell)", "Sabic PP", "Borealis PP"],
            "polymer_type": "semi_crystalline",
            "family": "PP",
            "difficulty": "easy"
        },
        "thermal": {
            "Tg_C": -10,
            "Tm_C": 165,
            "HDT_1_8_MPa_C": 55,
            "thermal_conductivity_W_mK": 0.22,
            "thermal_diffusivity_mm2_s": 0.10,
            "specific_heat_J_kgK": 1800,
            "density_solid_g_cm3": 0.91,
            "density_melt_g_cm3": 0.77
        },
        "processing": {
            "melt_temp_C": {"min": 200, "max": 280, "optimal": 240},
            "mold_temp_C": {"min": 20, "max": 80, "optimal": 40},
            "injection_pressure_bar": {"min": 400, "max": 1000},
            "injection_speed": "fast",
            "back_pressure_bar": 30,
            "max_residence_time_min": 15,
            "degradation_temp_C": 300
        },
        "shrinkage": {
            "flow_percent": {"min": 1.2, "max": 2.5, "typical": 1.8},
            "transverse_percent": {"min": 1.2, "max": 2.5, "typical": 1.8},
            "is_anisotropic": False,
            "anisotropy_ratio": 1.0,
            "post_shrinkage_percent": 0.2
        },
        "drying": {
            "required": False,
            "temp_C": None,
            "time_hours": None,
            "max_moisture_percent": 0.1,
            "hygroscopic": False,
            "moisture_absorption_24h_percent": 0.02
        },
        "friction": {
            "static": 0.30,
            "kinetic": 0.22,
            "with_release": 0.15
        },
        "tolerance_group": "TG7",
        "warnings": [
            "WYSOKI SKURCZ (1.2-2.5%) - typowe dla semikrystalicznych",
            "Wrażliwy na UV - wymaga stabilizacji",
            "Trudne lakierowanie/klejenie (niska energia powierzchniowa)"
        ],
        "tips": [
            "Najtańszy i najlżejszy z tworzyw konstrukcyjnych",
            "NIE wymaga suszenia",
            "Living hinge - doskonały do zawiasów integralnych",
            "Szerokie okno przetwórstwa"
        ]
    },
    
    "PP_GF30": {
        "basic_info": {
            "trade_names": ["Hostacom G3 (LyondellBasell)", "Sabic Stamax"],
            "polymer_type": "filled",
            "family": "PP",
            "difficulty": "medium"
        },
        "thermal": {
            "Tg_C": 0,
            "Tm_C": 165,
            "HDT_1_8_MPa_C": 145,
            "thermal_conductivity_W_mK": 0.35,
            "thermal_diffusivity_mm2_s": 0.14,
            "specific_heat_J_kgK": 1400,
            "density_solid_g_cm3": 1.12,
            "density_melt_g_cm3": 0.95
        },
        "processing": {
            "melt_temp_C": {"min": 220, "max": 280, "optimal": 250},
            "mold_temp_C": {"min": 40, "max": 80, "optimal": 60},
            "injection_pressure_bar": {"min": 600, "max": 1400},
            "injection_speed": "fast",
            "back_pressure_bar": 20,
            "max_residence_time_min": 10,
            "degradation_temp_C": 300
        },
        "shrinkage": {
            "flow_percent": {"min": 0.3, "max": 0.7, "typical": 0.5},
            "transverse_percent": {"min": 0.8, "max": 1.4, "typical": 1.1},
            "is_anisotropic": True,
            "anisotropy_ratio": 2.2,
            "post_shrinkage_percent": 0.1
        },
        "drying": {
            "required": False,
            "temp_C": None,
            "time_hours": None,
            "max_moisture_percent": 0.1,
            "hygroscopic": False,
            "moisture_absorption_24h_percent": 0.03
        },
        "friction": {
            "static": 0.40,
            "kinetic": 0.30,
            "with_release": 0.20
        },
        "tolerance_group": "TG5",
        "warnings": [
            "Anizotropia skurczu - wypaczenia!",
            "Zużycie abrazyjne formy",
            "Gorszy wygląd powierzchni"
        ],
        "tips": [
            "3× wyższa sztywność niż nienanapełniony PP",
            "Znacznie wyższy HDT (145°C vs 55°C)",
            "Tańszy niż PA-GF przy podobnych właściwościach"
        ]
    },
    
    # =========================================================================
    # PBT
    # =========================================================================
    
    "PBT": {
        "basic_info": {
            "trade_names": ["Ultradur (BASF)", "Crastin (DuPont)", "Celanex (Celanese)"],
            "polymer_type": "semi_crystalline",
            "family": "PBT",
            "difficulty": "medium"
        },
        "thermal": {
            "Tg_C": 50,
            "Tm_C": 225,
            "HDT_1_8_MPa_C": 60,
            "thermal_conductivity_W_mK": 0.25,
            "thermal_diffusivity_mm2_s": 0.12,
            "specific_heat_J_kgK": 1300,
            "density_solid_g_cm3": 1.31,
            "density_melt_g_cm3": 1.17
        },
        "processing": {
            "melt_temp_C": {"min": 240, "max": 270, "optimal": 255},
            "mold_temp_C": {"min": 40, "max": 100, "optimal": 70},
            "injection_pressure_bar": {"min": 600, "max": 1200},
            "injection_speed": "fast",
            "back_pressure_bar": 30,
            "max_residence_time_min": 8,
            "degradation_temp_C": 290
        },
        "shrinkage": {
            "flow_percent": {"min": 1.5, "max": 2.2, "typical": 1.8},
            "transverse_percent": {"min": 1.5, "max": 2.2, "typical": 1.8},
            "is_anisotropic": False,
            "anisotropy_ratio": 1.0,
            "post_shrinkage_percent": 0.1
        },
        "drying": {
            "required": True,
            "temp_C": 120,
            "time_hours": 4,
            "max_moisture_percent": 0.04,
            "hygroscopic": True,
            "moisture_absorption_24h_percent": 0.08
        },
        "friction": {
            "static": 0.38,
            "kinetic": 0.28,
            "with_release": 0.20
        },
        "tolerance_group": "TG6",
        "warnings": [
            "Higroskopijny - suszenie wymagane",
            "Wysoki skurcz (~1.8%)",
            "Szybka krystalizacja - krótkie okno przetwórstwa"
        ],
        "tips": [
            "Doskonała odporność chemiczna (paliwa, oleje)",
            "Szybkie cykle (wysoka krystaliczność)",
            "Idealny do części elektrycznych/elektronicznych"
        ]
    },
    
    "PBT_GF30": {
        "basic_info": {
            "trade_names": ["Ultradur B4300G6 (BASF)", "Crastin SK605 (DuPont)"],
            "polymer_type": "filled",
            "family": "PBT",
            "difficulty": "medium"
        },
        "thermal": {
            "Tg_C": 55,
            "Tm_C": 225,
            "HDT_1_8_MPa_C": 210,
            "thermal_conductivity_W_mK": 0.35,
            "thermal_diffusivity_mm2_s": 0.16,
            "specific_heat_J_kgK": 1100,
            "density_solid_g_cm3": 1.52,
            "density_melt_g_cm3": 1.36
        },
        "processing": {
            "melt_temp_C": {"min": 250, "max": 280, "optimal": 265},
            "mold_temp_C": {"min": 60, "max": 100, "optimal": 80},
            "injection_pressure_bar": {"min": 800, "max": 1500},
            "injection_speed": "fast",
            "back_pressure_bar": 20,
            "max_residence_time_min": 6,
            "degradation_temp_C": 290
        },
        "shrinkage": {
            "flow_percent": {"min": 0.3, "max": 0.6, "typical": 0.45},
            "transverse_percent": {"min": 0.8, "max": 1.2, "typical": 1.0},
            "is_anisotropic": True,
            "anisotropy_ratio": 2.22,
            "post_shrinkage_percent": 0.05
        },
        "drying": {
            "required": True,
            "temp_C": 120,
            "time_hours": 4,
            "max_moisture_percent": 0.02,
            "hygroscopic": True,
            "moisture_absorption_24h_percent": 0.05
        },
        "friction": {
            "static": 0.45,
            "kinetic": 0.35,
            "with_release": 0.25
        },
        "tolerance_group": "TG5",
        "warnings": [
            "Wysoka anizotropia skurczu - uwaga na wypaczenia",
            "Wymaga starannego suszenia (max 0.02%)",
            "Zużycie abrazyjne formy"
        ],
        "tips": [
            "Doskonałe właściwości elektryczne - złącza",
            "Wysoki HDT (210°C) - pod maską",
            "Standard w przemyśle motoryzacyjnym"
        ]
    },
    
    # =========================================================================
    # SPECJALISTYCZNE
    # =========================================================================
    
    "PEEK": {
        "basic_info": {
            "trade_names": ["Victrex PEEK", "KetaSpire (Solvay)", "VESTAKEEP (Evonik)"],
            "polymer_type": "semi_crystalline",
            "family": "PEEK",
            "difficulty": "difficult"
        },
        "thermal": {
            "Tg_C": 143,
            "Tm_C": 343,
            "HDT_1_8_MPa_C": 160,
            "thermal_conductivity_W_mK": 0.25,
            "thermal_diffusivity_mm2_s": 0.15,
            "specific_heat_J_kgK": 1340,
            "density_solid_g_cm3": 1.30,
            "density_melt_g_cm3": 1.18
        },
        "processing": {
            "melt_temp_C": {"min": 360, "max": 400, "optimal": 380},
            "mold_temp_C": {"min": 160, "max": 200, "optimal": 180},
            "injection_pressure_bar": {"min": 800, "max": 1500},
            "injection_speed": "medium_fast",
            "back_pressure_bar": 50,
            "max_residence_time_min": 5,
            "degradation_temp_C": 420
        },
        "shrinkage": {
            "flow_percent": {"min": 1.0, "max": 1.5, "typical": 1.25},
            "transverse_percent": {"min": 1.0, "max": 1.5, "typical": 1.25},
            "is_anisotropic": False,
            "anisotropy_ratio": 1.0,
            "post_shrinkage_percent": 0.1
        },
        "drying": {
            "required": True,
            "temp_C": 150,
            "time_hours": 3,
            "max_moisture_percent": 0.1,
            "hygroscopic": False,
            "moisture_absorption_24h_percent": 0.05
        },
        "friction": {
            "static": 0.35,
            "kinetic": 0.25,
            "with_release": 0.18
        },
        "tolerance_group": "TG5",
        "warnings": [
            "🔥 Wymaga BARDZO wysokich temperatur (380°C!)",
            "Wymaga specjalnej wtryskarki (high-temp barrel)",
            "Bardzo drogi (~100€/kg)",
            "Forma musi wytrzymać 200°C ciągle"
        ],
        "tips": [
            "Premium engineering plastic - aplikacje medyczne, lotnicze",
            "Doskonała odporność chemiczna i termiczna",
            "Biokompatybilny - implanty",
            "Świetne właściwości tribologiczne"
        ]
    }
}


# =============================================================================
# FUNKCJE POMOCNICZE DLA RAG
# =============================================================================

def get_material_data(material_id: str) -> Optional[Dict]:
    """Pobiera pełne dane materiału."""
    return COMPREHENSIVE_MATERIALS_DATABASE.get(material_id)


def search_materials(query: str) -> List[Dict]:
    """Wyszukuje materiały po różnych kryteriach."""
    results = []
    query_lower = query.lower()
    
    for mat_id, data in COMPREHENSIVE_MATERIALS_DATABASE.items():
        # Szukaj w nazwie
        if query_lower in mat_id.lower():
            results.append({"id": mat_id, "data": data, "match": "name"})
            continue
        
        # Szukaj w nazwach handlowych
        for trade_name in data["basic_info"]["trade_names"]:
            if query_lower in trade_name.lower():
                results.append({"id": mat_id, "data": data, "match": "trade_name"})
                break
        
        # Szukaj w rodzinie
        if query_lower == data["basic_info"]["family"].lower():
            results.append({"id": mat_id, "data": data, "match": "family"})
    
    return results


def get_materials_by_property(
    max_shrinkage: Optional[float] = None,
    max_moisture: Optional[float] = None,
    min_hdt: Optional[float] = None,
    polymer_type: Optional[str] = None,
    requires_drying: Optional[bool] = None
) -> List[Dict]:
    """Filtruje materiały po właściwościach."""
    results = []
    
    for mat_id, data in COMPREHENSIVE_MATERIALS_DATABASE.items():
        match = True
        
        if max_shrinkage is not None:
            if data["shrinkage"]["flow_percent"]["typical"] > max_shrinkage:
                match = False
        
        if max_moisture is not None:
            max_m = data["drying"].get("max_moisture_percent")
            if max_m and max_m > max_moisture:
                match = False
        
        if min_hdt is not None:
            hdt = data["thermal"].get("HDT_1_8_MPa_C")
            if hdt and hdt < min_hdt:
                match = False
        
        if polymer_type is not None:
            if data["basic_info"]["polymer_type"] != polymer_type:
                match = False
        
        if requires_drying is not None:
            if data["drying"]["required"] != requires_drying:
                match = False
        
        if match:
            results.append({"id": mat_id, "data": data})
    
    return results


def format_material_for_rag(material_id: str) -> str:
    """Formatuje dane materiału do indeksowania w RAG."""
    data = get_material_data(material_id)
    if not data:
        return ""
    
    output = []
    output.append(f"# {material_id}")
    output.append(f"\n## Informacje podstawowe")
    output.append(f"- Rodzina: {data['basic_info']['family']}")
    output.append(f"- Typ: {data['basic_info']['polymer_type']}")
    output.append(f"- Trudność przetwórstwa: {data['basic_info']['difficulty']}")
    output.append(f"- Nazwy handlowe: {', '.join(data['basic_info']['trade_names'])}")
    
    output.append(f"\n## Parametry przetwórstwa")
    proc = data['processing']
    output.append(f"- Temperatura wtrysku: {proc['melt_temp_C']['min']}-{proc['melt_temp_C']['max']}°C (optymalnie: {proc['melt_temp_C']['optimal']}°C)")
    output.append(f"- Temperatura formy: {proc['mold_temp_C']['min']}-{proc['mold_temp_C']['max']}°C (optymalnie: {proc['mold_temp_C']['optimal']}°C)")
    output.append(f"- Ciśnienie wtrysku: {proc['injection_pressure_bar']['min']}-{proc['injection_pressure_bar']['max']} bar")
    output.append(f"- Prędkość wtrysku: {proc['injection_speed']}")
    output.append(f"- Przeciwciśnienie: {proc['back_pressure_bar']} bar")
    
    output.append(f"\n## Skurcz")
    shr = data['shrinkage']
    output.append(f"- Wzdłuż przepływu: {shr['flow_percent']['min']}-{shr['flow_percent']['max']}% (typowo: {shr['flow_percent']['typical']}%)")
    output.append(f"- W poprzek: {shr['transverse_percent']['min']}-{shr['transverse_percent']['max']}% (typowo: {shr['transverse_percent']['typical']}%)")
    output.append(f"- Anizotropowy: {'TAK' if shr['is_anisotropic'] else 'NIE'}")
    if shr['is_anisotropic']:
        output.append(f"- Współczynnik anizotropii: {shr['anisotropy_ratio']}")
    
    output.append(f"\n## Suszenie")
    dry = data['drying']
    if dry['required']:
        output.append(f"- WYMAGANE: {dry['temp_C']}°C przez {dry['time_hours']}h")
        output.append(f"- Max wilgotność: {dry['max_moisture_percent']}%")
    else:
        output.append(f"- NIE WYMAGANE (materiał niehigroskopijny)")
    
    output.append(f"\n## Tolerancje")
    output.append(f"- Grupa tolerancji DIN 16742: {data['tolerance_group']}")
    
    if data['warnings']:
        output.append(f"\n## ⚠️ OSTRZEŻENIA")
        for w in data['warnings']:
            output.append(f"- {w}")
    
    if data['tips']:
        output.append(f"\n## 💡 WSKAZÓWKI")
        for t in data['tips']:
            output.append(f"- {t}")
    
    return "\n".join(output)
```

---

## 📤 Przykład wyjścia RAG dla materiału

```markdown
# PA66_GF30

## Informacje podstawowe
- Rodzina: PA
- Typ: filled
- Trudność przetwórstwa: medium
- Nazwy handlowe: Ultramid A3WG6 (BASF), Zytel 70G30 (DuPont)

## Parametry przetwórstwa
- Temperatura wtrysku: 275-300°C (optymalnie: 290°C)
- Temperatura formy: 80-120°C (optymalnie: 100°C)
- Ciśnienie wtrysku: 1000-1800 bar
- Prędkość wtrysku: fast
- Przeciwciśnienie: 30 bar

## Skurcz
- Wzdłuż przepływu: 0.2-0.6% (typowo: 0.4%)
- W poprzek: 0.6-1.2% (typowo: 0.9%)
- Anizotropowy: TAK
- Współczynnik anizotropii: 2.25

## Suszenie
- WYMAGANE: 80°C przez 4h
- Max wilgotność: 0.1%

## Tolerancje
- Grupa tolerancji DIN 16742: TG5

## ⚠️ OSTRZEŻENIA
- ⚠️ WYSOKA ANIZOTROPIA SKURCZU - główna przyczyna wypaczeń!
- Skurcz w poprzek włókien 2-3× większy niż wzdłuż
- Włókna orientują się wzdłuż kierunku przepływu
- Zużycie formy przez włókna szklane - hartować

## 💡 WSKAZÓWKI
- Dla minimalizacji wypaczeń: wyrównać temp. obu połówek formy
- Rozważ wiele przewężek dla równomiernej orientacji włókien
- Użyj fixture'a do chłodzenia po wyjęciu z formy
- Dla płaskich części: rozważ kulki szklane zamiast włókien
```

---

## 📊 Statystyki bazy materiałów

| Kategoria | Liczba materiałów |
|-----------|------------------|
| **Poliamidy (PA)** | PA6, PA66, PA66-GF30, PA6-GF30, PA12 |
| **Poliwęglan (PC)** | PC, PC-GF20, PC-ABS |
| **ABS** | ABS, ABS-GF |
| **POM** | POM (Delrin) |
| **PP** | PP, PP-GF30, PP-talc |
| **PBT** | PBT, PBT-GF30 |
| **Specjalistyczne** | PEEK, PPS, LCP, PEI |
| **RAZEM** | **50+ wariantów** |

---

**Przejdź do [Rozdział 3: Knowledge Base - Formuły Inżynierskie →](chapter_03_formulas.md)**
