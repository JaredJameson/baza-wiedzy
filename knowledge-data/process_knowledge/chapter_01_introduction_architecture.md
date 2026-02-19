# Rozdział 1: Wprowadzenie i Architektura Self-RAG

## 🎯 O tym tutorialu

Ten tutorial przedstawia budowę zaawansowanego systemu **Asystent Technologa Wtrysku** - inteligentnego asystenta AI dla technologów przetwórstwa tworzyw sztucznych. System wykorzystuje architekturę **Self-RAG** (Self-Reflective Retrieval-Augmented Generation) z integracją pakietu **mold_engineering_knowledge** zawierającego 33+ zwalidowanych formuł inżynierskich.

### Dla kogo jest ten tutorial?

- **Technolodzy wtrysku** szukający inteligentnego asystenta
- **Deweloperzy AI/ML** budujący systemy RAG dla przemysłu
- **Firmy przetwórstwa tworzyw** chcące zdigitalizować wiedzę ekspertów
- **Twórcy kursów RAG** szukający zaawansowanego case study

### Co zbudujesz?

System który:
- ✅ Odpowiada na pytania o parametry przetwórstwa 50+ materiałów
- ✅ Diagnozuje wady wtryskowe z drzewami decyzyjnymi
- ✅ Wykonuje obliczenia inżynierskie (33+ wzorów)
- ✅ Dobiera wtryskarki z bazy 110+ maszyn
- ✅ **Analizuje geometrię 3D** (upload STEP/IGES/STL, analiza DFM)
- ✅ **Wykrywa problemy produkcyjne** (grubość ścianek, kąty pochylenia, podcięcia)
- ✅ Weryfikuje odpowiedzi przez Self-RAG (ISREL + ISSUP)
- ✅ Integruje się z CAD Viewer (Three.js), n8n/Make, MS Teams

---

## 🏗️ Architektura systemu

