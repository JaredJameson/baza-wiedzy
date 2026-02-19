"""
ARGUS v4.0 - Decision Trees for Injection Molding Defects Troubleshooting
Drzewa decyzyjne do diagnostyki wad wtryskowych

Zbudowane na podstawie 22 flowchartów (FC01-FC22) z bazy wiedzy PLASTWISE.
"""

from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from enum import Enum


class ActionArea(Enum):
    """Obszar działania naprawczego"""
    PROCESS = "process"
    MOULD = "mould"
    MACHINE = "machine"
    MATERIAL = "material"
    DESIGN = "design"


class NodeType(Enum):
    """Typ węzła w drzewie decyzyjnym"""
    START = "start"
    QUESTION = "question"
    ACTION = "action"
    END = "end"


@dataclass
class TreeNode:
    """Węzeł drzewa decyzyjnego"""
    id: str
    type: NodeType
    text_pl: str
    text_en: str
    yes_node: Optional[str] = None  # ID następnego węzła dla TAK
    no_node: Optional[str] = None   # ID następnego węzła dla NIE
    next_node: Optional[str] = None  # ID następnego węzła (dla ACTION)
    actions: Optional[List[str]] = None  # Lista działań (dla ACTION)
    area: Optional[ActionArea] = None
    effectiveness: Optional[int] = None  # 1-3 gwiazdki
    warning: Optional[str] = None
    note: Optional[str] = None


@dataclass 
class DecisionTree:
    """Kompletne drzewo decyzyjne dla wady"""
    defect_id: str
    flowchart_id: str
    name_en: str
    name_pl: str
    severity: str
    category: str
    physical_cause: str
    symptoms: List[str]
    nodes: Dict[str, TreeNode]
    start_node: str
    priority_solutions: List[Dict[str, Any]]
    diagnostic_test: Optional[Dict[str, Any]] = None
    design_rules: Optional[List[str]] = None
    warnings: Optional[List[str]] = None
    related_defects: Optional[List[str]] = None
    keywords: List[str] = None


# =============================================================================
# FC01: SINK MARKS (Zapadnięcia) - D001
# =============================================================================

FC01_SINK_MARKS = DecisionTree(
    defect_id="D001",
    flowchart_id="FC01",
    name_en="Sink Marks",
    name_pl="Zapadnięcia",
    severity="HIGH",
    category="surface_defects",
    physical_cause="""Zapadnięcia powstają podczas chłodzenia, gdy skurcz termiczny tworzywa 
nie może zostać skompensowany w pewnych obszarach. Jeśli zewnętrzne ścianki detalu 
nie są wystarczająco stabilne, warstwa zewnętrzna jest wciągana do wewnątrz 
przez naprężenia chłodzenia.""",
    symptoms=[
        "Wgłębienia przy akumulacjach materiału",
        "Widoczne przy grubych sekcjach, żebrach, bossach",
        "Na stronie przeciwnej do grubej sekcji",
        "Często przy niewystarczającej poduszce stopu"
    ],
    start_node="Q1",
    nodes={
        "Q1": TreeNode(
            id="Q1",
            type=NodeType.QUESTION,
            text_pl="Czy poduszka stopu wynosi 2-5mm?",
            text_en="Is the melt cushion 2-5mm?",
            yes_node="Q2",
            no_node="A1",
            note="Poduszka powinna być 5-10% skoku dozowania"
        ),
        "A1": TreeNode(
            id="A1",
            type=NodeType.ACTION,
            text_pl="Zwiększ dozowanie (poduszka powinna być 2-5mm = 5-10% skoku)",
            text_en="Increase dosing (cushion should be 2-5mm = 5-10% of stroke)",
            next_node="Q2",
            area=ActionArea.PROCESS,
            effectiveness=3
        ),
        "Q2": TreeNode(
            id="Q2",
            type=NodeType.QUESTION,
            text_pl="Czy zapadnięcia są przy GRUBYCH sekcjach?",
            text_en="Are sink marks at THICK sections?",
            yes_node="A2",
            no_node="Q3"
        ),
        "A2": TreeNode(
            id="A2",
            type=NodeType.ACTION,
            text_pl="ZWIĘKSZ ciśnienie docisku",
            text_en="INCREASE holding pressure",
            next_node="END_CHECK",
            area=ActionArea.PROCESS,
            effectiveness=3
        ),
        "Q3": TreeNode(
            id="Q3",
            type=NodeType.QUESTION,
            text_pl="Czy zapadnięcia są przy CIENKICH ściankach?",
            text_en="Are sink marks at THIN walls?",
            yes_node="A3",
            no_node="Q4"
        ),
        "A3": TreeNode(
            id="A3",
            type=NodeType.ACTION,
            text_pl="ZWIĘKSZ czas docisku",
            text_en="INCREASE holding time",
            next_node="END_CHECK",
            area=ActionArea.PROCESS,
            effectiveness=2
        ),
        "Q4": TreeNode(
            id="Q4",
            type=NodeType.QUESTION,
            text_pl="Czy są problemy z rozformowaniem?",
            text_en="Are there demoulding problems?",
            yes_node="A4",
            no_node="A4"
        ),
        "A4": TreeNode(
            id="A4",
            type=NodeType.ACTION,
            text_pl="SPRAWDŹ kompleksowo",
            text_en="CHECK comprehensively",
            actions=[
                "Odpowietrzenie",
                "Wymiary wlewu/kanałów",
                "Stan granulatu",
                "Regulację temp. formy",
                "Usuń akumulacje materiału",
                "Stosunek ścianka/żebro (max 2/3!)",
                "Środek spieniający",
                "Materiał o niższym skurczu"
            ],
            next_node="END_CHECK",
            area=ActionArea.PROCESS
        ),
        "END_CHECK": TreeNode(
            id="END_CHECK",
            type=NodeType.END,
            text_pl="⚠️ WAŻNE! Po usunięciu zapadnięć SPRAWDŹ czy nie ma pustych przestrzeni (voids) WEWNĄTRZ detalu! (Przekrój detal i oceń wizualnie)",
            text_en="⚠️ IMPORTANT! After removing sink marks CHECK for voids INSIDE the part! (Cross-section and visually inspect)",
            warning="Wysokie ciśnienie docisku może zamienić zapadnięcia na voids wewnętrzne"
        )
    },
    priority_solutions=[
        {"priority": 1, "action": "Zwiększ ciśnienie docisku", "area": "process", "effectiveness": 3, "side_effects": "Możliwe wypływki, wyższe naprężenia"},
        {"priority": 2, "action": "Wydłuż czas docisku", "area": "process", "effectiveness": 2, "side_effects": "Dłuższy czas cyklu"},
        {"priority": 3, "action": "Obniż temp. formy w obszarze wady", "area": "process", "effectiveness": 2, "side_effects": "Problemy z jakością powierzchni"},
        {"priority": 4, "action": "Powiększ przekrój wlewu", "area": "mould", "effectiveness": 2, "side_effects": "Wymaga modyfikacji formy"},
        {"priority": 5, "action": "Stosunek żebro/ścianka max 2/3", "area": "design", "effectiveness": 3, "side_effects": "Wymaga przeprojektowania"},
        {"priority": 6, "action": "Usuń akumulacje materiału", "area": "design", "effectiveness": 3, "side_effects": "Wymaga przeprojektowania"}
    ],
    diagnostic_test={
        "name": "Gate Seal Test (Test zasklepienia wlewu)",
        "procedure": [
            "1. Waż detale przy różnych czasach docisku",
            "2. Zwiększaj czas co 0.5s",
            "3. Gdy waga przestaje rosnąć = wlew zasklepiony",
            "4. Optymalny czas = punkt zasklepienia + 10% marginesu"
        ]
    },
    design_rules=[
        "Stosunek grubości żebra do ścianki bazowej: max 2/3 (67%)",
        "Przykład: ścianka 3mm → żebro max 2mm"
    ],
    warnings=[
        "Po usunięciu zapadnięć sprawdź voids wewnątrz detalu!"
    ],
    related_defects=["D019"],
    keywords=["zapadnięcia", "sink marks", "grube sekcje", "żebra", "ciśnienie docisku", 
              "czas docisku", "skurcz", "poduszka stopu", "akumulacja materiału"]
)


# =============================================================================
# FC02: BURNT STREAKS (Smugi przypalenia) - D002
# =============================================================================

FC02_BURNT_STREAKS = DecisionTree(
    defect_id="D002",
    flowchart_id="FC02",
    name_en="Burnt Streaks",
    name_pl="Smugi przypalenia",
    severity="HIGH",
    category="streaks",
    physical_cause="""Smugi przypalenia są powodowane przez degradację termiczną stopu:
- Srebrne przebarwienie = skrócenie łańcucha molekularnego
- Brązowe przebarwienie = zmiana makromolekuł
Możliwe przyczyny: zbyt wysoka temperatura, zbyt długi czas w cylindrze, 
zbyt długie/gorące suszenie, wysoki udział regranulatu, zbyt wysokie ścinanie.""",
    symptoms=[
        "Smugi pojawiają się periodycznie",
        "Za wąskimi przekrojami (punkty ścinania) lub ostrymi krawędziami",
        "Temperatura stopu blisko górnej granicy",
        "Obniżenie prędkości wtrysku POPRAWIA wadę",
        "Obniżenie temperatury stopu POPRAWIA wadę",
        "Hot runner lub dysza zamykana w formie"
    ],
    start_node="Q1",
    nodes={
        "Q1": TreeNode(
            id="Q1",
            type=NodeType.QUESTION,
            text_pl="Czy temp. stopu jest w ZAKRESIE przetwórstwa dla materiału?",
            text_en="Is melt temp within PROCESSING RANGE for material?",
            yes_node="Q2",
            no_node="A1"
        ),
        "A1": TreeNode(
            id="A1",
            type=NodeType.ACTION,
            text_pl="OBNIŻ temperaturę cylindra",
            text_en="REDUCE barrel temperature",
            next_node="Q2",
            area=ActionArea.PROCESS,
            effectiveness=3
        ),
        "Q2": TreeNode(
            id="Q2",
            type=NodeType.QUESTION,
            text_pl="Czy regranulat jest w zakresie krytycznym? (>20% lub materiał wielokrotnie przetopiony)",
            text_en="Is regrind in critical range? (>20% or material reprocessed multiple times)",
            yes_node="A2",
            no_node="Q3"
        ),
        "A2": TreeNode(
            id="A2",
            type=NodeType.ACTION,
            text_pl="Zmniejsz udział regranulatu lub użyj maszyny o wyższej wydajności plastyfikacji",
            text_en="Reduce regrind ratio or use machine with higher plasticizing capacity",
            next_node="Q3",
            area=ActionArea.MATERIAL,
            effectiveness=2
        ),
        "Q3": TreeNode(
            id="Q3",
            type=NodeType.QUESTION,
            text_pl="Czy smugi znikają przy wtrysku 'w powietrze'?",
            text_en="Do streaks disappear during 'air shot'?",
            yes_node="A3_MOULD",
            no_node="A3_PLAST",
            note="TEST DIAGNOSTYCZNY: Wycofaj jednostkę od formy i wtryśnij w powietrze"
        ),
        "A3_MOULD": TreeNode(
            id="A3_MOULD",
            type=NodeType.ACTION,
            text_pl="Problem w FORMIE",
            text_en="Problem in MOULD",
            actions=[
                "Obniż prędkość wtrysku (profil wolno-szybko)",
                "Sprawdź hot runner",
                "Unikaj ostrych krawędzi w wlewie",
                "Projekt reologiczny (optymalizacja przepływu)"
            ],
            area=ActionArea.MOULD,
            effectiveness=2
        ),
        "A3_PLAST": TreeNode(
            id="A3_PLAST",
            type=NodeType.ACTION,
            text_pl="Problem w PLASTYFIKACJI",
            text_en="Problem in PLASTICIZING",
            actions=[
                "Sprawdź suszenie (UWAGA: przesuszenie też szkodzi!)",
                "Sprawdź czas przebywania",
                "Obniż obroty ślimaka",
                "Obniż przeciwciśnienie",
                "Użyj barwnika o wyższej stabilności termicznej"
            ],
            area=ActionArea.MACHINE,
            effectiveness=3,
            warning="Degradacja możliwa przez zbyt długie/gorące suszenie!"
        )
    },
    priority_solutions=[
        {"priority": 1, "action": "Obniż temp. stopu", "area": "process", "effectiveness": 3},
        {"priority": 2, "action": "Zmniejsz czas przebywania", "area": "process", "effectiveness": 3},
        {"priority": 3, "action": "Zmniejsz prędkość wtrysku (wolno-szybko)", "area": "process", "effectiveness": 2},
        {"priority": 4, "action": "Sprawdź hot runner", "area": "mould", "effectiveness": 2},
        {"priority": 5, "action": "Zmniejsz udział regranulatu", "area": "material", "effectiveness": 2}
    ],
    diagnostic_test={
        "name": "Wtrysk w powietrze (Air Shot Test)",
        "procedure": [
            "1. Wycofaj jednostkę wtryskową od formy",
            "2. Wtryśnij w powietrze",
            "3. Obserwuj strużkę:",
            "   - Smugi widoczne = problem w PLASTYFIKACJI",
            "   - Strużka czysta = problem w FORMIE (hot runner, wlew)"
        ]
    },
    design_rules=[
        "Maksymalne czasy przebywania: PE/PP 8-10min, PS/ABS 6-8min, PA 5-8min, PC 6-10min, POM 4-6min",
        "Wzór: Czas przebywania [s] = (Objętość kanału ślimaka × 0.8) / Objętość wtrysku × Czas cyklu"
    ],
    related_defects=["D003", "D020"],
    keywords=["przypalenie", "burnt", "degradacja", "temperatura", "czas przebywania", 
              "regranulat", "ścinanie", "hot runner"]
)


# =============================================================================
# FC03: MOISTURE STREAKS (Smugi wilgoci) - D003
# =============================================================================

# Parametry suszenia materiałów higroskopijnych
DRYING_PARAMETERS = {
    "PA6": {"temp_c": 80, "time_h": 4, "max_moisture_pct": 0.10},
    "PA66": {"temp_c": 80, "time_h": 4, "max_moisture_pct": 0.10},
    "PA66_GF": {"temp_c": 80, "time_h": 4, "max_moisture_pct": 0.15},
    "PC": {"temp_c": 120, "time_h": 4, "max_moisture_pct": 0.02},
    "PC_ABS": {"temp_c": 110, "time_h": 4, "max_moisture_pct": 0.03},
    "PBT": {"temp_c": 120, "time_h": 4, "max_moisture_pct": 0.04},
    "PET": {"temp_c": 140, "time_h": 4, "max_moisture_pct": 0.02},
    "PMMA": {"temp_c": 80, "time_h": 4, "max_moisture_pct": 0.05},
    "ABS": {"temp_c": 80, "time_h": 3, "max_moisture_pct": 0.10},
    "SAN": {"temp_c": 80, "time_h": 3, "max_moisture_pct": 0.10},
}

