"""
ARGUS v4.1 - Defect Decision Trees Integration Module
Integracja drzew decyzyjnych z systemem troubleshootingu.

Łączy 21 drzew decyzyjnych (FC01-FC22) z matrycą korelacji parametrów
i dostarcza ujednolicone API dla technologa.
"""

from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime

# Import drzew decyzyjnych z bazy wiedzy
from argus.data.reference.troubleshooting.decision_trees import (
    DecisionTree,
    TreeNode,
    NodeType,
    ActionArea,
    get_decision_tree,
    get_tree_by_flowchart,
    get_all_trees,
    list_all_defects,
    traverse_tree,
    get_priority_solutions,
    search_by_keyword,
    get_statistics,
    DECISION_TREES,
    FLOWCHART_TO_DEFECT,
    DRYING_PARAMETERS,
    VENTING_DEPTH_MM,
    CLAMPING_FORCE_T_CM2,
)


# =============================================================================
# ROZSZERZONA ENUMERACJA WAD (21 wad z FC01-FC22)
# =============================================================================

class ExtendedDefectType(str, Enum):
    """
    Kompletna lista 21 wad wtryskowych z bazy PLASTWISE.
    Mapowanie: defect_id (D001-D021) → enum value
    """
    # FC01
    SINK_MARKS = "sink_marks"  # D001 - Zapadnięcia
    # FC02
    BURNT_STREAKS = "burnt_streaks"  # D002 - Smugi przypalenia
    # FC03
    MOISTURE_STREAKS = "moisture_streaks"  # D003 - Smugi wilgoci
    # FC04
    COLOUR_STREAKS = "colour_streaks"  # D004 - Smugi koloru
    # FC05
    AIR_STREAKS = "air_streaks"  # D005 - Smugi powietrza
    # FC06
    GLASS_FIBRE_STREAKS = "glass_fibre_streaks"  # D006 - Smugi włókna
    # FC07/08
    GLOSS_DIFFERENCES = "gloss_differences"  # D007 - Różnice połysku
    # FC09
    WELD_LINES = "weld_lines"  # D008 - Linie łączenia
    # FC10
    JETTING = "jetting"  # D009 - Strumień swobodny
    # FC11
    DIESEL_EFFECT = "diesel_effect"  # D010 - Efekt diesla
    # FC12
    RECORD_GROOVES = "record_grooves"  # D011 - Efekt płyty gramofonowej
    # FC13
    STRESS_WHITENING = "stress_whitening"  # D012 - Bielenie naprężeniowe
    # FC14
    SHORT_SHOT = "short_shot"  # D013 - Niedolewy
    # FC15
    FLASH = "flash"  # D014 - Wypływki
    # FC16
    EJECTOR_MARKS = "ejector_marks"  # D015 - Ślady wypychaczy
    # FC17
    DEFORMATION = "deformation"  # D016 - Deformacje
    # FC18
    FLAKING = "flaking"  # D017 - Łuszczenie
    # FC19
    COLD_SLUGS = "cold_slugs"  # D018 - Zimne zatory
    # FC20
    ENTRAPPED_AIR = "entrapped_air"  # D019 - Pęcherze powietrza
    # FC21
    DARK_SPOTS = "dark_spots"  # D020 - Ciemne plamy
    # FC22
    DULL_SPOTS = "dull_spots"  # D021 - Matowe plamy
    
    # Aliases dla kompatybilności
    WARPAGE = "deformation"  # Alias
    BURN_MARKS = "burnt_streaks"  # Alias
    SILVER_STREAKS = "moisture_streaks"  # Alias (często mylone)
    VOIDS = "entrapped_air"  # Alias
    FLOW_MARKS = "record_grooves"  # Alias
    GLOSS_ISSUES = "gloss_differences"  # Alias


