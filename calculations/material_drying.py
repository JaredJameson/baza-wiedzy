"""
ARGUS v4.1 - Material Drying Module
Parametry suszenia tworzyw higroskopijnych.

Krytyczny moduł dla:
- PA (PA6, PA66, PA6-GF, PA66-GF)
- PC, PC/ABS
- PBT, PET
- PMMA
- TPU

Zawiera:
- Parametry suszenia (temperatura, czas, wilgotność docelowa)
- Weryfikacja warunków suszenia
- Procedury dla różnych typów suszarek
- Obliczanie czasu dosuszania
"""

from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timedelta
from functools import lru_cache


# =============================================================================
# ENUMERACJE
# =============================================================================

class HygroscopicLevel(str, Enum):
    """Poziom higroskopijności materiału."""
    NONE = "none"  # Nie wymaga suszenia (PE, PP)
    LOW = "low"  # Opcjonalne suszenie (ABS, PS, SAN)
    MEDIUM = "medium"  # Zalecane suszenie (PMMA, POM)
    HIGH = "high"  # Wymagane suszenie (PC, PBT)
    CRITICAL = "critical"  # Krytyczne suszenie (PA, PET)


class DryerType(str, Enum):
    """Typ suszarki."""
    HOT_AIR = "hot_air"  # Suszarka gorącym powietrzem
    DESICCANT = "desiccant"  # Suszarka z osuszaczem (dehumidifying)
    VACUUM = "vacuum"  # Suszarka próżniowa
    COMPRESSED_AIR = "compressed_air"  # Suszarka sprężonym powietrzem
    INFRARED = "infrared"  # Suszarka na podczerwień


class MoistureTestMethod(str, Enum):
    """Metoda pomiaru wilgotności."""
    KARL_FISCHER = "karl_fischer"  # Miareczkowanie Karl-Fischera (najdokładniejsze)
    MOISTURE_ANALYZER = "moisture_analyzer"  # Analizator wilgoci (wagosuszarka)
    AQUATRAC = "aquatrac"  # Aquatrac (szybki test)
    DEW_POINT = "dew_point"  # Pomiar punktu rosy


# =============================================================================
# DATACLASSES
# =============================================================================

@dataclass
class DryingParameters:
    """Parametry suszenia materiału."""
    material_id: str
    material_name: str
    hygroscopic_level: HygroscopicLevel
    
    # Temperatury
    drying_temp_c: int  # Zalecana temperatura suszenia
    drying_temp_min_c: int  # Minimalna temperatura
    drying_temp_max_c: int  # Maksymalna (degradacja!)
    
    # Czasy
    drying_time_h: float  # Standardowy czas suszenia
    drying_time_min_h: float  # Minimalny czas
    drying_time_max_h: float  # Maksymalny (nie przekraczać!)
    
    # Wilgotność
    max_moisture_pct: float  # Maksymalna wilgotność do przetwarzania
    target_moisture_pct: float  # Docelowa wilgotność po suszeniu
    initial_moisture_pct: float  # Typowa wilgotność początkowa (z worka)
    
    # Punkt rosy (dla suszarek desiccant)
    dew_point_c: Optional[int] = None  # Wymagany punkt rosy
    
    # Zalecany typ suszarki
    recommended_dryer: DryerType = DryerType.DESICCANT
    alternative_dryers: List[DryerType] = field(default_factory=list)
    
    # Uwagi
    notes: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    
    # Czy materiał może być przesuszony
    can_overdry: bool = False
    overdry_effects: str = ""


@dataclass
class DryingVerification:
    """Wynik weryfikacji suszenia."""
    material_id: str
    is_ready: bool
    current_moisture_pct: float
    target_moisture_pct: float
    max_moisture_pct: float
    
    moisture_ok: bool
    time_ok: bool
    temp_ok: bool
    
    remaining_time_h: float = 0
    messages: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


@dataclass
class DryingProcedure:
    """Procedura suszenia krok po kroku."""
    material_id: str
    dryer_type: DryerType
    steps: List[Dict[str, Any]]
    total_time_h: float
    checkpoints: List[Dict[str, Any]]
    safety_notes: List[str]


# =============================================================================
# BAZA DANYCH SUSZENIA
# =============================================================================

