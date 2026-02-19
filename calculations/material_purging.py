"""
ARGUS v4.1 - Material Purging & Cleaning Module
Procedury czyszczenia przy zmianie materiału.

Zawiera:
- Matryca kompatybilności materiałów
- Procedury płukania dla przejść między materiałami
- Materiały do płukania (purge compounds)
- Obliczanie ilości materiału do przepłukania
- Sekwencje temperaturowe
"""

from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum
from functools import lru_cache


# =============================================================================
# ENUMERACJE
# =============================================================================

class PurgeType(str, Enum):
    """Typ materiału do płukania."""
    DIRECT = "direct"  # Bezpośrednia zmiana (materiały kompatybilne)
    INTERMEDIATE = "intermediate"  # Przez materiał pośredni
    PURGE_COMPOUND = "purge_compound"  # Specjalny compound czyszczący
    MECHANICAL = "mechanical"  # Wymaga czyszczenia mechanicznego


class PurgeDifficulty(str, Enum):
    """Trudność zmiany materiału."""
    EASY = "easy"  # Prosta zmiana
    MODERATE = "moderate"  # Standardowa procedura
    DIFFICULT = "difficult"  # Wymaga uwagi
    VERY_DIFFICULT = "very_difficult"  # Długa procedura
    CRITICAL = "critical"  # Wymaga demontażu/czyszczenia mechanicznego


