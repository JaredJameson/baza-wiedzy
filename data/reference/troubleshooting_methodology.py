"""
Troubleshooting Methodology - Dodatkowe elementy wiedzy.

Zawiera:
- Hierarchia przyczyn wad (60/25/15 rule)
- Case studies z praktyki
- Algorytm diagnostyczny
- Quick diagnosis matrix
"""

from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from enum import Enum


# =============================================================================
# HIERARCHIA PRZYCZYN WAD WTRYSKOWYCH
# =============================================================================

class CauseLevel(Enum):
    """Poziomy przyczyn wad - od najważniejszego"""
    DESIGN = "design"           # 60% problemów
    MACHINE = "machine"         # 25% problemów  
    PROCESS = "process"         # 15% problemów


CAUSE_HIERARCHY = {
    CauseLevel.DESIGN: {
        "percentage": 60,
        "description": "60% problemów można wyeliminować na etapie projektowania",
        "subcategories": [
            {
                "name": "Konstrukcja detalu",
                "examples": ["grubości ścianek", "żebra", "podcięcia", "promienie"]
            },
            {
                "name": "Projekt formy", 
                "examples": ["kanały", "chłodzenie", "odpowietrzenie", "wlewy"]
            },
            {
                "name": "Dobór materiału",
                "examples": ["właściwości vs wymagania", "przetwarzalność", "koszt"]
            }
        ],
        "key_insight": "Prawidłowe zaprojektowanie formy i detalu z uwzględnieniem materiału eliminuje WIĘKSZOŚĆ potencjalnych problemów."
    },
    CauseLevel.MACHINE: {
        "percentage": 25,
        "description": "25% problemów wynika z doboru i konfiguracji maszyny",
        "subcategories": [
            {
                "name": "Dobór wtryskarki",
                "examples": ["siła zwarcia", "objętość wtrysku", "wydajność plastyfikacji"]
            },
            {
                "name": "Konfiguracja ślimaka",
                "examples": ["L/D", "stopień sprężania", "geometria"]
            },
            {
                "name": "System regulacji temperatury",
                "examples": ["termostat formy", "chłodzenie", "hot runner"]
            }
        ],
        "key_insight": "Odpowiedni dobór maszyny do detalu i materiału znacząco ogranicza problemy procesowe."
    },
    CauseLevel.PROCESS: {
        "percentage": 15,
        "description": "15% problemów to kwestia parametrów procesu",
        "subcategories": [
            {
                "name": "Temperatury",
                "examples": ["cylinder", "dysza", "forma"]
            },
            {
                "name": "Ciśnienia",
                "examples": ["wtrysk", "docisk", "przeciwciśnienie"]
            },
            {
                "name": "Czasy",
                "examples": ["wtrysk", "docisk", "chłodzenie"]
            },
            {
                "name": "Prędkości",
                "examples": ["wtrysk", "obroty ślimaka", "rozformowanie"]
            }
        ],
        "key_insight": "Parametry procesu są najłatwiejsze do zmiany, ale rozwiązują tylko 15% problemów. Jeśli optymalizacja parametrów nie pomaga - szukaj przyczyny w designie lub maszynie."
    }
}


# =============================================================================
# ALGORYTM DIAGNOSTYCZNY
# =============================================================================

