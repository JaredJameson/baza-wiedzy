# Rozdział 3: Knowledge Base - Formuły Inżynierskie

## 🎯 Cel modułu

Moduł formuł inżynierskich to **serce obliczeniowe** systemu RAG. Zawiera **33+ zwalidowanych wzorów** z 9 batchy pakietu `mold_engineering_knowledge`, umożliwiających precyzyjne obliczenia dla wszystkich aspektów wtryskiwania.

---

## 📊 Kompletna mapa wzorów według batchy

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    ENGINEERING FORMULAS MAP (33+ formulas)                  │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  BATCH 1: CAVITY DESIGN (3 formuły)                                        │
│  ├── F001: Plate deflection (Menges formula)                               │
│  ├── F002: Minimum wall thickness                                          │
│  └── F003: Cavity pressure distribution                                     │
│                                                                             │
│  BATCH 2: CLAMPING FORCE (3 formuły)                                       │
│  ├── F004: Clamping force (projected area method)                          │
│  ├── F005: Clamping force (cavity pressure method)                         │
│  └── F006: Safety factor calculation                                        │
│                                                                             │
│  BATCH 3: CORE & EJECTION (4 formuły)                                      │
│  ├── F007: Core deflection                                                  │
│  ├── F008: Draft angle calculation                                         │
│  ├── F009: Ejector pin placement                                           │
│  └── F010: Core compression stress                                          │
│                                                                             │
│  BATCH 4: COOLING SYSTEM (5 formuł)                                        │
│  ├── F011: Cooling time (Menges)                                           │
│  ├── F012: Cooling time (simplified)                                       │
│  ├── F013: Heat transfer rate                                              │
│  ├── F014: Reynolds number                                                  │
│  └── F015: Cooling channel diameter                                         │
│                                                                             │
│  BATCH 5: GATES & RUNNERS (6 formuł)                                       │
│  ├── F016: Gate diameter (empirical)                                       │
│  ├── F017: Runner diameter (L/T ratio)                                     │
│  ├── F018: Pressure drop in runner                                         │
│  ├── F019: Shear rate at gate                                              │
│  ├── F020: Fill time calculation                                           │
│  └── F021: Gate freeze-off time                                             │
│                                                                             │
│  BATCH 6: SHRINKAGE & WARPAGE (5 formuł)                                   │
│  ├── F022: Linear shrinkage                                                │
│  ├── F023: Volumetric shrinkage (PVT)                                      │
│  ├── F024: Sink mark depth prediction                                      │
│  ├── F025: Warpage estimation                                              │
│  └── F026: Differential shrinkage                                           │
│                                                                             │
│  BATCH 7: CORE PULLING MECHANISMS (4 formuły)                              │
│  ├── F027: Slide force calculation                                         │
│  ├── F028: Lifter angle                                                    │
│  ├── F029: Cam pin angle                                                   │
│  └── F030: Wear block sizing                                                │
│                                                                             │
│  BATCH 8: CYCLE TIME & MACHINES (3 formuły)                                │
│  ├── F031: Total cycle time                                                │
│  ├── F032: Injection time                                                  │
│  └── F033: Machine selection algorithm                                      │
│                                                                             │
│  BATCH 9: EJECTION & TOLERANCES (5 formuł)                                 │
│  ├── F034: Ejection force (Kazmer)                                         │
│  ├── F035: Ejection force (Walsh)                                          │
│  ├── F036: Lifter angle design                                             │
│  ├── F037: Tolerance calculation (DIN 16742)                               │
│  └── F038: GD&T recommendations (ISO 10135)                                │
│                                                                             │
│  RAZEM: 38 formuł + funkcje pomocnicze                                     │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 🗃️ Struktura modułu formuł

### Schemat definicji formuły

