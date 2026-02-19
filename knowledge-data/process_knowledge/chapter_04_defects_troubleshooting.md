# Rozdział 4: Knowledge Base - Wady Wtryskowe (Troubleshooting)

## 🎯 Cel modułu

Moduł wad wtryskowych to **kluczowy komponent diagnostyczny** systemu RAG. Zawiera szczegółowe opisy **12+ typów wad**, przyczyny z wagami procentowymi, drzewa diagnostyczne i rozwiązania krok-po-kroku. Integruje się z formułami z Batch 6 (Shrinkage & Warpage) i Batch 9 (Tolerances).

---

## 📊 Katalog wad wtryskowych

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    INJECTION MOLDING DEFECTS CATALOG                        │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  WADY POWIERZCHNIOWE (Surface Defects)                                      │
│  ├── D001: Srebrne smugi (Silver Streaks / Splay Marks)                    │
│  ├── D002: Przypalenia (Burn Marks / Diesel Effect)                        │
│  ├── D003: Linie płynięcia (Flow Lines / Flow Marks)                       │
│  ├── D004: Linie łączenia (Weld Lines / Knit Lines)                        │
│  ├── D005: Jetting (strumieniowanie)                                       │
│  └── D006: Delaminacja (Delamination)                                       │
│                                                                             │
│  WADY WYMIAROWE (Dimensional Defects)                                       │
│  ├── D007: Wypaczenia (Warpage)                              ← BATCH 6     │
│  ├── D008: Zapadnięcia (Sink Marks)                          ← BATCH 6     │
│  └── D009: Odchyłki wymiarowe (Dimensional Deviation)        ← BATCH 9     │
│                                                                             │
│  WADY STRUKTURALNE (Structural Defects)                                     │
│  ├── D010: Niedolewy (Short Shots)                                         │
│  ├── D011: Pęcherze / Pustki (Bubbles / Voids)                             │
│  └── D012: Kruchość (Brittleness)                                          │
│                                                                             │
│  WADY MECHANICZNE (Mechanical Defects)                                      │
│  ├── D013: Wypływka (Flash)                                                │
│  └── D014: Ślady wypychaczy (Ejector Marks)                  ← BATCH 9     │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 🗃️ Struktura bazy wad

### Schemat definicji wady