FC03_MOISTURE_STREAKS = DecisionTree(
    defect_id="D003",
    flowchart_id="FC03",
    name_en="Moisture Streaks",
    name_pl="Smugi wilgoci",
    severity="HIGH",
    category="streaks",
    physical_cause="""Podczas magazynowania lub przetwórstwa wilgoć jest absorbowana przez granulat,
tworząc parę wodną w stopie. Ze względu na profil prędkości na froncie przepływu,
pęcherzyki gazu są wypychane na powierzchnię stopu, deformowane przez poruszający się 
front i zamrażane na ścianie formy.""",
    symptoms=[
        "Materiał ma tendencję do absorpcji wilgoci (PA, ABS, PC, PMMA, PBT, SAN)",
        "Przy powolnym wtrysku 'w powietrze' widoczne pęcherzyki i/lub para",
        "Zestalony front przepływu częściowego pokazuje struktury kraterowe",
        "Smugi często srebrzyste, rozchodzące się od wlewu"
    ],
    start_node="Q1",
    nodes={
        "Q1": TreeNode(
            id="Q1",
            type=NodeType.QUESTION,
            text_pl="Czy FORMA jest odpowiednio sucha? (brak kondensacji na ściankach)",
            text_en="Is MOULD properly dry? (no condensation on walls)",
            yes_node="Q2",
            no_node="A1"
        ),
        "A1": TreeNode(
            id="A1",
            type=NodeType.ACTION,
            text_pl="Usuń problem z formą",
            text_en="Fix mould moisture problem",
            actions=[
                "Zastosuj izolację termiczną",
                "Usuń nieszczelności chłodzenia",
                "Sprawdź temp. medium vs punkt rosy powietrza"
            ],
            next_node="Q2",
            area=ActionArea.MOULD,
            effectiveness=3
        ),
        "Q2": TreeNode(
            id="Q2",
            type=NodeType.QUESTION,
            text_pl="Czy MATERIAŁ został odpowiednio wysuszony? (sprawdź wilgotność miernikiem!)",
            text_en="Was MATERIAL properly dried? (check moisture with meter!)",
            yes_node="Q3",
            no_node="A2",
            warning="90% SREBRNYCH SMUG = WILGOĆ! ZAWSZE sprawdź suszenie NAJPIERW!"
        ),
        "A2": TreeNode(
            id="A2",
            type=NodeType.ACTION,
            text_pl="WYSUSZ materiał wg zaleceń producenta!",
            text_en="DRY material per manufacturer recommendations!",
            actions=[
                "PA66: 80°C / 4h / max 0.10%",
                "PC: 120°C / 4h / max 0.02%",
                "ABS: 80°C / 3h / max 0.10%"
            ],
            next_node="Q3",
            area=ActionArea.MATERIAL,
            effectiveness=3,
            warning="UWAGA: Przesuszenie też jest szkodliwe (degradacja)!"
        ),
        "Q3": TreeNode(
            id="Q3",
            type=NodeType.QUESTION,
            text_pl="Czy materiał jest prawidłowo przechowywany i podawany?",
            text_en="Is material properly stored and fed?",
            yes_node="A4",
            no_node="A3"
        ),
        "A3": TreeNode(
            id="A3",
            type=NodeType.ACTION,
            text_pl="Popraw system podawania",
            text_en="Improve feeding system",
            actions=[
                "Podawaj BEZPOŚREDNIO z suszarni",
                "Użyj zamkniętego systemu",
                "Nie zostawiaj w leju na noc"
            ],
            next_node="A4",
            area=ActionArea.MATERIAL,
            effectiveness=3
        ),
        "A4": TreeNode(
            id="A4",
            type=NodeType.ACTION,
            text_pl="Zmień opakowanie materiału",
            text_en="Change material packaging",
            actions=[
                "Worki aluminizowane z osuszaczem",
                "Pojemniki hermetyczne",
                "Nie przechowuj otwartych worków"
            ],
            area=ActionArea.MATERIAL,
            effectiveness=2
        )
    },
    priority_solutions=[
        {"priority": 1, "action": "SPRAWDŹ SUSZENIE (90% przypadków!)", "area": "material", "effectiveness": 3, "critical": True},
        {"priority": 2, "action": "Usuń kondensację z formy", "area": "mould", "effectiveness": 3},
        {"priority": 3, "action": "Podawaj z suszarni w zamkniętym systemie", "area": "material", "effectiveness": 3},
        {"priority": 4, "action": "Zmień opakowanie na aluminizowane", "area": "material", "effectiveness": 2},
        {"priority": 5, "action": "Sprawdź szczelność systemu chłodzenia", "area": "mould", "effectiveness": 2}
    ],
    diagnostic_test={
        "name": "Wtrysk w powietrze (Air Shot Test)",
        "procedure": [
            "1. Wycofaj jednostkę wtryskową od formy",
            "2. Wtryśnij materiał 'w powietrze' (poza formę)",
            "3. Obserwuj strużkę stopu",
            "INTERPRETACJA:",
            "- Pęcherzyki, para, trzaski = WILGOĆ → Sprawdź/popraw suszenie",
            "- Brązowe przebarwienia = DEGRADACJA → Obniż temp., sprawdź czas przebywania",
            "- Czysta strużka = Problem w FORMIE → Sprawdź hot runner, wlew"
        ]
    },
    warnings=[
        "90% SREBRNYCH SMUG = WILGOĆ! ZAWSZE sprawdź suszenie NAJPIERW!",
        "Przesuszenie też jest szkodliwe - powoduje degradację!",
        "Dla PA/PC/ABS zawsze sprawdź wilgoć NAJPIERW"
    ],
    related_defects=["D002", "D005"],
    keywords=["wilgoć", "moisture", "suszenie", "drying", "srebrne smugi", "silver streaks",
              "higroskopijny", "PA", "PC", "ABS", "PMMA", "PBT", "kondensacja", "pęcherzyki"]
)


# =============================================================================
# FC04: COLOUR STREAKS (Smugi koloru) - D004
# =============================================================================

FC04_COLOUR_STREAKS = DecisionTree(
    defect_id="D004",
    flowchart_id="FC04",
    name_en="Colour Streaks",
    name_pl="Smugi koloru",
    severity="MEDIUM",
    category="streaks",
    physical_cause="""Smugi koloru są spowodowane przez niejednorodne rozprowadzenie pigmentu w stopie:
- Aglomeracje pigmentów
- Niekompatybilny masterbatch (różnica MFI)
- Niedostateczne mieszanie w plastyfikacji
- Niejednorodności temperatury""",
    symptoms=[
        "Smugi barwnika na powierzchni",
        "Nierównomierne zabarwienie",
        "Często przy zmianie kierunku przepływu",
        "Widoczne szczególnie przy jasnych kolorach",
        "Może towarzyszyć smugom przy wlewie"
    ],
    start_node="Q1",
    nodes={
        "Q1": TreeNode(
            id="Q1",
            type=NodeType.QUESTION,
            text_pl="Czy MFI masterbatcha jest ZGODNY z MFI tworzywa bazowego? (różnica max ±20%)",
            text_en="Is masterbatch MFI COMPATIBLE with base resin MFI? (max ±20% difference)",
            yes_node="Q2",
            no_node="A1",
            note="Masterbatch o WYŻSZYM MFI niż tworzywo = lepsze rozprowadzenie"
        ),
        "A1": TreeNode(
            id="A1",
            type=NodeType.ACTION,
            text_pl="Zmień masterbatch na zgodny MFI. Masterbatch o WYŻSZYM MFI niż tworzywo = lepsze rozprowadzenie",
            text_en="Change to MFI-compatible masterbatch. Higher MFI masterbatch = better dispersion",
            next_node="Q2",
            area=ActionArea.MATERIAL,
            effectiveness=3
        ),
        "Q2": TreeNode(
            id="Q2",
            type=NodeType.QUESTION,
            text_pl="Czy przeciwciśnienie jest wystarczające? (min. 50-100 bar dla dobrego mieszania)",
            text_en="Is backpressure sufficient? (min. 50-100 bar for good mixing)",
            yes_node="Q3",
            no_node="A2"
        ),
        "A2": TreeNode(
            id="A2",
            type=NodeType.ACTION,
            text_pl="Zwiększ przeciwciśnienie (lepsze mieszanie)",
            text_en="Increase backpressure (better mixing)",
            next_node="Q3",
            area=ActionArea.PROCESS,
            effectiveness=3
        ),
        "Q3": TreeNode(
            id="Q3",
            type=NodeType.QUESTION,
            text_pl="Czy ślimak ma elementy mieszające?",
            text_en="Does screw have mixing elements?",
            yes_node="A4",
            no_node="A3"
        ),
        "A3": TreeNode(
            id="A3",
            type=NodeType.ACTION,
            text_pl="Użyj ślimaka z sekcją mieszającą lub statycznego miksera",
            text_en="Use screw with mixing section or static mixer",
            next_node="A4",
            area=ActionArea.MACHINE,
            effectiveness=2
        ),
        "A4": TreeNode(
            id="A4",
            type=NodeType.ACTION,
            text_pl="Sprawdź dodatkowo",
            text_en="Check additionally",
            actions=[
                "Jednorodność temperatury cylindra",
                "Dawkowanie masterbatcha (gravimetryczne?)",
                "Jakość pigmentu (aglomeracje?)",
                "Suszenie masterbatcha (jeśli wymagane)",
                "Prędkość obrotowa ślimaka"
            ],
            area=ActionArea.PROCESS,
            effectiveness=2
        )
    },
    priority_solutions=[
        {"priority": 1, "action": "Sprawdź kompatybilność MFI masterbatcha", "area": "material", "effectiveness": 3},
        {"priority": 2, "action": "Zwiększ przeciwciśnienie", "area": "process", "effectiveness": 3},
        {"priority": 3, "action": "Użyj ślimaka z mieszaniem", "area": "machine", "effectiveness": 2},
        {"priority": 4, "action": "Sprawdź dawkowanie", "area": "process", "effectiveness": 2},
        {"priority": 5, "action": "Zwiększ prędkość obrotową ślimaka", "area": "process", "effectiveness": 1}
    ],
    design_rules=[
        "MFI masterbatcha powinien być RÓWNY lub WYŻSZY niż MFI tworzywa bazowego",
        "Przykład: tworzywo MFI=10 → masterbatch MFI=10-15"
    ],
    related_defects=["D003", "D017"],
    keywords=["kolor", "colour", "color", "pigment", "masterbatch", "MFI", "mieszanie", 
              "przeciwciśnienie", "smugi"]
)


# =============================================================================
# FC05: AIR STREAKS (Smugi powietrza) - D005
# =============================================================================

FC05_AIR_STREAKS = DecisionTree(
    defect_id="D005",
    flowchart_id="FC05",
    name_en="Air Streaks / Air Hooks",
    name_pl="Smugi powietrza",
    severity="MEDIUM",
    category="streaks",
    physical_cause="""Smugi powietrza powstają przez zamknięcie powietrza w stopie:
1. Przy wlewie (dekompresja): Zbyt duża dekompresja zasysa powietrze do dyszy
2. Przy żebrach/napisach (zamknięcie): Powietrze zamykane w ślepych kieszeniach,
   transportowane na powierzchnię przez front przepływu""",
    symptoms=[
        "Smugi rozchodzące się od wlewu (problem dekompresji)",
        "Smugi przy żebrach, napisach, bossach (zamknięcie)",
        "Kształt 'haczyków powietrznych' (air hooks)",
        "Różnią się od smug wilgoci - brak pęcherzyków przy wtrysku w powietrze"
    ],
    start_node="Q1",
    nodes={
        "Q1": TreeNode(
            id="Q1",
            type=NodeType.QUESTION,
            text_pl="Czy smugi są przy WLEWIE?",
            text_en="Are streaks at the GATE?",
            yes_node="A1_DECOMP",
            no_node="A2_VENT"
        ),
        "A1_DECOMP": TreeNode(
            id="A1_DECOMP",
            type=NodeType.ACTION,
            text_pl="Problem: DEKOMPRESJA. Zmniejsz lub zlikwiduj dekompresję",
            text_en="Problem: DECOMPRESSION. Reduce or eliminate decompression",
            actions=[
                "Dekompresja powinna być minimalna lub ZERO",
                "Jeśli konieczna: bardzo wolna, max 2-3mm",
                "Najlepiej: dysza zamykana zamiast dekompresji"
            ],
            next_node="Q2",
            area=ActionArea.PROCESS,
            effectiveness=3
        ),
        "A2_VENT": TreeNode(
            id="A2_VENT",
            type=NodeType.ACTION,
            text_pl="Problem: ZAMKNIĘCIE POWIETRZA przy żebrach. Popraw odpowietrzenie",
            text_en="Problem: AIR ENTRAPMENT at ribs. Improve venting",
            actions=[
                "Użyj odpowietrzających pinów",
                "Wkładki porowate",
                "Kanały odpowietrzające"
            ],
            next_node="Q2",
            area=ActionArea.MOULD,
            effectiveness=3
        ),
        "Q2": TreeNode(
            id="Q2",
            type=NodeType.QUESTION,
            text_pl="Czy problem nadal występuje?",
            text_en="Does problem still occur?",
            yes_node="A3",
            no_node="END_SUCCESS"
        ),
        "A3": TreeNode(
            id="A3",
            type=NodeType.ACTION,
            text_pl="Dodatkowe działania",
            text_en="Additional actions",
            actions=[
                "Obniż prędkość wtrysku (wolniejszy start)",
                "Sprawdź szczelność dyszy",
                "Sprawdź zużycie zaworu zwrotnego",
                "Zwiększ przeciwciśnienie",
                "Zmień profil prędkości na wolno-szybko"
            ],
            area=ActionArea.PROCESS,
            effectiveness=2
        ),
        "END_SUCCESS": TreeNode(
            id="END_SUCCESS",
            type=NodeType.END,
            text_pl="SUKCES - problem rozwiązany",
            text_en="SUCCESS - problem solved"
        )
    },
    priority_solutions=[
        {"priority": 1, "action": "Zmniejsz/zlikwiduj dekompresję", "area": "process", "effectiveness": 3},
        {"priority": 2, "action": "Popraw odpowietrzenie przy żebrach", "area": "mould", "effectiveness": 3},
        {"priority": 3, "action": "Obniż prędkość wtrysku", "area": "process", "effectiveness": 2},
        {"priority": 4, "action": "Zwiększ przeciwciśnienie", "area": "process", "effectiveness": 2},
        {"priority": 5, "action": "Sprawdź zawór zwrotny", "area": "machine", "effectiveness": 2}
    ],
    design_rules=[
        "Dekompresja: MINIMALNA, max 2-3mm, wolna prędkość",
        "Najlepiej dysza zamykana zamiast dekompresji"
    ],
    diagnostic_test={
        "name": "Rozróżnienie od smug wilgoci",
        "procedure": [
            "Air Streaks: Brak pęcherzyków przy wtrysku w powietrze, stała lokalizacja",
            "Moisture Streaks: Pęcherzyki/para przy wtrysku w powietrze, zmienna lokalizacja"
        ]
    },
    related_defects=["D003", "D019"],
    keywords=["powietrze", "air", "dekompresja", "żebra", "odpowietrzenie", "haczyki", 
              "air hooks", "smugi"]
)


# =============================================================================
# SŁOWNIK WSZYSTKICH DRZEW DECYZYJNYCH (ETAP 1)
# =============================================================================

DECISION_TREES_STAGE1 = {
    "D001": FC01_SINK_MARKS,
    "D002": FC02_BURNT_STREAKS,
    "D003": FC03_MOISTURE_STREAKS,
    "D004": FC04_COLOUR_STREAKS,
    "D005": FC05_AIR_STREAKS,
}

# Mapowanie flowchart_id -> defect_id
FLOWCHART_TO_DEFECT_STAGE1 = {
    "FC01": "D001",
    "FC02": "D002", 
    "FC03": "D003",
    "FC04": "D004",
    "FC05": "D005",
}


