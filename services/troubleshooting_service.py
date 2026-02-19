"""
Unified Troubleshooting Service.

Integruje wszystkie moduły troubleshootingowe:
- defects_troubleshooting.py (baza wad)
- troubleshooting_engine.py (silnik diagnostyczny)
- decision_trees.py (drzewa decyzyjne)
- troubleshooting_methodology.py (case studies, metodyka)

Zapewnia:
- Unified API dla diagnozowania wad
- Session management dla flow chart navigation
- Material-aware diagnostics
- Integration z Vision AI
"""

import logging
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timedelta
import uuid
import json

logger = logging.getLogger(__name__)


# =============================================================================
# DATA CLASSES
# =============================================================================

class DiagnosisConfidence(Enum):
    """Poziom pewności diagnozy"""
    HIGH = "high"           # >0.85
    MEDIUM = "medium"       # 0.6-0.85
    LOW = "low"             # <0.6
    UNCERTAIN = "uncertain" # Wymaga więcej danych


class SolutionPriority(Enum):
    """Priorytet rozwiązania"""
    CRITICAL = "critical"   # Zrób natychmiast
    HIGH = "high"           # Zrób w pierwszej kolejności
    MEDIUM = "medium"       # Rozważ
    LOW = "low"             # Opcjonalne


@dataclass
class DiagnosedDefect:
    """Zdiagnozowana wada"""
    defect_id: str
    name_en: str
    name_pl: str
    confidence: float
    confidence_level: DiagnosisConfidence
    category: str
    severity: str
    flow_chart_id: str
    physical_cause: str
    symptoms_matched: List[str] = field(default_factory=list)


@dataclass
class Solution:
    """Proponowane rozwiązanie"""
    id: str
    action: str
    action_pl: str
    priority: SolutionPriority
    area: str  # machine, mold, material, process
    effectiveness: str
    estimated_time: str
    parameters: Optional[Dict[str, Any]] = None
    notes: str = ""


@dataclass
class FlowChartStep:
    """Krok w drzewie decyzyjnym"""
    step_id: str
    question: str
    question_pl: str
    if_yes: Optional[str] = None
    if_no: Optional[str] = None
    recommendation_yes: Optional[str] = None
    recommendation_no: Optional[str] = None
    is_terminal: bool = False
    terminal_solution: Optional[str] = None


@dataclass
class FlowChartState:
    """Stan nawigacji po flow chart"""
    flow_chart_id: str
    defect_id: str
    current_step_id: str
    current_question: str
    completed_steps: List[Dict[str, Any]] = field(default_factory=list)
    is_complete: bool = False
    final_recommendation: Optional[str] = None


@dataclass
class DiagnosticSession:
    """Sesja diagnostyczna"""
    session_id: str
    user_id: str
    created_at: datetime
    updated_at: datetime
    expires_at: datetime
    
    # Input
    defect_description: str
    material_id: Optional[str] = None
    image_analysis: Optional[Dict[str, Any]] = None
    process_params: Optional[Dict[str, Any]] = None
    
    # Diagnosis
    diagnosed_defects: List[DiagnosedDefect] = field(default_factory=list)
    primary_defect: Optional[DiagnosedDefect] = None
    
    # Flow chart navigation
    flow_chart_state: Optional[FlowChartState] = None
    
    # Solutions
    solutions: List[Solution] = field(default_factory=list)
    
    # History
    interaction_history: List[Dict[str, Any]] = field(default_factory=list)


# =============================================================================
# DEFECT DATABASE (from defects_troubleshooting.py)
# =============================================================================

