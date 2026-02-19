# Rozdział 6: Implementacja Agentów Specjalistycznych

## 🎯 Cel modułu

Moduł agentów to **warstwa inteligencji** systemu RAG. Wykorzystuje Pydantic AI do tworzenia wyspecjalizowanych agentów, które rozumieją domenę wtrysku, wykonują obliczenia inżynierskie i generują kontekstowe odpowiedzi z weryfikacją Self-RAG.

---

## 📊 Architektura agentów

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         AGENTS ARCHITECTURE v3.0                             │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                        ORCHESTRATOR                                  │   │
│  │  ┌───────────────────────────────────────────────────────────────┐  │   │
│  │  │                    Query Router                                │  │   │
│  │  │  • Intent classification (7 intents incl. GEOMETRY)           │  │   │
│  │  │  • Entity extraction                                           │  │   │
│  │  │  • Agent selection                                             │  │   │
│  │  └───────────────────────────────────────────────────────────────┘  │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                   │                                         │
│       ┌───────────────────────────┼───────────────────────┐                │
│       │           │               │               │       │                │
│       ▼           ▼               ▼               ▼       ▼                │
│  ┌─────────┐ ┌─────────┐ ┌─────────────┐ ┌─────────┐ ┌─────────────┐      │
│  │ Params  │ │ Trouble │ │ Calculation │ │ Machine │ │  GEOMETRY   │      │
│  │  Agent  │ │  Agent  │ │    Agent    │ │  Agent  │ │   AGENT     │      │
│  │         │ │         │ │             │ │         │ │   (NEW)     │      │
│  │• Mats   │ │• Defect │ │• Formula    │ │• Select │ │• Wall thick │      │
│  │• Process│ │• Cause  │ │• Validate   │ │• Compare│ │• Draft angle│      │
│  │• Drying │ │• Solve  │ │• Units      │ │• Specs  │ │• Undercuts  │      │
│  └─────────┘ └─────────┘ └─────────────┘ └─────────┘ │• Proj. area │      │
│       │           │               │               │   │• DFM assess │      │
│       │           │               │               │   └─────────────┘      │
│       │           │               │               │           │            │
│       └───────────┴───────────────┴───────────────┴───────────┘            │
│                                   │                                         │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                      SELF-RAG LAYER                                  │   │
│  │  ┌─────────────────────────┐  ┌─────────────────────────┐           │   │
│  │  │    ISREL Checker        │  │    ISSUP Verifier       │           │   │
│  │  │  (Context Relevance)    │  │  (Answer Support)       │           │   │
│  │  └─────────────────────────┘  └─────────────────────────┘           │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                    CAD PROCESSING LAYER (for GeometryAgent)         │   │
│  │  ┌────────────────┐  ┌────────────────┐  ┌────────────────────┐    │   │
│  │  │  pythonocc     │  │    trimesh     │  │  Geometry Analyzers │    │   │
│  │  │  STEP/IGES     │  │      STL       │  │  Wall/Draft/Area   │    │   │
│  │  └────────────────┘  └────────────────┘  └────────────────────┘    │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 🛠️ Implementacja z Pydantic AI

### Konfiguracja bazowa

```python
# src/agents/__init__.py

"""
Agenci specjalistyczni dla systemu RAG wtrysku.
Wykorzystują Pydantic AI dla type-safe interakcji z LLM.
"""

from pydantic_ai import Agent, RunContext
from pydantic_ai.models.openai import OpenAIModel
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from enum import Enum

# Modele LLM
GPT4O = OpenAIModel('gpt-4o')
GPT4O_MINI = OpenAIModel('gpt-4o-mini')


class QueryIntent(str, Enum):
    """Intencje zapytań użytkownika."""
    PARAMETERS = "parameters"           # Pytanie o parametry przetwórstwa
    TROUBLESHOOTING = "troubleshooting" # Diagnostyka wad
    CALCULATION = "calculation"         # Obliczenia inżynierskie
    MATERIAL = "material"               # Informacje o materiale
    MACHINE = "machine"                 # Dobór/informacje o maszynie
    TOLERANCE = "tolerance"             # Tolerancje i wymiary
    GEOMETRY = "geometry"               # Analiza geometrii CAD (DFM)
    GENERAL = "general"                 # Ogólne pytanie


class ExtractedEntities(BaseModel):
    """Wyekstrahowane encje z zapytania."""
    material: Optional[str] = Field(default=None, description="Kod materiału (PA66, ABS...)")
    defect: Optional[str] = Field(default=None, description="Nazwa wady")
    dimension_mm: Optional[float] = Field(default=None, description="Wymiar w mm")
    wall_thickness_mm: Optional[float] = Field(default=None, description="Grubość ścianki")
    temperature_C: Optional[float] = Field(default=None, description="Temperatura")
    pressure_bar: Optional[float] = Field(default=None, description="Ciśnienie")
    clamping_force_ton: Optional[float] = Field(default=None, description="Siła zwarcia")
    shot_volume_cm3: Optional[float] = Field(default=None, description="Objętość wtrysku")
    machine_model: Optional[str] = Field(default=None, description="Model wtryskarki")


class QueryAnalysis(BaseModel):
    """Wynik analizy zapytania."""
    intent: QueryIntent
    entities: ExtractedEntities
    confidence: float = Field(ge=0, le=1)
    requires_retrieval: bool
    suggested_agent: str
```

---

### Query Analyzer Agent

```python
# src/agents/query_analyzer.py

"""
Agent analizy zapytań.
Klasyfikuje intencję i ekstrahuje encje z zapytania użytkownika.
"""

from pydantic_ai import Agent, RunContext
from pydantic import BaseModel, Field
from typing import List, Optional
from . import GPT4O_MINI, QueryIntent, ExtractedEntities, QueryAnalysis


# Definiujemy agenta analizy
query_analyzer = Agent(
    GPT4O_MINI,
    result_type=QueryAnalysis,
    system_prompt="""
Jesteś ekspertem w analizie zapytań dotyczących wtryskiwania tworzyw sztucznych.

Twoje zadanie:
1. Określ intencję zapytania (parameters, troubleshooting, calculation, material, machine, tolerance, general)
2. Wyekstrahuj encje (materiał, wadę, wymiary, temperatury, ciśnienia, etc.)
3. Oceń pewność klasyfikacji (0-1)
4. Zdecyduj czy potrzebne jest retrieval z bazy wiedzy

WSKAZÓWKI KLASYFIKACJI:

PARAMETERS - pytania o parametry przetwórstwa:
- "Jakie parametry dla PA66?"
- "Jaka temperatura wtrysku dla PC?"
- "Jak suszyć ABS?"

TROUBLESHOOTING - diagnostyka wad:
- "Dlaczego mam srebrne smugi?"
- "Część się wypacza"
- "Problem z niedolewami"

CALCULATION - obliczenia inżynierskie:
- "Oblicz siłę zwarcia"
- "Jaki czas chłodzenia?"
- "Jaka tolerancja dla 100mm?"

MATERIAL - informacje o materiale:
- "Właściwości PA66-GF30"
- "Porównaj PC i ABS"
- "Jaki skurcz ma POM?"

MACHINE - dobór/info o maszynach:
- "Jaka wtryskarka do 200 ton?"
- "Porównaj ENGEL i Haitian"
- "Specyfikacja victory 200"

TOLERANCE - tolerancje i wymiary:
- "Tolerancja dla ABS 50mm"
- "Wymagania GD&T"
- "DIN 16742 dla PP"

Zawsze ekstrahuj wszystkie dostępne encje numeryczne i tekstowe z zapytania.
"""
)


@query_analyzer.tool
async def get_material_synonyms(ctx: RunContext[None], material_query: str) -> List[str]:
    """Zwraca synonimy i warianty nazw materiałów."""
    SYNONYMS = {
        "nylon": ["PA6", "PA66", "PA"],
        "poliamid": ["PA6", "PA66", "PA"],
        "poliwęglan": ["PC"],
        "lexan": ["PC"],
        "makrolon": ["PC"],
        "delrin": ["POM"],
        "acetal": ["POM"],
        "abs": ["ABS"],
        "polipropylen": ["PP"],
        "polietylen": ["PE", "HDPE", "LDPE"]
    }
    
    query_lower = material_query.lower()
    for key, values in SYNONYMS.items():
        if key in query_lower:
            return values
    return []


@query_analyzer.tool
async def get_defect_synonyms(ctx: RunContext[None], defect_query: str) -> List[str]:
    """Zwraca synonimy nazw wad."""
    DEFECT_SYNONYMS = {
        "srebrne smugi": ["silver_streaks", "splay"],
        "splay": ["silver_streaks", "srebrne_smugi"],
        "przypalenia": ["burn_marks", "diesel"],
        "wypaczenie": ["warpage", "deformacja"],
        "warpage": ["wypaczenie", "deformacja"],
        "zapadnięcie": ["sink_marks", "wciąg"],
        "sink": ["sink_marks", "zapadnięcie"],
        "niedolew": ["short_shot", "niepełne_wypełnienie"],
        "wypływka": ["flash", "grat"],
        "linia łączenia": ["weld_line", "knit_line"]
    }
    
    query_lower = defect_query.lower()
    for key, values in DEFECT_SYNONYMS.items():
        if key in query_lower:
            return values
    return []


async def analyze_query(user_query: str) -> QueryAnalysis:
    """Analizuje zapytanie użytkownika."""
    result = await query_analyzer.run(user_query)
    return result.data
```