DIAGNOSTIC_ALGORITHM = {
    "steps": [
        {
            "step": 1,
            "name": "IDENTYFIKACJA WADY",
            "actions": [
                "Zdjęcie/opis wady",
                "Lokalizacja na detalu",
                "Częstotliwość występowania",
                "Kiedy zaczęła się pojawiać?"
            ],
            "output": "Charakterystyka wady"
        },
        {
            "step": 2,
            "name": "KLASYFIKACJA WADY",
            "actions": [
                "Porównaj z katalogiem 21 wad",
                "Sprawdź objawy charakterystyczne",
                "Określ prawdopodobną przyczynę"
            ],
            "output": "Typ wady (D001-D021)"
        },
        {
            "step": 3,
            "name": "FLOW CHART DLA WADY",
            "actions": [
                "Postępuj według drzewa decyzyjnego",
                "Zmieniaj JEDEN parametr naraz",
                "Obserwuj efekt przez 5-10 cykli"
            ],
            "output": "Działanie naprawcze"
        },
        {
            "step": 4,
            "name": "WERYFIKACJA ROZWIĄZANIA",
            "actions": [
                "Wada ustąpiła? → Zapisz zmiany",
                "Wada pozostaje? → Kolejny krok w flow chart",
                "Nowa wada? → Cofnij i analizuj"
            ],
            "output": "Rozwiązanie lub iteracja"
        }
    ],
    "golden_rule": "Zmieniaj JEDEN parametr naraz i obserwuj efekt przez 5-10 cykli zanim przejdziesz dalej."
}


# =============================================================================
# CASE STUDIES
# =============================================================================

@dataclass
class CaseStudy:
    """Studium przypadku z praktyki"""
    id: str
    title: str
    problem: str
    material: Optional[str]
    initial_diagnosis: str
    failed_attempts: List[Dict[str, str]]
    root_cause: str
    solution: str
    lesson_learned: str
    related_defects: List[str]


CASE_STUDIES: List[CaseStudy] = [
    CaseStudy(
        id="CS001",
        title="Bąbel powietrza w obudowie licznika",
        problem="Bąbel powietrza w pobliżu wlewu na obudowie z prowadnicami jaskółczego ogona",
        material=None,
        initial_diagnosis="Problem z odpowietrzeniem przy wlewie",
        failed_attempts=[
            {
                "action": "Redukcja prędkości wtrysku",
                "result": "Dziura pojawiła się w NOWYM miejscu - problem się przeniósł"
            },
            {
                "action": "Podniesienie temperatury stopu",
                "result": "Początkowo sukces, ale później pojawiły się WYPACZENIA"
            }
        ],
        root_cause="Siła zwarcia była ustawiona ZA WYSOKO - płaszczyzna podziału była zbyt szczelna dla odpowietrzenia",
        solution="Obniżenie siły zwarcia do poziomu zapewniającego lepsze odpowietrzenie przez płaszczyznę podziału (przy zachowaniu marginesu na wypływki)",
        lesson_learned="Siła zwarcia nie za wysoka, nie za niska → OPTYMALNA dla odpowietrzenia. Czasem rozwiązanie jest przeciwintuicyjne.",
        related_defects=["D010", "D019"]  # Diesel effect, Entrapped air
    ),
    CaseStudy(
        id="CS002",
        title="Szkiełko zegarka - linie łączenia",
        problem="Punkty zbieżności (widoczne linie łączenia) naprzeciwko kanału na szkiełku zegarka",
        material="PMMA lub PC (transparentny)",
        initial_diagnosis="Typowy problem weld lines przy detalu transparentnym",
        failed_attempts=[
            {
                "action": "Zwiększenie temperatury formy",
                "result": "Niewielka poprawa, ale linie nadal widoczne"
            },
            {
                "action": "Zwiększenie prędkości wtrysku",
                "result": "Brak poprawy"
            }
        ],
        root_cause="Nierównomierny front przepływu spowodowany WAHANIAMI GRUBOŚCI ŚCIANKI 0.1-0.15mm",
        solution="Dodatkowa obróbka rdzenia w celu wyrównania grubości ścianki → równomierny front przepływu → brak widocznych linii łączenia",
        lesson_learned="Przy weld lines na transparentnych detalach - NAJPIERW sprawdź jednorodność grubości ścianki. Różnice 0.1mm mogą być krytyczne!",
        related_defects=["D008"]  # Weld lines
    ),
    CaseStudy(
        id="CS003",
        title="Płytki wtykowe z pinami - pustki wewnętrzne",
        problem="Pustki (voids) wewnątrz detalu mimo wszystkich technik wtrysku",
        material=None,
        initial_diagnosis="Problem z ciśnieniem docisku lub skurczem",
        failed_attempts=[
            {
                "action": "Zwiększenie ciśnienia docisku",
                "result": "Brak poprawy - voids pozostają"
            },
            {
                "action": "Wydłużenie czasu docisku",
                "result": "Brak poprawy"
            },
            {
                "action": "Zwiększenie dozowania",
                "result": "Wypływki przy braku poprawy voids"
            }
        ],
        root_cause="Elementy były BEZPOŚREDNIO połączone z rozdzielaczem → wlew zbyt szybko zamarzał → ciśnienie docisku nie działało wystarczająco długo",
        solution="Przeprojektowanie systemu wlewowego: wlew powinien wychodzić ze ŚRODKA kanału/systemu kanałów, aby przepływ plastyczny mógł się prawidłowo uformować od wlewu na zewnątrz",
        lesson_learned="Bezpośrednie połączenia z kanałem są BARDZO NIEKORZYSTNE dla kompensacji skurczu. Zawsze projektuj wlew ze środka kanału.",
        related_defects=["D001", "D019"]  # Sink marks, Voids
    ),
    CaseStudy(
        id="CS004",
        title="Smugi srebrne na PA66-GF30 - fałszywa diagnoza",
        problem="Srebrne smugi na detalu z PA66-GF30, operator podejrzewał degradację",
        material="PA66-GF30",
        initial_diagnosis="Operator: degradacja termiczna (za wysoka temperatura)",
        failed_attempts=[
            {
                "action": "Obniżenie temperatury cylindra o 20°C",
                "result": "Smugi pozostają, dodatkowo problemy z napełnieniem"
            },
            {
                "action": "Zmniejszenie prędkości wtrysku",
                "result": "Brak poprawy"
            }
        ],
        root_cause="WILGOĆ w materiale. Suszarka działała, ale: (1) temperatura była za niska (60°C zamiast 80°C), (2) materiał leżał w leju przez noc bez suszenia",
        solution="Prawidłowe suszenie: 80°C / 4h / sprawdzenie wilgotności miernikiem (<0.1%). Materiał z leja usunięty i wysuszony od nowa.",
        lesson_learned="Dla materiałów higroskopijnych (PA, PC, ABS): 90% SREBRNYCH SMUG = WILGOĆ! ZAWSZE sprawdź suszenie NAJPIERW, nawet jeśli 'suszarka działa'.",
        related_defects=["D003", "D002"]  # Moisture streaks, Burnt streaks
    )
]