def get_decision_tree(defect_id: str) -> Optional[DecisionTree]:
    """Pobierz drzewo decyzyjne dla wady"""
    return DECISION_TREES_STAGE1.get(defect_id)


def get_tree_by_flowchart(flowchart_id: str) -> Optional[DecisionTree]:
    """Pobierz drzewo decyzyjne po ID flowchartu"""
    defect_id = FLOWCHART_TO_DEFECT_STAGE1.get(flowchart_id)
    if defect_id:
        return get_decision_tree(defect_id)
    return None


def traverse_tree(tree: DecisionTree, answers: Dict[str, bool]) -> List[TreeNode]:
    """
    Przejdź przez drzewo decyzyjne na podstawie odpowiedzi.
    
    Args:
        tree: Drzewo decyzyjne
        answers: Słownik odpowiedzi {node_id: True/False dla TAK/NIE}
    
    Returns:
        Lista odwiedzonych węzłów (ścieżka diagnostyczna)
    """
    path = []
    current_id = tree.start_node
    
    while current_id and current_id in tree.nodes:
        node = tree.nodes[current_id]
        path.append(node)
        
        if node.type == NodeType.END:
            break
        elif node.type == NodeType.QUESTION:
            answer = answers.get(node.id)
            if answer is None:
                break  # Brak odpowiedzi - zatrzymaj
            current_id = node.yes_node if answer else node.no_node
        elif node.type == NodeType.ACTION:
            current_id = node.next_node
        else:
            break
    
    return path


# =============================================================================
# FC06: GLASS FIBRE STREAKS (Smugi włókna szklanego) - D006
# =============================================================================

FC06_GLASS_FIBRE_STREAKS = DecisionTree(
    defect_id="D006",
    flowchart_id="FC06",
    name_en="Glass Fibre Streaks",
    name_pl="Smugi włókna szklanego",
    severity="MEDIUM",
    category="streaks",
    physical_cause="""Smugi włókna szklanego powstają przez orientację włókien i różnicę skurczu:
- Włókna orientują się w kierunku przepływu
- Różnica skurczu włókno:tworzywo = 1:200
- Przy niewystarczającym otuleniu włókna 'przebijają' przez powierzchnię
TEMPERATURA FORMY ma NAJWIĘKSZY wpływ!""",
    symptoms=[
        "Szorstka, matowa powierzchnia",
        "Widoczne włókna na powierzchni",
        "Szczególnie przy wlewie (wysoka orientacja)",
        "Przy zmianie kierunku przepływu",
        "Powierzchnia 'jak papier ścierny'"
    ],
    start_node="Q1",
    nodes={
        "Q1": TreeNode(
            id="Q1",
            type=NodeType.QUESTION,
            text_pl="Czy TEMPERATURA FORMY jest wysoka? (Wysoka temp. = lepsze otulenie włókien)",
            text_en="Is MOULD TEMPERATURE high? (High temp = better fibre coverage)",
            yes_node="Q2",
            no_node="A1",
            warning="TEMPERATURA FORMY ma NAJWIĘKSZY wpływ na smugi włókna!"
        ),
        "A1": TreeNode(
            id="A1",
            type=NodeType.ACTION,
            text_pl="ZWIĘKSZ temperaturę formy ZNACZĄCO!",
            text_en="INCREASE mould temperature SIGNIFICANTLY!",
            actions=[
                "PA66-GF: 80-100°C",
                "PBT-GF: 80-100°C",
                "PP-GF: 60-80°C",
                "⚠️ To ma NAJWIĘKSZY wpływ!"
            ],
            next_node="Q2",
            area=ActionArea.PROCESS,
            effectiveness=3,
            warning="Stop dłużej pozostaje płynny → lepiej otula włókna przed zamrożeniem"
        ),
        "Q2": TreeNode(
            id="Q2",
            type=NodeType.QUESTION,
            text_pl="Czy wlew jest w miejscu WIDOCZNYM?",
            text_en="Is gate in VISIBLE location?",
            yes_node="A2",
            no_node="A3"
        ),
        "A2": TreeNode(
            id="A2",
            type=NodeType.ACTION,
            text_pl="PRZENIEŚ wlew w miejsce niewidoczne",
            text_en="MOVE gate to non-visible location",
            next_node="A3",
            area=ActionArea.MOULD,
            effectiveness=3,
            warning="Smugi włókna są NAJTRUDNIEJSZE do wyeliminowania przy wlewie!"
        ),
        "A3": TreeNode(
            id="A3",
            type=NodeType.ACTION,
            text_pl="Dodatkowe działania",
            text_en="Additional actions",
            actions=[
                "Zwiększ temperaturę stopu",
                "Obniż prędkość wtrysku przy wlewie",
                "Powiększ wlew (niższe ścinanie)",
                "Rozważ materiał z KRÓTSZYM włóknem",
                "Poleruj formę (choć efekt ograniczony)"
            ],
            area=ActionArea.PROCESS,
            effectiveness=2,
            warning="Całkowite usunięcie smug włókna przy wlewie jest często NIEMOŻLIWE!"
        )
    },
    priority_solutions=[
        {"priority": 1, "action": "ZWIĘKSZ temp. formy znacząco", "area": "process", "effectiveness": 3, "critical": True},
        {"priority": 2, "action": "Przenieś wlew w niewidoczne miejsce", "area": "mould", "effectiveness": 3},
        {"priority": 3, "action": "Zwiększ temp. stopu", "area": "process", "effectiveness": 2},
        {"priority": 4, "action": "Materiał z krótszym włóknem", "area": "material", "effectiveness": 2},
        {"priority": 5, "action": "Powiększ wlew", "area": "mould", "effectiveness": 1}
    ],
    design_rules=[
        "Anizotropowy skurcz materiałów GF:",
        "- Skurcz równoległy do włókien: 0.2-0.5% (włókna hamują)",
        "- Skurcz prostopadły: 0.8-1.2% (normalny)",
        "Efekt: wypaczenia, różnice wymiarowe, naprężenia wewnętrzne"
    ],
    warnings=[
        "TEMPERATURA FORMY ma NAJWIĘKSZY wpływ!",
        "Całkowite usunięcie smug włókna przy wlewie często NIEMOŻLIWE!"
    ],
    related_defects=["D008", "D007"],
    keywords=["włókno szklane", "glass fibre", "GF", "szorstka powierzchnia", "orientacja",
              "temperatura formy", "anizotropowy skurcz"]
)


# =============================================================================
# FC07/FC08: GLOSS DIFFERENCES (Różnice połysku) - D007
# =============================================================================

FC07_FC08_GLOSS_DIFFERENCES = DecisionTree(
    defect_id="D007",
    flowchart_id="FC07_FC08",
    name_en="Gloss Differences",
    name_pl="Różnice połysku",
    severity="MEDIUM",
    category="surface_defects",
    physical_cause="""Różnice połysku powstają przez różne warunki kontaktu stopu ze ścianką formy:
- Różnice temperatury ścianki
- Różnice prędkości przepływu
- Różnice ciśnienia
- Rozciąganie już schłodzonych obszarów""",
    symptoms=[
        "Strefy matowe i błyszczące na jednym detalu",
        "Przy liniach łączenia",
        "Przy zmianach grubości ścianki",
        "W obszarach daleko od wlewu",
        "Przy żebrach (strona przeciwna)"
    ],
    start_node="Q1",
    nodes={
        "Q1": TreeNode(
            id="Q1",
            type=NodeType.QUESTION,
            text_pl="Czy TEMPERATURA FORMY jest jednorodna? (Różnica inlet/outlet max 5°C!)",
            text_en="Is MOULD TEMPERATURE uniform? (Inlet/outlet difference max 5°C!)",
            yes_node="Q2",
            no_node="A1"
        ),
        "A1": TreeNode(
            id="A1",
            type=NodeType.ACTION,
            text_pl="WYRÓWNAJ chłodzenie formy",
            text_en="BALANCE mould cooling",
            actions=[
                "Sprawdź przepływ medium",
                "Różnica inlet/outlet MAX 5°C",
                "Usuń zatory w kanałach",
                "Rozważ konformalne chłodzenie"
            ],
            next_node="Q2",
            area=ActionArea.MOULD,
            effectiveness=3
        ),
        "Q2": TreeNode(
            id="Q2",
            type=NodeType.QUESTION,
            text_pl="Czy ZWIĘKSZENIE temp. formy pomaga?",
            text_en="Does INCREASING mould temp help?",
            yes_node="A2",
            no_node="Q3"
        ),
        "A2": TreeNode(
            id="A2",
            type=NodeType.ACTION,
            text_pl="UTRZYMAJ wyższą temperaturę formy (lepszy kontakt stop-forma = jednorodny połysk)",
            text_en="MAINTAIN higher mould temperature (better melt-mould contact = uniform gloss)",
            next_node="Q3",
            area=ActionArea.PROCESS,
            effectiveness=3
        ),
        "Q3": TreeNode(
            id="Q3",
            type=NodeType.QUESTION,
            text_pl="Czy problem występuje przy WLEWIE?",
            text_en="Does problem occur at GATE?",
            yes_node="A3",
            no_node="Q4"
        ),
        "A3": TreeNode(
            id="A3",
            type=NodeType.ACTION,
            text_pl="Działania przy wlewie",
            text_en="Gate area actions",
            actions=[
                "Powiększ wlew",
                "Profil wolno-szybko",
                "Zwiększ temp. stopu"
            ],
            next_node="A5",
            area=ActionArea.MOULD,
            effectiveness=2
        ),
        "Q4": TreeNode(
            id="Q4",
            type=NodeType.QUESTION,
            text_pl="Czy problem występuje przy LINIACH ŁĄCZENIA?",
            text_en="Does problem occur at WELD LINES?",
            yes_node="A4",
            no_node="A5"
        ),
        "A4": TreeNode(
            id="A4",
            type=NodeType.ACTION,
            text_pl="Działania przy liniach łączenia",
            text_en="Weld line area actions",
            actions=[
                "Zwiększ temp. formy (ZNACZĄCO)",
                "Popraw odpowietrzenie"
            ],
            next_node="A5",
            area=ActionArea.PROCESS,
            effectiveness=3
        ),
        "A5": TreeNode(
            id="A5",
            type=NodeType.ACTION,
            text_pl="Działania końcowe",
            text_en="Final actions",
            actions=[
                "Zwiększ prędkość wtrysku",
                "Zwiększ ciśnienie docisku",
                "Sprawdź stan powierzchni formy",
                "Wyrównaj grubość ścianek (design)",
                "Tekstura formy musi być jednorodna"
            ],
            area=ActionArea.PROCESS,
            effectiveness=2
        )
    },
    priority_solutions=[
        {"priority": 1, "action": "Wyrównaj chłodzenie formy", "area": "mould", "effectiveness": 3},
        {"priority": 2, "action": "Zwiększ temp. formy", "area": "process", "effectiveness": 3},
        {"priority": 3, "action": "Powiększ wlew", "area": "mould", "effectiveness": 2},
        {"priority": 4, "action": "Zwiększ prędkość wtrysku", "area": "process", "effectiveness": 2},
        {"priority": 5, "action": "Zwiększ ciśnienie docisku", "area": "process", "effectiveness": 1}
    ],
    design_rules=[
        "Różnica temperatury inlet/outlet medium chłodzącego MAX 5°C",
        "Przyczyny wg lokalizacji:",
        "- Przy wlewie: szybkie zamrożenie, orientacja → powiększ wlew",
        "- Przy linii łączenia: słaby kontakt frontów → ↑ temp. formy",
        "- Daleko od wlewu: spadek ciśnienia → ↑ ciśnienie docisku",
        "- Przy żebrach: różnica skurczu → zmniejsz żebro, ↑ chłodzenie"
    ],
    related_defects=["D008", "D006"],
    keywords=["połysk", "gloss", "matowe", "błyszczące", "chłodzenie", "temperatura formy",
              "jednorodność", "linie łączenia"]
)


# =============================================================================
# FC09: WELD LINES (Linie łączenia) - D008
# =============================================================================

# Wytrzymałość linii łączenia dla różnych materiałów
WELD_LINE_STRENGTH = {
    "PP": {"strength_pct": "70-90%", "notes": "Dobra wytrzymałość"},
    "ABS": {"strength_pct": "60-80%", "notes": "Średnia"},
    "PC": {"strength_pct": "70-85%", "notes": "Dobra"},
    "PA6": {"strength_pct": "50-70%", "notes": "Słabsza"},
    "PA66_GF30": {"strength_pct": "40-60%", "notes": "BARDZO SŁABA - włókna nie przechodzą!"},
}

