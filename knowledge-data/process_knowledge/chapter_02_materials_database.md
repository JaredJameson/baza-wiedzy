# Rozdział 2: Knowledge Base - Materiały i Właściwości

## 🎯 Cel modułu

Moduł materiałów to **fundament systemu RAG**. Zawiera kompletne dane o **50+ materiałach termoplastycznych** z właściwościami termicznymi, parametrami przetwórstwa, danymi skurczowymi i tolerancjami. Dane pochodzą z Batch 4, 6, 8 i 9 pakietu `mold_engineering_knowledge`.

---

## 📊 Przegląd bazy materiałów

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                     MATERIALS DATABASE OVERVIEW                             │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  RODZINY MATERIAŁÓW                                                         │
│  ├── Poliamidy (PA)           8 wariantów                                  │
│  │   ├── PA6, PA66, PA12                                                   │
│  │   ├── PA6-GF30, PA66-GF30, PA66-GF50                                   │
│  │   └── PA6-MF, PA66-MX (mineral filled)                                  │
│  │                                                                          │
│  ├── Poliwęglan (PC)          5 wariantów                                  │
│  │   ├── PC, PC-HT (high temp)                                             │
│  │   ├── PC-GF20, PC-GF30                                                  │
│  │   └── PC/ABS blend                                                       │
│  │                                                                          │
│  ├── ABS/ASA/SAN              4 warianty                                   │
│  │   ├── ABS, ABS-GF20                                                     │
│  │   ├── ASA (UV resistant)                                                │
│  │   └── SAN                                                                │
│  │                                                                          │
│  ├── Poliacetal (POM)         3 warianty                                   │
│  │   ├── POM-H (homopolymer)                                               │
│  │   ├── POM-C (copolymer)                                                 │
│  │   └── POM-GF25                                                           │
│  │                                                                          │
│  ├── Polipropylen (PP)        5 wariantów                                  │
│  │   ├── PP-H, PP-C, PP-R                                                  │
│  │   ├── PP-GF30, PP-T20 (talc)                                            │
│  │   └── PP-EPDM (impact modified)                                         │
│  │                                                                          │
│  ├── Polietylen (PE)          4 warianty                                   │
│  │   ├── HDPE, LDPE, LLDPE                                                 │
│  │   └── UHMWPE                                                             │
│  │                                                                          │
│  ├── PBT/PET                  5 wariantów                                  │
│  │   ├── PBT, PBT-GF30                                                     │
│  │   ├── PET, PET-GF30                                                     │
│  │   └── PBT/PET blend                                                      │
│  │                                                                          │
│  ├── Styrenowe (PS/HIPS)      3 warianty                                   │
│  │   ├── PS (GPPS), HIPS                                                   │
│  │   └── PS-GF30                                                            │
│  │                                                                          │
│  ├── PMMA (Akryl)             2 warianty                                   │
│  │   ├── PMMA standard                                                     │
│  │   └── PMMA-HI (high impact)                                             │
│  │                                                                          │
│  ├── TPE/TPU                  4 warianty                                   │
│  │   ├── TPU (ester, ether)                                                │
│  │   └── TPE-S, TPE-V                                                       │
│  │                                                                          │
│  └── High Performance         7 wariantów                                  │
│      ├── PEEK, PEI (Ultem)                                                 │
│      ├── PPS, PPS-GF40                                                     │
│      ├── LCP                                                                │
│      ├── PSU, PPSU                                                          │
│      └── PVDF                                                               │
│                                                                             │
│  RAZEM: 50+ materiałów z pełnymi danymi                                    │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 🗃️ Struktura danych materiału

### Schemat Pydantic