---

### Parameters Agent

```python
# src/agents/parameters_agent.py

"""
Agent parametrów przetwórstwa.
Dostarcza parametry wtrysku, suszenia i temperatury dla materiałów.
"""

from pydantic_ai import Agent, RunContext
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from dataclasses import dataclass

from . import GPT4O
from ..knowledge.materials_kb import (
    get_material_data, 
    format_material_for_rag,
    COMPREHENSIVE_MATERIALS_DATABASE
)


@dataclass
class ParametersContext:
    """Kontekst dla agenta parametrów."""
    material: Optional[str] = None
    retrieved_chunks: List[str] = None
    user_context: Dict[str, Any] = None


class DryingParameters(BaseModel):
    """Parametry suszenia."""
    required: bool
    temperature_C: Optional[int] = None
    time_hours: Optional[float] = None
    max_moisture_percent: Optional[float] = None
    dryer_type: str = "dehumidifying"
    warnings: List[str] = Field(default_factory=list)


class ProcessingParameters(BaseModel):
    """Kompletne parametry przetwórstwa."""
    material: str
    
    # Temperatury
    melt_temp_min_C: int
    melt_temp_max_C: int
    melt_temp_optimal_C: int
    mold_temp_min_C: int
    mold_temp_max_C: int
    mold_temp_optimal_C: int
    
    # Wtrysk
    injection_pressure_bar_min: int
    injection_pressure_bar_max: int
    injection_speed: str
    
    # Docisk
    holding_pressure_percent: int = Field(default=70)
    holding_time_note: str = ""
    
    # Suszenie
    drying: DryingParameters
    
    # Skurcz
    shrinkage_percent: str
    shrinkage_notes: List[str] = Field(default_factory=list)
    
    # Dodatkowe
    back_pressure_bar: int = 50
    screw_speed_note: str = ""
    
    # Ostrzeżenia
    warnings: List[str] = Field(default_factory=list)
    tips: List[str] = Field(default_factory=list)
    
    # Źródła
    sources: List[str] = Field(default_factory=list)
    confidence: float = Field(ge=0, le=1)


# Definiujemy agenta
parameters_agent = Agent(
    GPT4O,
    result_type=ProcessingParameters,
    deps_type=ParametersContext,
    system_prompt="""
Jesteś ekspertem ds. przetwórstwa tworzyw sztucznych z 20-letnim doświadczeniem.

Twoje zadanie to dostarczenie KOMPLETNYCH i DOKŁADNYCH parametrów przetwórstwa
dla żądanego materiału. Korzystaj z dostarczonych danych z bazy wiedzy.

ZASADY:
1. ZAWSZE podawaj zakresy temperatur (min-max-optimal)
2. ZAWSZE sprawdzaj wymagania suszenia - to KRYTYCZNE dla higroskopijnych
3. Uwzględniaj specyfikę materiału (amorficzny vs semikrystaliczny)
4. Dla materiałów z GF dodawaj ostrzeżenia o anizotropii
5. Podawaj praktyczne wskazówki z doświadczenia

STRUKTURA ODPOWIEDZI:
- Temperatura stopu: zakres i optymalna
- Temperatura formy: zakres i optymalna
- Ciśnienie wtrysku: zakres
- Prędkość wtrysku: slow/medium/fast z uzasadnieniem
- Suszenie: ZAWSZE jeśli materiał higroskopijny
- Skurcz: wartości z kierunkowością jeśli anizotropowy
- Ostrzeżenia: kluczowe problemy dla tego materiału
- Tips: praktyczne wskazówki

Zawsze podawaj źródła informacji i confidence score (0-1).
"""
)


@parameters_agent.tool
async def get_material_from_database(
    ctx: RunContext[ParametersContext], 
    material_code: str
) -> Dict[str, Any]:
    """Pobiera dane materiału z bazy wiedzy."""
    data = get_material_data(material_code.upper())
    if data:
        return data
    
    # Próba fuzzy match
    material_upper = material_code.upper().replace("-", "_").replace(" ", "_")
    for mat_id in COMPREHENSIVE_MATERIALS_DATABASE.keys():
        if material_upper in mat_id or mat_id in material_upper:
            return COMPREHENSIVE_MATERIALS_DATABASE[mat_id]
    
    return {"error": f"Materiał {material_code} nie znaleziony w bazie"}


@parameters_agent.tool
async def get_drying_requirements(
    ctx: RunContext[ParametersContext], 
    material_code: str
) -> Dict[str, Any]:
    """Pobiera wymagania suszenia dla materiału."""
    data = get_material_data(material_code.upper())
    if data and "drying" in data:
        return data["drying"]
    
    # Default dla nieznanych materiałów
    return {
        "required": True,  # Bezpieczne założenie
        "temp_C": 80,
        "time_hours": 4,
        "max_moisture_percent": 0.1,
        "note": "Dane domyślne - zweryfikuj z kartą materiałową"
    }


@parameters_agent.tool
async def get_shrinkage_data(
    ctx: RunContext[ParametersContext], 
    material_code: str
) -> Dict[str, Any]:
    """Pobiera dane skurczowe materiału."""
    data = get_material_data(material_code.upper())
    if data and "shrinkage" in data:
        return data["shrinkage"]
    
    return {"error": "Brak danych skurczowych"}


@parameters_agent.tool
async def check_material_warnings(
    ctx: RunContext[ParametersContext], 
    material_code: str
) -> List[str]:
    """Pobiera ostrzeżenia dla materiału."""
    data = get_material_data(material_code.upper())
    if data:
        return data.get("warnings", [])
    return []


async def get_processing_parameters(
    material: str, 
    context: Dict[str, Any] = None
) -> ProcessingParameters:
    """Pobiera parametry przetwórstwa dla materiału."""
    ctx = ParametersContext(
        material=material,
        user_context=context
    )
    
    result = await parameters_agent.run(
        f"Podaj kompletne parametry przetwórstwa dla materiału: {material}",
        deps=ctx
    )
    
    return result.data
```

---

### Troubleshooting Agent