FC09_WELD_LINES = DecisionTree(
    defect_id="D008",
    flowchart_id="FC09",
    name_en="Weld Lines",
    name_pl="Linie łączenia",
    severity="HIGH",
    category="flow_defects",
    physical_cause="""Linie łączenia powstają gdy dwa lub więcej strumieni stopu się spotykają.
Zaokrąglone fronty przepływu są spłaszczane i łączone przy kontakcie.
Jeśli temperatura i ciśnienie nie są wystarczająco wysokie, narożniki frontów 
nie rozwiną się w pełni, tworząc karb i słaby punkt mechaniczny.
TYLKO wysoka temperatura formy daje ZNACZĄCY efekt!""",
    symptoms=[
        "Linia widoczna gdzie łączą się strumienie stopu",
        "Karby szczególnie widoczne na ciemnych/transparentnych częściach",
        "Gładkie, wysoko wypolerowane powierzchnie pokazują wadę wyraźniej",
        "Przy pigmentach metalicznych - wyraźna zmiana koloru",
        "Niższa wytrzymałość mechaniczna w miejscu linii"
    ],
    start_node="Q1",
    nodes={
        "Q1": TreeNode(
            id="Q1",
            type=NodeType.QUESTION,
            text_pl="Czy temperatura formy jest MAKSYMALNA dla danego materiału?",
            text_en="Is mould temperature MAXIMUM for material?",
            yes_node="Q2",
            no_node="A1",
            warning="TYLKO wysoka temp. formy daje ZNACZĄCY efekt! +1°C = ~+2% czasu cyklu"
        ),
        "A1": TreeNode(
            id="A1",
            type=NodeType.ACTION,
            text_pl="ZWIĘKSZ temperaturę formy! ⚠️ To jedyne działanie o ZNACZĄCYM wpływie!",
            text_en="INCREASE mould temperature! ⚠️ This is the ONLY action with SIGNIFICANT impact!",
            actions=[
                "PP: 60-80°C",
                "ABS: 60-80°C",
                "PC: 80-120°C",
                "PA: 80-100°C"
            ],
            next_node="Q2",
            area=ActionArea.PROCESS,
            effectiveness=3,
            warning="Uwaga: +1°C = ~+2% czasu cyklu"
        ),
        "Q2": TreeNode(
            id="Q2",
            type=NodeType.QUESTION,
            text_pl="Czy jest możliwość zmiany pozycji wlewu?",
            text_en="Is it possible to change gate position?",
            yes_node="A2",
            no_node="Q3"
        ),
        "A2": TreeNode(
            id="A2",
            type=NodeType.ACTION,
            text_pl="PRZENIEŚ wlew aby linia była w mniej widocznym miejscu",
            text_en="MOVE gate so weld line is in less visible location",
            next_node="Q3",
            area=ActionArea.MOULD,
            effectiveness=3
        ),
        "Q3": TreeNode(
            id="Q3",
            type=NodeType.QUESTION,
            text_pl="Czy można zwiększyć przekrój wlewu?",
            text_en="Can gate cross-section be increased?",
            yes_node="A3",
            no_node="A4"
        ),
        "A3": TreeNode(
            id="A3",
            type=NodeType.ACTION,
            text_pl="POWIĘKSZ przekrój wlewu (lepsza kompensacja ciśnienia przy łączeniu)",
            text_en="INCREASE gate cross-section (better pressure compensation at junction)",
            next_node="A4",
            area=ActionArea.MOULD,
            effectiveness=2
        ),
        "A4": TreeNode(
            id="A4",
            type=NodeType.ACTION,
            text_pl="Działania o MAŁYM wpływie",
            text_en="Actions with SMALL impact",
            actions=[
                "Popraw odpowietrzenie przy linii łączenia",
                "Zwiększ prędkość wtrysku",
                "Zwiększ ciśnienie wtrysku",
                "Zwiększ temperaturę stopu"
            ],
            area=ActionArea.PROCESS,
            effectiveness=1,
            note="Te działania mają MAŁY wpływ w porównaniu do temperatury formy!"
        )
    },
    priority_solutions=[
        {"priority": 1, "action": "ZWIĘKSZ temp. formy", "area": "process", "effectiveness": 3, "critical": True},
        {"priority": 2, "action": "Przenieś wlew", "area": "mould", "effectiveness": 3},
        {"priority": 3, "action": "Powiększ przekrój wlewu", "area": "mould", "effectiveness": 2},
        {"priority": 4, "action": "Popraw odpowietrzenie", "area": "mould", "effectiveness": 1},
        {"priority": 5, "action": "Zwiększ prędkość wtrysku", "area": "process", "effectiveness": 1}
    ],
    design_rules=[
        "Wytrzymałość linii łączenia vs materiał bazowy:",
        "PP: 70-90%, ABS: 60-80%, PC: 70-85%, PA6: 50-70%",
        "PA66-GF30: 40-60% (włókna NIE przechodzą przez linię!)",
        "⚠️ Dla materiałów z włóknem - linia jest BARDZO SŁABA!"
    ],
    warnings=[
        "TYLKO wysoka temperatura formy daje ZNACZĄCY efekt!",
        "+1°C temperatury formy = ~+2% dłuższy czas cyklu",
        "Dla GF: włókna orientują się równolegle do linii i NIE przechodzą!",
        "Pigmenty metaliczne: silna orientacja = wyraźna zmiana koloru"
    ],
    related_defects=["D007", "D009"],
    keywords=["weld line", "linia łączenia", "linia zgrzewu", "temperatura formy",
              "front przepływu", "pigmenty metaliczne", "wytrzymałość", "włókno szklane"]
)


# =============================================================================
# FC10: JETTING (Strumień swobodny) - D009
# =============================================================================

FC10_JETTING = DecisionTree(
    defect_id="D009",
    flowchart_id="FC10",
    name_en="Jetting",
    name_pl="Strumień swobodny",
    severity="MEDIUM",
    category="flow_defects",
    physical_cause="""Jetting występuje gdy stop nie rozwija frontalnego przepływu przy wejściu do gniazda:
- Strumień 'wystrzeliwuje' z wlewu jak z węża
- Niekontrolowane ruchy strumienia
- Zamrożenie strumienia przed kontaktem ze ścianką
- Następny materiał przepływa wokół zamrożonego strumienia""",
    symptoms=[
        "Wzór 'wężyka' lub 'sznurka' na powierzchni",
        "Fałdy, zagięcia",
        "Widoczne ślady strumienia",
        "Różnice koloru/połysku wzdłuż ścieżki",
        "Szczególnie przy wlewie punktowym do otwartej przestrzeni"
    ],
    start_node="Q1",
    nodes={
        "Q1": TreeNode(
            id="Q1",
            type=NodeType.QUESTION,
            text_pl="Czy PRĘDKOŚĆ WTRYSKU jest dostosowana? (Jetting = za szybko przez wlew!)",
            text_en="Is INJECTION SPEED adjusted? (Jetting = too fast through gate!)",
            yes_node="Q2",
            no_node="A1"
        ),
        "A1": TreeNode(
            id="A1",
            type=NodeType.ACTION,
            text_pl="Użyj profilu WOLNO-SZYBKO",
            text_en="Use SLOW-FAST profile",
            actions=[
                "Faza 1: WOLNO przez wlew (rozwinięcie frontu)",
                "Faza 2: SZYBKO napełnianie (normalna prędkość)"
            ],
            next_node="Q2",
            area=ActionArea.PROCESS,
            effectiveness=3
        ),
        "Q2": TreeNode(
            id="Q2",
            type=NodeType.QUESTION,
            text_pl="Czy konstrukcja WLEWU jest odpowiednia?",
            text_en="Is GATE design appropriate?",
            yes_node="A3",
            no_node="A2"
        ),
        "A2": TreeNode(
            id="A2",
            type=NodeType.ACTION,
            text_pl="ZMIEŃ konstrukcję wlewu",
            text_en="CHANGE gate design",
            actions=[
                "Zamiast wlewu PUNKTOWEGO:",
                "• Wlew WACHLARZOWY (fan gate)",
                "• Wlew FILMOWY (film gate)",
                "• Wlew UKOŚNY (do ścianki)",
                "• Wlew PODMORSKI (submarine)",
                "⚠️ Wlew powinien kierować strumień NA ŚCIANKĘ, nie w przestrzeń!"
            ],
            next_node="A3",
            area=ActionArea.MOULD,
            effectiveness=3
        ),
        "A3": TreeNode(
            id="A3",
            type=NodeType.ACTION,
            text_pl="Dodatkowe działania",
            text_en="Additional actions",
            actions=[
                "Powiększ przekrój wlewu",
                "Zwiększ temperaturę stopu",
                "Zwiększ temperaturę formy",
                "Sprawdź kierunek strumienia z wlewu",
                "Dodaj 'uderzacz' (flow deflector)"
            ],
            area=ActionArea.PROCESS,
            effectiveness=2
        )
    },
    priority_solutions=[
        {"priority": 1, "action": "Profil WOLNO-SZYBKO", "area": "process", "effectiveness": 3},
        {"priority": 2, "action": "Zmień typ wlewu na ukośny/wachlarzowy", "area": "mould", "effectiveness": 3},
        {"priority": 3, "action": "Powiększ wlew", "area": "mould", "effectiveness": 2},
        {"priority": 4, "action": "Zwiększ temp. stopu", "area": "process", "effectiveness": 2},
        {"priority": 5, "action": "Dodaj uderzacz", "area": "mould", "effectiveness": 2}
    ],
    design_rules=[
        "Profil WOLNO-SZYBKO: ~30% prędkości przez wlew, potem 100%",
        "Wlewy POWODUJĄCE jetting: punktowy do przestrzeni",
        "Wlewy ZAPOBIEGAJĄCE jetting: ukośny do ścianki, wachlarzowy, filmowy"
    ],
    related_defects=["D008", "D011"],
    keywords=["jetting", "wężyk", "strumień", "prędkość wtrysku", "profil wolno-szybko",
              "wlew", "fałdy"]
)


# =============================================================================
# SŁOWNIK DRZEW DECYZYJNYCH (ETAP 2)
# =============================================================================

DECISION_TREES_STAGE2 = {
    "D006": FC06_GLASS_FIBRE_STREAKS,
    "D007": FC07_FC08_GLOSS_DIFFERENCES,
    "D008": FC09_WELD_LINES,
    "D009": FC10_JETTING,
}

FLOWCHART_TO_DEFECT_STAGE2 = {
    "FC06": "D006",
    "FC07": "D007",
    "FC08": "D007",  # FC07 i FC08 to ten sam defekt D007
    "FC09": "D008",
    "FC10": "D009",
}


# =============================================================================
# FC11: DIESEL EFFECT (Efekt diesla) - D010
# =============================================================================

# Głębokości kanałów odpowietrzających
VENTING_DEPTH_MM = {
    "PE": {"depth": "0.02-0.03", "width": "5-10"},
    "PP": {"depth": "0.02-0.03", "width": "5-10"},
    "PS": {"depth": "0.02-0.03", "width": "5-10"},
    "ABS": {"depth": "0.02-0.03", "width": "5-10"},
    "PA": {"depth": "0.01-0.02", "width": "5-10", "note": "Niska lepkość - płytsze!"},
    "PC": {"depth": "0.02-0.03", "width": "5-10"},
    "POM": {"depth": "0.01-0.02", "width": "5-10", "note": "Niska lepkość - płytsze!"},
    "TPE": {"depth": "0.01-0.02", "width": "5-10", "note": "Elastyczne - płytsze"},
}

FC11_DIESEL_EFFECT = DecisionTree(
    defect_id="D010",
    flowchart_id="FC11",
    name_en="Diesel Effect / Burns",
    name_pl="Efekt diesla / Przypalenia",
    severity="CRITICAL",
    category="venting_defects",
    physical_cause="""Efekt diesla to CZYSTY PROBLEM ODPOWIETRZENIA!
Powietrze nie może uciec → jest sprężane adiabatycznie → nagrzewa się do >400°C → przypala tworzywo.
Agresywne produkty rozkładu mogą USZKODZIĆ powierzchnię formy!""",
    symptoms=[
        "Przypalenia (brązowe/czarne) na końcach przepływu",
        "Przypalenia przy ślepych kieszeniach, żebrach, bossach",
        "Przypalenia gdzie łączą się fronty przepływu",
        "Uszkodzenia (korozja) powierzchni formy",
        "Problem nasila się przy wyższej prędkości wtrysku"
    ],
    start_node="Q1",
    nodes={
        "Q1": TreeNode(
            id="Q1",
            type=NodeType.QUESTION,
            text_pl="Czy wada występuje w sposób CIĄGŁY w produkcji seryjnej?",
            text_en="Does defect occur CONTINUOUSLY in production?",
            yes_node="Q2",
            no_node="A1"
        ),
        "A1": TreeNode(
            id="A1",
            type=NodeType.ACTION,
            text_pl="WYCZYŚĆ kanały odpowietrzające (zanieczyszczenia blokują odpowietrzenie)",
            text_en="CLEAN venting channels (contamination blocks venting)",
            next_node="Q2",
            area=ActionArea.MOULD,
            effectiveness=3
        ),
        "Q2": TreeNode(
            id="Q2",
            type=NodeType.QUESTION,
            text_pl="Czy OBNIŻENIE siły zwarcia pomaga? (Niższa siła = więcej powietrza ucieknie)",
            text_en="Does REDUCING clamping force help? (Lower force = more air escapes)",
            yes_node="A2",
            no_node="A3"
        ),
        "A2": TreeNode(
            id="A2",
            type=NodeType.ACTION,
            text_pl="UTRZYMAJ niższą siłę zwarcia (⚠️ Min SF=1.2 dla wypływek!)",
            text_en="MAINTAIN lower clamping force (⚠️ Min SF=1.2 for flash!)",
            next_node="END_SUCCESS",
            area=ActionArea.MACHINE,
            effectiveness=3
        ),
        "A3": TreeNode(
            id="A3",
            type=NodeType.ACTION,
            text_pl="KONIECZNE modyfikacje formy",
            text_en="NECESSARY mould modifications",
            actions=[
                "Obniż prędkość wtrysku",
                "DODAJ lub POGŁĘB kanały odpowietrzające:",
                "  • PE/PP: 0.02-0.03mm",
                "  • PS/ABS: 0.02-0.03mm",
                "  • PA: 0.01-0.02mm (niska lepkość!)",
                "  • PC: 0.02-0.03mm",
                "  • POM: 0.01-0.02mm (niska lepkość!)",
                "Użyj odpowietrzających wkładek (spiekane metale)",
                "Przenieś wlew (zmień schemat napełniania)",
                "Przesuń linię podziału"
            ],
            next_node="END_SUCCESS",
            area=ActionArea.MOULD,
            effectiveness=3,
            warning="Za głębokie kanały = wypływki!"
        ),
        "END_SUCCESS": TreeNode(
            id="END_SUCCESS",
            type=NodeType.END,
            text_pl="SUKCES. ⚠️ SPRAWDŹ powierzchnię formy! Produkty rozkładu mogą spowodować korozję.",
            text_en="SUCCESS. ⚠️ CHECK mould surface! Decomposition products may cause corrosion."
        )
    },
    priority_solutions=[
        {"priority": 1, "action": "Wyczyść kanały odpowietrzające", "area": "mould", "effectiveness": 3},
        {"priority": 2, "action": "Obniż siłę zwarcia (do SF 1.2)", "area": "machine", "effectiveness": 3},
        {"priority": 3, "action": "Obniż prędkość wtrysku", "area": "process", "effectiveness": 3},
        {"priority": 4, "action": "Dodaj/pogłęb kanały odpowietrzające", "area": "mould", "effectiveness": 3},
        {"priority": 5, "action": "Użyj wkładek odpowietrzających", "area": "mould", "effectiveness": 3},
        {"priority": 6, "action": "Przenieś wlew", "area": "mould", "effectiveness": 2}
    ],
    design_rules=[
        "Typowe miejsca efektu diesla: ślepe kieszenie, końce żeber, połączenie frontów, koniec przepływu",
        "Głębokość kanałów: PA/POM 0.01-0.02mm (niska lepkość!), pozostałe 0.02-0.03mm",
        "⚠️ Za głębokie kanały = wypływki!"
    ],
    warnings=[
        "Efekt diesla to CZYSTY PROBLEM ODPOWIETRZENIA!",
        "Agresywne produkty rozkładu mogą USZKODZIĆ powierzchnię formy!",
        "Za głębokie kanały = wypływki!"
    ],
    related_defects=["D013", "D008"],
    keywords=["diesel effect", "przypalenie", "burn", "odpowietrzenie", "venting",
              "siła zwarcia", "kanały odpowietrzające", "ślepe kieszenie", "wkładki odpowietrzające"]
)


# =============================================================================
# FC12: RECORD GROOVES (Efekt płyty gramofonowej) - D011
# =============================================================================

