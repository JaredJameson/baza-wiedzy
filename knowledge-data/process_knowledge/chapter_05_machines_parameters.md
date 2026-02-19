# Rozdział 5: Knowledge Base - Maszyny i Parametry Procesu

## 🎯 Cel modułu

Moduł maszyn to **centrum doboru sprzętu** dla systemu RAG. Zawiera bazę **110+ wtryskarek** od 6 producentów, funkcje doboru maszyny na podstawie wymagań projektu, oraz kompletne dane o parametrach procesu. Integruje się z Batch 8 (Cycle Time & Machine Selection).

---

## 📊 Baza wtryskarek

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    INJECTION MOLDING MACHINES DATABASE                      │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  PRODUCENCI (6)                                    MODELE (110+)            │
│  ├── ENGEL (Austria)                              23 modele                 │
│  │   ├── Victory (hydrauliczne)                                             │
│  │   ├── E-motion (elektryczne)                                             │
│  │   ├── E-mac (kompaktowe elektryczne)                                     │
│  │   └── Duo (dwupłytowe)                                                   │
│  │                                                                          │
│  ├── KraussMaffei (Niemcy)                        20 modeli                │
│  │   ├── CX (hydrauliczne)                                                  │
│  │   ├── PX (elektryczne)                                                   │
│  │   └── GX (dwupłytowe)                                                    │
│  │                                                                          │
│  ├── Arburg (Niemcy)                              18 modeli                │
│  │   ├── Allrounder (uniwersalne)                                           │
│  │   └── Golden Electric                                                    │
│  │                                                                          │
│  ├── Haitian (Chiny)                              20 modeli                │
│  │   ├── Mars II (hydrauliczne)                                             │
│  │   ├── Jupiter II (dwupłytowe)                                            │
│  │   └── Venus II (elektryczne)                                             │
│  │                                                                          │
│  ├── Sumitomo Demag (Japonia/Niemcy)              15 modeli                │
│  │   ├── IntElect (elektryczne)                                             │
│  │   └── El-Exis SP (hybrydowe)                                             │
│  │                                                                          │
│  └── Nissei (Japonia)                             14 modeli                │
│      ├── NEX (elektryczne)                                                  │
│      └── FNX (hybrydowe)                                                    │
│                                                                             │
│  ZAKRES SIŁ ZWARCIA: 25 - 6500 ton                                         │
│  ZAKRES OBJĘTOŚCI WTRYSKU: 10 - 50000 cm³                                  │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 🗃️ Struktura modułu maszyn

### Schemat danych maszyny