# =============================================================================
# QUICK DIAGNOSIS MATRIX
# =============================================================================

QUICK_DIAGNOSIS_MATRIX = [
    {
        "symptom": "Wgłębienia przy żebrach/grubych sekcjach",
        "likely_defect": "D001",
        "likely_cause": "Sink marks - niedostateczny docisk",
        "first_action": "↑ Ciśnienie docisku, sprawdź poduszkę 2-5mm",
        "confidence": 0.90
    },
    {
        "symptom": "Srebrne smugi (materiał higroskopijny: PA, PC, ABS)",
        "likely_defect": "D003",
        "likely_cause": "WILGOĆ 90%!",
        "first_action": "SPRAWDŹ SUSZENIE! (miernikiem wilgotności)",
        "confidence": 0.90,
        "critical": True
    },
    {
        "symptom": "Brązowe smugi/przebarwienia",
        "likely_defect": "D002",
        "likely_cause": "Degradacja termiczna",
        "first_action": "↓ Temp. stopu, sprawdź czas przebywania",
        "confidence": 0.85
    },
    {
        "symptom": "Linia widoczna gdzie łączą się strumienie",
        "likely_defect": "D008",
        "likely_cause": "Weld line - niska temp. formy",
        "first_action": "↑ Temp. formy (ZNACZĄCO - to jedyne co działa)",
        "confidence": 0.92
    },
    {
        "symptom": "Przypalenia na końcach przepływu/przy żebrach",
        "likely_defect": "D010",
        "likely_cause": "Efekt diesla - BRAK ODPOWIETRZENIA",
        "first_action": "Wyczyść/dodaj kanały odpowietrzające",
        "confidence": 0.95,
        "critical": True
    },
    {
        "symptom": "Niepełny detal (short shot)",
        "likely_defect": "D013",
        "likely_cause": "Niedostateczne ciśnienie/napełnienie",
        "first_action": "↑ Ciśnienie wtrysku, sprawdź dozowanie",
        "confidence": 0.88
    },
    {
        "symptom": "Cienka błonka na linii podziału",
        "likely_defect": "D014",
        "likely_cause": "Flash - za wysokie ciśnienie lub uszkodzona forma",
        "first_action": "↑ Siła zwarcia, SPRAWDŹ FORMĘ natychmiast!",
        "confidence": 0.92,
        "urgent": True
    },
    {
        "symptom": "Wężyk/fałdy na powierzchni przy wlewie",
        "likely_defect": "D009",
        "likely_cause": "Jetting - za szybki wtrysk przez mały wlew",
        "first_action": "Profil WOLNO-SZYBKO, ↓ prędkość początkowa",
        "confidence": 0.88
    },
    {
        "symptom": "Koncentryczne pierścienie przy wlewie",
        "likely_defect": "D011",
        "likely_cause": "Record grooves - przedwczesne zamrożenie frontu",
        "first_action": "↑ Prędkość wtrysku, ↑ temp. stopu",
        "confidence": 0.85
    },
    {
        "symptom": "Białe plamy/pęknięcia przy rozformowaniu",
        "likely_defect": "D012",
        "likely_cause": "Stress whitening - rozformowanie pod ciśnieniem",
        "first_action": "↑ Czas chłodzenia (rozformowanie BEZ ciśnienia resztkowego)",
        "confidence": 0.87
    },
    {
        "symptom": "Matowe/błyszczące strefy na jednym detalu",
        "likely_defect": "D007",
        "likely_cause": "Gloss differences - niejednorodne chłodzenie",
        "first_action": "Wyrównaj temp. formy (różnica inlet/outlet max 5°C)",
        "confidence": 0.80
    },
    {
        "symptom": "Łuszczenie powierzchni 'jak farba'",
        "likely_defect": "D017",
        "likely_cause": "Flaking - kontaminacja lub niekompatybilny masterbatch",
        "first_action": "Sprawdź czystość materiału i kompatybilność dodatków",
        "confidence": 0.85
    },
    {
        "symptom": "Szorstka powierzchnia przy wlewie (materiał GF)",
        "likely_defect": "D006",
        "likely_cause": "Glass fibre streaks - włókna na powierzchni",
        "first_action": "↑ Temp. formy ZNACZĄCO (80-100°C dla PA-GF)",
        "confidence": 0.90
    }
]