FC12_RECORD_GROOVES = DecisionTree(
    defect_id="D011",
    flowchart_id="FC12",
    name_en="Record Grooves Effect",
    name_pl="Efekt płyty gramofonowej",
    severity="MEDIUM",
    category="surface_defects",
    physical_cause="""Efekt płyty gramofonowej powstaje gdy zamrożony front przepływu utrudnia kontakt stopu ze ścianką:
- Front przepływu zamraża się przedwcześnie
- Skóra zewnętrzna nie tworzy gładkiego kontaktu
- Kolejne warstwy stopu odkładają się falami
- Efekt 'koncentrycznych pierścieni'""",
    symptoms=[
        "Koncentryczne pierścienie przy wlewie",
        "Równoległe znaczenia na końcu przepływu",
        "Wzór przypominający rowki płyty winylowej",
        "Powierzchnia falista w mikroskali",
        "Widoczne szczególnie na wysokim połysku"
    ],
    start_node="Q1",
    nodes={
        "Q1": TreeNode(
            id="Q1",
            type=NodeType.QUESTION,
            text_pl="Czy PRĘDKOŚĆ WTRYSKU jest wystarczająca? (Niska = więcej czasu na zamrożenie)",
            text_en="Is INJECTION SPEED sufficient? (Low = more time to freeze)",
            yes_node="Q2",
            no_node="A1"
        ),
        "A1": TreeNode(
            id="A1",
            type=NodeType.ACTION,
            text_pl="ZWIĘKSZ prędkość wtrysku (szybszy wtrysk = mniej czasu na przedwczesne zamrożenie)",
            text_en="INCREASE injection speed (faster = less time for premature freezing)",
            next_node="Q2",
            area=ActionArea.PROCESS,
            effectiveness=3
        ),
        "Q2": TreeNode(
            id="Q2",
            type=NodeType.QUESTION,
            text_pl="Czy TEMPERATURA STOPU jest optymalna?",
            text_en="Is MELT TEMPERATURE optimal?",
            yes_node="Q3",
            no_node="A2"
        ),
        "A2": TreeNode(
            id="A2",
            type=NodeType.ACTION,
            text_pl="ZWIĘKSZ temperaturę stopu (wyższa = lepsza płynność = lepszy kontakt z formą)",
            text_en="INCREASE melt temperature (higher = better fluidity = better mould contact)",
            next_node="Q3",
            area=ActionArea.PROCESS,
            effectiveness=3
        ),
        "Q3": TreeNode(
            id="Q3",
            type=NodeType.QUESTION,
            text_pl="Czy TEMPERATURA FORMY jest optymalna?",
            text_en="Is MOULD TEMPERATURE optimal?",
            yes_node="A4",
            no_node="A3"
        ),
        "A3": TreeNode(
            id="A3",
            type=NodeType.ACTION,
            text_pl="ZWIĘKSZ temperaturę formy (wolniejsze chłodzenie = front nie zamraża się przedwcześnie)",
            text_en="INCREASE mould temperature (slower cooling = front doesn't freeze prematurely)",
            next_node="A4",
            area=ActionArea.PROCESS,
            effectiveness=2
        ),
        "A4": TreeNode(
            id="A4",
            type=NodeType.ACTION,
            text_pl="Działania dodatkowe",
            text_en="Additional actions",
            actions=[
                "Powiększ przekrój wlewu",
                "Zmień pozycję wlewu",
                "Zwiększ ciśnienie wtrysku",
                "Rozważ materiał o wyższym MFI"
            ],
            area=ActionArea.MOULD,
            effectiveness=2
        )
    },
    priority_solutions=[
        {"priority": 1, "action": "Zwiększ prędkość wtrysku", "area": "process", "effectiveness": 3},
        {"priority": 2, "action": "Zwiększ temp. stopu", "area": "process", "effectiveness": 3},
        {"priority": 3, "action": "Zwiększ temp. formy", "area": "process", "effectiveness": 2},
        {"priority": 4, "action": "Powiększ wlew", "area": "mould", "effectiveness": 2},
        {"priority": 5, "action": "Materiał o wyższym MFI", "area": "material", "effectiveness": 1}
    ],
    design_rules=[
        "Różnica vs Jetting:",
        "- Record grooves: koncentryczne pierścienie (zamrożenie frontu)",
        "- Jetting: wężyk (strumień swobodny)"
    ],
    related_defects=["D009", "D007"],
    keywords=["record grooves", "płyta gramofonowa", "pierścienie", "koncentryczne",
              "prędkość wtrysku", "zamrożenie frontu"]
)


# =============================================================================
# FC13: STRESS WHITENING / CRACKS (Bielenie/pęknięcia naprężeniowe) - D012
# =============================================================================

# Wrażliwość materiałów na ESC
ESC_SENSITIVITY = {
    "PC": {"level": "HIGH", "agents": ["aceton", "benzen", "ługi"]},
    "PMMA": {"level": "HIGH", "agents": ["alkohole", "estry"]},
    "ABS": {"level": "MEDIUM", "agents": ["ketony", "estry"]},
    "PS": {"level": "MEDIUM", "agents": ["węglowodory"]},
    "PA": {"level": "LOW", "agents": ["kwasy", "chlorki"]},
}

FC13_STRESS_WHITENING = DecisionTree(
    defect_id="D012",
    flowchart_id="FC13",
    name_en="Stress Whitening / Stress Cracks",
    name_pl="Bielenie / Pęknięcia naprężeniowe",
    severity="HIGH",
    category="stress_defects",
    physical_cause="""Bielenie i pęknięcia naprężeniowe powstają gdy przekroczona jest maksymalna deformacja tworzywa:
- Naprężenia chłodzenia (różne szybkości chłodzenia)
- Naprężenia przepływowe (orientacja cząsteczek)
- Naprężenia rozprężania (przy rozformowaniu z ciśnieniem resztkowym)""",
    symptoms=[
        "Białe plamy przy rozformowaniu",
        "Pęknięcia przy ostrych krawędziach",
        "Pęknięcia przy zawiasach integralnych",
        "Crazing (mikrospękania) na powierzchni",
        "Pęknięcia po czasie (ESC)"
    ],
    start_node="Q1",
    nodes={
        "Q1": TreeNode(
            id="Q1",
            type=NodeType.QUESTION,
            text_pl="Czy rozformowanie jest BEZ CIŚNIENIA RESZTKOWEGO? (Detal powinien być 'luźny' w formie)",
            text_en="Is demoulding WITHOUT RESIDUAL PRESSURE? (Part should be 'loose' in mould)",
            yes_node="Q2",
            no_node="A1"
        ),
        "A1": TreeNode(
            id="A1",
            type=NodeType.ACTION,
            text_pl="ZWIĘKSZ czas chłodzenia",
            text_en="INCREASE cooling time",
            actions=[
                "Detal musi stygnąć do momentu gdy:",
                "• Skurcz odciągnie od rdzenia",
                "• Ciśnienie wewnętrzne = 0",
                "⚠️ Rozformowanie z ciśnieniem = GWARANCJA naprężeń!"
            ],
            next_node="Q2",
            area=ActionArea.PROCESS,
            effectiveness=3
        ),
        "Q2": TreeNode(
            id="Q2",
            type=NodeType.QUESTION,
            text_pl="Czy problem dotyczy ZAWIASÓW integralnych?",
            text_en="Does problem concern LIVING HINGES?",
            yes_node="A2",
            no_node="A3"
        ),
        "A2": TreeNode(
            id="A2",
            type=NodeType.ACTION,
            text_pl="Zawiasy integralne - ZGINAJ w CIEPŁYM stanie!",
            text_en="Living hinges - BEND while WARM!",
            actions=[
                "Zginaj tuż po rozformowaniu",
                "Zimny zawias = pęknie!",
                "Materiały na zawiasy:",
                "• PP (najlepszy - miliony cykli)",
                "• PE (dobry)",
                "• PA (z ograniczeniami - wilgoć!)",
                "• PC, PMMA, ABS - NIE nadają się!"
            ],
            next_node="A3",
            area=ActionArea.PROCESS,
            effectiveness=3,
            warning="Zimny zawias = pęknie!"
        ),
        "A3": TreeNode(
            id="A3",
            type=NodeType.ACTION,
            text_pl="Działania konstrukcyjne i procesowe",
            text_en="Design and process actions",
            actions=[
                "DESIGN:",
                "• Zaokrąglij ostre krawędzie (min R=0.5mm)",
                "• Unikaj gwałtownych zmian grubości",
                "• Zwiększ promienie zaokrągleń",
                "PROCESS:",
                "• Obniż ciśnienie docisku",
                "• Skróć czas docisku",
                "• Obniż temperaturę stopu",
                "POST-PROCESSING:",
                "• Wygrzewanie (annealing) dla PC, PMMA",
                "• Unikaj kontaktu z rozpuszczalnikami!"
            ],
            area=ActionArea.DESIGN,
            effectiveness=3
        )
    },
    priority_solutions=[
        {"priority": 1, "action": "Rozformowanie BEZ ciśnienia resztkowego", "area": "process", "effectiveness": 3},
        {"priority": 2, "action": "Zginanie zawiasów w ciepłym stanie", "area": "process", "effectiveness": 3},
        {"priority": 3, "action": "Zaokrąglij krawędzie (min R=0.5mm)", "area": "design", "effectiveness": 3},
        {"priority": 4, "action": "Obniż ciśnienie docisku", "area": "process", "effectiveness": 2},
        {"priority": 5, "action": "Wygrzewanie (annealing)", "area": "process", "effectiveness": 2}
    ],
    warnings=[
        "⚠️ ESC: Agresywne substancje (ługi, oleje, smary) mogą powodować pęknięcia nawet po długim czasie!",
        "Rozformowanie z ciśnieniem resztkowym = GWARANCJA naprężeń!",
        "Zimny zawias = pęknie!"
    ],
    related_defects=["D016", "D001"],
    keywords=["stress", "naprężenia", "bielenie", "whitening", "pęknięcia", "cracks",
              "crazing", "zawias", "living hinge", "rozformowanie", "ESC"]
)


# =============================================================================
# FC14: SHORT SHOTS (Niedolewy) - D013
# =============================================================================

FC14_SHORT_SHOTS = DecisionTree(
    defect_id="D013",
    flowchart_id="FC14",
    name_en="Short Shots",
    name_pl="Niedolewy",
    severity="CRITICAL",
    category="filling_defects",
    physical_cause="""Detale z niekompletnie rozwiniętymi profilami zewnętrznymi. Główne przyczyny:
1. Zbyt mała objętość wtryskiwanego tworzywa (za mały shot)
2. Przepływ stopu utrudniony przez problemy z odpowietrzaniem
3. Ciśnienie wtrysku niewystarczające
4. Przedwczesne zamrożenie przekroju""",
    symptoms=[
        "Niekompletne napełnienie gniazda",
        "Brakujące fragmenty detalu",
        "Problem daleko od wlewu przy długich drogach przepływu",
        "Problem na cienkich ściankach (np. żebra)"
    ],
    start_node="Q1",
    nodes={
        "Q1": TreeNode(
            id="Q1",
            type=NodeType.QUESTION,
            text_pl="Czy objętość DOZOWANIA jest wystarczająca? (Poduszka 2-5mm po wtrysku?)",
            text_en="Is DOSING volume sufficient? (Cushion 2-5mm after injection?)",
            yes_node="Q2",
            no_node="A1"
        ),
        "A1": TreeNode(
            id="A1",
            type=NodeType.ACTION,
            text_pl="ZWIĘKSZ dozowanie (poduszka powinna być 2-5mm = 5-10% skoku)",
            text_en="INCREASE dosing (cushion should be 2-5mm = 5-10% of stroke)",
            next_node="Q2",
            area=ActionArea.PROCESS,
            effectiveness=3
        ),
        "Q2": TreeNode(
            id="Q2",
            type=NodeType.QUESTION,
            text_pl="Czy CIŚNIENIE WTRYSKU jest wystarczające? (Maszyna osiąga zadane ciśnienie?)",
            text_en="Is INJECTION PRESSURE sufficient? (Machine reaches set pressure?)",
            yes_node="Q3",
            no_node="A2"
        ),
        "A2": TreeNode(
            id="A2",
            type=NodeType.ACTION,
            text_pl="ZWIĘKSZ ciśnienie wtrysku lub użyj maszyny o wyższym ciśnieniu max",
            text_en="INCREASE injection pressure or use machine with higher max pressure",
            next_node="Q3",
            area=ActionArea.PROCESS,
            effectiveness=3
        ),
        "Q3": TreeNode(
            id="Q3",
            type=NodeType.QUESTION,
            text_pl="Czy zmiana PRĘDKOŚCI wtrysku pomaga?",
            text_en="Does changing INJECTION SPEED help?",
            yes_node="A3",
            no_node="A4"
        ),
        "A3": TreeNode(
            id="A3",
            type=NodeType.ACTION,
            text_pl="DOSTOSUJ profil prędkości (wolno-szybko): wolny start = odpowietrzenie, szybko = napełnienie",
            text_en="ADJUST speed profile (slow-fast): slow start = venting, fast = filling",
            next_node="A4",
            area=ActionArea.PROCESS,
            effectiveness=2
        ),
        "A4": TreeNode(
            id="A4",
            type=NodeType.ACTION,
            text_pl="SPRAWDŹ i ZMIEŃ",
            text_en="CHECK and CHANGE",
            actions=[
                "Odpowietrzenie formy (często przyczyna!)",
                "Przekrój wlewu - może za mały",
                "Temperatura stopu ↑ (lepsza płynność)",
                "Temperatura formy ↑ (wolniejsze zamarzanie)",
                "Punkt przełączenia - może za wcześnie",
                "Tworzywo o WYŻSZYM MFI"
            ],
            area=ActionArea.MOULD,
            effectiveness=3,
            note="Niedolew z odpowietrzania NIE MUSI powodować diesla! Sprawdź OBA problemy."
        )
    },
    priority_solutions=[
        {"priority": 1, "action": "Zwiększ dozowanie", "area": "process", "effectiveness": 3},
        {"priority": 2, "action": "Zwiększ ciśnienie wtrysku", "area": "process", "effectiveness": 3},
        {"priority": 3, "action": "Sprawdź odpowietrzenie", "area": "mould", "effectiveness": 3},
        {"priority": 4, "action": "Dostosuj profil prędkości", "area": "process", "effectiveness": 2},
        {"priority": 5, "action": "Zwiększ temp. stopu", "area": "process", "effectiveness": 2},
        {"priority": 6, "action": "Zwiększ temp. formy", "area": "process", "effectiveness": 2},
        {"priority": 7, "action": "Powiększ wlew/kanały", "area": "mould", "effectiveness": 2}
    ],
    warnings=[
        "Niedolew z powodu odpowietrzania NIE MUSI powodować efektu diesla!",
        "Sprawdź OBA problemy: odpowietrzenie (FC11) + parametry wtrysku (FC14)"
    ],
    related_defects=["D010", "D014"],
    keywords=["short shot", "niedolew", "niepełny", "ciśnienie", "dozowanie",
              "odpowietrzenie", "MFI", "prędkość wtrysku"]
)


# =============================================================================
# FC15: FLASH (Wypływki) - D014
# =============================================================================

# Siła zwarcia dla materiałów
CLAMPING_FORCE_T_CM2 = {
    "PP": {"force": "0.3-0.5", "note": "Niska lepkość"},
    "PE": {"force": "0.3-0.5", "note": "Niska lepkość"},
    "PS": {"force": "0.4-0.6", "note": "Standard"},
    "ABS": {"force": "0.4-0.6", "note": "Standard"},
    "PA": {"force": "0.5-0.7", "note": "Niska lepkość - więcej"},
    "PC": {"force": "0.5-0.7", "note": "Standard"},
    "POM": {"force": "0.5-0.7", "note": "Niska lepkość - więcej"},
}