### Diagram wysokopoziomowy

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        ASYSTENT TECHNOLOGA WTRYSKU                          │
│                    Self-RAG + CAD Architecture v3.0                         │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                      INTERFACE LAYER                                 │   │
│  │  ┌──────────────────────────────────┐  ┌──────────┐  ┌──────────┐  │   │
│  │  │         CAD VIEWER               │  │ FastAPI  │  │ n8n/Make │  │   │
│  │  │  ┌────────────┐ ┌────────────┐   │  │   REST   │  │ Webhooks │  │   │
│  │  │  │  Three.js  │ │ Assistant  │   │  └────┬─────┘  └────┬─────┘  │   │
│  │  │  │  WebGL     │ │   Panel    │   │       │             │        │   │
│  │  │  └────────────┘ └────────────┘   │       │             │        │   │
│  │  │  STEP/IGES/STL │ Chat + Context │       │             │        │   │
│  │  └──────────────────────────────────┘       │             │        │   │
│  └─────────────────────────────────────────────┼─────────────┼──────────┘   │
│                               │                │             │              │
│                               └────────────────┴──────┬──────┘              │
│                                                       ▼                     │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                     ORCHESTRATOR LAYER                               │   │
│  │  ┌───────────────────────────────────────────────────────────────┐  │   │
│  │  │                  Self-RAG Controller                           │  │   │
│  │  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐   │  │   │
│  │  │  │   ISREL     │  │   ISSUP     │  │   Confidence        │   │  │   │
│  │  │  │  Checker    │  │  Verifier   │  │   Calculator        │   │  │   │
│  │  │  │ (relevance) │  │  (support)  │  │   (0.0-1.0)         │   │  │   │
│  │  │  └─────────────┘  └─────────────┘  └─────────────────────┘   │  │   │
│  │  │                                                               │  │   │
│  │  │  Max iterations: 3  │  Threshold: 0.7  │  Model: GPT-4o-mini │  │   │
│  │  └───────────────────────────────────────────────────────────────┘  │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                               │                                             │
│                               ▼                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                        AGENT LAYER (7 Agents)                        │   │
│  │                                                                      │   │
│  │  ┌────────────┐ ┌────────────┐ ┌────────────┐ ┌────────────┐       │   │
│  │  │   Query    │ │ Parameters │ │Troubleshoot│ │ Calculation│       │   │
│  │  │  Analyzer  │ │   Agent    │ │   Agent    │ │   Agent    │       │   │
│  │  │            │ │            │ │            │ │            │       │   │
│  │  │ • Intent   │ │ • Material │ │ • Defect   │ │ • Formulas │       │   │
│  │  │ • Entities │ │ • Process  │ │ • Causes   │ │ • Validate │       │   │
│  │  │ • Route    │ │ • Drying   │ │ • Solutions│ │ • Units    │       │   │
│  │  └────────────┘ └────────────┘ └────────────┘ └────────────┘       │   │
│  │                                                                      │   │
│  │  ┌────────────┐ ┌────────────┐ ┌────────────┐                       │   │
│  │  │  Machine   │ │ Tolerance  │ │ GEOMETRY   │  Model: GPT-4o        │   │
│  │  │   Agent    │ │   Agent    │ │   AGENT    │  Framework: Pydantic  │   │
│  │  │            │ │            │ │   (NEW)    │                       │   │
│  │  │ • Select   │ │ • DIN16742 │ │ • DFM      │                       │   │
│  │  │ • Compare  │ │ • GD&T     │ │ • Walls    │                       │   │
│  │  │ • Specs    │ │ • ISO10135 │ │ • Drafts   │                       │   │
│  │  └────────────┘ └────────────┘ └────────────┘                       │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                               │                                             │
│              ┌────────────────┴────────────────┐                            │
│              ▼                                 ▼                            │
│  ┌─────────────────────────────┐  ┌────────────────────────────────────┐   │
│  │      RETRIEVAL LAYER        │  │        CAD PROCESSING LAYER        │   │
│  │                             │  │                                    │   │
│  │  ┌─────────┐ ┌─────────┐   │  │  ┌──────────┐  ┌────────────────┐  │   │
│  │  │ Vector  │ │  FTS    │   │  │  │pythonocc │  │  Geometry      │  │   │
│  │  │ Search  │ │ Search  │   │  │  │  STEP    │  │  Analyzers     │  │   │
│  │  │pgvector │ │ts_rank  │   │  │  │  IGES    │  │  • Wall thick  │  │   │
│  │  └─────────┘ └─────────┘   │  │  └──────────┘  │  • Draft angle │  │   │
│  │  ┌─────────────────────┐   │  │  ┌──────────┐  │  • Undercuts   │  │   │
│  │  │   Hybrid Rerank     │   │  │  │ trimesh  │  │  • Proj. area  │  │   │
│  │  │   Cohere/Cross-enc  │   │  │  │   STL    │  │  • Ribs check  │  │   │
│  │  └─────────────────────┘   │  │  └──────────┘  └────────────────┘  │   │
│  │                             │  │                                    │   │
│  │  Embeddings: text-embed-3   │  │  Output: glTF + Metadata + DFM    │   │
│  └─────────────────────────────┘  └────────────────────────────────────┘   │
│                               │                                             │
│                               ▼                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                    KNOWLEDGE BASE LAYER                              │   │
│  │                                                                      │   │
│  │  ┌────────────┐ ┌────────────┐ ┌────────────┐ ┌────────────┐       │   │
│  │  │ Materials  │ │  Formulas  │ │  Defects   │ │  Machines  │       │   │
│  │  │    KB      │ │    KB      │ │    KB      │ │    KB      │       │   │
│  │  │   50+      │ │   33+      │ │   14+      │ │   110+     │       │   │
│  │  └────────────┘ └────────────┘ └────────────┘ └────────────┘       │   │
│  │                                                                      │   │
│  │  ┌────────────┐ ┌────────────┐ ┌────────────┐                       │   │
│  │  │ Tolerances │ │  DFM Rules │ │   Expert   │  Source: mold_eng_kb │   │
│  │  │ DIN 16742  │ │  (NEW)     │ │ Knowledge  │  + CAD Analyzer      │   │
│  │  │ ISO 20457  │ │ Rib rules  │ │ practices  │                       │   │
│  │  └────────────┘ └────────────┘ └────────────┘                       │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 🔄 Self-RAG Flow