# Mapowanie enum → defect_id
DEFECT_TO_ID: Dict[ExtendedDefectType, str] = {
    ExtendedDefectType.SINK_MARKS: "D001",
    ExtendedDefectType.BURNT_STREAKS: "D002",
    ExtendedDefectType.MOISTURE_STREAKS: "D003",
    ExtendedDefectType.COLOUR_STREAKS: "D004",
    ExtendedDefectType.AIR_STREAKS: "D005",
    ExtendedDefectType.GLASS_FIBRE_STREAKS: "D006",
    ExtendedDefectType.GLOSS_DIFFERENCES: "D007",
    ExtendedDefectType.WELD_LINES: "D008",
    ExtendedDefectType.JETTING: "D009",
    ExtendedDefectType.DIESEL_EFFECT: "D010",
    ExtendedDefectType.RECORD_GROOVES: "D011",
    ExtendedDefectType.STRESS_WHITENING: "D012",
    ExtendedDefectType.SHORT_SHOT: "D013",
    ExtendedDefectType.FLASH: "D014",
    ExtendedDefectType.EJECTOR_MARKS: "D015",
    ExtendedDefectType.DEFORMATION: "D016",
    ExtendedDefectType.FLAKING: "D017",
    ExtendedDefectType.COLD_SLUGS: "D018",
    ExtendedDefectType.ENTRAPPED_AIR: "D019",
    ExtendedDefectType.DARK_SPOTS: "D020",
    ExtendedDefectType.DULL_SPOTS: "D021",
}

# Mapowanie defect_id → enum
ID_TO_DEFECT: Dict[str, ExtendedDefectType] = {v: k for k, v in DEFECT_TO_ID.items()}

# Mapowanie nazw polskich → enum
NAME_PL_TO_DEFECT: Dict[str, ExtendedDefectType] = {
    "zapadnięcia": ExtendedDefectType.SINK_MARKS,
    "zapadniecia": ExtendedDefectType.SINK_MARKS,
    "sink marks": ExtendedDefectType.SINK_MARKS,
    "smugi przypalenia": ExtendedDefectType.BURNT_STREAKS,
    "przypalenia": ExtendedDefectType.BURNT_STREAKS,
    "burnt streaks": ExtendedDefectType.BURNT_STREAKS,
    "smugi wilgoci": ExtendedDefectType.MOISTURE_STREAKS,
    "wilgoć": ExtendedDefectType.MOISTURE_STREAKS,
    "moisture": ExtendedDefectType.MOISTURE_STREAKS,
    "smugi koloru": ExtendedDefectType.COLOUR_STREAKS,
    "smugi powietrza": ExtendedDefectType.AIR_STREAKS,
    "smugi włókna": ExtendedDefectType.GLASS_FIBRE_STREAKS,
    "włókno szklane": ExtendedDefectType.GLASS_FIBRE_STREAKS,
    "różnice połysku": ExtendedDefectType.GLOSS_DIFFERENCES,
    "połysk": ExtendedDefectType.GLOSS_DIFFERENCES,
    "linie łączenia": ExtendedDefectType.WELD_LINES,
    "linie spawania": ExtendedDefectType.WELD_LINES,
    "weld lines": ExtendedDefectType.WELD_LINES,
    "jetting": ExtendedDefectType.JETTING,
    "strumień swobodny": ExtendedDefectType.JETTING,
    "efekt diesla": ExtendedDefectType.DIESEL_EFFECT,
    "diesel": ExtendedDefectType.DIESEL_EFFECT,
    "płyta gramofonowa": ExtendedDefectType.RECORD_GROOVES,
    "record grooves": ExtendedDefectType.RECORD_GROOVES,
    "bielenie": ExtendedDefectType.STRESS_WHITENING,
    "stress whitening": ExtendedDefectType.STRESS_WHITENING,
    "niedolew": ExtendedDefectType.SHORT_SHOT,
    "niedolewy": ExtendedDefectType.SHORT_SHOT,
    "short shot": ExtendedDefectType.SHORT_SHOT,
    "wypływka": ExtendedDefectType.FLASH,
    "wypływki": ExtendedDefectType.FLASH,
    "flash": ExtendedDefectType.FLASH,
    "ślady wypychaczy": ExtendedDefectType.EJECTOR_MARKS,
    "wypychacze": ExtendedDefectType.EJECTOR_MARKS,
    "deformacja": ExtendedDefectType.DEFORMATION,
    "deformacje": ExtendedDefectType.DEFORMATION,
    "odkształcenie": ExtendedDefectType.DEFORMATION,
    "warpage": ExtendedDefectType.DEFORMATION,
    "łuszczenie": ExtendedDefectType.FLAKING,
    "delaminacja": ExtendedDefectType.FLAKING,
    "flaking": ExtendedDefectType.FLAKING,
    "zimne zatory": ExtendedDefectType.COLD_SLUGS,
    "zimny korek": ExtendedDefectType.COLD_SLUGS,
    "cold slug": ExtendedDefectType.COLD_SLUGS,
    "pęcherze": ExtendedDefectType.ENTRAPPED_AIR,
    "pęcherze powietrza": ExtendedDefectType.ENTRAPPED_AIR,
    "voids": ExtendedDefectType.ENTRAPPED_AIR,
    "ciemne plamy": ExtendedDefectType.DARK_SPOTS,
    "dark spots": ExtendedDefectType.DARK_SPOTS,
    "matowe plamy": ExtendedDefectType.DULL_SPOTS,
    "dull spots": ExtendedDefectType.DULL_SPOTS,
    # Dodatkowe alternatywne nazwy
    "strumienie": ExtendedDefectType.JETTING,
    "linie spawów": ExtendedDefectType.WELD_LINES,
    "czarne punkciki": ExtendedDefectType.DARK_SPOTS,
    "matowienie przy wlewkiem": ExtendedDefectType.DULL_SPOTS,
    # Mapowanie podobnych defektów do istniejących typów
    "kruchość": ExtendedDefectType.FLAKING,  # Łuszczenie/delaminacja objawem kruchości
    "kruczość": ExtendedDefectType.FLAKING,
    "przebarwienia": ExtendedDefectType.COLOUR_STREAKS,  # Smugi koloru
    "wady powierzchni": ExtendedDefectType.GLOSS_DIFFERENCES,  # Różnice połysku
    "odchyłki wymiarowe": ExtendedDefectType.DEFORMATION,  # Deformacje → odchyłki
    "odchylki wymiarowe": ExtendedDefectType.DEFORMATION,
    "srebrne smugi": ExtendedDefectType.AIR_STREAKS,  # Srebrne smugi = smugi powietrza
    "ślady płynięcia": ExtendedDefectType.GLOSS_DIFFERENCES,  # Różnice powierzchni
    "rozwarstwianie": ExtendedDefectType.FLAKING,  # Łuszczenie/delaminacja
    "pęknięcia": ExtendedDefectType.STRESS_WHITENING,  # Pęknięcia naprężeniowe
    "peknięcia": ExtendedDefectType.STRESS_WHITENING,
    "przywieranie": ExtendedDefectType.EJECTOR_MARKS,  # Problemy z wypychaniem
}