```python
# src/agents/troubleshooting_agent.py

"""
Agent diagnostyki wad wtryskowych.
Analizuje problemy i proponuje rozwiązania.
"""

from pydantic_ai import Agent, RunContext
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from dataclasses import dataclass
from enum import Enum

from . import GPT4O
from ..knowledge.defects_kb import (
    get_defect, 
    search_defects,
    get_diagnostic_tree,
    ALL_DEFECTS
)


class RiskLevel(str, Enum):
    """Poziom ryzyka problemu."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class DiagnosticQuestion(BaseModel):
    """Pytanie diagnostyczne."""
    question: str
    purpose: str
    if_yes: str
    if_no: str


class CauseAnalysis(BaseModel):
    """Analiza przyczyny."""
    cause: str
    probability_percent: int = Field(ge=0, le=100)
    category: str  # material, process, mold, machine
    how_to_verify: str
    solutions: List[str]


class TroubleshootingResult(BaseModel):
    """Wynik diagnostyki."""
    defect_identified: str
    defect_description: str
    risk_level: RiskLevel
    
    # Przyczyny
    probable_causes: List[CauseAnalysis]
    
    # Diagnostyka
    diagnostic_questions: List[DiagnosticQuestion]
    quick_test: Optional[str] = None
    
    # Rozwiązania
    quick_wins: List[str]
    long_term_solutions: List[str]
    
    # Prewencja
    prevention_tips: List[str]
    
    # Meta
    confidence: float = Field(ge=0, le=1)
    sources: List[str] = Field(default_factory=list)
    related_defects: List[str] = Field(default_factory=list)


@dataclass
class TroubleshootingContext:
    """Kontekst dla diagnostyki."""
    material: Optional[str] = None
    defect_name: Optional[str] = None
    symptoms: List[str] = None
    machine_info: Optional[str] = None
    process_params: Dict[str, Any] = None


# Definiujemy agenta
troubleshooting_agent = Agent(
    GPT4O,
    result_type=TroubleshootingResult,
    deps_type=TroubleshootingContext,
    system_prompt="""
Jesteś ekspertem-diagnostą wtrysku z 25-letnim doświadczeniem w rozwiązywaniu 
problemów produkcyjnych. Twoi klienci to technolodzy wtrysku szukający 
PRAKTYCZNYCH, SPRAWDZONYCH rozwiązań.

METODOLOGIA DIAGNOSTYKI:
1. ZIDENTYFIKUJ wadę na podstawie opisu
2. OKREŚL prawdopodobne przyczyny z wagami %
3. ZAPROPONUJ pytania diagnostyczne (drzewo decyzyjne)
4. PODAJ quick wins (szybkie rozwiązania do wypróbowania)
5. PODAJ rozwiązania długoterminowe
6. DODAJ wskazówki prewencyjne

ZASADY:
- Przyczyny sortuj od najbardziej prawdopodobnych
- Rozwiązania od najprostszych do najtrudniejszych
- Quick wins to rzeczy do wypróbowania w <5 minut
- Dla materiałów GF zawsze sprawdzaj anizotropię
- Dla materiałów higroskopijnych zawsze sprawdzaj suszenie
- Bądź KONKRETNY - podawaj wartości, nie ogólniki

PRZYKŁAD ZŁEJ ODPOWIEDZI:
"Zwiększ temperaturę formy" ❌

PRZYKŁAD DOBREJ ODPOWIEDZI:
"Zwiększ temperaturę formy o 15-20°C (z 60°C do 75-80°C) - 
część powinna się giąć w stronę cieplejszej połówki" ✓

Zawsze uwzględniaj kontekst materiału jeśli podany.
"""
)


@troubleshooting_agent.tool
async def identify_defect(
    ctx: RunContext[TroubleshootingContext], 
    description: str
) -> Dict[str, Any]:
    """Identyfikuje wadę na podstawie opisu."""
    # Wyszukaj w bazie
    matches = search_defects(query=description)
    
    if matches:
        defect_id = matches[0]["defect_id"]
        defect = get_defect(defect_id)
        return {
            "defect_id": defect_id,
            "name_pl": defect["name_pl"],
            "name_en": defect["name_en"],
            "category": defect["category"],
            "severity": defect["severity"],
            "description": defect["description_pl"]
        }
    
    return {"error": "Nie zidentyfikowano wady", "description": description}


@troubleshooting_agent.tool
async def get_defect_causes(
    ctx: RunContext[TroubleshootingContext], 
    defect_id: str
) -> List[Dict[str, Any]]:
    """Pobiera przyczyny wady z wagami."""
    defect = get_defect(defect_id)
    if defect:
        return defect.get("causes", [])
    return []


@troubleshooting_agent.tool
async def get_diagnostic_steps(
    ctx: RunContext[TroubleshootingContext], 
    defect_id: str
) -> List[Dict[str, Any]]:
    """Pobiera kroki diagnostyczne."""
    return get_diagnostic_tree(defect_id)


@troubleshooting_agent.tool
async def get_material_specific_causes(
    ctx: RunContext[TroubleshootingContext], 
    defect_id: str,
    material: str
) -> List[Dict[str, Any]]:
    """Pobiera przyczyny specyficzne dla materiału."""
    defect = get_defect(defect_id)
    if not defect:
        return []
    
    causes = defect.get("causes", [])
    material_upper = material.upper()
    
    # Modyfikuj wagi dla materiału
    adjusted_causes = []
    for cause in causes:
        adjusted = cause.copy()
        
        # Higroskopijne materiały - wilgoć ważniejsza
        if "moisture" in cause.get("cause_id", "").lower():
            if material_upper in ["PA6", "PA66", "PC", "PBT", "PET"]:
                adjusted["probability_percent"] = min(70, cause["probability_percent"] + 20)
        
        # Materiały GF - anizotropia ważniejsza dla warpage
        if "fiber" in cause.get("cause_id", "").lower() or "orientation" in cause.get("description_pl", "").lower():
            if "GF" in material_upper:
                adjusted["probability_percent"] = min(60, cause["probability_percent"] + 25)
        
        adjusted_causes.append(adjusted)
    
    # Sortuj po prawdopodobieństwie
    adjusted_causes.sort(key=lambda x: x["probability_percent"], reverse=True)
    
    return adjusted_causes


@troubleshooting_agent.tool
async def get_quick_wins(
    ctx: RunContext[TroubleshootingContext], 
    defect_id: str
) -> List[str]:
    """Pobiera szybkie rozwiązania."""
    defect = get_defect(defect_id)
    if defect:
        return defect.get("quick_wins", [])
    return []


async def diagnose_problem(
    problem_description: str,
    material: Optional[str] = None,
    additional_context: Dict[str, Any] = None
) -> TroubleshootingResult:
    """Diagnozuje problem wtryskowy."""
    ctx = TroubleshootingContext(
        material=material,
        symptoms=[problem_description],
        process_params=additional_context
    )
    
    prompt = f"Zdiagnozuj problem: {problem_description}"
    if material:
        prompt += f"\nMateriał: {material}"
    if additional_context:
        prompt += f"\nDodatkowy kontekst: {additional_context}"
    
    result = await troubleshooting_agent.run(prompt, deps=ctx)
    
    return result.data
```

---

### Calculation Agent