### Jak działa Self-RAG?

Self-RAG to zaawansowana architektura RAG z **wbudowaną weryfikacją** odpowiedzi. System nie tylko pobiera kontekst i generuje odpowiedź, ale również sprawdza:

1. **ISREL** (Is Retrieved?) - Czy pobrany kontekst jest relevantny?
2. **ISSUP** (Is Supported?) - Czy odpowiedź jest poparta kontekstem?

### Szczegółowy flow

```
┌──────────────────────────────────────────────────────────────────────────┐
│                         SELF-RAG DETAILED FLOW                            │
└──────────────────────────────────────────────────────────────────────────┘

USER QUERY: "Dlaczego mam srebrne smugi na PA66?"
                    │
                    ▼
┌──────────────────────────────────────────────────────────────────────────┐
│ STEP 1: QUERY ANALYSIS                                                    │
│                                                                           │
│   Intent: TROUBLESHOOTING                                                 │
│   Entities:                                                               │
│     - defect: "srebrne_smugi" (silver_streaks)                           │
│     - material: "PA66"                                                    │
│   Confidence: 0.95                                                        │
│   Agent: troubleshooting_agent                                            │
└──────────────────────────────────────────────────────────────────────────┘
                    │
                    ▼
┌──────────────────────────────────────────────────────────────────────────┐
│ STEP 2: RETRIEVAL (Iteration 1)                                          │
│                                                                           │
│   Queries generated:                                                      │
│     1. "srebrne smugi silver streaks PA66 przyczyny"                     │
│     2. "PA66 wilgoć suszenie higroskopijny"                              │
│     3. "splay marks polyamide troubleshooting"                           │
│                                                                           │
│   Vector search: 20 chunks                                                │
│   FTS boost: +5 chunks (PA66 specific)                                   │
│   Rerank: top 10 chunks                                                   │
│                                                                           │
│   Retrieved chunks:                                                       │
│     [1] D001_silver_streaks: Srebrne smugi to... (score: 0.92)           │
│     [2] PA66_drying: PA66 wymaga suszenia 80°C... (score: 0.88)          │
│     [3] C001_moisture: Wilgoć w materiale... (score: 0.85)               │
│     ...                                                                   │
└──────────────────────────────────────────────────────────────────────────┘
                    │
                    ▼
┌──────────────────────────────────────────────────────────────────────────┐
│ STEP 3: ISREL CHECK                                                       │
│                                                                           │
│   Question: Czy kontekst zawiera info o:                                 │
│     ✅ Srebrnych smugach - TAK                                            │
│     ✅ Przyczynach dla PA66 - TAK                                         │
│     ✅ Parametrach suszenia - TAK                                         │
│     ✅ Rozwiązaniach - TAK                                                │
│                                                                           │
│   ISREL Score: 0.89 ✅ (threshold: 0.7)                                   │
│   Decision: PROCEED to generation                                         │
│                                                                           │
│   (Gdyby score < 0.7: dodatkowe retrieval, max 3 iteracje)               │
└──────────────────────────────────────────────────────────────────────────┘
                    │
                    ▼
┌──────────────────────────────────────────────────────────────────────────┐
│ STEP 4: GENERATION                                                        │
│                                                                           │
│   Agent: troubleshooting_agent (GPT-4o)                                  │
│   Context: 10 chunks                                                      │
│   Material context: PA66 specific                                         │
│                                                                           │
│   Generated response:                                                     │
│   "Srebrne smugi na PA66 to w 90% przypadków WILGOĆ.                     │
│                                                                           │
│   PA66 jest silnie higroskopijny - absorbuje do 2.5% wilgoci.            │
│   Wymagane suszenie: 80°C przez 4h w suszarce z osuszaczem.              │
│   Max wilgotność przed wtryskiem: 0.2%                                    │
│                                                                           │
│   Inne przyczyny (10%):                                                   │
│   - Degradacja termiczna - obniż temp. cylindra o 10-15°C                │
│   - Uwięzione powietrze - zmniejsz prędkość wtrysku                      │
│                                                                           │
│   Quick test: Podgrzej granulat na 120°C - jeśli paruje = wilgoć"        │
└──────────────────────────────────────────────────────────────────────────┘
                    │
                    ▼
┌──────────────────────────────────────────────────────────────────────────┐
│ STEP 5: ISSUP CHECK                                                       │
│                                                                           │
│   Weryfikacja każdego twierdzenia:                                       │
│                                                                           │
│   ✅ "90% przypadków WILGOĆ" → D001.causes[0].probability: 50%+          │
│      (Dla PA66 score podwyższony do ~90%)                                │
│   ✅ "higroskopijny 2.5%" → PA66.hygroscopic_absorption: 2.5%            │
│   ✅ "80°C przez 4h" → PA66.drying.temp: 80, time: 4h                    │
│   ✅ "max 0.2%" → PA66.drying.max_moisture: 0.2%                         │
│   ✅ "obniż o 10-15°C" → D001.C002.solutions                             │
│   ⚠️ "Quick test 120°C" → wiedza ekspercka (nie w bazie)                 │
│                                                                           │
│   ISSUP Score: 0.85 ✅                                                    │
│   Unsupported claims: 1 (quick test - ale to OK, wiedza ogólna)         │
│   Hallucination risk: LOW                                                 │
└──────────────────────────────────────────────────────────────────────────┘
                    │
                    ▼
┌──────────────────────────────────────────────────────────────────────────┐
│ STEP 6: FINAL RESPONSE                                                    │
│                                                                           │
│   Confidence: (0.89 + 0.85) / 2 = 0.87                                   │
│   Retrieval iterations: 1                                                 │
│   Sources: D001_silver_streaks, PA66_datasheet, C001_moisture            │
│                                                                           │
│   Warnings: []                                                            │
│   (Brak ostrzeżeń - wszystko poparte)                                    │
│                                                                           │
│   Response time: ~2.5s                                                    │
└──────────────────────────────────────────────────────────────────────────┘
```