DEFECTS_DATABASE = {
    "D001": {
        "id": "D001",
        "name_en": "Sink Marks",
        "name_pl": "Zapadnięcia",
        "category": "surface",
        "severity": "high",
        "flow_chart_id": "FC01",
        "symptoms": [
            "wgłębienia przy żebrach",
            "wgłębienia przy grubych sekcjach",
            "wgłębienia przy bossach",
            "depressions",
            "sink marks"
        ],
        "physical_cause": "Skurcz termiczny podczas chłodzenia nie może zostać skompensowany. Warstwa zewnętrzna wciągana do wewnątrz.",
        "common_causes": [
            "Zbyt krótki czas docisku",
            "Niewystarczające ciśnienie docisku",
            "Za grube ścianki/żebra",
            "Niska temperatura formy"
        ],
        "quick_fix": "Zwiększ ciśnienie docisku, wydłuż czas docisku"
    },
    "D002": {
        "id": "D002",
        "name_en": "Burnt Streaks",
        "name_pl": "Smugi przypalenia",
        "category": "streaks",
        "severity": "high",
        "flow_chart_id": "FC02",
        "symptoms": [
            "brązowe smugi",
            "czarne smugi",
            "przypalenia",
            "burnt marks",
            "degradacja"
        ],
        "physical_cause": "Degradacja termiczna tworzywa spowodowana zbyt wysoką temperaturą lub zbyt długim czasem przebywania.",
        "common_causes": [
            "Zbyt wysoka temperatura stopu",
            "Zbyt długi czas cyklu",
            "Martwe strefy w cylindrze",
            "Zużyty ślimak"
        ],
        "quick_fix": "Obniż temperaturę stopu, skróć czas cyklu"
    },
    "D003": {
        "id": "D003",
        "name_en": "Moisture Streaks",
        "name_pl": "Smugi wilgoci",
        "category": "streaks",
        "severity": "critical",
        "flow_chart_id": "FC03",
        "symptoms": [
            "srebrne smugi",
            "silver streaks",
            "smugi przy wlewie",
            "pęcherzyki",
            "splay marks"
        ],
        "physical_cause": "Wilgoć w granulacie tworzy parę wodną podczas plastyfikacji, która rozrywa front stopu.",
        "common_causes": [
            "Niedostateczne suszenie",
            "Materiał higroskopijny",
            "Nieszczelna suszarka",
            "Zbyt długi czas w leju"
        ],
        "quick_fix": "SPRAWDŹ SUSZENIE! 90% przypadków to wilgoć",
        "material_rule": "hygroscopic"
    },
    "D004": {
        "id": "D004",
        "name_en": "Colour Streaks",
        "name_pl": "Smugi koloru",
        "category": "streaks",
        "severity": "medium",
        "flow_chart_id": "FC04",
        "symptoms": [
            "smugi koloru",
            "niejednorodny kolor",
            "pasy koloru",
            "marbling"
        ],
        "physical_cause": "Niejednorodne wymieszanie barwnika lub masterbatcha z tworzywem bazowym.",
        "common_causes": [
            "Zbyt niskie przeciwciśnienie",
            "Za mało obrotów ślimaka",
            "Niekompatybilny masterbatch",
            "Zła proporcja barwnika"
        ],
        "quick_fix": "Zwiększ przeciwciśnienie, zwiększ obroty ślimaka"
    },
    "D005": {
        "id": "D005",
        "name_en": "Air Streaks",
        "name_pl": "Smugi powietrza",
        "category": "streaks",
        "severity": "medium",
        "flow_chart_id": "FC05",
        "symptoms": [
            "smugi powietrza",
            "haki powietrzne",
            "air hooks",
            "pęcherzyki przy powierzchni"
        ],
        "physical_cause": "Powietrze zamknięte w stopie podczas dekompresji lub przy żebrach/bossach.",
        "common_causes": [
            "Zbyt duża dekompresja",
            "Brak odpowietrzenia przy żebrach",
            "Wysoka wilgotność otoczenia"
        ],
        "quick_fix": "Zmniejsz dekompresję, popraw odpowietrzenie"
    },
    "D006": {
        "id": "D006",
        "name_en": "Glass Fibre Streaks",
        "name_pl": "Smugi włókna szklanego",
        "category": "streaks",
        "severity": "medium",
        "flow_chart_id": "FC06",
        "symptoms": [
            "szorstka powierzchnia",
            "widoczne włókna",
            "glass fibre visible",
            "rough surface GF"
        ],
        "physical_cause": "Włókna szklane orientują się w kierunku przepływu i wystają ponad powierzchnię przy szybkim zamrożeniu.",
        "common_causes": [
            "Zbyt niska temperatura formy",
            "Zbyt szybkie zamrożenie frontu",
            "Orientacja włókien"
        ],
        "quick_fix": "Zwiększ temperaturę formy ZNACZĄCO (80-100°C dla PA-GF)",
        "material_rule": "glass_filled"
    },
    "D007": {
        "id": "D007",
        "name_en": "Gloss Differences",
        "name_pl": "Różnice połysku",
        "category": "surface",
        "severity": "medium",
        "flow_chart_id": "FC07",
        "symptoms": [
            "matowe plamy",
            "różny połysk",
            "gloss variation",
            "strefy matowe i błyszczące"
        ],
        "physical_cause": "Różne warunki chłodzenia lub różnice w projekcji stopu na ściankę formy.",
        "common_causes": [
            "Niejednorodna temperatura formy",
            "Różnice w chłodzeniu",
            "Różnice grubości ścianki"
        ],
        "quick_fix": "Wyrównaj temperaturę formy (max 5°C różnicy)"
    },
    "D008": {
        "id": "D008",
        "name_en": "Weld Lines",
        "name_pl": "Linie łączenia",
        "category": "structural",
        "severity": "high",
        "flow_chart_id": "FC09",
        "symptoms": [
            "linie łączenia",
            "weld lines",
            "visible seam",
            "weak joint",
            "linia gdzie łączą się strumienie"
        ],
        "physical_cause": "Dwa fronty stopu spotykają się i nie łączą się prawidłowo z powodu niskiej temperatury.",
        "common_causes": [
            "Zbyt niska temperatura formy",
            "Zbyt niska temperatura stopu",
            "Zbyt wolny wtrysk",
            "Słabe odpowietrzenie"
        ],
        "quick_fix": "Zwiększ temperaturę formy (to ma NAJWIĘKSZY efekt)",
        "material_rule": "glass_filled_weld"
    },
    "D009": {
        "id": "D009",
        "name_en": "Jetting",
        "name_pl": "Jetting",
        "category": "surface",
        "severity": "medium",
        "flow_chart_id": "FC10",
        "symptoms": [
            "wężyk na powierzchni",
            "jetting marks",
            "snake pattern",
            "fałdy przy wlewie"
        ],
        "physical_cause": "Stop wpływa do gniazda jako wolny strumień zamiast front przepływu.",
        "common_causes": [
            "Zbyt mały wlew",
            "Zbyt szybki wtrysk początkowy",
            "Zła geometria wlewu"
        ],
        "quick_fix": "Profil WOLNO-SZYBKO, zmniejsz prędkość początkową"
    },
    "D010": {
        "id": "D010",
        "name_en": "Diesel Effect",
        "name_pl": "Efekt diesla",
        "category": "burn",
        "severity": "critical",
        "flow_chart_id": "FC11",
        "symptoms": [
            "przypalenia na końcach",
            "diesel effect",
            "burn marks at end",
            "czarne plamy na końcu przepływu"
        ],
        "physical_cause": "Powietrze sprężone adiabatycznie osiąga temperaturę zapłonu tworzywa.",
        "common_causes": [
            "Brak odpowietrzenia",
            "Zatkane kanały odpowietrzające",
            "Zbyt szybki wtrysk"
        ],
        "quick_fix": "WYCZYŚĆ/DODAJ odpowietrzenie! Zwolnij wtrysk na końcu",
        "urgent": True
    },
    "D011": {
        "id": "D011",
        "name_en": "Record Grooves",
        "name_pl": "Efekt płyty gramofonowej",
        "category": "surface",
        "severity": "medium",
        "flow_chart_id": "FC12",
        "symptoms": [
            "koncentryczne pierścienie",
            "record grooves",
            "ripples on surface",
            "fale przy wlewie"
        ],
        "physical_cause": "Przedwczesne zamrożenie frontu przepływu tworzy fale koncentryczne.",
        "common_causes": [
            "Zbyt wolny wtrysk",
            "Zbyt niska temperatura stopu",
            "Zbyt niska temperatura formy"
        ],
        "quick_fix": "Zwiększ prędkość wtrysku, zwiększ temperatury"
    },
    "D012": {
        "id": "D012",
        "name_en": "Stress Whitening",
        "name_pl": "Bielenie naprężeniowe",
        "category": "structural",
        "severity": "high",
        "flow_chart_id": "FC13",
        "symptoms": [
            "białe plamy",
            "stress whitening",
            "pęknięcia",
            "białe smugi przy wypychaczach"
        ],
        "physical_cause": "Mikropęknięcia spowodowane rozformowaniem pod ciśnieniem resztkowym lub zbyt wcześnie.",
        "common_causes": [
            "Zbyt krótki czas chłodzenia",
            "Ciśnienie resztkowe przy rozformowaniu",
            "Ostre krawędzie na wypychaczach"
        ],
        "quick_fix": "Wydłuż czas chłodzenia (rozformowanie BEZ ciśnienia)"
    },
    "D013": {
        "id": "D013",
        "name_en": "Short Shots",
        "name_pl": "Niedolewy",
        "category": "filling",
        "severity": "critical",
        "flow_chart_id": "FC14",
        "symptoms": [
            "niepełny detal",
            "short shot",
            "incomplete filling",
            "brak materiału"
        ],
        "physical_cause": "Stop nie wypełnia całkowicie gniazda formy.",
        "common_causes": [
            "Za mała dawka",
            "Za niskie ciśnienie wtrysku",
            "Zbyt niska temperatura",
            "Zatkane odpowietrzenie"
        ],
        "quick_fix": "Zwiększ dawkę, zwiększ ciśnienie wtrysku"
    },
    "D014": {
        "id": "D014",
        "name_en": "Flash",
        "name_pl": "Wypływki",
        "category": "filling",
        "severity": "high",
        "flow_chart_id": "FC15",
        "symptoms": [
            "wypływki",
            "flash",
            "błonka na linii podziału",
            "nadmiar materiału"
        ],
        "physical_cause": "Stop wpływa między powierzchnie podziału formy.",
        "common_causes": [
            "Za wysokie ciśnienie",
            "Za niska siła zwarcia",
            "Zużyta forma",
            "Za niska lepkość stopu"
        ],
        "quick_fix": "Zwiększ siłę zwarcia, SPRAWDŹ FORMĘ natychmiast!",
        "urgent": True
    },
    "D015": {
        "id": "D015",
        "name_en": "Ejector Marks",
        "name_pl": "Ślady wypychaczy",
        "category": "surface",
        "severity": "medium",
        "flow_chart_id": "FC16",
        "symptoms": [
            "ślady wypychaczy",
            "ejector marks",
            "wgłębienia przy wypychaczach",
            "wybrzuszenia"
        ],
        "physical_cause": "Wypychacze pozostawiają ślady z powodu zbyt wczesnego lub zbyt agresywnego rozformowania.",
        "common_causes": [
            "Zbyt krótki czas chłodzenia",
            "Za mała powierzchnia wypychaczy",
            "Za duża siła wypychania"
        ],
        "quick_fix": "Wydłuż chłodzenie, zmniejsz siłę wypychania"
    },
    "D016": {
        "id": "D016",
        "name_en": "Deformation",
        "name_pl": "Deformacje",
        "category": "dimensional",
        "severity": "high",
        "flow_chart_id": "FC17",
        "symptoms": [
            "wypaczenia",
            "deformacje",
            "warpage",
            "skręcenie detalu"
        ],
        "physical_cause": "Nierównomierny skurcz powoduje naprężenia wewnętrzne i deformacje.",
        "common_causes": [
            "Nierównomierna temperatura formy",
            "Różne grubości ścianek",
            "Asymetryczne chłodzenie",
            "Zbyt wczesne rozformowanie"
        ],
        "quick_fix": "Wyrównaj chłodzenie, wydłuż czas przed rozformowaniem"
    },
    "D017": {
        "id": "D017",
        "name_en": "Flaking",
        "name_pl": "Łuszczenie",
        "category": "surface",
        "severity": "high",
        "flow_chart_id": "FC18",
        "symptoms": [
            "łuszczenie",
            "flaking",
            "odwarstwianie",
            "peeling surface"
        ],
        "physical_cause": "Warstwa powierzchniowa oddziela się od rdzenia - kontaminacja lub niekompatybilność.",
        "common_causes": [
            "Zanieczyszczenie materiału",
            "Niekompatybilny masterbatch",
            "Mieszanie niekompatybilnych tworzyw"
        ],
        "quick_fix": "Sprawdź czystość materiału i kompatybilność dodatków"
    },
    "D018": {
        "id": "D018",
        "name_en": "Cold Slugs",
        "name_pl": "Zimne zatory",
        "category": "surface",
        "severity": "medium",
        "flow_chart_id": "FC19",
        "symptoms": [
            "zimne zatory",
            "cold slugs",
            "twarde wtrącenia",
            "niestopiony materiał"
        ],
        "physical_cause": "Schłodzony materiał z dyszy zostaje wtryśnięty do gniazda.",
        "common_causes": [
            "Zbyt niska temperatura dyszy",
            "Brak pułapki na zimny zator",
            "Zbyt długi czas między cyklami"
        ],
        "quick_fix": "Zwiększ temperaturę dyszy, dodaj cold slug well"
    },
    "D019": {
        "id": "D019",
        "name_en": "Entrapped Air",
        "name_pl": "Pęcherze powietrza",
        "category": "internal",
        "severity": "high",
        "flow_chart_id": "FC20",
        "symptoms": [
            "pęcherze wewnętrzne",
            "voids",
            "entrapped air",
            "bąble w detalu"
        ],
        "physical_cause": "Powietrze zamknięte wewnątrz detalu nie może uciec.",
        "common_causes": [
            "Niewystarczające odpowietrzenie",
            "Zbyt szybki wtrysk",
            "Skomplikowana geometria"
        ],
        "quick_fix": "Popraw odpowietrzenie, użyj profilu wolno-szybko-wolno"
    },
    "D020": {
        "id": "D020",
        "name_en": "Dark Spots",
        "name_pl": "Ciemne plamy",
        "category": "contamination",
        "severity": "medium",
        "flow_chart_id": "FC21",
        "symptoms": [
            "ciemne plamy",
            "dark spots",
            "black specks",
            "punkty zanieczyszczeń"
        ],
        "physical_cause": "Zdegradowany lub zanieczyszczony materiał tworzy ciemne wtrącenia.",
        "common_causes": [
            "Zbyt wysoka temperatura",
            "Zanieczyszczony granulat",
            "Zbyt dużo regranulatu",
            "Brudny cylinder"
        ],
        "quick_fix": "Sprawdź czystość materiału, wyczyść cylinder"
    },
    "D021": {
        "id": "D021",
        "name_en": "Dull Spots Near Sprue",
        "name_pl": "Matowe plamy przy wlewie",
        "category": "surface",
        "severity": "low",
        "flow_chart_id": "FC22",
        "symptoms": [
            "matowe plamy przy wlewie",
            "dull spots near gate",
            "matowienie przy wlewie"
        ],
        "physical_cause": "Silna orientacja molekularna i mikropęknięcia przy małym wlewie i wysokiej prędkości.",
        "common_causes": [
            "Zbyt mały przekrój wlewu",
            "Zbyt wysoka prędkość wtrysku"
        ],
        "quick_fix": "Powiększ wlew, użyj profilu wolny start"
    }
}