```python
# src/agents/calculation_agent.py

"""
Agent obliczeń inżynierskich.
Wykonuje obliczenia z pakietu mold_engineering_knowledge.
"""

from pydantic_ai import Agent, RunContext
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any, Union
from dataclasses import dataclass

from . import GPT4O
from ..knowledge.formulas_kb import (
    get_formula, 
    search_formulas,
    ALL_FORMULAS
)


class CalculationInput(BaseModel):
    """Parametry wejściowe obliczeń."""
    formula_id: str
    parameters: Dict[str, float]
    units: Dict[str, str] = Field(default_factory=dict)


class CalculationResult(BaseModel):
    """Wynik obliczeń."""
    formula_id: str
    formula_name: str
    
    # Dane wejściowe
    inputs: Dict[str, Any]
    
    # Wyniki
    result_value: float
    result_unit: str
    result_formatted: str
    
    # Walidacja
    is_valid: bool
    validation_notes: List[str] = Field(default_factory=list)
    
    # Kontekst
    typical_range: str
    assessment: str  # "OK", "LOW", "HIGH", "OUT_OF_RANGE"
    
    # Rekomendacje
    recommendations: List[str] = Field(default_factory=list)
    
    # Related
    related_calculations: List[str] = Field(default_factory=list)
    
    # Meta
    formula_latex: str
    calculation_steps: str


class MultiCalculationResult(BaseModel):
    """Wynik wielu obliczeń."""
    calculations: List[CalculationResult]
    summary: str
    overall_assessment: str


@dataclass
class CalculationContext:
    """Kontekst dla obliczeń."""
    material: Optional[str] = None
    part_info: Dict[str, Any] = None


# Definiujemy agenta
calculation_agent = Agent(
    GPT4O,
    result_type=Union[CalculationResult, MultiCalculationResult],
    deps_type=CalculationContext,
    system_prompt="""
Jesteś inżynierem-kalkulatorem specjalizującym się w obliczeniach 
dla wtryskiwania tworzyw sztucznych.

Twoje zadania:
1. ZIDENTYFIKUJ odpowiednią formułę dla zapytania
2. WYEKSTRAHUJ parametry z kontekstu lub poproś o brakujące
3. WYKONAJ obliczenia z walidacją jednostek
4. OCEŃ wynik w kontekście typowych wartości
5. PODAJ rekomendacje na podstawie wyniku

ZASADY:
- Zawsze waliduj jednostki przed obliczeniem
- Podawaj kroki obliczeń
- Oceniaj wynik: OK / LOW / HIGH / OUT_OF_RANGE
- Dla wartości granicznych podawaj ostrzeżenia
- Sugeruj powiązane obliczenia

DOSTĘPNE FORMUŁY:
- Siła zwarcia (F004, F005)
- Czas chłodzenia (F011, F012)
- Średnica przewężki (F016)
- Szybkość ścinania (F019)
- Skurcz liniowy (F022)
- Sink marks (F024)
- Czas cyklu (F031)
- Tolerancje (F037)

Zawsze używaj narzędzi do wykonania obliczeń - nie obliczaj ręcznie!
"""
)


@calculation_agent.tool
async def calculate_clamping_force(
    ctx: RunContext[CalculationContext],
    projected_area_cm2: float,
    cavity_pressure_bar: float,
    safety_factor: float = 1.1,
    num_cavities: int = 1
) -> Dict[str, Any]:
    """Oblicza siłę zwarcia."""
    # Import funkcji z pakietu
    from mold_engineering_knowledge import calculate_clamping_force as calc_cf
    
    result = calc_cf(
        projected_area_cm2=projected_area_cm2,
        average_cavity_pressure_MPa=cavity_pressure_bar / 10,
        safety_factor=safety_factor,
        num_cavities=num_cavities
    )
    
    return {
        "clamping_force_kN": result.clamping_force_kN,
        "clamping_force_ton": result.clamping_force_kN / 9.81,
        "formula": "F = A × P × SF × n",
        "inputs": {
            "projected_area_cm2": projected_area_cm2,
            "cavity_pressure_bar": cavity_pressure_bar,
            "safety_factor": safety_factor,
            "num_cavities": num_cavities
        }
    }


@calculation_agent.tool
async def calculate_cooling_time(
    ctx: RunContext[CalculationContext],
    wall_thickness_mm: float,
    melt_temp_C: float,
    mold_temp_C: float,
    ejection_temp_C: float,
    material: str = None
) -> Dict[str, Any]:
    """Oblicza czas chłodzenia."""
    from mold_engineering_knowledge import calculate_cooling_time_menges
    
    result = calculate_cooling_time_menges(
        wall_thickness_mm=wall_thickness_mm,
        melt_temperature_C=melt_temp_C,
        mold_temperature_C=mold_temp_C,
        ejection_temperature_C=ejection_temp_C,
        material=material
    )
    
    return {
        "cooling_time_s": result.cooling_time_s,
        "formula": "t = (s²/π²α) × ln(4/π × (Tm-Tw)/(Te-Tw))",
        "inputs": {
            "wall_thickness_mm": wall_thickness_mm,
            "melt_temp_C": melt_temp_C,
            "mold_temp_C": mold_temp_C,
            "ejection_temp_C": ejection_temp_C
        }
    }


@calculation_agent.tool
async def calculate_tolerance(
    ctx: RunContext[CalculationContext],
    dimension_mm: float,
    material: str,
    dimension_type: str = "B",
    series: int = 1
) -> Dict[str, Any]:
    """Oblicza tolerancję wg DIN 16742."""
    from mold_engineering_knowledge import calculate_tolerance
    
    result = calculate_tolerance(
        dimension_mm=dimension_mm,
        material=material,
        dimension_type=dimension_type,
        series=series
    )
    
    return {
        "tolerance_mm": result.tolerance_band_mm,
        "upper_dev_mm": result.upper_deviation_mm,
        "lower_dev_mm": result.lower_deviation_mm,
        "tolerance_group": result.tolerance_grade,
        "formatted": f"±{result.tolerance_band_mm/2:.2f} mm",
        "standard": "DIN 16742 / ISO 20457"
    }


@calculation_agent.tool
async def calculate_shear_rate(
    ctx: RunContext[CalculationContext],
    flow_rate_cm3_s: float,
    gate_diameter_mm: float
) -> Dict[str, Any]:
    """Oblicza szybkość ścinania w przewężce."""
    import math
    
    d = gate_diameter_mm / 10  # mm to cm
    Q = flow_rate_cm3_s
    
    shear_rate = (32 * Q) / (math.pi * d**3)
    
    # Ocena
    if shear_rate < 20000:
        assessment = "LOW - można przyspieszyć"
    elif shear_rate < 40000:
        assessment = "OPTIMAL"
    elif shear_rate < 60000:
        assessment = "HIGH - monitoruj"
    else:
        assessment = "CRITICAL - ryzyko degradacji!"
    
    return {
        "shear_rate_1_s": shear_rate,
        "assessment": assessment,
        "formula": "γ̇ = 32Q / (π × d³)",
        "typical_limits": {
            "PP_PE": 100000,
            "ABS": 50000,
            "PC": 40000,
            "PA": 60000
        }
    }


@calculation_agent.tool
async def get_formula_info(
    ctx: RunContext[CalculationContext],
    formula_id: str
) -> Dict[str, Any]:
    """Pobiera informacje o formule."""
    formula = get_formula(formula_id)
    if formula:
        return {
            "name": formula["name_pl"],
            "formula": formula["formula_text"],
            "inputs": [p["name"] for p in formula["input_parameters"]],
            "output": formula["output"]["name"],
            "typical_range": formula["output"]["typical_range"]
        }
    return {"error": f"Formuła {formula_id} nie znaleziona"}


async def perform_calculation(
    calculation_request: str,
    parameters: Dict[str, float] = None,
    material: str = None
) -> CalculationResult:
    """Wykonuje obliczenia na podstawie zapytania."""
    ctx = CalculationContext(
        material=material,
        part_info=parameters
    )
    
    prompt = f"Wykonaj obliczenie: {calculation_request}"
    if parameters:
        prompt += f"\nParametry: {parameters}"
    if material:
        prompt += f"\nMateriał: {material}"
    
    result = await calculation_agent.run(prompt, deps=ctx)
    
    return result.data
```

---

### Self-RAG Verification