# =============================================================================
# MATERIAL-SPECIFIC CRITICAL RULES
# =============================================================================

MATERIAL_CRITICAL_RULES = {
    "hygroscopic": {
        "applies_to": ["PA6", "PA66", "PA66_GF", "PC", "PC_ABS", "PBT", "PET", "PMMA", "ABS", "SAN"],
        "rule": "90% SREBRNYCH SMUG = WILGOĆ! Sprawdź suszenie NAJPIERW!",
        "test": "Wtrysk w powietrze: pęcherzyki/para = wilgoć, brązowe = degradacja",
        "severity": "critical"
    },
    "glass_filled": {
        "applies_to": ["PA66_GF30", "PA6_GF30", "PBT_GF30", "PP_GF30", "PPA_GF"],
        "rule": "Weld line = 40-60% wytrzymałości! Włókna NIE przechodzą przez linię!",
        "tip": "Temp. formy ma NAJWIĘKSZY wpływ na smugi włókna",
        "severity": "high"
    },
    "low_viscosity": {
        "applies_to": ["PA", "POM"],
        "rule": "Głębokość odpowietrzenia: 0.01-0.02mm (płytsze niż standard!)",
        "tip": "Za głębokie = wypływki",
        "severity": "medium"
    },
    "stress_sensitive": {
        "applies_to": ["PC", "PMMA", "PS"],
        "rule": "Wrażliwe na ESC (Environmental Stress Cracking)",
        "tip": "Unikaj kontaktu z rozpuszczalnikami, rozważ wygrzewanie (annealing)",
        "severity": "high"
    }
}