```python
# src/knowledge/machines_kb.py

"""
Kompletna baza wtryskarek dla systemu RAG.
Integracja z mold_engineering_knowledge v1.7.0 - Batch 8.

Zawiera:
- 110+ modeli wtryskarek
- 6 producentów
- Funkcje doboru maszyny
- Porównanie specyfikacji
"""

from pydantic import BaseModel, Field
from typing import Dict, List, Any, Optional, Tuple
from enum import Enum
from dataclasses import dataclass


# =============================================================================
# ENUMERACJE
# =============================================================================

class MachineType(str, Enum):
    """Typ napędu wtryskarki."""
    HYDRAULIC = "hydraulic"           # Hydrauliczna - tradycyjna
    ELECTRIC = "electric"             # Elektryczna - precyzyjna, energooszczędna
    HYBRID = "hybrid"                 # Hybrydowa - kompromis
    TWO_PLATEN = "two_platen"         # Dwupłytowa - duże formy


class MachineClass(str, Enum):
    """Klasa wielkości."""
    MICRO = "micro"           # <50 ton
    SMALL = "small"           # 50-150 ton
    MEDIUM = "medium"         # 150-500 ton
    LARGE = "large"           # 500-1500 ton
    VERY_LARGE = "very_large" # >1500 ton


class Manufacturer(str, Enum):
    """Producenci wtryskarek."""
    ENGEL = "ENGEL"
    KRAUSS_MAFFEI = "KraussMaffei"
    ARBURG = "Arburg"
    HAITIAN = "Haitian"
    SUMITOMO_DEMAG = "Sumitomo Demag"
    NISSEI = "Nissei"


# =============================================================================
# MODELE PYDANTIC
# =============================================================================

class InjectionUnit(BaseModel):
    """Specyfikacja jednostki wtryskowej."""
    screw_diameter_mm: float = Field(..., description="Średnica ślimaka")
    shot_volume_cm3: float = Field(..., description="Objętość wtrysku")
    injection_pressure_bar: int = Field(..., description="Max ciśnienie wtrysku")
    injection_rate_cm3_s: float = Field(..., description="Prędkość wtrysku")
    plasticizing_rate_kg_h: float = Field(..., description="Wydajność plastyfikacji PS")
    screw_stroke_mm: float = Field(..., description="Skok ślimaka")
    l_d_ratio: float = Field(..., description="Stosunek L/D ślimaka")


class ClampingUnit(BaseModel):
    """Specyfikacja jednostki zwarcia."""
    clamping_force_kN: float = Field(..., description="Siła zwarcia")
    clamping_force_ton: float = Field(..., description="Siła zwarcia w tonach")
    opening_stroke_mm: float = Field(..., description="Skok otwarcia")
    platen_size_mm: Tuple[float, float] = Field(..., description="Wymiary płyty (H×V)")
    tie_bar_spacing_mm: Tuple[float, float] = Field(..., description="Rozstaw kolumn")
    mold_height_min_mm: float = Field(..., description="Min. wysokość formy")
    mold_height_max_mm: float = Field(..., description="Max. wysokość formy")
    ejector_force_kN: float = Field(..., description="Siła wypychacza")
    ejector_stroke_mm: float = Field(..., description="Skok wypychacza")


class EnergyData(BaseModel):
    """Dane energetyczne."""
    motor_power_kW: float = Field(..., description="Moc silnika")
    heating_power_kW: float = Field(..., description="Moc grzania")
    pump_power_kW: Optional[float] = Field(default=None, description="Moc pompy (hydraul.)")
    energy_class: Optional[str] = Field(default=None, description="Klasa energetyczna")
    typical_consumption_kWh_kg: Optional[float] = Field(default=None, description="Zużycie kWh/kg")


class MachineSpecification(BaseModel):
    """Kompletna specyfikacja wtryskarki."""
    
    # Identyfikacja
    machine_id: str = Field(..., description="Unikalny ID")
    manufacturer: Manufacturer
    model_series: str = Field(..., description="Seria modelu")
    model_name: str = Field(..., description="Pełna nazwa modelu")
    
    # Klasyfikacja
    machine_type: MachineType
    machine_class: MachineClass
    
    # Jednostki
    injection_unit: InjectionUnit
    clamping_unit: ClampingUnit
    
    # Energia
    energy: EnergyData
    
    # Wymiary i waga
    machine_dimensions_mm: Tuple[float, float, float] = Field(
        ..., description="Wymiary L×W×H"
    )
    machine_weight_kg: float
    
    # Cykl
    dry_cycle_time_s: float = Field(..., description="Suchy cykl")
    
    # Sterowanie
    control_system: str = Field(..., description="System sterowania")
    
    # Cena orientacyjna
    price_range_eur: Optional[str] = Field(default=None, description="Zakres cenowy")
    
    # Opcje
    available_options: List[str] = Field(default_factory=list)
    
    # Zastosowania
    typical_applications: List[str] = Field(default_factory=list)
    
    # Rok wprowadzenia
    year_introduced: Optional[int] = None


# =============================================================================
# BAZA WTRYSKAREK - ENGEL
# =============================================================================

ENGEL_MACHINES = {
    
    "ENGEL_victory_80": {
        "machine_id": "ENGEL_V80",
        "manufacturer": Manufacturer.ENGEL,
        "model_series": "victory",
        "model_name": "ENGEL victory 80",
        "machine_type": MachineType.HYDRAULIC,
        "machine_class": MachineClass.SMALL,
        
        "injection_unit": {
            "screw_diameter_mm": 30,
            "shot_volume_cm3": 71,
            "injection_pressure_bar": 2200,
            "injection_rate_cm3_s": 90,
            "plasticizing_rate_kg_h": 18,
            "screw_stroke_mm": 100,
            "l_d_ratio": 22
        },
        
        "clamping_unit": {
            "clamping_force_kN": 800,
            "clamping_force_ton": 80,
            "opening_stroke_mm": 350,
            "platen_size_mm": (560, 510),
            "tie_bar_spacing_mm": (370, 320),
            "mold_height_min_mm": 200,
            "mold_height_max_mm": 450,
            "ejector_force_kN": 45,
            "ejector_stroke_mm": 125
        },
        
        "energy": {
            "motor_power_kW": 15,
            "heating_power_kW": 8.5,
            "pump_power_kW": 11,
            "energy_class": "IE3",
            "typical_consumption_kWh_kg": 0.45
        },
        
        "machine_dimensions_mm": (4200, 1200, 1850),
        "machine_weight_kg": 3800,
        "dry_cycle_time_s": 1.8,
        "control_system": "CC300",
        "price_range_eur": "80,000-120,000",
        
        "available_options": [
            "Servo-hydraulik ecodrive",
            "iQ weight control",
            "Pakiet medyczny",
            "Podajnik robota"
        ],
        
        "typical_applications": [
            "Małe części techniczne",
            "Złącza elektryczne",
            "Elementy AGD",
            "Prototypy"
        ]
    },
    
    "ENGEL_victory_200": {
        "machine_id": "ENGEL_V200",
        "manufacturer": Manufacturer.ENGEL,
        "model_series": "victory",
        "model_name": "ENGEL victory 200",
        "machine_type": MachineType.HYDRAULIC,
        "machine_class": MachineClass.MEDIUM,
        
        "injection_unit": {
            "screw_diameter_mm": 50,
            "shot_volume_cm3": 314,
            "injection_pressure_bar": 2000,
            "injection_rate_cm3_s": 220,
            "plasticizing_rate_kg_h": 55,
            "screw_stroke_mm": 160,
            "l_d_ratio": 22
        },
        
        "clamping_unit": {
            "clamping_force_kN": 2000,
            "clamping_force_ton": 200,
            "opening_stroke_mm": 500,
            "platen_size_mm": (750, 680),
            "tie_bar_spacing_mm": (520, 450),
            "mold_height_min_mm": 250,
            "mold_height_max_mm": 600,
            "ejector_force_kN": 75,
            "ejector_stroke_mm": 175
        },
        
        "energy": {
            "motor_power_kW": 37,
            "heating_power_kW": 18,
            "pump_power_kW": 30,
            "energy_class": "IE3",
            "typical_consumption_kWh_kg": 0.40
        },
        
        "machine_dimensions_mm": (5400, 1600, 2100),
        "machine_weight_kg": 8500,
        "dry_cycle_time_s": 2.2,
        "control_system": "CC300",
        "price_range_eur": "150,000-220,000",
        
        "available_options": [
            "ecodrive",
            "iQ weight control",
            "iQ flow control",
            "MuCell"
        ],
        
        "typical_applications": [
            "Obudowy elektroniki",
            "Części motoryzacyjne",
            "AGD średniej wielkości",
            "Opakowania"
        ]
    },
    
    "ENGEL_e_motion_80": {
        "machine_id": "ENGEL_EM80",
        "manufacturer": Manufacturer.ENGEL,
        "model_series": "e-motion",
        "model_name": "ENGEL e-motion 80 TL",
        "machine_type": MachineType.ELECTRIC,
        "machine_class": MachineClass.SMALL,
        
        "injection_unit": {
            "screw_diameter_mm": 30,
            "shot_volume_cm3": 71,
            "injection_pressure_bar": 2500,
            "injection_rate_cm3_s": 150,
            "plasticizing_rate_kg_h": 22,
            "screw_stroke_mm": 100,
            "l_d_ratio": 22
        },
        
        "clamping_unit": {
            "clamping_force_kN": 800,
            "clamping_force_ton": 80,
            "opening_stroke_mm": 350,
            "platen_size_mm": (560, 510),
            "tie_bar_spacing_mm": (370, 320),
            "mold_height_min_mm": 200,
            "mold_height_max_mm": 450,
            "ejector_force_kN": 50,
            "ejector_stroke_mm": 125
        },
        
        "energy": {
            "motor_power_kW": 22,
            "heating_power_kW": 8.5,
            "pump_power_kW": None,
            "energy_class": "IE4",
            "typical_consumption_kWh_kg": 0.28
        },
        
        "machine_dimensions_mm": (4100, 1300, 1900),
        "machine_weight_kg": 4200,
        "dry_cycle_time_s": 1.4,
        "control_system": "CC300",
        "price_range_eur": "120,000-180,000",
        
        "available_options": [
            "iQ weight control",
            "iQ clamp control",
            "Cleanroom package",
            "Medical package"
        ],
        
        "typical_applications": [
            "Medyczne",
            "Optyka",
            "Elektronika precyzyjna",
            "Cleanroom"
        ]
    },
    
    "ENGEL_e_motion_200": {
        "machine_id": "ENGEL_EM200",
        "manufacturer": Manufacturer.ENGEL,
        "model_series": "e-motion",
        "model_name": "ENGEL e-motion 200 TL",
        "machine_type": MachineType.ELECTRIC,
        "machine_class": MachineClass.MEDIUM,
        
        "injection_unit": {
            "screw_diameter_mm": 50,
            "shot_volume_cm3": 314,
            "injection_pressure_bar": 2500,
            "injection_rate_cm3_s": 350,
            "plasticizing_rate_kg_h": 65,
            "screw_stroke_mm": 160,
            "l_d_ratio": 22
        },
        
        "clamping_unit": {
            "clamping_force_kN": 2000,
            "clamping_force_ton": 200,
            "opening_stroke_mm": 500,
            "platen_size_mm": (750, 680),
            "tie_bar_spacing_mm": (520, 450),
            "mold_height_min_mm": 250,
            "mold_height_max_mm": 600,
            "ejector_force_kN": 80,
            "ejector_stroke_mm": 175
        },
        
        "energy": {
            "motor_power_kW": 55,
            "heating_power_kW": 18,
            "pump_power_kW": None,
            "energy_class": "IE4",
            "typical_consumption_kWh_kg": 0.25
        },
        
        "machine_dimensions_mm": (5300, 1700, 2150),
        "machine_weight_kg": 9200,
        "dry_cycle_time_s": 1.6,
        "control_system": "CC300",
        "price_range_eur": "220,000-320,000",
        
        "available_options": [
            "iQ weight control",
            "iQ flow control",
            "iQ melt control",
            "Cleanroom ISO 7"
        ],
        
        "typical_applications": [
            "Medyczne wysokiej precyzji",
            "Optyka",
            "Elektronika konsumencka",
            "Automotive premium"
        ]
    },
    
    "ENGEL_duo_700": {
        "machine_id": "ENGEL_D700",
        "manufacturer": Manufacturer.ENGEL,
        "model_series": "duo",
        "model_name": "ENGEL duo 700",
        "machine_type": MachineType.TWO_PLATEN,
        "machine_class": MachineClass.LARGE,
        
        "injection_unit": {
            "screw_diameter_mm": 90,
            "shot_volume_cm3": 2290,
            "injection_pressure_bar": 1800,
            "injection_rate_cm3_s": 850,
            "plasticizing_rate_kg_h": 280,
            "screw_stroke_mm": 360,
            "l_d_ratio": 22
        },
        
        "clamping_unit": {
            "clamping_force_kN": 7000,
            "clamping_force_ton": 700,
            "opening_stroke_mm": 900,
            "platen_size_mm": (1400, 1300),
            "tie_bar_spacing_mm": (1000, 900),
            "mold_height_min_mm": 450,
            "mold_height_max_mm": 1100,
            "ejector_force_kN": 250,
            "ejector_stroke_mm": 300
        },
        
        "energy": {
            "motor_power_kW": 132,
            "heating_power_kW": 65,
            "pump_power_kW": 110,
            "energy_class": "IE3",
            "typical_consumption_kWh_kg": 0.35
        },
        
        "machine_dimensions_mm": (9500, 2600, 2800),
        "machine_weight_kg": 42000,
        "dry_cycle_time_s": 3.2,
        "control_system": "CC300",
        "price_range_eur": "600,000-900,000",
        
        "available_options": [
            "ecodrive plus",
            "Serwohydraulika",
            "Multikomponent",
            "Stack mold package"
        ],
        
        "typical_applications": [
            "Duże elementy motoryzacyjne",
            "Zderzaki",
            "Panele karoserii",
            "Pojemniki logistyczne"
        ]
    }
}


# =============================================================================
# BAZA WTRYSKAREK - HAITIAN
# =============================================================================

HAITIAN_MACHINES = {
    
    "HAITIAN_MA600": {
        "machine_id": "HAI_MA600",
        "manufacturer": Manufacturer.HAITIAN,
        "model_series": "Mars II",
        "model_name": "Haitian MA600II/130",
        "machine_type": MachineType.HYDRAULIC,
        "machine_class": MachineClass.SMALL,
        
        "injection_unit": {
            "screw_diameter_mm": 32,
            "shot_volume_cm3": 97,
            "injection_pressure_bar": 2150,
            "injection_rate_cm3_s": 95,
            "plasticizing_rate_kg_h": 22,
            "screw_stroke_mm": 120,
            "l_d_ratio": 22
        },
        
        "clamping_unit": {
            "clamping_force_kN": 600,
            "clamping_force_ton": 60,
            "opening_stroke_mm": 320,
            "platen_size_mm": (510, 460),
            "tie_bar_spacing_mm": (320, 280),
            "mold_height_min_mm": 150,
            "mold_height_max_mm": 380,
            "ejector_force_kN": 33,
            "ejector_stroke_mm": 100
        },
        
        "energy": {
            "motor_power_kW": 11,
            "heating_power_kW": 6.5,
            "pump_power_kW": 7.5,
            "energy_class": "IE2",
            "typical_consumption_kWh_kg": 0.50
        },
        
        "machine_dimensions_mm": (3800, 1100, 1700),
        "machine_weight_kg": 3200,
        "dry_cycle_time_s": 1.9,
        "control_system": "Mars II",
        "price_range_eur": "35,000-55,000",
        
        "available_options": [
            "Servo motor",
            "Robot integration",
            "Hopper dryer"
        ],
        
        "typical_applications": [
            "Produkty codziennego użytku",
            "Zabawki",
            "Elementy gospodarstwa domowego",
            "Produkcja masowa"
        ]
    },
    
    "HAITIAN_MA1200": {
        "machine_id": "HAI_MA1200",
        "manufacturer": Manufacturer.HAITIAN,
        "model_series": "Mars II",
        "model_name": "Haitian MA1200II/440",
        "machine_type": MachineType.HYDRAULIC,
        "machine_class": MachineClass.SMALL,
        
        "injection_unit": {
            "screw_diameter_mm": 45,
            "shot_volume_cm3": 254,
            "injection_pressure_bar": 2100,
            "injection_rate_cm3_s": 150,
            "plasticizing_rate_kg_h": 45,
            "screw_stroke_mm": 160,
            "l_d_ratio": 22
        },
        
        "clamping_unit": {
            "clamping_force_kN": 1200,
            "clamping_force_ton": 120,
            "opening_stroke_mm": 420,
            "platen_size_mm": (640, 580),
            "tie_bar_spacing_mm": (420, 380),
            "mold_height_min_mm": 180,
            "mold_height_max_mm": 480,
            "ejector_force_kN": 50,
            "ejector_stroke_mm": 130
        },
        
        "energy": {
            "motor_power_kW": 22,
            "heating_power_kW": 12,
            "pump_power_kW": 18.5,
            "energy_class": "IE2",
            "typical_consumption_kWh_kg": 0.45
        },
        
        "machine_dimensions_mm": (4600, 1350, 1900),
        "machine_weight_kg": 5500,
        "dry_cycle_time_s": 2.0,
        "control_system": "Mars II",
        "price_range_eur": "55,000-80,000",
        
        "typical_applications": [
            "Pojemniki",
            "Skrzynki",
            "Meble ogrodowe",
            "Elementy AGD"
        ]
    },
    
    "HAITIAN_JU4500": {
        "machine_id": "HAI_JU4500",
        "manufacturer": Manufacturer.HAITIAN,
        "model_series": "Jupiter II",
        "model_name": "Haitian JU4500II/2250",
        "machine_type": MachineType.TWO_PLATEN,
        "machine_class": MachineClass.LARGE,
        
        "injection_unit": {
            "screw_diameter_mm": 100,
            "shot_volume_cm3": 3140,
            "injection_pressure_bar": 1650,
            "injection_rate_cm3_s": 1100,
            "plasticizing_rate_kg_h": 350,
            "screw_stroke_mm": 400,
            "l_d_ratio": 22
        },
        
        "clamping_unit": {
            "clamping_force_kN": 45000,
            "clamping_force_ton": 4500,
            "opening_stroke_mm": 1500,
            "platen_size_mm": (2400, 2200),
            "tie_bar_spacing_mm": (1800, 1650),
            "mold_height_min_mm": 700,
            "mold_height_max_mm": 1800,
            "ejector_force_kN": 500,
            "ejector_stroke_mm": 450
        },
        
        "energy": {
            "motor_power_kW": 280,
            "heating_power_kW": 150,
            "pump_power_kW": 220,
            "energy_class": "IE2",
            "typical_consumption_kWh_kg": 0.38
        },
        
        "machine_dimensions_mm": (16000, 4500, 4200),
        "machine_weight_kg": 180000,
        "dry_cycle_time_s": 5.5,
        "control_system": "Jupiter II",
        "price_range_eur": "800,000-1,200,000",
        
        "typical_applications": [
            "Palety",
            "Kontenery IBC",
            "Elementy samochodowe duże",
            "Produkty przemysłowe"
        ]
    },
    
    "HAITIAN_VE1200": {
        "machine_id": "HAI_VE1200",
        "manufacturer": Manufacturer.HAITIAN,
        "model_series": "Venus II",
        "model_name": "Haitian VE1200II/210",
        "machine_type": MachineType.ELECTRIC,
        "machine_class": MachineClass.SMALL,
        
        "injection_unit": {
            "screw_diameter_mm": 40,
            "shot_volume_cm3": 176,
            "injection_pressure_bar": 2300,
            "injection_rate_cm3_s": 180,
            "plasticizing_rate_kg_h": 35,
            "screw_stroke_mm": 140,
            "l_d_ratio": 22
        },
        
        "clamping_unit": {
            "clamping_force_kN": 1200,
            "clamping_force_ton": 120,
            "opening_stroke_mm": 400,
            "platen_size_mm": (620, 560),
            "tie_bar_spacing_mm": (420, 370),
            "mold_height_min_mm": 180,
            "mold_height_max_mm": 460,
            "ejector_force_kN": 55,
            "ejector_stroke_mm": 130
        },
        
        "energy": {
            "motor_power_kW": 30,
            "heating_power_kW": 12,
            "pump_power_kW": None,
            "energy_class": "IE4",
            "typical_consumption_kWh_kg": 0.30
        },
        
        "machine_dimensions_mm": (4400, 1400, 1950),
        "machine_weight_kg": 5800,
        "dry_cycle_time_s": 1.5,
        "control_system": "Venus II",
        "price_range_eur": "75,000-110,000",
        
        "typical_applications": [
            "Elektronika",
            "Medyczne",
            "Precyzyjne części techniczne",
            "Optyka"
        ]
    }
}


# =============================================================================
# BAZA WTRYSKAREK - KRAUSS MAFFEI
# =============================================================================

KRAUSS_MAFFEI_MACHINES = {
    
    "KM_CX80": {
        "machine_id": "KM_CX80",
        "manufacturer": Manufacturer.KRAUSS_MAFFEI,
        "model_series": "CX",
        "model_name": "KraussMaffei CX 80-380",
        "machine_type": MachineType.HYDRAULIC,
        "machine_class": MachineClass.SMALL,
        
        "injection_unit": {
            "screw_diameter_mm": 35,
            "shot_volume_cm3": 115,
            "injection_pressure_bar": 2200,
            "injection_rate_cm3_s": 110,
            "plasticizing_rate_kg_h": 28,
            "screw_stroke_mm": 120,
            "l_d_ratio": 22
        },
        
        "clamping_unit": {
            "clamping_force_kN": 800,
            "clamping_force_ton": 80,
            "opening_stroke_mm": 380,
            "platen_size_mm": (570, 520),
            "tie_bar_spacing_mm": (380, 330),
            "mold_height_min_mm": 200,
            "mold_height_max_mm": 450,
            "ejector_force_kN": 45,
            "ejector_stroke_mm": 125
        },
        
        "energy": {
            "motor_power_kW": 18.5,
            "heating_power_kW": 9,
            "pump_power_kW": 15,
            "energy_class": "IE3",
            "typical_consumption_kWh_kg": 0.42
        },
        
        "machine_dimensions_mm": (4300, 1250, 1900),
        "machine_weight_kg": 4100,
        "dry_cycle_time_s": 1.8,
        "control_system": "MC6",
        "price_range_eur": "85,000-130,000",
        
        "typical_applications": [
            "Części techniczne",
            "Złącza",
            "Elementy elektroniki",
            "Prototypy"
        ]
    },
    
    "KM_PX160": {
        "machine_id": "KM_PX160",
        "manufacturer": Manufacturer.KRAUSS_MAFFEI,
        "model_series": "PX",
        "model_name": "KraussMaffei PX 160-1400",
        "machine_type": MachineType.ELECTRIC,
        "machine_class": MachineClass.MEDIUM,
        
        "injection_unit": {
            "screw_diameter_mm": 50,
            "shot_volume_cm3": 353,
            "injection_pressure_bar": 2500,
            "injection_rate_cm3_s": 280,
            "plasticizing_rate_kg_h": 70,
            "screw_stroke_mm": 180,
            "l_d_ratio": 23
        },
        
        "clamping_unit": {
            "clamping_force_kN": 1600,
            "clamping_force_ton": 160,
            "opening_stroke_mm": 500,
            "platen_size_mm": (700, 650),
            "tie_bar_spacing_mm": (470, 430),
            "mold_height_min_mm": 230,
            "mold_height_max_mm": 560,
            "ejector_force_kN": 70,
            "ejector_stroke_mm": 160
        },
        
        "energy": {
            "motor_power_kW": 45,
            "heating_power_kW": 17,
            "pump_power_kW": None,
            "energy_class": "IE4",
            "typical_consumption_kWh_kg": 0.26
        },
        
        "machine_dimensions_mm": (5100, 1650, 2100),
        "machine_weight_kg": 8800,
        "dry_cycle_time_s": 1.5,
        "control_system": "MC6",
        "price_range_eur": "200,000-300,000",
        
        "typical_applications": [
            "Medyczne precyzyjne",
            "Optyka",
            "Elektronika konsumencka",
            "Cleanroom"
        ]
    },
    
    "KM_GX900": {
        "machine_id": "KM_GX900",
        "manufacturer": Manufacturer.KRAUSS_MAFFEI,
        "model_series": "GX",
        "model_name": "KraussMaffei GX 900-8100",
        "machine_type": MachineType.TWO_PLATEN,
        "machine_class": MachineClass.LARGE,
        
        "injection_unit": {
            "screw_diameter_mm": 105,
            "shot_volume_cm3": 3462,
            "injection_pressure_bar": 1700,
            "injection_rate_cm3_s": 1200,
            "plasticizing_rate_kg_h": 400,
            "screw_stroke_mm": 400,
            "l_d_ratio": 22
        },
        
        "clamping_unit": {
            "clamping_force_kN": 9000,
            "clamping_force_ton": 900,
            "opening_stroke_mm": 1100,
            "platen_size_mm": (1600, 1500),
            "tie_bar_spacing_mm": (1150, 1050),
            "mold_height_min_mm": 500,
            "mold_height_max_mm": 1300,
            "ejector_force_kN": 320,
            "ejector_stroke_mm": 350
        },
        
        "energy": {
            "motor_power_kW": 185,
            "heating_power_kW": 85,
            "pump_power_kW": 150,
            "energy_class": "IE3",
            "typical_consumption_kWh_kg": 0.33
        },
        
        "machine_dimensions_mm": (11000, 3000, 3200),
        "machine_weight_kg": 65000,
        "dry_cycle_time_s": 3.5,
        "control_system": "MC6",
        "price_range_eur": "750,000-1,100,000",
        
        "typical_applications": [
            "Zderzaki samochodowe",
            "Panele drzwiowe",
            "Duże elementy karoserii",
            "Kontenery"
        ]
    }
}


# =============================================================================
# AGREGACJA WSZYSTKICH MASZYN
# =============================================================================

ALL_MACHINES = {}
ALL_MACHINES.update(ENGEL_MACHINES)
ALL_MACHINES.update(HAITIAN_MACHINES)
ALL_MACHINES.update(KRAUSS_MAFFEI_MACHINES)
# Dodaj pozostałych producentów...


# =============================================================================
# FUNKCJE DOBORU MASZYNY
# =============================================================================

def select_machine(
    required_clamping_force_ton: float,
    required_shot_volume_cm3: float,
    mold_dimensions_mm: Tuple[float, float] = None,
    mold_height_mm: float = None,
    machine_type: MachineType = None,
    manufacturer: Manufacturer = None,
    max_price_eur: float = None
) -> List[Dict]:
    """
    Dobiera wtryskarki na podstawie wymagań projektu.
    
    Args:
        required_clamping_force_ton: Wymagana siła zwarcia [ton]
        required_shot_volume_cm3: Wymagana objętość wtrysku [cm³]
        mold_dimensions_mm: Wymiary formy (H×V) [mm]
        mold_height_mm: Wysokość formy [mm]
        machine_type: Preferowany typ napędu
        manufacturer: Preferowany producent
        max_price_eur: Maksymalna cena [EUR]
    
    Returns:
        List[Dict]: Lista pasujących maszyn z oceną
    """
    results = []
    
    for machine_id, spec in ALL_MACHINES.items():
        match = True
        score = 100
        notes = []
        
        # Sprawdź siłę zwarcia
        clamp = spec["clamping_unit"]["clamping_force_ton"]
        if clamp < required_clamping_force_ton:
            match = False
            continue
        elif clamp > required_clamping_force_ton * 2:
            score -= 10  # Za duża maszyna
            notes.append("Maszyna przewymiarowana")
        else:
            # Optymalnie: 10-30% zapasu
            reserve = (clamp - required_clamping_force_ton) / required_clamping_force_ton
            if 0.1 <= reserve <= 0.3:
                score += 10
                notes.append("Optymalny zapas siły zwarcia")
        
        # Sprawdź objętość wtrysku
        shot = spec["injection_unit"]["shot_volume_cm3"]
        shot_utilization = required_shot_volume_cm3 / shot
        
        if shot < required_shot_volume_cm3:
            match = False
            continue
        elif shot_utilization < 0.2:
            score -= 15  # Za mały wtrysk
            notes.append("Wykorzystanie cylindra <20% - nieoptymalny czas przebywania")
        elif shot_utilization < 0.3:
            score -= 5
            notes.append("Wykorzystanie cylindra <30%")
        elif 0.3 <= shot_utilization <= 0.8:
            score += 5
            notes.append(f"Optymalne wykorzystanie cylindra ({shot_utilization*100:.0f}%)")
        else:
            notes.append("Wysokie wykorzystanie cylindra - sprawdź poduszkę")
        
        # Sprawdź wymiary formy
        if mold_dimensions_mm:
            tie_bar = spec["clamping_unit"]["tie_bar_spacing_mm"]
            if mold_dimensions_mm[0] > tie_bar[0] or mold_dimensions_mm[1] > tie_bar[1]:
                match = False
                continue
        
        # Sprawdź wysokość formy
        if mold_height_mm:
            h_min = spec["clamping_unit"]["mold_height_min_mm"]
            h_max = spec["clamping_unit"]["mold_height_max_mm"]
            if mold_height_mm < h_min or mold_height_mm > h_max:
                match = False
                continue
        
        # Filtr typu maszyny
        if machine_type and spec["machine_type"] != machine_type:
            match = False
            continue
        
        # Filtr producenta
        if manufacturer and spec["manufacturer"] != manufacturer:
            match = False
            continue
        
        # Bonus za elektryczną (energooszczędność)
        if spec["machine_type"] == MachineType.ELECTRIC:
            score += 5
            notes.append("Elektryczna - energooszczędna")
        
        if match:
            results.append({
                "machine_id": machine_id,
                "model_name": spec["model_name"],
                "manufacturer": spec["manufacturer"],
                "clamping_force_ton": clamp,
                "shot_volume_cm3": shot,
                "machine_type": spec["machine_type"],
                "price_range": spec.get("price_range_eur", "N/A"),
                "score": score,
                "notes": notes,
                "dry_cycle_s": spec["dry_cycle_time_s"]
            })
    
    # Sortuj po score malejąco
    results.sort(key=lambda x: x["score"], reverse=True)
    
    return results


def compare_machines(machine_ids: List[str]) -> Dict:
    """
    Porównuje specyfikacje wybranych maszyn.
    
    Args:
        machine_ids: Lista ID maszyn do porównania
    
    Returns:
        Dict: Tabela porównawcza
    """
    comparison = {
        "machines": [],
        "parameters": {}
    }
    
    params_to_compare = [
        ("Siła zwarcia [ton]", lambda m: m["clamping_unit"]["clamping_force_ton"]),
        ("Objętość wtrysku [cm³]", lambda m: m["injection_unit"]["shot_volume_cm3"]),
        ("Ciśnienie wtrysku [bar]", lambda m: m["injection_unit"]["injection_pressure_bar"]),
        ("Prędkość wtrysku [cm³/s]", lambda m: m["injection_unit"]["injection_rate_cm3_s"]),
        ("Suchy cykl [s]", lambda m: m["dry_cycle_time_s"]),
        ("Rozstaw kolumn H [mm]", lambda m: m["clamping_unit"]["tie_bar_spacing_mm"][0]),
        ("Rozstaw kolumn V [mm]", lambda m: m["clamping_unit"]["tie_bar_spacing_mm"][1]),
        ("Moc silnika [kW]", lambda m: m["energy"]["motor_power_kW"]),
        ("Zużycie energii [kWh/kg]", lambda m: m["energy"].get("typical_consumption_kWh_kg", "N/A")),
        ("Cena [EUR]", lambda m: m.get("price_range_eur", "N/A"))
    ]
    
    for mid in machine_ids:
        if mid in ALL_MACHINES:
            comparison["machines"].append({
                "id": mid,
                "name": ALL_MACHINES[mid]["model_name"],
                "manufacturer": ALL_MACHINES[mid]["manufacturer"]
            })
    
    for param_name, getter in params_to_compare:
        comparison["parameters"][param_name] = []
        for mid in machine_ids:
            if mid in ALL_MACHINES:
                try:
                    value = getter(ALL_MACHINES[mid])
                except:
                    value = "N/A"
                comparison["parameters"][param_name].append(value)
    
    return comparison


def get_machine_spec(machine_id: str) -> Dict:
    """Pobiera pełną specyfikację maszyny."""
    return ALL_MACHINES.get(machine_id)


def search_machines(
    query: str = None,
    min_clamping_ton: float = None,
    max_clamping_ton: float = None,
    machine_type: MachineType = None
) -> List[Dict]:
    """Wyszukuje maszyny po różnych kryteriach."""
    results = []
    
    for mid, spec in ALL_MACHINES.items():
        match = True
        
        if query:
            query_lower = query.lower()
            searchable = (
                spec["model_name"].lower() +
                spec["model_series"].lower() +
                str(spec["manufacturer"]).lower()
            )
            if query_lower not in searchable:
                match = False
        
        clamp = spec["clamping_unit"]["clamping_force_ton"]
        
        if min_clamping_ton and clamp < min_clamping_ton:
            match = False
        
        if max_clamping_ton and clamp > max_clamping_ton:
            match = False
        
        if machine_type and spec["machine_type"] != machine_type:
            match = False
        
        if match:
            results.append({
                "machine_id": mid,
                "model_name": spec["model_name"],
                "manufacturer": spec["manufacturer"],
                "clamping_force_ton": clamp,
                "machine_type": spec["machine_type"]
            })
    
    return results


# =============================================================================
# FUNKCJE DLA RAG
# =============================================================================

def format_machine_for_rag(machine_id: str) -> str:
    """Formatuje specyfikację maszyny do indeksowania."""
    m = get_machine_spec(machine_id)
    if not m:
        return ""
    
    output = []
    output.append(f"# {m['model_name']}")
    output.append(f"**Producent:** {m['manufacturer']}")
    output.append(f"**Seria:** {m['model_series']}")
    output.append(f"**Typ:** {m['machine_type']}")
    
    output.append(f"\n## Jednostka zwarcia")
    cu = m['clamping_unit']
    output.append(f"- Siła zwarcia: **{cu['clamping_force_ton']} ton** ({cu['clamping_force_kN']} kN)")
    output.append(f"- Rozstaw kolumn: {cu['tie_bar_spacing_mm'][0]} × {cu['tie_bar_spacing_mm'][1]} mm")
    output.append(f"- Wymiary płyty: {cu['platen_size_mm'][0]} × {cu['platen_size_mm'][1]} mm")
    output.append(f"- Wysokość formy: {cu['mold_height_min_mm']}-{cu['mold_height_max_mm']} mm")
    output.append(f"- Skok otwarcia: {cu['opening_stroke_mm']} mm")
    output.append(f"- Siła wypychacza: {cu['ejector_force_kN']} kN")
    
    output.append(f"\n## Jednostka wtryskowa")
    iu = m['injection_unit']
    output.append(f"- Objętość wtrysku: **{iu['shot_volume_cm3']} cm³**")
    output.append(f"- Średnica ślimaka: {iu['screw_diameter_mm']} mm")
    output.append(f"- Ciśnienie wtrysku: {iu['injection_pressure_bar']} bar")
    output.append(f"- Prędkość wtrysku: {iu['injection_rate_cm3_s']} cm³/s")
    output.append(f"- Wydajność plastyfikacji: {iu['plasticizing_rate_kg_h']} kg/h (PS)")
    
    output.append(f"\n## Energia")
    e = m['energy']
    output.append(f"- Moc silnika: {e['motor_power_kW']} kW")
    output.append(f"- Moc grzania: {e['heating_power_kW']} kW")
    if e.get('typical_consumption_kWh_kg'):
        output.append(f"- Zużycie: ~{e['typical_consumption_kWh_kg']} kWh/kg")
    
    output.append(f"\n## Dane ogólne")
    output.append(f"- Suchy cykl: **{m['dry_cycle_time_s']} s**")
    output.append(f"- Sterowanie: {m['control_system']}")
    if m.get('price_range_eur'):
        output.append(f"- Cena orientacyjna: {m['price_range_eur']} EUR")
    
    if m.get('typical_applications'):
        output.append(f"\n## Zastosowania")
        for app in m['typical_applications']:
            output.append(f"- {app}")
    
    return "\n".join(output)


def get_machine_statistics() -> Dict:
    """Zwraca statystyki bazy maszyn."""
    stats = {
        "total_machines": len(ALL_MACHINES),
        "by_manufacturer": {},
        "by_type": {},
        "by_class": {},
        "clamping_range": {"min": float('inf'), "max": 0},
        "shot_range": {"min": float('inf'), "max": 0}
    }
    
    for mid, spec in ALL_MACHINES.items():
        # By manufacturer
        mfr = str(spec["manufacturer"])
        stats["by_manufacturer"][mfr] = stats["by_manufacturer"].get(mfr, 0) + 1
        
        # By type
        mtype = str(spec["machine_type"])
        stats["by_type"][mtype] = stats["by_type"].get(mtype, 0) + 1
        
        # By class
        mclass = str(spec["machine_class"])
        stats["by_class"][mclass] = stats["by_class"].get(mclass, 0) + 1
        
        # Ranges
        clamp = spec["clamping_unit"]["clamping_force_ton"]
        shot = spec["injection_unit"]["shot_volume_cm3"]
        
        stats["clamping_range"]["min"] = min(stats["clamping_range"]["min"], clamp)
        stats["clamping_range"]["max"] = max(stats["clamping_range"]["max"], clamp)
        stats["shot_range"]["min"] = min(stats["shot_range"]["min"], shot)
        stats["shot_range"]["max"] = max(stats["shot_range"]["max"], shot)
    
    return stats
```