DRYING_DATABASE: Dict[str, DryingParameters] = {
    # =========================================================================
    # POLIAMIDY (PA) - KRYTYCZNE SUSZENIE
    # =========================================================================
    "PA6": DryingParameters(
        material_id="PA6",
        material_name="Poliamid 6 (Nylon 6)",
        hygroscopic_level=HygroscopicLevel.CRITICAL,
        drying_temp_c=80,
        drying_temp_min_c=75,
        drying_temp_max_c=90,
        drying_time_h=4,
        drying_time_min_h=2,
        drying_time_max_h=8,
        max_moisture_pct=0.20,
        target_moisture_pct=0.10,
        initial_moisture_pct=2.5,
        dew_point_c=-30,
        recommended_dryer=DryerType.DESICCANT,
        alternative_dryers=[DryerType.VACUUM],
        notes=[
            "PA6 absorbuje wilgoć z powietrza bardzo szybko",
            "Po suszeniu przetwarzać w ciągu 30 minut",
            "Stosować zamknięty system podawania",
        ],
        warnings=[
            "NIE SUSZYĆ gorącym powietrzem - nieefektywne!",
            "Wilgotność >0.2% = smugi, pęcherze, degradacja",
        ],
        can_overdry=False,
    ),
    
    "PA66": DryingParameters(
        material_id="PA66",
        material_name="Poliamid 66 (Nylon 66)",
        hygroscopic_level=HygroscopicLevel.CRITICAL,
        drying_temp_c=80,
        drying_temp_min_c=75,
        drying_temp_max_c=90,
        drying_time_h=4,
        drying_time_min_h=2,
        drying_time_max_h=8,
        max_moisture_pct=0.10,
        target_moisture_pct=0.05,
        initial_moisture_pct=2.5,
        dew_point_c=-30,
        recommended_dryer=DryerType.DESICCANT,
        alternative_dryers=[DryerType.VACUUM],
        notes=[
            "PA66 bardziej wrażliwy niż PA6",
            "Wymagana niższa wilgotność końcowa",
            "Sprawdzać wilgotność przed każdą produkcją",
        ],
        warnings=[
            "Wilgotność >0.1% = hydroliza, spadek właściwości",
            "Suszarka desiccant OBOWIĄZKOWA",
        ],
        can_overdry=False,
    ),
    
    "PA6_GF30": DryingParameters(
        material_id="PA6_GF30",
        material_name="Poliamid 6 + 30% włókna szklanego",
        hygroscopic_level=HygroscopicLevel.CRITICAL,
        drying_temp_c=80,
        drying_temp_min_c=75,
        drying_temp_max_c=90,
        drying_time_h=4,
        drying_time_min_h=3,
        drying_time_max_h=6,
        max_moisture_pct=0.15,
        target_moisture_pct=0.08,
        initial_moisture_pct=1.5,
        dew_point_c=-30,
        recommended_dryer=DryerType.DESICCANT,
        notes=[
            "Włókno szklane nieco zmniejsza absorpcję wilgoci",
            "Suszenie nadal krytyczne dla matrycy PA",
        ],
        warnings=[
            "Wilgotność wpływa na wytrzymałość mechaniczną",
        ],
        can_overdry=False,
    ),
    
    "PA66_GF30": DryingParameters(
        material_id="PA66_GF30",
        material_name="Poliamid 66 + 30% włókna szklanego",
        hygroscopic_level=HygroscopicLevel.CRITICAL,
        drying_temp_c=80,
        drying_temp_min_c=75,
        drying_temp_max_c=90,
        drying_time_h=4,
        drying_time_min_h=3,
        drying_time_max_h=6,
        max_moisture_pct=0.10,
        target_moisture_pct=0.05,
        initial_moisture_pct=1.5,
        dew_point_c=-30,
        recommended_dryer=DryerType.DESICCANT,
        notes=[
            "Najczęściej używany PA w automotive",
            "Krytyczne dla właściwości mechanicznych",
        ],
        warnings=[
            "ZAWSZE weryfikować wilgotność przed produkcją",
        ],
        can_overdry=False,
    ),
    
    # =========================================================================
    # POLIWĘGLANY (PC) - WYSOKIE WYMAGANIA
    # =========================================================================
    "PC": DryingParameters(
        material_id="PC",
        material_name="Poliwęglan",
        hygroscopic_level=HygroscopicLevel.HIGH,
        drying_temp_c=120,
        drying_temp_min_c=110,
        drying_temp_max_c=130,
        drying_time_h=4,
        drying_time_min_h=2,
        drying_time_max_h=8,
        max_moisture_pct=0.02,
        target_moisture_pct=0.015,
        initial_moisture_pct=0.35,
        dew_point_c=-30,
        recommended_dryer=DryerType.DESICCANT,
        alternative_dryers=[DryerType.VACUUM],
        notes=[
            "Wysoka temperatura suszenia",
            "Wrażliwy na hydrolizę przy wysokich temp. przetwórstwa",
            "Stosować zamknięty system podawania",
        ],
        warnings=[
            "Wilgotność >0.02% = pęcherze, smugi srebrne",
            "NIE przekraczać 130°C - żółknięcie!",
        ],
        can_overdry=True,
        overdry_effects="Możliwe żółknięcie przy przedłużonym suszeniu >8h",
    ),
    
    "PC_ABS": DryingParameters(
        material_id="PC_ABS",
        material_name="PC/ABS Blend",
        hygroscopic_level=HygroscopicLevel.HIGH,
        drying_temp_c=100,
        drying_temp_min_c=90,
        drying_temp_max_c=110,
        drying_time_h=4,
        drying_time_min_h=2,
        drying_time_max_h=6,
        max_moisture_pct=0.04,
        target_moisture_pct=0.02,
        initial_moisture_pct=0.30,
        dew_point_c=-30,
        recommended_dryer=DryerType.DESICCANT,
        alternative_dryers=[DryerType.HOT_AIR],
        notes=[
            "Temperatura niższa niż czysty PC",
            "ABS obniża temperaturę suszenia",
        ],
        warnings=[
            "NIE przekraczać 110°C - degradacja ABS",
        ],
        can_overdry=True,
        overdry_effects="Przedłużone suszenie może wpłynąć na połysk",
    ),
    
    # =========================================================================
    # POLIESTRY (PET, PBT) - WYSOKIE WYMAGANIA
    # =========================================================================
    "PET": DryingParameters(
        material_id="PET",
        material_name="Politereftalan etylenu",
        hygroscopic_level=HygroscopicLevel.CRITICAL,
        drying_temp_c=160,
        drying_temp_min_c=150,
        drying_temp_max_c=170,
        drying_time_h=6,
        drying_time_min_h=4,
        drying_time_max_h=8,
        max_moisture_pct=0.02,
        target_moisture_pct=0.005,
        initial_moisture_pct=0.40,
        dew_point_c=-40,
        recommended_dryer=DryerType.DESICCANT,
        notes=[
            "Najwyższa temperatura suszenia!",
            "Wymaga bardzo niskiego punktu rosy",
            "Krytyczne dla IV (lepkość istotna)",
        ],
        warnings=[
            "Wilgotność >0.02% = spadek IV, degradacja",
            "Suszarka desiccant z punktem rosy -40°C",
            "NIE SUSZYĆ gorącym powietrzem!",
        ],
        can_overdry=True,
        overdry_effects="Przedłużone suszenie może obniżyć IV",
    ),
    
    "PBT": DryingParameters(
        material_id="PBT",
        material_name="Politereftalan butylenu",
        hygroscopic_level=HygroscopicLevel.HIGH,
        drying_temp_c=120,
        drying_temp_min_c=110,
        drying_temp_max_c=130,
        drying_time_h=4,
        drying_time_min_h=2,
        drying_time_max_h=6,
        max_moisture_pct=0.04,
        target_moisture_pct=0.02,
        initial_moisture_pct=0.35,
        dew_point_c=-30,
        recommended_dryer=DryerType.DESICCANT,
        alternative_dryers=[DryerType.VACUUM],
        notes=[
            "Łatwiejszy w suszeniu niż PET",
            "Stosowany w elektronice, automotive",
        ],
        warnings=[
            "Wilgotność wpływa na właściwości elektryczne",
        ],
        can_overdry=False,
    ),
    
    # =========================================================================
    # PMMA - ŚREDNIE WYMAGANIA
    # =========================================================================
    "PMMA": DryingParameters(
        material_id="PMMA",
        material_name="Polimetakrylan metylu (Akryl)",
        hygroscopic_level=HygroscopicLevel.MEDIUM,
        drying_temp_c=80,
        drying_temp_min_c=70,
        drying_temp_max_c=90,
        drying_time_h=4,
        drying_time_min_h=2,
        drying_time_max_h=6,
        max_moisture_pct=0.10,
        target_moisture_pct=0.05,
        initial_moisture_pct=0.40,
        dew_point_c=-20,
        recommended_dryer=DryerType.DESICCANT,
        alternative_dryers=[DryerType.HOT_AIR],
        notes=[
            "Krytyczne dla optyki - żadnych pęcherzy!",
            "Suszenie wpływa na przejrzystość",
        ],
        warnings=[
            "Dla zastosowań optycznych wymagana niższa wilgotność",
        ],
        can_overdry=False,
    ),
    
    # =========================================================================
    # TPU - WYSOKIE WYMAGANIA
    # =========================================================================
    "TPU": DryingParameters(
        material_id="TPU",
        material_name="Termoplastyczny poliuretan",
        hygroscopic_level=HygroscopicLevel.HIGH,
        drying_temp_c=100,
        drying_temp_min_c=80,
        drying_temp_max_c=110,
        drying_time_h=4,
        drying_time_min_h=2,
        drying_time_max_h=6,
        max_moisture_pct=0.05,
        target_moisture_pct=0.02,
        initial_moisture_pct=0.80,
        dew_point_c=-30,
        recommended_dryer=DryerType.DESICCANT,
        notes=[
            "Bardzo chłonny - szybko absorbuje wilgoć",
            "Po suszeniu przetwarzać natychmiast",
        ],
        warnings=[
            "Wilgotność = pęcherze, spadek wytrzymałości",
        ],
        can_overdry=False,
    ),
    
    # =========================================================================
    # ABS, ASA - NISKIE WYMAGANIA (ale zalecane)
    # =========================================================================
    "ABS": DryingParameters(
        material_id="ABS",
        material_name="Akrylonitryl-butadien-styren",
        hygroscopic_level=HygroscopicLevel.LOW,
        drying_temp_c=80,
        drying_temp_min_c=70,
        drying_temp_max_c=85,
        drying_time_h=2,
        drying_time_min_h=1,
        drying_time_max_h=4,
        max_moisture_pct=0.20,
        target_moisture_pct=0.10,
        initial_moisture_pct=0.40,
        recommended_dryer=DryerType.HOT_AIR,
        alternative_dryers=[DryerType.DESICCANT],
        notes=[
            "Suszenie opcjonalne ale zalecane",
            "Poprawa jakości powierzchni",
        ],
        warnings=[
            "NIE przekraczać 85°C - degradacja",
        ],
        can_overdry=True,
        overdry_effects="Możliwa degradacja przy >85°C lub >4h",
    ),
    
    "SAN": DryingParameters(
        material_id="SAN",
        material_name="Styren-akrylonitryl",
        hygroscopic_level=HygroscopicLevel.LOW,
        drying_temp_c=80,
        drying_temp_min_c=70,
        drying_temp_max_c=85,
        drying_time_h=2,
        drying_time_min_h=1,
        drying_time_max_h=4,
        max_moisture_pct=0.20,
        target_moisture_pct=0.10,
        initial_moisture_pct=0.30,
        recommended_dryer=DryerType.HOT_AIR,
        alternative_dryers=[DryerType.DESICCANT],
        notes=[
            "Podobne parametry jak ABS",
            "Suszenie dla lepszej powierzchni",
        ],
        can_overdry=True,
    ),
    
    # =========================================================================
    # POM - SPECYFICZNE WYMAGANIA
    # =========================================================================
    "POM": DryingParameters(
        material_id="POM",
        material_name="Polioksymetylen (Acetal)",
        hygroscopic_level=HygroscopicLevel.MEDIUM,
        drying_temp_c=100,
        drying_temp_min_c=80,
        drying_temp_max_c=110,
        drying_time_h=2,
        drying_time_min_h=1,
        drying_time_max_h=4,
        max_moisture_pct=0.20,
        target_moisture_pct=0.10,
        initial_moisture_pct=0.25,
        recommended_dryer=DryerType.HOT_AIR,
        alternative_dryers=[DryerType.DESICCANT],
        notes=[
            "Często nie wymaga suszenia",
            "Suszenie poprawia stabilność wymiarową",
            "Uważać na formaldehyd przy degradacji!",
        ],
        warnings=[
            "Degradacja = formaldehyd - WENTYLACJA!",
        ],
        can_overdry=True,
        overdry_effects="Przedłużone suszenie bez korzyści",
    ),
    
    # =========================================================================
    # PE, PP, PS - NIE WYMAGAJĄ SUSZENIA
    # =========================================================================
    "PP": DryingParameters(
        material_id="PP",
        material_name="Polipropylen",
        hygroscopic_level=HygroscopicLevel.NONE,
        drying_temp_c=80,
        drying_temp_min_c=70,
        drying_temp_max_c=90,
        drying_time_h=0,
        drying_time_min_h=0,
        drying_time_max_h=2,
        max_moisture_pct=0.50,
        target_moisture_pct=0.20,
        initial_moisture_pct=0.10,
        recommended_dryer=DryerType.HOT_AIR,
        notes=[
            "Nie wymaga suszenia",
            "Opcjonalne podgrzewanie dla stabilności procesu",
        ],
        can_overdry=False,
    ),
    
    "PE_HD": DryingParameters(
        material_id="PE_HD",
        material_name="Polietylen wysokiej gęstości",
        hygroscopic_level=HygroscopicLevel.NONE,
        drying_temp_c=80,
        drying_temp_min_c=70,
        drying_temp_max_c=90,
        drying_time_h=0,
        drying_time_min_h=0,
        drying_time_max_h=2,
        max_moisture_pct=0.50,
        target_moisture_pct=0.20,
        initial_moisture_pct=0.05,
        recommended_dryer=DryerType.HOT_AIR,
        notes=[
            "Nie wymaga suszenia",
            "Nie absorbuje wilgoci",
        ],
        can_overdry=False,
    ),
    
    "PE_LD": DryingParameters(
        material_id="PE_LD",
        material_name="Polietylen niskiej gęstości",
        hygroscopic_level=HygroscopicLevel.NONE,
        drying_temp_c=70,
        drying_temp_min_c=60,
        drying_temp_max_c=80,
        drying_time_h=0,
        drying_time_min_h=0,
        drying_time_max_h=2,
        max_moisture_pct=0.50,
        target_moisture_pct=0.20,
        initial_moisture_pct=0.05,
        recommended_dryer=DryerType.HOT_AIR,
        notes=[
            "Nie wymaga suszenia",
        ],
        can_overdry=False,
    ),
    
    "PS": DryingParameters(
        material_id="PS",
        material_name="Polistyren",
        hygroscopic_level=HygroscopicLevel.NONE,
        drying_temp_c=70,
        drying_temp_min_c=60,
        drying_temp_max_c=80,
        drying_time_h=0,
        drying_time_min_h=0,
        drying_time_max_h=2,
        max_moisture_pct=0.30,
        target_moisture_pct=0.10,
        initial_moisture_pct=0.10,
        recommended_dryer=DryerType.HOT_AIR,
        notes=[
            "Nie wymaga suszenia",
            "Opcjonalne podgrzewanie",
        ],
        can_overdry=True,
        overdry_effects="Degradacja przy wysokich temp.",
    ),
    
    # TPE
    "TPE": DryingParameters(
        material_id="TPE",
        material_name="Elastomer termoplastyczny",
        hygroscopic_level=HygroscopicLevel.LOW,
        drying_temp_c=70,
        drying_temp_min_c=60,
        drying_temp_max_c=80,
        drying_time_h=2,
        drying_time_min_h=1,
        drying_time_max_h=4,
        max_moisture_pct=0.20,
        target_moisture_pct=0.10,
        initial_moisture_pct=0.30,
        recommended_dryer=DryerType.HOT_AIR,
        notes=[
            "Zależy od typu TPE",
            "Sprawdzić kartę materiałową",
        ],
        can_overdry=True,
    ),

    # =========================================================================
    # MATERIAŁY WYSOKOWYDAJNE (MOLDWISE integration)
    # =========================================================================
    "ASA": DryingParameters(
        material_id="ASA",
        material_name="Akrylonitryl-styren-akrylan",
        hygroscopic_level=HygroscopicLevel.LOW,
        drying_temp_c=80,
        drying_temp_min_c=70,
        drying_temp_max_c=85,
        drying_time_h=2,
        drying_time_min_h=1,
        drying_time_max_h=4,
        max_moisture_pct=0.20,
        target_moisture_pct=0.10,
        initial_moisture_pct=0.40,
        recommended_dryer=DryerType.HOT_AIR,
        alternative_dryers=[DryerType.DESICCANT],
        notes=[
            "Podobne parametry jak ABS",
            "Odporny na UV - stosowany zewnętrznie",
        ],
        warnings=[
            "NIE przekraczać 85°C",
        ],
        can_overdry=True,
        overdry_effects="Degradacja przy przedłużonym suszeniu",
    ),

    "PC_HT": DryingParameters(
        material_id="PC_HT",
        material_name="Poliwęglan wysokotemperaturowy",
        hygroscopic_level=HygroscopicLevel.HIGH,
        drying_temp_c=130,
        drying_temp_min_c=120,
        drying_temp_max_c=140,
        drying_time_h=4,
        drying_time_min_h=3,
        drying_time_max_h=8,
        max_moisture_pct=0.02,
        target_moisture_pct=0.015,
        initial_moisture_pct=0.35,
        dew_point_c=-35,
        recommended_dryer=DryerType.DESICCANT,
        alternative_dryers=[DryerType.VACUUM],
        notes=[
            "Wyższa temperatura suszenia niż standard PC",
            "Do zastosowań do 150°C ciągłej pracy",
        ],
        warnings=[
            "Wilgotność >0.02% = pęcherze, degradacja",
            "NIE przekraczać 140°C!",
        ],
        can_overdry=True,
        overdry_effects="Możliwe żółknięcie przy przedłużonym suszeniu",
    ),

    "PC_PBT": DryingParameters(
        material_id="PC_PBT",
        material_name="PC/PBT Blend (Xenoy)",
        hygroscopic_level=HygroscopicLevel.HIGH,
        drying_temp_c=110,
        drying_temp_min_c=100,
        drying_temp_max_c=120,
        drying_time_h=4,
        drying_time_min_h=3,
        drying_time_max_h=6,
        max_moisture_pct=0.03,
        target_moisture_pct=0.02,
        initial_moisture_pct=0.35,
        dew_point_c=-30,
        recommended_dryer=DryerType.DESICCANT,
        alternative_dryers=[DryerType.VACUUM],
        notes=[
            "Blend PC/PBT dla automotive",
            "Odporny chemicznie",
        ],
        warnings=[
            "Suszenie wymagane dla obu składników",
        ],
        can_overdry=False,
    ),

    "PPE_PS": DryingParameters(
        material_id="PPE_PS",
        material_name="PPE/PS (Noryl)",
        hygroscopic_level=HygroscopicLevel.MEDIUM,
        drying_temp_c=100,
        drying_temp_min_c=90,
        drying_temp_max_c=110,
        drying_time_h=2,
        drying_time_min_h=1,
        drying_time_max_h=4,
        max_moisture_pct=0.10,
        target_moisture_pct=0.05,
        initial_moisture_pct=0.25,
        dew_point_c=-20,
        recommended_dryer=DryerType.DESICCANT,
        alternative_dryers=[DryerType.HOT_AIR],
        notes=[
            "Hydrolytycznie stabilny",
            "Suszenie zalecane dla lepszej powierzchni",
            "Stosowany w elektronice",
        ],
        can_overdry=False,
    ),

    "POM_CO": DryingParameters(
        material_id="POM_CO",
        material_name="POM Kopolimer",
        hygroscopic_level=HygroscopicLevel.MEDIUM,
        drying_temp_c=90,
        drying_temp_min_c=80,
        drying_temp_max_c=100,
        drying_time_h=2,
        drying_time_min_h=1,
        drying_time_max_h=4,
        max_moisture_pct=0.20,
        target_moisture_pct=0.10,
        initial_moisture_pct=0.25,
        recommended_dryer=DryerType.HOT_AIR,
        alternative_dryers=[DryerType.DESICCANT],
        notes=[
            "Lepsza stabilność termiczna niż homopolimer",
            "Niższa temperatura suszenia niż POM homo",
        ],
        warnings=[
            "Degradacja = formaldehyd - WENTYLACJA!",
        ],
        can_overdry=True,
        overdry_effects="Przedłużone suszenie bez korzyści",
    ),

    "TPE_E": DryingParameters(
        material_id="TPE_E",
        material_name="Poliester TPE (Hytrel)",
        hygroscopic_level=HygroscopicLevel.HIGH,
        drying_temp_c=100,
        drying_temp_min_c=90,
        drying_temp_max_c=110,
        drying_time_h=4,
        drying_time_min_h=2,
        drying_time_max_h=6,
        max_moisture_pct=0.05,
        target_moisture_pct=0.02,
        initial_moisture_pct=0.70,
        dew_point_c=-30,
        recommended_dryer=DryerType.DESICCANT,
        notes=[
            "Bardzo chłonny - jak TPU",
            "Odporny chemicznie",
            "Po suszeniu przetwarzać szybko",
        ],
        warnings=[
            "Wilgotność = pęcherze, spadek wytrzymałości",
        ],
        can_overdry=False,
    ),

    "PEI": DryingParameters(
        material_id="PEI",
        material_name="Polietylenoimid (Ultem)",
        hygroscopic_level=HygroscopicLevel.CRITICAL,
        drying_temp_c=150,
        drying_temp_min_c=140,
        drying_temp_max_c=165,
        drying_time_h=6,
        drying_time_min_h=4,
        drying_time_max_h=10,
        max_moisture_pct=0.02,
        target_moisture_pct=0.01,
        initial_moisture_pct=1.25,
        dew_point_c=-40,
        recommended_dryer=DryerType.DESICCANT,
        alternative_dryers=[DryerType.VACUUM],
        notes=[
            "Najwyższa temperatura suszenia!",
            "Materiał wysokowydajny do 180°C użytkowania",
            "Stosowany w aerospace i medical",
        ],
        warnings=[
            "KRYTYCZNE suszenie - degradacja przy wilgoci",
            "Suszarka desiccant z niskim punktem rosy OBOWIĄZKOWA",
            "Przetwarzać natychmiast po suszeniu!",
        ],
        can_overdry=False,
    ),

    "PES": DryingParameters(
        material_id="PES",
        material_name="Polietersulfon",
        hygroscopic_level=HygroscopicLevel.CRITICAL,
        drying_temp_c=150,
        drying_temp_min_c=140,
        drying_temp_max_c=160,
        drying_time_h=5,
        drying_time_min_h=4,
        drying_time_max_h=8,
        max_moisture_pct=0.02,
        target_moisture_pct=0.01,
        initial_moisture_pct=1.10,
        dew_point_c=-40,
        recommended_dryer=DryerType.DESICCANT,
        alternative_dryers=[DryerType.VACUUM],
        notes=[
            "Materiał wysokowydajny do 200°C użytkowania",
            "Medical i food contact applications",
            "Transparentny amber",
        ],
        warnings=[
            "KRYTYCZNE suszenie - jak PEI",
            "Punkt rosy -40°C wymagany",
            "NIE SUSZYĆ gorącym powietrzem!",
        ],
        can_overdry=False,
    ),
}