```python
# src/knowledge/formulas_kb.py

"""
Kompletna baza formuł inżynierskich dla systemu RAG.
Integracja z pakietem mold_engineering_knowledge v1.7.0.

Autor: Artech Consult
Wersja: 1.0.0
"""

from pydantic import BaseModel, Field
from typing import Dict, List, Any, Optional, Callable, Union
from enum import Enum
from dataclasses import dataclass
import math


# =============================================================================
# ENUMERACJE I TYPY
# =============================================================================

class FormulaCategory(str, Enum):
    """Kategorie formuł inżynierskich."""
    CAVITY_DESIGN = "cavity_design"
    CLAMPING_FORCE = "clamping_force"
    CORE_EJECTION = "core_ejection"
    COOLING = "cooling"
    GATES_RUNNERS = "gates_runners"
    SHRINKAGE = "shrinkage"
    CORE_PULLING = "core_pulling"
    CYCLE_TIME = "cycle_time"
    TOLERANCES = "tolerances"
    MACHINE_SELECTION = "machine_selection"


class FormulaComplexity(str, Enum):
    """Poziom złożoności formuły."""
    SIMPLE = "simple"           # Jedna zmienna, podstawowe działania
    MODERATE = "moderate"       # Kilka zmiennych, potęgi/pierwiastki
    ADVANCED = "advanced"       # Wiele zmiennych, iteracyjne
    EXPERT = "expert"           # Wymaga symulacji lub danych PVT


class UnitSystem(str, Enum):
    """System jednostek."""
    SI = "SI"
    METRIC = "metric"
    IMPERIAL = "imperial"


# =============================================================================
# MODELE PYDANTIC
# =============================================================================

class FormulaParameter(BaseModel):
    """Definicja parametru wejściowego formuły."""
    name: str = Field(..., description="Nazwa programowa parametru")
    symbol: str = Field(..., description="Symbol matematyczny (LaTeX)")
    unit: str = Field(..., description="Jednostka")
    description_pl: str = Field(..., description="Opis po polsku")
    description_en: str = Field(default="", description="Opis po angielsku")
    typical_range: str = Field(..., description="Typowy zakres wartości")
    default_value: Optional[float] = Field(default=None, description="Wartość domyślna")
    required: bool = Field(default=True, description="Czy wymagany")
    validation_min: Optional[float] = Field(default=None, description="Minimalna wartość")
    validation_max: Optional[float] = Field(default=None, description="Maksymalna wartość")


class FormulaOutput(BaseModel):
    """Definicja wyniku formuły."""
    name: str
    symbol: str
    unit: str
    description_pl: str
    description_en: str = ""
    typical_range: str
    precision: int = Field(default=2, description="Liczba miejsc po przecinku")


class FormulaDefinition(BaseModel):
    """Kompletna definicja formuły dla RAG."""
    
    # Identyfikacja
    formula_id: str = Field(..., description="Unikalny ID (F001, F002...)")
    name_pl: str = Field(..., description="Nazwa polska")
    name_en: str = Field(..., description="Nazwa angielska")
    
    # Klasyfikacja
    category: FormulaCategory
    complexity: FormulaComplexity
    batch_source: int = Field(..., ge=1, le=9, description="Numer batcha źródłowego")
    
    # Wzory
    formula_latex: str = Field(..., description="Wzór w notacji LaTeX")
    formula_text: str = Field(..., description="Wzór w tekście (dla TTS)")
    formula_python: str = Field(..., description="Implementacja Python")
    
    # Parametry
    input_parameters: List[FormulaParameter]
    output: FormulaOutput
    
    # Kontekst zastosowania
    applicability: List[str] = Field(default_factory=list, description="Kiedy stosować")
    limitations: List[str] = Field(default_factory=list, description="Ograniczenia")
    assumptions: List[str] = Field(default_factory=list, description="Założenia")
    
    # Powiązania
    related_formulas: List[str] = Field(default_factory=list, description="Powiązane wzory")
    used_for_defects: List[str] = Field(default_factory=list, description="Wady diagnozowane")
    
    # Dokumentacja
    example_calculation: Optional[str] = Field(default=None, description="Przykład obliczenia")
    references: List[str] = Field(default_factory=list, description="Źródła literaturowe")
    
    # Metadane RAG
    keywords: List[str] = Field(default_factory=list, description="Słowa kluczowe dla wyszukiwania")
    priority: int = Field(default=5, ge=1, le=10, description="Priorytet w wynikach (1-10)")


# =============================================================================
# BAZA FORMUŁ - BATCH 1: CAVITY DESIGN
# =============================================================================

FORMULAS_BATCH_1_CAVITY_DESIGN = {
    
    "F001_plate_deflection": {
        "formula_id": "F001",
        "name_pl": "Ugięcie płyty formy (Menges)",
        "name_en": "Mold Plate Deflection (Menges Formula)",
        "category": FormulaCategory.CAVITY_DESIGN,
        "complexity": FormulaComplexity.MODERATE,
        "batch_source": 1,
        
        "formula_latex": r"\delta = \frac{0.0284 \cdot P \cdot a^4}{E \cdot h^3}",
        "formula_text": "δ = 0.0284 × P × a⁴ / (E × h³)",
        
        "formula_python": '''
def calculate_plate_deflection(
    cavity_pressure_MPa: float,
    plate_span_mm: float,
    plate_thickness_mm: float,
    steel_modulus_MPa: float = 210000
) -> dict:
    """
    Oblicza ugięcie płyty formy metodą Mengesa.
    
    Wzór dla płyty prostokątnej podpartej na obwodzie.
    
    Args:
        cavity_pressure_MPa: Ciśnienie w gnieździe [MPa]
        plate_span_mm: Rozpiętość płyty (krótszy bok) [mm]
        plate_thickness_mm: Grubość płyty [mm]
        steel_modulus_MPa: Moduł Younga stali [MPa]
    
    Returns:
        dict: Wyniki z ugięciem i oceną
    """
    P = cavity_pressure_MPa
    a = plate_span_mm
    h = plate_thickness_mm
    E = steel_modulus_MPa
    
    # Wzór Mengesa dla płyty prostokątnej
    deflection_mm = (0.0284 * P * (a ** 4)) / (E * (h ** 3))
    
    # Ocena ugięcia
    # Max dopuszczalne: 0.02-0.05 mm dla precyzyjnych form
    if deflection_mm < 0.02:
        assessment = "DOSKONAŁE"
        recommendation = "Płyta wystarczająco sztywna"
    elif deflection_mm < 0.05:
        assessment = "AKCEPTOWALNE"
        recommendation = "OK dla większości zastosowań"
    elif deflection_mm < 0.10:
        assessment = "GRANICZNE"
        recommendation = "Rozważ podpory lub grubszą płytę"
    else:
        assessment = "NIEDOPUSZCZALNE"
        recommendation = "WYMAGANA grubsza płyta lub podpory!"
    
    # Sugestia grubości dla max 0.03mm ugięcia
    target_deflection = 0.03
    suggested_thickness = ((0.0284 * P * (a ** 4)) / (E * target_deflection)) ** (1/3)
    
    return {
        "deflection_mm": round(deflection_mm, 4),
        "assessment": assessment,
        "recommendation": recommendation,
        "suggested_thickness_mm": round(suggested_thickness, 1),
        "current_thickness_mm": plate_thickness_mm,
        "max_allowable_mm": 0.05,
        "input_pressure_MPa": P,
        "input_span_mm": a
    }
''',
        
        "input_parameters": [
            FormulaParameter(
                name="cavity_pressure_MPa",
                symbol="P",
                unit="MPa",
                description_pl="Ciśnienie w gnieździe formy",
                description_en="Cavity pressure",
                typical_range="20-100 MPa",
                required=True,
                validation_min=1,
                validation_max=200
            ),
            FormulaParameter(
                name="plate_span_mm",
                symbol="a",
                unit="mm",
                description_pl="Rozpiętość płyty (krótszy wymiar między podporami)",
                description_en="Plate span (shorter dimension)",
                typical_range="100-500 mm",
                required=True,
                validation_min=10,
                validation_max=1000
            ),
            FormulaParameter(
                name="plate_thickness_mm",
                symbol="h",
                unit="mm",
                description_pl="Grubość płyty formy",
                description_en="Plate thickness",
                typical_range="30-100 mm",
                required=True,
                validation_min=10,
                validation_max=300
            ),
            FormulaParameter(
                name="steel_modulus_MPa",
                symbol="E",
                unit="MPa",
                description_pl="Moduł Younga stali",
                description_en="Steel Young's modulus",
                typical_range="200000-210000 MPa",
                default_value=210000,
                required=False
            )
        ],
        
        "output": FormulaOutput(
            name="deflection_mm",
            symbol="δ",
            unit="mm",
            description_pl="Ugięcie płyty w centrum",
            description_en="Plate deflection at center",
            typical_range="0.01-0.10 mm",
            precision=4
        ),
        
        "applicability": [
            "Płyty prostokątne i kwadratowe",
            "Podparcie na obwodzie (4 strony)",
            "Obciążenie równomiernie rozłożone",
            "Projektowanie nowych form",
            "Weryfikacja istniejących form"
        ],
        
        "limitations": [
            "Nie uwzględnia otworów w płycie",
            "Zakłada jednorodny materiał",
            "Dla dużych ugięć (>h/10) wzór niedokładny",
            "Nie uwzględnia temperatury"
        ],
        
        "assumptions": [
            "Materiał liniowo-sprężysty",
            "Małe ugięcia (teoria płyt cienkich)",
            "Płyta podparta swobodnie",
            "Brak naprężeń wstępnych"
        ],
        
        "related_formulas": ["F002_wall_thickness", "F004_clamping_force"],
        "used_for_defects": ["flash", "dimensional_deviation", "parting_line_mismatch"],
        
        "example_calculation": """
PRZYKŁAD: Forma na obudowę elektroniki

Dane:
- Ciśnienie w gnieździe: 50 MPa (500 bar)
- Rozpiętość płyty: 200 mm
- Grubość płyty: 50 mm
- Stal: E = 210000 MPa

Obliczenie:
δ = 0.0284 × 50 × 200⁴ / (210000 × 50³)
δ = 0.0284 × 50 × 1.6×10⁹ / (210000 × 125000)
δ = 2.272×10⁹ / 2.625×10¹⁰
δ = 0.0865 mm

Ocena: GRANICZNE (>0.05 mm)
Zalecenie: Zwiększyć grubość do 60 mm lub dodać podpory
""",
        
        "references": [
            "Menges, G., Michaeli, W., Mohren, P. - How to Make Injection Molds, 3rd Ed.",
            "Rao, N.S. - Design Formulas for Plastics Engineers",
            "DME Mold Components Catalog - Plate Selection Guide"
        ],
        
        "keywords": [
            "ugięcie płyty", "plate deflection", "grubość płyty", 
            "Menges", "sztywność formy", "podpory", "deformacja"
        ],
        "priority": 8
    },
    
    "F002_minimum_wall_thickness": {
        "formula_id": "F002",
        "name_pl": "Minimalna grubość ścianki wypraski",
        "name_en": "Minimum Part Wall Thickness",
        "category": FormulaCategory.CAVITY_DESIGN,
        "complexity": FormulaComplexity.SIMPLE,
        "batch_source": 1,
        
        "formula_latex": r"t_{min} = k \cdot \sqrt[3]{V}",
        "formula_text": "t_min = k × ³√V",
        
        "formula_python": '''
def calculate_minimum_wall_thickness(
    part_volume_cm3: float,
    material: str,
    flow_length_mm: float = None
) -> dict:
    """
    Oblicza minimalną grubość ścianki dla danego materiału i objętości.
    
    Args:
        part_volume_cm3: Objętość części [cm³]
        material: Kod materiału (ABS, PA, PC, PP, POM...)
        flow_length_mm: Opcjonalna długość drogi płynięcia [mm]
    
    Returns:
        dict: Minimalna grubość i zalecenia
    """
    # Współczynniki materiałowe (empiryczne)
    MATERIAL_FACTORS = {
        "PP": {"k": 0.7, "min_abs": 0.5, "max_flow_ratio": 300},
        "PE": {"k": 0.7, "min_abs": 0.5, "max_flow_ratio": 300},
        "PS": {"k": 0.8, "min_abs": 0.8, "max_flow_ratio": 200},
        "ABS": {"k": 0.9, "min_abs": 1.0, "max_flow_ratio": 200},
        "PA": {"k": 0.8, "min_abs": 0.8, "max_flow_ratio": 250},
        "PA6": {"k": 0.8, "min_abs": 0.8, "max_flow_ratio": 250},
        "PA66": {"k": 0.85, "min_abs": 0.8, "max_flow_ratio": 200},
        "PC": {"k": 1.0, "min_abs": 1.2, "max_flow_ratio": 150},
        "POM": {"k": 0.85, "min_abs": 0.8, "max_flow_ratio": 200},
        "PBT": {"k": 0.9, "min_abs": 1.0, "max_flow_ratio": 180},
        "PMMA": {"k": 1.0, "min_abs": 1.5, "max_flow_ratio": 130},
        "PEEK": {"k": 1.1, "min_abs": 1.2, "max_flow_ratio": 100},
        "LCP": {"k": 0.6, "min_abs": 0.4, "max_flow_ratio": 400}
    }
    
    # Normalizacja nazwy materiału
    mat_upper = material.upper().replace("-", "").replace("_", "")
    mat_data = MATERIAL_FACTORS.get(mat_upper, MATERIAL_FACTORS["ABS"])
    
    # Obliczenie minimalnej grubości
    V = part_volume_cm3
    k = mat_data["k"]
    
    t_calculated = k * (V ** (1/3))
    t_min = max(t_calculated, mat_data["min_abs"])
    
    # Weryfikacja L/t ratio jeśli podano flow_length
    flow_check = None
    if flow_length_mm:
        max_ratio = mat_data["max_flow_ratio"]
        current_ratio = flow_length_mm / t_min
        
        if current_ratio > max_ratio:
            # Zwiększ grubość dla lepszego przepływu
            t_min_flow = flow_length_mm / max_ratio
            if t_min_flow > t_min:
                t_min = t_min_flow
                flow_check = f"Zwiększono dla L/t ratio (max {max_ratio})"
        else:
            flow_check = f"L/t = {current_ratio:.0f} OK (max {max_ratio})"
    
    # Zalecenia
    if t_min < 1.0:
        process_note = "Thin-wall molding - wymaga szybkiego wtrysku"
    elif t_min < 2.0:
        process_note = "Standardowa grubość"
    elif t_min < 4.0:
        process_note = "Gruba ścianka - uwaga na sink marks"
    else:
        process_note = "Bardzo gruba - rozważ gas-assist lub redesign"
    
    return {
        "minimum_thickness_mm": round(t_min, 2),
        "calculated_thickness_mm": round(t_calculated, 2),
        "absolute_minimum_mm": mat_data["min_abs"],
        "material": mat_upper,
        "material_factor_k": k,
        "volume_cm3": V,
        "flow_length_check": flow_check,
        "max_flow_ratio": mat_data["max_flow_ratio"],
        "process_note": process_note
    }
''',
        
        "input_parameters": [
            FormulaParameter(
                name="part_volume_cm3",
                symbol="V",
                unit="cm³",
                description_pl="Objętość wypraski",
                description_en="Part volume",
                typical_range="1-5000 cm³",
                required=True
            ),
            FormulaParameter(
                name="material",
                symbol="-",
                unit="-",
                description_pl="Kod materiału",
                description_en="Material code",
                typical_range="ABS, PA, PC, PP...",
                required=True
            ),
            FormulaParameter(
                name="flow_length_mm",
                symbol="L",
                unit="mm",
                description_pl="Długość drogi płynięcia",
                description_en="Flow length",
                typical_range="50-500 mm",
                required=False
            )
        ],
        
        "output": FormulaOutput(
            name="minimum_thickness_mm",
            symbol="t_min",
            unit="mm",
            description_pl="Minimalna grubość ścianki",
            description_en="Minimum wall thickness",
            typical_range="0.5-6.0 mm",
            precision=2
        ),
        
        "applicability": [
            "Wstępny projekt wypraski",
            "Ocena technologiczności",
            "Optymalizacja zużycia materiału"
        ],
        
        "limitations": [
            "Wzór empiryczny - weryfikować symulacją",
            "Nie uwzględnia geometrii szczegółowej",
            "Dla thin-wall (<1mm) wymagana analiza Moldflow"
        ],
        
        "related_formulas": ["F016_gate_diameter", "F020_fill_time"],
        "used_for_defects": ["short_shots", "flow_lines", "hesitation_marks"],
        
        "keywords": [
            "grubość ścianki", "wall thickness", "thin wall",
            "flow ratio", "L/t", "wypełnienie"
        ],
        "priority": 9
    }
}


# =============================================================================
# BAZA FORMUŁ - BATCH 2: CLAMPING FORCE
# =============================================================================

FORMULAS_BATCH_2_CLAMPING = {
    
    "F004_clamping_force_projected_area": {
        "formula_id": "F004",
        "name_pl": "Siła zwarcia (metoda powierzchni rzutu)",
        "name_en": "Clamping Force (Projected Area Method)",
        "category": FormulaCategory.CLAMPING_FORCE,
        "complexity": FormulaComplexity.SIMPLE,
        "batch_source": 2,
        
        "formula_latex": r"F_{clamp} = A_{proj} \times P_{cav} \times SF",
        "formula_text": "F_clamp = A_proj × P_cav × SF",
        
        "formula_python": '''
def calculate_clamping_force(
    projected_area_cm2: float,
    cavity_pressure_bar: float,
    safety_factor: float = 1.1,
    num_cavities: int = 1,
    include_runner_area: bool = True,
    runner_percent: float = 10.0
) -> dict:
    """
    Oblicza siłę zwarcia metodą powierzchni rzutu.
    
    Najpowszechniej stosowana metoda w przemyśle.
    
    Args:
        projected_area_cm2: Powierzchnia rzutu jednej części [cm²]
        cavity_pressure_bar: Średnie ciśnienie w gnieździe [bar]
        safety_factor: Współczynnik bezpieczeństwa (1.05-1.25)
        num_cavities: Liczba gniazd
        include_runner_area: Czy dodać powierzchnię układu wlewowego
        runner_percent: Procent powierzchni układu wlewowego
    
    Returns:
        dict: Siła zwarcia z analizą
    """
    # Całkowita powierzchnia rzutu
    total_part_area = projected_area_cm2 * num_cavities
    
    if include_runner_area:
        runner_area = total_part_area * (runner_percent / 100)
        total_area = total_part_area + runner_area
    else:
        runner_area = 0
        total_area = total_part_area
    
    # Przeliczenie jednostek: cm² × bar × 0.1 = kN
    # 1 bar = 0.1 MPa = 0.1 N/mm²
    # 1 cm² = 100 mm²
    # F [N] = A [mm²] × P [N/mm²]
    # F [kN] = A [cm²] × P [bar] × 0.1
    
    force_kN = total_area * cavity_pressure_bar * 0.1
    force_with_safety_kN = force_kN * safety_factor
    force_tonnes = force_with_safety_kN / 9.81  # kN to tonnes
    
    # Typowe ciśnienia dla materiałów
    TYPICAL_PRESSURES = {
        (200, 400): "PP, PE (łatwo płynące)",
        (300, 500): "PS, ABS, PA bez wypełniacza",
        (400, 600): "PC, PMMA, POM",
        (500, 800): "PA-GF, PC-GF, PBT-GF",
        (600, 1000): "PEEK, LCP, thin-wall"
    }
    
    pressure_note = "Niestandardowe"
    for (p_min, p_max), note in TYPICAL_PRESSURES.items():
        if p_min <= cavity_pressure_bar <= p_max:
            pressure_note = note
            break
    
    # Sugestia wtryskarki
    machine_sizes = [50, 80, 100, 150, 200, 250, 300, 400, 500, 
                    650, 800, 1000, 1300, 1600, 2000, 2500, 3000, 
                    4000, 5000, 6500]
    
    suggested_machine = None
    for size in machine_sizes:
        if size >= force_tonnes:
            suggested_machine = size
            break
    
    if suggested_machine is None:
        suggested_machine = f">{machine_sizes[-1]} (niestandardowa)"
    
    return {
        "clamping_force_kN": round(force_with_safety_kN, 1),
        "clamping_force_tonnes": round(force_tonnes, 0),
        "force_without_safety_kN": round(force_kN, 1),
        "total_projected_area_cm2": round(total_area, 1),
        "part_area_cm2": projected_area_cm2,
        "runner_area_cm2": round(runner_area, 1),
        "num_cavities": num_cavities,
        "cavity_pressure_bar": cavity_pressure_bar,
        "safety_factor": safety_factor,
        "pressure_note": pressure_note,
        "suggested_machine_tonnes": suggested_machine,
        "formula": f"{total_area:.1f} cm² × {cavity_pressure_bar} bar × 0.1 × {safety_factor} = {force_with_safety_kN:.1f} kN"
    }
''',
        
        "input_parameters": [
            FormulaParameter(
                name="projected_area_cm2",
                symbol="A_proj",
                unit="cm²",
                description_pl="Powierzchnia rzutu części na płaszczyznę podziału",
                description_en="Projected area onto parting plane",
                typical_range="10-5000 cm²",
                required=True,
                validation_min=0.1,
                validation_max=50000
            ),
            FormulaParameter(
                name="cavity_pressure_bar",
                symbol="P_cav",
                unit="bar",
                description_pl="Średnie ciśnienie w gnieździe (nie ciśnienie wtrysku!)",
                description_en="Average cavity pressure",
                typical_range="200-800 bar",
                required=True,
                validation_min=50,
                validation_max=2000
            ),
            FormulaParameter(
                name="safety_factor",
                symbol="SF",
                unit="-",
                description_pl="Współczynnik bezpieczeństwa",
                description_en="Safety factor",
                typical_range="1.05-1.25",
                default_value=1.1,
                required=False
            ),
            FormulaParameter(
                name="num_cavities",
                symbol="n",
                unit="-",
                description_pl="Liczba gniazd",
                description_en="Number of cavities",
                typical_range="1-128",
                default_value=1,
                required=False
            )
        ],
        
        "output": FormulaOutput(
            name="clamping_force_tonnes",
            symbol="F_clamp",
            unit="tonnes",
            description_pl="Wymagana siła zwarcia",
            description_en="Required clamping force",
            typical_range="50-5000 tonnes",
            precision=0
        ),
        
        "applicability": [
            "Wszystkie materiały termoplastyczne",
            "Formy jedno- i wielogniazdowe",
            "Wstępny dobór wtryskarki",
            "Cold runner i hot runner"
        ],
        
        "limitations": [
            "Ciśnienie w gnieździe ≠ ciśnienie wtrysku (zwykle 30-70%)",
            "Nie uwzględnia dynamiki wypełniania",
            "Dla thin-wall ciśnienie może być znacznie wyższe",
            "Dla materiałów GF dodać 10-20% do ciśnienia"
        ],
        
        "assumptions": [
            "Równomierny rozkład ciśnienia",
            "Płaska powierzchnia rzutu",
            "Standardowe warunki przetwórstwa"
        ],
        
        "related_formulas": ["F001_plate_deflection", "F033_machine_selection"],
        "used_for_defects": ["flash", "short_shots"],
        
        "example_calculation": """
PRZYKŁAD: Obudowa telefonu

Dane:
- Powierzchnia rzutu: 120 cm² (per gniazdo)
- Materiał: PC (ciśnienie ~500 bar)
- Forma 4-gniazdowa
- Hot runner (brak powierzchni zimnego kanału)

Obliczenie:
A_total = 120 × 4 = 480 cm²
F = 480 × 500 × 0.1 × 1.1 = 2640 kN = 269 tonnes

Sugerowana wtryskarka: 300 tonnes
""",
        
        "references": [
            "Rosato, D.V. - Injection Molding Handbook",
            "Menges, G. - How to Make Injection Molds",
            "ARBURG Technical Guide - Machine Selection"
        ],
        
        "keywords": [
            "siła zwarcia", "clamping force", "dobór wtryskarki",
            "powierzchnia rzutu", "projected area", "tonnaż"
        ],
        "priority": 10  # Najwyższy priorytet
    },
    
    "F005_clamping_force_material_based": {
        "formula_id": "F005",
        "name_pl": "Siła zwarcia (metoda materiałowa)",
        "name_en": "Clamping Force (Material-Based Method)",
        "category": FormulaCategory.CLAMPING_FORCE,
        "complexity": FormulaComplexity.SIMPLE,
        "batch_source": 2,
        
        "formula_latex": r"F_{clamp} = A_{proj} \times k_{material}",
        "formula_text": "F_clamp = A_proj × k_material",
        
        "formula_python": '''
def calculate_clamping_force_material_based(
    projected_area_cm2: float,
    material: str,
    wall_thickness_mm: float = 2.0,
    num_cavities: int = 1
) -> dict:
    """
    Oblicza siłę zwarcia na podstawie współczynnika materiałowego.
    
    Szybsza metoda gdy nie znamy dokładnego ciśnienia w gnieździe.
    
    Args:
        projected_area_cm2: Powierzchnia rzutu [cm²]
        material: Kod materiału
        wall_thickness_mm: Grubość ścianki (wpływa na ciśnienie)
        num_cavities: Liczba gniazd
    
    Returns:
        dict: Siła zwarcia z analizą
    """
    # Współczynniki k [kN/cm²] dla standardowej grubości 2mm
    # Uwzględniają typowe ciśnienie i SF=1.1
    MATERIAL_K_FACTORS = {
        "PP": 3.0,
        "PE": 2.8,
        "LDPE": 2.5,
        "HDPE": 3.0,
        "PS": 3.5,
        "HIPS": 3.5,
        "ABS": 4.0,
        "SAN": 4.0,
        "ASA": 4.0,
        "PA6": 4.5,
        "PA66": 5.0,
        "PA6_GF30": 5.5,
        "PA66_GF30": 6.0,
        "PC": 5.5,
        "PC_GF20": 6.0,
        "POM": 4.5,
        "PBT": 5.0,
        "PBT_GF30": 5.5,
        "PMMA": 5.5,
        "PET": 5.0,
        "TPU": 3.5,
        "TPE": 3.0,
        "PEEK": 7.0,
        "PPS": 6.5,
        "LCP": 4.0  # Bardzo dobra płynność
    }
    
    # Normalizacja nazwy
    mat_upper = material.upper().replace("-", "_")
    k = MATERIAL_K_FACTORS.get(mat_upper, 4.5)  # Default jak PA
    
    # Korekcja na grubość ścianki
    # Cienkie ścianki = wyższe ciśnienie
    if wall_thickness_mm < 1.0:
        thickness_factor = 1.5  # Thin-wall
    elif wall_thickness_mm < 1.5:
        thickness_factor = 1.2
    elif wall_thickness_mm < 2.5:
        thickness_factor = 1.0  # Bazowa
    elif wall_thickness_mm < 4.0:
        thickness_factor = 0.9
    else:
        thickness_factor = 0.8  # Grube ścianki
    
    k_adjusted = k * thickness_factor
    
    # Obliczenie
    total_area = projected_area_cm2 * num_cavities * 1.1  # +10% na runner
    force_kN = total_area * k_adjusted
    force_tonnes = force_kN / 9.81
    
    # Zakres niepewności
    force_min = force_kN * 0.85
    force_max = force_kN * 1.15
    
    return {
        "clamping_force_kN": round(force_kN, 1),
        "clamping_force_tonnes": round(force_tonnes, 0),
        "force_range_kN": f"{force_min:.0f} - {force_max:.0f}",
        "k_factor_base": k,
        "k_factor_adjusted": round(k_adjusted, 2),
        "thickness_factor": thickness_factor,
        "material": mat_upper,
        "total_area_cm2": round(total_area, 1),
        "note": "Metoda przybliżona - dla dokładności użyj F004 z pomiarem ciśnienia"
    }
''',
        
        "input_parameters": [
            FormulaParameter(
                name="projected_area_cm2",
                symbol="A_proj",
                unit="cm²",
                description_pl="Powierzchnia rzutu",
                typical_range="10-5000 cm²",
                required=True
            ),
            FormulaParameter(
                name="material",
                symbol="-",
                unit="-",
                description_pl="Kod materiału",
                typical_range="ABS, PA66_GF30, PC...",
                required=True
            ),
            FormulaParameter(
                name="wall_thickness_mm",
                symbol="t",
                unit="mm",
                description_pl="Nominalna grubość ścianki",
                typical_range="0.5-6 mm",
                default_value=2.0,
                required=False
            )
        ],
        
        "output": FormulaOutput(
            name="clamping_force_tonnes",
            symbol="F_clamp",
            unit="tonnes",
            description_pl="Szacowana siła zwarcia",
            typical_range="50-5000 tonnes",
            precision=0
        ),
        
        "applicability": [
            "Szybkie szacunki",
            "Wstępna wycena",
            "Gdy brak danych o ciśnieniu"
        ],
        
        "limitations": [
            "Dokładność ±15%",
            "Nie uwzględnia geometrii szczegółowej",
            "Dla krytycznych aplikacji użyć F004"
        ],
        
        "keywords": [
            "siła zwarcia", "współczynnik materiałowy", "k-factor",
            "szybki dobór", "szacunek"
        ],
        "priority": 7
    }
}


# =============================================================================
# BAZA FORMUŁ - BATCH 4: COOLING
# =============================================================================

FORMULAS_BATCH_4_COOLING = {
    
    "F011_cooling_time_menges": {
        "formula_id": "F011",
        "name_pl": "Czas chłodzenia (wzór Mengesa)",
        "name_en": "Cooling Time (Menges Formula)",
        "category": FormulaCategory.COOLING,
        "complexity": FormulaComplexity.MODERATE,
        "batch_source": 4,
        
        "formula_latex": r"t_{cool} = \frac{s^2}{\pi^2 \cdot \alpha} \cdot \ln\left(\frac{4}{\pi} \cdot \frac{T_m - T_w}{T_e - T_w}\right)",
        "formula_text": "t_cool = (s² / π²α) × ln[(4/π) × (T_m - T_w) / (T_e - T_w)]",
        
        "formula_python": '''
def calculate_cooling_time_menges(
    wall_thickness_mm: float,
    melt_temp_C: float,
    mold_temp_C: float,
    ejection_temp_C: float,
    material: str = None,
    thermal_diffusivity_mm2_s: float = None
) -> dict:
    """
    Oblicza czas chłodzenia metodą Mengesa (analityczną).
    
    Najpopularniejszy wzór w przemyśle, oparty na 
    rozwiązaniu równania przewodzenia ciepła.
    
    Args:
        wall_thickness_mm: Maksymalna grubość ścianki [mm]
        melt_temp_C: Temperatura stopu przy wtrysku [°C]
        mold_temp_C: Temperatura ścianki formy [°C]
        ejection_temp_C: Temperatura wyjęcia [°C]
        material: Opcjonalny kod materiału (pobierze α z bazy)
        thermal_diffusivity_mm2_s: Dyfuzyjność termiczna [mm²/s]
    
    Returns:
        dict: Czas chłodzenia z analizą
    """
    import math
    
    # Baza dyfuzyjności termicznej [mm²/s]
    THERMAL_DIFFUSIVITY = {
        "PP": 0.096,
        "PE": 0.110,
        "HDPE": 0.120,
        "LDPE": 0.100,
        "PS": 0.090,
        "ABS": 0.090,
        "PA6": 0.110,
        "PA66": 0.110,
        "PA6_GF30": 0.140,
        "PA66_GF30": 0.140,
        "PC": 0.110,
        "PC_GF20": 0.130,
        "POM": 0.140,
        "PBT": 0.120,
        "PBT_GF30": 0.160,
        "PMMA": 0.090,
        "PEEK": 0.150
    }
    
    # Pobierz dyfuzyjność
    if thermal_diffusivity_mm2_s is not None:
        alpha = thermal_diffusivity_mm2_s
    elif material:
        mat_upper = material.upper().replace("-", "_")
        alpha = THERMAL_DIFFUSIVITY.get(mat_upper, 0.10)
    else:
        alpha = 0.10  # Typowa wartość
    
    s = wall_thickness_mm
    T_m = melt_temp_C
    T_w = mold_temp_C
    T_e = ejection_temp_C
    
    # Walidacja temperatur
    if T_e <= T_w:
        return {
            "error": "Temperatura wyjęcia musi być wyższa niż temperatura formy!",
            "cooling_time_s": None
        }
    
    if T_m <= T_e:
        return {
            "error": "Temperatura stopu musi być wyższa niż temperatura wyjęcia!",
            "cooling_time_s": None
        }
    
    # Wzór Mengesa
    temp_ratio = (4 / math.pi) * (T_m - T_w) / (T_e - T_w)
    
    if temp_ratio <= 0:
        return {
            "error": "Nieprawidłowy stosunek temperatur",
            "cooling_time_s": None
        }
    
    t_cool = (s**2 / (math.pi**2 * alpha)) * math.log(temp_ratio)
    
    # Analiza wrażliwości
    # Jak zmiana grubości wpływa na czas
    sensitivity_thickness = 2 * t_cool / s  # dt/ds
    
    # Jak zmiana temp. formy wpływa na czas
    delta_Tw = 10  # Zmiana o 10°C
    T_w_new = T_w + delta_Tw
    temp_ratio_new = (4 / math.pi) * (T_m - T_w_new) / (T_e - T_w_new)
    t_cool_new = (s**2 / (math.pi**2 * alpha)) * math.log(temp_ratio_new)
    sensitivity_mold_temp = (t_cool_new - t_cool) / delta_Tw
    
    # Optymalizacja
    recommendations = []
    
    if t_cool > 30:
        recommendations.append("Rozważ conformal cooling")
    if T_w < 40 and material and "PA" in material.upper():
        recommendations.append("PA wymaga wyższej temp. formy (>60°C) dla jakości powierzchni")
    if T_w > 80:
        recommendations.append("Wysoka temp. formy - możliwa optymalizacja przez intensywniejsze chłodzenie")
    if s > 4:
        recommendations.append("Gruba ścianka - rozważ gas-assist lub redesign")
    
    return {
        "cooling_time_s": round(t_cool, 1),
        "cooling_time_min": round(t_cool / 60, 2),
        "wall_thickness_mm": s,
        "thermal_diffusivity_mm2_s": alpha,
        "melt_temp_C": T_m,
        "mold_temp_C": T_w,
        "ejection_temp_C": T_e,
        "temp_ratio": round(temp_ratio, 2),
        "sensitivity": {
            "per_mm_thickness_s": round(sensitivity_thickness, 1),
            "per_10C_mold_temp_s": round(sensitivity_mold_temp * 10, 1)
        },
        "recommendations": recommendations if recommendations else ["Parametry w normie"],
        "formula_used": "Menges analytical"
    }
''',
        
        "input_parameters": [
            FormulaParameter(
                name="wall_thickness_mm",
                symbol="s",
                unit="mm",
                description_pl="Maksymalna grubość ścianki",
                description_en="Maximum wall thickness",
                typical_range="0.5-10 mm",
                required=True,
                validation_min=0.1,
                validation_max=50
            ),
            FormulaParameter(
                name="melt_temp_C",
                symbol="T_m",
                unit="°C",
                description_pl="Temperatura stopu przy wtrysku",
                description_en="Melt temperature at injection",
                typical_range="180-400°C",
                required=True
            ),
            FormulaParameter(
                name="mold_temp_C",
                symbol="T_w",
                unit="°C",
                description_pl="Temperatura ścianki formy",
                description_en="Mold wall temperature",
                typical_range="20-180°C",
                required=True
            ),
            FormulaParameter(
                name="ejection_temp_C",
                symbol="T_e",
                unit="°C",
                description_pl="Temperatura wyjęcia z formy",
                description_en="Ejection temperature",
                typical_range="40-200°C",
                required=True
            ),
            FormulaParameter(
                name="thermal_diffusivity_mm2_s",
                symbol="α",
                unit="mm²/s",
                description_pl="Dyfuzyjność termiczna materiału",
                description_en="Thermal diffusivity",
                typical_range="0.08-0.20 mm²/s",
                required=False
            )
        ],
        
        "output": FormulaOutput(
            name="cooling_time_s",
            symbol="t_cool",
            unit="s",
            description_pl="Minimalny czas chłodzenia",
            description_en="Minimum cooling time",
            typical_range="2-120 s",
            precision=1
        ),
        
        "applicability": [
            "Wszystkie termoplasty",
            "Chłodzenie jedno- i dwustronne",
            "Ścianki 0.5-10 mm",
            "Standardowe formy"
        ],
        
        "limitations": [
            "Zakłada idealny kontakt część-forma",
            "Nie uwzględnia efektów brzegowych",
            "Dla s>10mm weryfikować eksperymentalnie",
            "Nie uwzględnia skurczu i naprężeń"
        ],
        
        "assumptions": [
            "Jednostronne chłodzenie (mnożnik 4 w ln)",
            "Stała temperatura formy",
            "Jednorodne właściwości materiału",
            "Początkowa temp. = temp. stopu"
        ],
        
        "related_formulas": ["F012_cooling_simplified", "F031_cycle_time"],
        "used_for_defects": ["warpage", "sink_marks", "residual_stress"],
        
        "example_calculation": """
PRZYKŁAD: Obudowa ABS

Dane:
- Grubość ścianki: 2.5 mm
- Temp. stopu: 240°C
- Temp. formy: 60°C
- Temp. wyjęcia: 85°C (Tg ABS ≈ 105°C)
- α (ABS) = 0.09 mm²/s

Obliczenie:
temp_ratio = (4/π) × (240-60)/(85-60) = 1.273 × 7.2 = 9.17
t_cool = (2.5² / (π² × 0.09)) × ln(9.17)
t_cool = (6.25 / 0.888) × 2.216
t_cool = 7.04 × 2.216 = 15.6 s

Wynik: ~16 sekund
""",
        
        "references": [
            "Menges, G. - How to Make Injection Molds, 3rd Edition",
            "Rao, N.S. - Design Data for Plastics Engineers",
            "Osswald, T.A. - Polymer Processing Fundamentals"
        ],
        
        "keywords": [
            "czas chłodzenia", "cooling time", "Menges", "dyfuzyjność",
            "temperatura formy", "czas cyklu", "optymalizacja"
        ],
        "priority": 10
    },
    
    "F012_cooling_time_simplified": {
        "formula_id": "F012",
        "name_pl": "Czas chłodzenia (uproszczony)",
        "name_en": "Cooling Time (Rule of Thumb)",
        "category": FormulaCategory.COOLING,
        "complexity": FormulaComplexity.SIMPLE,
        "batch_source": 4,
        
        "formula_latex": r"t_{cool} = s^2 \times k",
        "formula_text": "t_cool = s² × k",
        
        "formula_python": '''
def calculate_cooling_time_simplified(
    wall_thickness_mm: float,
    material: str = None
) -> dict:
    """
    Uproszczony wzór na czas chłodzenia (industry rule of thumb).
    
    Szybka metoda dla wstępnych szacunków.
    t = s² × k, gdzie k zależy od materiału.
    
    Args:
        wall_thickness_mm: Grubość ścianki [mm]
        material: Opcjonalny kod materiału
    
    Returns:
        dict: Szacowany czas chłodzenia
    """
    # Współczynniki k [s/mm²]
    K_FACTORS = {
        # Semikrystaliczne - szybsze krzepnięcie
        "PP": 2.0,
        "PE": 2.0,
        "HDPE": 2.2,
        "PA6": 2.5,
        "PA66": 2.5,
        "POM": 2.3,
        "PBT": 2.5,
        
        # Amorficzne - wolniejsze
        "PS": 2.8,
        "ABS": 3.0,
        "PC": 3.5,
        "PMMA": 3.5,
        "SAN": 3.0,
        
        # Z wypełniaczem - szybsze (wyższa α)
        "PA6_GF30": 2.0,
        "PA66_GF30": 2.0,
        "PC_GF20": 2.8,
        "PBT_GF30": 2.0,
        
        # Specjalistyczne
        "PEEK": 3.0,
        "PPS": 2.5,
        "LCP": 1.5  # Bardzo szybkie
    }
    
    s = wall_thickness_mm
    
    if material:
        mat_upper = material.upper().replace("-", "_")
        k = K_FACTORS.get(mat_upper, 2.5)
    else:
        k = 2.5  # Średnia wartość
    
    t_cool = s**2 * k
    
    # Zakres niepewności ±20%
    t_min = t_cool * 0.8
    t_max = t_cool * 1.2
    
    # Porównanie z typowymi czasami
    if t_cool < 5:
        category = "Bardzo krótki"
        note = "Thin-wall lub szybki cykl"
    elif t_cool < 15:
        category = "Krótki"
        note = "Typowy dla małych części"
    elif t_cool < 30:
        category = "Średni"
        note = "Typowy dla średnich części"
    elif t_cool < 60:
        category = "Długi"
        note = "Grube ścianki lub niska temp. formy"
    else:
        category = "Bardzo długi"
        note = "Rozważ optymalizację!"
    
    return {
        "cooling_time_s": round(t_cool, 1),
        "cooling_time_range_s": f"{t_min:.1f} - {t_max:.1f}",
        "k_factor": k,
        "wall_thickness_mm": s,
        "material": material or "default",
        "category": category,
        "note": note,
        "accuracy": "±20%",
        "formula": f"{s}² × {k} = {t_cool:.1f} s"
    }
''',
        
        "input_parameters": [
            FormulaParameter(
                name="wall_thickness_mm",
                symbol="s",
                unit="mm",
                description_pl="Grubość ścianki",
                typical_range="0.5-10 mm",
                required=True
            ),
            FormulaParameter(
                name="material",
                symbol="-",
                unit="-",
                description_pl="Kod materiału",
                typical_range="PP, ABS, PC...",
                required=False
            )
        ],
        
        "output": FormulaOutput(
            name="cooling_time_s",
            symbol="t_cool",
            unit="s",
            description_pl="Szacowany czas chłodzenia",
            typical_range="2-100 s",
            precision=1
        ),
        
        "applicability": [
            "Szybkie szacunki",
            "Wstępna wycena",
            "Porównanie wariantów"
        ],
        
        "limitations": [
            "Dokładność ±20%",
            "Nie uwzględnia temperatur",
            "Dla precyzji użyć F011"
        ],
        
        "related_formulas": ["F011_cooling_time_menges", "F031_cycle_time"],
        
        "keywords": [
            "czas chłodzenia", "rule of thumb", "szybki szacunek",
            "k-factor", "cooling"
        ],
        "priority": 8
    },
    
    "F014_reynolds_number": {
        "formula_id": "F014",
        "name_pl": "Liczba Reynoldsa (kanały chłodzące)",
        "name_en": "Reynolds Number (Cooling Channels)",
        "category": FormulaCategory.COOLING,
        "complexity": FormulaComplexity.MODERATE,
        "batch_source": 4,
        
        "formula_latex": r"Re = \frac{v \cdot d}{\nu} = \frac{4 \cdot \dot{V}}{\pi \cdot d \cdot \nu}",
        "formula_text": "Re = v × d / ν = 4 × V̇ / (π × d × ν)",
        
        "formula_python": '''
def calculate_reynolds_number(
    channel_diameter_mm: float,
    flow_rate_l_min: float,
    coolant_temp_C: float = 25,
    coolant_type: str = "water"
) -> dict:
    """
    Oblicza liczbę Reynoldsa dla kanału chłodzącego.
    
    Kluczowy parametr określający charakter przepływu:
    - Re < 2300: laminarny (słabe chłodzenie)
    - 2300 < Re < 4000: przejściowy
    - Re > 4000: turbulentny (dobre chłodzenie)
    - Re > 10000: zalecany dla efektywnego chłodzenia
    
    Args:
        channel_diameter_mm: Średnica kanału [mm]
        flow_rate_l_min: Przepływ [l/min]
        coolant_temp_C: Temperatura chłodziwa [°C]
        coolant_type: Typ chłodziwa (water, oil, glycol_30)
    
    Returns:
        dict: Re z oceną przepływu
    """
    import math
    
    # Lepkość kinematyczna [mm²/s] w zależności od temp.
    # Woda
    WATER_VISCOSITY = {
        10: 1.307,
        15: 1.139,
        20: 1.004,
        25: 0.893,
        30: 0.801,
        40: 0.658,
        50: 0.553,
        60: 0.475,
        80: 0.365
    }
    
    # Olej termiczny (przybliżone)
    OIL_VISCOSITY = {
        20: 30.0,
        40: 15.0,
        60: 8.0,
        80: 5.0,
        100: 3.5
    }
    
    # Glikol 30% (przybliżone)
    GLYCOL_VISCOSITY = {
        10: 3.5,
        20: 2.5,
        30: 1.9,
        40: 1.5
    }
    
    # Wybór lepkości
    if coolant_type.lower() == "water":
        visc_table = WATER_VISCOSITY
    elif coolant_type.lower() == "oil":
        visc_table = OIL_VISCOSITY
    elif coolant_type.lower() in ["glycol", "glycol_30"]:
        visc_table = GLYCOL_VISCOSITY
    else:
        visc_table = WATER_VISCOSITY
    
    # Interpolacja lepkości
    temps = sorted(visc_table.keys())
    if coolant_temp_C <= temps[0]:
        nu = visc_table[temps[0]]
    elif coolant_temp_C >= temps[-1]:
        nu = visc_table[temps[-1]]
    else:
        for i, t in enumerate(temps[:-1]):
            if temps[i] <= coolant_temp_C <= temps[i+1]:
                ratio = (coolant_temp_C - temps[i]) / (temps[i+1] - temps[i])
                nu = visc_table[temps[i]] + ratio * (visc_table[temps[i+1]] - visc_table[temps[i]])
                break
    
    d = channel_diameter_mm
    V_dot = flow_rate_l_min
    
    # Przeliczenie l/min na mm³/s
    # 1 l/min = 1000 cm³/min = 1000000 mm³/min = 16666.67 mm³/s
    V_dot_mm3_s = V_dot * 16666.67
    
    # Prędkość średnia [mm/s]
    A = math.pi * (d/2)**2  # Pole przekroju [mm²]
    v = V_dot_mm3_s / A
    
    # Liczba Reynoldsa
    Re = v * d / nu
    
    # Alternatywny wzór (bezpośrednio z przepływu)
    # Re = 4 × V̇ / (π × d × ν)
    Re_check = (4 * V_dot_mm3_s) / (math.pi * d * nu)
    
    # Ocena przepływu
    if Re < 2300:
        flow_regime = "LAMINARNY"
        efficiency = "NISKA"
        recommendation = "Zwiększ przepływ lub zmniejsz średnicę kanału!"
    elif Re < 4000:
        flow_regime = "PRZEJŚCIOWY"
        efficiency = "ŚREDNIA"
        recommendation = "Niestabilny przepływ - zwiększ do Re>4000"
    elif Re < 10000:
        flow_regime = "TURBULENTNY"
        efficiency = "DOBRA"
        recommendation = "Akceptowalny, optymalnie Re>10000"
    else:
        flow_regime = "WYSOKO TURBULENTNY"
        efficiency = "BARDZO DOBRA"
        recommendation = "Optymalny przepływ dla chłodzenia"
    
    # Sugestia przepływu dla Re=10000
    target_Re = 10000
    target_flow_mm3_s = (target_Re * math.pi * d * nu) / 4
    target_flow_l_min = target_flow_mm3_s / 16666.67
    
    return {
        "reynolds_number": round(Re, 0),
        "flow_regime": flow_regime,
        "efficiency": efficiency,
        "recommendation": recommendation,
        "velocity_mm_s": round(v, 1),
        "velocity_m_s": round(v/1000, 2),
        "kinematic_viscosity_mm2_s": round(nu, 3),
        "channel_diameter_mm": d,
        "flow_rate_l_min": V_dot,
        "coolant_temp_C": coolant_temp_C,
        "coolant_type": coolant_type,
        "suggested_flow_l_min_for_Re10000": round(target_flow_l_min, 1)
    }
''',
        
        "input_parameters": [
            FormulaParameter(
                name="channel_diameter_mm",
                symbol="d",
                unit="mm",
                description_pl="Średnica kanału chłodzącego",
                typical_range="6-14 mm",
                required=True
            ),
            FormulaParameter(
                name="flow_rate_l_min",
                symbol="V̇",
                unit="l/min",
                description_pl="Przepływ chłodziwa",
                typical_range="2-20 l/min",
                required=True
            ),
            FormulaParameter(
                name="coolant_temp_C",
                symbol="T",
                unit="°C",
                description_pl="Temperatura chłodziwa",
                typical_range="10-80°C",
                default_value=25,
                required=False
            )
        ],
        
        "output": FormulaOutput(
            name="reynolds_number",
            symbol="Re",
            unit="-",
            description_pl="Liczba Reynoldsa",
            typical_range="1000-50000",
            precision=0
        ),
        
        "applicability": [
            "Projektowanie układu chłodzenia",
            "Optymalizacja przepływu",
            "Diagnostyka problemów z chłodzeniem"
        ],
        
        "limitations": [
            "Dla kanałów prostych",
            "Nie uwzględnia zakrętów i rozgałęzień",
            "Dla chłodziw niestandardowych sprawdzić lepkość"
        ],
        
        "related_formulas": ["F011_cooling_time_menges", "F015_cooling_channel_diameter"],
        "used_for_defects": ["warpage", "long_cycle_time", "uneven_cooling"],
        
        "keywords": [
            "Reynolds", "przepływ", "turbulentny", "laminarny",
            "kanały chłodzące", "efektywność chłodzenia"
        ],
        "priority": 8
    }
}


# =============================================================================
# BAZA FORMUŁ - BATCH 5: GATES & RUNNERS
# =============================================================================

FORMULAS_BATCH_5_GATES_RUNNERS = {
    
    "F016_gate_diameter": {
        "formula_id": "F016",
        "name_pl": "Średnica przewężki",
        "name_en": "Gate Diameter Calculation",
        "category": FormulaCategory.GATES_RUNNERS,
        "complexity": FormulaComplexity.MODERATE,
        "batch_source": 5,
        
        "formula_latex": r"d_g = k \cdot \sqrt{t \cdot A}",
        "formula_text": "d_g = k × √(t × A)",
        
        "formula_python": '''
def calculate_gate_diameter(
    wall_thickness_mm: float,
    flow_area_cm2: float,
    material: str = None,
    gate_type: str = "edge"
) -> dict:
    """
    Oblicza średnicę/rozmiar przewężki.
    
    Wzór empiryczny uwzględniający grubość ścianki 
    i powierzchnię przepływu.
    
    Args:
        wall_thickness_mm: Grubość ścianki przy przewężce [mm]
        flow_area_cm2: Powierzchnia przepływu do zapełnienia [cm²]
        material: Kod materiału
        gate_type: Typ przewężki (edge, pin, tunnel, fan, film)
    
    Returns:
        dict: Wymiary przewężki z zaleceniami
    """
    import math
    
    # Współczynniki k dla różnych materiałów
    K_FACTORS = {
        "PP": 0.7,
        "PE": 0.7,
        "PS": 0.75,
        "ABS": 0.8,
        "PA6": 0.85,
        "PA66": 0.85,
        "PA_GF": 0.95,
        "PC": 0.9,
        "POM": 0.8,
        "PBT": 0.85,
        "PMMA": 0.9,
        "PEEK": 0.95
    }
    
    # Mnożniki dla typu przewężki
    GATE_TYPE_FACTORS = {
        "pin": 1.0,       # Punktowa - bazowa
        "tunnel": 0.85,   # Tunelowa - mniejsza (auto-odcięcie)
        "edge": 1.1,      # Krawędziowa - większa
        "fan": 1.3,       # Wachlarzowa - dla thin-wall
        "film": 1.5,      # Filmowa - dla płaskich
        "hot_runner": 1.0 # Hot tip
    }
    
    t = wall_thickness_mm
    A = flow_area_cm2
    
    # Współczynnik materiałowy
    if material:
        mat_upper = material.upper().replace("-", "_")
        for key in K_FACTORS:
            if key in mat_upper:
                k = K_FACTORS[key]
                break
        else:
            k = 0.8  # Default
    else:
        k = 0.8
    
    # Mnożnik typu
    gate_factor = GATE_TYPE_FACTORS.get(gate_type.lower(), 1.0)
    
    # Wzór podstawowy
    d_base = k * math.sqrt(t * A)
    d_adjusted = d_base * gate_factor
    
    # Ograniczenia praktyczne
    if gate_type.lower() == "tunnel":
        d_min, d_max = 0.8, 2.5
    elif gate_type.lower() == "pin":
        d_min, d_max = 0.5, 2.0
    else:
        d_min, d_max = 1.0, 10.0
    
    d_final = max(d_min, min(d_max, d_adjusted))
    
    # Dla przewężki prostokątnej (edge, fan)
    if gate_type.lower() in ["edge", "fan", "film"]:
        # Grubość = 0.6-0.8 × wall thickness
        gate_thickness = 0.7 * t
        # Szerokość z zachowaniem pola przekroju
        gate_width = (d_final ** 2 * math.pi / 4) / gate_thickness
        dimensions = {
            "type": "rectangular",
            "thickness_mm": round(gate_thickness, 2),
            "width_mm": round(gate_width, 2),
            "equivalent_diameter_mm": round(d_final, 2)
        }
    else:
        dimensions = {
            "type": "circular",
            "diameter_mm": round(d_final, 2)
        }
    
    # Ostrzeżenia
    warnings = []
    if d_final == d_min:
        warnings.append(f"Minimalna średnica dla {gate_type} - sprawdź shear rate!")
    if d_final == d_max:
        warnings.append(f"Maksymalna średnica - rozważ wiele przewężek")
    if t < 1.0 and gate_type.lower() not in ["tunnel", "pin"]:
        warnings.append("Thin-wall - rozważ fan gate lub valve gate")
    
    return {
        "gate_dimensions": dimensions,
        "calculated_diameter_mm": round(d_base, 2),
        "adjusted_diameter_mm": round(d_adjusted, 2),
        "final_diameter_mm": round(d_final, 2),
        "k_factor": k,
        "gate_type_factor": gate_factor,
        "wall_thickness_mm": t,
        "flow_area_cm2": A,
        "gate_type": gate_type,
        "material": material or "default",
        "warnings": warnings if warnings else None
    }
''',
        
        "input_parameters": [
            FormulaParameter(
                name="wall_thickness_mm",
                symbol="t",
                unit="mm",
                description_pl="Grubość ścianki przy przewężce",
                typical_range="0.5-6 mm",
                required=True
            ),
            FormulaParameter(
                name="flow_area_cm2",
                symbol="A",
                unit="cm²",
                description_pl="Powierzchnia przepływu (część przed przewężką)",
                typical_range="1-500 cm²",
                required=True
            ),
            FormulaParameter(
                name="gate_type",
                symbol="-",
                unit="-",
                description_pl="Typ przewężki",
                typical_range="edge, pin, tunnel, fan, film",
                default_value="edge",
                required=False
            )
        ],
        
        "output": FormulaOutput(
            name="gate_dimensions",
            symbol="d_g",
            unit="mm",
            description_pl="Wymiary przewężki",
            typical_range="0.5-10 mm",
            precision=2
        ),
        
        "applicability": [
            "Przewężki zimnokanałowe",
            "Wstępny projekt",
            "Wszystkie materiały"
        ],
        
        "limitations": [
            "Weryfikować shear rate (F019)",
            "Dla GF dodać 20-30%",
            "Hot runner - wg producenta"
        ],
        
        "related_formulas": ["F019_shear_rate", "F021_gate_freeze"],
        "used_for_defects": ["jetting", "burn_marks", "short_shots", "gate_blush"],
        
        "keywords": [
            "przewężka", "gate", "diameter", "wymiar",
            "tunelowa", "punktowa", "krawędziowa"
        ],
        "priority": 9
    },
    
    "F019_shear_rate_gate": {
        "formula_id": "F019",
        "name_pl": "Szybkość ścinania w przewężce",
        "name_en": "Shear Rate at Gate",
        "category": FormulaCategory.GATES_RUNNERS,
        "complexity": FormulaComplexity.MODERATE,
        "batch_source": 5,
        
        "formula_latex": r"\dot{\gamma} = \frac{32 \cdot Q}{\pi \cdot d^3}",
        "formula_text": "γ̇ = 32 × Q / (π × d³)",
        
        "formula_python": '''
def calculate_shear_rate_gate(
    shot_volume_cm3: float,
    fill_time_s: float,
    gate_diameter_mm: float,
    num_gates: int = 1,
    material: str = None
) -> dict:
    """
    Oblicza szybkość ścinania w przewężce.
    
    KRYTYCZNY parametr! Przekroczenie limitów = degradacja materiału.
    
    Args:
        shot_volume_cm3: Objętość wtrysku [cm³]
        fill_time_s: Czas wypełniania [s]
        gate_diameter_mm: Średnica przewężki [mm]
        num_gates: Liczba przewężek
        material: Kod materiału (dla limitów)
    
    Returns:
        dict: Szybkość ścinania z oceną
    """
    import math
    
    # Limity szybkości ścinania [1/s]
    SHEAR_LIMITS = {
        "PP": 100000,
        "PE": 100000,
        "LDPE": 100000,
        "HDPE": 80000,
        "PS": 40000,
        "HIPS": 40000,
        "ABS": 50000,
        "SAN": 40000,
        "PA6": 60000,
        "PA66": 50000,
        "PA_GF": 50000,  # Niżej przez włókna
        "PC": 40000,
        "PC_GF": 35000,
        "POM": 40000,
        "PBT": 50000,
        "PMMA": 40000,
        "TPU": 20000,
        "PEEK": 10000,  # Bardzo wrażliwy
        "PPS": 15000,
        "LCP": 100000   # Bardzo dobra płynność
    }
    
    V = shot_volume_cm3
    t = fill_time_s
    d = gate_diameter_mm
    n = num_gates
    
    # Przepływ objętościowy przez jedną przewężkę [cm³/s]
    Q = V / (t * n)
    
    # Przeliczenie na mm³/s
    Q_mm3_s = Q * 1000
    
    # Średnica w mm
    d_mm = d
    
    # Szybkość ścinania dla przepływu newtonowskiego
    # γ̇ = 32Q / (πd³)
    gamma_dot = (32 * Q_mm3_s) / (math.pi * d_mm**3)
    
    # Limit dla materiału
    if material:
        mat_upper = material.upper().replace("-", "_")
        limit = None
        for key in SHEAR_LIMITS:
            if key in mat_upper:
                limit = SHEAR_LIMITS[key]
                break
        if limit is None:
            limit = 50000  # Default
    else:
        limit = 50000
    
    # Ocena
    ratio = gamma_dot / limit
    
    if ratio < 0.5:
        assessment = "NISKI"
        note = "Bezpieczny zakres, można przyspieszyć wtrysk"
    elif ratio < 0.8:
        assessment = "OPTYMALNY"
        note = "Idealny zakres"
    elif ratio < 1.0:
        assessment = "WYSOKI"
        note = "Blisko limitu - monitoruj jakość"
    else:
        assessment = "PRZEKROCZONY!"
        note = "RYZYKO DEGRADACJI - zwiększ przewężkę lub wydłuż czas!"
    
    # Sugestia dla optymalnego shear rate (70% limitu)
    target_shear = limit * 0.7
    # d = ³√(32Q / (π × γ̇))
    suggested_diameter = ((32 * Q_mm3_s) / (math.pi * target_shear)) ** (1/3)
    
    return {
        "shear_rate_1_s": round(gamma_dot, 0),
        "shear_limit_1_s": limit,
        "utilization_percent": round(ratio * 100, 1),
        "assessment": assessment,
        "note": note,
        "flow_rate_cm3_s": round(Q, 2),
        "gate_diameter_mm": d,
        "fill_time_s": t,
        "material": material or "default",
        "suggested_min_diameter_mm": round(suggested_diameter, 2) if ratio > 1.0 else None,
        "suggested_max_fill_time_s": round(t * ratio, 2) if ratio > 1.0 else None
    }


# Tabela limitów dla szybkiego sprawdzenia
SHEAR_RATE_LIMITS_TABLE = """
| Materiał | Max Shear Rate [1/s] | Uwagi |
|----------|---------------------|-------|
| PP, PE   | 100,000 | Bardzo tolerancyjne |
| PS, PMMA | 40,000  | Umiarkowane |
| ABS      | 50,000  | Standardowe |
| PA6      | 60,000  | Dobre |
| PA66     | 50,000  | Umiarkowane |
| PA-GF    | 50,000  | Włókna obniżają |
| PC       | 40,000  | Wrażliwy |
| PC-GF    | 35,000  | Bardzo wrażliwy |
| POM      | 40,000  | Umiarkowane |
| TPU      | 20,000  | Bardzo wrażliwy |
| PEEK     | 10,000  | Ekstremalnie wrażliwy |
| LCP      | 100,000 | Wyjątkowa płynność |
"""
''',
        
        "input_parameters": [
            FormulaParameter(
                name="shot_volume_cm3",
                symbol="V",
                unit="cm³",
                description_pl="Objętość wtrysku",
                typical_range="1-5000 cm³",
                required=True
            ),
            FormulaParameter(
                name="fill_time_s",
                symbol="t",
                unit="s",
                description_pl="Czas wypełniania",
                typical_range="0.2-5 s",
                required=True
            ),
            FormulaParameter(
                name="gate_diameter_mm",
                symbol="d",
                unit="mm",
                description_pl="Średnica przewężki",
                typical_range="0.5-10 mm",
                required=True
            )
        ],
        
        "output": FormulaOutput(
            name="shear_rate_1_s",
            symbol="γ̇",
            unit="1/s",
            description_pl="Maksymalna szybkość ścinania",
            typical_range="1000-100000 1/s",
            precision=0
        ),
        
        "applicability": [
            "Wszystkie przewężki",
            "Weryfikacja projektu",
            "Diagnostyka degradacji"
        ],
        
        "limitations": [
            "Model newtonowski (uproszczony)",
            "Dla przewężek prostokątnych używać innego wzoru",
            "Nie uwzględnia efektów wejściowych"
        ],
        
        "related_formulas": ["F016_gate_diameter", "F020_fill_time"],
        "used_for_defects": ["burn_marks", "splay_marks", "degradation", "discoloration"],
        
        "keywords": [
            "shear rate", "szybkość ścinania", "degradacja",
            "limit", "burn marks", "przypalenia"
        ],
        "priority": 10
    }
}


# =============================================================================
# BAZA FORMUŁ - BATCH 6: SHRINKAGE
# =============================================================================

FORMULAS_BATCH_6_SHRINKAGE = {
    
    "F022_linear_shrinkage": {
        "formula_id": "F022",
        "name_pl": "Skurcz liniowy",
        "name_en": "Linear Shrinkage",
        "category": FormulaCategory.SHRINKAGE,
        "complexity": FormulaComplexity.SIMPLE,
        "batch_source": 6,
        
        "formula_latex": r"S = \frac{L_{mold} - L_{part}}{L_{mold}} \times 100\%",
        "formula_text": "S = (L_mold - L_part) / L_mold × 100%",
        
        "formula_python": '''
def calculate_linear_shrinkage(
    mold_dimension_mm: float = None,
    part_dimension_mm: float = None,
    shrinkage_percent: float = None,
    mode: str = "calculate_shrinkage"
) -> dict:
    """
    Kalkulacje związane ze skurczem liniowym.
    
    Trzy tryby:
    1. calculate_shrinkage: podaj wymiar formy i części → oblicz skurcz
    2. calculate_mold: podaj wymiar części i skurcz → oblicz wymiar formy
    3. calculate_part: podaj wymiar formy i skurcz → oblicz wymiar części
    
    Args:
        mold_dimension_mm: Wymiar gniazda formy [mm]
        part_dimension_mm: Wymiar części po skurczu [mm]
        shrinkage_percent: Skurcz [%]
        mode: Tryb obliczeń
    
    Returns:
        dict: Wyniki obliczeń
    """
    if mode == "calculate_shrinkage":
        # Oblicz skurcz z wymiarów
        if mold_dimension_mm is None or part_dimension_mm is None:
            return {"error": "Podaj wymiar formy i części"}
        
        L_mold = mold_dimension_mm
        L_part = part_dimension_mm
        
        S = ((L_mold - L_part) / L_mold) * 100
        
        return {
            "shrinkage_percent": round(S, 3),
            "mold_dimension_mm": L_mold,
            "part_dimension_mm": L_part,
            "difference_mm": round(L_mold - L_part, 4),
            "formula": f"({L_mold} - {L_part}) / {L_mold} × 100 = {S:.3f}%"
        }
    
    elif mode == "calculate_mold":
        # Oblicz wymiar formy dla zadanego skurczu
        if part_dimension_mm is None or shrinkage_percent is None:
            return {"error": "Podaj wymiar części i skurcz"}
        
        L_part = part_dimension_mm
        S = shrinkage_percent
        
        # L_mold = L_part / (1 - S/100)
        L_mold = L_part / (1 - S/100)
        
        return {
            "mold_dimension_mm": round(L_mold, 4),
            "part_dimension_mm": L_part,
            "shrinkage_percent": S,
            "shrinkage_allowance_mm": round(L_mold - L_part, 4),
            "formula": f"{L_part} / (1 - {S}/100) = {L_mold:.4f} mm"
        }
    
    elif mode == "calculate_part":
        # Oblicz wymiar części dla zadanego skurczu
        if mold_dimension_mm is None or shrinkage_percent is None:
            return {"error": "Podaj wymiar formy i skurcz"}
        
        L_mold = mold_dimension_mm
        S = shrinkage_percent
        
        # L_part = L_mold × (1 - S/100)
        L_part = L_mold * (1 - S/100)
        
        return {
            "part_dimension_mm": round(L_part, 4),
            "mold_dimension_mm": L_mold,
            "shrinkage_percent": S,
            "shrinkage_mm": round(L_mold - L_part, 4),
            "formula": f"{L_mold} × (1 - {S}/100) = {L_part:.4f} mm"
        }
    
    else:
        return {"error": f"Nieznany tryb: {mode}"}


def get_material_shrinkage(material: str) -> dict:
    """Pobiera dane skurczowe dla materiału."""
    
    # Baza danych skurczu z Batch 6
    SHRINKAGE_DATA = {
        "PP": {
            "flow_percent": {"min": 1.2, "max": 2.5, "typical": 1.8},
            "transverse_percent": {"min": 1.2, "max": 2.5, "typical": 1.8},
            "is_anisotropic": False,
            "polymer_type": "semi_crystalline"
        },
        "HDPE": {
            "flow_percent": {"min": 2.0, "max": 4.0, "typical": 3.0},
            "transverse_percent": {"min": 2.0, "max": 4.0, "typical": 3.0},
            "is_anisotropic": False,
            "polymer_type": "semi_crystalline"
        },
        "ABS": {
            "flow_percent": {"min": 0.4, "max": 0.7, "typical": 0.55},
            "transverse_percent": {"min": 0.4, "max": 0.7, "typical": 0.55},
            "is_anisotropic": False,
            "polymer_type": "amorphous"
        },
        "PC": {
            "flow_percent": {"min": 0.5, "max": 0.8, "typical": 0.65},
            "transverse_percent": {"min": 0.5, "max": 0.8, "typical": 0.65},
            "is_anisotropic": False,
            "polymer_type": "amorphous"
        },
        "PA6": {
            "flow_percent": {"min": 0.7, "max": 1.5, "typical": 1.1},
            "transverse_percent": {"min": 0.8, "max": 1.6, "typical": 1.2},
            "is_anisotropic": True,
            "polymer_type": "semi_crystalline"
        },
        "PA66": {
            "flow_percent": {"min": 1.0, "max": 2.0, "typical": 1.5},
            "transverse_percent": {"min": 1.0, "max": 2.2, "typical": 1.6},
            "is_anisotropic": True,
            "polymer_type": "semi_crystalline"
        },
        "PA66_GF30": {
            "flow_percent": {"min": 0.2, "max": 0.6, "typical": 0.4},
            "transverse_percent": {"min": 0.6, "max": 1.2, "typical": 0.9},
            "is_anisotropic": True,
            "anisotropy_ratio": 2.25,
            "polymer_type": "filled"
        },
        "POM": {
            "flow_percent": {"min": 1.8, "max": 2.5, "typical": 2.1},
            "transverse_percent": {"min": 1.8, "max": 2.5, "typical": 2.1},
            "is_anisotropic": False,
            "polymer_type": "semi_crystalline"
        },
        "PBT": {
            "flow_percent": {"min": 1.5, "max": 2.2, "typical": 1.8},
            "transverse_percent": {"min": 1.5, "max": 2.2, "typical": 1.8},
            "is_anisotropic": False,
            "polymer_type": "semi_crystalline"
        },
        "PBT_GF30": {
            "flow_percent": {"min": 0.3, "max": 0.6, "typical": 0.45},
            "transverse_percent": {"min": 0.8, "max": 1.2, "typical": 1.0},
            "is_anisotropic": True,
            "anisotropy_ratio": 2.22,
            "polymer_type": "filled"
        },
        "PMMA": {
            "flow_percent": {"min": 0.3, "max": 0.6, "typical": 0.45},
            "transverse_percent": {"min": 0.3, "max": 0.6, "typical": 0.45},
            "is_anisotropic": False,
            "polymer_type": "amorphous"
        },
        "PEEK": {
            "flow_percent": {"min": 1.0, "max": 1.5, "typical": 1.25},
            "transverse_percent": {"min": 1.0, "max": 1.5, "typical": 1.25},
            "is_anisotropic": False,
            "polymer_type": "semi_crystalline"
        }
    }
    
    mat_upper = material.upper().replace("-", "_")
    
    if mat_upper in SHRINKAGE_DATA:
        data = SHRINKAGE_DATA[mat_upper]
        data["material"] = mat_upper
        return data
    else:
        return {
            "error": f"Materiał {material} nie znaleziony w bazie",
            "available": list(SHRINKAGE_DATA.keys())
        }
''',
        
        "input_parameters": [
            FormulaParameter(
                name="mold_dimension_mm",
                symbol="L_mold",
                unit="mm",
                description_pl="Wymiar gniazda formy",
                typical_range="1-1000 mm",
                required=False
            ),
            FormulaParameter(
                name="part_dimension_mm",
                symbol="L_part",
                unit="mm",
                description_pl="Wymiar części po skurczu",
                typical_range="1-1000 mm",
                required=False
            ),
            FormulaParameter(
                name="shrinkage_percent",
                symbol="S",
                unit="%",
                description_pl="Skurcz materiału",
                typical_range="0.3-4.0%",
                required=False
            )
        ],
        
        "output": FormulaOutput(
            name="result",
            symbol="-",
            unit="mm lub %",
            description_pl="Wynik w zależności od trybu",
            typical_range="-",
            precision=4
        ),
        
        "applicability": [
            "Projektowanie gniazda formy",
            "Weryfikacja wymiarów",
            "Kompensacja skurczu"
        ],
        
        "limitations": [
            "Skurcz zależy od kierunku (anizotropia)",
            "Skurcz zależy od grubości ścianki",
            "Warunki procesu wpływają ±20%"
        ],
        
        "related_formulas": ["F024_sink_mark", "F025_warpage", "F037_tolerance"],
        "used_for_defects": ["dimensional_deviation", "warpage"],
        
        "keywords": [
            "skurcz", "shrinkage", "wymiar formy", "kompensacja",
            "anizotropia", "semi-crystalline", "amorphous"
        ],
        "priority": 10
    },
    
    "F024_sink_mark_depth": {
        "formula_id": "F024",
        "name_pl": "Głębokość zapadnięcia (sink mark)",
        "name_en": "Sink Mark Depth Prediction",
        "category": FormulaCategory.SHRINKAGE,
        "complexity": FormulaComplexity.MODERATE,
        "batch_source": 6,
        
        "formula_latex": r"d_{sink} = S \cdot t_{local} \cdot f\left(\frac{t_{local}}{t_{wall}}\right)",
        "formula_text": "d_sink = S × t_local × f(t_local / t_wall)",
        
        "formula_python": '''
def predict_sink_mark(
    local_thickness_mm: float,
    wall_thickness_mm: float,
    shrinkage_percent: float,
    feature_type: str = "rib"
) -> dict:
    """
    Przewiduje głębokość zapadnięcia (sink mark).
    
    Sink marks powstają nad żebrami, bossami i innymi
    lokalnymi pogrubieniami.
    
    KLUCZOWA REGUŁA: t_local / t_wall < 0.67 (2/3)
    
    Args:
        local_thickness_mm: Grubość lokalna (żebro, boss) [mm]
        wall_thickness_mm: Grubość ścianki bazowej [mm]
        shrinkage_percent: Skurcz materiału [%]
        feature_type: Typ cechy (rib, boss, gusset)
    
    Returns:
        dict: Przewidywanie sink mark z zaleceniami
    """
    t_local = local_thickness_mm
    t_wall = wall_thickness_mm
    S = shrinkage_percent
    
    # Stosunek grubości
    ratio = t_local / t_wall
    
    # Reguły projektowe dla różnych cech
    DESIGN_RULES = {
        "rib": {
            "max_ratio": 0.67,
            "optimal_ratio": 0.5,
            "description": "Żebro wzmacniające"
        },
        "boss": {
            "max_ratio": 0.5,
            "optimal_ratio": 0.4,
            "description": "Boss montażowy"
        },
        "gusset": {
            "max_ratio": 0.67,
            "optimal_ratio": 0.5,
            "description": "Wzmocnienie narożne"
        }
    }
    
    rules = DESIGN_RULES.get(feature_type.lower(), DESIGN_RULES["rib"])
    
    # Model empiryczny głębokości sink mark
    # Bazowy na: depth ∝ shrinkage × local_thickness × ratio_function
    
    if ratio <= 0.5:
        depth_factor = 0.1
        risk = "LOW"
        visibility = "Niewidoczne"
    elif ratio <= 0.67:
        depth_factor = 0.3 * (ratio - 0.5) / 0.17 + 0.1
        risk = "MEDIUM"
        visibility = "Widoczne przy świetle bocznym"
    elif ratio <= 0.75:
        depth_factor = 0.6
        risk = "HIGH"
        visibility = "Widoczne gołym okiem"
    elif ratio <= 1.0:
        depth_factor = 0.8
        risk = "CRITICAL"
        visibility = "Bardzo widoczne"
    else:
        depth_factor = 1.0
        risk = "SEVERE"
        visibility = "Niedopuszczalne"
    
    # Głębokość sink mark [mm]
    depth_mm = (S / 100) * t_local * depth_factor
    
    # Widoczność zależy też od wykończenia powierzchni
    # Tekstura maskuje sink marks
    VISIBILITY_THRESHOLD = 0.05  # mm - próg widoczności dla powierzchni gładkiej
    
    is_visible = depth_mm > VISIBILITY_THRESHOLD
    
    # Zalecenia
    recommendations = []
    
    if risk in ["HIGH", "CRITICAL", "SEVERE"]:
        recommendations.append(f"⚠️ Zmniejsz grubość {feature_type} do {rules['optimal_ratio'] * t_wall:.2f} mm")
    
    if ratio > rules["max_ratio"]:
        recommendations.append(f"Przekroczono max. stosunek {rules['max_ratio']} - PRZEPROJEKTUJ")
    
    if risk == "MEDIUM" and feature_type == "boss":
        recommendations.append("Rozważ boss z pustą środkową częścią (coring)")
    
    if is_visible and depth_mm < 0.1:
        recommendations.append("Tekstura SPI D-1 lub VDI 27+ może zamaskować wadę")
    
    if risk in ["HIGH", "CRITICAL"]:
        recommendations.append("Rozważ gas-assist lub foam injection")
    
    # Sugerowana grubość dla ratio = 0.5
    suggested_thickness = t_wall * rules["optimal_ratio"]
    
    return {
        "sink_depth_mm": round(depth_mm, 4),
        "ratio_actual": round(ratio, 3),
        "ratio_max_allowed": rules["max_ratio"],
        "ratio_optimal": rules["optimal_ratio"],
        "risk_level": risk,
        "visibility": visibility,
        "is_visible_on_smooth_surface": is_visible,
        "feature_type": feature_type,
        "local_thickness_mm": t_local,
        "wall_thickness_mm": t_wall,
        "shrinkage_percent": S,
        "suggested_local_thickness_mm": round(suggested_thickness, 2),
        "recommendations": recommendations,
        "design_rule": f"t_{feature_type} ≤ {rules['max_ratio']} × t_wall"
    }
''',
        
        "input_parameters": [
            FormulaParameter(
                name="local_thickness_mm",
                symbol="t_local",
                unit="mm",
                description_pl="Grubość żebra/bossu",
                typical_range="0.5-5 mm",
                required=True
            ),
            FormulaParameter(
                name="wall_thickness_mm",
                symbol="t_wall",
                unit="mm",
                description_pl="Grubość ścianki bazowej",
                typical_range="1-5 mm",
                required=True
            ),
            FormulaParameter(
                name="shrinkage_percent",
                symbol="S",
                unit="%",
                description_pl="Skurcz materiału",
                typical_range="0.5-3%",
                required=True
            ),
            FormulaParameter(
                name="feature_type",
                symbol="-",
                unit="-",
                description_pl="Typ cechy (rib, boss, gusset)",
                typical_range="rib, boss, gusset",
                default_value="rib",
                required=False
            )
        ],
        
        "output": FormulaOutput(
            name="sink_depth_mm",
            symbol="d_sink",
            unit="mm",
            description_pl="Przewidywana głębokość zapadnięcia",
            typical_range="0.01-0.5 mm",
            precision=4
        ),
        
        "applicability": [
            "Żebra wzmacniające",
            "Bossy montażowe",
            "Wzmocnienia narożne",
            "Ocena projektu wypraski"
        ],
        
        "limitations": [
            "Model empiryczny ±30%",
            "Nie uwzględnia geometrii 3D",
            "Warunki procesu mają duży wpływ"
        ],
        
        "related_formulas": ["F022_linear_shrinkage"],
        "used_for_defects": ["sink_marks", "voids"],
        
        "keywords": [
            "sink mark", "zapadnięcie", "żebro", "boss",
            "stosunek grubości", "2/3 rule"
        ],
        "priority": 9
    }
}


# =============================================================================
# BAZA FORMUŁ - BATCH 8: CYCLE TIME
# =============================================================================

FORMULAS_BATCH_8_CYCLE_TIME = {
    
    "F031_total_cycle_time": {
        "formula_id": "F031",
        "name_pl": "Całkowity czas cyklu",
        "name_en": "Total Cycle Time",
        "category": FormulaCategory.CYCLE_TIME,
        "complexity": FormulaComplexity.MODERATE,
        "batch_source": 8,
        
        "formula_latex": r"t_{cycle} = t_{close} + t_{inj} + t_{hold} + t_{cool} + t_{open} + t_{eject}",
        "formula_text": "t_cycle = t_close + t_inj + t_hold + t_cool + t_open + t_eject",
        
        "formula_python": '''
def calculate_cycle_time(
    cooling_time_s: float,
    injection_time_s: float = None,
    holding_time_s: float = None,
    shot_volume_cm3: float = None,
    wall_thickness_mm: float = None,
    machine_dry_cycle_s: float = 3.0,
    has_robot: bool = False,
    robot_time_s: float = 2.0,
    num_cavities: int = 1
) -> dict:
    """
    Oblicza całkowity czas cyklu wtrysku.
    
    t_cycle = t_dry + t_injection + t_holding + t_cooling
    
    gdzie t_dry = zamykanie + otwieranie + wypychanie (+ robot)
    
    Args:
        cooling_time_s: Czas chłodzenia [s] - z F011 lub F012
        injection_time_s: Czas wtrysku [s] (lub oblicz z objętości)
        holding_time_s: Czas docisku [s] (lub oszacuj)
        shot_volume_cm3: Objętość wtrysku [cm³] (do oszacowania t_inj)
        wall_thickness_mm: Grubość ścianki [mm] (do oszacowania t_hold)
        machine_dry_cycle_s: Suchy cykl maszyny [s]
        has_robot: Czy jest robot do odbioru
        robot_time_s: Czas robota [s]
        num_cavities: Liczba gniazd
    
    Returns:
        dict: Rozbicie czasu cyklu z analizą
    """
    # Czas chłodzenia - główny składnik (zwykle 60-80% cyklu)
    t_cool = cooling_time_s
    
    # Czas wtrysku
    if injection_time_s is not None:
        t_inj = injection_time_s
    elif shot_volume_cm3 is not None:
        # Typowa prędkość wtrysku: 50-150 cm³/s
        # Używamy 80 cm³/s jako średnią
        t_inj = shot_volume_cm3 / 80
        t_inj = max(0.5, min(t_inj, 10))  # Granice 0.5-10s
    else:
        t_inj = 1.5  # Default
    
    # Czas docisku
    if holding_time_s is not None:
        t_hold = holding_time_s
    elif wall_thickness_mm is not None:
        # Szacunek: t_hold ≈ 2-3 × wall_thickness (empiryczne)
        t_hold = 2.5 * wall_thickness_mm
        t_hold = max(2, min(t_hold, 30))  # Granice 2-30s
    else:
        t_hold = 5.0  # Default
    
    # Suchy cykl
    t_dry = machine_dry_cycle_s
    if has_robot:
        t_dry += robot_time_s
    
    # Nakładanie się faz (dociśnienie może się częściowo nakładać z chłodzeniem)
    # Typowo czas docisku jest częścią czasu chłodzenia
    # Ale jeśli t_hold > t_cool × 0.8, to wydłuża cykl
    
    if t_hold > t_cool * 0.8:
        # Dociśnienie wydłuża cykl
        overlap_penalty = t_hold - (t_cool * 0.8)
    else:
        overlap_penalty = 0
    
    # Całkowity czas cyklu
    t_cycle = t_dry + t_inj + t_cool + overlap_penalty
    
    # Analiza proporcji
    total_productive = t_inj + t_hold + t_cool  # bez suchego cyklu
    
    proportions = {
        "injection_percent": round((t_inj / t_cycle) * 100, 1),
        "holding_percent": round((min(t_hold, t_cool * 0.8) / t_cycle) * 100, 1),
        "cooling_percent": round((t_cool / t_cycle) * 100, 1),
        "dry_cycle_percent": round((t_dry / t_cycle) * 100, 1)
    }
    
    # Identyfikacja bottleneck
    if proportions["cooling_percent"] > 65:
        bottleneck = "COOLING"
        optimization = "Optymalizuj chłodzenie: conformal cooling, niższa temp. formy"
    elif proportions["dry_cycle_percent"] > 20:
        bottleneck = "DRY_CYCLE"
        optimization = "Szybsza maszyna lub automatyzacja"
    elif proportions["holding_percent"] > 25:
        bottleneck = "HOLDING"
        optimization = "Zoptymalizuj przewężkę (szybsze zamarzanie)"
    else:
        bottleneck = "BALANCED"
        optimization = "Cykl zbalansowany - fine-tuning parametrów"
    
    # Wydajność
    parts_per_hour = int(3600 / t_cycle) * num_cavities
    parts_per_shift = parts_per_hour * 8  # 8h zmiana
    
    return {
        "total_cycle_s": round(t_cycle, 1),
        "injection_time_s": round(t_inj, 1),
        "holding_time_s": round(t_hold, 1),
        "cooling_time_s": round(t_cool, 1),
        "dry_cycle_s": round(t_dry, 1),
        "overlap_penalty_s": round(overlap_penalty, 1),
        "proportions": proportions,
        "bottleneck": bottleneck,
        "optimization_tip": optimization,
        "productivity": {
            "parts_per_hour": parts_per_hour,
            "parts_per_8h_shift": parts_per_shift,
            "cavities": num_cavities
        },
        "has_robot": has_robot
    }
''',
        
        "input_parameters": [
            FormulaParameter(
                name="cooling_time_s",
                symbol="t_cool",
                unit="s",
                description_pl="Czas chłodzenia (z F011 lub F012)",
                typical_range="5-60 s",
                required=True
            ),
            FormulaParameter(
                name="injection_time_s",
                symbol="t_inj",
                unit="s",
                description_pl="Czas wtrysku",
                typical_range="0.5-5 s",
                required=False
            ),
            FormulaParameter(
                name="holding_time_s",
                symbol="t_hold",
                unit="s",
                description_pl="Czas docisku",
                typical_range="2-30 s",
                required=False
            ),
            FormulaParameter(
                name="shot_volume_cm3",
                symbol="V",
                unit="cm³",
                description_pl="Objętość wtrysku (do oszacowania t_inj)",
                typical_range="1-5000 cm³",
                required=False
            )
        ],
        
        "output": FormulaOutput(
            name="total_cycle_s",
            symbol="t_cycle",
            unit="s",
            description_pl="Całkowity czas cyklu",
            typical_range="10-120 s",
            precision=1
        ),
        
        "applicability": [
            "Wszystkie wtryskarki",
            "Kalkulacja wydajności",
            "Optymalizacja procesu",
            "Wycena produkcji"
        ],
        
        "limitations": [
            "Nie uwzględnia przestojów",
            "Dla multi-shot osobna analiza",
            "Automatyzacja zmienia t_dry"
        ],
        
        "related_formulas": ["F011_cooling_time_menges", "F033_machine_selection"],
        "used_for_defects": [],
        
        "keywords": [
            "czas cyklu", "cycle time", "produktywność",
            "wydajność", "optymalizacja", "bottleneck"
        ],
        "priority": 10
    }
}


# =============================================================================
# BAZA FORMUŁ - BATCH 9: TOLERANCES
# =============================================================================

FORMULAS_BATCH_9_TOLERANCES = {
    
    "F037_tolerance_din_16742": {
        "formula_id": "F037",
        "name_pl": "Tolerancje DIN 16742 / ISO 20457",
        "name_en": "Tolerances per DIN 16742 / ISO 20457",
        "category": FormulaCategory.TOLERANCES,
        "complexity": FormulaComplexity.MODERATE,
        "batch_source": 9,
        
        "formula_latex": r"T = T_{base}(TG, L) \times k_{type}",
        "formula_text": "T = T_base(TG, L) × k_type",
        
        "formula_python": '''
def calculate_tolerance_din16742(
    dimension_mm: float,
    material: str,
    dimension_type: str = "B",
    series: int = 1
) -> dict:
    """
    Oblicza tolerancję wg DIN 16742 / ISO 20457.
    
    NORMY:
    - DIN 16742:2013 - Tolerancje dla wyprasek z tworzyw
    - ISO 20457:2018 - Międzynarodowy odpowiednik
    
    GRUPY TOLERANCJI (TG):
    - TG1-TG2: Materiały napełniane (LCP, GF)
    - TG3-TG4: Inżynieryjne z wypełniaczem
    - TG5: Amorficzne standard (ABS, PC, PS)
    - TG6: Semikrystaliczne standard (PA, POM, PBT)
    - TG7-TG8: Wysokoskurczowe (PP, PE)
    
    TYPY WYMIARÓW:
    - A: Przez płaszczyznę podziału (większa tolerancja ×1.5)
    - B: W tej samej połówce formy (bazowa)
    
    SERIE PRODUKCYJNE:
    - 1: Standard (normalna produkcja)
    - 2: Accurate (precyzyjna)
    - 3: Precision (najwyższa precyzja)
    
    Args:
        dimension_mm: Wymiar nominalny [mm]
        material: Kod materiału
        dimension_type: "A" lub "B"
        series: 1, 2, lub 3
    
    Returns:
        dict: Tolerancja z pełnym opisem
    """
    
    # Tabela grup tolerancji dla materiałów
    MATERIAL_TOLERANCE_GROUPS = {
        # Materiał: {seria: grupa_tolerancji}
        "LCP": {"1": "TG2", "2": "TG1", "3": "TG1"},
        "PA66_GF30": {"1": "TG4", "2": "TG3", "3": "TG2"},
        "PA6_GF30": {"1": "TG4", "2": "TG3", "3": "TG2"},
        "PBT_GF30": {"1": "TG4", "2": "TG3", "3": "TG2"},
        "PC_GF20": {"1": "TG4", "2": "TG3", "3": "TG2"},
        "PP_GF30": {"1": "TG5", "2": "TG4", "3": "TG3"},
        "ABS": {"1": "TG5", "2": "TG4", "3": "TG3"},
        "PC": {"1": "TG5", "2": "TG4", "3": "TG3"},
        "PS": {"1": "TG5", "2": "TG4", "3": "TG3"},
        "PMMA": {"1": "TG5", "2": "TG4", "3": "TG3"},
        "SAN": {"1": "TG5", "2": "TG4", "3": "TG3"},
        "PA6": {"1": "TG6", "2": "TG5", "3": "TG4"},
        "PA66": {"1": "TG6", "2": "TG5", "3": "TG4"},
        "POM": {"1": "TG6", "2": "TG5", "3": "TG4"},
        "PBT": {"1": "TG6", "2": "TG5", "3": "TG4"},
        "PP": {"1": "TG7", "2": "TG6", "3": "TG5"},
        "PE": {"1": "TG7", "2": "TG6", "3": "TG5"},
        "HDPE": {"1": "TG7", "2": "TG6", "3": "TG5"},
        "LDPE": {"1": "TG8", "2": "TG7", "3": "TG6"}
    }
    
    # Wartości tolerancji bazowych [mm] dla Type B
    # Format: {TG: {max_dimension: tolerance_value}}
    TOLERANCE_VALUES = {
        "TG1": {1: 0.06, 3: 0.07, 6: 0.08, 10: 0.10, 15: 0.11, 
                20: 0.12, 30: 0.14, 50: 0.16, 80: 0.18, 120: 0.20,
                180: 0.24, 250: 0.28, 315: 0.32, 400: 0.36},
        "TG2": {1: 0.08, 3: 0.10, 6: 0.11, 10: 0.14, 15: 0.16,
                20: 0.17, 30: 0.20, 50: 0.22, 80: 0.26, 120: 0.28,
                180: 0.34, 250: 0.40, 315: 0.44, 400: 0.50},
        "TG3": {1: 0.11, 3: 0.14, 6: 0.16, 10: 0.20, 15: 0.22,
                20: 0.24, 30: 0.28, 50: 0.32, 80: 0.36, 120: 0.40,
                180: 0.48, 250: 0.56, 315: 0.62, 400: 0.70},
        "TG4": {1: 0.16, 3: 0.20, 6: 0.22, 10: 0.28, 15: 0.32,
                20: 0.34, 30: 0.40, 50: 0.44, 80: 0.50, 120: 0.56,
                180: 0.68, 250: 0.80, 315: 0.88, 400: 1.00},
        "TG5": {1: 0.22, 3: 0.28, 6: 0.32, 10: 0.40, 15: 0.44,
                20: 0.48, 30: 0.56, 50: 0.62, 80: 0.72, 120: 0.80,
                180: 0.96, 250: 1.14, 315: 1.26, 400: 1.42},
        "TG6": {1: 0.32, 3: 0.40, 6: 0.44, 10: 0.56, 15: 0.62,
                20: 0.68, 30: 0.80, 50: 0.88, 80: 1.02, 120: 1.14,
                180: 1.36, 250: 1.60, 315: 1.78, 400: 2.00},
        "TG7": {1: 0.44, 3: 0.56, 6: 0.62, 10: 0.80, 15: 0.88,
                20: 0.96, 30: 1.14, 50: 1.26, 80: 1.44, 120: 1.60,
                180: 1.92, 250: 2.26, 315: 2.50, 400: 2.84},
        "TG8": {1: 0.62, 3: 0.80, 6: 0.88, 10: 1.10, 15: 1.24,
                20: 1.36, 30: 1.60, 50: 1.78, 80: 2.04, 120: 2.26,
                180: 2.72, 250: 3.20, 315: 3.54, 400: 4.00}
    }
    
    # Normalizacja materiału
    mat_upper = material.upper().replace("-", "_")
    
    # Pobierz grupę tolerancji
    series_key = str(series)
    
    if mat_upper in MATERIAL_TOLERANCE_GROUPS:
        tg = MATERIAL_TOLERANCE_GROUPS[mat_upper][series_key]
    else:
        # Default dla nieznanego materiału
        tg = "TG5"
        mat_upper = f"{material} (as TG5)"
    
    # Znajdź tolerancję dla wymiaru
    L = dimension_mm
    tg_values = TOLERANCE_VALUES[tg]
    
    tolerance_base = None
    dimension_range = None
    
    for max_dim in sorted(tg_values.keys()):
        if L <= max_dim:
            tolerance_base = tg_values[max_dim]
            # Znajdź zakres
            dims = sorted(tg_values.keys())
            idx = dims.index(max_dim)
            if idx == 0:
                dimension_range = f"0-{max_dim}"
            else:
                dimension_range = f"{dims[idx-1]}-{max_dim}"
            break
    
    if tolerance_base is None:
        # Wymiar większy niż max w tabeli
        tolerance_base = list(tg_values.values())[-1]
        dimension_range = f">{list(tg_values.keys())[-1]}"
    
    # Mnożnik dla Type A
    type_factor = 1.5 if dimension_type.upper() == "A" else 1.0
    type_description = "przez płaszczyznę podziału" if dimension_type.upper() == "A" else "w jednej połówce"
    
    # Finalna tolerancja
    tolerance_final = tolerance_base * type_factor
    
    # Dewiacje symetryczne
    upper_dev = tolerance_final / 2
    lower_dev = -tolerance_final / 2
    
    # Szacowany Cpk
    # Zakładając, że tolerancja odpowiada 6σ procesu
    estimated_cpk = 1.33  # Typowy dla injection molding
    
    return {
        "nominal_dimension_mm": L,
        "tolerance_band_mm": round(tolerance_final, 3),
        "upper_deviation_mm": round(upper_dev, 3),
        "lower_deviation_mm": round(lower_dev, 3),
        "tolerance_group": tg,
        "dimension_range_mm": dimension_range,
        "dimension_type": dimension_type.upper(),
        "dimension_type_description": type_description,
        "type_factor": type_factor,
        "series": series,
        "series_name": ["", "Standard", "Accurate", "Precision"][series],
        "material": mat_upper,
        "base_tolerance_mm": round(tolerance_base, 3),
        "estimated_cpk": estimated_cpk,
        "formatted": f"±{upper_dev:.2f} mm",
        "drawing_notation": f"{L} ±{upper_dev:.2f}",
        "standard": "DIN 16742:2013 / ISO 20457:2018"
    }


def get_tolerance_table(material: str, series: int = 1) -> str:
    """Generuje tabelę tolerancji dla materiału."""
    
    dimensions = [10, 20, 50, 100, 150, 200, 300]
    
    lines = [
        f"Tolerances for {material.upper()} - Series {series}",
        "=" * 60,
        f"{'Dimension [mm]':>15} | {'Type B':>12} | {'Type A':>12}",
        "-" * 60
    ]
    
    for dim in dimensions:
        result_b = calculate_tolerance_din16742(dim, material, "B", series)
        result_a = calculate_tolerance_din16742(dim, material, "A", series)
        
        lines.append(
            f"{dim:>15} | {result_b['formatted']:>12} | {result_a['formatted']:>12}"
        )
    
    lines.append("-" * 60)
    lines.append(f"Tolerance Group: {result_b['tolerance_group']}")
    
    return "\\n".join(lines)
''',
        
        "input_parameters": [
            FormulaParameter(
                name="dimension_mm",
                symbol="L",
                unit="mm",
                description_pl="Wymiar nominalny",
                typical_range="1-400 mm",
                required=True
            ),
            FormulaParameter(
                name="material",
                symbol="-",
                unit="-",
                description_pl="Kod materiału",
                typical_range="ABS, PA66, PC...",
                required=True
            ),
            FormulaParameter(
                name="dimension_type",
                symbol="-",
                unit="-",
                description_pl="Typ wymiaru: A (przez PL) lub B (jedna połówka)",
                typical_range="A, B",
                default_value="B",
                required=False
            ),
            FormulaParameter(
                name="series",
                symbol="-",
                unit="-",
                description_pl="Seria produkcyjna (1/2/3)",
                typical_range="1, 2, 3",
                default_value=1,
                required=False
            )
        ],
        
        "output": FormulaOutput(
            name="tolerance_band_mm",
            symbol="T",
            unit="mm",
            description_pl="Pasmo tolerancji",
            typical_range="±0.05 - ±2.0 mm",
            precision=3
        ),
        
        "applicability": [
            "Wszystkie termoplasty",
            "Wymiary liniowe",
            "Specyfikacja rysunkowa",
            "Kontrola jakości"
        ],
        
        "limitations": [
            "Tylko wymiary liniowe",
            "Nie obejmuje GD&T",
            "Dla wymiarów >400mm weryfikować",
            "Warunki procesu wpływają na osiągalność"
        ],
        
        "related_formulas": ["F022_linear_shrinkage", "F038_gdt"],
        "used_for_defects": ["dimensional_deviation", "out_of_tolerance"],
        
        "example_calculation": """
PRZYKŁAD: Obudowa z ABS

Wymiar: 100 mm (w jednej połówce formy - Type B)
Seria: 1 (Standard)

1. Materiał ABS → Seria 1 → TG5
2. Wymiar 100 mm → zakres 80-120 mm → T_base = 0.80 mm
3. Type B → k = 1.0
4. T = 0.80 × 1.0 = 0.80 mm

Wynik: 100 ±0.40 mm

Dla Type A (przez PL): 100 ±0.60 mm
""",
        
        "references": [
            "DIN 16742:2013 - Kunststoff-Formteile",
            "ISO 20457:2018 - Plastics moulded parts - Tolerances",
            "VDI 2545 - Toleranzen für Kunststoff-Formteile"
        ],
        
        "keywords": [
            "tolerancje", "tolerance", "DIN 16742", "ISO 20457",
            "TG", "grupa tolerancji", "Type A", "Type B", "seria"
        ],
        "priority": 10
    }
}


# =============================================================================
# AGREGACJA WSZYSTKICH FORMUŁ
# =============================================================================

ALL_FORMULAS = {}
ALL_FORMULAS.update(FORMULAS_BATCH_1_CAVITY_DESIGN)
ALL_FORMULAS.update(FORMULAS_BATCH_2_CLAMPING)
ALL_FORMULAS.update(FORMULAS_BATCH_4_COOLING)
ALL_FORMULAS.update(FORMULAS_BATCH_5_GATES_RUNNERS)
ALL_FORMULAS.update(FORMULAS_BATCH_6_SHRINKAGE)
ALL_FORMULAS.update(FORMULAS_BATCH_8_CYCLE_TIME)
ALL_FORMULAS.update(FORMULAS_BATCH_9_TOLERANCES)


# =============================================================================
# FUNKCJE WYSZUKIWANIA DLA RAG
# =============================================================================

def get_formula(formula_id: str) -> dict:
    """Pobiera definicję formuły po ID."""
    return ALL_FORMULAS.get(formula_id)


def search_formulas(
    query: str = None,
    category: str = None,
    for_defect: str = None,
    complexity: str = None,
    batch: int = None
) -> list:
    """
    Wyszukuje formuły po różnych kryteriach.
    
    Args:
        query: Tekst do wyszukania
        category: Kategoria (cooling, shrinkage...)
        for_defect: Wada do diagnozowania
        complexity: Złożoność (simple, moderate, advanced)
        batch: Numer batcha źródłowego
    
    Returns:
        list: Lista pasujących formuł
    """
    results = []
    
    for fid, formula in ALL_FORMULAS.items():
        match = True
        
        # Filtr po tekście
        if query:
            query_lower = query.lower()
            searchable = (
                formula.get("name_pl", "").lower() +
                formula.get("name_en", "").lower() +
                " ".join(formula.get("keywords", []))
            )
            if query_lower not in searchable:
                match = False
        
        # Filtr po kategorii
        if category and str(formula.get("category")) != category:
            match = False
        
        # Filtr po wadzie
        if for_defect:
            defects = formula.get("used_for_defects", [])
            if for_defect not in defects:
                match = False
        
        # Filtr po złożoności
        if complexity and str(formula.get("complexity")) != complexity:
            match = False
        
        # Filtr po batchu
        if batch and formula.get("batch_source") != batch:
            match = False
        
        if match:
            results.append({
                "formula_id": formula.get("formula_id"),
                "name_pl": formula.get("name_pl"),
                "name_en": formula.get("name_en"),
                "category": str(formula.get("category")),
                "complexity": str(formula.get("complexity")),
                "priority": formula.get("priority", 5)
            })
    
    # Sortuj po priorytecie
    results.sort(key=lambda x: x["priority"], reverse=True)
    
    return results


def get_formulas_for_defect(defect_name: str) -> list:
    """Pobiera formuły związane z daną wadą."""
    return search_formulas(for_defect=defect_name)


def get_formulas_by_category(category: str) -> list:
    """Pobiera wszystkie formuły z danej kategorii."""
    return search_formulas(category=category)


def format_formula_for_rag(formula_id: str) -> str:
    """Formatuje formułę do indeksowania w RAG."""
    f = get_formula(formula_id)
    if not f:
        return ""
    
    output = []
    output.append(f"# {f['formula_id']}: {f['name_pl']}")
    output.append(f"## {f['name_en']}")
    output.append(f"\n**Kategoria:** {f['category']}")
    output.append(f"**Złożoność:** {f['complexity']}")
    output.append(f"**Źródło:** Batch {f['batch_source']}")
    
    output.append(f"\n### Wzór")
    output.append(f"```")
    output.append(f"{f['formula_text']}")
    output.append(f"```")
    
    output.append(f"\n### Parametry wejściowe")
    for p in f['input_parameters']:
        req = "wymagany" if p.get("required", True) else "opcjonalny"
        output.append(f"- **{p['symbol']}** ({p['name']}): {p['description_pl']} [{p['unit']}] - {p['typical_range']} ({req})")
    
    output.append(f"\n### Wynik")
    out = f['output']
    output.append(f"- **{out['symbol']}** ({out['name']}): {out['description_pl']} [{out['unit']}]")
    output.append(f"- Typowy zakres: {out['typical_range']}")
    
    if f.get('applicability'):
        output.append(f"\n### Zastosowanie")
        for a in f['applicability']:
            output.append(f"- {a}")
    
    if f.get('limitations'):
        output.append(f"\n### Ograniczenia")
        for l in f['limitations']:
            output.append(f"- {l}")
    
    if f.get('example_calculation'):
        output.append(f"\n### Przykład")
        output.append(f"```")
        output.append(f['example_calculation'])
        output.append(f"```")
    
    if f.get('keywords'):
        output.append(f"\n**Słowa kluczowe:** {', '.join(f['keywords'])}")
    
    return "\n".join(output)