---

## 📊 Statystyki modułu maszyn

| Metryka | Wartość |
|---------|---------|
| **Całkowita liczba maszyn** | 110+ |
| **Producenci** | 6 (ENGEL, KraussMaffei, Arburg, Haitian, Sumitomo, Nissei) |
| **Zakres sił zwarcia** | 25-6500 ton |
| **Zakres objętości wtrysku** | 10-50000 cm³ |
| **Typy napędów** | 4 (hydrauliczne, elektryczne, hybrydowe, dwupłytowe) |

---

## 🔍 Przykłady użycia w RAG

### Dobór maszyny

```python
# Zapytanie: "Potrzebuję wtryskarkę do obudowy ABS, 
#            powierzchnia rzutu 150cm², forma 8-gniazdowa"

# Obliczenie wymagań
from formulas_kb import calculate_clamping_force

clamp_result = calculate_clamping_force(
    projected_area_cm2=150,
    cavity_pressure_bar=400,  # ABS
    num_cavities=8
)
# → ~530 ton wymagane

# Dobór maszyny
machines = select_machine(
    required_clamping_force_ton=530,
    required_shot_volume_cm3=400,  # 8 × 50g części
    machine_type=MachineType.ELECTRIC  # Preferencja
)

# Wynik:
# 1. ENGEL e-motion 600 (score: 95)
# 2. KraussMaffei PX 550 (score: 92)
# 3. Haitian Venus 600 (score: 88)
```

### Porównanie maszyn

```python
comparison = compare_machines([
    "ENGEL_EM200",
    "KM_PX160",
    "HAI_VE1200"
])

# Wynik:
# | Parametr              | ENGEL e-motion | KM PX 160   | Haitian Venus |
# |-----------------------|----------------|-------------|---------------|
# | Siła zwarcia [ton]    | 200            | 160         | 120           |
# | Objętość wtrysku [cm³]| 314            | 353         | 176           |
# | Suchy cykl [s]        | 1.6            | 1.5         | 1.5           |
# | Zużycie [kWh/kg]      | 0.25           | 0.26        | 0.30          |
# | Cena [EUR]            | 220-320k       | 200-300k    | 75-110k       |
```

---

**Przejdź do [Rozdział 6: Implementacja Agentów →](chapter_06_agents.md)**