```python
# src/knowledge/defects_kb.py

"""
Kompletna baza wad wtryskowych dla systemu RAG.
Integracja z mold_engineering_knowledge v1.7.0.

Zawiera:
- 14 typów wad z pełną dokumentacją
- Przyczyny z wagami procentowymi
- Drzewa diagnostyczne
- Rozwiązania krok-po-kroku
- Integrację z formułami obliczeniowymi
"""

from pydantic import BaseModel, Field
from typing import Dict, List, Any, Optional
from enum import Enum


# =============================================================================
# ENUMERACJE
# =============================================================================

class DefectCategory(str, Enum):
    """Kategorie wad wtryskowych."""
    SURFACE = "surface"           # Wady powierzchniowe
    DIMENSIONAL = "dimensional"   # Wady wymiarowe
    STRUCTURAL = "structural"     # Wady strukturalne
    MECHANICAL = "mechanical"     # Wady mechaniczne
    AESTHETIC = "aesthetic"       # Wady estetyczne


class DefectSeverity(str, Enum):
    """Poziom krytyczności wady."""
    CRITICAL = "critical"   # Dyskwalifikuje wyrób - STOP produkcji
    HIGH = "high"          # Wymaga natychmiastowej naprawy
    MEDIUM = "medium"      # Do naprawy przy okazji
    LOW = "low"            # Kosmetyczna, akceptowalna w niektórych przypadkach


class CauseCategory(str, Enum):
    """Kategorie przyczyn."""
    MATERIAL = "material"           # Związane z materiałem
    MACHINE = "machine"             # Parametry maszyny
    MOLD = "mold"                   # Konstrukcja/stan formy
    PROCESS = "process"             # Parametry procesu
    ENVIRONMENT = "environment"     # Warunki otoczenia
    OPERATOR = "operator"           # Błąd operatora


# =============================================================================
# MODELE PYDANTIC
# =============================================================================

class DefectCause(BaseModel):
    """Przyczyna wady z wagą i rozwiązaniem."""
    cause_id: str
    description_pl: str
    description_en: str
    category: CauseCategory
    probability_percent: int = Field(..., ge=0, le=100, description="Prawdopodobieństwo [%]")
    
    # Diagnostyka
    how_to_identify: str = Field(..., description="Jak zidentyfikować tę przyczynę")
    quick_test: Optional[str] = Field(default=None, description="Szybki test diagnostyczny")
    
    # Rozwiązania
    solutions: List[str] = Field(..., description="Lista rozwiązań w kolejności priorytetu")
    
    # Powiązane formuły (jeśli obliczenia mogą pomóc)
    related_formulas: List[str] = Field(default_factory=list)


class DiagnosticStep(BaseModel):
    """Krok w drzewie diagnostycznym."""
    step_id: str
    question: str
    yes_action: str  # Co robić jeśli TAK
    no_action: str   # Co robić jeśli NIE
    yes_next_step: Optional[str] = None  # ID następnego kroku jeśli TAK
    no_next_step: Optional[str] = None   # ID następnego kroku jeśli NIE


class DefectDefinition(BaseModel):
    """Kompletna definicja wady dla RAG."""
    
    # Identyfikacja
    defect_id: str = Field(..., description="Unikalny ID (D001, D002...)")
    name_pl: str = Field(..., description="Nazwa polska")
    name_en: str = Field(..., description="Nazwa angielska")
    aliases: List[str] = Field(default_factory=list, description="Alternatywne nazwy")
    
    # Klasyfikacja
    category: DefectCategory
    severity: DefectSeverity
    
    # Opis
    description_pl: str = Field(..., description="Szczegółowy opis po polsku")
    visual_description: str = Field(..., description="Jak wygląda wada")
    
    # Materiały podatne
    affected_materials: List[str] = Field(default_factory=list)
    most_common_in: List[str] = Field(default_factory=list)
    
    # Przyczyny
    causes: List[DefectCause]
    
    # Diagnostyka
    diagnostic_tree: List[DiagnosticStep] = Field(default_factory=list)
    first_diagnostic_step: str = Field(..., description="ID pierwszego kroku diagnostyki")
    
    # Quick wins - szybkie rozwiązania do wypróbowania
    quick_wins: List[str] = Field(default_factory=list)
    
    # Prewencja
    prevention_tips: List[str] = Field(default_factory=list)
    
    # Powiązane formuły
    related_formulas: List[str] = Field(default_factory=list)
    
    # Powiązane wady (często występują razem)
    related_defects: List[str] = Field(default_factory=list)
    
    # Słowa kluczowe dla wyszukiwania
    keywords: List[str] = Field(default_factory=list)


# =============================================================================
# BAZA WAD - WADY POWIERZCHNIOWE
# =============================================================================

DEFECTS_SURFACE = {
    
    "D001_silver_streaks": {
        "defect_id": "D001",
        "name_pl": "Srebrne smugi",
        "name_en": "Silver Streaks / Splay Marks",
        "aliases": ["splay marks", "moisture streaks", "srebrzyste smugi", "smugi wilgociowe"],
        
        "category": DefectCategory.SURFACE,
        "severity": DefectSeverity.HIGH,
        
        "description_pl": """
Srebrne smugi to srebrzyste, matowe pasma na powierzchni wypraski, 
zorientowane w kierunku płynięcia tworzywa. Są wynikiem obecności 
gazów (wilgoć, rozkład, powietrze) w tworzywie podczas wtrysku.

Najczęstsza przyczyna: WILGOĆ w materiale higroskopijnym!
""",
        
        "visual_description": """
- Srebrzyste, błyszczące smugi na powierzchni
- Zorientowane wzdłuż kierunku przepływu
- Często promieniście od przewężki
- Matowy, "pochmurny" wygląd
- Mogą przypominać włosy lub nitki
""",
        
        "affected_materials": ["PA6", "PA66", "PC", "PBT", "PET", "PMMA", "ABS", "wszystkie higroskopijne"],
        "most_common_in": ["PA6", "PA66", "PC", "PBT"],
        
        "causes": [
            {
                "cause_id": "C001_moisture",
                "description_pl": "Wilgoć w materiale",
                "description_en": "Moisture in material",
                "category": CauseCategory.MATERIAL,
                "probability_percent": 50,
                
                "how_to_identify": """
1. Sprawdź czy materiał był suszony
2. Zmierz wilgotność wilgotnościomierzem
3. Jeśli smugi od samego początku produkcji = wilgoć
4. PA, PC - najbardziej wrażliwe
""",
                "quick_test": "Podgrzej granulat na 120°C przez 30 min - jeśli paruje = wilgoć",
                
                "solutions": [
                    "1. NATYCHMIAST wysusz materiał w suszarce z osuszaczem",
                    "2. Sprawdź parametry suszenia: PA 80°C/4h, PC 120°C/4h",
                    "3. Sprawdź punkt rosy suszarki (<-30°C)",
                    "4. Sprawdź czy lej jest izolowany/podgrzewany",
                    "5. Zmniejsz ilość materiału w leju (max na 2h produkcji)"
                ],
                
                "related_formulas": []
            },
            {
                "cause_id": "C002_degradation",
                "description_pl": "Degradacja termiczna materiału",
                "description_en": "Thermal degradation",
                "category": CauseCategory.PROCESS,
                "probability_percent": 25,
                
                "how_to_identify": """
1. Smugi pojawiły się po zmianie parametrów
2. Materiał długo w cylindrze (mały wtrysk na dużej maszynie)
3. Wysoka temperatura cylindra
4. Żółknięcie materiału
""",
                "quick_test": "Zrób oczyszczenie cylindra - jeśli wycieka brązowy/żółty materiał = degradacja",
                
                "solutions": [
                    "1. Obniż temperaturę cylindra o 10-20°C",
                    "2. Skróć czas cyklu",
                    "3. Sprawdź czas przebywania (max wg karty materiałowej)",
                    "4. Użyj mniejszego cylindra jeśli możliwe",
                    "5. Wyczyść cylinder przed zmianą materiału"
                ],
                
                "related_formulas": ["F031_cycle_time"]
            },
            {
                "cause_id": "C003_air_entrapment",
                "description_pl": "Uwięzione powietrze",
                "description_en": "Air entrapment",
                "category": CauseCategory.PROCESS,
                "probability_percent": 15,
                
                "how_to_identify": """
1. Smugi w określonych miejscach (nie losowo)
2. Smugi po zmianie prędkości wtrysku
3. Smugi przy przewężce = powietrze zasysane
""",
                "quick_test": "Zwolnij prędkość wtrysku o 30% - jeśli smugi znikają = powietrze",
                
                "solutions": [
                    "1. Zmniejsz prędkość wtrysku (szczególnie na początku)",
                    "2. Zwiększ przeciwciśnienie",
                    "3. Sprawdź odpowietrzenie formy",
                    "4. Zastosuj profil prędkości (wolno→szybko)",
                    "5. Sprawdź uszczelkę dyszy"
                ],
                
                "related_formulas": []
            },
            {
                "cause_id": "C004_shear",
                "description_pl": "Nadmierne ścinanie (degradacja mechaniczna)",
                "description_en": "Excessive shear",
                "category": CauseCategory.PROCESS,
                "probability_percent": 10,
                
                "how_to_identify": """
1. Smugi tylko przy przewężce lub w wąskich przekrojach
2. Wysokie ciśnienie wtrysku
3. Mała przewężka + szybki wtrysk
""",
                "quick_test": "Oblicz shear rate - jeśli >40000 1/s dla PC = za wysoki",
                
                "solutions": [
                    "1. Zwiększ średnicę przewężki",
                    "2. Zmniejsz prędkość wtrysku",
                    "3. Zwiększ temperaturę stopu (lepsza płynność)",
                    "4. Zmień typ przewężki (np. fan gate)"
                ],
                
                "related_formulas": ["F019_shear_rate_gate", "F016_gate_diameter"]
            }
        ],
        
        "diagnostic_tree": [
            {
                "step_id": "S1",
                "question": "Czy materiał był suszony zgodnie z kartą materiałową?",
                "yes_action": "Przejdź do S2",
                "no_action": "WYSUSZ MATERIAŁ! To najprawdopodobniej wilgoć.",
                "yes_next_step": "S2",
                "no_next_step": None
            },
            {
                "step_id": "S2",
                "question": "Czy wilgotność materiału jest poniżej limitu? (PA<0.2%, PC<0.02%)",
                "yes_action": "Przejdź do S3",
                "no_action": "Wydłuż czas suszenia lub obniż punkt rosy suszarki",
                "yes_next_step": "S3",
                "no_next_step": None
            },
            {
                "step_id": "S3",
                "question": "Czy smugi pojawiły się po zmianie parametrów?",
                "yes_action": "Przywróć poprzednie parametry - problem z procesem",
                "no_action": "Przejdź do S4",
                "yes_next_step": None,
                "no_next_step": "S4"
            },
            {
                "step_id": "S4",
                "question": "Czy materiał długo stoi w cylindrze (>5 min)?",
                "yes_action": "Degradacja termiczna - skróć cykl lub użyj mniejszego cylindra",
                "no_action": "Przejdź do S5",
                "yes_next_step": None,
                "no_next_step": "S5"
            },
            {
                "step_id": "S5",
                "question": "Czy smugi są głównie przy przewężce?",
                "yes_action": "Problem z przewężką - sprawdź shear rate, zwiększ średnicę",
                "no_action": "Sprawdź odpowietrzenie formy i uszczelkę dyszy",
                "yes_next_step": None,
                "no_next_step": None
            }
        ],
        "first_diagnostic_step": "S1",
        
        "quick_wins": [
            "🔥 SUSZENIE - najczęstsza przyczyna!",
            "⬇️ Obniż temp. cylindra o 10°C",
            "⬇️ Zwolnij prędkość wtrysku",
            "⬆️ Zwiększ przeciwciśnienie"
        ],
        
        "prevention_tips": [
            "Zawsze susz materiały higroskopijne",
            "Monitoruj punkt rosy suszarki",
            "Nie przekraczaj max. czasu przebywania",
            "Stosuj izolowane leje",
            "Przechowuj materiał w szczelnych opakowaniach"
        ],
        
        "related_formulas": ["F019_shear_rate_gate", "F016_gate_diameter", "F031_cycle_time"],
        "related_defects": ["D002_burn_marks", "D012_brittleness"],
        
        "keywords": [
            "srebrne smugi", "silver streaks", "splay", "wilgoć", "moisture",
            "degradacja", "PA", "PC", "suszenie", "drying"
        ]
    },
    
    "D002_burn_marks": {
        "defect_id": "D002",
        "name_pl": "Przypalenia (efekt Diesla)",
        "name_en": "Burn Marks / Diesel Effect",
        "aliases": ["diesel effect", "gas burns", "przypalenia", "czarne plamy"],
        
        "category": DefectCategory.SURFACE,
        "severity": DefectSeverity.HIGH,
        
        "description_pl": """
Przypalenia to ciemne (brązowe, czarne) plamy lub smugi na powierzchni wypraski,
powstające w wyniku sprężania i zapłonu powietrza uwięzionego w gnieździe formy
(efekt Diesla) lub degradacji termicznej materiału.

Typowo występują na końcach drogi płynięcia lub w miejscach zbiegania strumieni.
""",
        
        "visual_description": """
- Ciemne (brązowe/czarne) plamy lub smugi
- Najczęściej na końcach przepływu
- W narożnikach i miejscach trudnych do odpowietrzenia
- Mogą być połączone z zapadnięciami
- Powierzchnia może być chropowata w miejscu przypalenia
""",
        
        "affected_materials": ["wszystkie", "szczególnie: POM, PA, PC, ABS"],
        "most_common_in": ["POM", "PC", "ABS"],
        
        "causes": [
            {
                "cause_id": "C001_venting",
                "description_pl": "Niewystarczające odpowietrzenie formy",
                "description_en": "Insufficient venting",
                "category": CauseCategory.MOLD,
                "probability_percent": 45,
                
                "how_to_identify": """
1. Przypalenia zawsze w tym samym miejscu
2. Przypalenia na końcach przepływu
3. Przypalenia w narożnikach formy
4. Przypalenia przy linii łączenia
""",
                "quick_test": "Zwolnij wtrysk na końcu wypełniania - jeśli przypalenie znika = odpowietrzenie",
                
                "solutions": [
                    "1. Dodaj lub pogłęb kanały odpowietrzające",
                    "2. Głębokość odpowietrzenia: 0.02-0.05mm dla większości materiałów",
                    "3. Szerokość: min. 5mm, lepiej 10mm",
                    "4. Wyczyść istniejące odpowietrzenia",
                    "5. Dodaj odpowietrzenie przez wypychacze",
                    "6. Rozważ vacuum venting dla trudnych przypadków"
                ],
                
                "related_formulas": []
            },
            {
                "cause_id": "C002_speed",
                "description_pl": "Zbyt wysoka prędkość wtrysku",
                "description_en": "Excessive injection speed",
                "category": CauseCategory.PROCESS,
                "probability_percent": 30,
                
                "how_to_identify": """
1. Przypalenia pojawiły się po zwiększeniu prędkości
2. Przypalenia losowo w różnych miejscach
3. Wysoki shear rate (>40000 1/s dla PC)
""",
                "quick_test": "Zwolnij wtrysk o 30-50% - jeśli znika = za szybko",
                
                "solutions": [
                    "1. Zmniejsz prędkość wtrysku (szczególnie końcową)",
                    "2. Zastosuj profil prędkości (slow-fast-slow)",
                    "3. Zmniejsz ciśnienie wtrysku",
                    "4. Zwiększ średnicę przewężki"
                ],
                
                "related_formulas": ["F019_shear_rate_gate", "F020_fill_time"]
            },
            {
                "cause_id": "C003_temperature",
                "description_pl": "Zbyt wysoka temperatura",
                "description_en": "Excessive temperature",
                "category": CauseCategory.PROCESS,
                "probability_percent": 20,
                
                "how_to_identify": """
1. Brązowienie/żółknięcie ogólne materiału
2. Dym z dyszy
3. Przekroczona temperatura wg karty materiałowej
""",
                "quick_test": "Obniż temp. cylindra o 20°C - obserwuj efekt",
                
                "solutions": [
                    "1. Obniż temperaturę cylindra",
                    "2. Obniż temperaturę dyszy",
                    "3. Sprawdź czas przebywania",
                    "4. Sprawdź termopary (czy działają poprawnie)"
                ],
                
                "related_formulas": []
            },
            {
                "cause_id": "C004_contamination",
                "description_pl": "Zanieczyszczenie materiału",
                "description_en": "Material contamination",
                "category": CauseCategory.MATERIAL,
                "probability_percent": 5,
                
                "how_to_identify": """
1. Przypalenia losowe, niepowtarzalne
2. Zmiana partii materiału
3. Przemiał zawiera zanieczyszczenia
""",
                "quick_test": "Użyj 100% virgin materiału - jeśli OK = zanieczyszczenie",
                
                "solutions": [
                    "1. Sprawdź jakość przemiału",
                    "2. Oczyść cylinder",
                    "3. Sprawdź magazynowanie materiału",
                    "4. Zmniejsz udział przemiału"
                ],
                
                "related_formulas": []
            }
        ],
        
        "diagnostic_tree": [
            {
                "step_id": "S1",
                "question": "Czy przypalenia są zawsze w tym samym miejscu?",
                "yes_action": "Przejdź do S2 - problem z odpowietrzeniem",
                "no_action": "Przejdź do S4 - problem z procesem lub materiałem",
                "yes_next_step": "S2",
                "no_next_step": "S4"
            },
            {
                "step_id": "S2",
                "question": "Czy przypalenia są na końcu drogi płynięcia?",
                "yes_action": "Dodaj/pogłęb odpowietrzenie w tym miejscu",
                "no_action": "Przejdź do S3",
                "yes_next_step": None,
                "no_next_step": "S3"
            },
            {
                "step_id": "S3",
                "question": "Czy przypalenia są przy linii łączenia (weld line)?",
                "yes_action": "Dodaj odpowietrzenie w miejscu spotkania strumieni",
                "no_action": "Sprawdź czy forma jest czysta i odpowietrzenia drożne",
                "yes_next_step": None,
                "no_next_step": None
            },
            {
                "step_id": "S4",
                "question": "Czy prędkość wtrysku jest wysoka (czas wypełniania <1s)?",
                "yes_action": "Zwolnij wtrysk, szczególnie końcową fazę",
                "no_action": "Przejdź do S5",
                "yes_next_step": None,
                "no_next_step": "S5"
            },
            {
                "step_id": "S5",
                "question": "Czy temperatura cylindra jest blisko górnej granicy?",
                "yes_action": "Obniż temperaturę o 10-20°C",
                "no_action": "Sprawdź jakość materiału i przemiału",
                "yes_next_step": None,
                "no_next_step": None
            }
        ],
        "first_diagnostic_step": "S1",
        
        "quick_wins": [
            "🔧 Wyczyść kanały odpowietrzające",
            "⬇️ Zwolnij prędkość wtrysku na końcu",
            "⬇️ Obniż temperaturę cylindra",
            "📊 Zastosuj profil prędkości (slow-fast-slow)"
        ],
        
        "prevention_tips": [
            "Projektuj formę z odpowietrzeniem 0.02-0.05mm",
            "Umieszczaj odpowietrzenia na końcach przepływu",
            "Regularnie czyść odpowietrzenia",
            "Nie przekraczaj maksymalnej temperatury",
            "Monitoruj shear rate w przewężce"
        ],
        
        "related_formulas": ["F019_shear_rate_gate", "F020_fill_time"],
        "related_defects": ["D001_silver_streaks", "D004_weld_lines"],
        
        "keywords": [
            "przypalenia", "burn marks", "diesel", "odpowietrzenie",
            "venting", "ciemne plamy", "degradacja", "shear"
        ]
    },
    
    "D004_weld_lines": {
        "defect_id": "D004",
        "name_pl": "Linie łączenia",
        "name_en": "Weld Lines / Knit Lines",
        "aliases": ["knit lines", "linie spawania", "linie zgrzewu", "weld marks"],
        
        "category": DefectCategory.SURFACE,
        "severity": DefectSeverity.MEDIUM,
        
        "description_pl": """
Linie łączenia powstają w miejscu spotkania dwóch lub więcej frontów 
płynącego tworzywa. Mogą być widoczne jako linie na powierzchni i/lub
stanowić miejsce osłabienia mechanicznego.

Kąt spotkania frontów:
- <135° = weld line (słabsze)
- >135° = meld line (mocniejsze)
""",
        
        "visual_description": """
- Widoczna linia lub rowek na powierzchni
- Często V-kształtna notka
- Za otworami, bossami, przeszkodami w przepływie
- Przy wielokrotnych przewężkach
- Zmiana połysku/tekstury wzdłuż linii
""",
        
        "affected_materials": ["wszystkie", "gorsze w: PC, PMMA, materiałach GF"],
        "most_common_in": ["PC", "PMMA", "PA_GF", "PC_GF"],
        
        "causes": [
            {
                "cause_id": "C001_low_temp",
                "description_pl": "Zbyt niska temperatura frontu stopu",
                "description_en": "Low melt front temperature",
                "category": CauseCategory.PROCESS,
                "probability_percent": 40,
                
                "how_to_identify": """
1. Wyraźna, widoczna linia
2. Słabe połączenie (pękanie przy linii)
3. Niska temp. formy lub stopu
""",
                "quick_test": "Zwiększ temp. formy o 20°C - obserwuj poprawę",
                
                "solutions": [
                    "1. Zwiększ temperaturę stopu",
                    "2. Zwiększ temperaturę formy (nawet do 100-120°C dla PC)",
                    "3. Zwiększ ciśnienie docisku",
                    "4. Przyspiesz wtrysk (mniejsze ochłodzenie frontu)"
                ],
                
                "related_formulas": ["F011_cooling_time_menges"]
            },
            {
                "cause_id": "C002_design",
                "description_pl": "Konstrukcja wypraski wymusza linie łączenia",
                "description_en": "Part design forces weld lines",
                "category": CauseCategory.MOLD,
                "probability_percent": 30,
                
                "how_to_identify": """
1. Linie zawsze w tym samym miejscu
2. Za otworami lub bossami
3. Przy wielu przewężkach
""",
                "quick_test": "Symulacja Moldflow pokaże lokalizację linii",
                
                "solutions": [
                    "1. Zmień lokalizację przewężki (przesuń linię)",
                    "2. Dodaj overflow wells (pułapki na zimny front)",
                    "3. Zmień geometrię przepływu",
                    "4. Użyj hot runner z sekwencyjnym otwieraniem"
                ],
                
                "related_formulas": ["F016_gate_diameter"]
            },
            {
                "cause_id": "C003_venting",
                "description_pl": "Niewystarczające odpowietrzenie",
                "description_en": "Insufficient venting at weld",
                "category": CauseCategory.MOLD,
                "probability_percent": 20,
                
                "how_to_identify": """
1. Przypalenia przy linii łączenia
2. Wyraźna V-notka
3. Linia w miejscu trudnym do odpowietrzenia
""",
                "quick_test": "Zwolnij wtrysk przy zbliżaniu do linii",
                
                "solutions": [
                    "1. Dodaj odpowietrzenie w miejscu linii",
                    "2. Zastosuj odpowietrzenie przez wypychacze",
                    "3. Vacuum venting dla wymagających części"
                ],
                
                "related_formulas": []
            },
            {
                "cause_id": "C004_flow_imbalance",
                "description_pl": "Niezrównoważony przepływ",
                "description_en": "Unbalanced flow",
                "category": CauseCategory.MOLD,
                "probability_percent": 10,
                
                "how_to_identify": """
1. Linia nie tam gdzie oczekiwano
2. Różne grubości ścianek powodują różne prędkości
3. Niesymetryczny przepływ
""",
                "quick_test": "Short shot analysis - obserwuj wzorzec wypełniania",
                
                "solutions": [
                    "1. Zrównoważ przepływ przez zmianę geometrii runnerów",
                    "2. Zastosuj flow leaders/restrictors",
                    "3. Zmień lokalizację przewężki"
                ],
                
                "related_formulas": ["F017_runner_diameter"]
            }
        ],
        
        "diagnostic_tree": [
            {
                "step_id": "S1",
                "question": "Czy linia łączenia jest wyraźnie widoczna?",
                "yes_action": "Przejdź do S2",
                "no_action": "Linia akceptowalna - rozważ optymalizację tylko jeśli wymagana",
                "yes_next_step": "S2",
                "no_next_step": None
            },
            {
                "step_id": "S2",
                "question": "Czy występują przypalenia przy linii?",
                "yes_action": "Problem z odpowietrzeniem - dodaj venty w miejscu linii",
                "no_action": "Przejdź do S3",
                "yes_next_step": None,
                "no_next_step": "S3"
            },
            {
                "step_id": "S3",
                "question": "Czy linia pęka przy testach mechanicznych?",
                "yes_action": "KRYTYCZNE - zwiększ temp. formy i stopu, ciśnienie docisku",
                "no_action": "Przejdź do S4",
                "yes_next_step": None,
                "no_next_step": "S4"
            },
            {
                "step_id": "S4",
                "question": "Czy można przenieść linię w mniej widoczne miejsce?",
                "yes_action": "Zmień lokalizację przewężki lub użyj sekwencyjnego hot runnera",
                "no_action": "Optymalizuj parametry: wyższa temp., szybszy wtrysk, wyższy docisk",
                "yes_next_step": None,
                "no_next_step": None
            }
        ],
        "first_diagnostic_step": "S1",
        
        "quick_wins": [
            "🔥 Zwiększ temperaturę formy o 20°C",
            "🔥 Zwiększ temperaturę stopu",
            "⬆️ Zwiększ ciśnienie docisku",
            "⬆️ Przyspiesz wtrysk"
        ],
        
        "prevention_tips": [
            "Projektuj przewężkę tak, aby linia była w niewidocznym miejscu",
            "Dodawaj overflow wells za otworami",
            "Używaj wysokiej temp. formy dla materiałów z weld line problem",
            "Symulacja Moldflow przed wykonaniem formy",
            "Dla materiałów GF - linie łączenia są znacznie słabsze!"
        ],
        
        "related_formulas": ["F011_cooling_time_menges", "F016_gate_diameter"],
        "related_defects": ["D002_burn_marks", "D003_flow_lines"],
        
        "keywords": [
            "weld line", "knit line", "linia łączenia", "linia spawania",
            "spotkanie frontów", "osłabienie", "PC", "GF"
        ]
    },
    
    "D005_jetting": {
        "defect_id": "D005",
        "name_pl": "Jetting (strumieniowanie)",
        "name_en": "Jetting",
        "aliases": ["snake skin", "worm tracks", "strumieniowanie", "wężowe ślady"],
        
        "category": DefectCategory.SURFACE,
        "severity": DefectSeverity.MEDIUM,
        
        "description_pl": """
Jetting to wada powstająca gdy tworzywo "strzela" przez przewężkę 
bez kontaktu ze ściankami formy, tworząc faliste, wężowe ślady.

Typowy dla przewężek punktowych i tunelowych wtryskujących 
do dużych gniazd.
""",
        
        "visual_description": """
- Faliste, wężowe ślady na powierzchni
- Wzór "skóry węża" lub "robaka"
- Najczęściej zaczyna się od przewężki
- Linie są nieregularne, nie w kierunku przepływu
- Matowa powierzchnia w obszarze jettingu
""",
        
        "affected_materials": ["wszystkie", "gorsze w: materiały o wysokiej lepkości"],
        "most_common_in": ["PC", "PMMA", "PS", "ABS"],
        
        "causes": [
            {
                "cause_id": "C001_gate_small",
                "description_pl": "Zbyt mała przewężka",
                "description_en": "Gate too small",
                "category": CauseCategory.MOLD,
                "probability_percent": 40,
                
                "how_to_identify": """
1. Jetting zaczyna się dokładnie od przewężki
2. Przewężka punktowa < 1mm
3. Wysoki shear rate
""",
                "quick_test": "Oblicz shear rate - jeśli bardzo wysoki = mała przewężka",
                
                "solutions": [
                    "1. Zwiększ średnicę przewężki",
                    "2. Zmień typ przewężki (np. fan gate, tab gate)",
                    "3. Dodaj 'tab' przed gniazdem (cold slug well)"
                ],
                
                "related_formulas": ["F016_gate_diameter", "F019_shear_rate_gate"]
            },
            {
                "cause_id": "C002_speed",
                "description_pl": "Zbyt wysoka prędkość wtrysku na początku",
                "description_en": "Initial injection speed too high",
                "category": CauseCategory.PROCESS,
                "probability_percent": 35,
                
                "how_to_identify": """
1. Jetting po zwiększeniu prędkości
2. Czas wtrysku bardzo krótki (<0.5s)
""",
                "quick_test": "Zwolnij początkową prędkość do 10-20% - obserwuj",
                
                "solutions": [
                    "1. Użyj niskiej prędkości na początku (10-20%)",
                    "2. Profil: slow-fast (wolno na początku, potem szybko)",
                    "3. Punkt przełączenia po wypełnieniu strefy przy przewężce"
                ],
                
                "related_formulas": ["F020_fill_time"]
            },
            {
                "cause_id": "C003_gate_position",
                "description_pl": "Niewłaściwa lokalizacja przewężki",
                "description_en": "Poor gate location",
                "category": CauseCategory.MOLD,
                "probability_percent": 20,
                
                "how_to_identify": """
1. Przewężka wstryskuje "w powietrze" (nie w ściankę)
2. Duża wolna przestrzeń przed przewężką
""",
                "quick_test": "Symulacja przepływu pokaże wzorzec",
                
                "solutions": [
                    "1. Skieruj przewężkę na ściankę lub pin",
                    "2. Przesuń przewężkę bliżej ścianki",
                    "3. Dodaj deflektor przed przewężką"
                ],
                
                "related_formulas": []
            },
            {
                "cause_id": "C004_temperature",
                "description_pl": "Zbyt niska temperatura",
                "description_en": "Temperature too low",
                "category": CauseCategory.PROCESS,
                "probability_percent": 5,
                
                "how_to_identify": """
1. Jetting przy niskiej temp. stopu lub formy
2. Materiał zbyt lepki
""",
                "quick_test": "Zwiększ temp. stopu o 10-20°C",
                
                "solutions": [
                    "1. Zwiększ temperaturę stopu",
                    "2. Zwiększ temperaturę formy",
                    "3. Sprawdź temperaturę dyszy"
                ],
                
                "related_formulas": []
            }
        ],
        
        "first_diagnostic_step": "S1",
        "diagnostic_tree": [
            {
                "step_id": "S1",
                "question": "Czy jetting zaczyna się bezpośrednio od przewężki?",
                "yes_action": "Problem z przewężką - przejdź do S2",
                "no_action": "Sprawdź punkt wtrysku i temperaturę",
                "yes_next_step": "S2",
                "no_next_step": None
            },
            {
                "step_id": "S2",
                "question": "Czy przewężka jest punktowa/tunelowa <1.5mm?",
                "yes_action": "Zwiększ przewężkę lub zmień typ (fan gate)",
                "no_action": "Przejdź do S3 - problem z prędkością",
                "yes_next_step": None,
                "no_next_step": "S3"
            },
            {
                "step_id": "S3",
                "question": "Czy początkowa prędkość wtrysku jest >30%?",
                "yes_action": "Zwolnij do 10-20% na początku",
                "no_action": "Sprawdź kierunek przewężki - czy strzela w ściankę?",
                "yes_next_step": None,
                "no_next_step": None
            }
        ],
        
        "quick_wins": [
            "⬇️ Zwolnij początkową prędkość do 10-20%",
            "📊 Profil: slow-fast (wolno na początku)",
            "🔧 Zwiększ przewężkę",
            "🔥 Zwiększ temperaturę stopu"
        ],
        
        "prevention_tips": [
            "Projektuj przewężkę tak, aby strzelała w ściankę",
            "Unikaj przewężek punktowych do dużych gniazd",
            "Stosuj tab gate lub fan gate dla dużych części",
            "Używaj profilu prędkości slow-fast"
        ],
        
        "related_formulas": ["F016_gate_diameter", "F019_shear_rate_gate", "F020_fill_time"],
        "related_defects": ["D003_flow_lines"],
        
        "keywords": [
            "jetting", "strumieniowanie", "snake skin", "wąż",
            "przewężka", "prędkość wtrysku", "slow-fast"
        ]
    }
}


# =============================================================================
# BAZA WAD - WADY WYMIAROWE
# =============================================================================

DEFECTS_DIMENSIONAL = {
    
    "D007_warpage": {
        "defect_id": "D007",
        "name_pl": "Wypaczenia",
        "name_en": "Warpage",
        "aliases": ["odkształcenia", "wyginanie", "deformacja", "skręcanie"],
        
        "category": DefectCategory.DIMENSIONAL,
        "severity": DefectSeverity.HIGH,
        
        "description_pl": """
Wypaczenie to odkształcenie części po wyjęciu z formy, gdy część
nie zachowuje zamierzonego kształtu. Jest wynikiem nierównomiernego
skurczu lub naprężeń własnych.

KLUCZOWE dla materiałów z włóknem szklanym (GF) - anizotropia skurczu!

Skurcz wzdłuż włókien ≠ skurcz w poprzek włókien
Typowo: skurcz_transverse / skurcz_flow = 2-3× dla GF30
""",
        
        "visual_description": """
- Część wygięta, skręcona lub "miskowata"
- Płaskie powierzchnie są wypukłe lub wklęsłe
- Krawędzie nie są proste
- Część nie pasuje do złożenia
- Odkształcenie może postępować z czasem (post-warpage)
""",
        
        "affected_materials": ["wszystkie semikrystaliczne", "szczególnie: PA-GF, PBT-GF, PP-GF"],
        "most_common_in": ["PA66_GF30", "PA6_GF30", "PBT_GF30", "PP_GF30", "PP"],
        
        "causes": [
            {
                "cause_id": "C001_differential_cooling",
                "description_pl": "Nierównomierne chłodzenie (różnica temp. połówek)",
                "description_en": "Differential cooling",
                "category": CauseCategory.MOLD,
                "probability_percent": 40,
                
                "how_to_identify": """
1. Zmierz temperaturę obu połówek formy
2. Różnica >5°C = problem
3. Część wygina się W STRONĘ CIEPLEJSZEJ połówki
4. Termowizja chłodzenia
""",
                "quick_test": "Zmierz temp. obu połówek - różnica >5°C = problem",
                
                "solutions": [
                    "1. Wyrównaj temperatury obu połówek formy",
                    "2. Sprawdź przepływy chłodzenia (Reynolds >10000)",
                    "3. Cel: różnica <3°C między połówkami",
                    "4. Sprawdź układ kanałów - czy symetryczny?",
                    "5. Rozważ conformal cooling dla trudnych miejsc"
                ],
                
                "related_formulas": ["F011_cooling_time_menges", "F014_reynolds_number"]
            },
            {
                "cause_id": "C002_fiber_orientation",
                "description_pl": "Orientacja włókien (anizotropia skurczu) - dla GF",
                "description_en": "Fiber orientation (anisotropic shrinkage)",
                "category": CauseCategory.MATERIAL,
                "probability_percent": 35,
                
                "how_to_identify": """
1. Materiał z włóknem szklanym (GF)
2. Wypaczenie niezależne od chłodzenia
3. Skurcz 2-3× większy w poprzek włókien
4. Włókna orientują się wzdłuż przepływu
""",
                "quick_test": "Porównaj z częścią z nienanapełnionego materiału",
                
                "solutions": [
                    "1. Zmień lokalizację przewężki (zmień orientację włókien)",
                    "2. Użyj wielu przewężek dla równomiernej orientacji",
                    "3. Hot runner z sekwencyjnym otwieraniem",
                    "4. Rozważ kulki szklane (GB) zamiast włókien - mniejsza anizotropia",
                    "5. Kompensuj wypaczenie w geometrii formy",
                    "6. Fixture do chłodzenia po wyjęciu"
                ],
                
                "related_formulas": ["F022_linear_shrinkage", "F025_warpage_estimation"]
            },
            {
                "cause_id": "C003_residual_stress",
                "description_pl": "Naprężenia własne (wypychanie za wcześnie)",
                "description_en": "Residual stress",
                "category": CauseCategory.PROCESS,
                "probability_percent": 15,
                
                "how_to_identify": """
1. Część odkształca się tuż po wyjęciu
2. Wypaczenie postępuje z czasem
3. Krótki czas chłodzenia
4. Wysokie naprężenia przy wyjmowaniu
""",
                "quick_test": "Wydłuż czas chłodzenia o 50% - czy pomaga?",
                
                "solutions": [
                    "1. Zwiększ czas chłodzenia",
                    "2. Zwiększ temperaturę formy (wolniejsze krzepnięcie)",
                    "3. Zwiększ ciśnienie i czas docisku",
                    "4. Sprawdź czy część jest wystarczająco sztywna przy wyjmowaniu",
                    "5. Równomierny układ wypychaczy"
                ],
                
                "related_formulas": ["F011_cooling_time_menges", "F034_ejection_force"]
            },
            {
                "cause_id": "C004_design",
                "description_pl": "Konstrukcja wypraski (nierównomierna grubość)",
                "description_en": "Part design issues",
                "category": CauseCategory.MOLD,
                "probability_percent": 10,
                
                "how_to_identify": """
1. Duże różnice grubości ścianek
2. Asymetryczna geometria
3. Brak żeber w odpowiednich miejscach
""",
                "quick_test": "Analiza modelu CAD pod kątem grubości",
                
                "solutions": [
                    "1. Wyrównaj grubości ścianek",
                    "2. Dodaj żebra wzmacniające",
                    "3. Przeprojektuj krytyczne obszary",
                    "4. Symulacja Moldflow przed zmianami"
                ],
                
                "related_formulas": ["F002_minimum_wall_thickness"]
            }
        ],
        
        "first_diagnostic_step": "S1",
        "diagnostic_tree": [
            {
                "step_id": "S1",
                "question": "Czy materiał zawiera włókno szklane (GF)?",
                "yes_action": "UWAGA: Anizotropia skurczu! Przejdź do S2",
                "no_action": "Przejdź do S3 - standardowa diagnostyka",
                "yes_next_step": "S2",
                "no_next_step": "S3"
            },
            {
                "step_id": "S2",
                "question": "Czy wypaczenie jest zawsze w tym samym kierunku?",
                "yes_action": "Orientacja włókien - zmień przewężkę lub użyj fixture",
                "no_action": "Przejdź do S3",
                "yes_next_step": None,
                "no_next_step": "S3"
            },
            {
                "step_id": "S3",
                "question": "Czy temperatury obu połówek formy różnią się o >5°C?",
                "yes_action": "WYRÓWNAJ temperatury! Część gnie się ku cieplejszej stronie",
                "no_action": "Przejdź do S4",
                "yes_next_step": None,
                "no_next_step": "S4"
            },
            {
                "step_id": "S4",
                "question": "Czy wypaczenie pojawia się tuż po wyjęciu?",
                "yes_action": "Wydłuż czas chłodzenia, sprawdź wypychacze",
                "no_action": "Przejdź do S5",
                "yes_next_step": None,
                "no_next_step": "S5"
            },
            {
                "step_id": "S5",
                "question": "Czy wypaczenie postępuje z czasem (godziny/dni)?",
                "yes_action": "Naprężenia własne - wyższe temp. formy, dłuższe chłodzenie",
                "no_action": "Sprawdź konstrukcję części (nierówne grubości)",
                "yes_next_step": None,
                "no_next_step": None
            }
        ],
        
        "quick_wins": [
            "🌡️ WYRÓWNAJ temperatury połówek formy (<3°C różnicy)",
            "⏱️ Wydłuż czas chłodzenia",
            "📍 Zmień lokalizację przewężki (dla GF)",
            "🔧 Użyj fixture'a do chłodzenia po wyjęciu"
        ],
        
        "prevention_tips": [
            "Dla GF: planuj orientację włókien od początku",
            "Symetryczny układ chłodzenia",
            "Wyrównane grubości ścianek",
            "Symulacja Moldflow dla przewidywania wypaczeń",
            "Dla płaskich części GF: rozważ kulki szklane lub aluminiową płytę dociskową"
        ],
        
        "related_formulas": [
            "F011_cooling_time_menges", 
            "F014_reynolds_number",
            "F022_linear_shrinkage",
            "F025_warpage_estimation",
            "F034_ejection_force"
        ],
        "related_defects": ["D008_sink_marks", "D009_dimensional_deviation"],
        
        "keywords": [
            "wypaczenie", "warpage", "deformacja", "skręcanie",
            "anizotropia", "GF", "włókno szklane", "chłodzenie",
            "orientacja włókien", "fiber orientation"
        ]
    },
    
    "D008_sink_marks": {
        "defect_id": "D008",
        "name_pl": "Zapadnięcia",
        "name_en": "Sink Marks",
        "aliases": ["sink marks", "wciągi", "zagłębienia", "shrink marks"],
        
        "category": DefectCategory.DIMENSIONAL,
        "severity": DefectSeverity.MEDIUM,
        
        "description_pl": """
Zapadnięcia to lokalne wgłębienia na powierzchni wypraski,
powstające nad miejscami o zwiększonej grubości (żebra, bossy, 
narożniki) z powodu większego skurczu w tych obszarach.

REGUŁA 2/3: grubość żebra ≤ 2/3 (67%) grubości ścianki bazowej
""",
        
        "visual_description": """
- Wgłębienia na powierzchni (naprzeciw żeber/bossów)
- Kształt odpowiada geometrii żebra pod spodem
- Widoczne przy świetle bocznym
- Głębokość zwykle 0.05-0.3 mm
- Gładkie, lekko zagłębione obszary
""",
        
        "affected_materials": ["wszystkie", "gorsze w semikrystalicznych o wysokim skurczu"],
        "most_common_in": ["PP", "PA", "POM", "PBT"],
        
        "causes": [
            {
                "cause_id": "C001_thick_features",
                "description_pl": "Zbyt grube żebra/bossy (>67% grubości ścianki)",
                "description_en": "Thick ribs/bosses (>67% of wall)",
                "category": CauseCategory.MOLD,
                "probability_percent": 50,
                
                "how_to_identify": """
1. Zmierz grubość żebra vs ścianki
2. Jeśli żebro > 67% ścianki = przyczyna
3. Sink marks dokładnie nad żebrami
""",
                "quick_test": "Pomiar grubości żeber - powinny być ≤ 67% ścianki",
                
                "solutions": [
                    "1. Zmniejsz grubość żebra do 50-60% ścianki",
                    "2. Dla bossów: wydrąż środek (coring)",
                    "3. Dodaj promienie u podstawy (ale małe!)",
                    "4. Przeprojektuj żebra na bardziej rozgałęzione, cieńsze"
                ],
                
                "related_formulas": ["F024_sink_mark_depth"]
            },
            {
                "cause_id": "C002_packing",
                "description_pl": "Niewystarczający docisk",
                "description_en": "Insufficient packing",
                "category": CauseCategory.PROCESS,
                "probability_percent": 30,
                
                "how_to_identify": """
1. Sink marks zmniejszają się przy wyższym docisku
2. Waga części niższa niż optymalna
3. Niedostateczne wypełnienie grubych sekcji
""",
                "quick_test": "Zwiększ ciśnienie docisku o 10-20% - obserwuj",
                
                "solutions": [
                    "1. Zwiększ ciśnienie docisku",
                    "2. Wydłuż czas docisku",
                    "3. Sprawdź punkt przełączenia (nie za wcześnie!)",
                    "4. Upewnij się, że przewężka nie zamarza za wcześnie"
                ],
                
                "related_formulas": ["F021_gate_freeze_time"]
            },
            {
                "cause_id": "C003_gate_freeze",
                "description_pl": "Zbyt wczesne zamarzanie przewężki",
                "description_en": "Premature gate freeze",
                "category": CauseCategory.PROCESS,
                "probability_percent": 15,
                
                "how_to_identify": """
1. Sink marks mimo wysokiego docisku
2. Mała przewężka
3. Sink marks daleko od przewężki
""",
                "quick_test": "Zwiększ przewężkę lub temp. formy przy przewężce",
                
                "solutions": [
                    "1. Zwiększ średnicę przewężki",
                    "2. Zwiększ temperaturę formy w obszarze przewężki",
                    "3. Dodaj hot tip dla przedłużenia docisku",
                    "4. Rozważ valve gate dla kontroli"
                ],
                
                "related_formulas": ["F016_gate_diameter", "F021_gate_freeze_time"]
            },
            {
                "cause_id": "C004_mold_temp",
                "description_pl": "Zbyt niska temperatura formy",
                "description_en": "Mold temperature too low",
                "category": CauseCategory.PROCESS,
                "probability_percent": 5,
                
                "how_to_identify": """
1. Sink marks przy niskiej temp. formy
2. Powierzchnia "zamraża" przed wypełnieniem grubych sekcji
""",
                "quick_test": "Zwiększ temp. formy o 10-20°C",
                
                "solutions": [
                    "1. Zwiększ temperaturę formy (wolniejsze krzepnięcie skóry)",
                    "2. To pozwala na lepsze dopakowanie grubych sekcji"
                ],
                
                "related_formulas": ["F011_cooling_time_menges"]
            }
        ],
        
        "first_diagnostic_step": "S1",
        "diagnostic_tree": [
            {
                "step_id": "S1",
                "question": "Czy grubość żebra/bossa > 67% grubości ścianki?",
                "yes_action": "GŁÓWNA PRZYCZYNA! Zmniejsz grubość do 50-60%",
                "no_action": "Przejdź do S2 - problem z procesem",
                "yes_next_step": None,
                "no_next_step": "S2"
            },
            {
                "step_id": "S2",
                "question": "Czy zwiększenie ciśnienia docisku pomaga?",
                "yes_action": "Optymalizuj docisk: wyższe ciśnienie i/lub dłuższy czas",
                "no_action": "Przejdź do S3",
                "yes_next_step": None,
                "no_next_step": "S3"
            },
            {
                "step_id": "S3",
                "question": "Czy sink marks są daleko od przewężki?",
                "yes_action": "Przewężka zamarza za wcześnie - zwiększ lub użyj hot tip",
                "no_action": "Przejdź do S4",
                "yes_next_step": None,
                "no_next_step": "S4"
            },
            {
                "step_id": "S4",
                "question": "Czy sink marks znikają przy wyższej temp. formy?",
                "yes_action": "Zwiększ temp. formy dla lepszego dopakowania",
                "no_action": "Rozważ gas-assist lub przeprojektowanie geometrii",
                "yes_next_step": None,
                "no_next_step": None
            }
        ],
        
        "quick_wins": [
            "📏 Sprawdź regułę 2/3 (żebro ≤ 67% ścianki)",
            "⬆️ Zwiększ ciśnienie docisku",
            "⏱️ Wydłuż czas docisku",
            "🔧 Zwiększ przewężkę"
        ],
        
        "prevention_tips": [
            "ZAWSZE stosuj regułę: żebro ≤ 60-67% ścianki",
            "Dla bossów: coring (wydrążenie środka)",
            "Unikaj nagromadzenia materiału",
            "Projektuj przewężkę blisko grubych sekcji",
            "Rozważ gas-assist dla grubych części"
        ],
        
        "related_formulas": [
            "F022_linear_shrinkage",
            "F024_sink_mark_depth",
            "F016_gate_diameter",
            "F021_gate_freeze_time"
        ],
        "related_defects": ["D007_warpage", "D011_voids"],
        
        "keywords": [
            "sink mark", "zapadnięcie", "wciąg", "żebro",
            "boss", "2/3 rule", "docisk", "packing"
        ]
    }
}


# =============================================================================
# BAZA WAD - WADY STRUKTURALNE
# =============================================================================

DEFECTS_STRUCTURAL = {
    
    "D010_short_shots": {
        "defect_id": "D010",
        "name_pl": "Niedolewy",
        "name_en": "Short Shots",
        "aliases": ["niedowtryki", "niepełne wypełnienie", "incomplete fill"],
        
        "category": DefectCategory.STRUCTURAL,
        "severity": DefectSeverity.CRITICAL,
        
        "description_pl": """
Niedolew to wada gdy gniazdo formy nie jest całkowicie wypełnione tworzywem.
Część ma brakujące fragmenty, zaokrąglone krawędzie lub niekompletną geometrię.

KRYTYCZNA WADA - część jest wadliwa i musi być odrzucona.
""",
        
        "visual_description": """
- Brakujące fragmenty części
- Zaokrąglone/nieostre krawędzie na końcach przepływu
- Niekompletne żebra lub detale
- "Zamrożony" front materiału
- Może występować wraz z burn marks (jeśli powietrze uwięzione)
""",
        
        "affected_materials": ["wszystkie"],
        "most_common_in": ["PC", "PMMA", "materiały o wysokiej lepkości", "thin-wall"],
        
        "causes": [
            {
                "cause_id": "C001_insufficient_pressure",
                "description_pl": "Niewystarczające ciśnienie wtrysku",
                "description_en": "Insufficient injection pressure",
                "category": CauseCategory.PROCESS,
                "probability_percent": 30,
                
                "how_to_identify": """
1. Niedolew przy każdym cyklu w tym samym miejscu
2. Ciśnienie wtrysku na limicie maszyny
3. Wykres ciśnienia nie osiąga plateau
""",
                "quick_test": "Zwiększ ciśnienie wtrysku do max - czy pomaga?",
                
                "solutions": [
                    "1. Zwiększ ciśnienie wtrysku",
                    "2. Sprawdź czy maszyna ma wystarczającą wydajność",
                    "3. Zwiększ temperaturę stopu (niższa lepkość)",
                    "4. Sprawdź punkt przełączenia (nie za wcześnie!)"
                ],
                
                "related_formulas": ["F004_clamping_force_projected_area"]
            },
            {
                "cause_id": "C002_frozen_flow",
                "description_pl": "Zamrożenie frontu przepływu (zbyt niska temp.)",
                "description_en": "Frozen flow front",
                "category": CauseCategory.PROCESS,
                "probability_percent": 25,
                
                "how_to_identify": """
1. Niedolew na końcach przepływu
2. Niska temperatura formy lub stopu
3. Długa droga płynięcia
4. Cienkie ścianki
""",
                "quick_test": "Zwiększ temp. stopu i formy o 20°C - obserwuj",
                
                "solutions": [
                    "1. Zwiększ temperaturę stopu",
                    "2. Zwiększ temperaturę formy",
                    "3. Zwiększ prędkość wtrysku (krótszy czas chłodzenia frontu)",
                    "4. Sprawdź L/t ratio (flow length / thickness)"
                ],
                
                "related_formulas": ["F002_minimum_wall_thickness", "F020_fill_time"]
            },
            {
                "cause_id": "C003_insufficient_material",
                "description_pl": "Niewystarczająca ilość materiału",
                "description_en": "Insufficient shot size",
                "category": CauseCategory.MACHINE,
                "probability_percent": 20,
                
                "how_to_identify": """
1. Pozycja ślimaka nie osiąga punktu końcowego
2. Poduszka materiału zbyt mała lub brak
3. Dozowanie niewystarczające
""",
                "quick_test": "Sprawdź pozycję końcową ślimaka i poduszkę",
                
                "solutions": [
                    "1. Zwiększ dawkę (shot size)",
                    "2. Zwiększ przeciwciśnienie (lepsze dozowanie)",
                    "3. Sprawdź zawór zwrotny ślimaka",
                    "4. Zapewnij min. 5-10mm poduszki"
                ],
                
                "related_formulas": []
            },
            {
                "cause_id": "C004_flow_restriction",
                "description_pl": "Ograniczenie przepływu (mała przewężka/runner)",
                "description_en": "Flow restriction",
                "category": CauseCategory.MOLD,
                "probability_percent": 15,
                
                "how_to_identify": """
1. Niedolew przy standardowych parametrach
2. Mała przewężka lub runner
3. Wysoki spadek ciśnienia w układzie wlewowym
""",
                "quick_test": "Oblicz shear rate i spadek ciśnienia w przewężce",
                
                "solutions": [
                    "1. Zwiększ średnicę przewężki",
                    "2. Zwiększ średnicę runnerów",
                    "3. Sprawdź cold slug wells",
                    "4. Oczyść zablokowane kanały"
                ],
                
                "related_formulas": ["F016_gate_diameter", "F017_runner_diameter", "F018_pressure_drop"]
            },
            {
                "cause_id": "C005_venting",
                "description_pl": "Brak odpowietrzenia (powietrze blokuje przepływ)",
                "description_en": "Inadequate venting",
                "category": CauseCategory.MOLD,
                "probability_percent": 10,
                
                "how_to_identify": """
1. Niedolew + burn marks na końcu
2. Niedolew w narożnikach lub końcach
3. Powietrze uwięzione widoczne na short shot
""",
                "quick_test": "Zwolnij wtrysk na końcu - czy pomaga?",
                
                "solutions": [
                    "1. Dodaj/pogłęb odpowietrzenia",
                    "2. Odpowietrzenie przez wypychacze",
                    "3. Vacuum venting",
                    "4. Zwolnij końcową prędkość wtrysku"
                ],
                
                "related_formulas": []
            }
        ],
        
        "first_diagnostic_step": "S1",
        "diagnostic_tree": [
            {
                "step_id": "S1",
                "question": "Czy pozycja końcowa ślimaka jest poprawna (jest poduszka 5-10mm)?",
                "yes_action": "Przejdź do S2",
                "no_action": "Zwiększ dawkę, sprawdź zawór zwrotny",
                "yes_next_step": "S2",
                "no_next_step": None
            },
            {
                "step_id": "S2",
                "question": "Czy ciśnienie wtrysku jest na limicie maszyny?",
                "yes_action": "Za mała maszyna lub za wysokie opory - przejdź do S3",
                "no_action": "Zwiększ ciśnienie wtrysku",
                "yes_next_step": "S3",
                "no_next_step": None
            },
            {
                "step_id": "S3",
                "question": "Czy zwiększenie temperatury pomaga?",
                "yes_action": "Zamrażanie frontu - optymalizuj temperatury",
                "no_action": "Przejdź do S4",
                "yes_next_step": None,
                "no_next_step": "S4"
            },
            {
                "step_id": "S4",
                "question": "Czy występują burn marks przy niedolewie?",
                "yes_action": "Problem z odpowietrzeniem - dodaj venty",
                "no_action": "Sprawdź przewężkę i runnery (za małe?)",
                "yes_next_step": None,
                "no_next_step": None
            }
        ],
        
        "quick_wins": [
            "⬆️ Zwiększ ciśnienie wtrysku",
            "⬆️ Zwiększ dawkę (shot size)",
            "🔥 Zwiększ temperatury (stop + forma)",
            "⚡ Przyspiesz wtrysk"
        ],
        
        "prevention_tips": [
            "Projektuj z odpowiednim L/t ratio dla materiału",
            "Zapewnij wystarczającą wielkość przewężki",
            "Odpowietrzenie na końcach przepływu",
            "Dobierz maszynę z zapasem ciśnienia"
        ],
        
        "related_formulas": [
            "F002_minimum_wall_thickness",
            "F004_clamping_force_projected_area",
            "F016_gate_diameter",
            "F020_fill_time"
        ],
        "related_defects": ["D002_burn_marks", "D003_flow_lines"],
        
        "keywords": [
            "niedolew", "short shot", "niepełne wypełnienie",
            "ciśnienie", "temperatura", "L/t ratio", "thin wall"
        ]
    }
}


# =============================================================================
# BAZA WAD - WADY MECHANICZNE
# =============================================================================

DEFECTS_MECHANICAL = {
    
    "D013_flash": {
        "defect_id": "D013",
        "name_pl": "Wypływka",
        "name_en": "Flash",
        "aliases": ["grat", "nadlewka", "burr", "flashing"],
        
        "category": DefectCategory.MECHANICAL,
        "severity": DefectSeverity.MEDIUM,
        
        "description_pl": """
Wypływka to cienka warstwa tworzywa wydostająca się poza linię podziału formy
lub inne szczeliny. Powstaje gdy siła rozwarcia przekracza siłę zwarcia
lub gdy forma jest zużyta/uszkodzona.

Cienka wypływka (<0.05mm) może być akceptowalna, grubsza wymaga działania.
""",
        
        "visual_description": """
- Cienka "folia" materiału wystająca poza obrys części
- Wzdłuż linii podziału formy
- Przy suwakach i rdzeniach bocznych
- Przy wypychaczach (okrągłe wypływki)
- Może być bardzo cienka (trudna do zobaczenia) lub gruba
""",
        
        "affected_materials": ["wszystkie", "łatwiej w: PP, PE, PA nienanapełnione"],
        "most_common_in": ["PP", "PE", "PA6", "materiały o niskiej lepkości"],
        
        "causes": [
            {
                "cause_id": "C001_clamp_force",
                "description_pl": "Niewystarczająca siła zwarcia",
                "description_en": "Insufficient clamping force",
                "category": CauseCategory.MACHINE,
                "probability_percent": 35,
                
                "how_to_identify": """
1. Wypływka na całej linii podziału
2. Wypływka pojawia się przy wysokim ciśnieniu
3. Forma "oddycha" podczas wtrysku
""",
                "quick_test": "Zwiększ siłę zwarcia do max - czy pomaga?",
                
                "solutions": [
                    "1. Zwiększ siłę zwarcia",
                    "2. Sprawdź obliczenia (F = A × P × SF)",
                    "3. Zmniejsz ciśnienie/prędkość wtrysku",
                    "4. Użyj większej maszyny"
                ],
                
                "related_formulas": ["F004_clamping_force_projected_area"]
            },
            {
                "cause_id": "C002_mold_wear",
                "description_pl": "Zużycie/uszkodzenie formy",
                "description_en": "Mold wear or damage",
                "category": CauseCategory.MOLD,
                "probability_percent": 30,
                
                "how_to_identify": """
1. Wypływka w określonych miejscach (nie wszędzie)
2. Wypływka postępuje z czasem
3. Widoczne ślady zużycia na formie
""",
                "quick_test": "Sprawdź powierzchnię podziału formę na ślady zużycia",
                
                "solutions": [
                    "1. Napraw/przeszlifuj powierzchnię podziału",
                    "2. Wymień zużyte wkładki",
                    "3. Sprawdź uszczelnienia suwaków",
                    "4. Hartowanie powierzchni podziału"
                ],
                
                "related_formulas": []
            },
            {
                "cause_id": "C003_process",
                "description_pl": "Zbyt wysokie ciśnienie/prędkość wtrysku",
                "description_en": "Excessive pressure/speed",
                "category": CauseCategory.PROCESS,
                "probability_percent": 25,
                
                "how_to_identify": """
1. Wypływka po zmianie parametrów
2. Bardzo szybki wtrysk
3. Wysokie ciśnienie w gnieździe
""",
                "quick_test": "Obniż ciśnienie/prędkość o 20% - obserwuj",
                
                "solutions": [
                    "1. Zmniejsz ciśnienie wtrysku",
                    "2. Zmniejsz prędkość wtrysku",
                    "3. Zmniejsz ciśnienie docisku",
                    "4. Optymalizuj punkt przełączenia"
                ],
                
                "related_formulas": []
            },
            {
                "cause_id": "C004_temperature",
                "description_pl": "Zbyt wysoka temperatura (niska lepkość)",
                "description_en": "Temperature too high",
                "category": CauseCategory.PROCESS,
                "probability_percent": 10,
                
                "how_to_identify": """
1. Wypływka przy wysokich temperaturach
2. Materiał bardzo płynny
""",
                "quick_test": "Obniż temperaturę stopu o 10-20°C",
                
                "solutions": [
                    "1. Obniż temperaturę stopu",
                    "2. Obniż temperaturę formy (szybsze krzepnięcie)"
                ],
                
                "related_formulas": []
            }
        ],
        
        "first_diagnostic_step": "S1",
        "diagnostic_tree": [
            {
                "step_id": "S1",
                "question": "Czy wypływka jest na całej linii podziału?",
                "yes_action": "Problem z siłą zwarcia - przejdź do S2",
                "no_action": "Lokalne zużycie/uszkodzenie formy - napraw",
                "yes_next_step": "S2",
                "no_next_step": None
            },
            {
                "step_id": "S2",
                "question": "Czy zwiększenie siły zwarcia do max pomaga?",
                "yes_action": "Za mała siła - oblicz wymaganą, użyj większej maszyny",
                "no_action": "Przejdź do S3",
                "yes_next_step": None,
                "no_next_step": "S3"
            },
            {
                "step_id": "S3",
                "question": "Czy obniżenie ciśnienia/prędkości eliminuje wypływkę?",
                "yes_action": "Zoptymalizuj parametry procesu",
                "no_action": "Sprawdź formę na zużycie i płaskość powierzchni podziału",
                "yes_next_step": None,
                "no_next_step": None
            }
        ],
        
        "quick_wins": [
            "⬆️ Zwiększ siłę zwarcia",
            "⬇️ Zmniejsz ciśnienie wtrysku",
            "⬇️ Zmniejsz prędkość wtrysku",
            "🔧 Sprawdź formę na zużycie"
        ],
        
        "prevention_tips": [
            "Prawidłowe obliczenie siły zwarcia (SF = 1.1-1.2)",
            "Regularna konserwacja formy",
            "Nie przekraczaj zalecanego ciśnienia",
            "Hartowane powierzchnie podziału dla wysokich nakładów"
        ],
        
        "related_formulas": ["F004_clamping_force_projected_area", "F005_clamping_force_material_based"],
        "related_defects": ["D010_short_shots"],
        
        "keywords": [
            "wypływka", "flash", "grat", "siła zwarcia",
            "linia podziału", "parting line", "zużycie formy"
        ]
    }
}


# =============================================================================
# AGREGACJA WSZYSTKICH WAD
# =============================================================================

ALL_DEFECTS = {}
ALL_DEFECTS.update(DEFECTS_SURFACE)
ALL_DEFECTS.update(DEFECTS_DIMENSIONAL)
ALL_DEFECTS.update(DEFECTS_STRUCTURAL)
ALL_DEFECTS.update(DEFECTS_MECHANICAL)


# =============================================================================
# FUNKCJE WYSZUKIWANIA DLA RAG
# =============================================================================

def get_defect(defect_id: str) -> dict:
    """Pobiera definicję wady po ID."""
    return ALL_DEFECTS.get(defect_id)


def search_defects(
    query: str = None,
    category: str = None,
    severity: str = None,
    material: str = None
) -> list:
    """
    Wyszukuje wady po różnych kryteriach.
    
    Args:
        query: Tekst do wyszukania
        category: Kategoria (surface, dimensional...)
        severity: Poziom krytyczności
        material: Materiał
    
    Returns:
        list: Lista pasujących wad
    """
    results = []
    
    for did, defect in ALL_DEFECTS.items():
        match = True
        
        if query:
            query_lower = query.lower()
            searchable = (
                defect.get("name_pl", "").lower() +
                defect.get("name_en", "").lower() +
                " ".join(defect.get("aliases", [])).lower() +
                " ".join(defect.get("keywords", [])).lower()
            )
            if query_lower not in searchable:
                match = False
        
        if category and str(defect.get("category")) != category:
            match = False
        
        if severity and str(defect.get("severity")) != severity:
            match = False
        
        if material:
            mat_upper = material.upper()
            affected = defect.get("affected_materials", [])
            most_common = defect.get("most_common_in", [])
            if not any(mat_upper in m.upper() for m in affected + most_common):
                match = False
        
        if match:
            results.append({
                "defect_id": defect.get("defect_id"),
                "name_pl": defect.get("name_pl"),
                "name_en": defect.get("name_en"),
                "category": str(defect.get("category")),
                "severity": str(defect.get("severity"))
            })
    
    return results


def get_defects_for_material(material: str) -> list:
    """Pobiera wady typowe dla danego materiału."""
    return search_defects(material=material)


def get_diagnostic_tree(defect_id: str) -> list:
    """Pobiera drzewo diagnostyczne dla wady."""
    defect = get_defect(defect_id)
    if defect:
        return defect.get("diagnostic_tree", [])
    return []


def format_defect_for_rag(defect_id: str) -> str:
    """Formatuje wadę do indeksowania w RAG."""
    d = get_defect(defect_id)
    if not d:
        return ""
    
    output = []
    output.append(f"# {d['defect_id']}: {d['name_pl']}")
    output.append(f"## {d['name_en']}")
    
    if d.get("aliases"):
        output.append(f"\n**Alternatywne nazwy:** {', '.join(d['aliases'])}")
    
    output.append(f"\n**Kategoria:** {d['category']}")
    output.append(f"**Krytyczność:** {d['severity']}")
    
    output.append(f"\n### Opis")
    output.append(d['description_pl'])
    
    output.append(f"\n### Jak wygląda")
    output.append(d['visual_description'])
    
    output.append(f"\n### Materiały podatne")
    output.append(f"- Najczęściej w: {', '.join(d['most_common_in'])}")
    
    output.append(f"\n### Przyczyny")
    for cause in d.get("causes", []):
        output.append(f"\n#### {cause['description_pl']} ({cause['probability_percent']}%)")
        output.append(f"*Jak zidentyfikować:*")
        output.append(cause['how_to_identify'])
        output.append(f"*Rozwiązania:*")
        for sol in cause['solutions']:
            output.append(f"- {sol}")
    
    if d.get("quick_wins"):
        output.append(f"\n### Quick Wins")
        for qw in d['quick_wins']:
            output.append(f"- {qw}")
    
    if d.get("prevention_tips"):
        output.append(f"\n### Prewencja")
        for pt in d['prevention_tips']:
            output.append(f"- {pt}")
    
    return "\n".join(output)
```