# =============================================================================
# MATERIAL RULES
# =============================================================================

MATERIAL_RULES = {
    "hygroscopic": {
        "materials": ["PA6", "PA66", "PA12", "PC", "PC_ABS", "ABS", "PMMA", "PBT", "PET", "PEI", "PSU"],
        "rule": "90% SREBRNYCH SMUG = WILGOĆ! Sprawdź suszenie NAJPIERW!",
        "drying_required": True,
        "check_first": ["D003"]  # Moisture streaks
    },
    "glass_filled": {
        "materials": ["PA66_GF30", "PA6_GF30", "PBT_GF30", "PP_GF30", "PPA_GF"],
        "rule": "Weld line = 40-60% wytrzymałości. Temp formy ma NAJWIĘKSZY wpływ.",
        "high_mold_temp": True,
        "check_first": ["D006", "D008"]  # GF streaks, Weld lines
    },
    "low_viscosity": {
        "materials": ["PA6", "PA66", "POM"],
        "rule": "Głębokość odpowietrzenia: 0.01-0.02mm (płytsze niż standard)",
        "shallow_venting": True
    },
    "stress_sensitive": {
        "materials": ["PC", "PMMA", "PS"],
        "rule": "Wrażliwe na ESC. Unikaj rozpuszczalników, rozważ annealing.",
        "annealing_recommended": True
    }
}