# =============================================================================
# KATEGORIE WAD
# =============================================================================

class DefectCategory(str, Enum):
    """Kategorie wad."""
    SURFACE_DEFECTS = "surface_defects"  # Wady powierzchniowe
    DIMENSIONAL_DEFECTS = "dimensional_defects"  # Wady wymiarowe
    STRUCTURAL_DEFECTS = "structural_defects"  # Wady strukturalne
    AESTHETIC_DEFECTS = "aesthetic_defects"  # Wady estetyczne
    CONTAMINATION = "contamination"  # Zanieczyszczenia
    DEGRADATION = "degradation"  # Degradacja


DEFECT_CATEGORIES: Dict[ExtendedDefectType, DefectCategory] = {
    ExtendedDefectType.SINK_MARKS: DefectCategory.SURFACE_DEFECTS,
    ExtendedDefectType.BURNT_STREAKS: DefectCategory.DEGRADATION,
    ExtendedDefectType.MOISTURE_STREAKS: DefectCategory.SURFACE_DEFECTS,
    ExtendedDefectType.COLOUR_STREAKS: DefectCategory.AESTHETIC_DEFECTS,
    ExtendedDefectType.AIR_STREAKS: DefectCategory.SURFACE_DEFECTS,
    ExtendedDefectType.GLASS_FIBRE_STREAKS: DefectCategory.AESTHETIC_DEFECTS,
    ExtendedDefectType.GLOSS_DIFFERENCES: DefectCategory.AESTHETIC_DEFECTS,
    ExtendedDefectType.WELD_LINES: DefectCategory.STRUCTURAL_DEFECTS,
    ExtendedDefectType.JETTING: DefectCategory.SURFACE_DEFECTS,
    ExtendedDefectType.DIESEL_EFFECT: DefectCategory.DEGRADATION,
    ExtendedDefectType.RECORD_GROOVES: DefectCategory.SURFACE_DEFECTS,
    ExtendedDefectType.STRESS_WHITENING: DefectCategory.STRUCTURAL_DEFECTS,
    ExtendedDefectType.SHORT_SHOT: DefectCategory.DIMENSIONAL_DEFECTS,
    ExtendedDefectType.FLASH: DefectCategory.DIMENSIONAL_DEFECTS,
    ExtendedDefectType.EJECTOR_MARKS: DefectCategory.SURFACE_DEFECTS,
    ExtendedDefectType.DEFORMATION: DefectCategory.DIMENSIONAL_DEFECTS,
    ExtendedDefectType.FLAKING: DefectCategory.STRUCTURAL_DEFECTS,
    ExtendedDefectType.COLD_SLUGS: DefectCategory.CONTAMINATION,
    ExtendedDefectType.ENTRAPPED_AIR: DefectCategory.STRUCTURAL_DEFECTS,
    ExtendedDefectType.DARK_SPOTS: DefectCategory.DEGRADATION,
    ExtendedDefectType.DULL_SPOTS: DefectCategory.AESTHETIC_DEFECTS,
}