```python
# src/agents/self_rag.py

"""
Moduły weryfikacji Self-RAG.
ISREL - sprawdza relevance kontekstu
ISSUP - sprawdza czy odpowiedź jest poparta kontekstem
"""

from pydantic_ai import Agent, RunContext
from pydantic import BaseModel, Field
from typing import List, Dict, Any
from . import GPT4O_MINI


class RelevanceCheck(BaseModel):
    """Wynik sprawdzenia relevance (ISREL)."""
    is_relevant: bool
    relevance_score: float = Field(ge=0, le=1)
    missing_information: List[str] = Field(default_factory=list)
    suggested_queries: List[str] = Field(default_factory=list)
    explanation: str


class SupportCheck(BaseModel):
    """Wynik sprawdzenia support (ISSUP)."""
    is_supported: bool
    support_score: float = Field(ge=0, le=1)
    supported_claims: List[str] = Field(default_factory=list)
    unsupported_claims: List[str] = Field(default_factory=list)
    hallucination_risk: str  # "none", "low", "medium", "high"
    explanation: str


# ISREL Agent
isrel_agent = Agent(
    GPT4O_MINI,
    result_type=RelevanceCheck,
    system_prompt="""
Jesteś weryfikatorem relevance kontekstu dla systemu RAG.

Twoje zadanie: Oceń czy pobrany kontekst jest WYSTARCZAJĄCY 
do odpowiedzi na pytanie użytkownika.

KRYTERIA OCENY:
1. Czy kontekst zawiera bezpośrednią odpowiedź?
2. Czy wszystkie kluczowe aspekty pytania są pokryte?
3. Czy brakuje istotnych informacji?

SCORING:
- 0.0-0.3: Kontekst nieistotny
- 0.3-0.5: Częściowo istotny, brakuje kluczowych info
- 0.5-0.7: Istotny, ale niepełny
- 0.7-0.9: Dobry, większość info dostępna
- 0.9-1.0: Doskonały, pełne pokrycie

Jeśli brakuje informacji, zasugeruj dodatkowe zapytania.
"""
)


# ISSUP Agent  
issup_agent = Agent(
    GPT4O_MINI,
    result_type=SupportCheck,
    system_prompt="""
Jesteś weryfikatorem odpowiedzi dla systemu RAG.

Twoje zadanie: Sprawdź czy KAŻDE twierdzenie w odpowiedzi 
jest poparte dostarczonym kontekstem.

ZASADY:
1. Przeanalizuj każde konkretne twierdzenie (liczby, fakty, zalecenia)
2. Sprawdź czy ma źródło w kontekście
3. Oznacz twierdzenia bez źródła jako "unsupported"
4. Oceń ryzyko halucynacji

HALLUCINATION RISK:
- none: Wszystko poparte
- low: <10% niepoparte, ale ogólnie znane
- medium: 10-30% niepoparte
- high: >30% niepoparte lub konkretne liczby bez źródła

Dla parametrów technicznych (temperatury, ciśnienia, czasy) 
BEZ ŹRÓDŁA oznacz zawsze jako unsupported!
"""
)


async def check_relevance(
    query: str, 
    context: List[str]
) -> RelevanceCheck:
    """Sprawdza relevance kontekstu (ISREL)."""
    prompt = f"""
Pytanie użytkownika: {query}

Pobrany kontekst:
{chr(10).join(context)}

Oceń czy kontekst jest wystarczający do odpowiedzi.
"""
    result = await isrel_agent.run(prompt)
    return result.data


async def check_support(
    answer: str, 
    context: List[str]
) -> SupportCheck:
    """Sprawdza czy odpowiedź jest poparta kontekstem (ISSUP)."""
    prompt = f"""
Wygenerowana odpowiedź:
{answer}

Kontekst źródłowy:
{chr(10).join(context)}

Sprawdź czy każde twierdzenie jest poparte kontekstem.
"""
    result = await issup_agent.run(prompt)
    return result.data


class SelfRAGController:
    """Kontroler Self-RAG."""
    
    def __init__(self, max_iterations: int = 3, relevance_threshold: float = 0.7):
        self.max_iterations = max_iterations
        self.relevance_threshold = relevance_threshold
    
    async def verify_and_enhance(
        self,
        query: str,
        context: List[str],
        answer: str,
        retrieval_fn
    ) -> Dict[str, Any]:
        """
        Pełny flow Self-RAG z iteracjami.
        
        1. Sprawdź relevance (ISREL)
        2. Jeśli niewystarczający - dodatkowe retrieval
        3. Wygeneruj odpowiedź
        4. Sprawdź support (ISSUP)
        5. Dodaj ostrzeżenia jeśli potrzebne
        """
        iteration = 0
        current_context = context.copy()
        
        # ISREL loop
        while iteration < self.max_iterations:
            isrel_result = await check_relevance(query, current_context)
            
            if isrel_result.relevance_score >= self.relevance_threshold:
                break
            
            # Dodatkowe retrieval
            if isrel_result.suggested_queries:
                for suggested in isrel_result.suggested_queries:
                    additional = await retrieval_fn(suggested)
                    current_context.extend(additional)
            
            iteration += 1
        
        # ISSUP check
        issup_result = await check_support(answer, current_context)
        
        # Build final result
        result = {
            "answer": answer,
            "confidence": (isrel_result.relevance_score + issup_result.support_score) / 2,
            "isrel_score": isrel_result.relevance_score,
            "issup_score": issup_result.support_score,
            "retrieval_iterations": iteration + 1,
            "warnings": []
        }
        
        # Add warnings
        if issup_result.unsupported_claims:
            result["warnings"].append(
                f"Niektóre informacje oparte na wiedzy eksperckiej: "
                f"{', '.join(issup_result.unsupported_claims[:3])}"
            )
        
        if issup_result.hallucination_risk in ["medium", "high"]:
            result["warnings"].append(
                "⚠️ Zalecana weryfikacja z kartą materiałową"
            )
        
        return result
```

---

## 🔷 Agent 7: GeometryAgent (DFM Analysis)

### Cel

GeometryAgent analizuje geometrię 3D modeli CAD pod kątem **Design for Moldability (DFM)**. Wykorzystuje dane z CAD Processing Layer (pythonocc, trimesh) do oceny:

- Grubości ścianek i ich uniformity
- Kątów pochylenia (draft angles)
- Podcięć wymagających suwaków/lifterów
- Poprawności żeber (reguła 2/3)
- Pola rzutu dla siły zwarcia

### Model danych wyjściowych