DRYING_PARAMETERS = {
    "PA6": {"temp_c": 80, "time_h": 4, "max_moisture_pct": 0.10},
    "PA66": {"temp_c": 80, "time_h": 4, "max_moisture_pct": 0.10},
    "PA66_GF30": {"temp_c": 80, "time_h": 4, "max_moisture_pct": 0.10},
    "PC": {"temp_c": 120, "time_h": 4, "max_moisture_pct": 0.02},
    "PC_ABS": {"temp_c": 100, "time_h": 4, "max_moisture_pct": 0.02},
    "ABS": {"temp_c": 80, "time_h": 3, "max_moisture_pct": 0.10},
    "PMMA": {"temp_c": 80, "time_h": 4, "max_moisture_pct": 0.05},
    "PBT": {"temp_c": 120, "time_h": 4, "max_moisture_pct": 0.02},
    "PET": {"temp_c": 140, "time_h": 4, "max_moisture_pct": 0.02},
    "POM": {"temp_c": 80, "time_h": 2, "max_moisture_pct": 0.10},
}


# =============================================================================
# QUICK DIAGNOSIS MATRIX
# =============================================================================

QUICK_DIAGNOSIS = [
    {
        "keywords": ["srebrne", "smugi", "silver", "splay"],
        "defect_id": "D003",
        "confidence_boost": 0.3,
        "material_boost": {"hygroscopic": 0.2}
    },
    {
        "keywords": ["brązowe", "przypalenie", "burnt", "degradacja"],
        "defect_id": "D002",
        "confidence_boost": 0.3
    },
    {
        "keywords": ["zapadnięcia", "sink", "wgłębienia"],
        "defect_id": "D001",
        "confidence_boost": 0.35
    },
    {
        "keywords": ["wypływki", "flash", "błonka"],
        "defect_id": "D014",
        "confidence_boost": 0.35
    },
    {
        "keywords": ["niepełny", "short", "niedolew", "brak materiału"],
        "defect_id": "D013",
        "confidence_boost": 0.35
    },
    {
        "keywords": ["linie łączenia", "weld", "linia", "szew"],
        "defect_id": "D008",
        "confidence_boost": 0.3
    },
    {
        "keywords": ["przypalenia", "diesel", "czarne końce"],
        "defect_id": "D010",
        "confidence_boost": 0.35
    },
    {
        "keywords": ["wypaczenia", "deformacje", "warpage", "skręcenie"],
        "defect_id": "D016",
        "confidence_boost": 0.3
    },
    {
        "keywords": ["jetting", "wężyk", "snake"],
        "defect_id": "D009",
        "confidence_boost": 0.35
    },
    {
        "keywords": ["pierścienie", "record", "fale"],
        "defect_id": "D011",
        "confidence_boost": 0.3
    }
]


