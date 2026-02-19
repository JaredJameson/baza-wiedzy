# ARGUS Injection Molding Knowledge Repository

> **Repozytorium wiedzy** z systemu ARGUS — kompletna biblioteka algorytmów, danych i narzędzi AI
> do zastosowania w innych aplikacjach dla przemysłu wtryskowego.

Extracted from: **ARGUS v3.2.0** — AI-powered injection molding platform
Source: `backend/src/argus/` + `knowledge_base/`
Files: **229 plików** (Python + JSON + Markdown)

---

## Spis treści

1. [Struktura repozytorium](#struktura)
2. [Dane wiedzy (JSON)](#dane-wiedzy-json)
3. [Moduły kalkulacji](#moduły-kalkulacji)
4. [Narzędzia agenta AI](#narzędzia-agenta-ai)
5. [Agenty LangGraph](#agenty-langgraph)
6. [System RAG](#system-rag)
7. [Serwisy domenowe](#serwisy-domenowe)
8. [Jak używać w innych projektach](#jak-używać)
9. [Zależności](#zależności)

---

## Struktura repozytorium {#struktura}

```
argus-knowledge-export/
├── knowledge-data/                      ← Strukturalna wiedza (JSON + Markdown)
│   ├── chapters/                           Rozdziały 2-14: formuły, reguły, tabele
│   ├── appendix/                           Dodatki: stale, czynniki chłodzące, materiały
│   ├── troubleshooting/                    Baza defektów, reguły diagnostyczne
│   ├── mold_engineering_knowledge/         Kalkulacje inżynierii form (9 subdirektorii)
│   └── process_knowledge/                  Dokumentacja ARGUS (12 plików Markdown)
│
├── calculations/                        ← 42 moduły kalkulacji (pure Python, no DB deps)
│   └── mold_engineering/                   11 modułów inżynierii formy (płaskie)
│
├── agents/                              ← System agentów AI (LangGraph)
│   ├── tools/                              23 narzędzia LangChain (@tool decorated)
│   ├── core/                               Graf LangGraph, stan, persona
│   └── historical_intelligence/            System uczenia z historii projektów
│
├── rag/                                 ← System RAG (Hybrid BM25 + pgvector)
│
├── services/                            ← Serwisy domenowe
│   ├── file_parsers/                       Parsery CAD/CSV/Material/ParamsCard
│   └── drawing_analysis/                   Analiza rysunków technicznych (Vision AI)
│
└── data/reference/                      ← Drzewo decyzyjne troubleshootingu (Python)
```

---

## Dane wiedzy (JSON) {#dane-wiedzy-json}

### `knowledge-data/chapters/` — Structured Knowledge z podręcznika

Wiedza wyekstrahowana z książki *"Injection Mold Design Engineering"* (14 rozdziałów).
Każdy rozdział ma 4 pliki: `formulas`, `decision_rules`, `selection_tables`, `extraction_log`.

#### Statystyki

| Rozdział | Temat | Formuły | Reguły | Tabele |
|----------|-------|---------|--------|--------|
| Ch02 | Design Considerations | 10 | 0 | 3 |
| Ch03 | Mold Base & Standard Parts | 14 | 0 | 12 |
| Ch04 | Runner & Gate Systems | 8 | 0 | 2 |
| Ch05 | Cooling System Design | 15 | 8 | 2 |
| Ch06 | Ejection Systems | 15 | 0 | 4 |
| Ch07 | Side Actions & Unscrewing | 10 | 0 | 4 |
| Ch08 | Venting & Surface Finish | 6 | 0 | 0 |
| Ch09 | Materials & Properties | 19 | 15 | 9 |
| Ch10 | Processing & Optimization | 11 | 10 | 3 |
| Ch11 | Quality & Troubleshooting | 18 | 13 | 0 |
| Ch12 | Structural System Design | 19 | 0 | 0 |
| Ch13 | Special Molding Technologies | 6 | 10 | 4 |
| Ch14 | Mold Commissioning | 8 | 12 | 5 |
| **SUMA** | | **159 formuł** | **68 reguł** | **48 tabel** |

#### Struktura JSON — Formuła

```json
{
  "id": "CH05_F001",
  "name": "Cooling Time (Neumann equation)",
  "latex": "t_c = \\frac{s^2}{\\pi^2 \\cdot a} \\ln\\left(\\frac{4}{\\pi} \\cdot \\frac{T_m - T_w}{T_e - T_w}\\right)",
  "variables": {
    "s": "wall thickness [mm]",
    "a": "thermal diffusivity [mm²/s]",
    "T_m": "melt temperature [°C]",
    "T_w": "mold wall temperature [°C]",
    "T_e": "ejection temperature [°C]"
  },
  "typical_values": {"s": "1-6", "a": "0.05-0.15"},
  "chapter": 5,
  "page_reference": "Ch5-p.12"
}
```

#### Struktura JSON — Reguła decyzyjna

```json
{
  "id": "CH09_R003",
  "condition": "If part shows warpage AND material is semi-crystalline",
  "action": "Increase mold temperature by 5-10°C; Check packing pressure uniformity",
  "confidence": 0.87,
  "constraints": ["Mold temp < HDT - 20°C"],
  "reasoning": "Semi-crystalline materials have anisotropic shrinkage..."
}
```

#### Plik `extraction_log.json`

Metadane o procesie ekstrakcji: koszt API, użyte tokeny, czas, strategia.

---

### `knowledge-data/appendix/`

| Plik | Opis | Zawartość |
|------|------|-----------|
| `appendix_b_mold_steels.json` | Stale narzędziowe | Tabele: właściwości mechaniczne, termiczne, zastosowania P20, H13, 420SS, S7, NAK80 |
| `appendix_c_coolants.json` | Czynniki chłodzące | Tabele: woda, oleje, glikol — właściwości, temp. pracy, korozja |

---

### `knowledge-data/troubleshooting/`

| Plik | Opis | Zawartość |
|------|------|-----------|
| `defects_database.json` | Baza 22+ defektów | Każdy defekt: ID, nazwa PL/EN, objawy, przyczyny, parametry, severity |
| `diagnostic_rules.json` | Reguły diagnostyczne | Korelacje materiał-defekt, reguły decyzyjne, wymagania odpowietrzenia |
| `quick_diagnosis_matrix.json` | Szybka diagnoza | Mapa objaw→defekt, priorytety akcji dla N defektów jednocześnie |

**Przykład z `defects_database.json`:**
```json
{
  "id": "FC01",
  "name_pl": "Niedolew",
  "name_en": "Short Shot",
  "symptoms": ["niepełny detal", "brak materiału w cienkich ściankach"],
  "primary_causes": ["zbyt niska temperatura stopu", "zbyt niskie ciśnienie wtrysku"],
  "affected_parameters": ["injection_pressure", "melt_temperature", "injection_speed"],
  "severity": "critical"
}
```

---

### `knowledge-data/mold_engineering_knowledge/`

**Struktura subdirektorii** — kalkulacje inżynierii form zorganizowane tematycznie (9 kategorii).

| Katalog | Moduły | Opis |
|---------|--------|------|
| `01_cavity_design/` | cavity_calculations.py | Obliczenia gniazd formy, objętość detalu, shot weight |
| `02_clamping_force/` | clamping_calculations.py | Siła zwarcia, ciśnienie, obszar rzutowany |
| `03_core_ejection/` | core_ejection_calculations.py | Wyrzutniki, siły wypychania, timing |
| `04_cooling_system/` | cooling_calculations.py | System chłodzenia, przepływ, Reynolds number |
| `05_gates_runners/` | gates_runners_calculations.py | Projektowanie kanałów zasilających i wlewów |
| `06_shrinkage_warpage/` | shrinkage_warpage_calculations.py | Skurcz kierunkowy, anizotropia, deformacje |
| `07_core_pulling_mechanisms/` | core_pulling_calculations.py | Mechanizmy suwakowe, hydraulika, siły |
| `08_cycle_time_machine/` | cycle_time_calculations.py | Optymalizacja czasu cyklu, produktywność |
| `09_ejection_tolerances/` | ejection_tolerances_calculations.py | Tolerancje wypychania, deformacje |

**README.md** — dokumentacja systemu kalkulacji inżynierii form.

---

### `knowledge-data/process_knowledge/`

**12 plików Markdown** — dokumentacja architektury systemu ARGUS (agents, RAG, calculators).

| Plik | Opis |
|------|------|
| `API_SPEC.md` | Specyfikacja API — endpointy, schematy JSON, autentykacja |
| `TROUBLESHOOTING_METHODOLOGY.md` | Metodologia diagnostyczna (część 1) |
| `TROUBLESHOOTING_METHODOLOGY_PART2.md` | Metodologia diagnostyczna (część 2) |
| `chapter_01_introduction_architecture.md` | Rozdział 1: wprowadzenie, architektura systemu |
| `chapter_02_materials.md` | Rozdział 2: baza materiałów, właściwości |
| `chapter_02_materials_database.md` | Rozdział 2: struktura bazy danych materiałów |
| `chapter_03_formulas_engineering.md` | Rozdział 3: formuły inżynierskie, implementacje |
| `chapter_04_defects_troubleshooting.md` | Rozdział 4: defekty, flowcharty FC01-FC22 |
| `chapter_05_machines_parameters.md` | Rozdział 5: maszyny wtryskowe, parametry |
| `chapter_06_agents_implementation.md` | Rozdział 6: implementacja agentów LangGraph |
| `chapter_07_scenarios_examples.md` | Rozdział 7: scenariusze użycia, przykłady |
| `chapter_08_troubleshooting_agent.md` | Rozdział 8: agent diagnostyczny (Phase 7c) |

---

## Moduły kalkulacji {#moduły-kalkulacji}

**42 moduły pure Python** — brak zależności bazodanowych, gotowe do importu w każdej aplikacji.

### Kalkulacje główne (`calculations/`)

| Plik | Linie | Opis |
|------|-------|------|
| `plastic_materials.py` | 3730 | **Baza materiałów** — 50+ tworzyw (PP, PA66, ABS, PC, POM, PBT, HDPE...) z parametrami procesowymi, właściwościami mechanicznymi, termicznymi |
| `machine_database.py` | 1285 | **Baza maszyn wtryskowych** — 30+ maszyn z parametrami (siła zwarcia, ciśnienie, prędkości) |
| `startup_parameters.py` | 1269 | **Parametry startowe** — materiał + grubość ścianki → kompletny zestaw parametrów procesowych |
| `material_drying.py` | 1232 | **Suszenie materiałów** — 17 materiałów z procedurami suszenia, temperaturami, czasami |
| `mold_documentation.py` | 1169 | Dokumentacja formy, karty procesu |
| `troubleshooting_engine.py` | 1201 | **Silnik diagnostyczny** — algorytm diagnozy defektów |
| `defect_decision_trees.py` | 761 | **21 drzew decyzyjnych** FC01-FC22 (wszystkie defekty wtryskowe) |
| `process_optimization.py` | 971 | Optymalizacja parametrów — multi-objective algorithm |
| `advanced_economic_analysis.py` | 983 | Ekonomia: ROI, NPV/IRR, optymalna liczba gniazd, sił bocznych |
| `injection_velocity_profiles.py` | 941 | Profile prędkości wtrysku |
| `parameter_correlation.py` | 994 | **Macierz korelacji** 12 parametrów × 14 defektów |
| `startup_parameters.py` | 1269 | Parametry startowe z materiału i grubości |
| `startup_checklists.py` | 962 | Listy kontrolne uruchomienia |
| `startup_sequences.py` | 881 | Sekwencje uruchamiania maszyny |
| `cooling_system.py` | 813 | Obliczenia systemu chłodzenia |
| `cost_estimation.py` | 823 | Wycena kosztów produkcji |
| `cost_tables.py` | 804 | Tabele kosztów materiałów i pracy |
| `enhanced_shrinkage.py` | 874 | Zaawansowany skurcz (kierunkowy, anizotropia) |
| `gate_seal_cooling.py` | 712 | Optymalizacja czasu cyklu: uszczelnienie wlewu |
| `gating_design.py` | 675 | Projektowanie wlewków i kanałów |
| `geometry_analysis.py` | 687 | Analiza geometryczna detalu |
| `filling_analysis.py` | 781 | Analiza wypełniania formy |
| `feed_system.py` | 629 | System zasilania (kanały, wlewki) |
| `ejection_system.py` | 704 | System wypychania |
| `dosing_decompression.py` | 740 | Dozowanie i dekompresja |
| `dfm_rules.py` | 562 | **DFM rules** — Design for Manufacturability |
| `scientific_molding_calculations.py` | 905 | Scientific Molding — DOE, Viscosity Curve, Gate Seal |
| `viscosity_curve_test.py` | 533 | Test krzywej lepkości |
| `process_parameters.py` | 881 | Parametry procesu — klasy, struktury danych |
| `process_optimization.py` | 971 | Optymalizacja procesu |
| `process_transfer.py` | 751 | Transfer procesu między maszynami |
| `process_windows.py` | 816 | Okno procesowe |
| `shrinkage_analysis.py` | 702 | Analiza skurczu |
| `surface_finish.py` | 608 | Klasy wykończenia powierzchni |
| `unit_converter.py` | 966 | **Konwerter jednostek** — bar↔MPa↔PSI, mm↔inch, °C↔°F, etc. |
| `venting_system.py` | 717 | System odpowietrzania formy |
| `best_practices.py` | 1022 | Najlepsze praktyki procesowe |
| `mold_layout.py` | 683 | Układ formy, rozmieszczenie gniazd |
| `mold_materials.py` | 427 | Materiały formierskie |
| `part_design.py` | 475 | Zasady projektowania detalu |
| `coolants.py` | 340 | Czynniki chłodzące |
| `setup_cards.py` | 1037 | Karty ustawień |
| `defects_troubleshooting.py` | 600 | Troubleshooting defektów |
| `material_purging.py` | 918 | Procedury czyszczenia (purging) |

### Moduły inżynierii formy (`calculations/mold_engineering/`)

| Plik | Opis |
|------|------|
| `cavity_calculations.py` | Obliczenia gniazd formujących |
| `clamping_calculations.py` | Obliczenia siły zwarcia |
| `cooling_calculations.py` | Szczegółowe obliczenia chłodzenia |
| `core_ejection_calculations.py` | Obliczenia siły wypychania trzpieni |
| `core_pulling_calculations.py` | Obliczenia wyciągania suwaka |
| `cycle_time_calculations.py` | Optymalizacja czasu cyklu |
| `ejection_tolerances_calculations.py` | Tolerancje systemu wypychania |
| `gates_runners_calculations.py` | Obliczenia wlewków i kanałów |
| `machine_database.py` | Baza maszyn (wersja rozszerzona) |
| `material_database.py` | Baza materiałów (wersja dla inżynierii formy) |
| `shrinkage_warpage_calculations.py` | Skurcz i deformacja |

---

## Narzędzia agenta AI {#narzędzia-agenta-ai}

**23 moduły narzędziowe** — dekorowane `@tool` (LangChain), gotowe do podłączenia do agenta LLM.

**Łącznie: ~155 funkcji @tool**

### `agents/tools/` — Katalog narzędzi

| Plik | Narzędzia | Opis |
|------|-----------|------|
| `calculation_tools.py` | 9 | `calculate_cooling_time`, `calculate_clamping_force`, `calculate_cycle_time`, `calculate_shot_weight`, `calculate_gate_size`, `calculate_shrinkage`, `calculate_dosing_stroke`, `generate_startup_params` |
| `troubleshoot_tools.py` | 13 | `diagnose_defect`, `get_defect_info`, `list_defects`, `start_troubleshooting_session`, `navigate_flow_chart`, `get_drying_parameters`, `check_material_rules`, `get_quick_solutions`, `get_flowchart_rag_context` |
| `structured_knowledge_tools.py` | 6 | `get_formula_by_id`, `search_formulas`, `apply_decision_rule`, `lookup_selection_table`, `get_chapter_summary`, `list_available_formulas` |
| `material_tools.py` | 9 | `search_material`, `get_material_properties`, `compare_materials`, `get_material_drying_params`, `recommend_material_for_application`, `get_material_processing_window` |
| `economic_tools.py` | 9 | `calculate_optimal_cavities_advanced`, `calculate_roi_advanced`, `calculate_lateral_forces`, `calculate_compression_molding`, ROI/NPV/IRR analysis |
| `dfm_tools.py` | 14 | DFM validation: wall thickness, draft angles, ribs, bosses, undercuts, gate placement |
| `scientific_molding_tools.py` | 8 | Viscosity curve test, gate seal study, DOE design, process window study |
| `quality_tools.py` | 4 | Quality checks, SPC analysis, capability indices (Cp, Cpk) |
| `learning_tools.py` | 8 | AI learning from production data, pattern recognition |
| `knowledge_tools.py` | 7 | RAG search, document retrieval, knowledge base queries |
| `onboarding_tools.py` | 7 | New project setup, startup parameter recommendations |
| `thermal_tools.py` | 5 | Thermal analysis: barrel temp profiles, cooling efficiency |
| `flow_tools.py` | 4 | Flow analysis: fill time, pressure drop, L/t ratio |
| `optimization_tools.py` | 5 | Process optimization, parameter tuning |
| `drawing_tools.py` | 5 | Technical drawing analysis via Vision AI |
| `vision_tools.py` | 5 | Vision AI: defect photo analysis, machine panel reading |
| `force_tools.py` | 3 | Force calculations: injection, clamping, ejection |
| `process_tools.py` | 3 | Process card management tools |
| `validation_tools.py` | 6 | Parameter validation, safety checks |
| `admin_tools.py` | 7 | Admin: project creation, analysis trigger, file management |
| `opcua_tools.py` | 4 | OPC-UA machine connectivity |
| `wizard_tools.py` | 1 | Setup wizard helper |
| `flowchart_session.py` | - | Flowchart session state management |
| `troubleshooting_integration.py` | - | Integration bridge for troubleshooting |

### Jak używać narzędzi w LLM agencie

```python
from langchain.tools import tool
from agents.tools.calculation_tools import calculate_cooling_time, calculate_clamping_force
from agents.tools.troubleshoot_tools import diagnose_defect
from agents.tools.structured_knowledge_tools import search_formulas

# Lista narzędzi dla agenta
tools = [
    calculate_cooling_time,
    calculate_clamping_force,
    diagnose_defect,
    search_formulas,
]

# Użycie z LangGraph/LangChain
from langchain_anthropic import ChatAnthropic
llm = ChatAnthropic(model="claude-sonnet-4-5-20250929")
llm_with_tools = llm.bind_tools(tools)
```

---

## Agenty LangGraph {#agenty-langgraph}

### `agents/core/` — Graf LangGraph

| Plik | Opis |
|------|------|
| `graph.py` | **Główny graf agenta** — `run_argus()` entrypoint; routing query→RAG→tools→response |
| `state.py` | **AgentState TypedDict** — definicja stanu LangGraph (messages, mold_context, synthesis_metadata) |
| `definitions.py` | Stałe, enumy, definicje węzłów |
| `persona.py` | Persona agenta ARGUS — senior injection molding engineer, 20+ lat doświadczenia |
| `mold_safety_validator.py` | Walidator bezpieczeństwa parametrów formy |
| `voice_command_classifier.py` | **Klasyfikator komend głosowych** — NLP routing 10 intencji |
| `voice_workflows.py` | Workflow głosowe — sekwencje komend wieloetapowych |
| `contextual_recommendations.py` | Rekomendacje kontekstowe oparte na historii sesji |

**Sygnatura `run_argus()`:**
```python
async def run_argus(
    query: str,
    user_id: str,
    company_id: str,
    mold_context: Optional[MoldContext] = None,
    image_data: Optional[Dict[str, Any]] = None,
    session_id: Optional[str] = None,
    status_callback: Optional[Callable] = None
) -> Dict[str, Any]:
    # Zwraca: {"response": str, "artifacts": list, "tools_used": list, ...}
```

**MoldContext:**
```python
@dataclass
class MoldContext:
    mold_id: str
    material: str           # np. "PA66-GF35"
    part_weight: float      # gram
    wall_thickness: float   # mm
    projected_area: float   # cm²
    num_cavities: int
```

### `agents/historical_intelligence/` — System uczenia z historii

| Plik | Opis |
|------|------|
| `similarity_scorer.py` | **Algorytm podobieństwa** — 7-cechowy, ważony (materiał 30%, waga 15%, grubość 15%, gniazda 10%, maszyna 10%, runner 10%, branża 10%) |
| `historical_searcher.py` | Wyszukiwanie w bazie historycznej z pre-filtrowaniem |
| `parameter_synthesizer.py` | Synteza parametrów — ważona średnia z odrzuceniem outlierów (IQR) |
| `insights_generator.py` | Generowanie wzorców i wniosków z historii |
| `data_structures.py` | Struktury danych: `ProjectFeatures`, `SimilarProject`, `SynthesisResult` |
| `agent_tools.py` | Narzędzia @tool dla historii: `find_similar_historical_projects`, `get_historical_parameters` |

**Przykład użycia:**
```python
from agents.historical_intelligence import (
    HistoricalProjectSearcher,
    ParameterSynthesizer,
    ProjectFeatures,
)

target = ProjectFeatures(
    material_family="PP",
    part_weight=70.0,
    wall_thickness=2.5,
    num_cavities=4,
)
similar = await searcher.find_similar_projects(target, min_similarity=0.6)
params = synthesizer.synthesize_parameters(similar, target)
```

---

## System RAG {#system-rag}

### `rag/`

| Plik | Opis |
|------|------|
| `hybrid_retriever.py` | **HybridRetriever** — BM25 + pgvector dense search + RRF (k=60); obsługuje 4500+ embeddingów |
| `embeddings.py` | Zarządzanie embeddingami — multilingual-e5-large (1024 dim) + OpenAI text-embedding-3-small |
| `adaptive_rag.py` | **AdaptiveRAG** — adaptacyjne parametry wyszukiwania (QueryComplexity enum) |
| `agentic_rag.py` | **AgenticRAG** — wieloetapowe wyszukiwanie z refleksją |
| `contextual_chunker.py` | Chunker semantyczny — HybridChunker, max 512 tokenów |
| `crag.py` | **CRAG** — Corrective RAG z web search fallback |
| `cache.py` | Cache embeddingów — Redis (24h TTL) → in-memory → generacja |
| `indexer.py` | Indeksowanie dokumentów do pgvector |
| `orchestrator.py` | Orkiestrator RAG — wybór strategii wyszukiwania |

**Użycie HybridRetriever:**
```python
from rag.hybrid_retriever import HybridRetriever

retriever = await HybridRetriever.create(db_session)
results = await retriever.search(
    query="cooling time for PA66 2mm wall",
    top_k=10,
    use_reranking=True
)
```

---

## Serwisy domenowe {#serwisy-domenowe}

### `services/` — Serwisy biznesowe

| Plik | Opis |
|------|------|
| `geometry_similarity.py` | **GeometrySimilarityMatcher** — fingerprinting 17+ metryk geometrycznych z CAD; porównywanie form |
| `historical_validator.py` | **HistoricalValidator** — sigma scoring (NORMAL/ATTENTION/WARNING/CRITICAL) |
| `parameter_blender.py` | **ParameterBlender** — confidence-weighted mixing: `rec = α × hist + (1-α) × calc` |
| `injection_parameters.py` | Serwis parametrów wtrysku |
| `vision.py` | **VisionService** — async wrapper na Anthropic Vision API |
| `smart_vision.py` | **SmartVision** — detekcja stron z treścią wizualną (40-60% oszczędność kosztów) |
| `vision_troubleshooting.py` | Analiza zdjęć defektów — Vision AI → diagnoza |
| `wall_thickness_analyzer.py` | Analiza grubości ścianek z modeli CAD (PythonOCC) |
| `cad_processor.py` | Przetwarzanie plików CAD (STEP/IGES/STL) — PythonOCC |
| `structured_extractor.py` | Ekstrakcja structured knowledge z PDF/książek |
| `material_datasheet_parser.py` | Parser kart technicznych materiałów (PDF → parametry) |
| `me5_embeddings.py` | Serwis embeddingów multilingual-e5-large (lokalny model) |
| `bge_embeddings.py` | Serwis embeddingów BGE-M3 (alternatywny) |
| `troubleshooting_service.py` | Serwis diagnostyczny — łączy drzewa decyzyjne z RAG |
| `process_setup_service.py` | Serwis konfiguracji procesu |
| `optimization_wizard_service.py` | Serwis kreatora optymalizacji |

### `services/file_parsers/` — Parsery plików

| Plik | Opis |
|------|------|
| `cad_parser.py` | Parser CAD — STEP/IGES/STL → geometria + fingerprint |
| `csv_parser.py` | Parser CSV — parametry maszyny z pliku CSV |
| `material_parser.py` | Parser kart materiałowych — PDF/obraz → parametry materiału (Vision AI) |
| `params_card_parser.py` | **ParamsCardParser** — OCR kart parametrów papierowych i ekranów HMI |

**ParamsCardParser — przykład:**
```python
from services.file_parsers.params_card_parser import ParamsCardParser

parser = ParamsCardParser(vision_service=vision_svc)
result = await parser.parse(
    image_path="/path/to/params_card.jpg",
    card_type="analog"  # lub "hmi" lub None=auto-detect
)
# result.barrel_temperatures, result.injection_parameters,
# result.confidence_scores, result.extraction_warnings
```

### `services/drawing_analysis/` — Analiza rysunków technicznych

| Plik | Opis |
|------|------|
| `dimension_extractor.py` | Ekstrakcja wymiarów z rysunków (Vision AI) |
| `drawing_context.py` | Kontekst rysunku — materiał, standard, tolerancje |
| `pdf_converter.py` | Konwersja PDF rysunku → obraz |
| `title_block_extractor.py` | Ekstrakcja tabelki rysunkowej (numer, rewizja, materiał) |

### `data/reference/` — Dane referencyjne Python

| Plik | Opis |
|------|------|
| `decision_trees.py` | **22 drzewa decyzyjne FC01-FC22** w kodzie Python — pełna logika diagnostyczna |
| `troubleshooting_methodology.py` | Metodologia diagnostyki — fazy, strategie, pytania diagnostyczne |

---

## Jak używać w innych projektach {#jak-używać}

### 1. Kalkulacje (standalone, bez AI)

```python
# Parametry startowe z materiału
from calculations.startup_parameters import get_startup_parameters

params = get_startup_parameters(
    material_id="PA66-GF35",
    wall_thickness=2.5,
    machine_id="engel_350t"
)
# params.melt_temperature, params.mold_temperature,
# params.injection_pressure, params.cooling_time, ...

# Czas chłodzenia
from calculations.cooling_system import calculate_cooling_time

tc = calculate_cooling_time(
    wall_thickness=2.5,    # mm
    material="PA66",
    melt_temp=280,         # °C
    mold_temp=80,          # °C
    ejection_temp=140      # °C
)
```

### 2. Diagnostyka defektów (standalone)

```python
from calculations.defect_decision_trees import get_decision_tree
from data.reference.decision_trees import DecisionTree

# Drzewo decyzyjne dla niedolew
tree = get_decision_tree("FC01")  # short_shot
diagnosis = tree.diagnose(symptoms=["incomplete_fill", "thin_walls"])
# diagnosis.probable_causes, diagnosis.recommended_actions
```

### 3. Structured Knowledge (formulas + rules)

```python
import json

# Ładowanie formuł z rozdziału
with open("knowledge-data/chapters/chapter_09_formulas.json") as f:
    formulas = json.load(f)

# Wyszukiwanie formuły
cooling_formulas = [f for f in formulas if "cooling" in f["name"].lower()]

# Reguły decyzyjne
with open("knowledge-data/chapters/chapter_10_decision_rules.json") as f:
    rules = json.load(f)
```

### 4. Narzędzia LangChain w agencie

```python
from agents.tools.calculation_tools import (
    calculate_cooling_time,
    calculate_clamping_force,
    generate_startup_params,
)
from agents.tools.troubleshoot_tools import diagnose_defect
from agents.tools.structured_knowledge_tools import search_formulas

# Wszystkie narzędzia do agenta
tools = [
    calculate_cooling_time,
    calculate_clamping_force,
    generate_startup_params,
    diagnose_defect,
    search_formulas,
]
```

### 5. Konwerter jednostek

```python
from calculations.unit_converter import UnitConverter

uc = UnitConverter()
pressure_mpa = uc.convert(850, "bar", "MPa")        # 85.0
temp_f = uc.convert(280, "celsius", "fahrenheit")    # 536.0
thickness_inch = uc.convert(2.5, "mm", "inch")       # 0.0984
```

### 6. Baza materiałów

```python
from calculations.plastic_materials import get_material, search_materials

mat = get_material("PA66-GF35")
# mat.melt_temp_range, mat.mold_temp_range,
# mat.shrinkage, mat.density, mat.processing_notes

results = search_materials(family="polyamide", filler="glass_fiber")
```

---

## Zależności {#zależności}

### Moduły kalkulacji (minimal deps)
```
python >= 3.10
numpy >= 1.24
scipy >= 1.10  (tylko do optymalizacji)
dataclasses (stdlib)
```

### Narzędzia agenta (z LangChain)
```
langchain >= 0.1.9
langchain-anthropic >= 0.1.0
anthropic >= 0.18
```

### System RAG (z pgvector)
```
langchain >= 0.1.9
sqlalchemy >= 2.0
asyncpg
pgvector >= 0.2.5
numpy >= 1.24
```

### Serwisy z Vision AI
```
anthropic >= 0.18  (Claude Vision)
Pillow >= 10.0
```

### CAD Processing (opcjonalne)
```
pythonocc-core == 7.7.1  (PythonOCC — wymaga conda)
# conda install -c conda-forge pythonocc-core=7.7.1
```

### Embeddingi lokalne (opcjonalne)
```
sentence-transformers >= 2.5
torch >= 2.0
transformers >= 4.35
# Model: intfloat/multilingual-e5-large (1024 dim, 560M params)
```

---

## Statystyki repozytorium

| Kategoria | Pliki | Łączne linie |
|-----------|-------|-------------|
| Kalkulacje (42+11 modułów) | 53 | ~40 000 |
| Narzędzia agenta (23 modułów) | 23 | ~14 350 |
| System RAG | 10 | ~5 500 |
| Agenty LangGraph core | 8 | ~8 000 |
| Historical Intelligence | 6 | ~3 000 |
| Serwisy domenowe | 16 | ~12 000 |
| Parsery plików | 4 | ~2 000 |
| JSON — formuły | 40 pliki | 126 formuł |
| JSON — reguły | 10 pliki | 46 reguł |
| JSON — tabele selekcji | 10 pliki | 39 tabel |
| JSON — troubleshooting | 3 pliki | 22+ defektów |
| **RAZEM** | **179 plików** | **~85 000 linii** |

---

## Kontekst dziedzinowy

Repozytorium zawiera wiedzę z dziedziny **przetwórstwa tworzyw sztucznych metodą wtrysku** (injection molding):

- **Proces wtrysku**: parametry (temperatura cylindra, formy, ciśnienie, prędkość, czas cyklu)
- **Materiały**: 50+ tworzyw termoplastycznych (PP, PA, ABS, PC, POM, PBT, HDPE, LDPE, PPS, LCP...)
- **Defekty**: 22 typy defektów z pełnymi drzewami diagnostycznymi (FC01-FC22)
- **Forma wtryskowa**: projektowanie, obliczenia, materiały, stale narzędziowe
- **Maszyny**: 30+ modeli maszyn wtryskowych z parametrami
- **Ekonomia**: optymalizacja kosztów, ROI, analiza efektywności
- **Scientific Molding**: metodyki DOE, viscosity curve, gate seal study

---

*Wygenerowano: 2026-02-19 | Źródło: ARGUS v3.2.0*