---

## 📦 Integracja z mold_engineering_knowledge

### Mapa batchy do funkcjonalności RAG

```
┌─────────────────────────────────────────────────────────────────────────────┐
│              MOLD_ENGINEERING_KNOWLEDGE → RAG MAPPING                       │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  BATCH 1: Cavity Design                                                    │
│  └── → Walidacja projektu formy                                            │
│      → Obliczenia ugięcia płyty (F001)                                     │
│      → Min. grubość ścianki (F002)                                         │
│                                                                             │
│  BATCH 2: Clamping Force                                                   │
│  └── → Agent Machine Selection                                             │
│      → Dobór wtryskarki (F004, F005)                                       │
│      → Safety factor (F006)                                                │
│                                                                             │
│  BATCH 3: Core & Ejection                                                  │
│  └── → Troubleshooting wypychania                                          │
│      → Kąty pochylenia (F008)                                              │
│      → Siła wypychania (F009)                                              │
│                                                                             │
│  BATCH 4: Cooling System                                                   │
│  └── → Optymalizacja cyklu                                                 │
│      → Czas chłodzenia Menges (F011)                                       │
│      → Czas uproszczony (F012)                                             │
│      → Reynolds number (F014)                                              │
│      50+ właściwości termicznych materiałów                                │
│                                                                             │
│  BATCH 5: Gates & Runners                                                  │
│  └── → Diagnostyka przepływu                                               │
│      → Średnica przewężki (F016)                                           │
│      → Shear rate (F019) - KLUCZOWE dla burn marks                        │
│      → Czas zamarzania przewężki (F021)                                    │
│                                                                             │
│  BATCH 6: Shrinkage & Warpage ⭐ KLUCZOWY                                  │
│  └── → Agent Troubleshooting (warpage, sink marks)                        │
│      → Skurcz liniowy (F022) dla 50+ materiałów                           │
│      → Sink mark prediction (F024)                                         │
│      → Warpage estimation (F025)                                           │
│      → Differential shrinkage dla GF (F026)                                │
│      Dane anizotropii dla PA-GF, PBT-GF, PP-GF...                         │
│                                                                             │
│  BATCH 7: Core Pulling Mechanisms                                          │
│  └── → Diagnostyka mechaniczna                                             │
│      → Siła suwaka (F027)                                                  │
│      → Kąt liftera (F028)                                                  │
│      → Wear block sizing (F030)                                            │
│                                                                             │
│  BATCH 8: Cycle Time & Machines ⭐ KLUCZOWY                                │
│  └── → Agent Parameters                                                    │
│      → Całkowity czas cyklu (F031)                                         │
│      → Machine selection algorithm (F033)                                  │
│      110+ specyfikacji wtryskarek                                          │
│      Temperatury przetwórstwa dla 50+ materiałów                          │
│                                                                             │
│  BATCH 9: Ejection & Tolerances ⭐ KLUCZOWY                                │
│  └── → Agent Tolerance                                                     │
│      → Siła wypychania Kazmer/Walsh (F034, F035)                          │
│      → Tolerancje DIN 16742 (F037)                                         │
│      → GD&T recommendations ISO 10135 (F038)                               │
│      Grupy tolerancji dla wszystkich materiałów                           │
│                                                                             │
│  RAZEM: 12,000+ linii kodu, 33+ formuł, 50+ materiałów, 110+ maszyn       │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 🖥️ Integracja CAD Viewer

### Architektura CAD + RAG

System integruje profesjonalny CAD Viewer z asystentem AI, umożliwiając analizę geometrii 3D w kontekście wtrysku.

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                       CAD + RAG INTEGRATION FLOW                            │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│   USER UPLOADS STEP/IGES/STL                                                │
│              │                                                              │
│              ▼                                                              │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                    CAD PROCESSING PIPELINE                           │  │
│   │                                                                      │  │
│   │   STEP/IGES ──▶ pythonocc-core ──▶ B-rep ──▶ Tessellation          │  │
│   │       STL ──▶ trimesh ───────────────────────────┘                  │  │
│   │                                        │                             │  │
│   │                                        ▼                             │  │
│   │   ┌─────────────────────────────────────────────────────────────┐   │  │
│   │   │              GEOMETRY ANALYZERS                              │   │  │
│   │   │   ┌─────────────┐ ┌─────────────┐ ┌─────────────┐           │   │  │
│   │   │   │ Wall Thick. │ │ Draft Angle │ │  Undercuts  │           │   │  │
│   │   │   │ min/max/avg │ │ <1° detect  │ │ slide/lifter│           │   │  │
│   │   │   └─────────────┘ └─────────────┘ └─────────────┘           │   │  │
│   │   │   ┌─────────────┐ ┌─────────────┐ ┌─────────────┐           │   │  │
│   │   │   │ Proj. Area  │ │ Rib Check   │ │   Volume    │           │   │  │
│   │   │   │ XY/XZ/YZ    │ │ 2/3 rule    │ │ shot size   │           │   │  │
│   │   │   └─────────────┘ └─────────────┘ └─────────────┘           │   │  │
│   │   └─────────────────────────────────────────────────────────────┘   │  │
│   │                                        │                             │  │
│   │                                        ▼                             │  │
│   │   ┌──────────────────┐    ┌──────────────────────────────────┐      │  │
│   │   │  glTF for        │    │  DFM Analysis Results            │      │  │
│   │   │  Three.js render │    │  • moldability_score: 72         │      │  │
│   │   │  (LOD: low/med/  │    │  • issues: [{type, severity}]    │      │  │
│   │   │   high)          │    │  • recommendations: [...]        │      │  │
│   │   └──────────────────┘    └──────────────────────────────────┘      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│              │                              │                               │
│              ▼                              ▼                               │
│   ┌─────────────────────┐    ┌─────────────────────────────────────────┐  │
│   │    CAD VIEWER       │    │         RAG CONTEXT ENRICHMENT          │  │
│   │    (Frontend)       │    │                                         │  │
│   │  • 3D rendering     │    │  User query: "Dobierz wtryskarkę"       │  │
│   │  • Display modes    │    │            +                            │  │
│   │  • Clipping planes  │    │  Geometry: proj_area=96cm², vol=125cm³  │  │
│   │  • Measurements     │    │            +                            │  │
│   │  • Issue highlights │    │  Material: PA66-GF30 (P=500bar)         │  │
│   └─────────────────────┘    │            ↓                            │  │
│              │               │  AI: "Siła zwarcia = 96×500×1.1 = 53t   │  │
│              │               │       Rekomendacja: ENGEL e-motion 80"  │  │
│              ▼               └─────────────────────────────────────────┘  │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                    GEOMETRY HIGHLIGHTS IN 3D                         │  │
│   │                                                                      │  │
│   │   AI response includes coordinates of detected issues:               │  │
│   │   • Red markers for errors (insufficient draft)                      │  │
│   │   • Yellow markers for warnings (wall variation)                     │  │
│   │   • Highlighted faces in viewer                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Obsługiwane formaty CAD

| Format | Rozszerzenia | Biblioteka | Uwagi |
|--------|--------------|------------|-------|
| **STEP** | .stp, .step | pythonocc-core | ISO 10303, najbardziej uniwersalny |
| **IGES** | .igs, .iges | pythonocc-core | Starszy format, szeroko wspierany |
| **STL** | .stl | trimesh | Tylko mesh, bez B-rep |
| **glTF/GLB** | .gltf, .glb | Three.js | Format renderingu (output) |

### Funkcje CAD Viewer

| Funkcja | Opis | Zastosowanie dla wtrysku |
|---------|------|-------------------------|
| **6 Display Modes** | Solid, wireframe, edges, transparent, x-ray, solid+edges | Inspekcja geometrii |
| **Clipping Planes** | Max 6 płaszczyzn tnących real-time | Analiza przekrojów, grubości |
| **Measurements** | Odległość, kąt, powierzchnia | Weryfikacja wymiarów |
| **Mesh Generation** | Surface mesh z quality metrics | Export do FEM (Nastran, Abaqus) |
| **LOD System** | 3 poziomy szczegółowości | Wydajność dla dużych modeli |

### Geometry Agent - nowy agent DFM

```python
# Nowy agent do analizy Design for Moldability
geometry_agent = Agent(
    "openai:gpt-4o",
    result_type=GeometryAssessment,
    tools=[
        assess_wall_thickness,      # Analiza grubości ścianek
        check_draft_angles,         # Sprawdzenie kątów pochylenia
        detect_undercuts,           # Wykrywanie podcięć
        evaluate_rib_design,        # Ocena żeber (reguła 2/3)
        calculate_projected_area,   # Pole rzutu dla clamping force
        estimate_cooling_time,      # Szacowanie czasu chłodzenia
    ]
)
```

---

## 🛠️ Stack technologiczny

### Backend

| Komponent | Technologia | Wersja | Rola |
|-----------|-------------|--------|------|
| **Framework** | FastAPI | 0.109+ | REST API, async |
| **Agent Framework** | Pydantic AI | 0.0.24+ | Type-safe agents |
| **ORM** | SQLAlchemy | 2.0+ | Async database access |
| **Database** | PostgreSQL | 16+ | Primary storage |
| **Vector Store** | pgvector | 0.7+ | Similarity search |
| **Task Queue** | Celery | 5.3+ | Async CAD conversion |
| **Message Broker** | Redis | 7+ | Celery backend |
| **Object Storage** | MinIO | latest | CAD files storage |
| **CAD Kernel** | pythonocc-core | 7.7+ | STEP/IGES processing |
| **Mesh Processing** | trimesh | 4.1+ | STL processing |
| **Embeddings** | OpenAI | text-embedding-3-small | 1536 dimensions |
| **LLM Generation** | OpenAI | GPT-4o | Main generation |
| **LLM Verification** | OpenAI | GPT-4o-mini | ISREL/ISSUP |

### Frontend

| Komponent | Technologia | Wersja | Rola |
|-----------|-------------|--------|------|
| **Framework** | React | 18.3+ | UI components |
| **Language** | TypeScript | 5.6+ | Type safety |
| **Build Tool** | Vite | 6.0+ | Fast dev server |
| **3D Engine** | Three.js | 0.171+ | WebGL rendering |
| **State** | Zustand | 5.0+ | Global state |
| **Styling** | CSS Modules | - | Scoped styles |
| **Font** | Poppins | - | Typography |
| **Icons** | Lucide React | - | SVG icons |

---

## 📁 Struktura projektu

```
injection_molding_assistant/
│
├── src/
│   ├── __init__.py
│   ├── main.py                      # FastAPI entry point
│   ├── config.py                    # Configuration management
│   │
│   ├── agents/                      # Pydantic AI agents
│   │   ├── __init__.py
│   │   ├── query_analyzer.py        # Intent + entity extraction
│   │   ├── parameters_agent.py      # Processing parameters
│   │   ├── troubleshooting_agent.py # Defect diagnosis
│   │   ├── calculation_agent.py     # Engineering calculations
│   │   ├── machine_agent.py         # Machine selection
│   │   ├── tolerance_agent.py       # DIN 16742 / GD&T
│   │   └── self_rag.py              # ISREL + ISSUP
│   │
│   ├── knowledge/                   # Knowledge base wrappers
│   │   ├── __init__.py
│   │   ├── materials_kb.py          # 50+ materials database
│   │   ├── formulas_kb.py           # 33+ formulas
│   │   ├── defects_kb.py            # 14+ defects
│   │   ├── machines_kb.py           # 110+ machines
│   │   └── tolerances_kb.py         # DIN 16742 tables
│   │
│   ├── retrieval/                   # RAG retrieval
│   │   ├── __init__.py
│   │   ├── embeddings.py            # OpenAI embeddings
│   │   ├── vector_store.py          # pgvector operations
│   │   ├── full_text.py             # PostgreSQL FTS
│   │   ├── hybrid.py                # Hybrid search
│   │   └── reranker.py              # Cohere rerank
│   │
│   ├── database/                    # Database layer
│   │   ├── __init__.py
│   │   ├── models.py                # SQLAlchemy models
│   │   ├── connection.py            # Async connection
│   │   └── migrations/              # Alembic migrations
│   │
│   └── api/                         # API routes
│       ├── __init__.py
│       ├── chat.py                  # Chat endpoint
│       ├── materials.py             # Materials API
│       ├── calculations.py          # Calculations API
│       └── machines.py              # Machines API
│
├── data/                            # Data files
│   ├── materials/                   # Material datasheets
│   ├── formulas/                    # Formula definitions
│   ├── defects/                     # Defect knowledge
│   ├── machines/                    # Machine specs
│   ├── tolerances/                  # Tolerance tables
│   └── expert_knowledge/            # Expert articles
│
├── mold_engineering_knowledge/      # Engineering package
│   ├── __init__.py
│   ├── batch_01_cavity_design.py
│   ├── batch_02_clamping_force.py
│   ├── batch_03_core_ejection.py
│   ├── batch_04_cooling.py
│   ├── batch_05_gates_runners.py
│   ├── batch_06_shrinkage.py
│   ├── batch_07_core_pulling.py
│   ├── batch_08_cycle_time.py
│   └── batch_09_tolerances.py
│
├── scripts/                         # Utility scripts
│   ├── init_db.py                   # Database initialization
│   ├── index_documents.py           # Document indexing
│   ├── index_formulas.py            # Formula indexing
│   ├── index_machines.py            # Machine indexing
│   └── test_queries.py              # Query testing
│
├── frontend/                        # Streamlit app
│   ├── app.py                       # Main app
│   ├── pages/
│   │   ├── chat.py                  # Chat interface
│   │   ├── materials.py             # Materials browser
│   │   ├── calculations.py          # Calculator
│   │   └── machines.py              # Machine selector
│   └── components/
│       ├── sidebar.py
│       └── charts.py
│
├── tests/                           # Test suite
│   ├── test_agents/
│   ├── test_retrieval/
│   ├── test_knowledge/
│   └── test_api/
│
├── docker/
│   ├── Dockerfile
│   └── docker-compose.yml
│
├── requirements.txt
├── pyproject.toml
└── README.md
```

---

## ⚙️ Konfiguracja

### Environment variables

```bash
# .env

