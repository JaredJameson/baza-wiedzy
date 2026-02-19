"""
Defects Troubleshooting Module v2.0.

Complete injection molding defects database with:
- 21 defects cataloged (D001-D021)
- 22 decision trees (FC01-FC22)
- Material-specific diagnostic rules
- Quick diagnosis matrix
- Symptom-to-defect mapping

Source: Arburg Troubleshooting Guide + PLASTWISE Knowledge Base
"""

from typing import Dict, Any, List, Optional, Tuple
from enum import Enum


# =============================================================================
# ENUMERATIONS
# =============================================================================

class DefectCategory(str, Enum):
    SURFACE = "surface_defects"
    STREAKS = "streaks"
    FLOW = "flow_defects"
    FILLING = "filling_defects"
    VENTING = "venting_defects"
    DEMOULDING = "demoulding_defects"
    STRESS = "stress_defects"
    CONTAMINATION = "contamination"


class DefectSeverity(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class CauseCategory(str, Enum):
    MATERIAL = "material"
    MACHINE = "machine"
    MOULD = "mould"
    PROCESS = "process"
    DESIGN = "design"


# =============================================================================
# DRYING PARAMETERS FOR HYGROSCOPIC MATERIALS
# =============================================================================

DRYING_PARAMETERS: Dict[str, Dict[str, Any]] = {
    "PA6": {"temp_c": 80, "time_h": 4, "max_moisture_pct": 0.10},
    "PA66": {"temp_c": 80, "time_h": 4, "max_moisture_pct": 0.10},
    "PA66_GF30": {"temp_c": 80, "time_h": 4, "max_moisture_pct": 0.15},
    "PC": {"temp_c": 120, "time_h": 4, "max_moisture_pct": 0.02},
    "PC_ABS": {"temp_c": 110, "time_h": 4, "max_moisture_pct": 0.03},
    "PBT": {"temp_c": 120, "time_h": 4, "max_moisture_pct": 0.04},
    "PET": {"temp_c": 140, "time_h": 4, "max_moisture_pct": 0.02},
    "PMMA": {"temp_c": 80, "time_h": 4, "max_moisture_pct": 0.05},
    "ABS": {"temp_c": 80, "time_h": 3, "max_moisture_pct": 0.10},
    "SAN": {"temp_c": 80, "time_h": 3, "max_moisture_pct": 0.10},
}

HYGROSCOPIC_MATERIALS = list(DRYING_PARAMETERS.keys())

VENTING_DEPTH_MM: Dict[str, Tuple[float, float]] = {
    "PE": (0.02, 0.03), "PP": (0.02, 0.03), "PS": (0.02, 0.03),
    "ABS": (0.02, 0.03), "PA": (0.01, 0.02), "PC": (0.02, 0.03),
    "POM": (0.01, 0.02), "TPE": (0.01, 0.02),
}

CLAMPING_FORCE_T_CM2: Dict[str, Tuple[float, float]] = {
    "PP": (0.3, 0.5), "PE": (0.3, 0.5), "PS": (0.4, 0.6),
    "ABS": (0.4, 0.6), "PA": (0.5, 0.7), "PC": (0.5, 0.7), "POM": (0.5, 0.7),
}


# =============================================================================
# DEFECTS DATABASE (21 defects)
# =============================================================================

DEFECTS_DATABASE: Dict[str, Dict[str, Any]] = {
    "D001": {
        "id": "D001", "name_en": "Sink Marks", "name_pl": "Zapadnięcia",
        "category": DefectCategory.SURFACE, "severity": DefectSeverity.HIGH,
        "flow_chart_id": "FC01",
        "physical_cause": "Skurcz termiczny nie skompensowany przez ciśnienie docisku",
        "symptoms": ["Wgłębienia przy grubych sekcjach", "Przy żebrach/bossach", "Na stronie przeciwnej do akumulacji"],
        "first_check": "Poduszka stopu 2-5mm, ciśnienie docisku",
        "solutions": [
            {"priority": 1, "action": "Zwiększ ciśnienie docisku", "area": "process", "effectiveness": 3},
            {"priority": 2, "action": "Wydłuż czas docisku", "area": "process", "effectiveness": 2},
            {"priority": 3, "action": "Stosunek żebro/ścianka max 2/3", "area": "design", "effectiveness": 3},
        ],
        "diagnostic_test": "Gate Seal Test: Waż detale przy różnych czasach docisku",
        "design_rule": "Stosunek żebro/ścianka max 2/3 (67%)",
        "high_risk_materials": ["PP", "PE", "PA66", "POM"],
        "keywords": ["zapadnięcia", "sink", "grube sekcje", "żebra", "ciśnienie docisku"]
    },
    
    "D002": {
        "id": "D002", "name_en": "Burnt Streaks", "name_pl": "Smugi przypalenia",
        "category": DefectCategory.STREAKS, "severity": DefectSeverity.HIGH,
        "flow_chart_id": "FC02",
        "physical_cause": "Degradacja termiczna stopu - srebrne=skrócenie łańcucha, brązowe=zmiana makromolekuł",
        "symptoms": ["Smugi periodyczne", "Za wąskimi przekrojami", "Przy ostrych krawędziach"],
        "first_check": "Temperatura stopu, czas przebywania, hot runner",
        "diagnostic_test": "Wtrysk w powietrze: smugi w strużce=plastyfikacja, czysta=forma",
        "solutions": [
            {"priority": 1, "action": "Obniż temp. stopu", "area": "process", "effectiveness": 3},
            {"priority": 2, "action": "Zmniejsz czas przebywania", "area": "process", "effectiveness": 3},
            {"priority": 3, "action": "Profil wolno-szybko", "area": "process", "effectiveness": 2},
        ],
        "high_risk_materials": ["PVC", "POM", "PA"],
        "keywords": ["przypalenie", "burnt", "degradacja", "temperatura", "czas przebywania"]
    },
    
    "D003": {
        "id": "D003", "name_en": "Moisture Streaks", "name_pl": "Smugi wilgoci",
        "category": DefectCategory.STREAKS, "severity": DefectSeverity.HIGH,
        "flow_chart_id": "FC03",
        "physical_cause": "Wilgoć w granulacie tworzy parę wodną",
        "critical_rule": "90% SREBRNYCH SMUG dla PA/PC/ABS = WILGOĆ! Sprawdź suszenie NAJPIERW!",
        "symptoms": ["Srebrne smugi od wlewu", "Pęcherzyki przy wtrysku w powietrze", "Struktury kraterowe"],
        "first_check": "SUSZENIE MATERIAŁU! (sprawdź wilgotność miernikiem)",
        "diagnostic_test": "Wtrysk w powietrze: pęcherzyki/para/trzaski=WILGOĆ",
        "solutions": [
            {"priority": 1, "action": "SPRAWDŹ SUSZENIE (90% przypadków!)", "area": "material", "effectiveness": 3, "critical": True},
            {"priority": 2, "action": "Usuń kondensację z formy", "area": "mould", "effectiveness": 3},
            {"priority": 3, "action": "Podawaj z suszarni w zamkniętym systemie", "area": "material", "effectiveness": 3},
        ],
        "drying_params": DRYING_PARAMETERS,
        "high_risk_materials": ["PA6", "PA66", "PC", "PET"],
        "keywords": ["wilgoć", "moisture", "suszenie", "srebrne smugi", "higroskopijny", "PA", "PC", "ABS"]
    },
    
    "D004": {
        "id": "D004", "name_en": "Colour Streaks", "name_pl": "Smugi koloru",
        "category": DefectCategory.STREAKS, "severity": DefectSeverity.MEDIUM,
        "flow_chart_id": "FC04",
        "physical_cause": "Aglomeracje pigmentów, niekompatybilny masterbatch",
        "symptoms": ["Smugi barwnika", "Nierównomierne zabarwienie"],
        "first_check": "Kompatybilność masterbatcha (MFI!), mieszanie",
        "solutions": [
            {"priority": 1, "action": "Sprawdź kompatybilność MFI masterbatcha", "area": "material", "effectiveness": 3},
            {"priority": 2, "action": "Zwiększ przeciwciśnienie", "area": "process", "effectiveness": 3},
        ],
        "mfi_rule": "MFI masterbatcha ≥ MFI tworzywa bazowego",
        "keywords": ["kolor", "colour", "pigment", "masterbatch", "MFI", "mieszanie"]
    },
    
    "D005": {
        "id": "D005", "name_en": "Air Streaks", "name_pl": "Smugi powietrza",
        "category": DefectCategory.STREAKS, "severity": DefectSeverity.MEDIUM,
        "flow_chart_id": "FC05",
        "physical_cause": "Powietrze zamknięte przy żebrach lub zassane przy dekompresji",
        "symptoms": ["Smugi od wlewu (dekompresja)", "Smugi przy żebrach (zamknięcie)", "Air hooks"],
        "first_check": "Dekompresja, odpowietrzenie przy żebrach",
        "solutions": [
            {"priority": 1, "action": "Zmniejsz/zlikwiduj dekompresję", "area": "process", "effectiveness": 3},
            {"priority": 2, "action": "Popraw odpowietrzenie przy żebrach", "area": "mould", "effectiveness": 3},
        ],
        "decompression_rule": "Max 2-3mm, wolna prędkość. Najlepiej dysza zamykana.",
        "keywords": ["powietrze", "air", "dekompresja", "żebra", "odpowietrzenie"]
    },
    
    "D006": {
        "id": "D006", "name_en": "Glass Fibre Streaks", "name_pl": "Smugi włókna szklanego",
        "category": DefectCategory.STREAKS, "severity": DefectSeverity.MEDIUM,
        "flow_chart_id": "FC06",
        "physical_cause": "Orientacja włókien + różnica skurczu (włókno:tworzywo = 1:200)",
        "key_insight": "TEMP. FORMY ma NAJWIĘKSZY wpływ! Całkowite usunięcie przy wlewie często NIEMOŻLIWE.",
        "symptoms": ["Szorstka, matowa powierzchnia", "Widoczne włókna", "Szczególnie przy wlewie"],
        "first_check": "Temperatura formy (wyższa = lepsze otulenie)",
        "solutions": [
            {"priority": 1, "action": "ZWIĘKSZ temp. formy znacząco", "area": "process", "effectiveness": 3},
            {"priority": 2, "action": "Przenieś wlew w niewidoczne miejsce", "area": "mould", "effectiveness": 3},
        ],
        "typical_mold_temps": {"PA66_GF": "80-100°C", "PBT_GF": "80-100°C", "PP_GF": "60-80°C"},
        "high_risk_materials": ["PA66_GF30", "PA6_GF30", "PBT_GF30"],
        "keywords": ["włókno szklane", "glass fibre", "GF", "szorstka", "orientacja", "temperatura formy"]
    },
    
    "D007": {
        "id": "D007", "name_en": "Gloss Differences", "name_pl": "Różnice połysku",
        "category": DefectCategory.SURFACE, "severity": DefectSeverity.MEDIUM,
        "flow_chart_id": "FC07",
        "physical_cause": "Różne warunki kontaktu stopu ze ścianką",
        "symptoms": ["Strefy matowe/błyszczące", "Przy liniach łączenia", "Przy zmianach grubości"],
        "first_check": "Temperatura formy, jednorodność chłodzenia",
        "solutions": [
            {"priority": 1, "action": "Wyrównaj chłodzenie formy", "area": "mould", "effectiveness": 3},
            {"priority": 2, "action": "Zwiększ temp. formy", "area": "process", "effectiveness": 3},
        ],
        "cooling_rule": "Różnica inlet/outlet MAX 5°C",
        "keywords": ["połysk", "gloss", "matowe", "błyszczące", "chłodzenie"]
    },
    
    "D008": {
        "id": "D008", "name_en": "Weld Lines", "name_pl": "Linie łączenia",
        "category": DefectCategory.FLOW, "severity": DefectSeverity.HIGH,
        "flow_chart_id": "FC09",
        "physical_cause": "Łączenie frontów przepływu przy niedostatecznej temp/ciśnieniu",
        "key_insight": "TYLKO wysoka temp. formy daje ZNACZĄCY efekt! +1°C = ~+2% cyklu",
        "symptoms": ["Widoczna linia", "Karb (notch)", "Zmiana koloru (metalic)", "Niższa wytrzymałość"],
        "first_check": "TEMPERATURA FORMY (największy wpływ!)",
        "solutions": [
            {"priority": 1, "action": "ZWIĘKSZ temp. formy", "area": "process", "effectiveness": 3, "note": "+1°C=~+2% cyklu"},
            {"priority": 2, "action": "Przenieś wlew", "area": "mould", "effectiveness": 3},
        ],
        "weld_strength": {"PP": "70-90%", "ABS": "60-80%", "PA66_GF30": "40-60% (włókna nie przechodzą!)"},
        "warning_gf": "Dla GF: tylko 40-60% wytrzymałości! Włókna NIE przechodzą przez linię.",
        "high_risk_materials": ["PA66_GF30", "PC", "metallic_pigments"],
        "keywords": ["weld line", "linia łączenia", "temperatura formy", "wytrzymałość"]
    },
    
    "D009": {
        "id": "D009", "name_en": "Jetting", "name_pl": "Jetting",
        "category": DefectCategory.FLOW, "severity": DefectSeverity.MEDIUM,
        "flow_chart_id": "FC10",
        "physical_cause": "Stop nie rozwija frontalnego przepływu - strumień 'wystrzeliwuje'",
        "symptoms": ["Wężyk/sznurek na powierzchni", "Fałdy, zagięcia", "Różnice koloru/połysku"],
        "first_check": "Prędkość wtrysku przez wlew, konstrukcja wlewu",
        "solutions": [
            {"priority": 1, "action": "Profil WOLNO-SZYBKO", "area": "process", "effectiveness": 3},
            {"priority": 2, "action": "Zmień wlew na ukośny/wachlarzowy", "area": "mould", "effectiveness": 3},
        ],
        "gate_types_cause": ["punktowy do przestrzeni"],
        "gate_types_prevent": ["ukośny do ścianki", "wachlarzowy", "filmowy"],
        "keywords": ["jetting", "wężyk", "strumień", "profil wolno-szybko", "wlew"]
    },
    
    "D010": {
        "id": "D010", "name_en": "Diesel Effect", "name_pl": "Efekt diesla / Przypalenia",
        "category": DefectCategory.VENTING, "severity": DefectSeverity.CRITICAL,
        "flow_chart_id": "FC11",
        "physical_cause": "Powietrze sprężane adiabatycznie do >400°C przypala tworzywo",
        "critical_info": "CZYSTY PROBLEM ODPOWIETRZENIA! Może USZKODZIĆ formę!",
        "symptoms": ["Przypalenia na końcach przepływu", "Przy ślepych kieszeniach", "Korozja formy"],
        "first_check": "ODPOWIETRZENIE! Kanały, siła zwarcia",
        "solutions": [
            {"priority": 1, "action": "Wyczyść kanały odpowietrzające", "area": "mould", "effectiveness": 3},
            {"priority": 2, "action": "Obniż siłę zwarcia (do SF 1.2)", "area": "machine", "effectiveness": 3},
            {"priority": 3, "action": "Obniż prędkość wtrysku", "area": "process", "effectiveness": 3},
            {"priority": 4, "action": "Dodaj/pogłęb kanały odpowietrzające", "area": "mould", "effectiveness": 3},
        ],
        "venting_depths": VENTING_DEPTH_MM,
        "warning": "Za głębokie kanały = wypływki!",
        "keywords": ["diesel", "przypalenie", "odpowietrzenie", "venting", "siła zwarcia"]
    },
    
    "D011": {
        "id": "D011", "name_en": "Record Grooves", "name_pl": "Efekt płyty gramofonowej",
        "category": DefectCategory.SURFACE, "severity": DefectSeverity.MEDIUM,
        "flow_chart_id": "FC12",
        "physical_cause": "Zamrożony front przepływu utrudnia kontakt ze ścianką",
        "symptoms": ["Koncentryczne pierścienie", "Równoległe znaczenia", "Powierzchnia falista"],
        "first_check": "Prędkość wtrysku, temperatura stopu",
        "solutions": [
            {"priority": 1, "action": "Zwiększ prędkość wtrysku", "area": "process", "effectiveness": 3},
            {"priority": 2, "action": "Zwiększ temp. stopu", "area": "process", "effectiveness": 3},
        ],
        "vs_jetting": "Record grooves=pierścienie (zamrożenie). Jetting=wężyk (strumień swobodny).",
        "keywords": ["record grooves", "płyta gramofonowa", "pierścienie", "prędkość wtrysku"]
    },
    
    "D012": {
        "id": "D012", "name_en": "Stress Whitening", "name_pl": "Bielenie naprężeniowe",
        "category": DefectCategory.STRESS, "severity": DefectSeverity.HIGH,
        "flow_chart_id": "FC13",
        "physical_cause": "Przekroczona max deformacja przy rozformowaniu z ciśnieniem resztkowym",
        "warning_esc": "ESC: substancje (ługi, oleje) mogą powodować pęknięcia nawet po czasie!",
        "symptoms": ["Białe plamy", "Pęknięcia przy krawędziach", "Pęknięcia przy zawiasach"],
        "first_check": "Rozformowanie BEZ ciśnienia resztkowego",
        "solutions": [
            {"priority": 1, "action": "Rozformowanie BEZ ciśnienia resztkowego", "area": "process", "effectiveness": 3},
            {"priority": 2, "action": "Zginanie zawiasów w ciepłym stanie", "area": "process", "effectiveness": 3},
            {"priority": 3, "action": "Zaokrąglij krawędzie (min R=0.5mm)", "area": "design", "effectiveness": 3},
        ],
        "living_hinge_materials": {"recommended": ["PP", "PE"], "not_suitable": ["PC", "PMMA", "ABS"]},
        "high_risk_materials": ["PC", "PMMA", "PS", "ABS"],
        "keywords": ["stress", "naprężenia", "bielenie", "pęknięcia", "zawias", "ESC"]
    },
    
    "D013": {
        "id": "D013", "name_en": "Short Shots", "name_pl": "Niedolewy",
        "category": DefectCategory.FILLING, "severity": DefectSeverity.CRITICAL,
        "flow_chart_id": "FC14",
        "physical_cause": "Niedostateczna objętość, ciśnienie lub przedwczesne zamrożenie",
        "note": "Niedolew z odpowietrzania NIE MUSI powodować diesla! Sprawdź OBA.",
        "symptoms": ["Niepełny detal", "Brakujące fragmenty", "Na końcu przepływu"],
        "first_check": "Dozowanie (poduszka 2-5mm), ciśnienie, odpowietrzenie",
        "solutions": [
            {"priority": 1, "action": "Zwiększ dozowanie", "area": "process", "effectiveness": 3},
            {"priority": 2, "action": "Zwiększ ciśnienie wtrysku", "area": "process", "effectiveness": 3},
            {"priority": 3, "action": "Sprawdź odpowietrzenie", "area": "mould", "effectiveness": 3},
        ],
        "keywords": ["short shot", "niedolew", "niepełny", "ciśnienie", "dozowanie"]
    },
    
    "D014": {
        "id": "D014", "name_en": "Flash", "name_pl": "Wypływki",
        "category": DefectCategory.FILLING, "severity": DefectSeverity.HIGH,
        "flow_chart_id": "FC15",
        "physical_cause": "Szczeliny przekroczone, siła zwarcia niedostateczna",
        "warning": "⚠️ Mogą uszkodzić formę w KILKA CYKLI! Reaguj NATYCHMIAST!",
        "symptoms": ["Błonka na linii podziału", "Przy wypychaczach", "Przy odpowietrzeniu"],
        "first_check": "Siła zwarcia, stan formy, ciśnienie",
        "solutions": [
            {"priority": 1, "action": "Zwiększ siłę zwarcia", "area": "machine", "effectiveness": 3},
            {"priority": 2, "action": "NAPRAW formę (jeśli uszkodzona)", "area": "mould", "effectiveness": 3, "critical": True},
            {"priority": 3, "action": "Profil wolno-szybko-wolno", "area": "process", "effectiveness": 2},
        ],
        "clamping_force": CLAMPING_FORCE_T_CM2,
        "clamping_formula": "F = Pole [cm²] × k [t/cm²] × SF (1.1-1.2)",
        "keywords": ["flash", "wypływki", "siła zwarcia", "linia podziału"]
    },
    
    "D015": {
        "id": "D015", "name_en": "Ejector Marks", "name_pl": "Ślady wypychaczy",
        "category": DefectCategory.DEMOULDING, "severity": DefectSeverity.MEDIUM,
        "flow_chart_id": "FC16",
        "physical_cause": "Różnice temperatury, złe pasowanie, za duża siła rozformowania",
        "symptoms": ["Wgłębienia/wypukłości", "Różnice połysku", "Odciski wypychacza"],
        "first_check": "Temperatura wypychaczy, pasowanie, siła rozformowania",
        "solutions": [
            {"priority": 1, "action": "Wyrównaj temperaturę wypychacza", "area": "mould", "effectiveness": 3},
            {"priority": 2, "action": "Popraw pasowanie (±0.01mm)", "area": "mould", "effectiveness": 3},
        ],
        "ejector_tolerance": "±0.01mm względem powierzchni formującej",
        "keywords": ["ejector", "wypychacz", "ślady", "pasowanie", "temperatura"]
    },
    
    "D016": {
        "id": "D016", "name_en": "Deformation", "name_pl": "Deformacje przy rozformowaniu",
        "category": DefectCategory.DEMOULDING, "severity": DefectSeverity.MEDIUM,
        "flow_chart_id": "FC17",
        "physical_cause": "Siły rozformowania za wysokie, niedostateczne kąty, podcięcia",
        "symptoms": ["Zarysowania", "Pęknięcia", "Rozciągnięte obszary"],
        "first_check": "Kąty pochylenia, podcięcia, siła rozformowania",
        "solutions": [
            {"priority": 1, "action": "Zwiększ kąty pochylenia", "area": "mould", "effectiveness": 3},
            {"priority": 2, "action": "Wypoleruj W KIERUNKU rozformowania", "area": "mould", "effectiveness": 3},
        ],
        "draft_angles": {"smooth": "0.5°/side", "light_texture": "1-2°", "deep_texture": "3-5°"},
        "sticky_materials": {"PA": "+0.5-1°", "POM": "+0.5-1°", "TPE": "+1-2°"},
        "keywords": ["deformacja", "rozformowanie", "kąty pochylenia", "draft", "podcięcia"]
    },
    
    "D017": {
        "id": "D017", "name_en": "Flaking", "name_pl": "Łuszczenie",
        "category": DefectCategory.SURFACE, "severity": DefectSeverity.MEDIUM,
        "flow_chart_id": "FC18",
        "physical_cause": "Niewystarczające wiązanie warstw - kontaminacja, niekompatybilny masterbatch",
        "symptoms": ["Odpadające warstwy", "Łuszczenie jak farba", "Rozwarstwianie"],
        "first_check": "Kontaminacja, kompatybilność masterbatcha, suszenie",
        "solutions": [
            {"priority": 1, "action": "Sprawdź czystość materiału", "area": "material", "effectiveness": 3},
            {"priority": 2, "action": "Sprawdź kompatybilność masterbatcha", "area": "material", "effectiveness": 3},
        ],
        "common_contaminations": {"PE_in_PP": "niekompatybilne", "PA_in_POM": "silne łuszczenie"},
        "keywords": ["łuszczenie", "flaking", "kontaminacja", "masterbatch", "warstwy"]
    },
    
    "D018": {
        "id": "D018", "name_en": "Cold Slugs", "name_pl": "Zimne zatory",
        "category": DefectCategory.FLOW, "severity": DefectSeverity.MEDIUM,
        "flow_chart_id": "FC19",
        "physical_cause": "Fragmenty zestalonego materiału z dyszy transportowane do formy",
        "symptoms": ["Smugi jak ogony komet", "Fragmenty rozrzucone", "Wady jak linie łączenia"],
        "first_check": "Temperatura dyszy, wycofanie jednostki",
        "solutions": [
            {"priority": 1, "action": "Zwiększ temperaturę dyszy", "area": "process", "effectiveness": 3},
            {"priority": 2, "action": "Dostosuj wycofanie jednostki", "area": "process", "effectiveness": 3},
            {"priority": 3, "action": "Dodaj cold slug well", "area": "mould", "effectiveness": 2},
        ],
        "cold_slug_well_size": "min 1.5× średnica kanału",
        "keywords": ["cold slug", "zimny zator", "dysza", "temperatura", "pułapka"]
    },
    
    "D019": {
        "id": "D019", "name_en": "Entrapped Air", "name_pl": "Pęcherze powietrza",
        "category": DefectCategory.VENTING, "severity": DefectSeverity.MEDIUM,
        "flow_chart_id": "FC20",
        "physical_cause": "Zamknięcie powietrza przez dekompresję lub długi skok dozowania",
        "note": "Pęcherz=gaz, Void=próżnia (przy grubych sekcjach → ciśnienie docisku)",
        "symptoms": ["Pęcherze na/w detalu", "Bąble pod powierzchnią", "Niższa wytrzymałość"],
        "first_check": "Dekompresja, skok dozowania 1-3×D",
        "solutions": [
            {"priority": 1, "action": "Zmniejsz/zwolnij dekompresję", "area": "process", "effectiveness": 3},
            {"priority": 2, "action": "Skok dozowania 1-3×D", "area": "process", "effectiveness": 3},
        ],
        "metering_stroke_rule": "Optymalnie 1D-3D. Za długi (>4D) = powietrze w kanale",
        "keywords": ["pęcherze", "blisters", "powietrze", "dekompresja", "skok dozowania", "voids"]
    },
    
    "D020": {
        "id": "D020", "name_en": "Dark Spots", "name_pl": "Ciemne plamy",
        "category": DefectCategory.CONTAMINATION, "severity": DefectSeverity.MEDIUM,
        "flow_chart_id": "FC21",
        "physical_cause": "Degradacja, zanieczyszczenia, zużycie ślimaka/cylindra",
        "symptoms": ["Czarne/ciemne plamy", "Fragmenty zdegradowane", "Metaliczne (od zużycia)"],
        "first_check": "Czystość granulatu, temp. stopu, hot runner",
        "solutions": [
            {"priority": 1, "action": "Sprawdź czystość granulatu", "area": "material", "effectiveness": 3},
            {"priority": 2, "action": "Wyczyść cylinder", "area": "machine", "effectiveness": 3},
        ],
        "keywords": ["ciemne plamy", "dark spots", "zanieczyszczenia", "degradacja", "zużycie"]
    },
    
    "D021": {
        "id": "D021", "name_en": "Dull Spots Near Sprue", "name_pl": "Matowe plamy przy wlewie",
        "category": DefectCategory.SURFACE, "severity": DefectSeverity.LOW,
        "flow_chart_id": "FC22",
        "physical_cause": "Silna orientacja przy wysokiej prędkości przez mały wlew",
        "symptoms": ["Matowe plamy przy wlewie", "Utrata połysku", "Mikropękanie"],
        "first_check": "Przekrój wlewu, prędkość wtrysku",
        "solutions": [
            {"priority": 1, "action": "Powiększ wlew", "area": "mould", "effectiveness": 3},
            {"priority": 2, "action": "Profil wolno-szybko", "area": "process", "effectiveness": 3},
        ],
        "keywords": ["matowe plamy", "dull spots", "wlew", "prędkość", "orientacja"]
    }
}


# =============================================================================
# SYMPTOM TO DEFECT MAPPING
# =============================================================================

SYMPTOM_TO_DEFECT: Dict[str, List[str]] = {
    "zapadnięcia": ["D001"], "sink": ["D001"], "żebra": ["D001", "D005", "D010"],
    "smugi srebrne": ["D003", "D002"], "srebrne": ["D003", "D002"], "przypalenie": ["D002", "D010"],
    "wilgoć": ["D003"], "moisture": ["D003"], "suszenie": ["D003"], "higroskopijny": ["D003"],
    "kolor": ["D004"], "pigment": ["D004"], "masterbatch": ["D004", "D017"],
    "powietrze": ["D005", "D019"], "dekompresja": ["D005", "D019"],
    "włókno": ["D006"], "GF": ["D006"], "szorstka": ["D006"],
    "połysk": ["D007", "D021"], "matowe": ["D007", "D021"],
    "linia łączenia": ["D008"], "weld line": ["D008"],
    "jetting": ["D009"], "wężyk": ["D009"],
    "diesel": ["D010"], "odpowietrzenie": ["D010", "D005"],
    "pierścienie": ["D011"], "record": ["D011"],
    "bielenie": ["D012"], "stress": ["D012"], "naprężenia": ["D012"], "zawias": ["D012"],
    "niedolew": ["D013"], "short shot": ["D013"], "niepełny": ["D013"],
    "wypływki": ["D014"], "flash": ["D014"], "siła zwarcia": ["D014"],
    "wypychacz": ["D015"], "ejector": ["D015"],
    "deformacja": ["D016"], "kąty pochylenia": ["D016"], "podcięcia": ["D016"],
    "łuszczenie": ["D017"], "flaking": ["D017"], "kontaminacja": ["D017", "D020"],
    "zimny zator": ["D018"], "cold slug": ["D018"], "dysza": ["D018"],
    "pęcherze": ["D019"], "blisters": ["D019"], "voids": ["D019", "D001"],
    "ciemne plamy": ["D020"], "dark spots": ["D020"],
}


# =============================================================================
# QUICK DIAGNOSIS
# =============================================================================

QUICK_DIAGNOSIS: List[Dict[str, Any]] = [
    {"symptom": "Wgłębienia przy żebrach/grubych sekcjach", "defect_id": "D001", "confidence": 0.95,
     "first_check": "Ciśnienie docisku, poduszka stopu", "quick_solution": "↑ Ciśnienie docisku"},
    {"symptom": "Srebrne smugi (PA/PC/ABS)", "defect_id": "D003", "confidence": 0.90,
     "first_check": "SUSZENIE! (90% przypadków)", "quick_solution": "Sprawdź wilgotność materiału"},
    {"symptom": "Linia gdzie łączą się strumienie", "defect_id": "D008", "confidence": 0.95,
     "first_check": "Temperatura formy", "quick_solution": "↑ Temp. formy (+1°C=~+2% cyklu)"},
    {"symptom": "Przypalenia na końcach przepływu", "defect_id": "D010", "confidence": 0.95,
     "first_check": "ODPOWIETRZENIE!", "quick_solution": "Sprawdź/pogłęb kanały, ↓ siła zwarcia"},
    {"symptom": "Niepełny detal", "defect_id": "D013", "confidence": 0.95,
     "first_check": "Dozowanie, ciśnienie, odpowietrzenie", "quick_solution": "↑ Dozowanie, ↑ ciśnienie"},
    {"symptom": "Błonka na linii podziału", "defect_id": "D014", "confidence": 0.95,
     "first_check": "Siła zwarcia, stan formy", "quick_solution": "↑ Siła zwarcia, SPRAWDŹ formę!", "urgent": True},
    {"symptom": "Wężyk/fałdy na powierzchni", "defect_id": "D009", "confidence": 0.90,
     "first_check": "Profil prędkości, wlew", "quick_solution": "Profil wolno-szybko"},
    {"symptom": "Białe plamy/pęknięcia", "defect_id": "D012", "confidence": 0.85,
     "first_check": "Rozformowanie bez ciśnienia", "quick_solution": "↑ Czas chłodzenia"},
]


# =============================================================================
# FUNCTIONS
# =============================================================================

def get_defect(defect_id: str) -> Optional[Dict[str, Any]]:
    """Get complete defect data by ID."""
    return DEFECTS_DATABASE.get(defect_id.upper())


def get_all_defects_summary() -> List[Dict[str, str]]:
    """Get summary list of all defects."""
    return [{"id": d["id"], "name_en": d["name_en"], "name_pl": d["name_pl"],
             "category": str(d["category"]), "severity": str(d["severity"]),
             "flow_chart": d.get("flow_chart_id", "")}
            for d in DEFECTS_DATABASE.values()]


def search_defects(
    query: Optional[str] = None,
    category: Optional[DefectCategory] = None,
    severity: Optional[DefectSeverity] = None,
    material: Optional[str] = None
) -> List[Dict[str, Any]]:
    """Search defects by keywords, category, severity, or material."""
    results = list(DEFECTS_DATABASE.values())
    
    if category:
        results = [d for d in results if d["category"] == category]
    if severity:
        results = [d for d in results if d["severity"] == severity]
    if material:
        mat_upper = material.upper()
        results = [d for d in results 
                   if mat_upper in str(d.get("high_risk_materials", [])).upper()
                   or mat_upper in str(d.get("keywords", [])).upper()]
    if query:
        q = query.lower()
        results = [d for d in results 
                   if q in " ".join([d.get("name_en",""), d.get("name_pl",""), 
                                     " ".join(d.get("keywords",[]))]).lower()]
    return results


def diagnose_from_symptom(symptom: str) -> List[Dict[str, Any]]:
    """Diagnose possible defects from symptom description."""
    symptom_lower = symptom.lower()
    possible = set()
    for kw, defect_ids in SYMPTOM_TO_DEFECT.items():
        if kw.lower() in symptom_lower:
            possible.update(defect_ids)
    return [DEFECTS_DATABASE[did] for did in possible if did in DEFECTS_DATABASE]


def diagnose_defect(defect_id: str, material: Optional[str] = None) -> Dict[str, Any]:
    """Get full diagnostic information for a defect."""
    defect = DEFECTS_DATABASE.get(defect_id.upper())
    if not defect:
        return {"error": f"Defect {defect_id} not found"}
    
    result = {
        "defect_id": defect["id"],
        "name_en": defect["name_en"],
        "name_pl": defect["name_pl"],
        "category": str(defect["category"]),
        "severity": str(defect["severity"]),
        "physical_cause": defect["physical_cause"],
        "symptoms": defect["symptoms"],
        "first_check": defect["first_check"],
        "solutions": defect.get("solutions", []),
        "diagnostic_test": defect.get("diagnostic_test"),
        "warnings": [],
    }
    
    for key in ["warning", "critical_rule", "key_insight", "note", "warning_gf", "warning_esc", "critical_info"]:
        if defect.get(key):
            result["warnings"].append(defect[key])
    
    if material and material.upper() in HYGROSCOPIC_MATERIALS and defect_id in ["D002", "D003"]:
        drying = DRYING_PARAMETERS.get(material.upper())
        if drying:
            result["material_specific"] = {
                "material": material.upper(),
                "drying": f"{drying['temp_c']}°C / {drying['time_h']}h / max {drying['max_moisture_pct']}%"
            }
    
    return result


def get_drying_requirements(material: str) -> Dict[str, Any]:
    """Get drying requirements for a material."""
    mat = material.upper()
    if mat in DRYING_PARAMETERS:
        p = DRYING_PARAMETERS[mat]
        return {"material": mat, "is_hygroscopic": True,
                "temperature_c": p["temp_c"], "time_hours": p["time_h"],
                "max_moisture_percent": p["max_moisture_pct"]}
    return {"material": mat, "is_hygroscopic": False}


def get_troubleshooting_statistics() -> Dict[str, Any]:
    """Get statistics about the troubleshooting database."""
    cats, sevs = {}, {}
    for d in DEFECTS_DATABASE.values():
        cats[str(d["category"])] = cats.get(str(d["category"]), 0) + 1
        sevs[str(d["severity"])] = sevs.get(str(d["severity"]), 0) + 1
    return {
        "total_defects": len(DEFECTS_DATABASE),
        "total_causes": sum(len(d.get("solutions", [])) for d in DEFECTS_DATABASE.values()),
        "by_category": cats,
        "by_severity": sevs,
        "total_flowcharts": 22,
        "hygroscopic_materials": len(HYGROSCOPIC_MATERIALS),
    }


def get_defects_for_material(material: str) -> List[Dict[str, Any]]:
    """Get defects that commonly affect a specific material."""
    mat = material.upper()
    return [d for d in DEFECTS_DATABASE.values()
            if mat in str(d.get("high_risk_materials", [])).upper()
            or mat in str(d.get("keywords", [])).upper()]