FC15_FLASH = DecisionTree(
    defect_id="D014",
    flowchart_id="FC15",
    name_en="Flash",
    name_pl="Wypływki",
    severity="HIGH",
    category="filling_defects",
    physical_cause="""Wypływki tworzą się przy szczelinach i powierzchniach uszczelniających.
Cztery główne grupy przyczyn:
1. Szczeliny przekroczone (tolerancje, uszkodzenia)
2. Siła zwarcia niewystarczająca
3. Ciśnienia wewnętrzne zbyt wysokie
4. Lepkość tworzywa zbyt niska (wysoki MFI)""",
    symptoms=[
        "Cienka błonka plastiku na linii podziału",
        "Wypływki przy wypychaczach",
        "Wypływki w kanałach odpowietrzających",
        "Uszkodzenia powierzchni uszczelniających"
    ],
    start_node="Q1",
    nodes={
        "Q1": TreeNode(
            id="Q1",
            type=NodeType.QUESTION,
            text_pl="Czy SIŁA ZWARCIA jest wystarczająca? (Pole rzutowane × 0.4-0.7 t/cm²)",
            text_en="Is CLAMPING FORCE sufficient? (Projected area × 0.4-0.7 t/cm²)",
            yes_node="Q2",
            no_node="A1"
        ),
        "A1": TreeNode(
            id="A1",
            type=NodeType.ACTION,
            text_pl="ZWIĘKSZ siłę zwarcia lub użyj większej maszyny",
            text_en="INCREASE clamping force or use larger machine",
            next_node="Q2",
            area=ActionArea.MACHINE,
            effectiveness=3
        ),
        "Q2": TreeNode(
            id="Q2",
            type=NodeType.QUESTION,
            text_pl="Czy forma wymaga NAPRAWY powierzchni uszczelniających? (Sprawdź linię podziału!)",
            text_en="Does mould need REPAIR of sealing surfaces? (Check parting line!)",
            yes_node="A2",
            no_node="Q3"
        ),
        "A2": TreeNode(
            id="A2",
            type=NodeType.ACTION,
            text_pl="NAPRAW FORMĘ! ⚠️ NATYCHMIAST!",
            text_en="REPAIR MOULD! ⚠️ IMMEDIATELY!",
            actions=[
                "Wyszlifuj powierzchnie uszczelniające",
                "Sprawdź równoległość płyt",
                "Wymień uszkodzone elementy"
            ],
            next_node="Q3",
            area=ActionArea.MOULD,
            effectiveness=3,
            warning="Wypływki mogą uszkodzić formę w KILKA CYKLI!"
        ),
        "Q3": TreeNode(
            id="Q3",
            type=NodeType.QUESTION,
            text_pl="Czy zmiana PRĘDKOŚCI wtrysku pomaga?",
            text_en="Does changing INJECTION SPEED help?",
            yes_node="A3",
            no_node="A4"
        ),
        "A3": TreeNode(
            id="A3",
            type=NodeType.ACTION,
            text_pl="UŻYJ profilu WOLNO-SZYBKO-WOLNO (wolny koniec = niższe ciśnienie szczytowe)",
            text_en="USE SLOW-FAST-SLOW profile (slow end = lower peak pressure)",
            next_node="A4",
            area=ActionArea.PROCESS,
            effectiveness=2
        ),
        "A4": TreeNode(
            id="A4",
            type=NodeType.ACTION,
            text_pl="DOSTOSUJ parametry",
            text_en="ADJUST parameters",
            actions=[
                "Obniż ciśnienie docisku",
                "Obniż temperaturę stopu (wyższa lepkość)",
                "Wcześniejsze przełączenie na docisk",
                "Tworzywo o NIŻSZYM MFI"
            ],
            area=ActionArea.PROCESS,
            effectiveness=2
        )
    },
    priority_solutions=[
        {"priority": 1, "action": "Zwiększ siłę zwarcia", "area": "machine", "effectiveness": 3},
        {"priority": 2, "action": "NAPRAW formę (jeśli uszkodzona)", "area": "mould", "effectiveness": 3, "critical": True, "urgent": True},
        {"priority": 3, "action": "Profil prędkości wolno-szybko-wolno", "area": "process", "effectiveness": 2},
        {"priority": 4, "action": "Obniż ciśnienie docisku", "area": "process", "effectiveness": 2},
        {"priority": 5, "action": "Obniż temp. stopu", "area": "process", "effectiveness": 2},
        {"priority": 6, "action": "Wcześniejsze przełączenie", "area": "process", "effectiveness": 2}
    ],
    design_rules=[
        "Wzór: F_zwarcia [t] = Pole_rzutowane [cm²] × k [t/cm²] × SF (1.1-1.2)",
        "Siły zwarcia: PP/PE 0.3-0.5, PS/ABS 0.4-0.6, PA/PC/POM 0.5-0.7 t/cm²"
    ],
    warnings=[
        "⚠️ Wypływki mogą uszkodzić formę w KILKA CYKLI! Reaguj NATYCHMIAST!"
    ],
    related_defects=["D013", "D010"],
    keywords=["flash", "wypływki", "siła zwarcia", "clamping force", "ciśnienie",
              "linia podziału", "powierzchnia uszczelniająca"]
)


# =============================================================================
# SŁOWNIK DRZEW DECYZYJNYCH (ETAP 3)
# =============================================================================

DECISION_TREES_STAGE3 = {
    "D010": FC11_DIESEL_EFFECT,
    "D011": FC12_RECORD_GROOVES,
    "D012": FC13_STRESS_WHITENING,
    "D013": FC14_SHORT_SHOTS,
    "D014": FC15_FLASH,
}

FLOWCHART_TO_DEFECT_STAGE3 = {
    "FC11": "D010",
    "FC12": "D011",
    "FC13": "D012",
    "FC14": "D013",
    "FC15": "D014",
}


# =============================================================================
# FC16: EJECTOR MARKS (Ślady wypychaczy) - D015
# =============================================================================

FC16_EJECTOR_MARKS = DecisionTree(
    defect_id="D015",
    flowchart_id="FC16",
    name_en="Ejector Marks",
    name_pl="Ślady wypychaczy",
    severity="MEDIUM",
    category="demoulding_defects",
    physical_cause="""Ślady wypychaczy powstają przez:
- Różnice temperatury między wypychaczem a otaczającą stalą
- Złe pasowanie wypychacza (wystający/cofnięty)
- Za dużą siłę rozformowania
- Ciśnienie resztkowe przy rozformowaniu""",
    symptoms=[
        "Okrągłe wgłębienia lub wypukłości",
        "Różnice połysku w miejscu wypychacza",
        "Odciski kształtu wypychacza",
        "Białe plamy przy wypychaczach",
        "Odkształcenia powierzchni"
    ],
    start_node="Q1",
    nodes={
        "Q1": TreeNode(
            id="Q1",
            type=NodeType.QUESTION,
            text_pl="Czy TEMPERATURA wypychacza jest wyrównana z otaczającą stalą?",
            text_en="Is EJECTOR TEMPERATURE balanced with surrounding steel?",
            yes_node="Q2",
            no_node="A1"
        ),
        "A1": TreeNode(
            id="A1",
            type=NodeType.ACTION,
            text_pl="WYRÓWNAJ temperaturę",
            text_en="BALANCE temperature",
            actions=[
                "Chłodzenie/grzanie wypychacza",
                "Izolacja termiczna",
                "Sprawdź przepływ medium"
            ],
            next_node="Q2",
            area=ActionArea.MOULD,
            effectiveness=3
        ),
        "Q2": TreeNode(
            id="Q2",
            type=NodeType.QUESTION,
            text_pl="Czy PASOWANIE wypychacza jest prawidłowe? (wypychacz równo z powierzchnią)",
            text_en="Is EJECTOR FIT correct? (ejector flush with surface)",
            yes_node="Q3",
            no_node="A2"
        ),
        "A2": TreeNode(
            id="A2",
            type=NodeType.ACTION,
            text_pl="POPRAW pasowanie",
            text_en="FIX fit",
            actions=[
                "Wypychacz WYSTAJĄCY: → szlifuj",
                "Wypychacz COFNIĘTY: → wymień/napraw",
                "Tolerancja: ±0.01mm"
            ],
            next_node="Q3",
            area=ActionArea.MOULD,
            effectiveness=3
        ),
        "Q3": TreeNode(
            id="Q3",
            type=NodeType.QUESTION,
            text_pl="Czy SIŁA ROZFORMOWANIA nie jest za duża?",
            text_en="Is EJECTION FORCE not too high?",
            yes_node="A4",
            no_node="A3"
        ),
        "A3": TreeNode(
            id="A3",
            type=NodeType.ACTION,
            text_pl="ZMNIEJSZ siłę rozformowania",
            text_en="REDUCE ejection force",
            actions=[
                "Zwiększ czas chłodzenia",
                "Obniż ciśnienie docisku",
                "Wypoleruj rdzeń (w kierunku rozformowania)",
                "Zwiększ kąty pochylenia",
                "Użyj środka rozdzielającego"
            ],
            next_node="A4",
            area=ActionArea.PROCESS,
            effectiveness=2
        ),
        "A4": TreeNode(
            id="A4",
            type=NodeType.ACTION,
            text_pl="Działania dodatkowe",
            text_en="Additional actions",
            actions=[
                "Zwiększ liczbę wypychaczy (mniejsza siła na każdy)",
                "Zwiększ średnicę wypychaczy",
                "Użyj wypychaczy o większej powierzchni",
                "Sprawdź równomierność ruchu wypychania",
                "Przesuń wypychacze w mniej widoczne miejsca"
            ],
            area=ActionArea.MOULD,
            effectiveness=2
        )
    },
    priority_solutions=[
        {"priority": 1, "action": "Wyrównaj temperaturę wypychacza", "area": "mould", "effectiveness": 3},
        {"priority": 2, "action": "Popraw pasowanie", "area": "mould", "effectiveness": 3},
        {"priority": 3, "action": "Zmniejsz siłę rozformowania", "area": "process", "effectiveness": 2},
        {"priority": 4, "action": "Zwiększ liczbę/powierzchnię wypychaczy", "area": "mould", "effectiveness": 2},
        {"priority": 5, "action": "Przesuń w niewidoczne miejsca", "area": "mould", "effectiveness": 1}
    ],
    design_rules=[
        "Tolerancja pasowania wypychacza: ±0.01mm względem powierzchni formującej",
        "Max ciśnienie na wypychacz: 40 MPa",
        "Wzór: F_max = π × (d/2)² × 40 MPa"
    ],
    related_defects=["D012", "D016"],
    keywords=["ejector", "wypychacz", "ślady", "pasowanie", "temperatura",
              "siła rozformowania", "odcisk"]
)


# =============================================================================
# FC17: DEFORMATION (Deformacje przy rozformowaniu) - D016
# =============================================================================

# Kąty pochylenia (draft angles)
DRAFT_ANGLES = {
    "smooth": {"angle": "0.5° na stronę", "note": "Powierzchnia gładka"},
    "light_texture": {"angle": "1-2°", "vdi": "VDI 24-27", "note": "Tekstura lekka"},
    "deep_texture": {"angle": "3-5°", "vdi": "VDI 30+", "note": "Tekstura głęboka"},
    "rule": "+1° na każde 0.025mm głębokości tekstury",
}

# Materiały wymagające większych kątów
STICKY_MATERIALS = {
    "PA": {"extra_angle": "+0.5-1°", "note": "Wysoka adhezja do stali"},
    "POM": {"extra_angle": "+0.5-1°", "note": "'Klei się' do rdzeni"},
    "TPE": {"extra_angle": "+1-2°", "note": "Elastyczne = trudne rozformowanie"},
    "PC": {"extra_angle": "+0.5°", "note": "Przy długich rdzeniach"},
}

FC17_DEFORMATION = DecisionTree(
    defect_id="D016",
    flowchart_id="FC17",
    name_en="Deformation During Demoulding",
    name_pl="Deformacje przy rozformowaniu",
    severity="MEDIUM",
    category="demoulding_defects",
    physical_cause="""Deformacje przy rozformowaniu powstają gdy:
- Siły rozformowania są zbyt wysokie dla wytrzymałości detalu
- Ruch rozformowania jest zakłócony (podcięcia, niedostateczne kąty)
- Detal nie jest wystarczająco schłodzony
- Podcięcia mechaniczne (nieprawidłowe suwakami)""",
    symptoms=[
        "Zarysowania na powierzchni",
        "Pęknięcia przy rozformowaniu",
        "Rozciągnięte/zdeformowane obszary",
        "Odkształcone krawędzie",
        "Widoczne ślady 'ciągnięcia'"
    ],
    start_node="Q1",
    nodes={
        "Q1": TreeNode(
            id="Q1",
            type=NodeType.QUESTION,
            text_pl="Czy KĄTY POCHYLENIA są wystarczające? (Min 0.5° na stronę, +1° na 0.025mm tekstury)",
            text_en="Are DRAFT ANGLES sufficient? (Min 0.5° per side, +1° per 0.025mm texture)",
            yes_node="Q2",
            no_node="A1"
        ),
        "A1": TreeNode(
            id="A1",
            type=NodeType.ACTION,
            text_pl="ZWIĘKSZ kąty pochylenia",
            text_en="INCREASE draft angles",
            actions=[
                "Min 0.5° na stronę (gładkie)",
                "1-2° dla tekstury lekkiej (VDI 24-27)",
                "3-5° dla tekstury głębokiej (VDI 30+)",
                "Materiały 'klejące się' (PA, POM): +0.5-1° extra",
                "TPE: +1-2° extra"
            ],
            next_node="Q2",
            area=ActionArea.MOULD,
            effectiveness=3
        ),
        "Q2": TreeNode(
            id="Q2",
            type=NodeType.QUESTION,
            text_pl="Czy są PODCIĘCIA blokujące rozformowanie?",
            text_en="Are there UNDERCUTS blocking ejection?",
            yes_node="A2",
            no_node="Q3"
        ),
        "A2": TreeNode(
            id="A2",
            type=NodeType.ACTION,
            text_pl="Usuń lub zmodyfikuj podcięcia",
            text_en="Remove or modify undercuts",
            actions=[
                "Zastosuj suwaki",
                "Zmień linię podziału",
                "Przeprojektuj detal",
                "Użyj składanych rdzeni"
            ],
            next_node="Q3",
            area=ActionArea.MOULD,
            effectiveness=2
        ),
        "Q3": TreeNode(
            id="Q3",
            type=NodeType.QUESTION,
            text_pl="Czy CZAS CHŁODZENIA jest wystarczający?",
            text_en="Is COOLING TIME sufficient?",
            yes_node="A4",
            no_node="A3"
        ),
        "A3": TreeNode(
            id="A3",
            type=NodeType.ACTION,
            text_pl="ZWIĘKSZ czas chłodzenia (detal musi być wystarczająco sztywny)",
            text_en="INCREASE cooling time (part must be sufficiently rigid)",
            next_node="A4",
            area=ActionArea.PROCESS,
            effectiveness=2
        ),
        "A4": TreeNode(
            id="A4",
            type=NodeType.ACTION,
            text_pl="Działania dodatkowe",
            text_en="Additional actions",
            actions=[
                "Wypoleruj formę W KIERUNKU rozformowania (nie prostopadle!)",
                "Sprawdź równomierność ruchu wypychaczy",
                "Użyj środka rozdzielającego (tymczasowo)",
                "Zastosuj powietrzne wspomaganie",
                "Obniż ciśnienie docisku",
                "Zmniejsz temperaturę formy (strona rdzenia)"
            ],
            area=ActionArea.MOULD,
            effectiveness=2,
            note="Kierunek polerowania: W KIERUNKU rozformowania!"
        )
    },
    priority_solutions=[
        {"priority": 1, "action": "Sprawdź/zwiększ kąty pochylenia", "area": "mould", "effectiveness": 3},
        {"priority": 2, "action": "Wypoleruj w kierunku rozformowania", "area": "mould", "effectiveness": 3},
        {"priority": 3, "action": "Zwiększ czas chłodzenia", "area": "process", "effectiveness": 2},
        {"priority": 4, "action": "Usuń/zmodyfikuj podcięcia", "area": "mould", "effectiveness": 2},
        {"priority": 5, "action": "Obniż ciśnienie docisku", "area": "process", "effectiveness": 2}
    ],
    design_rules=[
        "Kąty pochylenia: gładkie 0.5°/side, tekstura lekka 1-2° (VDI 24-27), głęboka 3-5° (VDI 30+)",
        "Zasada: +1° na każde 0.025mm głębokości tekstury",
        "Kierunek polerowania: W KIERUNKU rozformowania (nie prostopadle!)"
    ],
    related_defects=["D015", "D012"],
    keywords=["deformacja", "rozformowanie", "demoulding", "kąty pochylenia", "draft",
              "podcięcia", "undercuts", "polerowanie"]
)