# =============================================================================
# FUNKCJE GŁÓWNE
# =============================================================================

@lru_cache(maxsize=200)
def get_drying_params(material_id: str) -> Optional[DryingParameters]:
    """
    Pobierz parametry suszenia dla materiału (cached).

    Args:
        material_id: ID materiału (np. "PA66", "PC", "ABS")

    Returns:
        DryingParameters lub None

    Note:
        Cache'owane (maxsize=200) dla szybszego dostępu.
    """
    return DRYING_DATABASE.get(material_id.upper())


def is_drying_required(material_id: str) -> Tuple[bool, str]:
    """
    Sprawdź czy materiał wymaga suszenia.
    
    Returns:
        Tuple (wymagane: bool, powód: str)
    """
    params = get_drying_params(material_id)
    if not params:
        return False, f"Nieznany materiał: {material_id}"
    
    if params.hygroscopic_level == HygroscopicLevel.NONE:
        return False, f"{material_id} nie wymaga suszenia"
    elif params.hygroscopic_level == HygroscopicLevel.LOW:
        return False, f"{material_id} - suszenie opcjonalne ale zalecane"
    elif params.hygroscopic_level == HygroscopicLevel.MEDIUM:
        return True, f"{material_id} - suszenie zalecane"
    elif params.hygroscopic_level == HygroscopicLevel.HIGH:
        return True, f"{material_id} - suszenie wymagane"
    else:  # CRITICAL
        return True, f"{material_id} - SUSZENIE KRYTYCZNE!"