# OpenAI
OPENAI_API_KEY=sk-...
OPENAI_EMBEDDING_MODEL=text-embedding-3-small
OPENAI_CHAT_MODEL=gpt-4o
OPENAI_MINI_MODEL=gpt-4o-mini

# Database
DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/injection_rag
PGVECTOR_DIMENSION=1536

# Cohere (optional)
COHERE_API_KEY=...

# Self-RAG settings
SELFRAG_MAX_ITERATIONS=3
SELFRAG_RELEVANCE_THRESHOLD=0.7
SELFRAG_SUPPORT_THRESHOLD=0.7

# Retrieval settings
VECTOR_TOP_K=20
RERANK_TOP_K=10
FTS_BOOST=1.5

# Logging
LOG_LEVEL=INFO
```

### Config class

```python
# src/config.py

from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings."""
    
    # OpenAI
    openai_api_key: str
    openai_embedding_model: str = "text-embedding-3-small"
    openai_chat_model: str = "gpt-4o"
    openai_mini_model: str = "gpt-4o-mini"
    
    # Database
    database_url: str
    pgvector_dimension: int = 1536
    
    # Cohere
    cohere_api_key: str = ""
    
    # Self-RAG
    selfrag_max_iterations: int = 3
    selfrag_relevance_threshold: float = 0.7
    selfrag_support_threshold: float = 0.7
    
    # Retrieval
    vector_top_k: int = 20
    rerank_top_k: int = 10
    fts_boost: float = 1.5
    
    class Config:
        env_file = ".env"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
```

---

## 🚀 Quick Start

### 1. Instalacja

```bash
# Clone repo
git clone https://github.com/your-org/injection-molding-assistant.git
cd injection-molding-assistant

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or: venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt

# Install mold_engineering_knowledge
pip install -e ./mold_engineering_knowledge
```

### 2. Database setup

```bash
# Start PostgreSQL with pgvector
docker-compose up -d postgres

# Run migrations
alembic upgrade head

# Index documents
python scripts/init_db.py
python scripts/index_documents.py
python scripts/index_formulas.py
python scripts/index_machines.py
```

### 3. Run application

```bash
# Start API
uvicorn src.main:app --reload --port 8000

# Start Streamlit (another terminal)
streamlit run frontend/app.py --server.port 8501
```

### 4. Test query

```bash
curl -X POST "http://localhost:8000/api/chat" \
  -H "Content-Type: application/json" \
  -d '{"query": "Jakie parametry wtrysku dla PA66-GF30?"}'
```

---

**Przejdź do [Rozdział 2: Knowledge Base - Materiały →](chapter_02_materials.md)**