# =============================================================================
# FC18: FLAKING (Łuszczenie powierzchni) - D017
# =============================================================================

# Niekompatybilność materiałów
MATERIAL_INCOMPATIBILITY = {
    "PE_in_PP": {"severity": "HIGH", "note": "Niekompatybilne"},
    "ABS_in_PC": {"severity": "MEDIUM", "note": "Częściowo kompatybilne"},
    "PA_in_POM": {"severity": "CRITICAL", "note": "Całkowicie niekompatybilne - silne łuszczenie"},
    "PVC_in_any": {"severity": "CRITICAL", "note": "Agresywna kontaminacja"},
}

FC18_FLAKING = DecisionTree(
    defect_id="D017",
    flowchart_id="FC18",
    name_en="Flaking",
    name_pl="Łuszczenie powierzchni",
    severity="MEDIUM",
    category="surface_defects",
    physical_cause="""Łuszczenie powierzchni powstaje przez niewystarczające wiązanie warstw:
- Kontaminacja materiału (różne tworzywa)
- Niekompatybilny masterbatch/dodatek
- Zbyt wysokie ścinanie powodujące separację
- Niejednorodności w stopie""",
    symptoms=[
        "Odpadające warstwy powierzchniowe",
        "Łuszczenie 'jak farba'",
        "Rozwarstwianie przy wlewie lub na detalu",
        "Powierzchnia 'jak cebula'",
        "Często przy barwieniu lub dodatkach"
    ],
    start_node="Q1",
    nodes={
        "Q1": TreeNode(
            id="Q1",
            type=NodeType.QUESTION,
            text_pl="Czy materiał jest CZYSTY? (brak kontaminacji innym tworzywem)",
            text_en="Is material CLEAN? (no contamination with other resin)",
            yes_node="Q2",
            no_node="A1"
        ),
        "A1": TreeNode(
            id="A1",
            type=NodeType.ACTION,
            text_pl="USUŃ kontaminację",
            text_en="REMOVE contamination",
            actions=[
                "Wyczyść cylinder dokładnie",
                "Sprawdź czystość granulatu",
                "Wyczyść system podawania",
                "Użyj środka czyszczącego"
            ],
            next_node="Q2",
            area=ActionArea.MATERIAL,
            effectiveness=3
        ),
        "Q2": TreeNode(
            id="Q2",
            type=NodeType.QUESTION,
            text_pl="Czy MASTERBATCH/dodatki są kompatybilne?",
            text_en="Are MASTERBATCH/additives compatible?",
            yes_node="Q3",
            no_node="A2"
        ),
        "A2": TreeNode(
            id="A2",
            type=NodeType.ACTION,
            text_pl="Zmień masterbatch/dodatki",
            text_en="Change masterbatch/additives",
            actions=[
                "Sprawdź kompatybilność nośnika",
                "MFI masterbatcha ≈ MFI tworzywa",
                "Użyj uniwersalnego nośnika",
                "Skonsultuj z dostawcą"
            ],
            next_node="Q3",
            area=ActionArea.MATERIAL,
            effectiveness=3
        ),
        "Q3": TreeNode(
            id="Q3",
            type=NodeType.QUESTION,
            text_pl="Czy SUSZENIE jest prawidłowe? (dla materiałów higroskopijnych)",
            text_en="Is DRYING correct? (for hygroscopic materials)",
            yes_node="A4",
            no_node="A3"
        ),
        "A3": TreeNode(
            id="A3",
            type=NodeType.ACTION,
            text_pl="WYSUSZ materiał prawidłowo (wilgoć może powodować rozwarstwianie)",
            text_en="DRY material properly (moisture can cause delamination)",
            next_node="A4",
            area=ActionArea.MATERIAL,
            effectiveness=2
        ),
        "A4": TreeNode(
            id="A4",
            type=NodeType.ACTION,
            text_pl="Działania procesowe",
            text_en="Process actions",
            actions=[
                "Obniż prędkość wtrysku (mniej ścinania)",
                "Obniż temperaturę stopu",
                "Zmniejsz przeciwciśnienie",
                "Sprawdź zużycie ślimaka/cylindra",
                "Usuń regranulat (testowo)"
            ],
            area=ActionArea.PROCESS,
            effectiveness=2
        )
    },
    priority_solutions=[
        {"priority": 1, "action": "Sprawdź czystość materiału", "area": "material", "effectiveness": 3},
        {"priority": 2, "action": "Sprawdź kompatybilność masterbatcha", "area": "material", "effectiveness": 3},
        {"priority": 3, "action": "Sprawdź suszenie", "area": "material", "effectiveness": 2},
        {"priority": 4, "action": "Obniż prędkość wtrysku", "area": "process", "effectiveness": 2},
        {"priority": 5, "action": "Usuń regranulat", "area": "material", "effectiveness": 2}
    ],
    design_rules=[
        "Najczęstsze kontaminacje: PE w PP (niekompatybilne), ABS w PC (częściowo), PA w POM (całkowicie niekompatybilne!)",
        "MFI nośnika masterbatcha powinien być ≥ MFI tworzywa bazowego"
    ],
    related_defects=["D004", "D003"],
    keywords=["łuszczenie", "flaking", "rozwarstwianie", "kontaminacja", "masterbatch",
              "kompatybilność", "warstwy"]
)


# =============================================================================
# FC19: COLD SLUGS (Zimne zatory) - D018
# =============================================================================

FC19_COLD_SLUGS = DecisionTree(
    defect_id="D018",
    flowchart_id="FC19",
    name_en="Cold Slugs / Cold Flow Lines",
    name_pl="Zimne zatory",
    severity="MEDIUM",
    category="flow_defects",
    physical_cause="""Zimne zatory to fragmenty zestalonego materiału transportowane z dyszy do formy:
- Materiał zamraża się w dyszy między cyklami
- Przy wtrysku 'zatyczka' jest wpychana do gniazda
- Zestalony fragment nie stapia się z otaczającym stopem""",
    symptoms=[
        "Smugi przypominające 'ogony komet'",
        "Fragmenty rozrzucone po detalu",
        "Wady przypominające linie łączenia",
        "Zimne, zestalone fragmenty widoczne na powierzchni",
        "Często przy dyszy otwartej (bez zaworu)"
    ],
    start_node="Q1",
    nodes={
        "Q1": TreeNode(
            id="Q1",
            type=NodeType.QUESTION,
            text_pl="Czy TEMPERATURA DYSZY jest wystarczająca?",
            text_en="Is NOZZLE TEMPERATURE sufficient?",
            yes_node="Q2",
            no_node="A1"
        ),
        "A1": TreeNode(
            id="A1",
            type=NodeType.ACTION,
            text_pl="ZWIĘKSZ temperaturę dyszy",
            text_en="INCREASE nozzle temperature",
            actions=[
                "Temp. dyszy = Temp. cylindra + 10°C (typowo)",
                "Dysza powinna być równa lub WYŻSZA niż ostatnia strefa"
            ],
            next_node="Q2",
            area=ActionArea.PROCESS,
            effectiveness=3
        ),
        "Q2": TreeNode(
            id="Q2",
            type=NodeType.QUESTION,
            text_pl="Czy WYCOFANIE jednostki jest prawidłowe?",
            text_en="Is unit RETRACTION correct?",
            yes_node="Q3",
            no_node="A2"
        ),
        "A2": TreeNode(
            id="A2",
            type=NodeType.ACTION,
            text_pl="DOSTOSUJ wycofanie",
            text_en="ADJUST retraction",
            actions=[
                "Wycofaj jednostkę WCZEŚNIEJ (zanim dysza ostygnie)",
                "Lub NIE wycofuj w ogóle (utrzymuj kontakt cieplny)"
            ],
            next_node="Q3",
            area=ActionArea.PROCESS,
            effectiveness=3
        ),
        "Q3": TreeNode(
            id="Q3",
            type=NodeType.QUESTION,
            text_pl="Czy forma ma COLD SLUG WELL (pułapkę)?",
            text_en="Does mould have COLD SLUG WELL?",
            yes_node="A4",
            no_node="A3"
        ),
        "A3": TreeNode(
            id="A3",
            type=NodeType.ACTION,
            text_pl="DODAJ cold slug well (pułapka na zimny zator przed wejściem do gniazda)",
            text_en="ADD cold slug well (trap for cold slug before cavity entry)",
            actions=[
                "Rozmiar pułapki: min 1.5× średnica kanału"
            ],
            next_node="A4",
            area=ActionArea.MOULD,
            effectiveness=2
        ),
        "A4": TreeNode(
            id="A4",
            type=NodeType.ACTION,
            text_pl="Działania dodatkowe",
            text_en="Additional actions",
            actions=[
                "Użyj dyszy z ZAWOREM (shut-off nozzle)",
                "Powiększ średnicę otworu dyszy",
                "Skróć czas cyklu (mniej czasu na ostygnięcie)",
                "Użyj promienia dyszy pasującego do formy (R_dysza < R_forma)",
                "Izoluj dyszę od zimnej formy"
            ],
            area=ActionArea.MACHINE,
            effectiveness=2
        )
    },
    priority_solutions=[
        {"priority": 1, "action": "Zwiększ temperaturę dyszy", "area": "process", "effectiveness": 3},
        {"priority": 2, "action": "Dostosuj wycofanie jednostki", "area": "process", "effectiveness": 3},
        {"priority": 3, "action": "Dodaj cold slug well", "area": "mould", "effectiveness": 2},
        {"priority": 4, "action": "Użyj dyszy z zaworem", "area": "machine", "effectiveness": 2},
        {"priority": 5, "action": "Powiększ otwór dyszy", "area": "machine", "effectiveness": 1}
    ],
    design_rules=[
        "Temp. dyszy = Temp. cylindra + 10°C (typowo)",
        "Cold slug well: min 1.5× średnica kanału",
        "R_dysza < R_forma dla szczelnego kontaktu"
    ],
    related_defects=["D008", "D020"],
    keywords=["cold slug", "zimny zator", "dysza", "temperatura", "wycofanie",
              "pułapka", "cold slug well"]
)


# =============================================================================
# FC20: ENTRAPPED AIR / BLISTERS (Pęcherze powietrza) - D019
# =============================================================================

FC20_ENTRAPPED_AIR = DecisionTree(
    defect_id="D019",
    flowchart_id="FC20",
    name_en="Entrapped Air / Blisters",
    name_pl="Pęcherze powietrza",
    severity="MEDIUM",
    category="venting_defects",
    physical_cause="""Pęcherze powietrza powstają przez zamknięcie powietrza w stopie:
- Zbyt duża/szybka dekompresja zasysa powietrze
- Zbyt długi skok dozowania (powietrze w kanale ślimaka)
- Niedostateczne odpowietrzenie cylindra
Różnica od voids: pęcherz zawiera gaz, void to próżnia""",
    symptoms=[
        "Pęcherze widoczne na powierzchni lub w środku",
        "'Bąble' pod powierzchnią",
        "Pustki wypełnione gazem",
        "Niższa wytrzymałość mechaniczna",
        "Różnią się od smug - są zlokalizowane, nie rozciągnięte"
    ],
    start_node="Q1",
    nodes={
        "Q1": TreeNode(
            id="Q1",
            type=NodeType.QUESTION,
            text_pl="Czy DEKOMPRESJA jest minimalna? (Duża/szybka = zassanie powietrza)",
            text_en="Is DECOMPRESSION minimal? (Large/fast = air suction)",
            yes_node="Q2",
            no_node="A1"
        ),
        "A1": TreeNode(
            id="A1",
            type=NodeType.ACTION,
            text_pl="ZMNIEJSZ/ZWOLNIJ dekompresję",
            text_en="REDUCE/SLOW decompression",
            actions=[
                "Zmniejsz skok (max 2-3mm)",
                "Zwolnij prędkość wycofania",
                "Lub zlikwiduj całkowicie",
                "⚠️ Zbyt szybka = zassanie powietrza do dyszy!"
            ],
            next_node="Q2",
            area=ActionArea.PROCESS,
            effectiveness=3
        ),
        "Q2": TreeNode(
            id="Q2",
            type=NodeType.QUESTION,
            text_pl="Czy SKOK DOZOWANIA jest prawidłowy? (Zalecany: 1-3×D ślimaka)",
            text_en="Is METERING STROKE correct? (Recommended: 1-3×D screw)",
            yes_node="Q3",
            no_node="A2"
        ),
        "A2": TreeNode(
            id="A2",
            type=NodeType.ACTION,
            text_pl="DOSTOSUJ skok dozowania (za długi = powietrze w kanale)",
            text_en="ADJUST metering stroke (too long = air in barrel)",
            actions=[
                "Optymalny: 1D-3D (D = średnica ślimaka)",
                "Za długi (>4D) = powietrze w kanale!",
                "Przykład: D=50mm → skok 50-150mm"
            ],
            next_node="Q3",
            area=ActionArea.PROCESS,
            effectiveness=3
        ),
        "Q3": TreeNode(
            id="Q3",
            type=NodeType.QUESTION,
            text_pl="Czy PRZECIWCIŚNIENIE jest wystarczające?",
            text_en="Is BACKPRESSURE sufficient?",
            yes_node="A4",
            no_node="A3"
        ),
        "A3": TreeNode(
            id="A3",
            type=NodeType.ACTION,
            text_pl="ZWIĘKSZ przeciwciśnienie (lepsze odpowietrzenie podczas plastyfikacji). Typowo: 50-150 bar",
            text_en="INCREASE backpressure (better venting during plasticizing). Typical: 50-150 bar",
            next_node="A4",
            area=ActionArea.PROCESS,
            effectiveness=2
        ),
        "A4": TreeNode(
            id="A4",
            type=NodeType.ACTION,
            text_pl="Działania dodatkowe",
            text_en="Additional actions",
            actions=[
                "Sprawdź szczelność zaworu zwrotnego",
                "Obniż prędkość obrotową ślimaka",
                "Sprawdź poziom granulatu w leju",
                "Użyj ślimaka z odpowietrzeniem",
                "Sprawdź czy to nie voids (próżnia):",
                "→ Jeśli przy grubych sekcjach → Zwiększ ciśnienie docisku"
            ],
            area=ActionArea.MACHINE,
            effectiveness=2,
            note="Rozróżnienie: Pęcherz=gaz (wszędzie), Void=próżnia (grube sekcje)"
        )
    },
    priority_solutions=[
        {"priority": 1, "action": "Zmniejsz/zwolnij dekompresję", "area": "process", "effectiveness": 3},
        {"priority": 2, "action": "Skok dozowania 1-3×D", "area": "process", "effectiveness": 3},
        {"priority": 3, "action": "Zwiększ przeciwciśnienie", "area": "process", "effectiveness": 2},
        {"priority": 4, "action": "Sprawdź zawór zwrotny", "area": "machine", "effectiveness": 2},
        {"priority": 5, "action": "Obniż obroty ślimaka", "area": "process", "effectiveness": 1}
    ],
    design_rules=[
        "Dekompresja: max 2-3mm, wolna prędkość",
        "Skok dozowania: optymalnie 1D-3D, za długi (>4D) = powietrze",
        "Rozróżnienie: Pęcherz=gaz (wszędzie), Void=próżnia (grube sekcje, skurcz)"
    ],
    related_defects=["D001", "D005"],
    keywords=["pęcherze", "blisters", "powietrze", "air", "dekompresja",
              "skok dozowania", "przeciwciśnienie", "voids"]
)