# =============================================================================
# DATACLASSES DLA ODPOWIEDZI
# =============================================================================

@dataclass
class DefectInfo:
    """Podstawowe informacje o wadzie."""
    defect_id: str
    defect_type: ExtendedDefectType
    flowchart_id: str
    name_en: str
    name_pl: str
    severity: str
    category: DefectCategory
    physical_cause: str
    symptoms: List[str]
    keywords: List[str]


@dataclass
class DiagnosticQuestion:
    """Pytanie diagnostyczne."""
    question_id: str
    text_pl: str
    text_en: str
    note: Optional[str] = None


@dataclass
class DiagnosticAction:
    """Akcja naprawcza."""
    action_id: str
    text_pl: str
    text_en: str
    area: str
    effectiveness: int  # 1-3
    actions: List[str] = field(default_factory=list)
    warning: Optional[str] = None


@dataclass
class DiagnosticStep:
    """Krok diagnostyczny (pytanie lub akcja)."""
    step_type: str  # "question" | "action" | "end"
    question: Optional[DiagnosticQuestion] = None
    action: Optional[DiagnosticAction] = None
    end_message: Optional[str] = None
    next_yes: Optional[str] = None
    next_no: Optional[str] = None
    next: Optional[str] = None


@dataclass
class DiagnosticSession:
    """Sesja diagnostyczna."""
    session_id: str
    defect_type: ExtendedDefectType
    defect_info: DefectInfo
    current_step_id: str
    history: List[Tuple[str, Optional[bool]]]  # (step_id, answer)
    started_at: datetime
    completed: bool = False
    final_actions: List[DiagnosticAction] = field(default_factory=list)


@dataclass
class PrioritySolution:
    """Priorytetowe rozwiązanie."""
    priority: int
    action: str
    area: str
    effectiveness: int
    side_effects: str


# =============================================================================
# GŁÓWNE FUNKCJE API
# =============================================================================

def get_defect_info(defect: ExtendedDefectType) -> Optional[DefectInfo]:
    """
    Pobierz pełne informacje o wadzie.
    
    Args:
        defect: Typ wady
    
    Returns:
        DefectInfo lub None
    """
    defect_id = DEFECT_TO_ID.get(defect)
    if not defect_id:
        return None
    
    tree = get_decision_tree(defect_id)
    if not tree:
        return None
    
    return DefectInfo(
        defect_id=defect_id,
        defect_type=defect,
        flowchart_id=tree.flowchart_id,
        name_en=tree.name_en,
        name_pl=tree.name_pl,
        severity=tree.severity,
        category=DEFECT_CATEGORIES.get(defect, DefectCategory.SURFACE_DEFECTS),
        physical_cause=tree.physical_cause,
        symptoms=tree.symptoms,
        keywords=tree.keywords or [],
    )