def calculate_drying_time(
    material_id: str,
    current_moisture_pct: float,
    target_moisture_pct: Optional[float] = None,
    dryer_type: DryerType = DryerType.DESICCANT,
) -> Dict[str, Any]:
    """
    Oblicz czas suszenia dla aktualnej wilgotności.
    
    Args:
        material_id: ID materiału
        current_moisture_pct: Aktualna wilgotność [%]
        target_moisture_pct: Docelowa wilgotność (lub domyślna dla materiału)
        dryer_type: Typ suszarki
    
    Returns:
        Dict z czasem suszenia i uwagami
    """
    params = get_drying_params(material_id)
    if not params:
        return {"error": f"Nieznany materiał: {material_id}"}
    
    target = target_moisture_pct or params.target_moisture_pct
    
    # Już suchy?
    if current_moisture_pct <= target:
        return {
            "material_id": material_id,
            "current_moisture_pct": current_moisture_pct,
            "target_moisture_pct": target,
            "drying_time_h": 0,
            "status": "READY",
            "message": "Materiał już suchy - gotowy do przetwarzania",
        }
    
    # Oblicz czas (uproszczony model logarytmiczny)
    # Rzeczywisty czas zależy od wielu czynników
    moisture_ratio = current_moisture_pct / params.initial_moisture_pct
    base_time = params.drying_time_h
    
    if moisture_ratio > 1.0:
        # Bardzo mokry materiał - dodaj czas
        extra_factor = 1 + (moisture_ratio - 1) * 0.5
        estimated_time = base_time * extra_factor
    else:
        # Częściowo suchy - skróć proporcjonalnie
        estimated_time = base_time * moisture_ratio
    
    # Korekta dla typu suszarki
    dryer_factors = {
        DryerType.DESICCANT: 1.0,
        DryerType.VACUUM: 0.8,  # Szybszy
        DryerType.HOT_AIR: 1.5,  # Wolniejszy, mniej efektywny
        DryerType.COMPRESSED_AIR: 1.2,
        DryerType.INFRARED: 0.9,
    }
    estimated_time *= dryer_factors.get(dryer_type, 1.0)
    
    # Ogranicz do sensownych wartości
    estimated_time = max(params.drying_time_min_h, min(estimated_time, params.drying_time_max_h))
    
    result = {
        "material_id": material_id,
        "current_moisture_pct": current_moisture_pct,
        "target_moisture_pct": target,
        "max_moisture_pct": params.max_moisture_pct,
        "drying_temp_c": params.drying_temp_c,
        "drying_time_h": round(estimated_time, 1),
        "dryer_type": dryer_type.value,
        "status": "DRYING_NEEDED",
    }
    
    # Ostrzeżenia
    warnings = []
    if dryer_type == DryerType.HOT_AIR and params.hygroscopic_level in [HygroscopicLevel.HIGH, HygroscopicLevel.CRITICAL]:
        warnings.append(f"UWAGA: Suszarka gorącym powietrzem nieefektywna dla {material_id}! Użyj suszarki desiccant.")
    
    if current_moisture_pct > params.initial_moisture_pct * 1.5:
        warnings.append("Wilgotność bardzo wysoka - materiał mógł być źle przechowywany")
    
    result["warnings"] = warnings
    result["notes"] = params.notes
    
    return result