```python
# src/agents/geometry_agent.py

from pydantic import BaseModel, Field
from typing import Optional, List
from enum import Enum


class IssueSeverity(str, Enum):
    """Poziom ważności problemu DFM."""
    ERROR = "error"       # Blokuje produkcję
    WARNING = "warning"   # Może powodować problemy
    INFO = "info"         # Zalecenie optymalizacji


class IssueType(str, Enum):
    """Typy problemów DFM."""
    WALL_VARIATION = "wall_variation"
    THIN_WALL = "thin_wall"
    THICK_SECTION = "thick_section"
    INSUFFICIENT_DRAFT = "insufficient_draft"
    UNDERCUT = "undercut"
    RIB_TOO_THICK = "rib_too_thick"
    SHARP_CORNER = "sharp_corner"


class DFMIssue(BaseModel):
    """Pojedynczy problem DFM z lokalizacją w 3D."""
    type: IssueType
    severity: IssueSeverity
    message: str
    recommendation: str
    coordinates: Optional[List[float]] = Field(
        default=None, 
        description="[x, y, z] centrum problemu w mm"
    )
    affected_faces: Optional[List[int]] = Field(
        default=None,
        description="ID faces do podświetlenia"
    )
    radius: Optional[float] = Field(
        default=None,
        description="Promień obszaru w mm"
    )


class WallThicknessResult(BaseModel):
    """Wynik analizy grubości ścianek."""
    min_mm: float = Field(..., description="Minimalna grubość")
    max_mm: float = Field(..., description="Maksymalna grubość")
    avg_mm: float = Field(..., description="Średnia grubość")
    std_mm: float = Field(..., description="Odchylenie standardowe")
    variation_ratio: float = Field(..., description="max/min ratio")
    assessment: str = Field(..., description="OK, WARNING, ERROR")
    issues: List[DFMIssue] = []


class DraftAngleResult(BaseModel):
    """Wynik analizy kątów pochylenia."""
    min_degrees: float
    avg_degrees: float
    faces_with_insufficient_draft: int
    total_faces: int
    pull_direction: str = Field(default="Z", description="X, Y lub Z")
    issues: List[DFMIssue] = []


class UndercutResult(BaseModel):
    """Wynik wykrywania podcięć."""
    detected: bool
    count: int
    undercuts: List[dict] = Field(
        default=[],
        description="Lista {location, direction, mechanism_suggested}"
    )
    estimated_slide_count: int = 0
    issues: List[DFMIssue] = []


class RibAnalysisResult(BaseModel):
    """Wynik analizy żeber."""
    count: int
    compliant_ribs: int = Field(..., description="Zgodne z regułą 2/3")
    non_compliant_ribs: int
    ribs: List[dict] = Field(
        default=[],
        description="Lista {location, thickness, base_wall, ratio}"
    )
    issues: List[DFMIssue] = []


class ProjectedAreaResult(BaseModel):
    """Wynik obliczenia pola rzutu."""
    xy_cm2: float = Field(..., description="Rzut na płaszczyznę XY (góra)")
    xz_cm2: float = Field(..., description="Rzut na płaszczyznę XZ (przód)")
    yz_cm2: float = Field(..., description="Rzut na płaszczyznę YZ (bok)")
    optimal_parting_direction: str = Field(..., description="X, Y lub Z")
    clamping_force_estimates: dict = Field(
        default={},
        description="{material_id: force_ton}"
    )


class GeometryAssessment(BaseModel):
    """Pełna ocena DFM geometrii."""
    model_id: str
    moldability_score: int = Field(..., ge=0, le=100, description="0-100")
    summary: str
    
    # Szczegółowe wyniki
    wall_thickness: Optional[WallThicknessResult] = None
    draft_angles: Optional[DraftAngleResult] = None
    undercuts: Optional[UndercutResult] = None
    ribs: Optional[RibAnalysisResult] = None
    projected_area: Optional[ProjectedAreaResult] = None
    
    # Agregacja problemów
    critical_issues: List[str] = []
    warnings: List[str] = []
    recommendations: List[str] = []
    
    # Dla odpowiedzi chat
    geometry_highlights: List[DFMIssue] = Field(
        default=[],
        description="Problemy z koordynatami do podświetlenia w viewerze"
    )
    
    # Metadane
    confidence: float = Field(..., ge=0, le=1)
    sources: List[str] = []
```

### Narzędzia (Tools)

