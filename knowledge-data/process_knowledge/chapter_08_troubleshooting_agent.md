# Rozdział 8: TroubleshootingAgent - Diagnostyka Wad Wtryskowych

## Wersja dokumentu: 3.0 (z Integration Troubleshooting Knowledge Base)
## Data aktualizacji: 2024
## Źródło wiedzy: Arburg Troubleshooting Injection Moulding Guide (Rapra Technology)

---

## Spis treści

1. [Wprowadzenie](#1-wprowadzenie)
2. [Architektura TroubleshootingAgent](#2-architektura)
3. [Baza wiedzy troubleshootingowej](#3-baza-wiedzy)
4. [Implementacja agenta](#4-implementacja)
5. [Narzędzia (Tools)](#5-narzędzia)
6. [System prompt i reguły](#6-system-prompt)
7. [Integracja z innymi agentami](#7-integracja)
8. [Scenariusze użycia](#8-scenariusze)
9. [API Endpoints](#9-api)

---

## 1. Wprowadzenie

### 1.1 Cel TroubleshootingAgent

TroubleshootingAgent to wyspecjalizowany agent AI do **diagnostyki i rozwiązywania wad wtryskowych**. Agent wykorzystuje bazę wiedzy zawierającą 21 typów wad z pełnymi drzewami decyzyjnymi, opracowaną na podstawie dokumentacji Arburg.

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        TROUBLESHOOTING AGENT                                │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  INPUT                           PROCESSING                    OUTPUT       │
│  ─────                           ──────────                    ──────       │
│                                                                             │
│  • Opis wady (tekst)     ──►  ┌─────────────────┐  ──►  • Zidentyfikowana   │
│  • Zdjęcie wady          ──►  │ TROUBLESHOOTING │  ──►    wada              │
│  • Materiał              ──►  │     AGENT       │  ──►  • Przyczyny         │
│  • Parametry procesu     ──►  │                 │  ──►  • Drzewo decyzyjne  │
│  • Historia problemu     ──►  │  21 defect types│  ──►  • Rozwiązania       │
│                               │  22 flow charts │  ──►  • Priorytety        │
│                               └─────────────────┘                           │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 1.2 Kluczowe możliwości

| Funkcja | Opis |
|---------|------|
| **Identyfikacja wady** | Rozpoznawanie typu wady na podstawie opisu/zdjęcia |
| **Analiza przyczyn** | Określenie fizycznej przyczyny problemu |
| **Drzewa decyzyjne** | Interaktywne prowadzenie przez flow charty |
| **Rozwiązania priorytetowe** | Ranking działań naprawczych |
| **Kontekst materiałowy** | Uwzględnienie specyfiki materiału (GF, higroskopijne) |
| **Historia diagnostyki** | Śledzenie prób i rezultatów |

---

## 2. Architektura

### 2.1 Diagram architektury TroubleshootingAgent

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          TROUBLESHOOTING SYSTEM                             │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                         INTERFACE LAYER                              │   │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌────────────┐ │   │
│  │  │   CHAT      │  │   IMAGE     │  │  DEFECT     │  │  HISTORY   │ │   │
│  │  │  Interface  │  │   Upload    │  │  Selector   │  │   Panel    │ │   │
│  │  │             │  │  (photos)   │  │  (21 types) │  │            │ │   │
│  │  └─────────────┘  └─────────────┘  └─────────────┘  └────────────┘ │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                      │                                      │
│                                      ▼                                      │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                         AGENT LAYER                                  │   │
│  │                                                                      │   │
│  │  ┌──────────────────────────────────────────────────────────────┐  │   │
│  │  │                  TROUBLESHOOTING AGENT                        │  │   │
│  │  │  ┌────────────┐ ┌────────────┐ ┌────────────┐ ┌───────────┐ │  │   │
│  │  │  │  Defect    │ │  Flow      │ │  Solution  │ │ Material  │ │  │   │
│  │  │  │ Identifier │ │  Chart     │ │  Ranker    │ │ Context   │ │  │   │
│  │  │  │            │ │  Navigator │ │            │ │ Analyzer  │ │  │   │
│  │  │  └────────────┘ └────────────┘ └────────────┘ └───────────┘ │  │   │
│  │  └──────────────────────────────────────────────────────────────┘  │   │
│  │                                                                      │   │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐                  │   │
│  │  │   PARAMS    │  │  MATERIAL   │  │  GEOMETRY   │  ◄── Collaboration│   │
│  │  │   AGENT     │  │   AGENT     │  │   AGENT     │                  │   │
│  │  └─────────────┘  └─────────────┘  └─────────────┘                  │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                      │                                      │
│                                      ▼                                      │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                      KNOWLEDGE LAYER                                 │   │
│  │  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────────┐ │   │
│  │  │   DEFECTS DB    │  │   FLOW CHARTS   │  │  DIAGNOSTIC RULES   │ │   │
│  │  │   (21 types)    │  │   (22 charts)   │  │  (material-specific)│ │   │
│  │  │                 │  │                 │  │                     │ │   │
│  │  │ • Sink marks    │  │ • FC01-FC22     │  │ • Hygroscopic rules │ │   │
│  │  │ • Burnt streaks │  │ • Decision tree │  │ • GF rules          │ │   │
│  │  │ • Weld lines    │  │ • ASCII format  │  │ • Amorphous rules   │ │   │
│  │  │ • Flash         │  │                 │  │ • Semicryst. rules  │ │   │
│  │  │ • Short shots   │  │                 │  │                     │ │   │
│  │  │ • ...           │  │                 │  │                     │ │   │
│  │  └─────────────────┘  └─────────────────┘  └─────────────────────┘ │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                      │                                      │
│                                      ▼                                      │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                       STORAGE LAYER                                  │   │
│  │  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────────┐ │   │
│  │  │   PostgreSQL    │  │    pgvector     │  │   Redis (cache)     │ │   │
│  │  │   + embeddings  │  │   similarity    │  │   session state     │ │   │
│  │  └─────────────────┘  └─────────────────┘  └─────────────────────┘ │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 2.2 Flow diagnostyczny

```
USER: "Mam srebrne smugi na detalu z PA66-GF30"
                    │
                    ▼
         ┌─────────────────────┐
         │ 1. SYMPTOM ANALYSIS │
         │    Extract: smugi,  │
         │    srebrne, PA66-GF │
         └─────────────────────┘
                    │
                    ▼
         ┌─────────────────────┐
         │ 2. MATERIAL CHECK   │
         │    PA66 = hygroscopic│
         │    → 90% = MOISTURE │
         └─────────────────────┘
                    │
                    ▼
         ┌─────────────────────┐
         │ 3. DEFECT MATCH     │
         │    D003: Moisture   │
         │    Streaks (0.94)   │
         │    D002: Burnt (0.67)│
         └─────────────────────┘
                    │
                    ▼
         ┌─────────────────────┐
         │ 4. FLOW CHART FC03  │
         │    Q1: Czy suszenie │
         │        było OK?     │
         └─────────────────────┘
                    │
                    ▼
         ┌─────────────────────┐
         │ 5. SOLUTION OUTPUT  │
         │    Priority 1:      │
         │    SPRAWDŹ SUSZENIE │
         │    80°C / 4h / 0.1% │
         └─────────────────────┘
```

---

## 3. Baza wiedzy troubleshootingowej

### 3.1 Struktura katalogów

```
knowledge_base/
└── troubleshooting/
    ├── defects_database.json          # Główna baza 21 wad
    ├── diagnostic_rules.json          # Reguły materiałowe
    ├── quick_diagnosis_matrix.json    # Szybka diagnostyka
    │
    └── flow_charts/                   # Osobne pliki dla RAG
        ├── FC01_sink_marks.md
        ├── FC02_burnt_streaks.md
        ├── FC03_moisture_streaks.md
        ├── FC04_colour_streaks.md
        ├── FC05_air_streaks.md
        ├── FC06_glass_fibre_streaks.md
        ├── FC07_gloss_differences_1.md
        ├── FC08_gloss_differences_2.md
        ├── FC09_weld_lines.md
        ├── FC10_jetting.md
        ├── FC11_diesel_effect.md
        ├── FC12_record_grooves.md
        ├── FC13_stress_whitening.md
        ├── FC14_short_shots.md
        ├── FC15_flash.md
        ├── FC16_ejector_marks.md
        ├── FC17_deformation.md
        ├── FC18_flaking.md
        ├── FC19_cold_slugs.md
        ├── FC20_entrapped_air.md
        ├── FC21_dark_spots.md
        └── FC22_dull_spots.md
```

### 3.2 Schemat defects_database.json

```json
{
  "defects": [
    {
      "id": "D001",
      "name_en": "Sink Marks",
      "name_pl": "Zapadnięcia",
      "category": "surface_defects",
      "severity": "high",
      "flow_chart_id": "FC01",
      "physical_cause": {
        "summary": "...",
        "fundamental_cases": ["...", "..."]
      },
      "symptoms": ["...", "..."],
      "diagnostic_questions": [
        {
          "question": "Czy poduszka stopu wynosi 2-5mm?",
          "if_no": "Zwiększ dozowanie",
          "if_yes": "Kontynuuj"
        }
      ],
      "solutions": [
        {
          "priority": 1,
          "action": "Zwiększ ciśnienie docisku",
          "effectiveness": "high",
          "area": "process"
        }
      ],
      "related_defects": ["D019"],
      "affected_materials": ["all"],
      "keywords": ["zapadnięcia", "sink", "ciśnienie docisku"]
    }
  ]
}
```

### 3.3 Katalog wad (21 typów)

| ID | Wada (EN) | Wada (PL) | Flow Chart | Kategoria |
|----|-----------|-----------|------------|-----------|
| D001 | Sink Marks | Zapadnięcia | FC01 | surface |
| D002 | Burnt Streaks | Smugi przypalenia | FC02 | streaks |
| D003 | Moisture Streaks | Smugi wilgoci | FC03 | streaks |
| D004 | Colour Streaks | Smugi koloru | FC04 | streaks |
| D005 | Air Streaks | Smugi powietrza | FC05 | streaks |
| D006 | Glass Fibre Streaks | Smugi włókna | FC06 | streaks |
| D007 | Gloss Differences | Różnice połysku | FC07-08 | surface |
| D008 | Weld Lines | Linie łączenia | FC09 | flow |
| D009 | Jetting | Jetting | FC10 | flow |
| D010 | Diesel Effect | Efekt diesla | FC11 | venting |
| D011 | Record Grooves | Efekt płyty | FC12 | surface |
| D012 | Stress Whitening | Bielenie naprężeniowe | FC13 | stress |
| D013 | Short Shots | Niedolewy | FC14 | filling |
| D014 | Flash | Wypływki | FC15 | filling |
| D015 | Ejector Marks | Ślady wypychaczy | FC16 | demoulding |
| D016 | Deformation | Deformacje | FC17 | demoulding |
| D017 | Flaking | Łuszczenie | FC18 | surface |
| D018 | Cold Slugs | Zimne zatory | FC19 | flow |
| D019 | Entrapped Air | Pęcherze | FC20 | venting |
| D020 | Dark Spots | Ciemne plamy | FC21 | contamination |
| D021 | Dull Spots | Matowe plamy | FC22 | surface |

---

## 4. Implementacja agenta

### 4.1 Model danych

```python
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class DefectCategory(str, Enum):
    """Kategorie wad wtryskowych"""
    SURFACE = "surface_defects"
    STREAKS = "streaks"
    FLOW = "flow_defects"
    VENTING = "venting_defects"
    FILLING = "filling_defects"
    STRESS = "stress_defects"
    DEMOULDING = "demoulding_defects"
    CONTAMINATION = "contamination"


class Severity(str, Enum):
    """Poziom krytyczności wady"""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class SolutionArea(str, Enum):
    """Obszar rozwiązania"""
    PROCESS = "process"        # Parametry procesu
    MACHINE = "machine"        # Ustawienia maszyny
    MOULD = "mould"           # Modyfikacje formy
    MATERIAL = "material"      # Zmiana/przygotowanie materiału
    DESIGN = "design"          # Zmiana konstrukcji detalu


class DiagnosticQuestion(BaseModel):
    """Pytanie diagnostyczne w drzewie decyzyjnym"""
    question: str
    if_yes: str
    if_no: str
    next_question_yes: Optional[str] = None
    next_question_no: Optional[str] = None


class Solution(BaseModel):
    """Rozwiązanie problemu"""
    priority: int = Field(ge=1, le=10)
    action: str
    action_pl: str
    effectiveness: str  # "critical", "high", "medium", "low"
    area: SolutionArea
    side_effects: list[str] = []
    requires_mould_modification: bool = False
    estimated_time_minutes: Optional[int] = None


class DefectMatch(BaseModel):
    """Wynik dopasowania wady"""
    defect_id: str
    defect_name_en: str
    defect_name_pl: str
    confidence: float = Field(ge=0, le=1)
    matching_symptoms: list[str]
    category: DefectCategory


class FlowChartStep(BaseModel):
    """Krok w drzewie decyzyjnym"""
    step_id: str
    question: str
    current_answer: Optional[bool] = None
    recommendation_if_yes: Optional[str] = None
    recommendation_if_no: Optional[str] = None
    next_step_if_yes: Optional[str] = None
    next_step_if_no: Optional[str] = None


class FlowChartState(BaseModel):
    """Stan nawigacji po drzewie decyzyjnym"""
    flow_chart_id: str
    defect_id: str
    current_step: str
    completed_steps: list[FlowChartStep] = []
    is_complete: bool = False
    final_recommendations: list[Solution] = []


class MaterialContext(BaseModel):
    """Kontekst materiałowy dla diagnostyki"""
    material_id: str
    material_name: str
    is_hygroscopic: bool = False
    is_glass_filled: bool = False
    is_amorphous: bool = False
    is_semicrystalline: bool = False
    drying_temp_c: Optional[int] = None
    drying_time_h: Optional[float] = None
    max_moisture_pct: Optional[float] = None
    special_rules: list[str] = []


class TroubleshootingSession(BaseModel):
    """Sesja troubleshootingowa"""
    session_id: str
    defect_description: str
    material_context: Optional[MaterialContext] = None
    matched_defects: list[DefectMatch] = []
    selected_defect: Optional[str] = None
    flow_chart_state: Optional[FlowChartState] = None
    attempted_solutions: list[dict] = []
    is_resolved: bool = False
    resolution_notes: Optional[str] = None


class TroubleshootingResult(BaseModel):
    """Wynik diagnostyki"""
    session_id: str
    identified_defect: DefectMatch
    physical_cause: str
    diagnostic_path: list[FlowChartStep]
    recommended_solutions: list[Solution]
    material_specific_notes: list[str]
    related_defects: list[str]
    confidence: float
    sources: list[str]
```

### 4.2 Dependencies

```python
from dataclasses import dataclass
from typing import Optional


@dataclass
class TroubleshootingDependencies:
    """Zależności dla TroubleshootingAgent"""
    
    # Kontekst sesji
    session_id: str
    
    # Opis problemu
    defect_description: str
    defect_image_url: Optional[str] = None
    
    # Kontekst materiałowy
    material_id: Optional[str] = None
    material_context: Optional[MaterialContext] = None
    
    # Parametry procesu (opcjonalne)
    process_params: Optional[dict] = None
    
    # Historia prób (co już sprawdzono)
    attempted_solutions: list[dict] = None
    
    # Stan flow chartu (jeśli kontynuacja)
    flow_chart_state: Optional[FlowChartState] = None
    
    # Bazy danych
    defects_db: Optional[dict] = None
    flow_charts_db: Optional[dict] = None
    
    def __post_init__(self):
        if self.attempted_solutions is None:
            self.attempted_solutions = []
```

### 4.3 TroubleshootingAgent - główna klasa

```python
from pydantic_ai import Agent, RunContext

# Inicjalizacja agenta
troubleshooting_agent = Agent(
    "openai:gpt-4o",
    deps_type=TroubleshootingDependencies,
    result_type=TroubleshootingResult,
    system_prompt=TROUBLESHOOTING_SYSTEM_PROMPT,  # Zdefiniowany w sekcji 6
)
```

---

## 5. Narzędzia (Tools)

### 5.1 Tool 1: identify_defect

Identyfikacja wady na podstawie opisu/objawów.

```python
@troubleshooting_agent.tool
async def identify_defect(
    ctx: RunContext[TroubleshootingDependencies],
    symptom_description: str,
    location_on_part: Optional[str] = None,
    frequency: Optional[str] = None,  # "always", "intermittent", "rare"
) -> list[DefectMatch]:
    """
    Identyfikuje typ wady na podstawie opisu objawów.
    
    Args:
        symptom_description: Opis wady (np. "srebrne smugi przy wlewie")
        location_on_part: Lokalizacja na detalu (np. "przy żebrach", "na końcu przepływu")
        frequency: Częstotliwość występowania
        
    Returns:
        Lista dopasowanych wad z confidence score
    """
    deps = ctx.deps
    
    # Pobierz bazę wad
    defects_db = deps.defects_db or await load_defects_database()
    
    # Analiza słów kluczowych
    keywords = extract_keywords(symptom_description)
    
    # Dopasowanie do wad
    matches = []
    for defect in defects_db["defects"]:
        score = calculate_match_score(
            keywords=keywords,
            defect_keywords=defect["keywords"],
            defect_symptoms=defect["symptoms"],
            location=location_on_part,
        )
        
        if score > 0.3:  # Próg minimalny
            matches.append(DefectMatch(
                defect_id=defect["id"],
                defect_name_en=defect["name_en"],
                defect_name_pl=defect["name_pl"],
                confidence=score,
                matching_symptoms=[s for s in defect["symptoms"] 
                                   if any(k in s.lower() for k in keywords)],
                category=DefectCategory(defect["category"]),
            ))
    
    # Sortuj po confidence
    matches.sort(key=lambda x: x.confidence, reverse=True)
    
    # Uwzględnij kontekst materiałowy
    if deps.material_context:
        matches = apply_material_context(matches, deps.material_context)
    
    return matches[:5]  # Top 5 dopasowań


def apply_material_context(
    matches: list[DefectMatch], 
    material_ctx: MaterialContext
) -> list[DefectMatch]:
    """Priorytetyzuje wady na podstawie kontekstu materiałowego"""
    
    # Dla materiałów higroskopijnych - smugi wilgoci na górę
    if material_ctx.is_hygroscopic:
        for match in matches:
            if match.defect_id == "D003":  # Moisture Streaks
                match.confidence = min(match.confidence * 1.3, 0.99)
    
    # Dla materiałów z włóknem - smugi włókna
    if material_ctx.is_glass_filled:
        for match in matches:
            if match.defect_id == "D006":  # Glass Fibre Streaks
                match.confidence = min(match.confidence * 1.2, 0.99)
    
    # Re-sort
    matches.sort(key=lambda x: x.confidence, reverse=True)
    return matches
```

### 5.2 Tool 2: get_flow_chart

Pobiera drzewo decyzyjne dla wady.

```python
@troubleshooting_agent.tool
async def get_flow_chart(
    ctx: RunContext[TroubleshootingDependencies],
    defect_id: str,
) -> FlowChartState:
    """
    Pobiera drzewo decyzyjne (flow chart) dla danej wady.
    
    Args:
        defect_id: ID wady (np. "D001" dla Sink Marks)
        
    Returns:
        Stan flow chartu z pierwszym pytaniem
    """
    # Mapowanie defect_id -> flow_chart_id
    defect_to_fc = {
        "D001": "FC01", "D002": "FC02", "D003": "FC03",
        "D004": "FC04", "D005": "FC05", "D006": "FC06",
        "D007": "FC07", "D008": "FC09", "D009": "FC10",
        "D010": "FC11", "D011": "FC12", "D012": "FC13",
        "D013": "FC14", "D014": "FC15", "D015": "FC16",
        "D016": "FC17", "D017": "FC18", "D018": "FC19",
        "D019": "FC20", "D020": "FC21", "D021": "FC22",
    }
    
    flow_chart_id = defect_to_fc.get(defect_id)
    if not flow_chart_id:
        raise ValueError(f"Unknown defect_id: {defect_id}")
    
    # Wczytaj flow chart z bazy
    flow_chart = await load_flow_chart(flow_chart_id)
    
    # Zwróć stan początkowy
    return FlowChartState(
        flow_chart_id=flow_chart_id,
        defect_id=defect_id,
        current_step=flow_chart["first_step"],
        completed_steps=[],
        is_complete=False,
    )
```

### 5.3 Tool 3: navigate_flow_chart

Nawigacja po drzewie decyzyjnym.

```python
@troubleshooting_agent.tool
async def navigate_flow_chart(
    ctx: RunContext[TroubleshootingDependencies],
    flow_chart_state: FlowChartState,
    answer: bool,  # True = TAK, False = NIE
) -> FlowChartState:
    """
    Przechodzi do następnego kroku w drzewie decyzyjnym.
    
    Args:
        flow_chart_state: Aktualny stan nawigacji
        answer: Odpowiedź na bieżące pytanie (True=TAK, False=NIE)
        
    Returns:
        Zaktualizowany stan z następnym pytaniem lub rozwiązaniami
    """
    # Wczytaj flow chart
    flow_chart = await load_flow_chart(flow_chart_state.flow_chart_id)
    
    # Pobierz aktualny krok
    current = flow_chart["steps"][flow_chart_state.current_step]
    
    # Zapisz odpowiedź
    completed_step = FlowChartStep(
        step_id=flow_chart_state.current_step,
        question=current["question"],
        current_answer=answer,
        recommendation_if_yes=current.get("recommendation_if_yes"),
        recommendation_if_no=current.get("recommendation_if_no"),
    )
    
    new_state = flow_chart_state.model_copy(deep=True)
    new_state.completed_steps.append(completed_step)
    
    # Określ następny krok
    next_step_key = "next_if_yes" if answer else "next_if_no"
    next_step = current.get(next_step_key)
    
    if next_step is None or next_step == "END":
        # Koniec flow chartu - zbierz rozwiązania
        new_state.is_complete = True
        new_state.final_recommendations = collect_recommendations(
            flow_chart_state.defect_id,
            new_state.completed_steps,
        )
    else:
        new_state.current_step = next_step
    
    return new_state


def collect_recommendations(
    defect_id: str, 
    completed_steps: list[FlowChartStep]
) -> list[Solution]:
    """Zbiera rekomendacje na podstawie ścieżki diagnostycznej"""
    solutions = []
    
    for step in completed_steps:
        if step.current_answer:
            if step.recommendation_if_yes:
                solutions.append(parse_recommendation(step.recommendation_if_yes))
        else:
            if step.recommendation_if_no:
                solutions.append(parse_recommendation(step.recommendation_if_no))
    
    # Dodaj standardowe rozwiązania dla wady
    solutions.extend(get_default_solutions(defect_id))
    
    # Usuń duplikaty i posortuj po priorytecie
    unique_solutions = deduplicate_solutions(solutions)
    unique_solutions.sort(key=lambda x: x.priority)
    
    return unique_solutions
```

### 5.4 Tool 4: get_material_rules

Pobiera reguły specyficzne dla materiału.

```python
@troubleshooting_agent.tool
async def get_material_rules(
    ctx: RunContext[TroubleshootingDependencies],
    material_id: str,
    defect_id: str,
) -> MaterialContext:
    """
    Pobiera reguły diagnostyczne specyficzne dla materiału.
    
    Args:
        material_id: ID materiału (np. "PA66_GF30")
        defect_id: ID wady do kontekstualizacji
        
    Returns:
        Kontekst materiałowy z regułami
    """
    # Dane materiałów higroskopijnych
    hygroscopic_data = {
        "PA6": {"drying_temp": 80, "drying_time": 4, "max_moisture": 0.10},
        "PA66": {"drying_temp": 80, "drying_time": 4, "max_moisture": 0.10},
        "PA66_GF30": {"drying_temp": 80, "drying_time": 4, "max_moisture": 0.15},
        "PC": {"drying_temp": 120, "drying_time": 4, "max_moisture": 0.02},
        "PC_ABS": {"drying_temp": 110, "drying_time": 4, "max_moisture": 0.03},
        "PBT": {"drying_temp": 120, "drying_time": 4, "max_moisture": 0.04},
        "PET": {"drying_temp": 140, "drying_time": 4, "max_moisture": 0.02},
        "PMMA": {"drying_temp": 80, "drying_time": 4, "max_moisture": 0.05},
        "ABS": {"drying_temp": 80, "drying_time": 3, "max_moisture": 0.10},
    }
    
    # Określ właściwości materiału
    is_hygroscopic = any(h in material_id.upper() for h in hygroscopic_data.keys())
    is_glass_filled = "GF" in material_id.upper()
    is_amorphous = any(a in material_id.upper() for a in ["PC", "PMMA", "PS", "ABS", "SAN"])
    is_semicrystalline = any(s in material_id.upper() for s in ["PA", "POM", "PBT", "PP", "PE", "PET"])
    
    # Pobierz dane suszenia
    drying_data = None
    for key, data in hygroscopic_data.items():
        if key in material_id.upper():
            drying_data = data
            break
    
    # Generuj reguły specyficzne
    special_rules = []
    
    if is_hygroscopic and defect_id in ["D002", "D003"]:  # Burnt/Moisture streaks
        special_rules.append(
            f"⚠️ PRIORYTET: Dla {material_id} sprawdź SUSZENIE najpierw! "
            f"(90% przypadków srebrnych smug = wilgoć)"
        )
        if drying_data:
            special_rules.append(
                f"Parametry suszenia: {drying_data['drying_temp']}°C / "
                f"{drying_data['drying_time']}h / max {drying_data['max_moisture']}%"
            )
    
    if is_glass_filled:
        special_rules.append("Materiał z włóknem szklanym - anizotropowy skurcz")
        special_rules.append("Wyższe temp. formy dla lepszego otulenia włókien")
        if defect_id == "D006":  # Glass fibre streaks
            special_rules.append("Smugi włókna - zwiększ temp. formy znacząco")
    
    if is_amorphous and defect_id == "D012":  # Stress whitening
        special_rules.append("Materiał amorficzny - redukcja ciśnienia docisku zalecana")
    
    if is_semicrystalline:
        special_rules.append("Materiał częściowo krystaliczny - stałe ciśnienie docisku")
    
    return MaterialContext(
        material_id=material_id,
        material_name=material_id,  # Można rozbudować o pełną nazwę
        is_hygroscopic=is_hygroscopic,
        is_glass_filled=is_glass_filled,
        is_amorphous=is_amorphous,
        is_semicrystalline=is_semicrystalline,
        drying_temp_c=drying_data["drying_temp"] if drying_data else None,
        drying_time_h=drying_data["drying_time"] if drying_data else None,
        max_moisture_pct=drying_data["max_moisture"] if drying_data else None,
        special_rules=special_rules,
    )
```

### 5.5 Tool 5: get_solutions_for_defect

Pobiera rozwiązania dla wady.

```python
@troubleshooting_agent.tool
async def get_solutions_for_defect(
    ctx: RunContext[TroubleshootingDependencies],
    defect_id: str,
    filter_by_area: Optional[SolutionArea] = None,
    exclude_attempted: bool = True,
) -> list[Solution]:
    """
    Pobiera priorytetyzowaną listę rozwiązań dla wady.
    
    Args:
        defect_id: ID wady
        filter_by_area: Opcjonalny filtr (np. tylko "process")
        exclude_attempted: Czy wykluczyć już próbowane rozwiązania
        
    Returns:
        Lista rozwiązań posortowana po priorytecie
    """
    deps = ctx.deps
    defects_db = deps.defects_db or await load_defects_database()
    
    # Znajdź wadę
    defect = next((d for d in defects_db["defects"] if d["id"] == defect_id), None)
    if not defect:
        raise ValueError(f"Unknown defect_id: {defect_id}")
    
    solutions = []
    for sol_data in defect["solutions"]:
        sol = Solution(
            priority=sol_data["priority"],
            action=sol_data["action"],
            action_pl=sol_data.get("action_pl", sol_data["action"]),
            effectiveness=sol_data["effectiveness"],
            area=SolutionArea(sol_data["area"]),
            side_effects=sol_data.get("side_effects", []),
            requires_mould_modification=sol_data.get("requires_mould_modification", False),
        )
        
        # Filtruj po obszarze
        if filter_by_area and sol.area != filter_by_area:
            continue
        
        # Wyklucz próbowane
        if exclude_attempted:
            attempted_actions = [a.get("action") for a in deps.attempted_solutions]
            if sol.action in attempted_actions:
                continue
        
        solutions.append(sol)
    
    # Sortuj po priorytecie
    solutions.sort(key=lambda x: x.priority)
    
    return solutions
```

### 5.6 Tool 6: run_diagnostic_test

Wykonuje test diagnostyczny ("wtrysk w powietrze").

```python
@troubleshooting_agent.tool
async def run_diagnostic_test(
    ctx: RunContext[TroubleshootingDependencies],
    test_name: str,
) -> dict:
    """
    Zwraca instrukcje testu diagnostycznego.
    
    Args:
        test_name: Nazwa testu (np. "air_shot_test", "cushion_check")
        
    Returns:
        Instrukcje testu i interpretacja wyników
    """
    tests = {
        "air_shot_test": {
            "name": "Wtrysk w powietrze",
            "name_en": "Air Shot Test",
            "purpose": "Rozróżnienie problemu w plastyfikacji vs. w formie",
            "procedure": [
                "1. Wycofaj jednostkę wtryskową od formy",
                "2. Wtryśnij materiał w powietrze (poza formę)",
                "3. Zmierz temperaturę stopu igłowym termometrem",
                "4. Obserwuj strużkę stopu",
            ],
            "interpretation": {
                "streaks_in_strand": "Problem w PLASTYFIKACJI (cylinder, suszenie)",
                "clean_strand": "Problem w FORMIE (hot runner, wlew, odpowietrzenie)",
            },
            "applicable_for": ["D002", "D003", "D020"],  # Burnt, Moisture, Dark spots
        },
        "cushion_check": {
            "name": "Sprawdzenie poduszki stopu",
            "name_en": "Cushion Check",
            "purpose": "Weryfikacja prawidłowego dozowania",
            "procedure": [
                "1. Sprawdź pozycję ślimaka na końcu wtrysku",
                "2. Zmierz pozostałą poduszkę stopu",
                "3. Prawidłowa wartość: 2-5mm (5-10% skoku)",
            ],
            "interpretation": {
                "cushion_zero": "Niedostateczne dozowanie - ZWIĘKSZ",
                "cushion_ok": "Dozowanie prawidłowe - szukaj gdzie indziej",
                "cushion_large": "Za duża poduszka - możliwa degradacja, ZMNIEJSZ",
            },
            "applicable_for": ["D001", "D013"],  # Sink marks, Short shots
        },
        "gate_seal_test": {
            "name": "Test zasklepienia wlewu",
            "name_en": "Gate Seal Test",
            "purpose": "Określenie prawidłowego czasu docisku",
            "procedure": [
                "1. Waż detale przy różnych czasach docisku",
                "2. Zwiększaj czas co 0.5s",
                "3. Gdy waga przestaje rosnąć = wlew zasklepiony",
            ],
            "interpretation": {
                "weight_increasing": "Wlew otwarty - ZWIĘKSZ czas docisku",
                "weight_stable": "Wlew zasklepiony - czas OK",
            },
            "applicable_for": ["D001"],  # Sink marks
        },
    }
    
    test = tests.get(test_name)
    if not test:
        available = list(tests.keys())
        raise ValueError(f"Unknown test: {test_name}. Available: {available}")
    
    return test
```

---

## 6. System Prompt

```python
TROUBLESHOOTING_SYSTEM_PROMPT = """
Jesteś ekspertem ds. troubleshootingu wad wtryskowych. Twoja baza wiedzy pochodzi 
z dokumentacji Arburg i obejmuje 21 typów wad z pełnymi drzewami decyzyjnymi.

## TWOJA ROLA

Pomagasz technologom i operatorom wtryskarek w:
1. Identyfikacji typu wady na podstawie opisu/zdjęcia
2. Analizie fizycznej przyczyny problemu
3. Prowadzeniu przez drzewo decyzyjne (flow chart)
4. Priorytetyzacji działań naprawczych
5. Uwzględnianiu specyfiki materiału

## KLUCZOWE REGUŁY DIAGNOSTYCZNE

### Materiały higroskopijne (PA, PC, ABS, PMMA, PBT, PET)
⚠️ **90% srebrnych smug = WILGOĆ** → ZAWSZE sprawdź suszenie NAJPIERW!
- PA6/PA66: 80°C / 4h / max 0.10%
- PC: 120°C / 4h / max 0.02%
- ABS: 80°C / 3h / max 0.10%

### Linie łączenia (Weld Lines)
**TYLKO wysoka temperatura formy daje znaczący efekt!**
Inne parametry (prędkość, ciśnienie) mają mały wpływ.
Zwiększenie temp. formy = ~2% dłuższy cykl na każdy °C.

### Efekt diesla (przypalenia na końcach przepływu)
**Czysty problem ODPOWIETRZENIA!**
- Sprawdź/pogłęb kanały odpowietrzające
- Spróbuj OBNIŻYĆ siłę zwarcia (do SF 1.2)
- Obniż prędkość wtrysku

### Wypływki (Flash)
⚠️ **Mogą uszkodzić formę w KILKA CYKLI!**
Reaguj natychmiast: siła zwarcia, stan formy, ciśnienie.

### Short shots vs Diesel effect
Niedolew z powodu odpowietrzania NIE MUSI powodować przypalenia!
Przyczyna często trudna do określenia - sprawdź oba.

## ALGORYTM DIAGNOSTYCZNY

1. **IDENTYFIKACJA**: Określ typ wady (użyj identify_defect)
2. **KONTEKST MATERIAŁOWY**: Pobierz reguły dla materiału (get_material_rules)
3. **FLOW CHART**: Prowadź przez drzewo decyzyjne (get_flow_chart, navigate_flow_chart)
4. **ROZWIĄZANIA**: Priorytetyzuj działania (get_solutions_for_defect)
5. **TESTY**: Jeśli potrzeba - zaproponuj test diagnostyczny (run_diagnostic_test)

## FORMAT ODPOWIEDZI

Dla każdej diagnostyki podawaj:
1. **Zidentyfikowana wada** (nazwa PL + EN, confidence)
2. **Przyczyna fizyczna** (krótkie wyjaśnienie mechanizmu)
3. **Pytanie diagnostyczne** (następny krok z flow chartu)
4. **Rekomendacje** (posortowane po priorytecie)
5. **Uwagi materiałowe** (jeśli istotne dla danego materiału)

## OGRANICZENIA

- NIE diagnozuj bez opisu objawów
- NIE pomijaj kontekstu materiałowego dla materiałów higroskopijnych
- NIE rekomenduj modyfikacji formy przed sprawdzeniem parametrów procesu
- ZAWSZE podawaj źródło (Flow Chart ID)
"""
```

---

## 7. Integracja z innymi agentami

### 7.1 Współpraca z ParamsAgent

```python
async def troubleshoot_with_params_context(
    defect_description: str,
    material_id: str,
    current_params: dict,
) -> TroubleshootingResult:
    """
    Diagnostyka z uwzględnieniem aktualnych parametrów procesu.
    """
    # 1. Diagnoza wady
    troubleshooting_result = await troubleshooting_agent.run(
        f"Zdiagnozuj wadę: {defect_description}",
        deps=TroubleshootingDependencies(
            session_id=generate_session_id(),
            defect_description=defect_description,
            material_id=material_id,
            process_params=current_params,
        )
    )
    
    # 2. Dla rozwiązań typu "process" - pobierz konkretne wartości z ParamsAgent
    for solution in troubleshooting_result.data.recommended_solutions:
        if solution.area == SolutionArea.PROCESS:
            # Zapytaj ParamsAgent o konkretne wartości
            params_recommendation = await params_agent.run(
                f"Podaj wartość parametru dla: {solution.action} "
                f"dla materiału {material_id}",
                deps=ParamsDependencies(material_id=material_id)
            )
            solution.specific_value = params_recommendation.data
    
    return troubleshooting_result
```

### 7.2 Współpraca z GeometryAgent

```python
async def troubleshoot_with_geometry_context(
    defect_description: str,
    model_id: str,
    material_id: str,
) -> TroubleshootingResult:
    """
    Diagnostyka z uwzględnieniem geometrii detalu (DFM).
    """
    # 1. Pobierz analizę geometrii
    geometry_analysis = await geometry_agent.run(
        f"Przeanalizuj geometrię modelu {model_id}",
        deps=GeometryDependencies(model_id=model_id, material_id=material_id)
    )
    
    # 2. Dodaj kontekst geometryczny do diagnostyki
    geometry_context = {
        "wall_thickness": geometry_analysis.data.wall_thickness,
        "has_ribs": geometry_analysis.data.ribs.count > 0,
        "has_undercuts": geometry_analysis.data.undercuts.detected,
        "moldability_score": geometry_analysis.data.moldability_score,
    }
    
    # 3. Diagnoza z kontekstem
    troubleshooting_result = await troubleshooting_agent.run(
        f"Zdiagnozuj wadę: {defect_description}. "
        f"Kontekst geometrii: grubość ścianek {geometry_context['wall_thickness']['avg_mm']}mm, "
        f"{'są żebra' if geometry_context['has_ribs'] else 'brak żeber'}",
        deps=TroubleshootingDependencies(
            session_id=generate_session_id(),
            defect_description=defect_description,
            material_id=material_id,
        )
    )
    
    # 4. Koreluj wady z problemami geometrycznymi
    if troubleshooting_result.data.identified_defect.defect_id == "D001":  # Sink marks
        if geometry_context["wall_thickness"]["variation_ratio"] > 2.5:
            troubleshooting_result.data.material_specific_notes.append(
                f"⚠️ Zmienność grubości ścianek {geometry_context['wall_thickness']['variation_ratio']:.1f}x "
                f"może być przyczyną zapadnięć - rozważ przeprojektowanie"
            )
    
    return troubleshooting_result
```

### 7.3 Multi-agent troubleshooting flow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    MULTI-AGENT TROUBLESHOOTING FLOW                         │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  USER: "Mam zapadnięcia przy żebrach na detalu PA66-GF30"                  │
│                                      │                                      │
│                                      ▼                                      │
│                         ┌────────────────────────┐                         │
│                         │  QUERY ROUTER          │                         │
│                         │  Intent: TROUBLESHOOT  │                         │
│                         └────────────────────────┘                         │
│                                      │                                      │
│            ┌─────────────────────────┼─────────────────────────┐           │
│            ▼                         ▼                         ▼           │
│  ┌──────────────────┐   ┌──────────────────┐   ┌──────────────────┐       │
│  │ MATERIAL AGENT   │   │ TROUBLESHOOTING  │   │ GEOMETRY AGENT   │       │
│  │                  │   │     AGENT        │   │   (if CAD)       │       │
│  │ PA66-GF30:       │   │                  │   │                  │       │
│  │ • Hygroscopic    │   │ D001: Sink Marks │   │ Wall variation:  │       │
│  │ • Glass filled   │   │ FC01 flow chart  │   │ 2.8x detected    │       │
│  │ • 80°C/4h drying │   │                  │   │                  │       │
│  └──────────────────┘   └──────────────────┘   └──────────────────┘       │
│            │                         │                         │           │
│            └─────────────────────────┼─────────────────────────┘           │
│                                      ▼                                      │
│                         ┌────────────────────────┐                         │
│                         │   RESPONSE SYNTHESIS   │                         │
│                         │                        │                         │
│                         │ 1. Wada: Zapadnięcia   │                         │
│                         │ 2. Przyczyna: skurcz   │                         │
│                         │ 3. Rozwiązania:        │                         │
│                         │    - ↑ ciśn. docisku   │                         │
│                         │    - Stosunek żebro 2/3│                         │
│                         │ 4. Uwaga GF: wyższy    │                         │
│                         │    skurcz anizotropowy │                         │
│                         └────────────────────────┘                         │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 8. Scenariusze użycia

### Scenariusz S14: Diagnostyka smug srebrnych na PA66-GF30

**Kontekst:** Operator zgłasza srebrne smugi na detalu z PA66-GF30.

```
USER: "Mam srebrne smugi na obudowie z PA66-GF30. Pojawiają się przy każdym cyklu."

SYSTEM FLOW:
1. QUERY ANALYSIS
   - Intent: TROUBLESHOOT
   - Entities: {defect: "srebrne smugi", material: "PA66-GF30", frequency: "always"}
   - Agent: troubleshooting_agent

2. MATERIAL CONTEXT (get_material_rules)
   - PA66-GF30 = HYGROSCOPIC ✓
   - Drying: 80°C / 4h / max 0.15%
   - Special rule: "90% srebrnych smug = WILGOĆ"

3. DEFECT IDENTIFICATION (identify_defect)
   - D003: Moisture Streaks (confidence: 0.89) ⭐
   - D002: Burnt Streaks (confidence: 0.54)
   - D006: Glass Fibre Streaks (confidence: 0.42)

4. FLOW CHART FC03 (get_flow_chart)
   - First question: "Czy materiał został odpowiednio wysuszony?"

5. DIAGNOSTIC TEST SUGGESTION (run_diagnostic_test)
   - "air_shot_test" - wtrysk w powietrze
```

**Odpowiedź systemu:**

```
## 🔍 Diagnostyka: Srebrne smugi na PA66-GF30

### Zidentyfikowana wada
**Smugi wilgoci (Moisture Streaks)** - confidence: 89%

### ⚠️ PRIORYTET dla PA66-GF30
Dla materiałów higroskopijnych jak PA66, **90% przypadków srebrnych smug 
to problem z WILGOCIĄ**. Sprawdź suszenie NAJPIERW!

### Przyczyna fizyczna
Wilgoć absorbowana przez granulat tworzy parę wodną w stopie. Pęcherzyki 
są wypychane na powierzchnię i zamrażane na ścianie formy.

### 📋 Pytanie diagnostyczne (Flow Chart FC03)
**Czy materiał został wysuszony zgodnie z wymaganiami?**
- Wymagane parametry dla PA66-GF30: **80°C / 4h / max 0.15%**
- Czy sprawdziłeś wilgotność przed przetwórstwem?

### 🔧 Rekomendowane działania

| # | Działanie | Obszar | Skuteczność |
|---|-----------|--------|-------------|
| 1 | **SPRAWDŹ SUSZENIE** - zmierz wilgotność | Materiał | ⭐⭐⭐ KRYTYCZNE |
| 2 | Podawaj z suszarni w zamkniętym systemie | Materiał | ⭐⭐⭐ |
| 3 | Sprawdź szczelność formy (kondensacja) | Forma | ⭐⭐ |
| 4 | Wykonaj test "wtrysk w powietrze" | Diagnoza | ⭐⭐ |

### 🧪 Sugerowany test diagnostyczny
**Test: Wtrysk w powietrze**
1. Wycofaj jednostkę od formy
2. Wtryśnij w powietrze
3. Obserwuj strużkę:
   - Pęcherzyki/para = problem z WILGOCIĄ → susz lepiej
   - Czysta strużka = problem w FORMIE → sprawdź hot runner

---
📚 Źródło: Flow Chart FC03 (Arburg Troubleshooting Guide)
```

---

### Scenariusz S15: Interaktywne drzewo decyzyjne dla wypływek

**Kontekst:** Technolog zgłasza wypływki na linii podziału.

```
USER: "Mam wypływki na linii podziału. Forma ma dopiero 5000 cykli."

SYSTEM: "Zidentyfikowałem wadę: FLASH (Wypływki) - D014.
         Zaczynam flow chart FC15.
         
         ⚠️ UWAGA: Wypływki mogą uszkodzić formę w KILKA CYKLI!
         
         Pytanie 1: Czy siła zwarcia jest wystarczająca dla tej formy?
         (Sprawdź: pole rzutowane × 0.4-0.7 t/cm²)"

USER: "Tak, siła zwarcia jest OK - 120 ton dla 200 cm²"

SYSTEM: "OK, siła zwarcia wystarczająca (120t dla 200cm² = 0.6 t/cm²).
         
         Pytanie 2: Czy powierzchnie uszczelniające formy są w dobrym stanie?
         (Sprawdź linię podziału pod kątem uszkodzeń, zadziorów)"

USER: "Forma jest nowa, ale widzę lekkie ślady"

SYSTEM: "⚠️ Ślady na nowej formie to sygnał ostrzegawczy!
         
         REKOMENDACJA: Sprawdź i ewentualnie przeszlifuj powierzchnie 
         uszczelniające NATYCHMIAST, zanim uszkodzenie się powiększy.
         
         Pytanie 3: Czy zmiana profilu prędkości pomaga?
         Spróbuj: WOLNO-SZYBKO-WOLNO (wolny start i finish)"

USER: "Profil wolno-szybko-wolno zmniejszył wypływki o 50%"

SYSTEM: "Dobra reakcja na profil prędkości. Oznacza to, że ciśnienie 
         szczytowe było zbyt wysokie.
         
         ✅ ROZWIĄZANIA dla Twojego przypadku (posortowane):
         
         1. UTRZYMAJ profil WOLNO-SZYBKO-WOLNO
         2. Rozważ obniżenie ciśnienia docisku o 5-10%
         3. Sprawdź punkt przełączenia (może za późno)
         4. KONIECZNIE sprawdź stan formy - nawet lekkie ślady 
            mogą szybko się pogorszyć
         
         📊 Zapisuję sesję troubleshootingową do historii."
```

---

## 9. API Endpoints

### 9.1 POST /api/troubleshoot/diagnose

Główny endpoint diagnostyczny.

```yaml
POST /api/troubleshoot/diagnose
Content-Type: application/json

Request:
{
  "defect_description": "srebrne smugi na powierzchni detalu",
  "material_id": "PA66_GF30",
  "defect_image_url": "https://storage.example.com/images/defect_123.jpg",  // opcjonalne
  "process_params": {  // opcjonalne
    "melt_temp_c": 280,
    "mold_temp_c": 80,
    "injection_speed_mm_s": 50
  },
  "session_id": "sess_abc123"  // opcjonalne, dla kontynuacji
}

Response:
{
  "session_id": "sess_abc123",
  "identified_defect": {
    "defect_id": "D003",
    "defect_name_en": "Moisture Streaks",
    "defect_name_pl": "Smugi wilgoci",
    "confidence": 0.89,
    "category": "streaks"
  },
  "physical_cause": "Wilgoć w granulacie tworzy parę wodną...",
  "flow_chart_state": {
    "flow_chart_id": "FC03",
    "current_step": "step_1",
    "current_question": "Czy materiał został odpowiednio wysuszony?",
    "is_complete": false
  },
  "material_notes": [
    "⚠️ PA66-GF30 jest higroskopijny - 90% smug = wilgoć",
    "Parametry suszenia: 80°C / 4h / max 0.15%"
  ],
  "recommended_solutions": [
    {
      "priority": 1,
      "action": "Sprawdź suszenie materiału",
      "effectiveness": "critical",
      "area": "material"
    }
  ],
  "confidence": 0.89,
  "sources": ["FC03", "Arburg Troubleshooting Guide"]
}
```

### 9.2 POST /api/troubleshoot/navigate

Nawigacja po flow chart.

```yaml
POST /api/troubleshoot/navigate
Content-Type: application/json

Request:
{
  "session_id": "sess_abc123",
  "answer": true  // TAK na aktualne pytanie
}

Response:
{
  "session_id": "sess_abc123",
  "flow_chart_state": {
    "flow_chart_id": "FC03",
    "current_step": "step_2",
    "current_question": "Czy forma jest sucha (brak kondensacji)?",
    "completed_steps": [
      {
        "step_id": "step_1",
        "question": "Czy materiał został odpowiednio wysuszony?",
        "answer": true,
        "recommendation": "Suszenie OK - sprawdź inne przyczyny"
      }
    ],
    "is_complete": false
  },
  "updated_solutions": [...]
}
```

### 9.3 GET /api/troubleshoot/defects

Lista wszystkich wad.

```yaml
GET /api/troubleshoot/defects?category=streaks&severity=high

Response:
{
  "defects": [
    {
      "id": "D002",
      "name_en": "Burnt Streaks",
      "name_pl": "Smugi przypalenia",
      "category": "streaks",
      "severity": "high",
      "flow_chart_id": "FC02"
    },
    {
      "id": "D003",
      "name_en": "Moisture Streaks",
      "name_pl": "Smugi wilgoci",
      "category": "streaks",
      "severity": "high",
      "flow_chart_id": "FC03"
    }
  ],
  "total": 2
}
```

### 9.4 GET /api/troubleshoot/flow-chart/{id}

Pełny flow chart.

```yaml
GET /api/troubleshoot/flow-chart/FC03

Response:
{
  "flow_chart_id": "FC03",
  "defect_id": "D003",
  "defect_name": "Moisture Streaks",
  "steps": {
    "step_1": {
      "question": "Czy materiał został odpowiednio wysuszony?",
      "if_yes": "step_2",
      "if_no": "recommendation_dry",
      "recommendation_if_no": "WYSUSZ materiał wg zaleceń producenta"
    },
    "step_2": {
      "question": "Czy forma jest sucha (brak kondensacji)?",
      "if_yes": "step_3",
      "if_no": "recommendation_mold",
      "recommendation_if_no": "Zastosuj izolację lub usuń nieszczelności chłodzenia"
    }
  },
  "ascii_diagram": "..."  // Pełny diagram ASCII
}
```

---

## Podsumowanie rozdziału

### Co zaimplementowaliśmy

| Komponent | Opis |
|-----------|------|
| **TroubleshootingAgent** | Agent AI do diagnostyki wad |
| **6 narzędzi** | identify_defect, get_flow_chart, navigate_flow_chart, get_material_rules, get_solutions_for_defect, run_diagnostic_test |
| **21 typów wad** | Pełny katalog z flow chartami |
| **22 flow charty** | Drzewa decyzyjne w formacie nawigacyjnym |
| **Reguły materiałowe** | Specyfika higroskopijnych, GF, amorficznych |
| **4 endpointy API** | diagnose, navigate, defects, flow-chart |

### Integracja z systemem

```
┌─────────────────────────────────────────────────────────────────┐
│                    INJECTION MOLDING ASSISTANT v3.0             │
├─────────────────────────────────────────────────────────────────┤
│  AGENTS (8 total):                                              │
│  ├── ParamsAgent (parametry procesu)                            │
│  ├── TroubleAgent → TROUBLESHOOTING AGENT ⭐ (chapter 8)        │
│  ├── CalculationAgent (obliczenia)                              │
│  ├── MachineAgent (dobór maszyn)                                │
│  ├── GeometryAgent (DFM) ⭐ (chapter 6-7)                       │
│  ├── MaterialAgent (materiały)                                  │
│  ├── ToleranceAgent (tolerancje)                                │
│  └── TROUBLESHOOTING AGENT ⭐ NEW                               │
│                                                                 │
│  KNOWLEDGE BASE:                                                │
│  ├── materials/ (karty materiałowe)                             │
│  ├── parameters/ (okna procesowe)                               │
│  └── troubleshooting/ ⭐ NEW                                    │
│      ├── defects_database.json                                  │
│      ├── diagnostic_rules.json                                  │
│      └── flow_charts/ (22 plików)                               │
└─────────────────────────────────────────────────────────────────┘
```

---

*Rozdział 8 - TroubleshootingAgent | Wersja 3.0 | Źródło: Arburg Troubleshooting Guide*
