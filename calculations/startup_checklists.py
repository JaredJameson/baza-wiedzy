"""
STARTUP CHECKLISTS MODULE
=========================

Checklisty dla technologów wtrysku:
- Pre-production startup (uruchomienie produkcji)
- Weekend/Long shutdown restart
- Material change (zmiana materiału)
- Mold change (zmiana formy)
- Quality verification

Każda checklist zawiera:
- Kroki do wykonania
- Kryteria akceptacji
- Typowe problemy i rozwiązania

Author: ARGUS System
Version: 1.0
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from enum import Enum
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


# =============================================================================
# ENUMERATIONS
# =============================================================================

class ChecklistType(str, Enum):
    """Typy checklist."""
    PRE_PRODUCTION = "pre_production"
    WEEKEND_RESTART = "weekend_restart"
    MATERIAL_CHANGE = "material_change"
    MOLD_CHANGE = "mold_change"
    QUALITY_CHECK = "quality_check"
    SHIFT_HANDOVER = "shift_handover"
    PREVENTIVE_MAINTENANCE = "preventive_maintenance"


class CheckItemPriority(str, Enum):
    """Priorytet elementu checklisty."""
    CRITICAL = "critical"     # Musi być OK przed startem
    IMPORTANT = "important"   # Powinno być OK
    RECOMMENDED = "recommended"  # Zalecane


class CheckItemCategory(str, Enum):
    """Kategoria elementu."""
    MATERIAL = "material"
    MACHINE = "machine"
    MOLD = "mold"
    PROCESS = "process"
    QUALITY = "quality"
    SAFETY = "safety"
    DOCUMENTATION = "documentation"


class CheckStatus(str, Enum):
    """Status elementu checklisty."""
    NOT_CHECKED = "not_checked"
    OK = "ok"
    NOT_OK = "not_ok"
    NOT_APPLICABLE = "n_a"


# =============================================================================
# DATA CLASSES
# =============================================================================

@dataclass
class CheckItem:
    """Pojedynczy element checklisty."""
    id: str
    description_pl: str
    description_en: str
    category: CheckItemCategory
    priority: CheckItemPriority
    acceptance_criteria: str
    how_to_check: str
    if_failed: str  # Co zrobić jeśli nie OK
    typical_issues: List[str] = field(default_factory=list)
    notes: str = ""
    requires_value: bool = False  # Czy wymaga wpisania wartości
    value_unit: str = ""
    value_min: Optional[float] = None
    value_max: Optional[float] = None


@dataclass
class ChecklistResult:
    """Wynik wypełnionej checklisty."""
    item_id: str
    status: CheckStatus
    value: Optional[float] = None
    notes: str = ""
    checked_by: str = ""
    checked_at: Optional[datetime] = None


@dataclass
class Checklist:
    """Kompletna checklist."""
    id: str
    type: ChecklistType
    name_pl: str
    name_en: str
    description: str
    items: List[CheckItem]
    estimated_time_min: int
    requires_supervisor_approval: bool = False


# =============================================================================
# PRE-PRODUCTION STARTUP CHECKLIST
# =============================================================================

PRE_PRODUCTION_ITEMS: List[CheckItem] = [
    # === BEZPIECZEŃSTWO ===
    CheckItem(
        id="PP001",
        description_pl="Osłony bezpieczeństwa zamknięte i działające",
        description_en="Safety guards closed and functional",
        category=CheckItemCategory.SAFETY,
        priority=CheckItemPriority.CRITICAL,
        acceptance_criteria="Wszystkie osłony zamknięte, blokady działają",
        how_to_check="Sprawdź wizualnie, przetestuj blokady drzwi",
        if_failed="NIE URUCHAMIAJ! Zgłoś do utrzymania ruchu",
        typical_issues=["Uszkodzona blokada", "Brakująca osłona"],
    ),
    CheckItem(
        id="PP002",
        description_pl="Przycisk awaryjny sprawdzony",
        description_en="Emergency stop button tested",
        category=CheckItemCategory.SAFETY,
        priority=CheckItemPriority.CRITICAL,
        acceptance_criteria="Przycisk natychmiast zatrzymuje maszynę",
        how_to_check="Naciśnij przycisk podczas rozruchu bez formy",
        if_failed="NIE URUCHAMIAJ! Zgłoś do utrzymania ruchu",
    ),
    
    # === MATERIAŁ ===
    CheckItem(
        id="PP003",
        description_pl="Materiał wysuszony wg specyfikacji",
        description_en="Material dried per specification",
        category=CheckItemCategory.MATERIAL,
        priority=CheckItemPriority.CRITICAL,
        acceptance_criteria="Wilgotność poniżej limitu dla materiału",
        how_to_check="Sprawdź czas w suszarce, zmierz wilgotność (jeśli możliwe)",
        if_failed="Kontynuuj suszenie, NIE WTRYSKUJ wilgotnego materiału",
        typical_issues=[
            "Za krótki czas suszenia",
            "Temperatura suszenia za niska",
            "Suszarka przepełniona",
            "Punkt rosy za wysoki"
        ],
        notes="PA, PC, PBT, PET - KRYTYCZNE! Srebrne smugi = wilgoć",
    ),
    CheckItem(
        id="PP004",
        description_pl="Prawidłowy materiał załadowany",
        description_en="Correct material loaded",
        category=CheckItemCategory.MATERIAL,
        priority=CheckItemPriority.CRITICAL,
        acceptance_criteria="Materiał zgodny z kartą technologiczną",
        how_to_check="Sprawdź etykietę na pojemniku vs karta procesu",
        if_failed="Wymień materiał na prawidłowy",
        typical_issues=["Pomylone partie", "Zły kolor masterbatch"],
    ),
    CheckItem(
        id="PP005",
        description_pl="Lej zasypowy czysty (brak zanieczyszczeń)",
        description_en="Hopper clean (no contamination)",
        category=CheckItemCategory.MATERIAL,
        priority=CheckItemPriority.IMPORTANT,
        acceptance_criteria="Brak pozostałości poprzedniego materiału",
        how_to_check="Inspekcja wizualna leja",
        if_failed="Wyczyść lej, przepuść materiał czyszczący",
    ),
    
    # === MASZYNA ===
    CheckItem(
        id="PP006",
        description_pl="Temperatury cylindra osiągnęły zadane wartości",
        description_en="Barrel temperatures reached setpoints",
        category=CheckItemCategory.MACHINE,
        priority=CheckItemPriority.CRITICAL,
        acceptance_criteria="Wszystkie strefy w zakresie ±5°C od zadanych",
        how_to_check="Sprawdź wyświetlacz kontrolera",
        if_failed="Poczekaj na nagrzanie (min. 15-30 min przy stabilnej temp.)",
        requires_value=True,
        value_unit="°C",
        notes="Czas namaczania: min. 15 min po osiągnięciu temperatury",
    ),
    CheckItem(
        id="PP007",
        description_pl="Temperatura formy stabilna",
        description_en="Mold temperature stable",
        category=CheckItemCategory.MOLD,
        priority=CheckItemPriority.CRITICAL,
        acceptance_criteria="Temperatura w zakresie ±3°C od zadanej",
        how_to_check="Sprawdź termostat, zmierz pirometrem powierzchnię formy",
        if_failed="Poczekaj na stabilizację, sprawdź termostat",
        requires_value=True,
        value_unit="°C",
    ),
    CheckItem(
        id="PP008",
        description_pl="Chłodzenie formy podłączone i działa",
        description_en="Mold cooling connected and working",
        category=CheckItemCategory.MOLD,
        priority=CheckItemPriority.CRITICAL,
        acceptance_criteria="Przepływ na wszystkich obiegach, brak wycieków",
        how_to_check="Sprawdź przepływomierze, szukaj wycieków",
        if_failed="Napraw wycieki, udrożnij kanały",
        typical_issues=["Zapchane kanały", "Wycieki na złączkach", "Powietrze w układzie"],
    ),
    CheckItem(
        id="PP009",
        description_pl="Hot runner nagrzany (jeśli dotyczy)",
        description_en="Hot runner heated (if applicable)",
        category=CheckItemCategory.MOLD,
        priority=CheckItemPriority.CRITICAL,
        acceptance_criteria="Wszystkie strefy w zakresie ±5°C",
        how_to_check="Sprawdź kontroler hot runnera",
        if_failed="Diagnozuj problem z grzałką/czujnikiem",
        notes="Nie wtryskuj przy niepełnym nagrzaniu - ryzyko uszkodzenia!",
    ),
    
    # === PROCES ===
    CheckItem(
        id="PP010",
        description_pl="Parametry procesu wczytane z karty",
        description_en="Process parameters loaded from setup card",
        category=CheckItemCategory.PROCESS,
        priority=CheckItemPriority.CRITICAL,
        acceptance_criteria="Wszystkie parametry zgodne z kartą technologiczną",
        how_to_check="Porównaj ustawienia maszyny z kartą procesu",
        if_failed="Skoryguj parametry wg karty",
    ),
    CheckItem(
        id="PP011",
        description_pl="Poduszka stopu w zakresie 2-8mm",
        description_en="Cushion within 2-8mm range",
        category=CheckItemCategory.PROCESS,
        priority=CheckItemPriority.CRITICAL,
        acceptance_criteria="Poduszka stabilna między 2-8mm",
        how_to_check="Sprawdź pozycję ślimaka po wtrysku (kilka cykli)",
        if_failed="Dostosuj dozowanie lub punkt przełączenia",
        requires_value=True,
        value_unit="mm",
        value_min=2.0,
        value_max=8.0,
    ),
    CheckItem(
        id="PP012",
        description_pl="Wykonano 5-10 cykli rozgrzewkowych",
        description_en="5-10 warm-up cycles completed",
        category=CheckItemCategory.PROCESS,
        priority=CheckItemPriority.IMPORTANT,
        acceptance_criteria="Proces stabilny, wypraski OK wizualnie",
        how_to_check="Wykonaj cykle, obserwuj parametry i części",
        if_failed="Kontynuuj cykle aż do stabilizacji",
    ),
    
    # === JAKOŚĆ ===
    CheckItem(
        id="PP013",
        description_pl="Pierwsza sztuka sprawdzona wizualnie",
        description_en="First article visually inspected",
        category=CheckItemCategory.QUALITY,
        priority=CheckItemPriority.CRITICAL,
        acceptance_criteria="Brak widocznych wad: flash, short shot, sink marks",
        how_to_check="Inspekcja wizualna 100%",
        if_failed="Dostosuj proces, nie rozpoczynaj produkcji",
        typical_issues=["Niedolanie", "Wypływki", "Zapadnięcia", "Smugi"],
    ),
    CheckItem(
        id="PP014",
        description_pl="Wymiary krytyczne sprawdzone",
        description_en="Critical dimensions verified",
        category=CheckItemCategory.QUALITY,
        priority=CheckItemPriority.CRITICAL,
        acceptance_criteria="Wymiary w tolerancji wg rysunku",
        how_to_check="Zmierz wymiary krytyczne (min. 3 sztuki)",
        if_failed="Dostosuj proces lub zgłoś do inżyniera",
        notes="Dokumentuj pomiary w karcie kontroli",
    ),
    CheckItem(
        id="PP015",
        description_pl="Masa wypraski stabilna",
        description_en="Part weight stable",
        category=CheckItemCategory.QUALITY,
        priority=CheckItemPriority.IMPORTANT,
        acceptance_criteria="Masa w zakresie ±1% od nominalnej",
        how_to_check="Zważ 5 kolejnych sztuk",
        if_failed="Sprawdź poduszkę, ciśnienie docisku",
        requires_value=True,
        value_unit="g",
    ),
    
    # === DOKUMENTACJA ===
    CheckItem(
        id="PP016",
        description_pl="Karta procesu dostępna przy maszynie",
        description_en="Process card available at machine",
        category=CheckItemCategory.DOCUMENTATION,
        priority=CheckItemPriority.IMPORTANT,
        acceptance_criteria="Aktualna karta procesu na stanowisku",
        how_to_check="Sprawdź obecność i aktualność dokumentu",
        if_failed="Pobierz aktualną kartę z systemu",
    ),
    CheckItem(
        id="PP017",
        description_pl="Wpis startowy w dzienniku produkcji",
        description_en="Startup entry in production log",
        category=CheckItemCategory.DOCUMENTATION,
        priority=CheckItemPriority.IMPORTANT,
        acceptance_criteria="Zapisano: czas startu, operator, numer partii",
        how_to_check="Sprawdź wpis w dzienniku",
        if_failed="Uzupełnij wpis",
    ),
]


# =============================================================================
# WEEKEND/LONG SHUTDOWN RESTART CHECKLIST
# =============================================================================

WEEKEND_RESTART_ITEMS: List[CheckItem] = [
    # Wszystkie punkty z PRE_PRODUCTION plus dodatkowe:
    CheckItem(
        id="WR001",
        description_pl="Odpowietrzenie cylindra przed startem",
        description_en="Barrel purged before startup",
        category=CheckItemCategory.MACHINE,
        priority=CheckItemPriority.CRITICAL,
        acceptance_criteria="3-5 strzałów w powietrze, materiał czysty",
        how_to_check="Wtrysk w powietrze - sprawdź kolor i konsystencję",
        if_failed="Kontynuuj oczyszczanie, rozważ środek czyszczący",
        typical_issues=["Zdegradowany materiał", "Czarne punkty", "Smugi"],
        notes="Po dłuższym postoju materiał może być zdegradowany!",
    ),
    CheckItem(
        id="WR002",
        description_pl="Sprawdzono stan dyszy i pierścienia oporowego",
        description_en="Nozzle and check ring condition verified",
        category=CheckItemCategory.MACHINE,
        priority=CheckItemPriority.IMPORTANT,
        acceptance_criteria="Brak przecieków, zużycia",
        how_to_check="Inspekcja wizualna, sprawdź stabilność poduszki",
        if_failed="Wymień uszczelnienia lub komponenty",
    ),
    CheckItem(
        id="WR003",
        description_pl="Forma sprawdzona po otwarciu (rdza, kondensacja)",
        description_en="Mold inspected after opening (rust, condensation)",
        category=CheckItemCategory.MOLD,
        priority=CheckItemPriority.IMPORTANT,
        acceptance_criteria="Brak rdzy, wilgoci na powierzchni gniazda",
        how_to_check="Inspekcja wizualna przed pierwszym cyklem",
        if_failed="Wyczyść, usuń rdzę, wysusz formę",
        typical_issues=["Kondensacja po weekendzie", "Rdza na stali"],
    ),
    CheckItem(
        id="WR004",
        description_pl="Olej hydrauliczny na właściwym poziomie",
        description_en="Hydraulic oil at proper level",
        category=CheckItemCategory.MACHINE,
        priority=CheckItemPriority.IMPORTANT,
        acceptance_criteria="Poziom w zakresie MIN-MAX",
        how_to_check="Sprawdź wziernik poziomu oleju",
        if_failed="Dolej olej tego samego typu",
    ),
    CheckItem(
        id="WR005",
        description_pl="Smar na kolumnach i prowadnicach",
        description_en="Lubrication on tie bars and guides",
        category=CheckItemCategory.MACHINE,
        priority=CheckItemPriority.RECOMMENDED,
        acceptance_criteria="Cienka warstwa smaru na ruchomych elementach",
        how_to_check="Inspekcja wizualna i dotykowa",
        if_failed="Nasmaruj wg instrukcji",
    ),
    CheckItem(
        id="WR006",
        description_pl="Rozgrzewka wydłużona do 10-15 cykli",
        description_en="Extended warm-up of 10-15 cycles",
        category=CheckItemCategory.PROCESS,
        priority=CheckItemPriority.IMPORTANT,
        acceptance_criteria="Proces całkowicie stabilny",
        how_to_check="Monitoruj parametry przez wydłużony czas",
        if_failed="Kontynuuj aż do pełnej stabilizacji",
        notes="Po dłuższym postoju forma wymaga więcej czasu na nagrzanie",
    ),
]


# =============================================================================
# MATERIAL CHANGE CHECKLIST
# =============================================================================

MATERIAL_CHANGE_ITEMS: List[CheckItem] = [
    CheckItem(
        id="MC001",
        description_pl="Sprawdzono kompatybilność materiałów (stary/nowy)",
        description_en="Material compatibility verified (old/new)",
        category=CheckItemCategory.MATERIAL,
        priority=CheckItemPriority.CRITICAL,
        acceptance_criteria="Materiały kompatybilne lub wymagane oczyszczenie",
        how_to_check="Sprawdź tabele kompatybilności lub dokumentację",
        if_failed="Użyj materiału czyszczącego pośredniego",
        typical_issues=["ABS→PC wymaga purge", "PA→POM ryzyko degradacji"],
        notes="Różne temperatury przetwórstwa mogą wymagać etapowej zmiany!",
    ),
    CheckItem(
        id="MC002",
        description_pl="Lej zasypowy całkowicie opróżniony",
        description_en="Hopper completely emptied",
        category=CheckItemCategory.MATERIAL,
        priority=CheckItemPriority.CRITICAL,
        acceptance_criteria="Brak pozostałości starego materiału",
        how_to_check="Inspekcja wizualna, użyj sprężonego powietrza",
        if_failed="Usuń resztki, przepłucz lejem",
    ),
    CheckItem(
        id="MC003",
        description_pl="Cylinder oczyszczony materiałem czyszczącym",
        description_en="Barrel purged with purging compound",
        category=CheckItemCategory.MACHINE,
        priority=CheckItemPriority.CRITICAL,
        acceptance_criteria="Materiał wychodzący czysty, bez zmiany koloru",
        how_to_check="Wtryski w powietrze do uzyskania czystego stopu",
        if_failed="Kontynuuj czyszczenie lub rozgrzej cylinder",
        notes="Ilość materiału czyszczącego: 3-5x objętość strzału",
    ),
    CheckItem(
        id="MC004",
        description_pl="Temperatury dostosowane do nowego materiału",
        description_en="Temperatures adjusted for new material",
        category=CheckItemCategory.MACHINE,
        priority=CheckItemPriority.CRITICAL,
        acceptance_criteria="Temperatury wg specyfikacji nowego materiału",
        how_to_check="Sprawdź kartę materiałową, ustaw temperatury",
        if_failed="Skoryguj temperatury przed startem produkcji",
        notes="Przy zmianie na wyższą temp. - etapowo po 10-20°C",
    ),
    CheckItem(
        id="MC005",
        description_pl="Suszenie nowego materiału zweryfikowane",
        description_en="New material drying verified",
        category=CheckItemCategory.MATERIAL,
        priority=CheckItemPriority.CRITICAL,
        acceptance_criteria="Materiał wysuszony wg specyfikacji",
        how_to_check="Sprawdź czas i temperaturę suszenia",
        if_failed="Suszyć wymagany czas przed produkcją",
    ),
    CheckItem(
        id="MC006",
        description_pl="Parametry procesu dostosowane do nowego materiału",
        description_en="Process parameters adjusted for new material",
        category=CheckItemCategory.PROCESS,
        priority=CheckItemPriority.CRITICAL,
        acceptance_criteria="Ciśnienia, prędkości, czasy wg specyfikacji",
        how_to_check="Porównaj z kartą procesu dla nowego materiału",
        if_failed="Ustaw parametry wg dokumentacji",
    ),
    CheckItem(
        id="MC007",
        description_pl="Pierwsze sztuki z nowego materiału sprawdzone",
        description_en="First shots with new material inspected",
        category=CheckItemCategory.QUALITY,
        priority=CheckItemPriority.CRITICAL,
        acceptance_criteria="Brak wad, wymiary OK",
        how_to_check="Inspekcja wizualna + pomiar wymiarów krytycznych",
        if_failed="Optymalizuj proces dla nowego materiału",
    ),
    CheckItem(
        id="MC008",
        description_pl="Dokumentacja zmiany materiału uzupełniona",
        description_en="Material change documentation completed",
        category=CheckItemCategory.DOCUMENTATION,
        priority=CheckItemPriority.IMPORTANT,
        acceptance_criteria="Wpis w dzienniku: stary→nowy materiał, ilość purge",
        how_to_check="Sprawdź wpis w dokumentacji",
        if_failed="Uzupełnij dokumentację",
    ),
]


# =============================================================================
# MOLD CHANGE CHECKLIST
# =============================================================================

MOLD_CHANGE_ITEMS: List[CheckItem] = [
    CheckItem(
        id="MO001",
        description_pl="Poprzednia forma zabezpieczona antykorozyjnie",
        description_en="Previous mold protected with anti-corrosion",
        category=CheckItemCategory.MOLD,
        priority=CheckItemPriority.IMPORTANT,
        acceptance_criteria="Preparat antykorozyjny nałożony",
        how_to_check="Potwierdź zabezpieczenie przed magazynowaniem",
        if_failed="Nałóż preparat przed odstawieniem formy",
    ),
    CheckItem(
        id="MO002",
        description_pl="Nowa forma sprawdzona przed montażem",
        description_en="New mold inspected before installation",
        category=CheckItemCategory.MOLD,
        priority=CheckItemPriority.CRITICAL,
        acceptance_criteria="Brak uszkodzeń, rdzy, zanieczyszczeń",
        how_to_check="Inspekcja wizualna powierzchni formujących",
        if_failed="Wyczyść lub napraw przed montażem",
    ),
    CheckItem(
        id="MO003",
        description_pl="Pierścień centrujący pasuje do płyty maszyny",
        description_en="Locating ring fits machine platen",
        category=CheckItemCategory.MOLD,
        priority=CheckItemPriority.CRITICAL,
        acceptance_criteria="Prawidłowe centrowanie formy",
        how_to_check="Sprawdź dopasowanie przed zaciskiem",
        if_failed="Użyj adaptera lub innej maszyny",
    ),
    CheckItem(
        id="MO004",
        description_pl="Siła zwarcia ustawiona wg specyfikacji formy",
        description_en="Clamping force set per mold specification",
        category=CheckItemCategory.MACHINE,
        priority=CheckItemPriority.CRITICAL,
        acceptance_criteria="Siła w zakresie zalecanym dla formy",
        how_to_check="Sprawdź specyfikację formy, ustaw siłę",
        if_failed="Skoryguj siłę zwarcia",
        requires_value=True,
        value_unit="kN",
        notes="Za wysoka siła = uszkodzenie formy/odpowietrzenia",
    ),
    CheckItem(
        id="MO005",
        description_pl="Wysokość formy ustawiona prawidłowo",
        description_en="Mold height adjusted correctly",
        category=CheckItemCategory.MACHINE,
        priority=CheckItemPriority.CRITICAL,
        acceptance_criteria="Forma zamyka się równomiernie",
        how_to_check="Sprawdź zamknięcie formy, równoległość płyt",
        if_failed="Wyreguluj wysokość formy",
    ),
    CheckItem(
        id="MO006",
        description_pl="Chłodzenie podłączone wg schematu",
        description_en="Cooling connected per diagram",
        category=CheckItemCategory.MOLD,
        priority=CheckItemPriority.CRITICAL,
        acceptance_criteria="Wszystkie obiegi podłączone, brak wycieków",
        how_to_check="Sprawdź schemat chłodzenia, podłącz, testuj przepływ",
        if_failed="Podłącz prawidłowo wg schematu",
        notes="Zamiana IN/OUT może powodować problemy z jakością!",
    ),
    CheckItem(
        id="MO007",
        description_pl="Wypychacze działają prawidłowo",
        description_en="Ejectors working properly",
        category=CheckItemCategory.MOLD,
        priority=CheckItemPriority.CRITICAL,
        acceptance_criteria="Pełny skok, równomierny ruch",
        how_to_check="Testuj wypychanie ręcznie i automatycznie",
        if_failed="Sprawdź blokady, smar, uszkodzenia",
    ),
    CheckItem(
        id="MO008",
        description_pl="Suwaki/rdzenie boczne działają prawidłowo",
        description_en="Slides/side cores working properly",
        category=CheckItemCategory.MOLD,
        priority=CheckItemPriority.CRITICAL,
        acceptance_criteria="Pełny skok, sekwencja prawidłowa",
        how_to_check="Testuj ruch suwaków, sprawdź wyłączniki",
        if_failed="Diagnozuj przyczynę, napraw przed produkcją",
        notes="Dotyczy tylko form z suwakami",
    ),
    CheckItem(
        id="MO009",
        description_pl="Dysza dotyka tulei wlewowej bez luzów",
        description_en="Nozzle seats properly in sprue bushing",
        category=CheckItemCategory.MOLD,
        priority=CheckItemPriority.CRITICAL,
        acceptance_criteria="Pełny kontakt, brak wycieków",
        how_to_check="Sprawdź kontakt dyszy, obserwuj przy wtrysku",
        if_failed="Wyreguluj docisk dyszy",
    ),
    CheckItem(
        id="MO010",
        description_pl="Parametry procesu wczytane dla tej formy",
        description_en="Process parameters loaded for this mold",
        category=CheckItemCategory.PROCESS,
        priority=CheckItemPriority.CRITICAL,
        acceptance_criteria="Parametry zgodne z kartą procesu",
        how_to_check="Wczytaj recepturę lub ustaw ręcznie",
        if_failed="Wprowadź prawidłowe parametry",
    ),
]


# =============================================================================
# QUALITY VERIFICATION CHECKLIST (HOURLY)
# =============================================================================

QUALITY_CHECK_ITEMS: List[CheckItem] = [
    CheckItem(
        id="QC001",
        description_pl="Inspekcja wizualna próbki",
        description_en="Visual inspection of sample",
        category=CheckItemCategory.QUALITY,
        priority=CheckItemPriority.CRITICAL,
        acceptance_criteria="Brak wad wizualnych wg wzorca",
        how_to_check="Porównaj z wzorcem (golden sample)",
        if_failed="Zatrzymaj produkcję, zidentyfikuj przyczynę",
        typical_issues=["Flash", "Sink marks", "Short shot", "Burn marks"],
    ),
    CheckItem(
        id="QC002",
        description_pl="Wymiar krytyczny #1 w tolerancji",
        description_en="Critical dimension #1 within tolerance",
        category=CheckItemCategory.QUALITY,
        priority=CheckItemPriority.CRITICAL,
        acceptance_criteria="Wymiar w tolerancji rysunkowej",
        how_to_check="Zmierz suwmiarką/mikrometrem",
        if_failed="Dostosuj proces lub zatrzymaj",
        requires_value=True,
        value_unit="mm",
    ),
    CheckItem(
        id="QC003",
        description_pl="Masa wypraski stabilna",
        description_en="Part weight stable",
        category=CheckItemCategory.QUALITY,
        priority=CheckItemPriority.IMPORTANT,
        acceptance_criteria="Masa w zakresie ±1% od nominalnej",
        how_to_check="Zważ 3 sztuki z ostatniego cyklu",
        if_failed="Sprawdź poduszkę, docisk",
        requires_value=True,
        value_unit="g",
    ),
    CheckItem(
        id="QC004",
        description_pl="Parametry procesu stabilne",
        description_en="Process parameters stable",
        category=CheckItemCategory.PROCESS,
        priority=CheckItemPriority.IMPORTANT,
        acceptance_criteria="Parametry w zakresie ±5% od nominalnych",
        how_to_check="Sprawdź wyświetlacz maszyny",
        if_failed="Zidentyfikuj przyczynę zmian",
    ),
    CheckItem(
        id="QC005",
        description_pl="Poduszka stopu w zakresie",
        description_en="Cushion within range",
        category=CheckItemCategory.PROCESS,
        priority=CheckItemPriority.IMPORTANT,
        acceptance_criteria="Poduszka stabilna 2-8mm",
        how_to_check="Obserwuj przez kilka cykli",
        if_failed="Sprawdź pierścień oporowy, dozowanie",
        requires_value=True,
        value_unit="mm",
        value_min=2.0,
        value_max=8.0,
    ),
    CheckItem(
        id="QC006",
        description_pl="Wpis w karcie kontroli jakości",
        description_en="Entry in quality control card",
        category=CheckItemCategory.DOCUMENTATION,
        priority=CheckItemPriority.IMPORTANT,
        acceptance_criteria="Wszystkie pomiary zapisane",
        how_to_check="Sprawdź kompletność karty",
        if_failed="Uzupełnij brakujące wpisy",
    ),
]


# =============================================================================
# SHIFT HANDOVER CHECKLIST
# =============================================================================

SHIFT_HANDOVER_ITEMS: List[CheckItem] = [
    CheckItem(
        id="SH001",
        description_pl="Stan produkcji przekazany (ilość OK/NOK)",
        description_en="Production status handed over (OK/NOK count)",
        category=CheckItemCategory.DOCUMENTATION,
        priority=CheckItemPriority.CRITICAL,
        acceptance_criteria="Ilości zapisane i przekazane",
        how_to_check="Sprawdź liczniki, zapisz w dzienniku",
        if_failed="Policz i uzupełnij dane",
    ),
    CheckItem(
        id="SH002",
        description_pl="Problemy w czasie zmiany zgłoszone",
        description_en="Shift issues reported",
        category=CheckItemCategory.DOCUMENTATION,
        priority=CheckItemPriority.CRITICAL,
        acceptance_criteria="Wszystkie problemy udokumentowane",
        how_to_check="Przejrzyj dziennik, przekaż ustnie",
        if_failed="Uzupełnij informacje o problemach",
    ),
    CheckItem(
        id="SH003",
        description_pl="Bieżące parametry procesu udokumentowane",
        description_en="Current process parameters documented",
        category=CheckItemCategory.PROCESS,
        priority=CheckItemPriority.IMPORTANT,
        acceptance_criteria="Parametry zapisane jeśli zmienione",
        how_to_check="Porównaj z kartą, zapisz zmiany",
        if_failed="Udokumentuj aktualne parametry",
    ),
    CheckItem(
        id="SH004",
        description_pl="Stan materiału (ilość w leju)",
        description_en="Material status (quantity in hopper)",
        category=CheckItemCategory.MATERIAL,
        priority=CheckItemPriority.IMPORTANT,
        acceptance_criteria="Szacunkowa ilość przekazana",
        how_to_check="Oceń wizualnie, poinformuj następną zmianę",
        if_failed="Oceń i przekaż informację",
    ),
    CheckItem(
        id="SH005",
        description_pl="Planowane działania dla następnej zmiany",
        description_en="Planned actions for next shift",
        category=CheckItemCategory.DOCUMENTATION,
        priority=CheckItemPriority.RECOMMENDED,
        acceptance_criteria="Informacje przekazane",
        how_to_check="Poinformuj następną zmianę",
        if_failed="Przekaż istotne informacje",
    ),
]


# =============================================================================
# CHECKLIST DEFINITIONS
# =============================================================================

CHECKLISTS: Dict[ChecklistType, Checklist] = {
    ChecklistType.PRE_PRODUCTION: Checklist(
        id="CL001",
        type=ChecklistType.PRE_PRODUCTION,
        name_pl="Checklist uruchomienia produkcji",
        name_en="Pre-production startup checklist",
        description="Kompletna lista kontrolna przed rozpoczęciem produkcji",
        items=PRE_PRODUCTION_ITEMS,
        estimated_time_min=15,
        requires_supervisor_approval=False,
    ),
    ChecklistType.WEEKEND_RESTART: Checklist(
        id="CL002",
        type=ChecklistType.WEEKEND_RESTART,
        name_pl="Checklist restartu po przerwie",
        name_en="Weekend/shutdown restart checklist",
        description="Lista kontrolna po dłuższym przestoju (weekend, święta)",
        items=PRE_PRODUCTION_ITEMS + WEEKEND_RESTART_ITEMS,  # Rozszerzona
        estimated_time_min=25,
        requires_supervisor_approval=True,
    ),
    ChecklistType.MATERIAL_CHANGE: Checklist(
        id="CL003",
        type=ChecklistType.MATERIAL_CHANGE,
        name_pl="Checklist zmiany materiału",
        name_en="Material change checklist",
        description="Lista kontrolna przy zmianie materiału/koloru",
        items=MATERIAL_CHANGE_ITEMS,
        estimated_time_min=20,
        requires_supervisor_approval=False,
    ),
    ChecklistType.MOLD_CHANGE: Checklist(
        id="CL004",
        type=ChecklistType.MOLD_CHANGE,
        name_pl="Checklist zmiany formy",
        name_en="Mold change checklist",
        description="Lista kontrolna przy montażu nowej formy",
        items=MOLD_CHANGE_ITEMS,
        estimated_time_min=30,
        requires_supervisor_approval=True,
    ),
    ChecklistType.QUALITY_CHECK: Checklist(
        id="CL005",
        type=ChecklistType.QUALITY_CHECK,
        name_pl="Checklist kontroli jakości",
        name_en="Quality verification checklist",
        description="Okresowa kontrola jakości (co godzinę)",
        items=QUALITY_CHECK_ITEMS,
        estimated_time_min=5,
        requires_supervisor_approval=False,
    ),
    ChecklistType.SHIFT_HANDOVER: Checklist(
        id="CL006",
        type=ChecklistType.SHIFT_HANDOVER,
        name_pl="Checklist przekazania zmiany",
        name_en="Shift handover checklist",
        description="Lista kontrolna przy przekazaniu zmiany",
        items=SHIFT_HANDOVER_ITEMS,
        estimated_time_min=10,
        requires_supervisor_approval=False,
    ),
}


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def get_checklist(checklist_type: ChecklistType) -> Checklist:
    """Pobiera checklistę danego typu."""
    return CHECKLISTS.get(checklist_type)


def get_critical_items(checklist_type: ChecklistType) -> List[CheckItem]:
    """Pobiera tylko krytyczne elementy checklisty."""
    checklist = get_checklist(checklist_type)
    if checklist:
        return [item for item in checklist.items if item.priority == CheckItemPriority.CRITICAL]
    return []


def validate_checklist_results(
    checklist_type: ChecklistType,
    results: List[ChecklistResult]
) -> Dict[str, Any]:
    """
    Waliduje wyniki wypełnionej checklisty.
    
    Args:
        checklist_type: Typ checklisty
        results: Lista wyników
    
    Returns:
        Podsumowanie walidacji
    """
    checklist = get_checklist(checklist_type)
    if not checklist:
        return {"valid": False, "error": "Unknown checklist type"}
    
    result_map = {r.item_id: r for r in results}
    
    validation = {
        "valid": True,
        "checklist_type": checklist_type.value,
        "total_items": len(checklist.items),
        "checked_items": len(results),
        "critical_ok": 0,
        "critical_failed": 0,
        "critical_missing": 0,
        "warnings": [],
        "blocking_issues": [],
    }
    
    for item in checklist.items:
        result = result_map.get(item.id)
        
        if item.priority == CheckItemPriority.CRITICAL:
            if not result:
                validation["critical_missing"] += 1
                validation["blocking_issues"].append(
                    f"BRAK: {item.description_pl}"
                )
            elif result.status == CheckStatus.NOT_OK:
                validation["critical_failed"] += 1
                validation["blocking_issues"].append(
                    f"NIE OK: {item.description_pl}"
                )
            elif result.status == CheckStatus.OK:
                validation["critical_ok"] += 1
        
        # Sprawdź wartości liczbowe
        if item.requires_value and result and result.value is not None:
            if item.value_min is not None and result.value < item.value_min:
                validation["warnings"].append(
                    f"{item.description_pl}: {result.value} < min {item.value_min}"
                )
            if item.value_max is not None and result.value > item.value_max:
                validation["warnings"].append(
                    f"{item.description_pl}: {result.value} > max {item.value_max}"
                )
    
    # Finalna walidacja
    if validation["critical_failed"] > 0 or validation["critical_missing"] > 0:
        validation["valid"] = False
        validation["message"] = "NIE MOŻNA ROZPOCZĄĆ PRODUKCJI - elementy krytyczne nie spełnione"
    else:
        validation["message"] = "Wszystkie elementy krytyczne OK - można rozpocząć produkcję"
    
    return validation


def export_checklist_to_dict(checklist_type: ChecklistType) -> Dict[str, Any]:
    """Eksportuje checklistę do formatu JSON."""
    checklist = get_checklist(checklist_type)
    if not checklist:
        return {}
    
    return {
        "id": checklist.id,
        "type": checklist.type.value,
        "name_pl": checklist.name_pl,
        "name_en": checklist.name_en,
        "description": checklist.description,
        "estimated_time_min": checklist.estimated_time_min,
        "requires_supervisor_approval": checklist.requires_supervisor_approval,
        "items": [
            {
                "id": item.id,
                "description_pl": item.description_pl,
                "description_en": item.description_en,
                "category": item.category.value,
                "priority": item.priority.value,
                "acceptance_criteria": item.acceptance_criteria,
                "how_to_check": item.how_to_check,
                "if_failed": item.if_failed,
                "typical_issues": item.typical_issues,
                "notes": item.notes,
                "requires_value": item.requires_value,
                "value_unit": item.value_unit,
                "value_min": item.value_min,
                "value_max": item.value_max,
            }
            for item in checklist.items
        ],
        "summary": {
            "total": len(checklist.items),
            "critical": len([i for i in checklist.items if i.priority == CheckItemPriority.CRITICAL]),
            "important": len([i for i in checklist.items if i.priority == CheckItemPriority.IMPORTANT]),
            "recommended": len([i for i in checklist.items if i.priority == CheckItemPriority.RECOMMENDED]),
        }
    }


# =============================================================================
# MAIN (TEST)
# =============================================================================

if __name__ == "__main__":
    # Test wyświetlenia checklisty
    logger.info("=" * 60)
    logger.info("CHECKLIST URUCHOMIENIA PRODUKCJI")
    logger.info("=" * 60)
    
    checklist = get_checklist(ChecklistType.PRE_PRODUCTION)
    logger.info(f"\nNazwa: {checklist.name_pl}")
    logger.info(f"Szacowany czas: {checklist.estimated_time_min} min")
    logger.info(f"Elementów: {len(checklist.items)}")
    
    logger.info("\n--- ELEMENTY KRYTYCZNE ---")
    for item in get_critical_items(ChecklistType.PRE_PRODUCTION):
        logger.info(f"\n[{item.id}] {item.description_pl}")
        logger.info(f"    Akceptacja: {item.acceptance_criteria}")
        logger.info(f"    Jak sprawdzić: {item.how_to_check}")
        if item.if_failed:
            logger.info(f"    Jeśli nie OK: {item.if_failed}")