# =============================================================================
# FC21: DARK SPOTS (Ciemne plamy) - D020
# =============================================================================

FC21_DARK_SPOTS = DecisionTree(
    defect_id="D020",
    flowchart_id="FC21",
    name_en="Dark Spots",
    name_pl="Ciemne plamy",
    severity="MEDIUM",
    category="contamination",
    physical_cause="""Ciemne plamy powstają przez:
- Degradację termiczną materiału
- Zanieczyszczenia w granulacie
- Zużycie ślimaka/cylindra (cząstki metalu)
- Osady w cylindrze lub hot runnerze
- Spalone resztki poprzedniego materiału""",
    symptoms=[
        "Czarne lub ciemne plamy na powierzchni",
        "Fragmenty zdegradowanego materiału",
        "Mogą być rozrzucone lub skoncentrowane",
        "Czasem metaliczne (od zużycia)"
    ],
    start_node="Q1",
    nodes={
        "Q1": TreeNode(
            id="Q1",
            type=NodeType.QUESTION,
            text_pl="Czy GRANULAT jest czysty? (brak zanieczyszczeń, kurzu, obcych cząstek)",
            text_en="Is GRANULATE clean? (no contamination, dust, foreign particles)",
            yes_node="Q2",
            no_node="A1"
        ),
        "A1": TreeNode(
            id="A1",
            type=NodeType.ACTION,
            text_pl="Sprawdź/wyczyść źródło granulatu",
            text_en="Check/clean granulate source",
            actions=[
                "Przesiej granulat",
                "Sprawdź opakowanie",
                "Wyczyść system podawania",
                "Sprawdź suszarnię"
            ],
            next_node="Q2",
            area=ActionArea.MATERIAL,
            effectiveness=3
        ),
        "Q2": TreeNode(
            id="Q2",
            type=NodeType.QUESTION,
            text_pl="Czy CYLINDER jest czysty? (brak osadów, resztek poprzedniego materiału)",
            text_en="Is BARREL clean? (no deposits, residue from previous material)",
            yes_node="Q3",
            no_node="A2"
        ),
        "A2": TreeNode(
            id="A2",
            type=NodeType.ACTION,
            text_pl="WYCZYŚĆ cylinder",
            text_en="CLEAN barrel",
            actions=[
                "Użyj środka czyszczącego",
                "Przepłucz materiałem",
                "Demontaż i czyszczenie manualne",
                "Sprawdź hot runner"
            ],
            next_node="Q3",
            area=ActionArea.MACHINE,
            effectiveness=3
        ),
        "Q3": TreeNode(
            id="Q3",
            type=NodeType.QUESTION,
            text_pl="Czy temperatura stopu NIE JEST za wysoka?",
            text_en="Is melt temperature NOT too high?",
            yes_node="A4",
            no_node="A3"
        ),
        "A3": TreeNode(
            id="A3",
            type=NodeType.ACTION,
            text_pl="OBNIŻ temperaturę",
            text_en="REDUCE temperature",
            actions=[
                "Obniż temp. cylindra",
                "Skróć czas przebywania",
                "Obniż prędkość obrotową"
            ],
            next_node="A4",
            area=ActionArea.PROCESS,
            effectiveness=2
        ),
        "A4": TreeNode(
            id="A4",
            type=NodeType.ACTION,
            text_pl="Sprawdź ZUŻYCIE elementów",
            text_en="Check WEAR of components",
            actions=[
                "Ślimak (ścieranie, korozja)",
                "Cylinder (zużycie wewnętrzne)",
                "Zawór zwrotny",
                "Hot runner (osady, degradacja)",
                "⚠️ Ciemne plamy metaliczne = zużycie!"
            ],
            area=ActionArea.MACHINE,
            effectiveness=2,
            warning="Ciemne plamy metaliczne = zużycie elementów!"
        )
    },
    priority_solutions=[
        {"priority": 1, "action": "Sprawdź czystość granulatu", "area": "material", "effectiveness": 3},
        {"priority": 2, "action": "Wyczyść cylinder", "area": "machine", "effectiveness": 3},
        {"priority": 3, "action": "Obniż temperaturę stopu", "area": "process", "effectiveness": 2},
        {"priority": 4, "action": "Sprawdź hot runner", "area": "mould", "effectiveness": 2},
        {"priority": 5, "action": "Wymień zużyte elementy", "area": "machine", "effectiveness": 2}
    ],
    related_defects=["D002", "D018"],
    keywords=["ciemne plamy", "dark spots", "zanieczyszczenia", "degradacja",
              "czyszczenie", "zużycie"]
)


# =============================================================================
# FC22: DULL SPOTS NEAR SPRUE (Matowe plamy przy wlewie) - D021
# =============================================================================

FC22_DULL_SPOTS = DecisionTree(
    defect_id="D021",
    flowchart_id="FC22",
    name_en="Dull Spots Near Sprue",
    name_pl="Matowe plamy przy wlewie",
    severity="LOW",
    category="surface_defects",
    physical_cause="""Matowe plamy przy wlewie powstają przez:
- Silną orientację przy wysokiej prędkości przez mały wlew
- Mikropękanie powierzchni (stress crazing)
- Przedwczesne zamrożenie z wysokim naprężeniem""",
    symptoms=[
        "Matowe plamy bezpośrednio przy wlewie",
        "Utrata połysku w strefie wlewowej",
        "Może towarzyszyć lekkie pękanie",
        "Widoczne na wysokim połysku"
    ],
    start_node="Q1",
    nodes={
        "Q1": TreeNode(
            id="Q1",
            type=NodeType.QUESTION,
            text_pl="Czy PRZEKRÓJ WLEWU jest wystarczający? (Mały wlew = wysokie ścinanie)",
            text_en="Is GATE CROSS-SECTION sufficient? (Small gate = high shear)",
            yes_node="Q2",
            no_node="A1"
        ),
        "A1": TreeNode(
            id="A1",
            type=NodeType.ACTION,
            text_pl="POWIĘKSZ wlew (większy = niższe ścinanie = mniej orientacji i naprężeń)",
            text_en="ENLARGE gate (larger = lower shear = less orientation and stress)",
            next_node="Q2",
            area=ActionArea.MOULD,
            effectiveness=3
        ),
        "Q2": TreeNode(
            id="Q2",
            type=NodeType.QUESTION,
            text_pl="Czy PRĘDKOŚĆ WTRYSKU nie jest za wysoka?",
            text_en="Is INJECTION SPEED not too high?",
            yes_node="A3",
            no_node="A2"
        ),
        "A2": TreeNode(
            id="A2",
            type=NodeType.ACTION,
            text_pl="OBNIŻ prędkość wtrysku - użyj profilu WOLNO-SZYBKO",
            text_en="REDUCE injection speed - use SLOW-FAST profile",
            actions=[
                "Wolny start przez wlew",
                "Szybsze napełnianie"
            ],
            next_node="A3",
            area=ActionArea.PROCESS,
            effectiveness=3
        ),
        "A3": TreeNode(
            id="A3",
            type=NodeType.ACTION,
            text_pl="Działania dodatkowe",
            text_en="Additional actions",
            actions=[
                "Zwiększ temperaturę stopu",
                "Zwiększ temperaturę formy (przy wlewie)",
                "Zmień typ wlewu (wachlarzowy, filmowy)",
                "Zaokrąglij krawędzie wlewu"
            ],
            area=ActionArea.PROCESS,
            effectiveness=2
        )
    },
    priority_solutions=[
        {"priority": 1, "action": "Powiększ wlew", "area": "mould", "effectiveness": 3},
        {"priority": 2, "action": "Profil wolno-szybko", "area": "process", "effectiveness": 3},
        {"priority": 3, "action": "Zwiększ temp. stopu", "area": "process", "effectiveness": 2},
        {"priority": 4, "action": "Zmień typ wlewu", "area": "mould", "effectiveness": 2}
    ],
    related_defects=["D007", "D009"],
    keywords=["matowe plamy", "dull spots", "wlew", "sprue", "orientacja",
              "prędkość", "połysk"]
)


# =============================================================================
# SŁOWNIK DRZEW DECYZYJNYCH (ETAP 4 - OSTATNI)
# =============================================================================

DECISION_TREES_STAGE4 = {
    "D015": FC16_EJECTOR_MARKS,
    "D016": FC17_DEFORMATION,
    "D017": FC18_FLAKING,
    "D018": FC19_COLD_SLUGS,
    "D019": FC20_ENTRAPPED_AIR,
    "D020": FC21_DARK_SPOTS,
    "D021": FC22_DULL_SPOTS,
}

FLOWCHART_TO_DEFECT_STAGE4 = {
    "FC16": "D015",
    "FC17": "D016",
    "FC18": "D017",
    "FC19": "D018",
    "FC20": "D019",
    "FC21": "D020",
    "FC22": "D021",
}


# =============================================================================
# KOMPLETNY SŁOWNIK WSZYSTKICH 21 DRZEW DECYZYJNYCH
# =============================================================================

# Połącz wszystkie etapy
DECISION_TREES = {
    **DECISION_TREES_STAGE1,  # D001-D005 (FC01-FC05)
    **DECISION_TREES_STAGE2,  # D006-D009 (FC06-FC10)
    **DECISION_TREES_STAGE3,  # D010-D014 (FC11-FC15)
    **DECISION_TREES_STAGE4,  # D015-D021 (FC16-FC22)
}

FLOWCHART_TO_DEFECT = {
    **FLOWCHART_TO_DEFECT_STAGE1,
    **FLOWCHART_TO_DEFECT_STAGE2,
    **FLOWCHART_TO_DEFECT_STAGE3,
    **FLOWCHART_TO_DEFECT_STAGE4,
}


# =============================================================================
# FUNKCJE API
# =============================================================================

def get_decision_tree(defect_id: str) -> Optional[DecisionTree]:
    """Pobierz drzewo decyzyjne dla wady po ID defektu (D001-D021)"""
    return DECISION_TREES.get(defect_id)


def get_tree_by_flowchart(flowchart_id: str) -> Optional[DecisionTree]:
    """Pobierz drzewo decyzyjne po ID flowchartu (FC01-FC22)"""
    defect_id = FLOWCHART_TO_DEFECT.get(flowchart_id)
    if defect_id:
        return get_decision_tree(defect_id)
    return None


def get_all_trees() -> Dict[str, DecisionTree]:
    """Pobierz wszystkie drzewa decyzyjne"""
    return DECISION_TREES


def list_all_defects() -> List[Dict[str, str]]:
    """Lista wszystkich wad z podstawowymi informacjami"""
    result = []
    for defect_id, tree in DECISION_TREES.items():
        result.append({
            "defect_id": defect_id,
            "flowchart_id": tree.flowchart_id,
            "name_en": tree.name_en,
            "name_pl": tree.name_pl,
            "severity": tree.severity,
            "category": tree.category
        })
    return sorted(result, key=lambda x: x["defect_id"])


def traverse_tree(tree: DecisionTree, answers: Dict[str, bool]) -> List[TreeNode]:
    """
    Przejdź przez drzewo decyzyjne na podstawie odpowiedzi.
    
    Args:
        tree: Drzewo decyzyjne
        answers: Słownik odpowiedzi {node_id: True/False dla TAK/NIE}
    
    Returns:
        Lista odwiedzonych węzłów (ścieżka diagnostyczna)
    """
    path = []
    current_id = tree.start_node
    
    while current_id and current_id in tree.nodes:
        node = tree.nodes[current_id]
        path.append(node)
        
        if node.type == NodeType.END:
            break
        elif node.type == NodeType.QUESTION:
            answer = answers.get(node.id)
            if answer is None:
                break  # Brak odpowiedzi - zatrzymaj
            current_id = node.yes_node if answer else node.no_node
        elif node.type == NodeType.ACTION:
            current_id = node.next_node
        else:
            break
    
    return path


def get_priority_solutions(defect_id: str) -> List[Dict[str, Any]]:
    """Pobierz priorytetowe rozwiązania dla wady"""
    tree = get_decision_tree(defect_id)
    if tree:
        return tree.priority_solutions
    return []


def search_by_keyword(keyword: str) -> List[Dict[str, Any]]:
    """Wyszukaj wady po słowie kluczowym"""
    keyword_lower = keyword.lower()
    results = []
    
    for defect_id, tree in DECISION_TREES.items():
        if tree.keywords:
            for kw in tree.keywords:
                if keyword_lower in kw.lower():
                    results.append({
                        "defect_id": defect_id,
                        "name_en": tree.name_en,
                        "name_pl": tree.name_pl,
                        "matched_keyword": kw
                    })
                    break
    
    return results


def get_statistics() -> Dict[str, Any]:
    """Statystyki bazy drzew decyzyjnych"""
    categories = {}
    severities = {}
    
    for tree in DECISION_TREES.values():
        categories[tree.category] = categories.get(tree.category, 0) + 1
        severities[tree.severity] = severities.get(tree.severity, 0) + 1
    
    return {
        "total_defects": len(DECISION_TREES),
        "total_flowcharts": len(FLOWCHART_TO_DEFECT),
        "by_category": categories,
        "by_severity": severities,
        "drying_parameters_count": len(DRYING_PARAMETERS),
        "venting_depths_count": len(VENTING_DEPTH_MM),
        "clamping_force_count": len(CLAMPING_FORCE_T_CM2)
    }


# =============================================================================
# KOMPLETNA BAZA DRZEW DECYZYJNYCH - 21 DEFEKTÓW, 22 FLOWCHARTY
# =============================================================================
# FC01: D001 Sink Marks (Zapadnięcia)
# FC02: D002 Burnt Streaks (Smugi przypalenia)
# FC03: D003 Moisture Streaks (Smugi wilgoci) 
# FC04: D004 Colour Streaks (Smugi koloru)
# FC05: D005 Air Streaks (Smugi powietrza)
# FC06: D006 Glass Fibre Streaks (Smugi włókna szklanego)
# FC07/FC08: D007 Gloss Differences (Różnice połysku)
# FC09: D008 Weld Lines (Linie łączenia)
# FC10: D009 Jetting (Strumień swobodny)
# FC11: D010 Diesel Effect (Efekt diesla)
# FC12: D011 Record Grooves (Efekt płyty gramofonowej)
# FC13: D012 Stress Whitening (Bielenie naprężeniowe)
# FC14: D013 Short Shots (Niedolewy)
# FC15: D014 Flash (Wypływki)
# FC16: D015 Ejector Marks (Ślady wypychaczy)
# FC17: D016 Deformation (Deformacje przy rozformowaniu)
# FC18: D017 Flaking (Łuszczenie)
# FC19: D018 Cold Slugs (Zimne zatory)
# FC20: D019 Entrapped Air (Pęcherze powietrza)
# FC21: D020 Dark Spots (Ciemne plamy)
# FC22: D021 Dull Spots (Matowe plamy przy wlewie)
# =============================================================================