---

## 📊 Statystyki modułu wad

| Metryka | Wartość |
|---------|---------|
| **Całkowita liczba wad** | 14 |
| **Wady powierzchniowe** | 6 (D001-D006) |
| **Wady wymiarowe** | 3 (D007-D009) |
| **Wady strukturalne** | 3 (D010-D012) |
| **Wady mechaniczne** | 2 (D013-D014) |
| **Przyczyny na wadę** | 4-5 średnio |
| **Kroki diagnostyczne** | 4-5 na wadę |

---

## 🔍 Integracja z Self-RAG

### Jak system wykorzystuje bazę wad

```python
# W orchestrator.py

async def handle_troubleshooting_query(query: str, context: dict):
    """
    Obsługuje zapytania diagnostyczne.
    
    1. Identyfikuje wadę
    2. Pobiera przyczyny i rozwiązania
    3. Weryfikuje odpowiedź (ISSUP)
    """
    
    # Krok 1: Identyfikacja wady
    defect_matches = search_defects(query=query)
    
    if not defect_matches:
        # Brak dopasowania - poproś o więcej szczegółów
        return ask_for_clarification()
    
    # Krok 2: Pobierz szczegóły wady
    defect_id = defect_matches[0]["defect_id"]
    defect = get_defect(defect_id)
    
    # Krok 3: Kontekstualizacja dla materiału
    material = context.get("material")
    if material:
        causes = filter_causes_for_material(defect["causes"], material)
    else:
        causes = defect["causes"]
    
    # Krok 4: Generuj odpowiedź
    response = generate_troubleshooting_response(defect, causes)
    
    # Krok 5: ISSUP weryfikacja
    issup_result = await verify_answer(response, defect)
    
    return {
        "response": response,
        "confidence": issup_result["score"],
        "defect": defect_id,
        "diagnostic_tree": defect["diagnostic_tree"]
    }
```

---

**Przejdź do [Rozdział 5: Knowledge Base - Maszyny i Parametry →](chapter_05_machines.md)**