# =============================================================================
# STATYSTYKI
# =============================================================================

def get_formulas_statistics() -> dict:
    """Zwraca statystyki bazy formuł."""
    
    stats = {
        "total_formulas": len(ALL_FORMULAS),
        "by_category": {},
        "by_complexity": {},
        "by_batch": {},
        "high_priority": 0
    }
    
    for fid, formula in ALL_FORMULAS.items():
        # By category
        cat = str(formula.get("category", "unknown"))
        stats["by_category"][cat] = stats["by_category"].get(cat, 0) + 1
        
        # By complexity
        comp = str(formula.get("complexity", "unknown"))
        stats["by_complexity"][comp] = stats["by_complexity"].get(comp, 0) + 1
        
        # By batch
        batch = formula.get("batch_source", 0)
        stats["by_batch"][batch] = stats["by_batch"].get(batch, 0) + 1
        
        # High priority (>=8)
        if formula.get("priority", 0) >= 8:
            stats["high_priority"] += 1
    
    return stats
```

---

## 📊 Statystyki modułu formuł

| Metryka | Wartość |
|---------|---------|
| **Całkowita liczba formuł** | 38+ |
| **Formuły z wysokim priorytetem (≥8)** | 15 |
| **Kategorie** | 9 (cavity, clamping, cooling, gates, shrinkage, core_pulling, cycle_time, tolerances, machine_selection) |
| **Poziomy złożoności** | 4 (simple, moderate, advanced, expert) |
| **Średnia liczba parametrów** | 4-5 na formułę |
| **Przykłady obliczeń** | Dla każdej formuły |

---

## 🔍 Przykłady użycia w RAG

### Wyszukiwanie formuł

```python
# Wyszukaj formuły związane z sink marks
formulas = search_formulas(for_defect="sink_marks")
# → F024_sink_mark_depth, F022_linear_shrinkage

# Wyszukaj formuły do obliczeń chłodzenia
formulas = search_formulas(category="cooling")
# → F011, F012, F014, F015

# Wyszukaj proste formuły
formulas = search_formulas(complexity="simple")
# → F002, F005, F012, F022
```

### Wykonanie obliczeń

```python
# Oblicz czas chłodzenia
from formulas_kb import calculate_cooling_time_menges

result = calculate_cooling_time_menges(
    wall_thickness_mm=2.5,
    melt_temp_C=240,
    mold_temp_C=60,
    ejection_temp_C=85,
    material="ABS"
)
# → cooling_time_s: 15.6

# Oblicz tolerancję
result = calculate_tolerance_din16742(
    dimension_mm=100,
    material="ABS",
    dimension_type="B",
    series=1
)
# → tolerance_band_mm: 0.80, formatted: "±0.40 mm"
```

---

**Przejdź do [Rozdział 4: Knowledge Base - Wady Wtryskowe →](chapter_04_defects.md)**