def get_all_defects_info() -> List[DefectInfo]:
    """Pobierz informacje o wszystkich wadach."""
    result = []
    for defect in ExtendedDefectType:
        # Pomiń aliasy
        if defect.value in ["deformation", "burnt_streaks", "moisture_streaks", 
                            "entrapped_air", "record_grooves", "gloss_differences"]:
            if defect not in [ExtendedDefectType.DEFORMATION, ExtendedDefectType.BURNT_STREAKS,
                            ExtendedDefectType.MOISTURE_STREAKS, ExtendedDefectType.ENTRAPPED_AIR,
                            ExtendedDefectType.RECORD_GROOVES, ExtendedDefectType.GLOSS_DIFFERENCES]:
                continue
        
        info = get_defect_info(defect)
        if info:
            result.append(info)
    return result


def get_diagnostic_step(defect: ExtendedDefectType, step_id: str) -> Optional[DiagnosticStep]:
    """
    Pobierz konkretny krok diagnostyczny.
    
    Args:
        defect: Typ wady
        step_id: ID kroku (np. "Q1", "A1")
    
    Returns:
        DiagnosticStep lub None
    """
    defect_id = DEFECT_TO_ID.get(defect)
    if not defect_id:
        return None
    
    tree = get_decision_tree(defect_id)
    if not tree or step_id not in tree.nodes:
        return None
    
    node = tree.nodes[step_id]
    
    if node.type == NodeType.QUESTION:
        return DiagnosticStep(
            step_type="question",
            question=DiagnosticQuestion(
                question_id=node.id,
                text_pl=node.text_pl,
                text_en=node.text_en,
                note=node.note,
            ),
            next_yes=node.yes_node,
            next_no=node.no_node,
        )
    elif node.type == NodeType.ACTION:
        return DiagnosticStep(
            step_type="action",
            action=DiagnosticAction(
                action_id=node.id,
                text_pl=node.text_pl,
                text_en=node.text_en,
                area=node.area.value if node.area else "process",
                effectiveness=node.effectiveness or 2,
                actions=node.actions or [],
                warning=node.warning,
            ),
            next=node.next_node,
        )
    elif node.type == NodeType.END:
        return DiagnosticStep(
            step_type="end",
            end_message=node.text_pl,
        )
    
    return None


def start_diagnostic_session(defect: ExtendedDefectType) -> Optional[DiagnosticSession]:
    """
    Rozpocznij sesję diagnostyczną dla wady.
    
    Args:
        defect: Typ wady
    
    Returns:
        DiagnosticSession lub None
    """
    info = get_defect_info(defect)
    if not info:
        return None
    
    defect_id = DEFECT_TO_ID[defect]
    tree = get_decision_tree(defect_id)
    
    return DiagnosticSession(
        session_id=f"DIAG-{defect_id}-{datetime.now().strftime('%Y%m%d%H%M%S')}",
        defect_type=defect,
        defect_info=info,
        current_step_id=tree.start_node,
        history=[],
        started_at=datetime.now(),
    )


def advance_diagnostic(
    session: DiagnosticSession, 
    answer: Optional[bool] = None
) -> Tuple[DiagnosticSession, DiagnosticStep]:
    """
    Przejdź do następnego kroku diagnostycznego.
    
    Args:
        session: Aktualna sesja
        answer: Odpowiedź na pytanie (True=TAK, False=NIE, None dla akcji)
    
    Returns:
        Tuple (zaktualizowana sesja, następny krok)
    """
    defect_id = DEFECT_TO_ID[session.defect_type]
    tree = get_decision_tree(defect_id)
    
    current_node = tree.nodes.get(session.current_step_id)
    if not current_node:
        session.completed = True
        return session, DiagnosticStep(step_type="end", end_message="Błąd: nieznany krok")
    
    # Zapisz w historii
    session.history.append((session.current_step_id, answer))
    
    # Określ następny krok
    next_id = None
    if current_node.type == NodeType.QUESTION:
        next_id = current_node.yes_node if answer else current_node.no_node
    elif current_node.type == NodeType.ACTION:
        next_id = current_node.next_node
        # Zapisz akcję jako finalną
        session.final_actions.append(DiagnosticAction(
            action_id=current_node.id,
            text_pl=current_node.text_pl,
            text_en=current_node.text_en,
            area=current_node.area.value if current_node.area else "process",
            effectiveness=current_node.effectiveness or 2,
            actions=current_node.actions or [],
            warning=current_node.warning,
        ))
    elif current_node.type == NodeType.END:
        session.completed = True
        return session, DiagnosticStep(step_type="end", end_message=current_node.text_pl)
    
    if not next_id or next_id not in tree.nodes:
        session.completed = True
        return session, DiagnosticStep(step_type="end", end_message="Diagnostyka zakończona")
    
    session.current_step_id = next_id
    next_step = get_diagnostic_step(session.defect_type, next_id)
    
    return session, next_step