def verify_drying_conditions(
    material_id: str,
    drying_temp_c: float,
    drying_time_h: float,
    measured_moisture_pct: Optional[float] = None,
) -> DryingVerification:
    """
    Zweryfikuj warunki suszenia.
    
    Args:
        material_id: ID materiału
        drying_temp_c: Temperatura suszenia [°C]
        drying_time_h: Czas suszenia [h]
        measured_moisture_pct: Zmierzona wilgotność po suszeniu [%]
    
    Returns:
        DryingVerification
    """
    params = get_drying_params(material_id)
    if not params:
        return DryingVerification(
            material_id=material_id,
            is_ready=False,
            current_moisture_pct=0,
            target_moisture_pct=0,
            max_moisture_pct=0,
            moisture_ok=False,
            time_ok=False,
            temp_ok=False,
            messages=["Nieznany materiał"],
        )
    
    messages = []
    warnings = []
    
    # Sprawdź temperaturę
    temp_ok = params.drying_temp_min_c <= drying_temp_c <= params.drying_temp_max_c
    if drying_temp_c < params.drying_temp_min_c:
        messages.append(f"Temperatura za niska: {drying_temp_c}°C < {params.drying_temp_min_c}°C")
    elif drying_temp_c > params.drying_temp_max_c:
        warnings.append(f"UWAGA! Temperatura za wysoka: {drying_temp_c}°C > {params.drying_temp_max_c}°C - ryzyko degradacji!")
    
    # Sprawdź czas
    time_ok = drying_time_h >= params.drying_time_min_h
    if drying_time_h < params.drying_time_min_h:
        messages.append(f"Czas za krótki: {drying_time_h}h < {params.drying_time_min_h}h")
        remaining = params.drying_time_min_h - drying_time_h
    else:
        remaining = 0
    
    if drying_time_h > params.drying_time_max_h and params.can_overdry:
        warnings.append(f"Przekroczony max czas suszenia: {params.overdry_effects}")
    
    # Sprawdź wilgotność (jeśli zmierzona)
    moisture_ok = True
    current_moisture = measured_moisture_pct or params.target_moisture_pct
    
    if measured_moisture_pct is not None:
        if measured_moisture_pct > params.max_moisture_pct:
            moisture_ok = False
            messages.append(f"Wilgotność za wysoka: {measured_moisture_pct}% > {params.max_moisture_pct}%")
        elif measured_moisture_pct > params.target_moisture_pct:
            messages.append(f"Wilgotność OK ale powyżej optymalnej: {measured_moisture_pct}% > {params.target_moisture_pct}%")
    
    is_ready = temp_ok and time_ok and moisture_ok
    
    return DryingVerification(
        material_id=material_id,
        is_ready=is_ready,
        current_moisture_pct=current_moisture,
        target_moisture_pct=params.target_moisture_pct,
        max_moisture_pct=params.max_moisture_pct,
        moisture_ok=moisture_ok,
        time_ok=time_ok,
        temp_ok=temp_ok,
        remaining_time_h=remaining,
        messages=messages,
        warnings=warnings,
    )


