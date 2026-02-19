"""
Troubleshooting Engine - Complete Diagnostic System.

Based on:
- Arburg Troubleshooting Guide (Rapra Technology)
- 21 defects with decision trees
- 22 flowcharts (FC01-FC22)
- Material-specific diagnostic rules
- Quick diagnosis matrix

Source: PLASTWISE Knowledge Base v3.0
"""

import json
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path


# =============================================================================
# ENUMERATIONS
# =============================================================================

class DefectCategory(str, Enum):
    SURFACE = "surface_defects"
    STREAKS = "streaks"
    FLOW = "flow_defects"
    FILLING = "filling_defects"
    VENTING = "venting_defects"
    STRESS = "stress_defects"
    DEMOULDING = "demoulding_defects"
    CONTAMINATION = "contamination"


class DefectSeverity(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class ActionArea(str, Enum):
    PROCESS = "process"
    MOULD = "mould"
    MACHINE = "machine"
    MATERIAL = "material"
    DESIGN = "design"
    POST_PROCESS = "post_process"


class MaterialCategory(str, Enum):
    HYGROSCOPIC = "hygroscopic"
    GLASS_FILLED = "glass_filled"
    AMORPHOUS = "amorphous"
    SEMICRYSTALLINE = "semicrystalline"


# =============================================================================
# DATA STRUCTURES
# =============================================================================

@dataclass
class Solution:
    """A prioritized solution for a defect."""
    priority: int
    action: str
    area: ActionArea
    effectiveness: int = 3  # 1-3 stars
    side_effects: Optional[str] = None
    note: Optional[str] = None


@dataclass
class DecisionNode:
    """A node in the decision tree."""
    node_id: str
    question: str
    yes_action: Optional[str] = None
    yes_next: Optional[str] = None
    no_action: Optional[str] = None
    no_next: Optional[str] = None
    actions: List[str] = field(default_factory=list)
    is_terminal: bool = False


@dataclass
class Defect:
    """Complete defect definition with decision tree."""
    id: str
    name_en: str
    name_pl: str
    category: DefectCategory
    severity: DefectSeverity
    flowchart_id: str
    physical_cause: str
    symptoms: List[str]
    first_check: str
    solutions: List[Solution]
    decision_tree: Dict[str, DecisionNode]
    keywords: List[str]
    related_defects: List[str] = field(default_factory=list)
    diagnostic_test: Optional[str] = None
    critical_rule: Optional[str] = None
    high_risk_materials: List[str] = field(default_factory=list)


# =============================================================================
# COMPLETE DEFECTS DATABASE WITH DECISION TREES
# =============================================================================

DEFECTS_DATABASE: Dict[str, Dict[str, Any]] = {
    
    # =========================================================================
    # D001: SINK MARKS
    # =========================================================================
    "D001": {
        "id": "D001",
        "name_en": "Sink Marks",
        "name_pl": "Zapadnięcia",
        "category": DefectCategory.SURFACE,
        "severity": DefectSeverity.HIGH,
        "flowchart_id": "FC01",
        "physical_cause": "Skurcz termiczny nie skompensowany - warstwa zewnętrzna wciągana przez naprężenia chłodzenia",
        "symptoms": [
            "Wgłębienia przy grubych sekcjach",
            "Przy żebrach/bossach",
            "Na stronie przeciwnej do akumulacji"
        ],
        "first_check": "Poduszka stopu 2-5mm, ciśnienie docisku",
        "solutions": [
            {"priority": 1, "action": "Zwiększ ciśnienie docisku", "area": "process", "effectiveness": 3},
            {"priority": 2, "action": "Wydłuż czas docisku", "area": "process", "effectiveness": 2},
            {"priority": 3, "action": "Obniż temp. formy w obszarze wady", "area": "process", "effectiveness": 2},
            {"priority": 4, "action": "Powiększ przekrój wlewu", "area": "mould", "effectiveness": 2},
            {"priority": 5, "action": "Stosunek żebro/ścianka max 2/3", "area": "design", "effectiveness": 3},
        ],
        "decision_tree": {
            "Q1": {
                "question": "Czy poduszka stopu wynosi 2-5mm?",
                "yes_next": "Q2",
                "no_action": "Zwiększ dozowanie (poduszka powinna być 2-5mm = 5-10% skoku)"
            },
            "Q2": {
                "question": "Czy zapadnięcia są przy GRUBYCH sekcjach?",
                "yes_action": "ZWIĘKSZ ciśnienie docisku",
                "no_next": "Q3"
            },
            "Q3": {
                "question": "Czy zapadnięcia są przy CIENKICH ściankach?",
                "yes_action": "ZWIĘKSZ czas docisku",
                "no_next": "Q4"
            },
            "Q4": {
                "question": "Czy są problemy z rozformowaniem?",
                "yes_action": "Sprawdź kompleksowo: odpowietrzenie, wymiary wlewu, stosunek żebro/ścianka max 2/3",
                "no_action": "Sprawdź kompleksowo: odpowietrzenie, wymiary wlewu, stosunek żebro/ścianka max 2/3"
            }
        },
        "keywords": ["zapadnięcia", "sink", "grube sekcje", "żebra", "ciśnienie docisku", "skurcz"],
        "related_defects": ["D019"],
        "high_risk_materials": ["PP", "PE", "PA66", "POM"],
        "design_rule": "Stosunek grubości żebra do ścianki: max 2/3 (67%)"
    },
    
    # =========================================================================
    # D002: BURNT STREAKS
    # =========================================================================
    "D002": {
        "id": "D002",
        "name_en": "Burnt Streaks",
        "name_pl": "Smugi przypalenia",
        "category": DefectCategory.STREAKS,
        "severity": DefectSeverity.HIGH,
        "flowchart_id": "FC02",
        "physical_cause": "Degradacja termiczna stopu - skrócenie łańcucha (srebrne) lub zmiana makromolekuł (brązowe)",
        "symptoms": [
            "Smugi periodyczne",
            "Za wąskimi przekrojami",
            "Przy ostrych krawędziach"
        ],
        "first_check": "Temperatura stopu, czas przebywania, hot runner",
        "diagnostic_test": "Wtrysk w powietrze - smugi w strużce = plastyfikacja, czysta = forma",
        "solutions": [
            {"priority": 1, "action": "Obniż temperaturę stopu", "area": "process", "effectiveness": 3},
            {"priority": 2, "action": "Zmniejsz czas przebywania", "area": "process", "effectiveness": 3},
            {"priority": 3, "action": "Profil prędkości wolno-szybko", "area": "process", "effectiveness": 2},
            {"priority": 4, "action": "Sprawdź hot runner", "area": "mould", "effectiveness": 2},
            {"priority": 5, "action": "Zmniejsz udział regranulatu", "area": "material", "effectiveness": 2},
        ],
        "decision_tree": {
            "Q1": {
                "question": "Czy temp. stopu jest w ZAKRESIE przetwórstwa?",
                "yes_next": "Q2",
                "no_action": "OBNIŻ temperaturę cylindra"
            },
            "Q2": {
                "question": "Czy regranulat jest >20% lub wielokrotnie przetopiony?",
                "yes_action": "Zmniejsz udział regranulatu lub użyj maszyny o wyższej wydajności",
                "no_next": "Q3"
            },
            "Q3": {
                "question": "Czy smugi znikają przy wtrysku w powietrze?",
                "yes_action": "Problem w FORMIE: obniż prędkość, sprawdź hot runner, unikaj ostrych krawędzi",
                "no_action": "Problem w PLASTYFIKACJI: sprawdź suszenie, czas przebywania, obniż obroty"
            }
        },
        "keywords": ["przypalenie", "burnt", "degradacja", "temperatura", "czas przebywania"],
        "related_defects": ["D003", "D020"],
        "high_risk_materials": ["PVC", "POM", "PA"]
    },
    
    # =========================================================================
    # D003: MOISTURE STREAKS
    # =========================================================================
    "D003": {
        "id": "D003",
        "name_en": "Moisture Streaks",
        "name_pl": "Smugi wilgoci",
        "category": DefectCategory.STREAKS,
        "severity": DefectSeverity.HIGH,
        "flowchart_id": "FC03",
        "physical_cause": "Wilgoć w granulacie tworzy parę wodną wypychaną na powierzchnię",
        "critical_rule": "90% SREBRNYCH SMUG dla PA/PC/ABS = WILGOĆ! Sprawdź suszenie NAJPIERW!",
        "symptoms": [
            "Srebrne smugi",
            "Pęcherzyki przy wtrysku w powietrze",
            "Struktury kraterowe"
        ],
        "first_check": "SUSZENIE MATERIAŁU! (sprawdź wilgotność)",
        "diagnostic_test": "Wtrysk w powietrze - pęcherzyki/para = wilgoć",
        "solutions": [
            {"priority": 1, "action": "SPRAWDŹ SUSZENIE (90% przypadków!)", "area": "material", "effectiveness": 3},
            {"priority": 2, "action": "Usuń kondensację z formy", "area": "mould", "effectiveness": 3},
            {"priority": 3, "action": "Podawaj z suszarni w zamkniętym systemie", "area": "material", "effectiveness": 3},
            {"priority": 4, "action": "Zmień opakowanie na aluminizowane", "area": "material", "effectiveness": 2},
        ],
        "decision_tree": {
            "Q1": {
                "question": "Czy FORMA jest odpowiednio sucha (brak kondensacji)?",
                "yes_next": "Q2",
                "no_action": "Usuń problem z formą: izolacja termiczna, usuń nieszczelności chłodzenia"
            },
            "Q2": {
                "question": "Czy MATERIAŁ został odpowiednio wysuszony?",
                "yes_next": "Q3",
                "no_action": "WYSUSZ materiał wg zaleceń: PA66: 80°C/4h/max 0.10%, PC: 120°C/4h/max 0.02%"
            },
            "Q3": {
                "question": "Czy materiał jest prawidłowo przechowywany i podawany?",
                "yes_action": "Zmień opakowanie na aluminizowane z osuszaczem",
                "no_action": "Podawaj BEZPOŚREDNIO z suszarni w zamkniętym systemie"
            }
        },
        "keywords": ["wilgoć", "moisture", "suszenie", "drying", "srebrne smugi", "higroskopijny"],
        "related_defects": ["D002", "D005"],
        "high_risk_materials": ["PA6", "PA66", "PC", "PET", "PBT", "ABS", "PMMA"]
    },
    
    # =========================================================================
    # D008: WELD LINES
    # =========================================================================
    "D008": {
        "id": "D008",
        "name_en": "Weld Lines",
        "name_pl": "Linie łączenia",
        "category": DefectCategory.FLOW,
        "severity": DefectSeverity.HIGH,
        "flowchart_id": "FC09",
        "physical_cause": "Łączenie frontów przepływu przy niedostatecznej temp/ciśnieniu",
        "critical_rule": "TYLKO wysoka temp formy daje ZNACZĄCY efekt! +1°C = ~+2% czasu cyklu",
        "symptoms": [
            "Widoczna linia gdzie łączą się strumienie",
            "Karb (notch)",
            "Zmiana koloru przy pigmentach metalicznych"
        ],
        "first_check": "TEMPERATURA FORMY (największy wpływ!)",
        "solutions": [
            {"priority": 1, "action": "ZWIĘKSZ temperaturę formy", "area": "process", "effectiveness": 3, "note": "+1°C = ~+2% cyklu"},
            {"priority": 2, "action": "Przenieś wlew w inne miejsce", "area": "mould", "effectiveness": 3},
            {"priority": 3, "action": "Powiększ przekrój wlewu", "area": "mould", "effectiveness": 2},
            {"priority": 4, "action": "Popraw odpowietrzenie przy linii", "area": "mould", "effectiveness": 1},
        ],
        "decision_tree": {
            "Q1": {
                "question": "Czy temperatura formy jest MAKSYMALNA dla materiału?",
                "yes_next": "Q2",
                "no_action": "ZWIĘKSZ temperaturę formy! To jedyne działanie o ZNACZĄCYM wpływie!"
            },
            "Q2": {
                "question": "Czy jest możliwość zmiany pozycji wlewu?",
                "yes_action": "PRZENIEŚ wlew aby linia była w mniej widocznym miejscu",
                "no_next": "Q3"
            },
            "Q3": {
                "question": "Czy można zwiększyć przekrój wlewu?",
                "yes_action": "POWIĘKSZ przekrój wlewu",
                "no_action": "Działania o MAŁYM wpływie: odpowietrzenie, prędkość, ciśnienie"
            }
        },
        "keywords": ["weld line", "linia łączenia", "temperatura formy", "front przepływu"],
        "related_defects": ["D007", "D009"],
        "high_risk_materials": ["PA66-GF30", "PC", "metallic_pigments"],
        "weld_strength": {
            "PP": "70-90%",
            "PA66_GF30": "40-60% (włókna nie przechodzą!)"
        }
    },
    
    # =========================================================================
    # D010: DIESEL EFFECT (BURNS)
    # =========================================================================
    "D010": {
        "id": "D010",
        "name_en": "Diesel Effect / Burns",
        "name_pl": "Efekt diesla / Przypalenia",
        "category": DefectCategory.VENTING,
        "severity": DefectSeverity.CRITICAL,
        "flowchart_id": "FC11",
        "physical_cause": "Powietrze nie może uciec → sprężane adiabatycznie → >400°C → przypala tworzywo",
        "critical_rule": "Efekt diesla to CZYSTY PROBLEM ODPOWIETRZENIA! Może USZKODZIĆ formę!",
        "symptoms": [
            "Przypalenia na końcach przepływu",
            "Przy ślepych kieszeniach, żebrach",
            "Gdzie łączą się fronty przepływu",
            "Korozja powierzchni formy"
        ],
        "first_check": "ODPOWIETRZENIE! Kanały, siła zwarcia",
        "solutions": [
            {"priority": 1, "action": "Wyczyść kanały odpowietrzające", "area": "mould", "effectiveness": 3},
            {"priority": 2, "action": "Obniż siłę zwarcia (do SF 1.2)", "area": "machine", "effectiveness": 3},
            {"priority": 3, "action": "Obniż prędkość wtrysku", "area": "process", "effectiveness": 3},
            {"priority": 4, "action": "Dodaj/pogłęb kanały odpowietrzające", "area": "mould", "effectiveness": 3},
            {"priority": 5, "action": "Użyj wkładek odpowietrzających (spiek)", "area": "mould", "effectiveness": 3},
        ],
        "decision_tree": {
            "Q1": {
                "question": "Czy wada występuje CIĄGLE w produkcji seryjnej?",
                "yes_next": "Q2",
                "no_action": "WYCZYŚĆ kanały odpowietrzające (zanieczyszczenia blokują)"
            },
            "Q2": {
                "question": "Czy OBNIŻENIE siły zwarcia pomaga?",
                "yes_action": "UTRZYMAJ niższą siłę zwarcia (min SF 1.2 dla wypływek)",
                "no_action": "KONIECZNE modyfikacje formy: dodaj kanały, wkładki odpowietrzające, przenieś wlew"
            }
        },
        "keywords": ["diesel", "przypalenie", "burn", "odpowietrzenie", "venting"],
        "related_defects": ["D013", "D008"],
        "venting_depths": {
            "PE_PP": "0.02-0.03mm",
            "PS_ABS": "0.02-0.03mm",
            "PA": "0.01-0.02mm (niska lepkość!)",
            "PC": "0.02-0.03mm",
            "POM": "0.01-0.02mm (niska lepkość!)"
        }
    },
    
    # =========================================================================
    # D013: SHORT SHOTS
    # =========================================================================
    "D013": {
        "id": "D013",
        "name_en": "Short Shots",
        "name_pl": "Niedolewy",
        "category": DefectCategory.FILLING,
        "severity": DefectSeverity.CRITICAL,
        "flowchart_id": "FC14",
        "physical_cause": "Niedostateczna objętość, ciśnienie lub przedwczesne zamrożenie",
        "critical_rule": "Niedolew z odpowietrzania NIE MUSI powodować diesla!",
        "symptoms": [
            "Niepełny detal",
            "Brakujące fragmenty",
            "Często na końcu przepływu"
        ],
        "first_check": "Dozowanie (poduszka 2-5mm), ciśnienie, odpowietrzenie",
        "solutions": [
            {"priority": 1, "action": "Zwiększ dozowanie", "area": "process", "effectiveness": 3},
            {"priority": 2, "action": "Zwiększ ciśnienie wtrysku", "area": "process", "effectiveness": 3},
            {"priority": 3, "action": "Sprawdź odpowietrzenie", "area": "mould", "effectiveness": 3},
            {"priority": 4, "action": "Dostosuj profil prędkości", "area": "process", "effectiveness": 2},
            {"priority": 5, "action": "Zwiększ temp. stopu/formy", "area": "process", "effectiveness": 2},
        ],
        "decision_tree": {
            "Q1": {
                "question": "Czy objętość DOZOWANIA jest wystarczająca (poduszka 2-5mm)?",
                "yes_next": "Q2",
                "no_action": "ZWIĘKSZ dozowanie (poduszka 5-10% skoku)"
            },
            "Q2": {
                "question": "Czy CIŚNIENIE WTRYSKU jest wystarczające?",
                "yes_next": "Q3",
                "no_action": "ZWIĘKSZ ciśnienie wtrysku lub użyj większej maszyny"
            },
            "Q3": {
                "question": "Czy zmiana PRĘDKOŚCI wtrysku pomaga?",
                "yes_action": "DOSTOSUJ profil prędkości (wolno-szybko)",
                "no_action": "Sprawdź: odpowietrzenie, przekrój wlewu, temp. stopu/formy, MFI materiału"
            }
        },
        "keywords": ["short shot", "niedolew", "niepełny", "dozowanie", "ciśnienie"],
        "related_defects": ["D010", "D014"]
    },
    
    # =========================================================================
    # D014: FLASH
    # =========================================================================
    "D014": {
        "id": "D014",
        "name_en": "Flash",
        "name_pl": "Wypływki",
        "category": DefectCategory.FILLING,
        "severity": DefectSeverity.HIGH,
        "flowchart_id": "FC15",
        "physical_cause": "Szczeliny przekroczone, siła zwarcia niedostateczna, ciśnienie zbyt wysokie",
        "critical_rule": "Wypływki mogą USZKODZIĆ formę w KILKA CYKLI! Reaguj NATYCHMIAST!",
        "symptoms": [
            "Cienka błonka na linii podziału",
            "Przy wypychaczach",
            "Przy odpowietrzeniu"
        ],
        "first_check": "Siła zwarcia, stan formy, ciśnienie",
        "solutions": [
            {"priority": 1, "action": "Zwiększ siłę zwarcia", "area": "machine", "effectiveness": 3},
            {"priority": 2, "action": "NAPRAW formę (NATYCHMIAST!)", "area": "mould", "effectiveness": 3},
            {"priority": 3, "action": "Profil wolno-szybko-wolno", "area": "process", "effectiveness": 2},
            {"priority": 4, "action": "Obniż ciśnienie docisku", "area": "process", "effectiveness": 2},
        ],
        "decision_tree": {
            "Q1": {
                "question": "Czy SIŁA ZWARCIA jest wystarczająca (0.4-0.7 t/cm²)?",
                "yes_next": "Q2",
                "no_action": "ZWIĘKSZ siłę zwarcia lub użyj większej maszyny"
            },
            "Q2": {
                "question": "Czy forma wymaga NAPRAWY powierzchni uszczelniających?",
                "yes_action": "NAPRAW FORMĘ NATYCHMIAST! Wyszlifuj powierzchnie, sprawdź równoległość",
                "no_next": "Q3"
            },
            "Q3": {
                "question": "Czy zmiana PRĘDKOŚCI wtrysku pomaga?",
                "yes_action": "UŻYJ profilu wolno-szybko lub wolno-szybko-wolno",
                "no_action": "Obniż ciśnienie docisku, temp. stopu, wcześniejsze przełączenie"
            }
        },
        "keywords": ["flash", "wypływki", "siła zwarcia", "linia podziału"],
        "related_defects": ["D013"],
        "clamping_force": {
            "PP_PE": "0.3-0.5 t/cm²",
            "PS_ABS": "0.4-0.6 t/cm²",
            "PA_PC_POM": "0.5-0.7 t/cm²"
        }
    },
    
    # =========================================================================
    # D009: JETTING
    # =========================================================================
    "D009": {
        "id": "D009",
        "name_en": "Jetting",
        "name_pl": "Jetting / Strumień swobodny",
        "category": DefectCategory.FLOW,
        "severity": DefectSeverity.MEDIUM,
        "flowchart_id": "FC10",
        "physical_cause": "Stop nie rozwija frontalnego przepływu - strumień wystrzeliwuje z wlewu",
        "symptoms": [
            "Wzór wężyka na powierzchni",
            "Fałdy, zagięcia",
            "Różnice koloru/połysku"
        ],
        "first_check": "Prędkość wtrysku przez wlew, konstrukcja wlewu",
        "solutions": [
            {"priority": 1, "action": "Profil WOLNO-SZYBKO (wolny start)", "area": "process", "effectiveness": 3},
            {"priority": 2, "action": "Zmień typ wlewu (ukośny, wachlarzowy)", "area": "mould", "effectiveness": 3},
            {"priority": 3, "action": "Powiększ wlew", "area": "mould", "effectiveness": 2},
            {"priority": 4, "action": "Zwiększ temp. stopu/formy", "area": "process", "effectiveness": 2},
        ],
        "decision_tree": {
            "Q1": {
                "question": "Czy PRĘDKOŚĆ WTRYSKU jest dostosowana?",
                "yes_next": "Q2",
                "no_action": "Użyj profilu WOLNO-SZYBKO: wolno przez wlew, szybko napełnianie"
            },
            "Q2": {
                "question": "Czy konstrukcja WLEWU jest odpowiednia?",
                "yes_action": "Sprawdź: rozmiar wlewu, temp. stopu/formy, kierunek strumienia",
                "no_action": "ZMIEŃ typ wlewu: wachlarzowy, filmowy, ukośny do ścianki"
            }
        },
        "keywords": ["jetting", "wężyk", "strumień", "profil wolno-szybko"],
        "related_defects": ["D008", "D011"]
    },
    
    # =========================================================================
    # D007: GLOSS DIFFERENCES
    # =========================================================================
    "D007": {
        "id": "D007",
        "name_en": "Gloss Differences",
        "name_pl": "Różnice połysku",
        "category": DefectCategory.SURFACE,
        "severity": DefectSeverity.MEDIUM,
        "flowchart_id": "FC07",
        "physical_cause": "Różne warunki kontaktu stopu ze ścianką - temp., prędkość, ciśnienie",
        "symptoms": [
            "Strefy matowe i błyszczące",
            "Przy liniach łączenia",
            "Przy zmianach grubości"
        ],
        "first_check": "Temperatura formy, jednorodność chłodzenia",
        "solutions": [
            {"priority": 1, "action": "Wyrównaj chłodzenie formy (ΔT max 5°C)", "area": "mould", "effectiveness": 3},
            {"priority": 2, "action": "Zwiększ temp. formy", "area": "process", "effectiveness": 3},
            {"priority": 3, "action": "Powiększ wlew", "area": "mould", "effectiveness": 2},
            {"priority": 4, "action": "Zwiększ prędkość wtrysku", "area": "process", "effectiveness": 2},
        ],
        "decision_tree": {
            "Q1": {
                "question": "Czy TEMPERATURA FORMY jest jednorodna (ΔT inlet/outlet max 5°C)?",
                "yes_next": "Q2",
                "no_action": "WYRÓWNAJ chłodzenie: przepływ medium, usuń zatory"
            },
            "Q2": {
                "question": "Czy ZWIĘKSZENIE temp. formy pomaga?",
                "yes_action": "UTRZYMAJ wyższą temperaturę formy",
                "no_action": "Sprawdź: wlew, prędkość wtrysku, ciśnienie docisku, teksturę formy"
            }
        },
        "keywords": ["połysk", "gloss", "matowe", "chłodzenie"],
        "related_defects": ["D008", "D006"]
    },
    
    # =========================================================================
    # D006: GLASS FIBRE STREAKS
    # =========================================================================
    "D006": {
        "id": "D006",
        "name_en": "Glass Fibre Streaks",
        "name_pl": "Smugi włókna szklanego",
        "category": DefectCategory.STREAKS,
        "severity": DefectSeverity.MEDIUM,
        "flowchart_id": "FC06",
        "physical_cause": "Orientacja włókien + różnica skurczu (włókno:tworzywo = 1:200)",
        "symptoms": [
            "Szorstka, matowa powierzchnia",
            "Widoczne włókna",
            "Szczególnie przy wlewie"
        ],
        "first_check": "Temperatura formy (wyższa = lepsze otulenie)",
        "solutions": [
            {"priority": 1, "action": "ZWIĘKSZ temp. formy ZNACZĄCO", "area": "process", "effectiveness": 3},
            {"priority": 2, "action": "Przenieś wlew w niewidoczne miejsce", "area": "mould", "effectiveness": 3},
            {"priority": 3, "action": "Zwiększ temp. stopu", "area": "process", "effectiveness": 2},
            {"priority": 4, "action": "Materiał z krótszym włóknem", "area": "material", "effectiveness": 2},
        ],
        "decision_tree": {
            "Q1": {
                "question": "Czy TEMPERATURA FORMY jest wysoka?",
                "yes_next": "Q2",
                "no_action": "ZWIĘKSZ temp. formy ZNACZĄCO! PA66-GF: 80-100°C, PBT-GF: 80-100°C"
            },
            "Q2": {
                "question": "Czy wlew jest w miejscu WIDOCZNYM?",
                "yes_action": "PRZENIEŚ wlew w niewidoczne miejsce (smugi przy wlewie najtrudniejsze!)",
                "no_action": "Zwiększ temp. stopu, obniż prędkość, materiał z krótszym włóknem"
            }
        },
        "keywords": ["włókno szklane", "glass fibre", "GF", "szorstka powierzchnia"],
        "related_defects": ["D008", "D007"],
        "high_risk_materials": ["PA66-GF30", "PA6-GF30", "PBT-GF30"]
    },
    
    # =========================================================================
    # D012: STRESS WHITENING
    # =========================================================================
    "D012": {
        "id": "D012",
        "name_en": "Stress Whitening / Cracks",
        "name_pl": "Bielenie / Pęknięcia naprężeniowe",
        "category": DefectCategory.STRESS,
        "severity": DefectSeverity.HIGH,
        "flowchart_id": "FC13",
        "physical_cause": "Przekroczona maksymalna deformacja tworzywa - naprężenia chłodzenia/przepływowe/rozprężania",
        "critical_rule": "Rozformowanie BEZ ciśnienia resztkowego! Zawiasy zginaj w CIEPŁYM stanie!",
        "symptoms": [
            "Białe plamy przy rozformowaniu",
            "Pęknięcia przy krawędziach",
            "Przy zawiasach integralnych"
        ],
        "first_check": "Rozformowanie BEZ ciśnienia resztkowego",
        "solutions": [
            {"priority": 1, "action": "Zwiększ czas chłodzenia (rozformowanie bez ciśnienia)", "area": "process", "effectiveness": 3},
            {"priority": 2, "action": "Zginaj zawiasy w CIEPŁYM stanie", "area": "process", "effectiveness": 3},
            {"priority": 3, "action": "Zaokrąglij krawędzie (min R=0.5mm)", "area": "design", "effectiveness": 3},
            {"priority": 4, "action": "Obniż ciśnienie docisku", "area": "process", "effectiveness": 2},
        ],
        "decision_tree": {
            "Q1": {
                "question": "Czy rozformowanie jest BEZ CIŚNIENIA RESZTKOWEGO?",
                "yes_next": "Q2",
                "no_action": "ZWIĘKSZ czas chłodzenia - detal musi być 'luźny' w formie"
            },
            "Q2": {
                "question": "Czy problem dotyczy ZAWIASÓW integralnych?",
                "yes_action": "Zginaj zawiasy w CIEPŁYM stanie (tuż po rozformowaniu)!",
                "no_action": "Zaokrąglij krawędzie, obniż ciśnienie docisku, wygrzewanie dla PC/PMMA"
            }
        },
        "keywords": ["stress", "naprężenia", "bielenie", "pęknięcia", "zawias"],
        "related_defects": ["D016", "D001"],
        "high_risk_materials": ["PC", "PMMA", "PS", "ABS"]
    },
    
    # =========================================================================
    # Additional defects (summary entries)
    # =========================================================================
    "D004": {
        "id": "D004",
        "name_en": "Colour Streaks",
        "name_pl": "Smugi koloru",
        "category": DefectCategory.STREAKS,
        "severity": DefectSeverity.MEDIUM,
        "flowchart_id": "FC04",
        "physical_cause": "Niejednorodne rozprowadzenie pigmentu - aglomeracje, niekompatybilny masterbatch",
        "symptoms": ["Smugi barwnika", "Nierównomierne zabarwienie"],
        "first_check": "Kompatybilność masterbatcha (MFI!), mieszanie",
        "solutions": [
            {"priority": 1, "action": "Sprawdź kompatybilność MFI masterbatcha", "area": "material", "effectiveness": 3},
            {"priority": 2, "action": "Zwiększ przeciwciśnienie", "area": "process", "effectiveness": 3},
            {"priority": 3, "action": "Użyj ślimaka z mieszaniem", "area": "machine", "effectiveness": 2},
        ],
        "keywords": ["kolor", "pigment", "masterbatch", "MFI"],
        "related_defects": ["D003", "D017"]
    },
    
    "D005": {
        "id": "D005",
        "name_en": "Air Streaks",
        "name_pl": "Smugi powietrza",
        "category": DefectCategory.STREAKS,
        "severity": DefectSeverity.MEDIUM,
        "flowchart_id": "FC05",
        "physical_cause": "Powietrze zamknięte przy żebrach lub zassane przy dekompresji",
        "symptoms": ["Smugi przy wlewie (dekompresja)", "Smugi przy żebrach (zamknięcie)"],
        "first_check": "Dekompresja, odpowietrzenie przy żebrach",
        "solutions": [
            {"priority": 1, "action": "Zmniejsz/zlikwiduj dekompresję", "area": "process", "effectiveness": 3},
            {"priority": 2, "action": "Popraw odpowietrzenie przy żebrach", "area": "mould", "effectiveness": 3},
            {"priority": 3, "action": "Obniż prędkość wtrysku", "area": "process", "effectiveness": 2},
        ],
        "keywords": ["powietrze", "air", "dekompresja", "żebra"],
        "related_defects": ["D003", "D019"]
    },
    
    "D011": {
        "id": "D011",
        "name_en": "Record Grooves",
        "name_pl": "Efekt płyty gramofonowej",
        "category": DefectCategory.SURFACE,
        "severity": DefectSeverity.MEDIUM,
        "flowchart_id": "FC12",
        "physical_cause": "Zamrożony front przepływu utrudnia kontakt ze ścianką",
        "symptoms": ["Koncentryczne pierścienie", "Wzór płyty winylowej"],
        "first_check": "Prędkość wtrysku, temperatura stopu",
        "solutions": [
            {"priority": 1, "action": "Zwiększ prędkość wtrysku", "area": "process", "effectiveness": 3},
            {"priority": 2, "action": "Zwiększ temp. stopu", "area": "process", "effectiveness": 3},
            {"priority": 3, "action": "Zwiększ temp. formy", "area": "process", "effectiveness": 2},
        ],
        "keywords": ["record grooves", "pierścienie", "prędkość wtrysku"],
        "related_defects": ["D009", "D007"]
    },
    
    "D015": {
        "id": "D015",
        "name_en": "Ejector Marks",
        "name_pl": "Ślady wypychaczy",
        "category": DefectCategory.DEMOULDING,
        "severity": DefectSeverity.MEDIUM,
        "flowchart_id": "FC16",
        "physical_cause": "Różnice temperatury, złe pasowanie, za duża siła rozformowania",
        "symptoms": ["Wgłębienia/wypukłości przy wypychaczach", "Różnice połysku"],
        "first_check": "Temperatura wypychaczy, pasowanie, siła rozformowania",
        "solutions": [
            {"priority": 1, "action": "Wyrównaj temp. wypychacza z formą", "area": "mould", "effectiveness": 3},
            {"priority": 2, "action": "Popraw pasowanie (±0.01mm)", "area": "mould", "effectiveness": 3},
            {"priority": 3, "action": "Zmniejsz siłę rozformowania", "area": "process", "effectiveness": 2},
        ],
        "keywords": ["ejector", "wypychacz", "pasowanie"],
        "related_defects": ["D012", "D016"]
    },
    
    "D016": {
        "id": "D016",
        "name_en": "Deformation During Demoulding",
        "name_pl": "Deformacje przy rozformowaniu",
        "category": DefectCategory.DEMOULDING,
        "severity": DefectSeverity.MEDIUM,
        "flowchart_id": "FC17",
        "physical_cause": "Siły rozformowania za wysokie, niewystarczające kąty pochylenia, podcięcia",
        "symptoms": ["Zarysowania", "Pęknięcia", "Rozciągnięte obszary"],
        "first_check": "Kąty pochylenia (min 0.5°), podcięcia",
        "solutions": [
            {"priority": 1, "action": "Zwiększ kąty pochylenia (min 0.5°, +1° na 0.025mm tekstury)", "area": "mould", "effectiveness": 3},
            {"priority": 2, "action": "Wypoleruj formę W KIERUNKU rozformowania", "area": "mould", "effectiveness": 3},
            {"priority": 3, "action": "Zwiększ czas chłodzenia", "area": "process", "effectiveness": 2},
        ],
        "keywords": ["deformacja", "rozformowanie", "kąty pochylenia", "draft"],
        "related_defects": ["D015", "D012"]
    },
    
    "D017": {
        "id": "D017",
        "name_en": "Flaking",
        "name_pl": "Łuszczenie",
        "category": DefectCategory.SURFACE,
        "severity": DefectSeverity.MEDIUM,
        "flowchart_id": "FC18",
        "physical_cause": "Niewystarczające wiązanie warstw - kontaminacja, niekompatybilny masterbatch",
        "symptoms": ["Łuszczenie warstw", "Odpadanie powierzchni"],
        "first_check": "Kontaminacja, kompatybilność masterbatcha",
        "solutions": [
            {"priority": 1, "action": "Sprawdź czystość materiału", "area": "material", "effectiveness": 3},
            {"priority": 2, "action": "Sprawdź kompatybilność masterbatcha", "area": "material", "effectiveness": 3},
            {"priority": 3, "action": "Obniż prędkość wtrysku", "area": "process", "effectiveness": 2},
        ],
        "keywords": ["łuszczenie", "flaking", "kontaminacja", "masterbatch"],
        "related_defects": ["D004", "D003"]
    },
    
    "D018": {
        "id": "D018",
        "name_en": "Cold Slugs",
        "name_pl": "Zimne zatory",
        "category": DefectCategory.FLOW,
        "severity": DefectSeverity.MEDIUM,
        "flowchart_id": "FC19",
        "physical_cause": "Zestalony materiał w dyszy transportowany do formy",
        "symptoms": ["Smugi jak ogony komet", "Rozrzucone po detalu"],
        "first_check": "Temperatura dyszy, wycofanie jednostki",
        "solutions": [
            {"priority": 1, "action": "Zwiększ temp. dyszy (= temp. cyl + 10°C)", "area": "process", "effectiveness": 3},
            {"priority": 2, "action": "Wycofaj jednostkę wcześniej/nie wycofuj", "area": "process", "effectiveness": 3},
            {"priority": 3, "action": "Dodaj cold slug well (pułapkę)", "area": "mould", "effectiveness": 2},
        ],
        "keywords": ["cold slug", "zimny zator", "dysza", "temperatura"],
        "related_defects": ["D008", "D020"]
    },
    
    "D019": {
        "id": "D019",
        "name_en": "Entrapped Air / Blisters",
        "name_pl": "Pęcherze powietrza",
        "category": DefectCategory.VENTING,
        "severity": DefectSeverity.MEDIUM,
        "flowchart_id": "FC20",
        "physical_cause": "Powietrze zamknięte w stopie - dekompresja lub plastyfikacja",
        "symptoms": ["Pęcherze na powierzchni/wewnątrz", "Pustki z gazem"],
        "first_check": "Dekompresja (max 2-3mm), skok dozowania (1-3×D)",
        "solutions": [
            {"priority": 1, "action": "Zmniejsz/zwolnij dekompresję (max 2-3mm)", "area": "process", "effectiveness": 3},
            {"priority": 2, "action": "Skok dozowania 1-3× średnicy ślimaka", "area": "process", "effectiveness": 3},
            {"priority": 3, "action": "Zwiększ przeciwciśnienie", "area": "process", "effectiveness": 2},
        ],
        "keywords": ["pęcherze", "blisters", "powietrze", "dekompresja"],
        "related_defects": ["D001", "D005"]
    },
    
    "D020": {
        "id": "D020",
        "name_en": "Dark Spots",
        "name_pl": "Ciemne plamy",
        "category": DefectCategory.CONTAMINATION,
        "severity": DefectSeverity.MEDIUM,
        "flowchart_id": "FC21",
        "physical_cause": "Degradacja termiczna, zanieczyszczenia, zużycie elementów",
        "symptoms": ["Czarne/ciemne plamy", "Fragmenty zdegradowane"],
        "first_check": "Czystość granulatu, temp. stopu, hot runner",
        "solutions": [
            {"priority": 1, "action": "Sprawdź czystość granulatu", "area": "material", "effectiveness": 3},
            {"priority": 2, "action": "Wyczyść cylinder", "area": "machine", "effectiveness": 3},
            {"priority": 3, "action": "Obniż temp. stopu", "area": "process", "effectiveness": 2},
        ],
        "keywords": ["ciemne plamy", "dark spots", "zanieczyszczenia", "degradacja"],
        "related_defects": ["D002", "D018"]
    },
    
    "D021": {
        "id": "D021",
        "name_en": "Dull Spots Near Sprue",
        "name_pl": "Matowe plamy przy wlewie",
        "category": DefectCategory.SURFACE,
        "severity": DefectSeverity.LOW,
        "flowchart_id": "FC22",
        "physical_cause": "Silna orientacja przy małym wlewie + wysokiej prędkości",
        "symptoms": ["Matowe plamy przy wlewie", "Utrata połysku"],
        "first_check": "Przekrój wlewu, prędkość wtrysku",
        "solutions": [
            {"priority": 1, "action": "Powiększ wlew", "area": "mould", "effectiveness": 3},
            {"priority": 2, "action": "Profil wolno-szybko", "area": "process", "effectiveness": 3},
            {"priority": 3, "action": "Zwiększ temp. stopu", "area": "process", "effectiveness": 2},
        ],
        "keywords": ["matowe", "dull", "wlew", "orientacja"],
        "related_defects": ["D007", "D009"]
    }
}


# =============================================================================
# MATERIAL-SPECIFIC RULES
# =============================================================================

MATERIAL_RULES: Dict[str, Dict[str, Any]] = {
    "hygroscopic": {
        "materials": ["PA6", "PA66", "PA66-GF30", "PA6-GF30", "PC", "PC-ABS", "PBT", "PET", "PMMA", "ABS", "SAN"],
        "critical_rule": "90% srebrnych smug = WILGOĆ! Sprawdź suszenie NAJPIERW!",
        "drying_params": {
            "PA6": {"temp_c": 80, "time_h": 4, "max_moisture": 0.10},
            "PA66": {"temp_c": 80, "time_h": 4, "max_moisture": 0.10},
            "PA66-GF30": {"temp_c": 80, "time_h": 4, "max_moisture": 0.15},
            "PC": {"temp_c": 120, "time_h": 4, "max_moisture": 0.02},
            "PC-ABS": {"temp_c": 110, "time_h": 4, "max_moisture": 0.03},
            "PBT": {"temp_c": 120, "time_h": 4, "max_moisture": 0.04},
            "PET": {"temp_c": 140, "time_h": 4, "max_moisture": 0.02},
            "PMMA": {"temp_c": 80, "time_h": 4, "max_moisture": 0.05},
            "ABS": {"temp_c": 80, "time_h": 3, "max_moisture": 0.10},
        },
        "priority_defects": ["D003"]
    },
    
    "glass_filled": {
        "materials": ["PA66-GF30", "PA6-GF30", "PBT-GF30", "PP-GF30", "PC-GF20"],
        "rules": [
            "Anizotropowy skurcz - różny w kierunku włókien",
            "Wyższe temp. formy dla lepszego otulenia włókien",
            "Linie łączenia szczególnie słabe (40-60% wytrzymałości)",
            "Możliwe smugi włókna na powierzchni"
        ],
        "priority_defects": ["D006", "D008"],
        "weld_line_strength": "40-60%"
    },
    
    "amorphous": {
        "materials": ["PC", "PMMA", "PS", "ABS", "SAN", "PC-ABS"],
        "rules": [
            "Redukcja ciśnienia docisku zalecana",
            "Większa wrażliwość na pęknięcia naprężeniowe (ESC)",
            "Brak krystalizacji - prostsze chłodzenie"
        ],
        "priority_defects": ["D012"]
    },
    
    "semicrystalline": {
        "materials": ["PA6", "PA66", "POM", "PBT", "PP", "PE", "PET", "PEEK"],
        "rules": [
            "Stałe ciśnienie docisku dla pełnej krystalizacji",
            "Wyższe temp. formy dla pełnej krystalizacji",
            "Dłuższe czasy chłodzenia",
            "Większy skurcz niż amorficzne"
        ],
        "priority_defects": ["D001"]
    }
}


# =============================================================================
# QUICK DIAGNOSIS MATRIX
# =============================================================================

SYMPTOM_TO_DEFECT: Dict[str, List[str]] = {
    # Polish
    "zapadnięcia": ["D001"],
    "srebrne smugi": ["D003", "D002"],
    "brązowe smugi": ["D002"],
    "linia łączenia": ["D008"],
    "przypalenia": ["D010"],
    "niedolew": ["D013"],
    "wypływki": ["D014"],
    "jetting": ["D009"],
    "wężyk": ["D009"],
    "pierścienie": ["D011"],
    "bielenie": ["D012"],
    "pęknięcia": ["D012"],
    "połysk": ["D007"],
    "łuszczenie": ["D017"],
    "wypychacze": ["D015"],
    "deformacja": ["D016"],
    "wilgoć": ["D003"],
    "włókno": ["D006"],
    "ciemne plamy": ["D020"],
    "zimne zatory": ["D018"],
    "pęcherze": ["D019"],
    
    # English
    "sink": ["D001"],
    "silver streaks": ["D003", "D002"],
    "burn": ["D010", "D002"],
    "weld line": ["D008"],
    "short shot": ["D013"],
    "flash": ["D014"],
    "gloss": ["D007"],
    "flaking": ["D017"],
    "ejector": ["D015"],
    "moisture": ["D003"],
    "glass fibre": ["D006"],
    "dark spots": ["D020"],
    "cold slug": ["D018"],
    "blister": ["D019"],
}


# =============================================================================
# DIAGNOSTIC FUNCTIONS
# =============================================================================

def get_defect(defect_id: str) -> Optional[Dict[str, Any]]:
    """Get complete defect data by ID."""
    return DEFECTS_DATABASE.get(defect_id.upper())


def search_defects(
    query: Optional[str] = None,
    category: Optional[str] = None,
    severity: Optional[str] = None,
    material: Optional[str] = None
) -> List[Dict[str, Any]]:
    """
    Search defects by multiple criteria.
    
    Args:
        query: Text to search in names, keywords
        category: Filter by category
        severity: Filter by severity
        material: Filter by materials at risk
    
    Returns:
        List of matching defects
    """
    results = []
    
    for defect_id, defect in DEFECTS_DATABASE.items():
        # Check category
        if category:
            if str(defect.get("category", "")).lower() != category.lower():
                continue
        
        # Check severity
        if severity:
            if str(defect.get("severity", "")).lower() != severity.lower():
                continue
        
        # Check material
        if material:
            high_risk = defect.get("high_risk_materials", [])
            if material.upper() not in [m.upper() for m in high_risk]:
                # Also check material rules
                mat_found = False
                for cat_name, cat_data in MATERIAL_RULES.items():
                    if material.upper() in [m.upper() for m in cat_data.get("materials", [])]:
                        if defect_id in cat_data.get("priority_defects", []):
                            mat_found = True
                            break
                if not mat_found:
                    continue
        
        # Check query
        if query:
            query_lower = query.lower()
            searchable = (
                defect.get("name_en", "").lower() + " " +
                defect.get("name_pl", "").lower() + " " +
                " ".join(defect.get("keywords", []))
            )
            if query_lower not in searchable:
                continue
        
        results.append(defect)
    
    return results


def diagnose_from_symptom(symptom: str) -> Dict[str, Any]:
    """
    Quick diagnosis from symptom description.
    
    Args:
        symptom: Symptom text (PL or EN)
    
    Returns:
        Diagnosis with probable defects and actions
    """
    symptom_lower = symptom.lower()
    
    # Find matching defects
    matching_defects = []
    for key, defect_ids in SYMPTOM_TO_DEFECT.items():
        if key in symptom_lower:
            for did in defect_ids:
                if did not in matching_defects:
                    matching_defects.append(did)
    
    if not matching_defects:
        return {
            "found": False,
            "message": "Nie znaleziono dopasowania. Opisz dokładniej objaw.",
            "suggestions": list(SYMPTOM_TO_DEFECT.keys())[:10]
        }
    
    # Get defect details
    defects = []
    for did in matching_defects:
        defect = get_defect(did)
        if defect:
            defects.append({
                "id": did,
                "name_pl": defect.get("name_pl"),
                "name_en": defect.get("name_en"),
                "severity": str(defect.get("severity", "")),
                "first_check": defect.get("first_check"),
                "critical_rule": defect.get("critical_rule"),
                "flowchart_id": defect.get("flowchart_id")
            })
    
    return {
        "found": True,
        "symptom": symptom,
        "probable_defects": defects,
        "primary_defect": defects[0] if defects else None,
        "message": f"Znaleziono {len(defects)} możliwych wad"
    }


def run_decision_tree(defect_id: str, answers: Dict[str, bool] = None) -> Dict[str, Any]:
    """
    Run decision tree for a defect.
    
    Args:
        defect_id: Defect ID
        answers: Dict of question_id -> True/False answers
    
    Returns:
        Current state of decision tree with next question or action
    """
    defect = get_defect(defect_id)
    if not defect:
        return {"error": f"Defect {defect_id} not found"}
    
    tree = defect.get("decision_tree", {})
    if not tree:
        return {"error": f"No decision tree for {defect_id}"}
    
    if answers is None:
        answers = {}
    
    # Start from Q1
    current = "Q1"
    path = []
    
    while current in tree:
        node = tree[current]
        path.append({
            "node": current,
            "question": node.get("question")
        })
        
        if current not in answers:
            # Need answer for this question
            return {
                "defect_id": defect_id,
                "defect_name": defect.get("name_pl"),
                "current_question": {
                    "id": current,
                    "question": node.get("question")
                },
                "path": path,
                "awaiting_answer": True,
                "first_check": defect.get("first_check"),
                "critical_rule": defect.get("critical_rule")
            }
        
        # Process answer
        answer = answers[current]
        path[-1]["answer"] = "TAK" if answer else "NIE"
        
        if answer:  # YES
            if node.get("yes_action"):
                path[-1]["action"] = node["yes_action"]
            if node.get("yes_next"):
                current = node["yes_next"]
            else:
                break
        else:  # NO
            if node.get("no_action"):
                path[-1]["action"] = node["no_action"]
            if node.get("no_next"):
                current = node["no_next"]
            else:
                break
    
    # Collect all actions from path
    actions = [p.get("action") for p in path if p.get("action")]
    
    return {
        "defect_id": defect_id,
        "defect_name": defect.get("name_pl"),
        "complete": True,
        "path": path,
        "recommended_actions": actions,
        "solutions": defect.get("solutions", [])[:5],
        "related_defects": defect.get("related_defects", [])
    }


def get_material_diagnostic_rules(material: str) -> Dict[str, Any]:
    """
    Get diagnostic rules specific to a material.
    
    Args:
        material: Material ID (e.g., "PA66", "PC")
    
    Returns:
        Material-specific diagnostic rules
    """
    material_upper = material.upper()
    result = {
        "material": material,
        "categories": [],
        "rules": [],
        "priority_defects": [],
        "drying": None
    }
    
    for cat_name, cat_data in MATERIAL_RULES.items():
        materials = [m.upper() for m in cat_data.get("materials", [])]
        if material_upper in materials:
            result["categories"].append(cat_name)
            result["rules"].extend(cat_data.get("rules", []))
            result["priority_defects"].extend(cat_data.get("priority_defects", []))
            
            # Get drying params if hygroscopic
            if cat_name == "hygroscopic":
                drying = cat_data.get("drying_params", {})
                if material_upper in drying:
                    result["drying"] = drying[material_upper]
                elif material in drying:
                    result["drying"] = drying[material]
    
    return result


def get_drying_requirements(material: str) -> Dict[str, Any]:
    """Get drying requirements for a material."""
    rules = get_material_diagnostic_rules(material)
    if rules.get("drying"):
        return {
            "material": material,
            "required": True,
            **rules["drying"]
        }
    return {
        "material": material,
        "required": False,
        "message": f"{material} is not in hygroscopic category"
    }


def get_troubleshooting_statistics() -> Dict[str, Any]:
    """Get statistics about the troubleshooting database."""
    categories = {}
    severities = {}
    
    for defect in DEFECTS_DATABASE.values():
        cat = str(defect.get("category", "unknown"))
        sev = str(defect.get("severity", "unknown"))
        
        categories[cat] = categories.get(cat, 0) + 1
        severities[sev] = severities.get(sev, 0) + 1
    
    return {
        "total_defects": len(DEFECTS_DATABASE),
        "by_category": categories,
        "by_severity": severities,
        "symptom_keywords": len(SYMPTOM_TO_DEFECT),
        "material_categories": len(MATERIAL_RULES)
    }


def get_all_defects_summary() -> List[Dict[str, str]]:
    """Get summary of all defects."""
    return [
        {
            "id": d["id"],
            "name_en": d["name_en"],
            "name_pl": d["name_pl"],
            "category": str(d.get("category", "")),
            "severity": str(d.get("severity", "")),
            "flowchart": d.get("flowchart_id", ""),
            "first_check": d.get("first_check", "")
        }
        for d in DEFECTS_DATABASE.values()
    ]