def get_priority_solutions_for_defect(defect: ExtendedDefectType) -> List[PrioritySolution]:
    """
    Pobierz priorytetowe rozwiązania dla wady.
    
    Zwraca posortowaną listę rozwiązań bez konieczności przechodzenia
    przez drzewo decyzyjne.
    """
    defect_id = DEFECT_TO_ID.get(defect)
    if not defect_id:
        return []
    
    solutions = get_priority_solutions(defect_id)
    
    return [
        PrioritySolution(
            priority=s.get("priority", 99),
            action=s.get("action", ""),
            area=s.get("area", "process"),
            effectiveness=s.get("effectiveness", 1),
            side_effects=s.get("side_effects", ""),
        )
        for s in solutions
    ]


def search_defect_by_name(query: str) -> List[DefectInfo]:
    """
    Wyszukaj wadę po nazwie (polskiej lub angielskiej).
    
    Args:
        query: Fraza wyszukiwania
    
    Returns:
        Lista pasujących wad
    """
    query_lower = query.lower()
    
    # Najpierw sprawdź bezpośrednie mapowanie
    if query_lower in NAME_PL_TO_DEFECT:
        defect = NAME_PL_TO_DEFECT[query_lower]
        info = get_defect_info(defect)
        return [info] if info else []
    
    # Wyszukiwanie przez keywords
    keyword_results = search_by_keyword(query)
    
    results = []
    seen_ids = set()
    
    for kw_result in keyword_results:
        defect_id = kw_result["defect_id"]
        if defect_id not in seen_ids:
            seen_ids.add(defect_id)
            defect = ID_TO_DEFECT.get(defect_id)
            if defect:
                info = get_defect_info(defect)
                if info:
                    results.append(info)
    
    # Jeśli brak wyników, przeszukaj wszystkie nazwy
    if not results:
        for defect in ExtendedDefectType:
            info = get_defect_info(defect)
            if info:
                if (query_lower in info.name_pl.lower() or 
                    query_lower in info.name_en.lower() or
                    any(query_lower in kw.lower() for kw in info.keywords)):
                    results.append(info)
    
    return results


def get_diagnostic_test(defect: ExtendedDefectType) -> Optional[Dict[str, Any]]:
    """Pobierz test diagnostyczny dla wady (jeśli dostępny)."""
    defect_id = DEFECT_TO_ID.get(defect)
    if not defect_id:
        return None
    
    tree = get_decision_tree(defect_id)
    if tree and tree.diagnostic_test:
        return tree.diagnostic_test
    return None


def get_design_rules(defect: ExtendedDefectType) -> List[str]:
    """Pobierz reguły projektowe zapobiegające wadzie."""
    defect_id = DEFECT_TO_ID.get(defect)
    if not defect_id:
        return []
    
    tree = get_decision_tree(defect_id)
    if tree and tree.design_rules:
        return tree.design_rules
    return []


def get_related_defects(defect: ExtendedDefectType) -> List[ExtendedDefectType]:
    """Pobierz powiązane wady."""
    defect_id = DEFECT_TO_ID.get(defect)
    if not defect_id:
        return []
    
    tree = get_decision_tree(defect_id)
    if tree and tree.related_defects:
        result = []
        for related_id in tree.related_defects:
            related_defect = ID_TO_DEFECT.get(related_id)
            if related_defect:
                result.append(related_defect)
        return result
    return []


# =============================================================================
# MATERIAŁOWE DANE POMOCNICZE
# =============================================================================