```python
# src/agents/geometry_agent.py (kontynuacja)

from pydantic_ai import Agent, RunContext
from typing import Dict, Any
import math


# Kontekst zależności dla agenta
class GeometryDependencies(BaseModel):
    """Zależności wstrzykiwane do agenta."""
    model_id: str
    material_id: Optional[str] = None
    geometry_analysis: Optional[Dict[str, Any]] = None  # Wyniki z CAD analyzers


# ═══════════════════════════════════════════════════════════════════════════════
# TOOL 1: Assess Wall Thickness
# ═══════════════════════════════════════════════════════════════════════════════

async def assess_wall_thickness(
    ctx: RunContext[GeometryDependencies],
    wall_analysis: Dict[str, Any]
) -> WallThicknessResult:
    """
    Ocena grubości ścianek względem wymagań materiału.
    
    Args:
        wall_analysis: Wynik z WallThicknessAnalyzer
            {min_mm, max_mm, avg_mm, std_mm, variation_ratio, distribution}
    
    Returns:
        WallThicknessResult z oceną i zaleceniami
    """
    material_id = ctx.deps.material_id or "generic"
    
    # Progi dla różnych materiałów
    THRESHOLDS = {
        "PA66": {"min": 0.8, "max": 4.0, "optimal": 2.0, "variation_max": 2.5},
        "PA66_GF30": {"min": 1.0, "max": 4.0, "optimal": 2.5, "variation_max": 2.0},
        "PC": {"min": 1.0, "max": 4.0, "optimal": 2.5, "variation_max": 2.5},
        "ABS": {"min": 0.8, "max": 4.0, "optimal": 2.0, "variation_max": 3.0},
        "PP": {"min": 0.5, "max": 4.0, "optimal": 2.0, "variation_max": 3.0},
        "POM": {"min": 0.8, "max": 4.0, "optimal": 2.0, "variation_max": 2.5},
        "PEEK": {"min": 1.5, "max": 6.0, "optimal": 3.0, "variation_max": 2.0},
        "generic": {"min": 0.8, "max": 4.0, "optimal": 2.0, "variation_max": 2.5}
    }
    
    t = THRESHOLDS.get(material_id, THRESHOLDS["generic"])
    min_t = wall_analysis.get("min_mm", 0)
    max_t = wall_analysis.get("max_mm", 0)
    avg_t = wall_analysis.get("avg_mm", 0)
    ratio = wall_analysis.get("variation_ratio", 1)
    
    issues = []
    assessment = "OK"
    
    # Check thin walls
    if min_t < t["min"]:
        issues.append(DFMIssue(
            type=IssueType.THIN_WALL,
            severity=IssueSeverity.ERROR,
            message=f"Ścianka {min_t:.1f}mm poniżej minimum {t['min']}mm dla {material_id}",
            recommendation=f"Zwiększ grubość do min. {t['min']}mm lub zmień materiał na bardziej płynny"
        ))
        assessment = "ERROR"
    
    # Check thick sections
    if max_t > t["max"]:
        issues.append(DFMIssue(
            type=IssueType.THICK_SECTION,
            severity=IssueSeverity.WARNING if max_t < t["max"] * 1.5 else IssueSeverity.ERROR,
            message=f"Sekcja {max_t:.1f}mm powyżej zalecanego max {t['max']}mm",
            recommendation="Zastosuj coring, gas-assist lub rozważ podział na komponenty"
        ))
        if assessment != "ERROR":
            assessment = "WARNING"
    
    # Check variation
    if ratio > t["variation_max"]:
        issues.append(DFMIssue(
            type=IssueType.WALL_VARIATION,
            severity=IssueSeverity.WARNING if ratio < t["variation_max"] * 1.5 else IssueSeverity.ERROR,
            message=f"Zmienność grubości {ratio:.1f}x (max zalecany: {t['variation_max']}x)",
            recommendation="Ryzyko: sink marks, warpage, differential shrinkage. Ujednolić grubość."
        ))
        if assessment != "ERROR":
            assessment = "WARNING"
    
    return WallThicknessResult(
        min_mm=round(min_t, 2),
        max_mm=round(max_t, 2),
        avg_mm=round(avg_t, 2),
        std_mm=round(wall_analysis.get("std_mm", 0), 2),
        variation_ratio=round(ratio, 2),
        assessment=assessment,
        issues=issues
    )


# ═══════════════════════════════════════════════════════════════════════════════
# TOOL 2: Check Draft Angles
# ═══════════════════════════════════════════════════════════════════════════════

async def check_draft_angles(
    ctx: RunContext[GeometryDependencies],
    draft_analysis: Dict[str, Any],
    is_textured: bool = False
) -> DraftAngleResult:
    """
    Sprawdzenie kątów pochylenia.
    
    Args:
        draft_analysis: Wynik z DraftAngleAnalyzer
        is_textured: Czy powierzchnia ma teksturę (wymaga 2°+)
    
    Returns:
        DraftAngleResult z oceną
    """
    min_required = 2.0 if is_textured else 1.0
    
    min_draft = draft_analysis.get("min_degrees", 0)
    insufficient = draft_analysis.get("faces_with_insufficient_draft", 0)
    total = draft_analysis.get("total_faces", 1)
    
    issues = []
    
    if insufficient > 0:
        severity = IssueSeverity.ERROR if insufficient > total * 0.2 else IssueSeverity.WARNING
        issues.append(DFMIssue(
            type=IssueType.INSUFFICIENT_DRAFT,
            severity=severity,
            message=f"{insufficient} z {total} ścian ma kąt < {min_required}° (min: {min_draft:.1f}°)",
            recommendation=f"Dodaj min. {min_required}° pochylenia na wszystkich ścianach równoległych do kierunku rozformowania"
        ))
    
    return DraftAngleResult(
        min_degrees=round(min_draft, 1),
        avg_degrees=round(draft_analysis.get("avg_degrees", 0), 1),
        faces_with_insufficient_draft=insufficient,
        total_faces=total,
        pull_direction=draft_analysis.get("pull_direction", "Z"),
        issues=issues
    )


# ═══════════════════════════════════════════════════════════════════════════════
# TOOL 3: Detect Undercuts
# ═══════════════════════════════════════════════════════════════════════════════

async def detect_undercuts(
    ctx: RunContext[GeometryDependencies],
    undercut_analysis: Dict[str, Any]
) -> UndercutResult:
    """
    Wykrywanie podcięć wymagających suwaków/lifterów.
    
    Args:
        undercut_analysis: Wynik z UndercutDetector
    
    Returns:
        UndercutResult z listą podcięć i zalecanymi mechanizmami
    """
    undercuts = undercut_analysis.get("undercuts", [])
    count = len(undercuts)
    
    issues = []
    estimated_slides = 0
    
    for u in undercuts:
        mechanism = "slide" if u.get("depth_mm", 0) > 5 else "lifter"
        if mechanism == "slide":
            estimated_slides += 1
        
        issues.append(DFMIssue(
            type=IssueType.UNDERCUT,
            severity=IssueSeverity.WARNING,
            message=f"Podcięcie {u.get('depth_mm', 0):.1f}mm w kierunku {u.get('direction', 'N/A')}",
            recommendation=f"Wymagany {mechanism}. Rozważ redesign eliminujący podcięcie.",
            coordinates=u.get("center")
        ))
    
    return UndercutResult(
        detected=count > 0,
        count=count,
        undercuts=undercuts,
        estimated_slide_count=estimated_slides,
        issues=issues
    )


# ═══════════════════════════════════════════════════════════════════════════════
# TOOL 4: Evaluate Rib Design
# ═══════════════════════════════════════════════════════════════════════════════

async def evaluate_rib_design(
    ctx: RunContext[GeometryDependencies],
    rib_analysis: Dict[str, Any],
    base_wall_mm: float
) -> RibAnalysisResult:
    """
    Ocena żeber według reguły 2/3.
    
    Reguła: grubość żebra ≤ 67% grubości ścianki bazowej
    Zapobiega: sink marks na przeciwnej stronie
    
    Args:
        rib_analysis: Wynik z RibAnalyzer
        base_wall_mm: Grubość ścianki bazowej
    
    Returns:
        RibAnalysisResult z oceną zgodności
    """
    ribs = rib_analysis.get("ribs", [])
    max_rib_thickness = base_wall_mm * 0.67  # Reguła 2/3
    
    compliant = 0
    non_compliant = 0
    issues = []
    
    for rib in ribs:
        rib_t = rib.get("thickness_mm", 0)
        ratio = rib_t / base_wall_mm if base_wall_mm > 0 else 0
        
        if rib_t <= max_rib_thickness:
            compliant += 1
        else:
            non_compliant += 1
            issues.append(DFMIssue(
                type=IssueType.RIB_TOO_THICK,
                severity=IssueSeverity.WARNING,
                message=f"Żebro {rib_t:.1f}mm = {ratio*100:.0f}% ścianki (max 67%)",
                recommendation=f"Zmniejsz grubość żebra do max {max_rib_thickness:.1f}mm",
                coordinates=rib.get("center")
            ))
    
    return RibAnalysisResult(
        count=len(ribs),
        compliant_ribs=compliant,
        non_compliant_ribs=non_compliant,
        ribs=ribs,
        issues=issues
    )


# ═══════════════════════════════════════════════════════════════════════════════
# TOOL 5: Calculate Projected Area & Clamping Force
# ═══════════════════════════════════════════════════════════════════════════════

async def calculate_projected_area(
    ctx: RunContext[GeometryDependencies],
    area_analysis: Dict[str, Any]
) -> ProjectedAreaResult:
    """
    Obliczenie pola rzutu i szacunkowej siły zwarcia.
    
    Wzór: F_clamp = A_proj × P_cavity × SF
    Gdzie:
        A_proj = pole rzutu [cm²]
        P_cavity = ciśnienie w gnieździe [bar]
        SF = współczynnik bezpieczeństwa (1.1)
    
    Args:
        area_analysis: Wynik z ProjectedAreaCalculator
    
    Returns:
        ProjectedAreaResult z szacunkami dla różnych materiałów
    """
    # Ciśnienia w gnieździe dla różnych materiałów [bar]
    CAVITY_PRESSURES = {
        "PP": 300, "PE": 300,
        "ABS": 400, "PS": 350,
        "PA6": 450, "PA66": 500, "PA66_GF30": 500,
        "PC": 500, "PC_ABS": 450,
        "POM": 450,
        "PBT": 450, "PBT_GF30": 500,
        "PEEK": 700
    }
    
    xy = area_analysis.get("xy_cm2", 0)
    xz = area_analysis.get("xz_cm2", 0)
    yz = area_analysis.get("yz_cm2", 0)
    
    # Optymalny kierunek = najmniejsze pole rzutu
    areas = {"Z": xy, "Y": xz, "X": yz}
    optimal = min(areas, key=areas.get)
    optimal_area = areas[optimal]
    
    # Szacunki siły zwarcia dla różnych materiałów
    estimates = {}
    for material, pressure in CAVITY_PRESSURES.items():
        force_kn = optimal_area * pressure * 0.1 * 1.1  # SF = 1.1
        force_ton = force_kn / 9.81
        estimates[material] = round(force_ton)
    
    return ProjectedAreaResult(
        xy_cm2=round(xy, 1),
        xz_cm2=round(xz, 1),
        yz_cm2=round(yz, 1),
        optimal_parting_direction=optimal,
        clamping_force_estimates=estimates
    )


# ═══════════════════════════════════════════════════════════════════════════════
# TOOL 6: Suggest Machine Size from Geometry
# ═══════════════════════════════════════════════════════════════════════════════

async def suggest_machine_from_geometry(
    ctx: RunContext[GeometryDependencies],
    projected_area_cm2: float,
    volume_cm3: float,
    material_id: str = "ABS"
) -> Dict[str, Any]:
    """
    Dobór wtryskarki na podstawie geometrii.
    
    Args:
        projected_area_cm2: Pole rzutu w optymalnym kierunku
        volume_cm3: Objętość części
        material_id: ID materiału dla ciśnienia
    
    Returns:
        Dict z zalecaną siłą zwarcia i rozmiarem śruby
    """
    PRESSURES = {"PP": 300, "ABS": 400, "PA66": 500, "PA66_GF30": 500, "PC": 500, "PEEK": 700}
    STANDARD_MACHINES = [50, 80, 100, 120, 150, 200, 250, 300, 400, 500, 650, 800, 1000, 1300]
    
    pressure = PRESSURES.get(material_id, 400)
    
    # Siła zwarcia
    required_force_ton = (projected_area_cm2 * pressure * 0.1 * 1.1) / 9.81
    
    # Dobierz maszynę z 10% zapasem
    suggested_machine = next(
        (m for m in STANDARD_MACHINES if m >= required_force_ton * 1.1),
        STANDARD_MACHINES[-1]
    )
    
    # Objętość wtrysku (vol * 1.1 dla poduszki)
    shot_volume = volume_cm3 * 1.1
    
    # Średnica śruby (empiryczny dobór)
    if shot_volume < 20:
        screw_diameter = 25
    elif shot_volume < 50:
        screw_diameter = 32
    elif shot_volume < 100:
        screw_diameter = 40
    elif shot_volume < 200:
        screw_diameter = 50
    else:
        screw_diameter = 60
    
    return {
        "required_clamping_ton": round(required_force_ton),
        "suggested_machine_ton": suggested_machine,
        "shot_volume_cm3": round(shot_volume, 1),
        "suggested_screw_diameter_mm": screw_diameter,
        "material_pressure_bar": pressure,
        "calculation": f"F = {projected_area_cm2:.0f} cm² × {pressure} bar × 1.1 / 9.81 = {required_force_ton:.0f} ton"
    }
```