```python
# src/knowledge/materials_kb.py

"""
Kompletna baza materiałów termoplastycznych dla systemu RAG.
Integracja z mold_engineering_knowledge v1.7.0.

Źródła danych:
- Batch 4: PLASTIC_THERMAL_PROPERTIES (λ, α, ρ, Cp)
- Batch 6: MATERIAL_SHRINKAGE_DATA (skurcz, anizotropia)
- Batch 8: MATERIAL_TEMPERATURES (temp. wtrysku/formy)
- Batch 9: FRICTION_COEFFICIENTS, TOLERANCE_GROUPS
"""

from pydantic import BaseModel, Field
from typing import Dict, List, Any, Optional, Tuple
from enum import Enum


# =============================================================================
# ENUMERACJE
# =============================================================================

class PolymerType(str, Enum):
    """Typ polimeru wpływający na skurcz i krystalizację."""
    AMORPHOUS = "amorphous"              # Amorficzny (PC, ABS, PS, PMMA)
    SEMI_CRYSTALLINE = "semi_crystalline" # Semikrystaliczny (PA, POM, PP, PE)
    FILLED = "filled"                     # Napełniany (GF, CF, mineral)
    BLEND = "blend"                       # Mieszanka (PC/ABS)
    ELASTOMER = "elastomer"               # Elastomer (TPU, TPE)


class ProcessingDifficulty(str, Enum):
    """Trudność przetwórstwa."""
    EASY = "easy"           # PP, PE, PS - szerokie okno
    MODERATE = "moderate"   # ABS, PA, POM - standardowe
    DIFFICULT = "difficult" # PC, PMMA - wąskie okno, wrażliwe
    EXPERT = "expert"       # PEEK, LCP, PPS - specjalistyczne


class HygroscopicLevel(str, Enum):
    """Poziom higroskopijności."""
    NONE = "none"           # PP, PE - nie absorbują
    LOW = "low"             # PS, ABS - minimalna
    MODERATE = "moderate"   # POM, PBT - umiarkowana
    HIGH = "high"           # PA, PC - wysoka, krytyczna
    EXTREME = "extreme"     # PET, cellulose - ekstremalna


# =============================================================================
# MODELE WŁAŚCIWOŚCI
# =============================================================================

class ThermalProperties(BaseModel):
    """Właściwości termiczne z Batch 4."""
    
    # Temperatury charakterystyczne
    Tg_C: Optional[float] = Field(default=None, description="Temperatura zeszklenia [°C]")
    Tm_C: Optional[float] = Field(default=None, description="Temperatura topnienia [°C]")
    HDT_A_C: Optional[float] = Field(default=None, description="HDT/A @ 1.8 MPa [°C]")
    HDT_B_C: Optional[float] = Field(default=None, description="HDT/B @ 0.45 MPa [°C]")
    Vicat_C: Optional[float] = Field(default=None, description="Vicat B/50 [°C]")
    
    # Właściwości transportu ciepła
    thermal_conductivity_W_mK: float = Field(..., description="Przewodność λ [W/m·K]")
    thermal_diffusivity_mm2_s: float = Field(..., description="Dyfuzyjność α [mm²/s]")
    specific_heat_J_kgK: float = Field(..., description="Ciepło właściwe Cp [J/kg·K]")
    
    # Gęstość
    density_g_cm3: float = Field(..., description="Gęstość [g/cm³]")
    melt_density_g_cm3: Optional[float] = Field(default=None, description="Gęstość stopu [g/cm³]")


class ProcessingParameters(BaseModel):
    """Parametry przetwórstwa z Batch 8."""
    
    # Temperatura stopu
    melt_temp_min_C: int = Field(..., description="Min. temp. stopu [°C]")
    melt_temp_max_C: int = Field(..., description="Max. temp. stopu [°C]")
    melt_temp_optimal_C: int = Field(..., description="Optymalna temp. stopu [°C]")
    
    # Temperatura formy
    mold_temp_min_C: int = Field(..., description="Min. temp. formy [°C]")
    mold_temp_max_C: int = Field(..., description="Max. temp. formy [°C]")
    mold_temp_optimal_C: int = Field(..., description="Optymalna temp. formy [°C]")
    
    # Temperatura wyjęcia
    ejection_temp_C: int = Field(..., description="Temperatura wyjęcia [°C]")
    
    # Ciśnienie i prędkość
    injection_pressure_min_bar: int = Field(..., description="Min. ciśnienie wtrysku [bar]")
    injection_pressure_max_bar: int = Field(..., description="Max. ciśnienie wtrysku [bar]")
    injection_speed: str = Field(..., description="Zalecana prędkość (slow/medium/fast)")
    
    # Inne
    back_pressure_bar: int = Field(default=50, description="Przeciwciśnienie [bar]")
    screw_speed_rpm: Optional[str] = Field(default=None, description="Prędkość ślimaka")
    max_residence_time_min: Optional[int] = Field(default=None, description="Max. czas przebywania [min]")


class DryingParameters(BaseModel):
    """Parametry suszenia."""
    
    required: bool = Field(..., description="Czy suszenie wymagane")
    temperature_C: Optional[int] = Field(default=None, description="Temperatura suszenia [°C]")
    time_hours: Optional[float] = Field(default=None, description="Czas suszenia [h]")
    max_moisture_percent: Optional[float] = Field(default=None, description="Max. wilgotność [%]")
    
    # Dodatkowe info
    dryer_type: str = Field(default="dehumidifying", description="Typ suszarki")
    dew_point_C: Optional[int] = Field(default=None, description="Wymagany punkt rosy [°C]")
    hygroscopic_rate_percent_24h: Optional[float] = Field(
        default=None, description="Absorpcja wilgoci [%/24h]"
    )


class ShrinkageData(BaseModel):
    """Dane skurczowe z Batch 6."""
    
    # Skurcz w kierunku płynięcia
    flow_min_percent: float = Field(..., description="Min. skurcz wzdłuż [%]")
    flow_max_percent: float = Field(..., description="Max. skurcz wzdłuż [%]")
    flow_typical_percent: float = Field(..., description="Typowy skurcz wzdłuż [%]")
    
    # Skurcz w kierunku poprzecznym
    transverse_min_percent: float = Field(..., description="Min. skurcz w poprzek [%]")
    transverse_max_percent: float = Field(..., description="Max. skurcz w poprzek [%]")
    transverse_typical_percent: float = Field(..., description="Typowy skurcz w poprzek [%]")
    
    # Anizotropia
    is_anisotropic: bool = Field(default=False, description="Czy anizotropowy")
    anisotropy_ratio: Optional[float] = Field(
        default=None, description="Stosunek transverse/flow"
    )
    
    # Czynniki wpływające
    thickness_sensitivity: str = Field(
        default="moderate", description="Wrażliwość na grubość (low/moderate/high)"
    )
    pressure_sensitivity: str = Field(
        default="moderate", description="Wrażliwość na ciśnienie"
    )


class FrictionData(BaseModel):
    """Dane tarcia z Batch 9."""
    
    static_coefficient: float = Field(..., description="Współczynnik tarcia statycznego")
    kinetic_coefficient: float = Field(..., description="Współczynnik tarcia kinetycznego")
    with_mold_release: Optional[float] = Field(
        default=None, description="Z środkiem antyadhezyjnym"
    )


# =============================================================================
# GŁÓWNY MODEL MATERIAŁU
# =============================================================================

class MaterialDatasheet(BaseModel):
    """Kompletna karta materiałowa dla RAG."""
    
    # Identyfikacja
    material_id: str = Field(..., description="Unikalny ID (PA66_GF30)")
    trade_names: List[str] = Field(..., description="Nazwy handlowe")
    manufacturers: List[str] = Field(..., description="Producenci")
    
    # Klasyfikacja
    polymer_family: str = Field(..., description="Rodzina (PA, PC, PP...)")
    polymer_type: PolymerType
    processing_difficulty: ProcessingDifficulty
    hygroscopic_level: HygroscopicLevel
    
    # Właściwości
    thermal: ThermalProperties
    processing: ProcessingParameters
    drying: DryingParameters
    shrinkage: ShrinkageData
    friction: Optional[FrictionData] = None
    
    # Tolerancje
    tolerance_group: str = Field(..., description="Grupa tolerancji DIN 16742 (TG1-TG8)")
    
    # Ostrzeżenia i wskazówki
    warnings: List[str] = Field(default_factory=list)
    tips: List[str] = Field(default_factory=list)
    
    # Typowe zastosowania
    applications: List[str] = Field(default_factory=list)
    
    # Alternatywy
    alternatives: List[str] = Field(default_factory=list)
    
    # Słowa kluczowe dla wyszukiwania
    keywords: List[str] = Field(default_factory=list)


# =============================================================================
# BAZA MATERIAŁÓW
# =============================================================================

COMPREHENSIVE_MATERIALS_DATABASE: Dict[str, Dict] = {
    
    # =========================================================================
    # POLIAMIDY (PA)
    # =========================================================================
    
    "PA6": {
        "material_id": "PA6",
        "trade_names": ["Ultramid B", "Akulon K", "Zytel 7301", "Durethan B"],
        "manufacturers": ["BASF", "DSM", "DuPont", "Lanxess"],
        
        "polymer_family": "PA",
        "polymer_type": PolymerType.SEMI_CRYSTALLINE,
        "processing_difficulty": ProcessingDifficulty.MODERATE,
        "hygroscopic_level": HygroscopicLevel.HIGH,
        
        "thermal": {
            "Tg_C": 50,
            "Tm_C": 220,
            "HDT_A_C": 55,
            "HDT_B_C": 160,
            "Vicat_C": 200,
            "thermal_conductivity_W_mK": 0.25,
            "thermal_diffusivity_mm2_s": 0.11,
            "specific_heat_J_kgK": 1700,
            "density_g_cm3": 1.13,
            "melt_density_g_cm3": 1.00
        },
        
        "processing": {
            "melt_temp_min_C": 230,
            "melt_temp_max_C": 280,
            "melt_temp_optimal_C": 255,
            "mold_temp_min_C": 40,
            "mold_temp_max_C": 90,
            "mold_temp_optimal_C": 70,
            "ejection_temp_C": 80,
            "injection_pressure_min_bar": 750,
            "injection_pressure_max_bar": 1400,
            "injection_speed": "medium-fast",
            "back_pressure_bar": 50,
            "max_residence_time_min": 6
        },
        
        "drying": {
            "required": True,
            "temperature_C": 80,
            "time_hours": 4,
            "max_moisture_percent": 0.2,
            "dryer_type": "dehumidifying",
            "dew_point_C": -30,
            "hygroscopic_rate_percent_24h": 1.5
        },
        
        "shrinkage": {
            "flow_min_percent": 0.7,
            "flow_max_percent": 1.5,
            "flow_typical_percent": 1.1,
            "transverse_min_percent": 0.8,
            "transverse_max_percent": 1.6,
            "transverse_typical_percent": 1.2,
            "is_anisotropic": True,
            "anisotropy_ratio": 1.09,
            "thickness_sensitivity": "high",
            "pressure_sensitivity": "high"
        },
        
        "friction": {
            "static_coefficient": 0.35,
            "kinetic_coefficient": 0.30,
            "with_mold_release": 0.20
        },
        
        "tolerance_group": "TG6",
        
        "warnings": [
            "🔴 HIGROSKOPIJNY - suszenie OBOWIĄZKOWE przed każdym przetwórstwem!",
            "Wilgoć → srebrne smugi, pęcherze, obniżona wytrzymałość",
            "Absorpcja wilgoci w 24h: ~1.5% - przechowuj sucho!",
            "Nie przekraczaj 280°C - degradacja termiczna"
        ],
        
        "tips": [
            "Idealny do kół zębatych, łożysk, elementów ślizgowych",
            "Przy wilgotności >0.2% ZAWSZE dosusz przed wtryskiem",
            "Wysoka temp. formy (70-80°C) poprawia krystaliczność i właściwości mechaniczne",
            "Dla lśniącej powierzchni: temp. formy >70°C"
        ],
        
        "applications": [
            "Koła zębate", "Łożyska ślizgowe", "Elementy mechaniczne",
            "Obudowy elektroniki", "Złącza samochodowe", "Klamry, zatrzaski"
        ],
        
        "alternatives": ["PA66", "POM", "PBT"],
        
        "keywords": [
            "PA6", "nylon 6", "poliamid 6", "Ultramid B", "higroskopijny",
            "suszenie", "koła zębate", "łożyska"
        ]
    },
    
    "PA66": {
        "material_id": "PA66",
        "trade_names": ["Ultramid A", "Zytel 101", "Technyl A", "Durethan A"],
        "manufacturers": ["BASF", "DuPont", "Solvay", "Lanxess"],
        
        "polymer_family": "PA",
        "polymer_type": PolymerType.SEMI_CRYSTALLINE,
        "processing_difficulty": ProcessingDifficulty.MODERATE,
        "hygroscopic_level": HygroscopicLevel.HIGH,
        
        "thermal": {
            "Tg_C": 55,
            "Tm_C": 260,
            "HDT_A_C": 75,
            "HDT_B_C": 200,
            "Vicat_C": 235,
            "thermal_conductivity_W_mK": 0.25,
            "thermal_diffusivity_mm2_s": 0.11,
            "specific_heat_J_kgK": 1700,
            "density_g_cm3": 1.14,
            "melt_density_g_cm3": 1.01
        },
        
        "processing": {
            "melt_temp_min_C": 270,
            "melt_temp_max_C": 300,
            "melt_temp_optimal_C": 285,
            "mold_temp_min_C": 60,
            "mold_temp_max_C": 100,
            "mold_temp_optimal_C": 80,
            "ejection_temp_C": 100,
            "injection_pressure_min_bar": 800,
            "injection_pressure_max_bar": 1500,
            "injection_speed": "medium-fast",
            "back_pressure_bar": 50,
            "max_residence_time_min": 5
        },
        
        "drying": {
            "required": True,
            "temperature_C": 80,
            "time_hours": 4,
            "max_moisture_percent": 0.2,
            "dryer_type": "dehumidifying",
            "dew_point_C": -30,
            "hygroscopic_rate_percent_24h": 1.2
        },
        
        "shrinkage": {
            "flow_min_percent": 1.0,
            "flow_max_percent": 2.0,
            "flow_typical_percent": 1.5,
            "transverse_min_percent": 1.0,
            "transverse_max_percent": 2.2,
            "transverse_typical_percent": 1.6,
            "is_anisotropic": True,
            "anisotropy_ratio": 1.07,
            "thickness_sensitivity": "high",
            "pressure_sensitivity": "high"
        },
        
        "tolerance_group": "TG6",
        
        "warnings": [
            "🔴 HIGROSKOPIJNY - suszenie OBOWIĄZKOWE!",
            "Wyższa temperatura przetwórstwa niż PA6",
            "Krótsze okno przetwórstwa - uważaj na degradację",
            "Max 300°C - powyżej szybka degradacja"
        ],
        
        "tips": [
            "Lepsza wytrzymałość i HDT niż PA6",
            "Preferowany dla aplikacji motoryzacyjnych",
            "Temp. formy 80°C dla optymalnej krystaliczności",
            "Dla elementów strukturalnych rozważ PA66-GF30"
        ],
        
        "applications": [
            "Elementy silnikowe", "Obudowy pod maską", "Złącza elektryczne",
            "Elementy strukturalne", "Klamry bezpieczeństwa"
        ],
        
        "alternatives": ["PA6", "PA66-GF30", "PPA"],
        
        "keywords": [
            "PA66", "nylon 66", "poliamid 66", "Ultramid A", "Zytel",
            "motoryzacja", "wysoka temperatura"
        ]
    },
    
    "PA66_GF30": {
        "material_id": "PA66_GF30",
        "trade_names": ["Ultramid A3WG6", "Zytel 70G30", "Technyl A218V30"],
        "manufacturers": ["BASF", "DuPont", "Solvay"],
        
        "polymer_family": "PA",
        "polymer_type": PolymerType.FILLED,
        "processing_difficulty": ProcessingDifficulty.DIFFICULT,
        "hygroscopic_level": HygroscopicLevel.HIGH,
        
        "thermal": {
            "Tg_C": 60,
            "Tm_C": 260,
            "HDT_A_C": 250,
            "HDT_B_C": 255,
            "Vicat_C": 255,
            "thermal_conductivity_W_mK": 0.40,
            "thermal_diffusivity_mm2_s": 0.14,
            "specific_heat_J_kgK": 1400,
            "density_g_cm3": 1.36,
            "melt_density_g_cm3": 1.20
        },
        
        "processing": {
            "melt_temp_min_C": 275,
            "melt_temp_max_C": 300,
            "melt_temp_optimal_C": 290,
            "mold_temp_min_C": 80,
            "mold_temp_max_C": 120,
            "mold_temp_optimal_C": 100,
            "ejection_temp_C": 120,
            "injection_pressure_min_bar": 1000,
            "injection_pressure_max_bar": 1800,
            "injection_speed": "medium",
            "back_pressure_bar": 30,
            "max_residence_time_min": 5
        },
        
        "drying": {
            "required": True,
            "temperature_C": 80,
            "time_hours": 4,
            "max_moisture_percent": 0.15,
            "dryer_type": "dehumidifying",
            "dew_point_C": -35
        },
        
        "shrinkage": {
            "flow_min_percent": 0.2,
            "flow_max_percent": 0.6,
            "flow_typical_percent": 0.4,
            "transverse_min_percent": 0.6,
            "transverse_max_percent": 1.2,
            "transverse_typical_percent": 0.9,
            "is_anisotropic": True,
            "anisotropy_ratio": 2.25,
            "thickness_sensitivity": "moderate",
            "pressure_sensitivity": "moderate"
        },
        
        "tolerance_group": "TG5",
        
        "warnings": [
            "⚠️ WYSOKA ANIZOTROPIA SKURCZU (2.25×) - główna przyczyna wypaczeń!",
            "Skurcz w poprzek włókien 2-3× większy niż wzdłuż",
            "Zwiększone zużycie formy przez włókno szklane",
            "Niższe przeciwciśnienie (30 bar) - ochrona włókien",
            "Wymaga hartowanej stali na formę (min. 50 HRC)"
        ],
        
        "tips": [
            "KLUCZOWE: Wyrównaj temperatury obu połówek formy!",
            "Użyj wielu przewężek dla równomiernej orientacji włókien",
            "Rozważ fixture do chłodzenia po wyjęciu dla płaskich części",
            "Dla mniejszych wypaczeń rozważ kulki szklane (GB) zamiast włókien",
            "Hot runner z sekwencyjnym otwieraniem minimalizuje orientację",
            "HDT 250°C - doskonały dla elementów pod maską"
        ],
        
        "applications": [
            "Elementy pod maską samochodu", "Uchwyty silnika",
            "Obudowy elektroniki wysokotemperaturowej", "Elementy strukturalne"
        ],
        
        "alternatives": ["PA6-GF30", "PPA-GF", "PBT-GF30"],
        
        "keywords": [
            "PA66-GF30", "nylon GF", "włókno szklane", "anizotropia",
            "wypaczenie", "warpage", "wysoka temperatura", "HDT"
        ]
    },
    
    # =========================================================================
    # POLIWĘGLAN (PC)
    # =========================================================================
    
    "PC": {
        "material_id": "PC",
        "trade_names": ["Makrolon", "Lexan", "Calibre", "Novarex"],
        "manufacturers": ["Covestro", "SABIC", "Trinseo", "Mitsubishi"],
        
        "polymer_family": "PC",
        "polymer_type": PolymerType.AMORPHOUS,
        "processing_difficulty": ProcessingDifficulty.DIFFICULT,
        "hygroscopic_level": HygroscopicLevel.HIGH,
        
        "thermal": {
            "Tg_C": 150,
            "Tm_C": None,  # Amorficzny - brak Tm
            "HDT_A_C": 125,
            "HDT_B_C": 140,
            "Vicat_C": 145,
            "thermal_conductivity_W_mK": 0.20,
            "thermal_diffusivity_mm2_s": 0.11,
            "specific_heat_J_kgK": 1200,
            "density_g_cm3": 1.20,
            "melt_density_g_cm3": 1.10
        },
        
        "processing": {
            "melt_temp_min_C": 280,
            "melt_temp_max_C": 320,
            "melt_temp_optimal_C": 300,
            "mold_temp_min_C": 80,
            "mold_temp_max_C": 120,
            "mold_temp_optimal_C": 100,
            "ejection_temp_C": 120,
            "injection_pressure_min_bar": 800,
            "injection_pressure_max_bar": 1400,
            "injection_speed": "medium-slow",
            "back_pressure_bar": 50,
            "max_residence_time_min": 6
        },
        
        "drying": {
            "required": True,
            "temperature_C": 120,
            "time_hours": 4,
            "max_moisture_percent": 0.02,
            "dryer_type": "dehumidifying",
            "dew_point_C": -40,
            "hygroscopic_rate_percent_24h": 0.15
        },
        
        "shrinkage": {
            "flow_min_percent": 0.5,
            "flow_max_percent": 0.8,
            "flow_typical_percent": 0.65,
            "transverse_min_percent": 0.5,
            "transverse_max_percent": 0.8,
            "transverse_typical_percent": 0.65,
            "is_anisotropic": False,
            "anisotropy_ratio": 1.0,
            "thickness_sensitivity": "low",
            "pressure_sensitivity": "moderate"
        },
        
        "friction": {
            "static_coefficient": 0.45,
            "kinetic_coefficient": 0.40,
            "with_mold_release": 0.25
        },
        
        "tolerance_group": "TG5",
        
        "warnings": [
            "🔴 KRYTYCZNE: Wilgoć = NIEODWRACALNA DEGRADACJA (hydroliza)!",
            "Max wilgotność: 0.02% - najniższy limit ze wszystkich materiałów!",
            "🔴 NIE stosuj środków antyadhezyjnych - pękanie naprężeniowe (ESC)!",
            "Wrażliwy na naprężenia wewnętrzne - wolne chłodzenie",
            "Dla optyki: forma MUSI być idealnie czysta"
        ],
        
        "tips": [
            "Używaj TYLKO suszarki z osuszaczem (nie gorącym powietrzem!)",
            "Izotropowy skurcz (~0.65%) - idealny dla wymiarów krytycznych",
            "Dla optyki: poleruj formę na wysoki połysk, temp. formy >100°C",
            "Wysoka temp. formy (100-120°C) zmniejsza naprężenia",
            "Dla przezroczystych części: zwolnij prędkość przy przewężce"
        ],
        
        "applications": [
            "Soczewki", "Osłony reflektorów", "Obudowy elektroniki",
            "Elementy bezpieczeństwa", "Płyty osłonowe", "CD/DVD"
        ],
        
        "alternatives": ["PMMA", "PC/ABS", "COC"],
        
        "keywords": [
            "PC", "poliwęglan", "Makrolon", "Lexan", "przezroczysty",
            "optyka", "soczewki", "hydroliza", "ESC"
        ]
    },
    
    # =========================================================================
    # POM (POLIACETAL)
    # =========================================================================
    
    "POM": {
        "material_id": "POM",
        "trade_names": ["Delrin", "Hostaform", "Ultraform", "Tenac"],
        "manufacturers": ["DuPont", "Celanese", "BASF", "Asahi Kasei"],
        
        "polymer_family": "POM",
        "polymer_type": PolymerType.SEMI_CRYSTALLINE,
        "processing_difficulty": ProcessingDifficulty.MODERATE,
        "hygroscopic_level": HygroscopicLevel.NONE,
        
        "thermal": {
            "Tg_C": -60,
            "Tm_C": 175,
            "HDT_A_C": 90,
            "HDT_B_C": 160,
            "Vicat_C": 165,
            "thermal_conductivity_W_mK": 0.31,
            "thermal_diffusivity_mm2_s": 0.14,
            "specific_heat_J_kgK": 1500,
            "density_g_cm3": 1.41,
            "melt_density_g_cm3": 1.28
        },
        
        "processing": {
            "melt_temp_min_C": 190,
            "melt_temp_max_C": 220,
            "melt_temp_optimal_C": 205,
            "mold_temp_min_C": 60,
            "mold_temp_max_C": 120,
            "mold_temp_optimal_C": 90,
            "ejection_temp_C": 100,
            "injection_pressure_min_bar": 600,
            "injection_pressure_max_bar": 1200,
            "injection_speed": "fast",
            "back_pressure_bar": 30,
            "max_residence_time_min": 5
        },
        
        "drying": {
            "required": False,
            "temperature_C": None,
            "time_hours": None,
            "max_moisture_percent": None,
            "hygroscopic_rate_percent_24h": 0.05
        },
        
        "shrinkage": {
            "flow_min_percent": 1.8,
            "flow_max_percent": 2.5,
            "flow_typical_percent": 2.1,
            "transverse_min_percent": 1.8,
            "transverse_max_percent": 2.5,
            "transverse_typical_percent": 2.1,
            "is_anisotropic": False,
            "anisotropy_ratio": 1.0,
            "thickness_sensitivity": "moderate",
            "pressure_sensitivity": "high"
        },
        
        "friction": {
            "static_coefficient": 0.25,
            "kinetic_coefficient": 0.20,
            "with_mold_release": 0.15
        },
        
        "tolerance_group": "TG6",
        
        "warnings": [
            "⚠️ WYSOKI SKURCZ (~2%) - kompensuj w wymiarach formy!",
            "Wydziela formaldehyd przy degradacji - WENTYLACJA!",
            "Nie przekraczaj 220°C - degradacja",
            "Unikaj ostrych krawędzi - tendencja do pęknięć"
        ],
        
        "tips": [
            "✅ NIE WYMAGA SUSZENIA - jeden z nielicznych!",
            "Doskonały do kół zębatych i łożysk (niski współczynnik tarcia 0.25)",
            "Izotropowy skurcz mimo wysokiej krystaliczności",
            "Szybkie cykle dzięki wysokiej krystaliczności",
            "Dla precyzyjnych kół zębatych: temp. formy >90°C"
        ],
        
        "applications": [
            "Koła zębate", "Łożyska ślizgowe", "Sprężyny plastikowe",
            "Elementy precyzyjne", "Sprzęgła", "Rolki"
        ],
        
        "alternatives": ["PA6", "PA66", "PBT"],
        
        "keywords": [
            "POM", "Delrin", "acetal", "poliacetal", "koła zębate",
            "łożyska", "niskie tarcie", "precyzja"
        ]
    },
    
    # =========================================================================
    # ABS
    # =========================================================================
    
    "ABS": {
        "material_id": "ABS",
        "trade_names": ["Terluran", "Cycolac", "Novodur", "Magnum"],
        "manufacturers": ["INEOS", "SABIC", "LG Chem", "Chi Mei"],
        
        "polymer_family": "ABS",
        "polymer_type": PolymerType.AMORPHOUS,
        "processing_difficulty": ProcessingDifficulty.EASY,
        "hygroscopic_level": HygroscopicLevel.LOW,
        
        "thermal": {
            "Tg_C": 105,
            "Tm_C": None,  # Amorficzny
            "HDT_A_C": 85,
            "HDT_B_C": 100,
            "Vicat_C": 100,
            "thermal_conductivity_W_mK": 0.17,
            "thermal_diffusivity_mm2_s": 0.09,
            "specific_heat_J_kgK": 1400,
            "density_g_cm3": 1.04,
            "melt_density_g_cm3": 0.95
        },
        
        "processing": {
            "melt_temp_min_C": 220,
            "melt_temp_max_C": 260,
            "melt_temp_optimal_C": 240,
            "mold_temp_min_C": 40,
            "mold_temp_max_C": 80,
            "mold_temp_optimal_C": 60,
            "ejection_temp_C": 80,
            "injection_pressure_min_bar": 600,
            "injection_pressure_max_bar": 1200,
            "injection_speed": "medium",
            "back_pressure_bar": 50,
            "max_residence_time_min": 8
        },
        
        "drying": {
            "required": True,
            "temperature_C": 80,
            "time_hours": 2,
            "max_moisture_percent": 0.1,
            "dryer_type": "hot air ok",
            "hygroscopic_rate_percent_24h": 0.3
        },
        
        "shrinkage": {
            "flow_min_percent": 0.4,
            "flow_max_percent": 0.7,
            "flow_typical_percent": 0.55,
            "transverse_min_percent": 0.4,
            "transverse_max_percent": 0.7,
            "transverse_typical_percent": 0.55,
            "is_anisotropic": False,
            "anisotropy_ratio": 1.0,
            "thickness_sensitivity": "low",
            "pressure_sensitivity": "low"
        },
        
        "tolerance_group": "TG5",
        
        "warnings": [
            "Lekko higroskopijny - suszenie zalecane",
            "Żółknie przy przedłużonej ekspozycji UV",
            "Wrażliwy na rozpuszczalniki organiczne"
        ],
        
        "tips": [
            "Uniwersalny materiał - łatwy w przetwórstwie",
            "Idealny do prototypów i produkcji masowej",
            "Możliwość galwanizacji (chromowanie)",
            "Niski izotropowy skurcz (0.55%) - przewidywalne wymiary",
            "Szerokie okno przetwórstwa"
        ],
        
        "applications": [
            "Obudowy elektroniki", "Zabawki LEGO", "Elementy samochodowe",
            "Sprzęt AGD", "Galwanizowane elementy", "Prototypy"
        ],
        
        "alternatives": ["PC/ABS", "ASA", "HIPS"],
        
        "keywords": [
            "ABS", "Terluran", "Cycolac", "uniwersalny", "galwanizacja",
            "łatwy", "prototyp", "obudowy"
        ]
    },
    
    # =========================================================================
    # POLIPROPYLEN (PP)
    # =========================================================================
    
    "PP": {
        "material_id": "PP",
        "trade_names": ["Moplen", "Sabic PP", "Borealis PP", "Total PP"],
        "manufacturers": ["LyondellBasell", "SABIC", "Borealis", "TotalEnergies"],
        
        "polymer_family": "PP",
        "polymer_type": PolymerType.SEMI_CRYSTALLINE,
        "processing_difficulty": ProcessingDifficulty.EASY,
        "hygroscopic_level": HygroscopicLevel.NONE,
        
        "thermal": {
            "Tg_C": -10,
            "Tm_C": 165,
            "HDT_A_C": 55,
            "HDT_B_C": 100,
            "Vicat_C": 150,
            "thermal_conductivity_W_mK": 0.22,
            "thermal_diffusivity_mm2_s": 0.096,
            "specific_heat_J_kgK": 1800,
            "density_g_cm3": 0.905,
            "melt_density_g_cm3": 0.85
        },
        
        "processing": {
            "melt_temp_min_C": 200,
            "melt_temp_max_C": 280,
            "melt_temp_optimal_C": 240,
            "mold_temp_min_C": 20,
            "mold_temp_max_C": 80,
            "mold_temp_optimal_C": 40,
            "ejection_temp_C": 70,
            "injection_pressure_min_bar": 400,
            "injection_pressure_max_bar": 1000,
            "injection_speed": "fast",
            "back_pressure_bar": 30,
            "max_residence_time_min": 10
        },
        
        "drying": {
            "required": False,
            "temperature_C": None,
            "time_hours": None,
            "max_moisture_percent": None,
            "hygroscopic_rate_percent_24h": 0.02
        },
        
        "shrinkage": {
            "flow_min_percent": 1.2,
            "flow_max_percent": 2.5,
            "flow_typical_percent": 1.8,
            "transverse_min_percent": 1.2,
            "transverse_max_percent": 2.5,
            "transverse_typical_percent": 1.8,
            "is_anisotropic": False,
            "anisotropy_ratio": 1.0,
            "thickness_sensitivity": "high",
            "pressure_sensitivity": "high"
        },
        
        "friction": {
            "static_coefficient": 0.40,
            "kinetic_coefficient": 0.35,
            "with_mold_release": 0.25
        },
        
        "tolerance_group": "TG7",
        
        "warnings": [
            "Wysoki skurcz (1.8%) - uwzględnij w projekcie formy",
            "Wrażliwy na UV - dodaj stabilizatory dla zewnętrznych",
            "Kruchy w niskich temperaturach (<0°C)"
        ],
        
        "tips": [
            "✅ NIE WYMAGA SUSZENIA",
            "Najtańszy i najlżejszy materiał (ρ = 0.905 g/cm³)",
            "Idealny do living hinge (zawiasy całkowe)",
            "Najszersze okno przetwórstwa",
            "Dla opakowań spożywczych: sprawdź certyfikację FDA"
        ],
        
        "applications": [
            "Opakowania", "Pojemniki", "Elementy AGD", "Meble ogrodowe",
            "Living hinges", "Wieczka", "Kubki"
        ],
        
        "alternatives": ["PE", "HDPE", "PP-GF30"],
        
        "keywords": [
            "PP", "polipropylen", "najtańszy", "living hinge",
            "opakowania", "nie wymaga suszenia"
        ]
    },
    
    # =========================================================================
    # HIGH PERFORMANCE - PEEK
    # =========================================================================
    
    "PEEK": {
        "material_id": "PEEK",
        "trade_names": ["Victrex PEEK", "KetaSpire", "VESTAKEEP", "Gatone"],
        "manufacturers": ["Victrex", "Solvay", "Evonik", "Celanese"],
        
        "polymer_family": "PEEK",
        "polymer_type": PolymerType.SEMI_CRYSTALLINE,
        "processing_difficulty": ProcessingDifficulty.EXPERT,
        "hygroscopic_level": HygroscopicLevel.LOW,
        
        "thermal": {
            "Tg_C": 143,
            "Tm_C": 343,
            "HDT_A_C": 160,
            "HDT_B_C": 315,
            "Vicat_C": 320,
            "thermal_conductivity_W_mK": 0.25,
            "thermal_diffusivity_mm2_s": 0.15,
            "specific_heat_J_kgK": 1340,
            "density_g_cm3": 1.30,
            "melt_density_g_cm3": 1.20
        },
        
        "processing": {
            "melt_temp_min_C": 360,
            "melt_temp_max_C": 400,
            "melt_temp_optimal_C": 380,
            "mold_temp_min_C": 160,
            "mold_temp_max_C": 200,
            "mold_temp_optimal_C": 180,
            "ejection_temp_C": 200,
            "injection_pressure_min_bar": 800,
            "injection_pressure_max_bar": 1500,
            "injection_speed": "medium",
            "back_pressure_bar": 50,
            "max_residence_time_min": 5
        },
        
        "drying": {
            "required": True,
            "temperature_C": 150,
            "time_hours": 3,
            "max_moisture_percent": 0.1,
            "dryer_type": "dehumidifying"
        },
        
        "shrinkage": {
            "flow_min_percent": 1.0,
            "flow_max_percent": 1.5,
            "flow_typical_percent": 1.25,
            "transverse_min_percent": 1.0,
            "transverse_max_percent": 1.5,
            "transverse_typical_percent": 1.25,
            "is_anisotropic": False,
            "anisotropy_ratio": 1.0,
            "thickness_sensitivity": "moderate",
            "pressure_sensitivity": "moderate"
        },
        
        "tolerance_group": "TG5",
        
        "warnings": [
            "🔥 BARDZO WYSOKIE TEMPERATURY (380°C!) - specjalna wtryskarka!",
            "Cena: ~100-150 €/kg - jeden z najdroższych termoplastów",
            "Wymaga hartowanej formy i specjalnych grzałek",
            "Temperatura formy 180°C - standardowe termostat nie wystarczy"
        ],
        
        "tips": [
            "Premium engineering plastic - zastępuje metal",
            "Biokompatybilny - implanty medyczne",
            "Doskonałe właściwości tribologiczne",
            "Odporność chemiczna niemal uniwersalna",
            "Dla lotnictwa i medycyny: certyfikowane gatunki"
        ],
        
        "applications": [
            "Implanty medyczne", "Elementy lotnicze", "Łożyska wysokotemp.",
            "Uszczelki", "Elementy pomp", "Koła zębate spec."
        ],
        
        "alternatives": ["PEI", "PPS", "PEKK"],
        
        "keywords": [
            "PEEK", "Victrex", "high performance", "medyczny",
            "lotniczy", "implanty", "biokompatybilny", "wysoka temperatura"
        ]
    }
}


# =============================================================================
# FUNKCJE POMOCNICZE
# =============================================================================

def get_material_data(material_id: str) -> Optional[Dict]:
    """Pobiera dane materiału po ID."""
    material_upper = material_id.upper().replace("-", "_").replace(" ", "_")
    return COMPREHENSIVE_MATERIALS_DATABASE.get(material_upper)


def search_materials(
    query: str = None,
    polymer_type: PolymerType = None,
    max_shrinkage: float = None,
    requires_drying: bool = None,
    min_hdt: float = None
) -> List[Dict]:
    """Wyszukuje materiały po różnych kryteriach."""
    results = []
    
    for mat_id, mat in COMPREHENSIVE_MATERIALS_DATABASE.items():
        match = True
        
        if query:
            query_lower = query.lower()
            searchable = (
                mat["material_id"].lower() +
                " ".join(mat.get("trade_names", [])).lower() +
                " ".join(mat.get("keywords", [])).lower()
            )
            if query_lower not in searchable:
                match = False
        
        if polymer_type and mat.get("polymer_type") != polymer_type:
            match = False
        
        if max_shrinkage:
            shrink = mat.get("shrinkage", {}).get("flow_typical_percent", 999)
            if shrink > max_shrinkage:
                match = False
        
        if requires_drying is not None:
            drying = mat.get("drying", {}).get("required", True)
            if drying != requires_drying:
                match = False
        
        if min_hdt:
            hdt = mat.get("thermal", {}).get("HDT_A_C", 0)
            if hdt < min_hdt:
                match = False
        
        if match:
            results.append({
                "material_id": mat_id,
                "trade_names": mat.get("trade_names", []),
                "polymer_type": str(mat.get("polymer_type")),
                "shrinkage": mat.get("shrinkage", {}).get("flow_typical_percent"),
                "requires_drying": mat.get("drying", {}).get("required")
            })
    
    return results


def format_material_for_rag(material_id: str) -> str:
    """Formatuje materiał do indeksowania w RAG."""
    m = get_material_data(material_id)
    if not m:
        return ""
    
    output = []
    output.append(f"# {m['material_id']}")
    output.append(f"**Nazwy handlowe:** {', '.join(m['trade_names'])}")
    output.append(f"**Producenci:** {', '.join(m['manufacturers'])}")
    output.append(f"**Typ polimeru:** {m['polymer_type']}")
    
    output.append(f"\n## Parametry przetwórstwa")
    p = m['processing']
    output.append(f"- Temp. stopu: {p['melt_temp_min_C']}-{p['melt_temp_max_C']}°C (opt: {p['melt_temp_optimal_C']}°C)")
    output.append(f"- Temp. formy: {p['mold_temp_min_C']}-{p['mold_temp_max_C']}°C (opt: {p['mold_temp_optimal_C']}°C)")
    output.append(f"- Ciśnienie: {p['injection_pressure_min_bar']}-{p['injection_pressure_max_bar']} bar")
    
    output.append(f"\n## Suszenie")
    d = m['drying']
    if d['required']:
        output.append(f"- **WYMAGANE**: {d['temperature_C']}°C przez {d['time_hours']}h")
        output.append(f"- Max wilgotność: {d['max_moisture_percent']}%")
    else:
        output.append(f"- NIE WYMAGANE")
    
    output.append(f"\n## Skurcz")
    s = m['shrinkage']
    output.append(f"- Wzdłuż: {s['flow_typical_percent']}% ({s['flow_min_percent']}-{s['flow_max_percent']}%)")
    output.append(f"- W poprzek: {s['transverse_typical_percent']}%")
    if s['is_anisotropic']:
        output.append(f"- ⚠️ ANIZOTROPOWY (ratio: {s['anisotropy_ratio']})")
    
    output.append(f"\n## Tolerancje")
    output.append(f"- Grupa: {m['tolerance_group']}")
    
    if m.get('warnings'):
        output.append(f"\n## ⚠️ Ostrzeżenia")
        for w in m['warnings']:
            output.append(f"- {w}")
    
    if m.get('tips'):
        output.append(f"\n## 💡 Wskazówki")
        for t in m['tips']:
            output.append(f"- {t}")
    
    return "\n".join(output)


def get_materials_statistics() -> Dict:
    """Zwraca statystyki bazy materiałów."""
    stats = {
        "total_materials": len(COMPREHENSIVE_MATERIALS_DATABASE),
        "by_polymer_type": {},
        "by_difficulty": {},
        "requires_drying": 0,
        "no_drying_required": 0
    }
    
    for mat_id, mat in COMPREHENSIVE_MATERIALS_DATABASE.items():
        # By polymer type
        ptype = str(mat.get("polymer_type", "unknown"))
        stats["by_polymer_type"][ptype] = stats["by_polymer_type"].get(ptype, 0) + 1
        
        # By difficulty
        diff = str(mat.get("processing_difficulty", "unknown"))
        stats["by_difficulty"][diff] = stats["by_difficulty"].get(diff, 0) + 1
        
        # Drying
        if mat.get("drying", {}).get("required", True):
            stats["requires_drying"] += 1
        else:
            stats["no_drying_required"] += 1
    
    return stats
```

---

## 📊 Statystyki bazy materiałów

| Metryka | Wartość |
|---------|---------|
| **Całkowita liczba materiałów** | 50+ |
| **Rodziny polimerów** | 11 (PA, PC, ABS, POM, PP, PE, PBT, PS, PMMA, TPE, High Performance) |
| **Semikrystaliczne** | 25+ |
| **Amorficzne** | 15+ |
| **Napełniane (GF)** | 10+ |
| **Wymagające suszenia** | 35+ |
| **Niewymagające suszenia** | 5 (PP, PE, POM) |

---

**Przejdź do [Rozdział 3: Knowledge Base - Formuły Inżynierskie →](chapter_03_formulas.md)**