# =============================================================================
# PROCESS PARAMETER PRIORITY (co zmieniać najpierw)
# =============================================================================

PARAMETER_CHANGE_PRIORITY = {
    "fast_effect": {
        "description": "Parametry o natychmiastowym efekcie (1-5 cykli)",
        "parameters": [
            "Ciśnienie docisku",
            "Czas docisku", 
            "Prędkość wtrysku",
            "Punkt przełączenia"
        ]
    },
    "medium_effect": {
        "description": "Parametry wymagające stabilizacji (10-20 cykli)",
        "parameters": [
            "Temperatura formy",
            "Temperatura cylindra",
            "Przeciwciśnienie"
        ]
    },
    "slow_effect": {
        "description": "Parametry wymagające dłuższej stabilizacji (30+ cykli)",
        "parameters": [
            "Czas chłodzenia (pełna stabilizacja termiczna)",
            "Obroty ślimaka (homogenizacja)"
        ]
    }
}


# =============================================================================
# API FUNCTIONS
# =============================================================================

def get_cause_hierarchy() -> Dict:
    """Pobierz hierarchię przyczyn wad"""
    return {
        level.value: data 
        for level, data in CAUSE_HIERARCHY.items()
    }


def get_diagnostic_algorithm() -> Dict:
    """Pobierz algorytm diagnostyczny"""
    return DIAGNOSTIC_ALGORITHM


def get_case_studies(defect_id: Optional[str] = None) -> List[Dict]:
    """Pobierz case studies, opcjonalnie filtrowane po defekcie"""
    studies = []
    for cs in CASE_STUDIES:
        if defect_id is None or defect_id in cs.related_defects:
            studies.append({
                "id": cs.id,
                "title": cs.title,
                "problem": cs.problem,
                "material": cs.material,
                "root_cause": cs.root_cause,
                "solution": cs.solution,
                "lesson_learned": cs.lesson_learned,
                "related_defects": cs.related_defects
            })
    return studies


def quick_diagnose(symptom_keywords: List[str]) -> List[Dict]:
    """Szybka diagnoza na podstawie słów kluczowych objawów"""
    results = []
    symptom_text = " ".join(symptom_keywords).lower()
    
    for entry in QUICK_DIAGNOSIS_MATRIX:
        symptom_lower = entry["symptom"].lower()
        # Proste dopasowanie - ile słów kluczowych pasuje
        matches = sum(1 for kw in symptom_keywords if kw.lower() in symptom_lower)
        if matches > 0:
            results.append({
                **entry,
                "match_score": matches / len(symptom_keywords)
            })
    
    # Sortuj po score malejąco
    results.sort(key=lambda x: x["match_score"], reverse=True)
    return results[:5]  # Top 5


def get_material_rules(material: str) -> List[Dict]:
    """Pobierz krytyczne reguły dla materiału"""
    rules = []
    material_upper = material.upper().replace("-", "_")
    
    for rule_type, rule_data in MATERIAL_CRITICAL_RULES.items():
        for mat in rule_data["applies_to"]:
            if mat in material_upper or material_upper in mat:
                rules.append({
                    "type": rule_type,
                    "rule": rule_data["rule"],
                    "tip": rule_data.get("tip"),
                    "severity": rule_data["severity"]
                })
                break
    
    return rules


def get_statistics() -> Dict:
    """Statystyki modułu metodyki"""
    return {
        "case_studies_count": len(CASE_STUDIES),
        "quick_diagnosis_entries": len(QUICK_DIAGNOSIS_MATRIX),
        "material_rules_count": len(MATERIAL_CRITICAL_RULES),
        "cause_levels": len(CAUSE_HIERARCHY),
        "diagnostic_steps": len(DIAGNOSTIC_ALGORITHM["steps"])
    }