# =============================================================================
# SESSION STORAGE (in-memory for now, should be Redis in production)
# =============================================================================

_sessions: Dict[str, DiagnosticSession] = {}


# =============================================================================
# TROUBLESHOOTING SERVICE
# =============================================================================

class TroubleshootingService:
    """
    Unified Troubleshooting Service.
    
    Provides:
    - Defect diagnosis from description/image
    - Flow chart navigation
    - Material-aware recommendations
    - Session management
    """
    
    def __init__(self):
        self.defects = DEFECTS_DATABASE
        self.material_rules = MATERIAL_RULES
        self.drying_params = DRYING_PARAMETERS
        self.quick_diagnosis = QUICK_DIAGNOSIS
        
        # Import decision trees if available
        try:
            from argus.data.reference.troubleshooting.decision_trees import DECISION_TREES
            self.decision_trees = DECISION_TREES
        except ImportError:
            self.decision_trees = {}
            logger.warning("Decision trees not available")
    
    # =========================================================================
    # SESSION MANAGEMENT
    # =========================================================================
    
    def create_session(
        self,
        user_id: str,
        defect_description: str,
        material_id: Optional[str] = None,
        image_analysis: Optional[Dict] = None,
        process_params: Optional[Dict] = None,
        ttl_hours: int = 24
    ) -> DiagnosticSession:
        """Create a new diagnostic session."""
        
        session_id = str(uuid.uuid4())
        now = datetime.utcnow()
        
        session = DiagnosticSession(
            session_id=session_id,
            user_id=user_id,
            created_at=now,
            updated_at=now,
            expires_at=now + timedelta(hours=ttl_hours),
            defect_description=defect_description,
            material_id=material_id,
            image_analysis=image_analysis,
            process_params=process_params
        )
        
        _sessions[session_id] = session
        logger.info(f"Created diagnostic session: {session_id}")
        
        return session
    
    def get_session(self, session_id: str) -> Optional[DiagnosticSession]:
        """Get session by ID."""
        session = _sessions.get(session_id)
        
        if session and session.expires_at < datetime.utcnow():
            del _sessions[session_id]
            return None
        
        return session
    
    def update_session(self, session: DiagnosticSession) -> None:
        """Update session."""
        session.updated_at = datetime.utcnow()
        _sessions[session.session_id] = session
    
    # =========================================================================
    # DIAGNOSIS
    # =========================================================================
    
    def diagnose(
        self,
        description: str,
        material_id: Optional[str] = None,
        image_analysis: Optional[Dict] = None,
        top_k: int = 3
    ) -> List[DiagnosedDefect]:
        """
        Diagnose defect from description and optional image analysis.
        
        Returns top-k most likely defects with confidence scores.
        """
        
        description_lower = description.lower()
        scores: Dict[str, float] = {}
        matches: Dict[str, List[str]] = {}
        
        # 1. Quick diagnosis from keywords
        for qd in self.quick_diagnosis:
            for keyword in qd["keywords"]:
                if keyword in description_lower:
                    defect_id = qd["defect_id"]
                    scores[defect_id] = scores.get(defect_id, 0.5) + qd["confidence_boost"]
                    
                    if defect_id not in matches:
                        matches[defect_id] = []
                    matches[defect_id].append(keyword)
                    
                    # Material boost
                    if material_id and "material_boost" in qd:
                        for rule_type, boost in qd["material_boost"].items():
                            if self._material_matches_rule(material_id, rule_type):
                                scores[defect_id] += boost
        
        # 2. Symptom matching from defects database
        for defect_id, defect in self.defects.items():
            for symptom in defect["symptoms"]:
                if symptom.lower() in description_lower:
                    scores[defect_id] = scores.get(defect_id, 0.4) + 0.15
                    
                    if defect_id not in matches:
                        matches[defect_id] = []
                    matches[defect_id].append(symptom)
        
        # 3. Image analysis boost
        if image_analysis and image_analysis.get("defect_detected"):
            detected = image_analysis["defect_detected"]
            for defect_id, defect in self.defects.items():
                if detected.lower() in defect["name_en"].lower():
                    scores[defect_id] = scores.get(defect_id, 0.5) + 0.3
        
        # 4. Material-specific checks
        if material_id:
            for rule_type, rule_data in self.material_rules.items():
                if self._material_matches_rule(material_id, rule_type):
                    for defect_id in rule_data.get("check_first", []):
                        scores[defect_id] = scores.get(defect_id, 0.5) + 0.1
        
        # 5. Build results
        results = []
        for defect_id, score in sorted(scores.items(), key=lambda x: x[1], reverse=True)[:top_k]:
            defect = self.defects[defect_id]
            confidence = min(score, 0.99)
            
            results.append(DiagnosedDefect(
                defect_id=defect_id,
                name_en=defect["name_en"],
                name_pl=defect["name_pl"],
                confidence=confidence,
                confidence_level=self._get_confidence_level(confidence),
                category=defect["category"],
                severity=defect["severity"],
                flow_chart_id=defect["flow_chart_id"],
                physical_cause=defect["physical_cause"],
                symptoms_matched=matches.get(defect_id, [])
            ))
        
        return results
    
    def _material_matches_rule(self, material_id: str, rule_type: str) -> bool:
        """Check if material matches a rule type."""
        if rule_type not in self.material_rules:
            return False
        
        material_upper = material_id.upper().replace("-", "_")
        for mat in self.material_rules[rule_type]["materials"]:
            if mat in material_upper or material_upper in mat:
                return True
        return False
    
    def _get_confidence_level(self, confidence: float) -> DiagnosisConfidence:
        """Convert confidence score to level."""
        if confidence >= 0.85:
            return DiagnosisConfidence.HIGH
        elif confidence >= 0.6:
            return DiagnosisConfidence.MEDIUM
        elif confidence >= 0.4:
            return DiagnosisConfidence.LOW
        else:
            return DiagnosisConfidence.UNCERTAIN
    
    # =========================================================================
    # FLOW CHART NAVIGATION
    # =========================================================================
    
    def start_flow_chart(
        self,
        session: DiagnosticSession,
        defect_id: str
    ) -> FlowChartState:
        """Start flow chart navigation for a defect."""
        
        defect = self.defects.get(defect_id)
        if not defect:
            raise ValueError(f"Unknown defect: {defect_id}")
        
        flow_chart_id = defect["flow_chart_id"]
        
        # Get first question from decision tree
        if flow_chart_id in self.decision_trees:
            tree = self.decision_trees[flow_chart_id]
            first_step = tree.get("start", "Q1")
            first_question = tree.get("questions", {}).get(first_step, {})
            
            state = FlowChartState(
                flow_chart_id=flow_chart_id,
                defect_id=defect_id,
                current_step_id=first_step,
                current_question=first_question.get("question_pl", first_question.get("question", ""))
            )
        else:
            # Fallback to basic question
            state = FlowChartState(
                flow_chart_id=flow_chart_id,
                defect_id=defect_id,
                current_step_id="Q1",
                current_question=f"Czy problem wystąpił po zmianie parametrów procesu?"
            )
        
        session.flow_chart_state = state
        self.update_session(session)
        
        return state
    
    def navigate_flow_chart(
        self,
        session: DiagnosticSession,
        answer: bool
    ) -> FlowChartState:
        """Navigate to next step based on answer (True=Yes, False=No)."""
        
        state = session.flow_chart_state
        if not state:
            raise ValueError("No active flow chart")
        
        # Record completed step
        state.completed_steps.append({
            "step_id": state.current_step_id,
            "question": state.current_question,
            "answer": "TAK" if answer else "NIE",
            "timestamp": datetime.utcnow().isoformat()
        })
        
        # Get next step from decision tree
        if state.flow_chart_id in self.decision_trees:
            tree = self.decision_trees[state.flow_chart_id]
            current = tree.get("questions", {}).get(state.current_step_id, {})
            
            next_step_id = current.get("if_yes" if answer else "if_no")
            recommendation = current.get("recommendation_yes" if answer else "recommendation_no")
            
            if next_step_id and next_step_id.startswith("Q"):
                # More questions
                next_question = tree.get("questions", {}).get(next_step_id, {})
                state.current_step_id = next_step_id
                state.current_question = next_question.get("question_pl", next_question.get("question", ""))
            else:
                # Terminal - solution found
                state.is_complete = True
                state.final_recommendation = recommendation or next_step_id
        else:
            # Fallback
            state.is_complete = True
            defect = self.defects.get(state.defect_id, {})
            state.final_recommendation = defect.get("quick_fix", "Skontaktuj się z ekspertem")
        
        session.flow_chart_state = state
        self.update_session(session)
        
        return state
    
    # =========================================================================
    # SOLUTIONS
    # =========================================================================
    
    def get_solutions(
        self,
        defect_id: str,
        material_id: Optional[str] = None
    ) -> List[Solution]:
        """Get prioritized solutions for a defect."""
        
        defect = self.defects.get(defect_id)
        if not defect:
            return []
        
        solutions = []
        
        # 1. Quick fix (highest priority)
        if defect.get("quick_fix"):
            solutions.append(Solution(
                id=f"{defect_id}_quick",
                action=defect["quick_fix"],
                action_pl=defect["quick_fix"],
                priority=SolutionPriority.CRITICAL if defect.get("urgent") else SolutionPriority.HIGH,
                area="process",
                effectiveness="high",
                estimated_time="5-15 min"
            ))
        
        # 2. Common causes -> solutions
        for i, cause in enumerate(defect.get("common_causes", [])[:4]):
            priority = SolutionPriority.HIGH if i == 0 else SolutionPriority.MEDIUM
            solutions.append(Solution(
                id=f"{defect_id}_cause_{i}",
                action=f"Sprawdź: {cause}",
                action_pl=f"Sprawdź: {cause}",
                priority=priority,
                area=self._determine_area(cause),
                effectiveness="medium",
                estimated_time="15-30 min"
            ))
        
        # 3. Material-specific solutions
        if material_id:
            material_solutions = self._get_material_solutions(defect_id, material_id)
            solutions.extend(material_solutions)
        
        return solutions
    
    def _determine_area(self, cause: str) -> str:
        """Determine area from cause description."""
        cause_lower = cause.lower()
        
        if any(w in cause_lower for w in ["temperatura", "ciśnienie", "czas", "prędkość"]):
            return "process"
        elif any(w in cause_lower for w in ["forma", "kanał", "wlew", "odpowietrzenie"]):
            return "mold"
        elif any(w in cause_lower for w in ["materiał", "granulat", "suszenie", "wilgoć"]):
            return "material"
        elif any(w in cause_lower for w in ["maszyna", "ślimak", "cylinder", "siła"]):
            return "machine"
        else:
            return "process"
    
    def _get_material_solutions(self, defect_id: str, material_id: str) -> List[Solution]:
        """Get material-specific solutions."""
        solutions = []
        
        # Check if material is hygroscopic and defect is moisture-related
        if defect_id == "D003" and self._material_matches_rule(material_id, "hygroscopic"):
            drying = self.drying_params.get(material_id.upper().replace("-", "_"), {})
            if drying:
                solutions.append(Solution(
                    id=f"{defect_id}_drying",
                    action=f"Susz materiał: {drying['temp_c']}°C / {drying['time_h']}h / max {drying['max_moisture_pct']}%",
                    action_pl=f"Susz materiał: {drying['temp_c']}°C / {drying['time_h']}h / max {drying['max_moisture_pct']}%",
                    priority=SolutionPriority.CRITICAL,
                    area="material",
                    effectiveness="critical",
                    estimated_time=f"{drying['time_h']}h",
                    parameters=drying,
                    notes="Materiał higroskopijny - suszenie OBOWIĄZKOWE"
                ))
        
        # Check if GF material and defect is surface-related
        if defect_id in ["D006", "D008"] and self._material_matches_rule(material_id, "glass_filled"):
            solutions.append(Solution(
                id=f"{defect_id}_gf_temp",
                action="Zwiększ temperaturę formy do 80-100°C",
                action_pl="Zwiększ temperaturę formy do 80-100°C (GF wymaga wysokiej temp.)",
                priority=SolutionPriority.HIGH,
                area="process",
                effectiveness="high",
                estimated_time="30 min stabilizacji",
                notes="Materiał z włóknem szklanym wymaga wysokiej temperatury formy"
            ))
        
        return solutions
    
    # =========================================================================
    # FULL DIAGNOSIS WORKFLOW
    # =========================================================================
    
    def run_diagnosis(
        self,
        user_id: str,
        defect_description: str,
        material_id: Optional[str] = None,
        image_analysis: Optional[Dict] = None,
        process_params: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """
        Run complete diagnosis workflow.
        
        Returns session with diagnosed defects, flow chart state, and solutions.
        """
        
        # 1. Create session
        session = self.create_session(
            user_id=user_id,
            defect_description=defect_description,
            material_id=material_id,
            image_analysis=image_analysis,
            process_params=process_params
        )
        
        # 2. Diagnose
        defects = self.diagnose(
            description=defect_description,
            material_id=material_id,
            image_analysis=image_analysis
        )
        
        session.diagnosed_defects = defects
        session.primary_defect = defects[0] if defects else None
        
        # 3. Get solutions for primary defect
        if session.primary_defect:
            session.solutions = self.get_solutions(
                defect_id=session.primary_defect.defect_id,
                material_id=material_id
            )
            
            # 4. Start flow chart
            self.start_flow_chart(session, session.primary_defect.defect_id)
        
        self.update_session(session)
        
        # 5. Build response
        return self._build_response(session)
    
    def _build_response(self, session: DiagnosticSession) -> Dict[str, Any]:
        """Build API response from session."""
        
        response = {
            "session_id": session.session_id,
            "diagnosed_defects": [],
            "primary_defect": None,
            "material_notes": [],
            "flow_chart_state": None,
            "solutions": [],
            "next_actions": []
        }
        
        # Diagnosed defects
        for defect in session.diagnosed_defects:
            response["diagnosed_defects"].append({
                "defect_id": defect.defect_id,
                "name_en": defect.name_en,
                "name_pl": defect.name_pl,
                "confidence": defect.confidence,
                "confidence_level": defect.confidence_level.value,
                "category": defect.category,
                "severity": defect.severity,
                "flow_chart_id": defect.flow_chart_id,
                "physical_cause": defect.physical_cause,
                "symptoms_matched": defect.symptoms_matched
            })
        
        # Primary defect
        if session.primary_defect:
            response["primary_defect"] = response["diagnosed_defects"][0]
        
        # Material notes
        if session.material_id:
            for rule_type, rule_data in self.material_rules.items():
                if self._material_matches_rule(session.material_id, rule_type):
                    response["material_notes"].append({
                        "type": rule_type,
                        "rule": rule_data["rule"]
                    })
            
            # Drying parameters
            mat_key = session.material_id.upper().replace("-", "_")
            if mat_key in self.drying_params:
                drying = self.drying_params[mat_key]
                response["material_notes"].append({
                    "type": "drying",
                    "rule": f"Suszenie: {drying['temp_c']}°C / {drying['time_h']}h / max {drying['max_moisture_pct']}%"
                })
        
        # Flow chart state
        if session.flow_chart_state:
            state = session.flow_chart_state
            response["flow_chart_state"] = {
                "flow_chart_id": state.flow_chart_id,
                "current_step_id": state.current_step_id,
                "current_question": state.current_question,
                "completed_steps": state.completed_steps,
                "is_complete": state.is_complete,
                "final_recommendation": state.final_recommendation
            }
        
        # Solutions
        for sol in session.solutions:
            response["solutions"].append({
                "id": sol.id,
                "action": sol.action,
                "action_pl": sol.action_pl,
                "priority": sol.priority.value,
                "area": sol.area,
                "effectiveness": sol.effectiveness,
                "estimated_time": sol.estimated_time,
                "notes": sol.notes
            })
        
        return response


# =============================================================================
# SINGLETON
# =============================================================================

_service: Optional[TroubleshootingService] = None


def get_troubleshooting_service() -> TroubleshootingService:
    """Get singleton TroubleshootingService instance."""
    global _service
    if _service is None:
        _service = TroubleshootingService()
    return _service