class ContaminationRisk(str, Enum):
    """Ryzyko kontaminacji."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class MaterialGroup(str, Enum):
    """Grupa materiałowa dla kompatybilności."""
    POLYOLEFINS = "polyolefins"  # PE, PP
    STYRENICS = "styrenics"  # PS, ABS, SAN, ASA
    ENGINEERING = "engineering"  # PA, PC, POM, PBT
    HIGH_TEMP = "high_temp"  # PPS, PEEK, PEI, LCP
    ELASTOMERS = "elastomers"  # TPE, TPU
    ACRYLICS = "acrylics"  # PMMA
    FLUOROPOLYMERS = "fluoropolymers"  # PTFE, PVDF


# =============================================================================
# DATACLASSES
# =============================================================================

@dataclass
class PurgeRecommendation:
    """Rekomendacja płukania przy zmianie materiału."""
    from_material: str
    to_material: str
    purge_type: PurgeType
    difficulty: PurgeDifficulty
    contamination_risk: ContaminationRisk
    
    # Procedura
    purge_material: str  # Materiał do płukania
    purge_temp_c: int  # Temperatura płukania
    purge_amount_kg: float  # Ilość materiału (orientacyjna dla 50mm ślimaka)
    purge_cycles: int  # Liczba cykli płukania
    
    # Czasy
    total_time_min: int  # Całkowity czas procedury
    soak_time_min: int  # Czas namaczania (dla purge compounds)
    
    # Instrukcje
    procedure_steps: List[str]
    warnings: List[str]
    tips: List[str]


@dataclass
class TemperatureTransition:
    """Sekwencja temperaturowa przy zmianie materiału."""
    from_material: str
    to_material: str
    from_temp_c: int
    to_temp_c: int
    transition_steps: List[Dict[str, Any]]
    hold_time_min: int
    notes: List[str]


@dataclass
class PurgeCompound:
    """Compound czyszczący."""
    name: str
    manufacturer: str
    type: str  # mechanical, chemical, universal
    temp_range_c: Tuple[int, int]
    suitable_for: List[str]  # Lista materiałów
    effectiveness: int  # 1-5
    cost_level: str  # low, medium, high
    notes: List[str]


# =============================================================================
# BAZA KOMPATYBILNOŚCI MATERIAŁÓW
# =============================================================================

# Temperatura przetwórstwa (środek zakresu)
PROCESSING_TEMPS: Dict[str, int] = {
    "PE_LD": 180,
    "PE_HD": 200,
    "PP": 220,
    "PS": 200,
    "ABS": 230,
    "SAN": 230,
    "ASA": 240,
    "PMMA": 240,
    "PC": 290,
    "PC_ABS": 260,
    "PA6": 250,
    "PA66": 280,
    "PA6_GF30": 260,
    "PA66_GF30": 290,
    "POM": 200,
    "PBT": 250,
    "PET": 280,
    "TPE": 200,
    "TPU": 210,
    "PPS": 320,
    "PEEK": 380,
}

# Grupy materiałowe
MATERIAL_GROUPS: Dict[str, MaterialGroup] = {
    "PE_LD": MaterialGroup.POLYOLEFINS,
    "PE_HD": MaterialGroup.POLYOLEFINS,
    "PP": MaterialGroup.POLYOLEFINS,
    "PS": MaterialGroup.STYRENICS,
    "ABS": MaterialGroup.STYRENICS,
    "SAN": MaterialGroup.STYRENICS,
    "ASA": MaterialGroup.STYRENICS,
    "PMMA": MaterialGroup.ACRYLICS,
    "PC": MaterialGroup.ENGINEERING,
    "PC_ABS": MaterialGroup.ENGINEERING,
    "PA6": MaterialGroup.ENGINEERING,
    "PA66": MaterialGroup.ENGINEERING,
    "PA6_GF30": MaterialGroup.ENGINEERING,
    "PA66_GF30": MaterialGroup.ENGINEERING,
    "POM": MaterialGroup.ENGINEERING,
    "PBT": MaterialGroup.ENGINEERING,
    "PET": MaterialGroup.ENGINEERING,
    "TPE": MaterialGroup.ELASTOMERS,
    "TPU": MaterialGroup.ELASTOMERS,
    "PPS": MaterialGroup.HIGH_TEMP,
    "PEEK": MaterialGroup.HIGH_TEMP,
}

# Matryca kompatybilności (0-4: 0=niekompatybilne, 4=w pełni kompatybilne)
# Używamy symetrycznej matrycy - przejście A→B ma taką samą trudność jak B→A
COMPATIBILITY_MATRIX: Dict[str, Dict[str, int]] = {
    # Poliolefiny (PE, PP) - kompatybilne między sobą
    "PE_LD": {"PE_HD": 4, "PP": 3, "PS": 2, "ABS": 1, "PC": 0, "PA6": 0, "POM": 1},
    "PE_HD": {"PE_LD": 4, "PP": 4, "PS": 2, "ABS": 1, "PC": 0, "PA6": 0, "POM": 1},
    "PP": {"PE_LD": 3, "PE_HD": 4, "PS": 2, "ABS": 2, "PC": 0, "PA6": 0, "POM": 1},
    
    # Styrenowe (PS, ABS, SAN, ASA) - dobrze kompatybilne
    "PS": {"ABS": 4, "SAN": 4, "PMMA": 3, "PC": 1, "PP": 2},
    "ABS": {"PS": 4, "SAN": 4, "ASA": 4, "PMMA": 3, "PC_ABS": 4, "PC": 2, "PP": 2},
    "SAN": {"PS": 4, "ABS": 4, "PMMA": 3},
    "ASA": {"ABS": 4, "SAN": 3, "PMMA": 3, "PC_ABS": 3},
    
    # PC i blendy
    "PC": {"PC_ABS": 4, "ABS": 2, "PMMA": 2, "PBT": 2, "PA6": 1, "POM": 0},
    "PC_ABS": {"PC": 4, "ABS": 4, "ASA": 3, "PMMA": 2},
    
    # Poliamidy - wrażliwe na degradację innych materiałów
    "PA6": {"PA66": 3, "PA6_GF30": 4, "PA66_GF30": 3, "PP": 0, "PC": 1, "POM": 0},
    "PA66": {"PA6": 3, "PA66_GF30": 4, "PA6_GF30": 3, "PC": 1, "POM": 0},
    "PA6_GF30": {"PA6": 4, "PA66_GF30": 4, "PA66": 3},
    "PA66_GF30": {"PA66": 4, "PA6_GF30": 4, "PA6": 3},
    
    # POM - NIE mieszać z PC, PA (degradacja!)
    "POM": {"PP": 2, "PE_HD": 2, "PA6": 0, "PA66": 0, "PC": 0},
    
    # Poliestry
    "PBT": {"PET": 3, "PC": 2, "PA6": 1},
    "PET": {"PBT": 3, "PC": 2},
    
    # Elastomery
    "TPE": {"TPU": 3, "PP": 2, "ABS": 1},
    "TPU": {"TPE": 3, "ABS": 2, "PC": 1},
    
    # PMMA
    "PMMA": {"PS": 3, "ABS": 3, "SAN": 3, "PC": 2, "ASA": 3},
}


# Materiały pośrednie do płukania
INTERMEDIATE_MATERIALS: Dict[Tuple[str, str], str] = {
    # Z poliolefin do inżynieryjnych - przez PS lub ABS
    ("PP", "PC"): "ABS",
    ("PE_HD", "PC"): "ABS",
    ("PP", "PA6"): "PMMA",  # PMMA jako neutralny
    
    # Z POM do PA - PRZEZ PP (ważne!)
    ("POM", "PA6"): "PP",
    ("POM", "PA66"): "PP",
    ("PA6", "POM"): "PP",
    ("PA66", "POM"): "PP",
    
    # Z POM do PC - przez PP lub PMMA
    ("POM", "PC"): "PP",
    ("PC", "POM"): "PMMA",
}


# =============================================================================
# PURGE COMPOUNDS
# =============================================================================

PURGE_COMPOUNDS: Dict[str, PurgeCompound] = {
    "ASACLEAN_PF": PurgeCompound(
        name="Asaclean PF",
        manufacturer="Asahi Kasei",
        type="mechanical",
        temp_range_c=(180, 300),
        suitable_for=["ABS", "PC", "PA", "PBT", "POM", "PMMA"],
        effectiveness=4,
        cost_level="medium",
        notes=["Dobry do czyszczenia po kolorach", "Nie dla PVC"],
    ),
    "ASACLEAN_NCR": PurgeCompound(
        name="Asaclean NCR (Non-Carbonizing)",
        manufacturer="Asahi Kasei",
        type="chemical",
        temp_range_c=(200, 350),
        suitable_for=["PC", "PA66", "PBT", "PPS", "engineering"],
        effectiveness=5,
        cost_level="high",
        notes=["Do trudnych zmian", "Świetny do węgla"],
    ),
    "DYNA_PURGE_M": PurgeCompound(
        name="Dyna-Purge M",
        manufacturer="Shuman Plastics",
        type="mechanical",
        temp_range_c=(170, 280),
        suitable_for=["PE", "PP", "PS", "ABS", "general"],
        effectiveness=3,
        cost_level="low",
        notes=["Ekonomiczny", "Do prostych zmian"],
    ),
    "ULTRA_PURGE_5500": PurgeCompound(
        name="Ultra Purge 5500",
        manufacturer="Ultra Plast",
        type="universal",
        temp_range_c=(180, 320),
        suitable_for=["all"],
        effectiveness=4,
        cost_level="medium",
        notes=["Uniwersalny", "Dobry do hot runnerów"],
    ),
    "POLYCLEAN_HC": PurgeCompound(
        name="Polyclean HC",
        manufacturer="Chem-Trend",
        type="chemical",
        temp_range_c=(220, 400),
        suitable_for=["high_temp", "PEEK", "PPS", "PEI"],
        effectiveness=5,
        cost_level="high",
        notes=["Do wysokotemperaturowych", "Aktywny chemicznie"],
    ),
    # Materiał "uniwersalny" - PMMA lub PP
    "PMMA_NATURAL": PurgeCompound(
        name="PMMA naturalny",
        manufacturer="generic",
        type="intermediate",
        temp_range_c=(200, 280),
        suitable_for=["PC", "ABS", "PS", "PMMA", "SAN"],
        effectiveness=3,
        cost_level="low",
        notes=["Tani materiał pośredni", "Dobra widoczność"],
    ),
    "PP_NATURAL": PurgeCompound(
        name="PP naturalny",
        manufacturer="generic",
        type="intermediate",
        temp_range_c=(180, 250),
        suitable_for=["PE", "PP", "POM", "PA"],
        effectiveness=3,
        cost_level="low",
        notes=["Najtańszy pośredni", "Nie dla PC!"],
    ),
}


# =============================================================================
# FUNKCJE GŁÓWNE
# =============================================================================

def get_compatibility_score(from_material: str, to_material: str) -> int:
    """
    Pobierz ocenę kompatybilności między materiałami (0-4).
    
    0 = niekompatybilne (wymaga czyszczenia mechanicznego)
    1 = trudne (wymaga purge compound)
    2 = średnie (wymaga materiału pośredniego)
    3 = dobre (bezpośrednie płukanie, więcej materiału)
    4 = bardzo dobre (bezpośrednia zamiana)
    """
    from_mat = from_material.upper()
    to_mat = to_material.upper()
    
    if from_mat == to_mat:
        return 4
    
    # Sprawdź bezpośrednio w matrycy
    if from_mat in COMPATIBILITY_MATRIX:
        if to_mat in COMPATIBILITY_MATRIX[from_mat]:
            return COMPATIBILITY_MATRIX[from_mat][to_mat]
    
    # Sprawdź odwrotnie (matryca symetryczna)
    if to_mat in COMPATIBILITY_MATRIX:
        if from_mat in COMPATIBILITY_MATRIX[to_mat]:
            return COMPATIBILITY_MATRIX[to_mat][from_mat]
    
    # Domyślnie sprawdź grupy
    from_group = MATERIAL_GROUPS.get(from_mat)
    to_group = MATERIAL_GROUPS.get(to_mat)
    
    if from_group and to_group:
        if from_group == to_group:
            return 3  # Ta sama grupa
        elif from_group == MaterialGroup.POLYOLEFINS and to_group == MaterialGroup.ENGINEERING:
            return 1  # Poliolefiny do inżynieryjnych - trudne
        elif from_group == MaterialGroup.ENGINEERING and to_group == MaterialGroup.POLYOLEFINS:
            return 1
    
    return 2  # Domyślnie średnia trudność


def get_purge_recommendation(
    from_material: str,
    to_material: str,
    screw_diameter_mm: float = 50,
    has_hot_runner: bool = False,
) -> PurgeRecommendation:
    """
    Pobierz rekomendację płukania przy zmianie materiału.
    
    Args:
        from_material: Materiał obecny w maszynie
        to_material: Materiał docelowy
        screw_diameter_mm: Średnica ślimaka [mm]
        has_hot_runner: Czy forma ma hot runner
    
    Returns:
        PurgeRecommendation
    """
    from_mat = from_material.upper()
    to_mat = to_material.upper()
    
    compatibility = get_compatibility_score(from_mat, to_mat)
    
    # Temperatury
    from_temp = PROCESSING_TEMPS.get(from_mat, 230)
    to_temp = PROCESSING_TEMPS.get(to_mat, 230)
    
    # Oblicz ilość materiału (proporcjonalnie do objętości cylindra)
    # Przybliżenie: V = π * (D/2)² * 20D dla typowej długości cylindra
    cylinder_volume_cm3 = 3.14159 * (screw_diameter_mm / 20) ** 2 * screw_diameter_mm * 0.02
    base_purge_kg = cylinder_volume_cm3 * 1.1 / 1000  # Gęstość ~1.1
    
    # Hot runner wymaga więcej materiału
    hr_factor = 1.5 if has_hot_runner else 1.0
    
    # Określ typ płukania i parametry
    if compatibility >= 4:
        # Bardzo dobra kompatybilność - prosta zamiana
        purge_type = PurgeType.DIRECT
        difficulty = PurgeDifficulty.EASY
        contamination_risk = ContaminationRisk.LOW
        purge_material = to_mat
        purge_amount = base_purge_kg * 2 * hr_factor
        purge_cycles = 5
        total_time = 15
        soak_time = 0
        
        steps = [
            f"1. Ustaw temperaturę cylindra na {to_temp}°C",
            "2. Opróżnij lej z poprzedniego materiału",
            f"3. Załaduj {to_mat} do leja",
            f"4. Wykonaj {purge_cycles} cykli plastyfikacji z wyrzutem",
            "5. Sprawdź czystość wypraski",
        ]
        warnings = []
        tips = ["Prosta zmiana - materiały kompatybilne"]
        
    elif compatibility == 3:
        # Dobra kompatybilność - więcej płukania
        purge_type = PurgeType.DIRECT
        difficulty = PurgeDifficulty.MODERATE
        contamination_risk = ContaminationRisk.LOW
        purge_material = to_mat
        purge_amount = base_purge_kg * 4 * hr_factor
        purge_cycles = 10
        total_time = 25
        soak_time = 0
        
        steps = [
            f"1. Ustaw temperaturę cylindra na {max(from_temp, to_temp)}°C",
            "2. Opróżnij lej z poprzedniego materiału",
            "3. Oczyść lej dokładnie",
            f"4. Załaduj {to_mat} do leja",
            f"5. Wykonaj {purge_cycles} cykli plastyfikacji z wyrzutem",
            "6. Kontroluj czystość - może wymagać więcej cykli",
            f"7. Po oczyszczeniu ustaw temperaturę na {to_temp}°C",
        ]
        warnings = ["Kontroluj wizualnie czystość wypraski"]
        tips = ["Materiały kompatybilne ale różne - więcej płukania"]
        
    elif compatibility == 2:
        # Średnia kompatybilność - materiał pośredni
        intermediate = INTERMEDIATE_MATERIALS.get((from_mat, to_mat))
        if not intermediate:
            intermediate = "PMMA"  # Domyślny pośredni
        
        purge_type = PurgeType.INTERMEDIATE
        difficulty = PurgeDifficulty.DIFFICULT
        contamination_risk = ContaminationRisk.MEDIUM
        purge_material = f"{intermediate} → {to_mat}"
        purge_amount = base_purge_kg * 6 * hr_factor
        purge_cycles = 15
        total_time = 45
        soak_time = 0
        
        inter_temp = PROCESSING_TEMPS.get(intermediate, 230)
        
        steps = [
            f"1. Ustaw temperaturę na {inter_temp}°C (dla {intermediate})",
            "2. Opróżnij lej całkowicie",
            f"3. Załaduj {intermediate} jako materiał pośredni",
            f"4. Wykonaj 8-10 cykli plastyfikacji z wyrzutem",
            "5. Sprawdź czystość - brak śladów poprzedniego materiału",
            "6. Opróżnij lej z materiału pośredniego",
            f"7. Ustaw temperaturę na {to_temp}°C (dla {to_mat})",
            f"8. Załaduj {to_mat} do leja",
            "9. Wykonaj 5-8 cykli plastyfikacji",
            "10. Sprawdź czystość końcową",
        ]
        warnings = [
            f"Nie mieszać {from_mat} z {to_mat} bezpośrednio!",
            f"Użyj {intermediate} jako materiał pośredni",
        ]
        tips = [
            f"Materiał pośredni {intermediate} neutralizuje pozostałości",
            "Czystość pośrednika = czystość końcowa",
        ]
        
    elif compatibility == 1:
        # Trudna kompatybilność - purge compound
        purge_type = PurgeType.PURGE_COMPOUND
        difficulty = PurgeDifficulty.VERY_DIFFICULT
        contamination_risk = ContaminationRisk.HIGH
        purge_material = "Purge compound (np. Asaclean PF)"
        purge_amount = base_purge_kg * 3 * hr_factor  # Mniej ale droższy
        purge_cycles = 20
        total_time = 60
        soak_time = 5
        
        purge_temp = max(from_temp, to_temp) + 10  # Wyższa temp dla lepszego czyszczenia
        
        steps = [
            f"1. Ustaw temperaturę na {purge_temp}°C (wyższa dla czyszczenia)",
            "2. Opróżnij lej całkowicie",
            "3. Załaduj purge compound do leja",
            "4. Wykonaj 3-4 cykle plastyfikacji",
            f"5. SOAK: Zatrzymaj na {soak_time} min (compound pracuje)",
            "6. Wykonaj kolejne 5-6 cykli z wyrzutem",
            "7. Powtórz soak + cykle jeśli potrzeba",
            "8. Opróżnij lej z compound",
            f"9. Załaduj {to_mat}",
            f"10. Ustaw temperaturę na {to_temp}°C",
            "11. Wykonaj 8-10 cykli do pełnej czystości",
            "12. Pierwsze wypraski na odpad (kontrola jakości)",
        ]
        warnings = [
            f"TRUDNA ZMIANA: {from_mat} → {to_mat}",
            "Użyj profesjonalnego purge compound",
            "Nie skracaj czasu soak - compound musi działać",
            "Kontroluj dokładnie pierwsze wypraski",
        ]
        tips = [
            "Purge compound z funkcją 'soak' jest najskuteczniejszy",
            "Lepiej użyć więcej compound niż za mało",
            "Hot runner wymaga osobnego płukania",
        ]
        
    else:  # compatibility == 0
        # Niekompatybilne - czyszczenie mechaniczne
        purge_type = PurgeType.MECHANICAL
        difficulty = PurgeDifficulty.CRITICAL
        contamination_risk = ContaminationRisk.CRITICAL
        purge_material = "DEMONTAŻ + Czyszczenie mechaniczne"
        purge_amount = 0
        purge_cycles = 0
        total_time = 120
        soak_time = 0
        
        steps = [
            "1. STOP! Materiały niekompatybilne chemicznie",
            "2. Opróżnij całkowicie cylinder",
            "3. Demontuj dyszę i głowicę",
            "4. Wyciągnij ślimak (jeśli możliwe)",
            "5. Czyść mechanicznie wszystkie elementy",
            "6. Użyj miedzianych szczotek i skrobaków",
            "7. Przepłucz PP lub PMMA po czyszczeniu",
            "8. Zmontuj i przepłucz docelowym materiałem",
            "9. Kontrola jakości pierwszych wyprasek",
        ]
        warnings = [
            f"KRYTYCZNE! {from_mat} i {to_mat} są niekompatybilne!",
            "Mieszanie może spowodować degradację, wydzielanie gazów!",
            "POM + PA/PC = degradacja + formaldehyd!",
            "Wymagane czyszczenie mechaniczne cylindra",
        ]
        tips = [
            "Rozważ dedykowany cylinder dla grup materiałów",
            "Niektóre zmiany lepiej robić przy remontach",
        ]
    
    return PurgeRecommendation(
        from_material=from_mat,
        to_material=to_mat,
        purge_type=purge_type,
        difficulty=difficulty,
        contamination_risk=contamination_risk,
        purge_material=purge_material,
        purge_temp_c=to_temp,
        purge_amount_kg=round(purge_amount, 2),
        purge_cycles=purge_cycles,
        total_time_min=total_time,
        soak_time_min=soak_time,
        procedure_steps=steps,
        warnings=warnings,
        tips=tips,
    )


def get_temperature_transition(
    from_material: str,
    to_material: str,
) -> TemperatureTransition:
    """
    Pobierz sekwencję temperaturową przy zmianie materiału.
    
    Args:
        from_material: Materiał obecny
        to_material: Materiał docelowy
    
    Returns:
        TemperatureTransition
    """
    from_mat = from_material.upper()
    to_mat = to_material.upper()
    
    from_temp = PROCESSING_TEMPS.get(from_mat, 230)
    to_temp = PROCESSING_TEMPS.get(to_mat, 230)
    
    temp_diff = abs(to_temp - from_temp)
    
    transition_steps = []
    notes = []
    
    if temp_diff <= 20:
        # Mała różnica - bezpośrednia zmiana
        transition_steps.append({
            "step": 1,
            "action": f"Zmień temperaturę na {to_temp}°C",
            "wait_min": 10,
            "note": "Poczekaj na stabilizację",
        })
        hold_time = 10
        notes.append("Mała różnica temperatur - prosta zmiana")
        
    elif temp_diff <= 50:
        # Średnia różnica - stopniowa zmiana
        if to_temp > from_temp:
            # Podgrzewanie
            mid_temp = from_temp + temp_diff // 2
            transition_steps = [
                {"step": 1, "action": f"Podnieś do {mid_temp}°C", "wait_min": 10},
                {"step": 2, "action": f"Podnieś do {to_temp}°C", "wait_min": 15},
            ]
            notes.append("Stopniowe podgrzewanie - unikaj szoków termicznych")
        else:
            # Chłodzenie
            transition_steps = [
                {"step": 1, "action": f"Obniż do {to_temp}°C", "wait_min": 20},
                {"step": 2, "action": "Płucz w niższej temp", "wait_min": 5},
            ]
            notes.append("Przy chłodzeniu uważaj na zastyganie materiału")
        hold_time = 25
        
    else:
        # Duża różnica - wieloetapowa
        if to_temp > from_temp:
            step_size = temp_diff // 3
            temps = [from_temp + step_size, from_temp + 2*step_size, to_temp]
            transition_steps = [
                {"step": i+1, "action": f"Podnieś do {t}°C", "wait_min": 10}
                for i, t in enumerate(temps)
            ]
            notes.append("Duża różnica - powolne podgrzewanie")
            notes.append("Nie przegrzewaj niższotemperaturowego materiału!")
        else:
            # Duże chłodzenie - ważne!
            transition_steps = [
                {"step": 1, "action": f"NATYCHMIAST opróżnij cylinder!", "wait_min": 0},
                {"step": 2, "action": f"Obniż do {to_temp + 30}°C", "wait_min": 15},
                {"step": 3, "action": f"Załaduj nowy materiał", "wait_min": 5},
                {"step": 4, "action": f"Obniż do {to_temp}°C płucząc", "wait_min": 15},
            ]
            notes.append("WAŻNE: Opróżnij cylinder przed chłodzeniem!")
            notes.append("Materiał wysokotemperaturowy może zdegradować się przy niskiej temp")
        hold_time = 35
    
    return TemperatureTransition(
        from_material=from_mat,
        to_material=to_mat,
        from_temp_c=from_temp,
        to_temp_c=to_temp,
        transition_steps=transition_steps,
        hold_time_min=hold_time,
        notes=notes,
    )


def get_color_change_procedure(
    material: str,
    from_color: str,
    to_color: str,
    screw_diameter_mm: float = 50,
) -> Dict[str, Any]:
    """
    Procedura zmiany koloru (ten sam materiał).
    
    Args:
        material: Typ materiału
        from_color: Kolor obecny (np. "black", "red", "natural")
        to_color: Kolor docelowy
        screw_diameter_mm: Średnica ślimaka
    
    Returns:
        Dict z procedurą
    """
    material = material.upper()
    from_color = from_color.lower()
    to_color = to_color.lower()
    
    # Trudność zmiany koloru
    color_difficulty = {
        ("black", "natural"): "very_hard",
        ("black", "white"): "very_hard",
        ("red", "natural"): "hard",
        ("red", "white"): "hard",
        ("blue", "natural"): "hard",
        ("natural", "black"): "easy",
        ("natural", "any"): "easy",
        ("white", "black"): "easy",
    }
    
    difficulty = color_difficulty.get(
        (from_color, to_color),
        color_difficulty.get((from_color, "natural"), "medium")
    )
    
    # Ilość materiału
    cylinder_volume_cm3 = 3.14159 * (screw_diameter_mm / 20) ** 2 * screw_diameter_mm * 0.02
    base_kg = cylinder_volume_cm3 * 1.1 / 1000
    
    if difficulty == "easy":
        purge_kg = base_kg * 2
        cycles = 5
        time_min = 15
        notes = ["Prosta zmiana koloru", "Ciemny kolor przykryje jasny"]
    elif difficulty == "medium":
        purge_kg = base_kg * 4
        cycles = 10
        time_min = 25
        notes = ["Standardowa zmiana", "Kontroluj czystość"]
    elif difficulty == "hard":
        purge_kg = base_kg * 8
        cycles = 20
        time_min = 40
        notes = ["Trudna zmiana", "Rozważ purge compound"]
    else:  # very_hard
        purge_kg = base_kg * 3
        cycles = 25
        time_min = 60
        notes = [
            "Bardzo trudna zmiana (ciemny → jasny)",
            "ZALECANY purge compound",
            "Możliwe ślady koloru przez długi czas",
        ]
    
    return {
        "material": material,
        "from_color": from_color,
        "to_color": to_color,
        "difficulty": difficulty,
        "purge_amount_kg": round(purge_kg, 2),
        "purge_cycles": cycles,
        "time_min": time_min,
        "notes": notes,
        "procedure": [
            "1. Opróżnij lej z kolorowego granulatu",
            "2. Załaduj naturalny granulat lub purge compound",
            f"3. Wykonaj {cycles} cykli plastyfikacji z wyrzutem",
            "4. Kontroluj czystość po każdych 5 cyklach",
            "5. Załaduj nowy kolor",
            "6. Pierwsze wypraski na odpad",
        ],
    }


def get_hot_runner_purge_procedure(
    material: str,
    num_zones: int,
    has_valve_gates: bool = False,
) -> Dict[str, Any]:
    """
    Procedura płukania hot runnera.
    
    Args:
        material: Typ materiału
        num_zones: Liczba stref grzewczych
        has_valve_gates: Czy są valve gates
    
    Returns:
        Dict z procedurą
    """
    base_time = 30  # Bazowy czas [min]
    
    # Więcej stref = więcej czasu
    zone_factor = 1 + (num_zones - 4) * 0.1 if num_zones > 4 else 1
    
    # Valve gates wymagają więcej uwagi
    vg_factor = 1.3 if has_valve_gates else 1.0
    
    total_time = int(base_time * zone_factor * vg_factor)
    
    steps = [
        "1. Podnieś temperaturę HR o 10-20°C powyżej standardowej",
        "2. Wykonaj 5 cykli wtrysku bez formy (purging mode)",
        "3. Sprawdź przepływ z każdej dyszy osobno",
    ]
    
    if has_valve_gates:
        steps.extend([
            "4. Otwórz wszystkie valve gates jednocześnie",
            "5. Wykonaj 3 cykle z pełnym otwarciem",
            "6. Zamknij i otwórz każdy gate osobno - test",
        ])
    else:
        steps.append("4. Wykonaj kolejne 5 cykli z normalną temperaturą")
    
    steps.extend([
        f"{len(steps)+1}. Obniż temperaturę do standardowej",
        f"{len(steps)+2}. Test balansowania - wszystkie dysze równe",
    ])
    
    return {
        "material": material,
        "num_zones": num_zones,
        "has_valve_gates": has_valve_gates,
        "total_time_min": total_time,
        "steps": steps,
        "warnings": [
            "Nie przekraczaj max temperatury materiału!",
            "Hot runner wymaga więcej materiału do przepłukania",
            "Valve gates mogą zatrzymywać zanieczyszczenia",
        ],
        "tips": [
            "Użyj purge compound do trudnych zmian",
            "Sprawdź każdą dyszę osobno",
            "Balance kontroluj po każdej zmianie",
        ],
    }


def get_recommended_purge_compound(
    from_material: str,
    to_material: str,
) -> Optional[PurgeCompound]:
    """
    Pobierz rekomendowany purge compound dla zmiany materiału.
    """
    from_mat = from_material.upper()
    to_mat = to_material.upper()
    
    max_temp = max(
        PROCESSING_TEMPS.get(from_mat, 230),
        PROCESSING_TEMPS.get(to_mat, 230)
    )
    
    # Wysokotemperaturowe
    if max_temp > 300:
        return PURGE_COMPOUNDS.get("POLYCLEAN_HC")
    
    # Inżynieryjne (PC, PA, PBT)
    if from_mat in ["PC", "PA6", "PA66", "PBT", "PET"] or to_mat in ["PC", "PA6", "PA66", "PBT", "PET"]:
        return PURGE_COMPOUNDS.get("ASACLEAN_NCR")
    
    # Standardowe
    return PURGE_COMPOUNDS.get("ASACLEAN_PF")


@lru_cache(maxsize=1)
def list_all_purge_compounds() -> List[Dict[str, Any]]:
    """Lista wszystkich dostępnych purge compounds (cached)."""
    return [
        {
            "id": key,
            "name": pc.name,
            "manufacturer": pc.manufacturer,
            "type": pc.type,
            "temp_range_c": pc.temp_range_c,
            "effectiveness": pc.effectiveness,
            "cost_level": pc.cost_level,
        }
        for key, pc in PURGE_COMPOUNDS.items()
    ]


# =============================================================================
# EKSPORT DO DICT (dla API)
# =============================================================================

def purge_recommendation_to_dict(rec: PurgeRecommendation) -> Dict[str, Any]:
    """Konwertuj PurgeRecommendation do słownika."""
    return {
        "from_material": rec.from_material,
        "to_material": rec.to_material,
        "purge_type": rec.purge_type.value,
        "difficulty": rec.difficulty.value,
        "contamination_risk": rec.contamination_risk.value,
        "purge_material": rec.purge_material,
        "purge_temp_c": rec.purge_temp_c,
        "purge_amount_kg": rec.purge_amount_kg,
        "purge_cycles": rec.purge_cycles,
        "total_time_min": rec.total_time_min,
        "soak_time_min": rec.soak_time_min,
        "procedure_steps": rec.procedure_steps,
        "warnings": rec.warnings,
        "tips": rec.tips,
    }


def temperature_transition_to_dict(trans: TemperatureTransition) -> Dict[str, Any]:
    """Konwertuj TemperatureTransition do słownika."""
    return {
        "from_material": trans.from_material,
        "to_material": trans.to_material,
        "from_temp_c": trans.from_temp_c,
        "to_temp_c": trans.to_temp_c,
        "temp_difference_c": abs(trans.to_temp_c - trans.from_temp_c),
        "transition_steps": trans.transition_steps,
        "hold_time_min": trans.hold_time_min,
        "notes": trans.notes,
    }


def get_material_change_summary(
    from_material: str,
    to_material: str,
    screw_diameter_mm: float = 50,
    has_hot_runner: bool = False,
) -> Dict[str, Any]:
    """
    Pobierz kompletne podsumowanie zmiany materiału.
    
    Łączy wszystkie informacje w jeden raport.
    """
    recommendation = get_purge_recommendation(
        from_material, to_material, screw_diameter_mm, has_hot_runner
    )
    temperature = get_temperature_transition(from_material, to_material)
    purge_compound = get_recommended_purge_compound(from_material, to_material)
    
    return {
        "summary": {
            "from_material": from_material.upper(),
            "to_material": to_material.upper(),
            "difficulty": recommendation.difficulty.value,
            "total_time_min": recommendation.total_time_min,
            "purge_amount_kg": recommendation.purge_amount_kg,
        },
        "purge_recommendation": purge_recommendation_to_dict(recommendation),
        "temperature_transition": temperature_transition_to_dict(temperature),
        "recommended_purge_compound": {
            "name": purge_compound.name,
            "type": purge_compound.type,
            "effectiveness": purge_compound.effectiveness,
        } if purge_compound else None,
        "hot_runner_notes": [
            "Hot runner wymaga dodatkowego płukania",
            "Rozważ osobne czyszczenie dysz",
        ] if has_hot_runner else [],
    }