def get_drying_procedure(
    material_id: str,
    dryer_type: DryerType = DryerType.DESICCANT,
) -> Optional[DryingProcedure]:
    """
    Pobierz procedurę suszenia krok po kroku.
    
    Args:
        material_id: ID materiału
        dryer_type: Typ suszarki
    
    Returns:
        DryingProcedure lub None
    """
    params = get_drying_params(material_id)
    if not params:
        return None
    
    steps = []
    safety_notes = []
    
    # Krok 1: Przygotowanie
    steps.append({
        "step": 1,
        "action": "Przygotowanie suszarki",
        "details": [
            f"Ustaw temperaturę: {params.drying_temp_c}°C",
            f"Sprawdź punkt rosy: {params.dew_point_c}°C" if params.dew_point_c else "Sprawdź przepływ powietrza",
            "Oczyść lej suszarki",
        ],
        "duration_min": 10,
    })
    
    # Krok 2: Załadunek
    steps.append({
        "step": 2,
        "action": "Załadunek materiału",
        "details": [
            "Załaduj materiał do leja",
            "Nie przekraczaj max pojemności",
            "Zapisz czas rozpoczęcia suszenia",
        ],
        "duration_min": 5,
    })
    
    # Krok 3: Suszenie
    steps.append({
        "step": 3,
        "action": "Suszenie",
        "details": [
            f"Czas suszenia: {params.drying_time_h}h (min: {params.drying_time_min_h}h)",
            f"Temperatura: {params.drying_temp_c}°C (zakres: {params.drying_temp_min_c}-{params.drying_temp_max_c}°C)",
            "Monitoruj parametry co 30 min",
        ],
        "duration_min": int(params.drying_time_h * 60),
    })
    
    # Krok 4: Weryfikacja
    steps.append({
        "step": 4,
        "action": "Weryfikacja wilgotności",
        "details": [
            f"Zmierz wilgotność (cel: <{params.max_moisture_pct}%)",
            "Użyj analizatora wilgoci lub Karl-Fischer",
            "Zapisz wynik pomiaru",
        ],
        "duration_min": 15,
    })
    
    # Krok 5: Przetwarzanie
    steps.append({
        "step": 5,
        "action": "Rozpoczęcie przetwarzania",
        "details": [
            "Przetwarzaj natychmiast po suszeniu",
            "Utrzymuj zamknięty system podawania",
            f"Max czas od suszenia do przetwarzania: 30 min" if params.hygroscopic_level == HygroscopicLevel.CRITICAL else "Przetwarzaj w ciągu 2h",
        ],
        "duration_min": 0,
    })
    
    # Checkpoints
    checkpoints = [
        {"time_h": 0.5, "check": "Temperatura osiągnięta?"},
        {"time_h": params.drying_time_h / 2, "check": "Kontrola temperatury i przepływu"},
        {"time_h": params.drying_time_h, "check": "Pomiar wilgotności końcowej"},
    ]
    
    # Safety
    safety_notes = params.warnings.copy()
    if params.hygroscopic_level == HygroscopicLevel.CRITICAL:
        safety_notes.append("KRYTYCZNE: Nie przerywaj suszenia!")
    
    total_time = params.drying_time_h + 0.5  # + przygotowanie i weryfikacja
    
    return DryingProcedure(
        material_id=material_id,
        dryer_type=dryer_type,
        steps=steps,
        total_time_h=total_time,
        checkpoints=checkpoints,
        safety_notes=safety_notes,
    )