def get_drying_parameters(material: str) -> Optional[Dict[str, Any]]:
    """
    Pobierz parametry suszenia dla materiału.
    
    Args:
        material: Nazwa materiału (np. "PA6", "PC", "ABS")
    
    Returns:
        Dict z temp_c, time_h, max_moisture_percent lub None
    """
    return DRYING_PARAMETERS.get(material.upper())


def get_venting_depth(material: str) -> Optional[float]:
    """
    Pobierz zalecaną głębokość odpowietrzenia dla materiału [mm].
    """
    return VENTING_DEPTH_MM.get(material.upper())


def get_clamping_force_factor(material: str) -> Optional[float]:
    """
    Pobierz współczynnik siły zwarcia dla materiału [t/cm²].
    """
    return CLAMPING_FORCE_T_CM2.get(material.upper())


def get_all_drying_parameters() -> Dict[str, Dict[str, Any]]:
    """Pobierz parametry suszenia dla wszystkich materiałów."""
    return DRYING_PARAMETERS


# =============================================================================
# EKSPORT DO SŁOWNIKÓW (dla API JSON)
# =============================================================================

def defect_info_to_dict(info: DefectInfo) -> Dict[str, Any]:
    """Konwertuj DefectInfo do słownika."""
    return {
        "defect_id": info.defect_id,
        "defect_type": info.defect_type.value,
        "flowchart_id": info.flowchart_id,
        "name_en": info.name_en,
        "name_pl": info.name_pl,
        "severity": info.severity,
        "category": info.category.value,
        "physical_cause": info.physical_cause,
        "symptoms": info.symptoms,
        "keywords": info.keywords,
    }


def diagnostic_step_to_dict(step: DiagnosticStep) -> Dict[str, Any]:
    """Konwertuj DiagnosticStep do słownika."""
    result = {"step_type": step.step_type}
    
    if step.question:
        result["question"] = {
            "id": step.question.question_id,
            "text_pl": step.question.text_pl,
            "text_en": step.question.text_en,
            "note": step.question.note,
        }
        result["next_yes"] = step.next_yes
        result["next_no"] = step.next_no
    
    if step.action:
        result["action"] = {
            "id": step.action.action_id,
            "text_pl": step.action.text_pl,
            "text_en": step.action.text_en,
            "area": step.action.area,
            "effectiveness": step.action.effectiveness,
            "effectiveness_stars": "★" * step.action.effectiveness,
            "actions": step.action.actions,
            "warning": step.action.warning,
        }
        result["next"] = step.next
    
    if step.end_message:
        result["end_message"] = step.end_message
    
    return result


def priority_solution_to_dict(solution: PrioritySolution) -> Dict[str, Any]:
    """Konwertuj PrioritySolution do słownika."""
    return {
        "priority": solution.priority,
        "action": solution.action,
        "area": solution.area,
        "effectiveness": solution.effectiveness,
        "effectiveness_stars": "★" * solution.effectiveness,
        "side_effects": solution.side_effects,
    }


def diagnostic_session_to_dict(session: DiagnosticSession) -> Dict[str, Any]:
    """Konwertuj DiagnosticSession do słownika."""
    return {
        "session_id": session.session_id,
        "defect_type": session.defect_type.value,
        "defect_info": defect_info_to_dict(session.defect_info),
        "current_step_id": session.current_step_id,
        "history": [
            {"step_id": h[0], "answer": h[1]} for h in session.history
        ],
        "started_at": session.started_at.isoformat(),
        "completed": session.completed,
        "final_actions": [
            {
                "id": a.action_id,
                "text_pl": a.text_pl,
                "area": a.area,
                "effectiveness": a.effectiveness,
            }
            for a in session.final_actions
        ],
    }


# =============================================================================
# STATYSTYKI
# =============================================================================

def get_defect_statistics() -> Dict[str, Any]:
    """Pobierz statystyki bazy wad."""
    base_stats = get_statistics()
    
    # Dodaj statystyki kategorii
    category_counts = {}
    for defect, category in DEFECT_CATEGORIES.items():
        cat_name = category.value
        category_counts[cat_name] = category_counts.get(cat_name, 0) + 1
    
    return {
        **base_stats,
        "by_category_extended": category_counts,
        "total_extended_defects": len(ExtendedDefectType),
    }