### Definicja agenta

```python
# src/agents/geometry_agent.py (kontynuacja)

GEOMETRY_SYSTEM_PROMPT = """
Jesteś ekspertem DFM (Design for Moldability) dla wtrysku tworzyw sztucznych.

TWOJA ROLA:
Analizujesz geometrię 3D detali i oceniasz ich przydatność do produkcji metodą wtrysku.

KLUCZOWE REGUŁY DFM:
1. GRUBOŚĆ ŚCIANEK:
   - Uniformity jest kluczowa (max variation 2.5x)
   - Typowa: 1.5-3.0mm dla większości tworzyw
   - GF (glass fiber): min 1.0mm dla przepływu włókien
   
2. KĄTY POCHYLENIA:
   - Minimum 1° dla gładkich powierzchni
   - Minimum 2° dla teksturowanych
   - Głębokie kieszenie: 3-5°
   
3. ŻEBRA (reguła 2/3):
   - Grubość żebra ≤ 67% grubości ścianki bazowej
   - Wysokość żebra: max 3× grubość bazowa
   - Pochylenie: 0.5-1.5° per side
   
4. PODCIĘCIA:
   - Unikaj jeśli możliwe (koszt formy +30-50%)
   - Slide vs lifter: slide dla depth >5mm
   - Max 2 suwaki to standard, więcej = forma specjalna
   
5. PROMIENIE:
   - Wewnętrzne: R ≥ 0.5 × wall thickness
   - Zewnętrzne: R ≥ 1.5 × wall thickness
   - Ostre kąty = koncentracja naprężeń

DLA MATERIAŁÓW GF (glass fiber):
- Anizotropowy skurcz (flow vs cross-flow)
- Fiber orientation wpływa na wytrzymałość
- Grubsze ścianki dla przepływu włókien
- Unikaj długich, wąskich sekcji

ODPOWIEDZI:
- Zawsze podawaj konkretne wymiary i wartości
- Wskazuj problemy z lokalizacją (koordynaty jeśli dostępne)
- Priorytetyzuj: ERROR > WARNING > INFO
- Proponuj rozwiązania z uzasadnieniem
"""

geometry_agent = Agent(
    model=GPT4O,
    result_type=GeometryAssessment,
    system_prompt=GEOMETRY_SYSTEM_PROMPT,
    deps_type=GeometryDependencies,
    tools=[
        assess_wall_thickness,
        check_draft_angles,
        detect_undercuts,
        evaluate_rib_design,
        calculate_projected_area,
        suggest_machine_from_geometry
    ]
)
```

### Przykład użycia

```python
# Przykład wywołania GeometryAgent

async def analyze_model_dfm(
    model_id: str,
    material_id: str,
    geometry_data: Dict[str, Any]
) -> GeometryAssessment:
    """
    Pełna analiza DFM modelu CAD.
    
    Args:
        model_id: ID modelu z CAD Processing
        material_id: ID wybranego materiału
        geometry_data: Wyniki z CAD analyzers
    
    Returns:
        GeometryAssessment z pełną oceną
    """
    deps = GeometryDependencies(
        model_id=model_id,
        material_id=material_id,
        geometry_analysis=geometry_data
    )
    
    prompt = f"""
Przeanalizuj geometrię modelu {model_id} dla materiału {material_id}.

DANE GEOMETRII:
- Volume: {geometry_data.get('volume_mm3', 0)/1000:.1f} cm³
- Surface area: {geometry_data.get('surface_area_mm2', 0)/100:.1f} cm²
- Bounding box: {geometry_data.get('bounding_box', {})}

ANALIZA GRUBOŚCI ŚCIANEK:
{geometry_data.get('wall_thickness', {})}

ANALIZA KĄTÓW POCHYLENIA:
{geometry_data.get('draft_angles', {})}

WYKRYTE PODCIĘCIA:
{geometry_data.get('undercuts', {})}

ANALIZA ŻEBER:
{geometry_data.get('ribs', {})}

POLE RZUTU:
{geometry_data.get('projected_area', {})}

Wykonaj pełną ocenę DFM:
1. Użyj assess_wall_thickness do oceny ścianek
2. Użyj check_draft_angles do sprawdzenia pochyleń
3. Użyj detect_undercuts do wykrycia podcięć
4. Użyj evaluate_rib_design do oceny żeber
5. Użyj calculate_projected_area dla siły zwarcia
6. Użyj suggest_machine_from_geometry dla doboru maszyny

Na koniec oblicz moldability_score (0-100) i podaj summary.
"""
    
    result = await geometry_agent.run(prompt, deps=deps)
    return result.data


# ═══════════════════════════════════════════════════════════════════════════════
# Przykładowa odpowiedź
# ═══════════════════════════════════════════════════════════════════════════════

"""
GeometryAssessment(
    model_id="housing_v3",
    moldability_score=72,
    summary="Detal możliwy do wyprodukowania z drobnymi modyfikacjami. "
            "Główne problemy: zmienność grubości ścianek (3.2x) i 2 podcięcia.",
    
    wall_thickness=WallThicknessResult(
        min_mm=1.2,
        max_mm=3.8,
        avg_mm=2.1,
        std_mm=0.6,
        variation_ratio=3.17,
        assessment="WARNING",
        issues=[DFMIssue(type="wall_variation", severity="warning", ...)]
    ),
    
    draft_angles=DraftAngleResult(
        min_degrees=0.5,
        avg_degrees=2.1,
        faces_with_insufficient_draft=3,
        total_faces=48,
        issues=[DFMIssue(type="insufficient_draft", ...)]
    ),
    
    projected_area=ProjectedAreaResult(
        xy_cm2=96.5,
        xz_cm2=45.2,
        yz_cm2=38.7,
        optimal_parting_direction="X",
        clamping_force_estimates={"PA66_GF30": 55, "ABS": 43}
    ),
    
    critical_issues=["3 ściany bez wystarczającego pochylenia"],
    warnings=["Zmienność grubości 3.2x - ryzyko sink marks"],
    recommendations=[
        "Zwiększ pochylenie ścian ID 23, 24, 25 do min. 1°",
        "Rozważ coring sekcji 3.8mm",
        "Zalecana maszyna: 80 ton dla PA66-GF30"
    ],
    
    geometry_highlights=[
        DFMIssue(type="wall_variation", coordinates=[45.2, 30.1, 12.5], ...),
        DFMIssue(type="insufficient_draft", affected_faces=[23,24,25], ...)
    ],
    
    confidence=0.88,
    sources=["DFM_guidelines", "material_PA66_GF30"]
)
"""
```

---

## 📊 Statystyki modułu agentów

| Metryka | Wartość |
|---------|---------|
| **Liczba agentów** | 7 (Query, Parameters, Troubleshooting, Calculation, Machine, Geometry, Self-RAG) |
| **Narzędzia (tools)** | 26+ |
| **Modele LLM** | GPT-4o (główne), GPT-4o-mini (ISREL/ISSUP) |
| **Max iteracji Self-RAG** | 3 |
| **Threshold relevance** | 0.7 |
| **GeometryAgent tools** | 6 (wall, draft, undercuts, ribs, area, machine) |

---

**Przejdź do [Rozdział 7: Scenariusze i Przykłady →](chapter_07_scenarios.md)**