def get_all_drying_params() -> Dict[str, Dict[str, Any]]:
    """Pobierz parametry suszenia dla wszystkich materiałów."""
    result = {}
    for material_id, params in DRYING_DATABASE.items():
        result[material_id] = {
            "material_name": params.material_name,
            "hygroscopic_level": params.hygroscopic_level.value,
            "drying_temp_c": params.drying_temp_c,
            "drying_time_h": params.drying_time_h,
            "max_moisture_pct": params.max_moisture_pct,
            "target_moisture_pct": params.target_moisture_pct,
            "recommended_dryer": params.recommended_dryer.value,
            "drying_required": params.hygroscopic_level in [
                HygroscopicLevel.MEDIUM, 
                HygroscopicLevel.HIGH, 
                HygroscopicLevel.CRITICAL
            ],
        }
    return result


@lru_cache(maxsize=1)
def get_hygroscopic_materials() -> List[str]:
    """Pobierz listę materiałów wymagających suszenia (cached)."""
    return [
        material_id for material_id, params in DRYING_DATABASE.items()
        if params.hygroscopic_level in [HygroscopicLevel.HIGH, HygroscopicLevel.CRITICAL]
    ]


@lru_cache(maxsize=1)
def get_critical_materials() -> List[str]:
    """Pobierz listę materiałów z krytycznym suszeniem (cached)."""
    return [
        material_id for material_id, params in DRYING_DATABASE.items()
        if params.hygroscopic_level == HygroscopicLevel.CRITICAL
    ]


# =============================================================================
# EKSPORT DO DICT (dla API)
# =============================================================================

def drying_params_to_dict(params: DryingParameters) -> Dict[str, Any]:
    """Konwertuj DryingParameters do słownika."""
    return {
        "material_id": params.material_id,
        "material_name": params.material_name,
        "hygroscopic_level": params.hygroscopic_level.value,
        "drying_temp_c": params.drying_temp_c,
        "drying_temp_range_c": [params.drying_temp_min_c, params.drying_temp_max_c],
        "drying_time_h": params.drying_time_h,
        "drying_time_range_h": [params.drying_time_min_h, params.drying_time_max_h],
        "max_moisture_pct": params.max_moisture_pct,
        "target_moisture_pct": params.target_moisture_pct,
        "initial_moisture_pct": params.initial_moisture_pct,
        "dew_point_c": params.dew_point_c,
        "recommended_dryer": params.recommended_dryer.value,
        "alternative_dryers": [d.value for d in params.alternative_dryers],
        "notes": params.notes,
        "warnings": params.warnings,
        "can_overdry": params.can_overdry,
        "overdry_effects": params.overdry_effects,
    }


def drying_verification_to_dict(verification: DryingVerification) -> Dict[str, Any]:
    """Konwertuj DryingVerification do słownika."""
    return {
        "material_id": verification.material_id,
        "is_ready": verification.is_ready,
        "current_moisture_pct": verification.current_moisture_pct,
        "target_moisture_pct": verification.target_moisture_pct,
        "max_moisture_pct": verification.max_moisture_pct,
        "moisture_ok": verification.moisture_ok,
        "time_ok": verification.time_ok,
        "temp_ok": verification.temp_ok,
        "remaining_time_h": verification.remaining_time_h,
        "messages": verification.messages,
        "warnings": verification.warnings,
    }


def drying_procedure_to_dict(procedure: DryingProcedure) -> Dict[str, Any]:
    """Konwertuj DryingProcedure do słownika."""
    return {
        "material_id": procedure.material_id,
        "dryer_type": procedure.dryer_type.value,
        "steps": procedure.steps,
        "total_time_h": procedure.total_time_h,
        "checkpoints": procedure.checkpoints,
        "safety_notes": procedure.safety_notes,
    }
