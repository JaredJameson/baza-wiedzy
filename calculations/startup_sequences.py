"""
ARGUS v4.2 - Startup Sequences Module
Sekwencje rozruchu maszyny i formy.

Zawiera:
- Profile nagrzewania cylindra (po strefach)
- Sekwencje rozruchu hot runnera
- Warunki pierwszego strzału
- Kryteria stabilizacji procesu
- Procedury po postojach (weekend, nocny, krótki)
"""

from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum
from datetime import timedelta


# =============================================================================
# ENUMERACJE
# =============================================================================

class StartupType(str, Enum):
    """Typ rozruchu."""
    COLD_START = "cold_start"  # Zimny start (maszyna wyłączona)
    WARM_START = "warm_start"  # Ciepły start (po krótkim postoju)
    WEEKEND_RESTART = "weekend_restart"  # Po weekendzie
    SHIFT_START = "shift_start"  # Początek zmiany
    MOLD_CHANGE = "mold_change"  # Po zmianie formy
    MATERIAL_CHANGE = "material_change"  # Po zmianie materiału


class HeatingZone(str, Enum):
    """Strefa grzewcza cylindra."""
    FEED = "feed"  # Strefa zasilania (przy leju)
    ZONE_1 = "zone_1"  # Strefa 1
    ZONE_2 = "zone_2"  # Strefa 2
    ZONE_3 = "zone_3"  # Strefa 3
    ZONE_4 = "zone_4"  # Strefa 4 (jeśli jest)
    NOZZLE = "nozzle"  # Dysza


class StabilizationCriteria(str, Enum):
    """Kryterium stabilizacji."""
    SHOT_WEIGHT = "shot_weight"  # Waga wypraski
    CUSHION = "cushion"  # Poduszka stopu
    CYCLE_TIME = "cycle_time"  # Czas cyklu
    DIMENSIONS = "dimensions"  # Wymiary
    VISUAL = "visual"  # Ocena wizualna


class HotRunnerStartupPhase(str, Enum):
    """Faza rozruchu hot runnera."""
    MANIFOLD_PREHEAT = "manifold_preheat"
    NOZZLES_PREHEAT = "nozzles_preheat"
    EQUALIZATION = "equalization"
    PRODUCTION_READY = "production_ready"


# =============================================================================
# DATACLASSES
# =============================================================================

@dataclass
class HeatingProfile:
    """Profil nagrzewania strefy."""
    zone: HeatingZone
    target_temp_c: int
    ramp_rate_c_per_min: float  # Szybkość nagrzewania
    soak_time_min: int  # Czas wygrzewania po osiągnięciu temp
    max_temp_diff_c: int  # Max różnica między strefami
    notes: List[str] = field(default_factory=list)


@dataclass
class BarrelHeatingSequence:
    """Sekwencja nagrzewania cylindra."""
    material_id: str
    total_heating_time_min: int
    soak_time_min: int
    zones: List[HeatingProfile]
    startup_sequence: List[str]
    warnings: List[str]
    first_shot_conditions: Dict[str, Any]


@dataclass
class HotRunnerStartupSequence:
    """Sekwencja rozruchu hot runnera."""
    system_type: str  # valve_gate, open_gate, hybrid
    num_zones: int
    manifold_temp_c: int
    nozzle_temp_c: int
    phases: List[Dict[str, Any]]
    total_time_min: int
    balance_check: Dict[str, Any]
    warnings: List[str]


@dataclass
class FirstShotConditions:
    """Warunki pierwszego strzału."""
    injection_speed_percent: int  # % prędkości nominalnej
    holding_pressure_percent: int  # % ciśnienia nominalnego
    holding_time_percent: int  # % czasu nominalnego
    cooling_time_percent: int  # % czasu chłodzenia nominalnego
    notes: List[str]
    safety_checks: List[str]


@dataclass
class StabilizationRequirements:
    """Wymagania stabilizacji procesu."""
    min_cycles: int
    max_cycles: int
    criteria: List[Dict[str, Any]]
    acceptance_limits: Dict[str, Tuple[float, float]]
    documentation_required: List[str]


@dataclass
class StartupProcedure:
    """Kompletna procedura rozruchu."""
    startup_type: StartupType
    material_id: str
    total_time_min: int
    phases: List[Dict[str, Any]]
    barrel_heating: BarrelHeatingSequence
    hot_runner: Optional[HotRunnerStartupSequence]
    first_shot: FirstShotConditions
    stabilization: StabilizationRequirements
    checklists: List[str]
    safety_notes: List[str]


# =============================================================================
# PROFILE TEMPERATUR DLA MATERIAŁÓW
# =============================================================================

# Profile temperaturowe (strefa przy leju → dysza)
# Wartości w °C, format: [feed, zone1, zone2, zone3, nozzle]
TEMPERATURE_PROFILES: Dict[str, Dict[str, List[int]]] = {
    "ABS": {
        "standard": [200, 220, 235, 240, 235],
        "cold_start": [180, 200, 215, 220, 215],
        "production": [210, 230, 245, 250, 245],
    },
    "PA6": {
        "standard": [220, 240, 250, 260, 255],
        "cold_start": [200, 220, 230, 240, 235],
        "production": [230, 250, 260, 270, 265],
    },
    "PA66": {
        "standard": [240, 260, 275, 285, 280],
        "cold_start": [220, 240, 255, 265, 260],
        "production": [250, 270, 285, 295, 290],
    },
    "PA66_GF30": {
        "standard": [250, 270, 285, 295, 290],
        "cold_start": [230, 250, 265, 275, 270],
        "production": [260, 280, 295, 305, 300],
    },
    "PC": {
        "standard": [260, 280, 295, 300, 295],
        "cold_start": [240, 260, 275, 280, 275],
        "production": [270, 290, 305, 310, 305],
    },
    "PC_ABS": {
        "standard": [230, 250, 260, 265, 260],
        "cold_start": [210, 230, 240, 245, 240],
        "production": [240, 260, 270, 275, 270],
    },
    "PP": {
        "standard": [200, 210, 220, 230, 225],
        "cold_start": [180, 190, 200, 210, 205],
        "production": [210, 220, 230, 240, 235],
    },
    "PE_HD": {
        "standard": [180, 190, 200, 210, 205],
        "cold_start": [160, 170, 180, 190, 185],
        "production": [190, 200, 210, 220, 215],
    },
    "POM": {
        "standard": [180, 190, 200, 205, 200],
        "cold_start": [160, 170, 180, 185, 180],
        "production": [190, 200, 210, 215, 210],
    },
    "PBT": {
        "standard": [230, 245, 255, 260, 255],
        "cold_start": [210, 225, 235, 240, 235],
        "production": [240, 255, 265, 270, 265],
    },
    "PET": {
        "standard": [260, 275, 285, 290, 285],
        "cold_start": [240, 255, 265, 270, 265],
        "production": [270, 285, 295, 300, 295],
    },
    "PMMA": {
        "standard": [210, 225, 235, 245, 240],
        "cold_start": [190, 205, 215, 225, 220],
        "production": [220, 235, 245, 255, 250],
    },
    "PS": {
        "standard": [180, 195, 205, 210, 205],
        "cold_start": [160, 175, 185, 190, 185],
        "production": [190, 205, 215, 220, 215],
    },
    "TPU": {
        "standard": [180, 195, 205, 210, 205],
        "cold_start": [160, 175, 185, 190, 185],
        "production": [190, 205, 215, 220, 215],
    },
}

# Czasy nagrzewania [min] dla różnych temperatur
HEATING_TIMES: Dict[str, int] = {
    "below_200": 20,
    "200_250": 30,
    "250_300": 40,
    "above_300": 50,
}

# Czasy wygrzewania (soak) [min]
SOAK_TIMES: Dict[str, int] = {
    "standard": 15,
    "crystalline": 20,  # PA, POM, PBT
    "high_temp": 25,  # PC, PET, PEEK
    "sensitive": 30,  # PVC, some TPEs
}


# =============================================================================
# FUNKCJE GŁÓWNE
# =============================================================================

def get_temperature_profile(
    material_id: str,
    profile_type: str = "standard",
) -> Optional[List[int]]:
    """
    Pobierz profil temperaturowy dla materiału.
    
    Args:
        material_id: ID materiału
        profile_type: standard, cold_start, production
    
    Returns:
        Lista temperatur [feed, zone1, zone2, zone3, nozzle]
    """
    material = material_id.upper()
    if material not in TEMPERATURE_PROFILES:
        return None
    
    profiles = TEMPERATURE_PROFILES[material]
    return profiles.get(profile_type, profiles.get("standard"))


def get_barrel_heating_sequence(
    material_id: str,
    startup_type: StartupType = StartupType.COLD_START,
    num_zones: int = 4,
) -> Optional[BarrelHeatingSequence]:
    """
    Pobierz sekwencję nagrzewania cylindra.
    
    Args:
        material_id: ID materiału
        startup_type: Typ rozruchu
        num_zones: Liczba stref grzewczych (3-5)
    
    Returns:
        BarrelHeatingSequence
    """
    material = material_id.upper()
    
    # Pobierz profil
    if startup_type == StartupType.COLD_START:
        temps = get_temperature_profile(material, "cold_start")
    else:
        temps = get_temperature_profile(material, "standard")
    
    if not temps:
        return None
    
    # Określ czasy
    max_temp = max(temps)
    if max_temp < 200:
        heating_time = HEATING_TIMES["below_200"]
    elif max_temp < 250:
        heating_time = HEATING_TIMES["200_250"]
    elif max_temp < 300:
        heating_time = HEATING_TIMES["250_300"]
    else:
        heating_time = HEATING_TIMES["above_300"]
    
    # Czas wygrzewania
    crystalline_materials = ["PA6", "PA66", "PA6_GF30", "PA66_GF30", "POM", "PBT", "PET"]
    high_temp_materials = ["PC", "PET", "PPS", "PEEK"]
    
    if material in crystalline_materials:
        soak_time = SOAK_TIMES["crystalline"]
    elif material in high_temp_materials:
        soak_time = SOAK_TIMES["high_temp"]
    else:
        soak_time = SOAK_TIMES["standard"]
    
    # Buduj profile stref
    zone_names = [HeatingZone.FEED, HeatingZone.ZONE_1, HeatingZone.ZONE_2, 
                  HeatingZone.ZONE_3, HeatingZone.NOZZLE]
    zones = []
    
    for i, (zone, temp) in enumerate(zip(zone_names[:num_zones+1], temps[:num_zones+1])):
        zones.append(HeatingProfile(
            zone=zone,
            target_temp_c=temp,
            ramp_rate_c_per_min=5 if zone == HeatingZone.FEED else 8,
            soak_time_min=soak_time,
            max_temp_diff_c=15,
            notes=[],
        ))
    
    # Sekwencja rozruchu
    startup_sequence = [
        "1. Włącz grzanie wszystkich stref jednocześnie",
        f"2. Ustaw temperatury docelowe: {temps}",
        f"3. Czekaj na osiągnięcie temperatury (~{heating_time} min)",
        f"4. Wygrzewaj przez {soak_time} min (soak time)",
        "5. Sprawdź stabilność temperatur (±2°C)",
        "6. Wykonaj kilka cykli plastyfikacji bez formy",
        "7. Sprawdź poduszkę i konsystencję stopu",
    ]
    
    # Ostrzeżenia
    warnings = []
    if material in ["PA6", "PA66", "PA66_GF30"]:
        warnings.append("UWAGA: PA wymaga wysuszonego materiału przed rozruchem!")
    if material == "POM":
        warnings.append("UWAGA: POM - nie przekraczaj 210°C, ryzyko degradacji!")
    if material == "PC":
        warnings.append("UWAGA: PC - długi czas wygrzewania wymagany")
    
    # Warunki pierwszego strzału
    first_shot = {
        "injection_speed_percent": 50,
        "holding_pressure_percent": 40,
        "holding_time_percent": 80,
        "cooling_time_percent": 120,
        "notes": ["Pierwszy strzał na wolnych parametrach", "Sprawdź wypełnienie"],
    }
    
    return BarrelHeatingSequence(
        material_id=material,
        total_heating_time_min=heating_time + soak_time,
        soak_time_min=soak_time,
        zones=zones,
        startup_sequence=startup_sequence,
        warnings=warnings,
        first_shot_conditions=first_shot,
    )


def get_hot_runner_startup_sequence(
    material_id: str,
    num_zones: int = 8,
    system_type: str = "valve_gate",
    manifold_temp_c: Optional[int] = None,
    nozzle_temp_c: Optional[int] = None,
) -> HotRunnerStartupSequence:
    """
    Pobierz sekwencję rozruchu hot runnera.
    
    Args:
        material_id: ID materiału
        num_zones: Liczba stref HR
        system_type: valve_gate, open_gate, hybrid
        manifold_temp_c: Temperatura kolektora (opcjonalna)
        nozzle_temp_c: Temperatura dysz (opcjonalna)
    """
    material = material_id.upper()
    
    # Pobierz temperatury z profilu
    temps = get_temperature_profile(material, "production")
    if not temps:
        temps = [230, 240, 250, 255, 250]
    
    # Domyślne temperatury HR
    if not manifold_temp_c:
        manifold_temp_c = temps[-1]  # Jak dysza cylindra
    if not nozzle_temp_c:
        nozzle_temp_c = manifold_temp_c + 5  # Nieco wyższa
    
    # Fazy rozruchu
    phases = [
        {
            "phase": 1,
            "name": "Nagrzewanie kolektora",
            "action": f"Włącz grzanie kolektora do {manifold_temp_c - 30}°C",
            "duration_min": 10,
            "notes": ["Nie włączaj jeszcze dysz!"],
        },
        {
            "phase": 2,
            "name": "Nagrzewanie dysz",
            "action": f"Włącz grzanie dysz do {nozzle_temp_c - 20}°C",
            "duration_min": 5,
            "notes": ["Dysze nagrzewają się szybciej"],
        },
        {
            "phase": 3,
            "name": "Osiągnięcie temperatury docelowej",
            "action": f"Podnieś wszystko do temp. docelowych: kolektor {manifold_temp_c}°C, dysze {nozzle_temp_c}°C",
            "duration_min": 10,
            "notes": ["Monitoruj wszystkie strefy"],
        },
        {
            "phase": 4,
            "name": "Stabilizacja (soak)",
            "action": "Wygrzewanie przez 10-15 min",
            "duration_min": 15,
            "notes": ["Wszystkie strefy powinny być stabilne ±2°C"],
        },
    ]
    
    if system_type == "valve_gate":
        phases.append({
            "phase": 5,
            "name": "Test valve gates",
            "action": "Wykonaj cykl otwarcia/zamknięcia każdego gate",
            "duration_min": 5,
            "notes": ["Sprawdź płynność ruchu", "Nasłuchuj nietypowych dźwięków"],
        })
    
    phases.append({
        "phase": len(phases) + 1,
        "name": "Test przepływu",
        "action": "Wykonaj 3-5 cykli wtrysku bez formy (purging)",
        "duration_min": 5,
        "notes": ["Sprawdź równomierność przepływu z każdej dyszy"],
    })
    
    total_time = sum(p["duration_min"] for p in phases)
    
    # Sprawdzenie balansu
    balance_check = {
        "method": "Wizualna kontrola przepływu z każdej dyszy",
        "acceptance": "Różnica przepływu <10% między dyszami",
        "action_if_failed": "Dostosuj temperatury poszczególnych dysz",
    }
    
    warnings = [
        "Nie włączaj dysz przed kolektorem!",
        "Monitoruj ciśnienie w kolektorze",
        "Przy valve gates sprawdź ruch igieł",
    ]
    
    if material in ["PA6", "PA66"]:
        warnings.append("PA: Czas przebywania w HR nie może być za długi!")
    
    return HotRunnerStartupSequence(
        system_type=system_type,
        num_zones=num_zones,
        manifold_temp_c=manifold_temp_c,
        nozzle_temp_c=nozzle_temp_c,
        phases=phases,
        total_time_min=total_time,
        balance_check=balance_check,
        warnings=warnings,
    )


def get_first_shot_conditions(
    material_id: str,
    startup_type: StartupType = StartupType.COLD_START,
) -> FirstShotConditions:
    """
    Pobierz warunki pierwszego strzału.
    """
    material = material_id.upper()
    
    # Domyślne wartości
    injection_speed = 50
    holding_pressure = 40
    holding_time = 80
    cooling_time = 120
    
    # Korekty dla materiałów
    if material in ["PA6", "PA66", "PA66_GF30"]:
        injection_speed = 60  # PA lubi szybsze wtryskiwanie
        holding_pressure = 50
    elif material in ["PC", "PMMA"]:
        injection_speed = 40  # Wolniej dla lepszej powierzchni
        holding_pressure = 50
    elif material in ["PP", "PE_HD"]:
        injection_speed = 70
        holding_pressure = 35
    
    # Korekty dla typu rozruchu
    if startup_type == StartupType.WARM_START:
        injection_speed += 10
        holding_pressure += 10
        cooling_time = 110
    
    notes = [
        "Pierwszy strzał na zredukowanych parametrach",
        "Obserwuj wypełnienie formy",
        "Sprawdź poduszkę stopu",
        "Ocena wizualna wypraski",
    ]
    
    safety_checks = [
        "Sprawdź czy forma jest zamknięta prawidłowo",
        "Sprawdź działanie zabezpieczeń",
        "Upewnij się, że strefa formy jest czysta",
        "Sprawdź działanie wypychaczy",
    ]
    
    if material in ["PA6", "PA66"]:
        notes.append("PA: Sprawdź czy materiał był suszony!")
    
    return FirstShotConditions(
        injection_speed_percent=injection_speed,
        holding_pressure_percent=holding_pressure,
        holding_time_percent=holding_time,
        cooling_time_percent=cooling_time,
        notes=notes,
        safety_checks=safety_checks,
    )


def get_stabilization_requirements(
    material_id: str,
    part_complexity: str = "medium",  # simple, medium, complex
) -> StabilizationRequirements:
    """
    Pobierz wymagania stabilizacji procesu.
    """
    material = material_id.upper()
    
    # Liczba cykli stabilizacji
    if part_complexity == "simple":
        min_cycles, max_cycles = 5, 15
    elif part_complexity == "medium":
        min_cycles, max_cycles = 10, 25
    else:  # complex
        min_cycles, max_cycles = 20, 50
    
    # Korekty dla materiałów
    if material in ["PA6", "PA66", "PA66_GF30", "PBT"]:
        min_cycles += 5  # Krystaliczne wymagają więcej
        max_cycles += 10
    
    criteria = [
        {
            "criterion": "shot_weight",
            "description": "Waga wypraski stabilna",
            "tolerance": "±0.5%",
            "consecutive_ok": 5,
        },
        {
            "criterion": "cushion",
            "description": "Poduszka stopu stabilna",
            "tolerance": "±0.5mm",
            "consecutive_ok": 5,
        },
        {
            "criterion": "cycle_time",
            "description": "Czas cyklu stabilny",
            "tolerance": "±0.5s",
            "consecutive_ok": 5,
        },
        {
            "criterion": "visual",
            "description": "Jakość wizualna akceptowalna",
            "tolerance": "Brak wad widocznych",
            "consecutive_ok": 3,
        },
    ]
    
    acceptance_limits = {
        "shot_weight_variation_percent": (0, 0.5),
        "cushion_variation_mm": (0, 0.5),
        "cycle_time_variation_s": (0, 0.5),
    }
    
    documentation = [
        "Zapisz parametry procesu",
        "Zapisz wagę pierwszych 10 wyprasek",
        "Wykonaj zdjęcia pierwszych wyprasek",
        "Zapisz czas osiągnięcia stabilizacji",
    ]
    
    return StabilizationRequirements(
        min_cycles=min_cycles,
        max_cycles=max_cycles,
        criteria=criteria,
        acceptance_limits=acceptance_limits,
        documentation_required=documentation,
    )


def get_startup_procedure(
    material_id: str,
    startup_type: StartupType = StartupType.COLD_START,
    has_hot_runner: bool = False,
    num_hr_zones: int = 8,
    part_complexity: str = "medium",
) -> StartupProcedure:
    """
    Pobierz kompletną procedurę rozruchu.
    
    Args:
        material_id: ID materiału
        startup_type: Typ rozruchu
        has_hot_runner: Czy jest hot runner
        num_hr_zones: Liczba stref HR
        part_complexity: Złożoność detalu
    
    Returns:
        StartupProcedure
    """
    material = material_id.upper()
    
    # Pobierz składowe
    barrel = get_barrel_heating_sequence(material, startup_type)
    first_shot = get_first_shot_conditions(material, startup_type)
    stabilization = get_stabilization_requirements(material, part_complexity)
    
    hot_runner = None
    if has_hot_runner:
        hot_runner = get_hot_runner_startup_sequence(material, num_hr_zones)
    
    # Oblicz całkowity czas
    total_time = barrel.total_heating_time_min if barrel else 45
    if hot_runner:
        total_time = max(total_time, hot_runner.total_time_min)
    total_time += 15  # Setup + pierwsze strzały
    total_time += stabilization.min_cycles * 0.5  # Przybliżony czas stabilizacji
    
    # Fazy procedury
    phases = []
    
    # Faza 1: Przygotowanie
    phases.append({
        "phase": 1,
        "name": "Przygotowanie",
        "duration_min": 10,
        "steps": [
            "Sprawdź stan maszyny",
            "Sprawdź poziom oleju hydraulicznego",
            "Sprawdź poziom granulatu w leju",
            "Sprawdź czy materiał jest wysuszony" if material in ["PA6", "PA66", "PC", "PBT"] else "Sprawdź materiał",
            "Sprawdź formę i jej zamocowanie",
        ],
    })
    
    # Faza 2: Nagrzewanie
    phases.append({
        "phase": 2,
        "name": "Nagrzewanie cylindra",
        "duration_min": barrel.total_heating_time_min if barrel else 45,
        "steps": barrel.startup_sequence if barrel else [],
    })
    
    # Faza 3: Hot runner (jeśli jest)
    if hot_runner:
        phases.append({
            "phase": 3,
            "name": "Rozruch hot runnera",
            "duration_min": hot_runner.total_time_min,
            "steps": [p["action"] for p in hot_runner.phases],
        })
    
    # Faza 4: Pierwsze strzały
    phases.append({
        "phase": len(phases) + 1,
        "name": "Pierwsze strzały",
        "duration_min": 10,
        "steps": [
            f"Prędkość wtrysku: {first_shot.injection_speed_percent}% nominalnej",
            f"Ciśnienie docisku: {first_shot.holding_pressure_percent}% nominalnego",
            f"Czas chłodzenia: {first_shot.cooling_time_percent}% nominalnego",
            "Wykonaj 3-5 strzałów testowych",
            "Ocena wizualna wyprasek",
        ],
    })
    
    # Faza 5: Stabilizacja
    phases.append({
        "phase": len(phases) + 1,
        "name": "Stabilizacja procesu",
        "duration_min": int(stabilization.min_cycles * 0.5),
        "steps": [
            f"Wykonaj min. {stabilization.min_cycles} cykli",
            "Monitoruj wagę wyprasek",
            "Monitoruj poduszkę stopu",
            "Stopniowo zwiększaj parametry do nominalnych",
        ],
    })
    
    # Checklists
    checklists = [
        "Checklist przeglądu maszyny",
        "Checklist kontroli formy",
        "Checklist parametrów procesu",
        "Checklist jakości pierwszych wyprasek",
    ]
    
    # Notatki bezpieczeństwa
    safety_notes = [
        "Noś odpowiednie środki ochrony osobistej",
        "Upewnij się, że osłony są na miejscu",
        "Zachowaj ostrożność przy gorących elementach",
        "Nie wkładaj rąk w strefę formy",
    ]
    
    if barrel:
        safety_notes.extend(barrel.warnings)
    if hot_runner:
        safety_notes.extend(hot_runner.warnings)
    
    return StartupProcedure(
        startup_type=startup_type,
        material_id=material,
        total_time_min=int(total_time),
        phases=phases,
        barrel_heating=barrel,
        hot_runner=hot_runner,
        first_shot=first_shot,
        stabilization=stabilization,
        checklists=checklists,
        safety_notes=safety_notes,
    )


def get_weekend_restart_procedure(
    material_id: str,
    has_hot_runner: bool = False,
) -> Dict[str, Any]:
    """
    Procedura restartu po weekendzie.
    """
    material = material_id.upper()
    
    # Podstawowa procedura
    procedure = get_startup_procedure(
        material,
        StartupType.WEEKEND_RESTART,
        has_hot_runner,
    )
    
    # Dodatkowe kroki dla weekendu
    additional_steps = [
        "Sprawdź czy cylindem był opróżniony przed weekendem",
        "Sprawdź stan materiału w leju (wilgoć)",
        "Wykonaj purging przed produkcją",
        "Sprawdź termopary i grzałki",
    ]
    
    if material in ["PA6", "PA66", "PA66_GF30", "PC", "PBT"]:
        additional_steps.insert(0, "WAŻNE: Sprawdź suszarkę i ponownie wysusz materiał!")
    
    return {
        "procedure": procedure,
        "additional_steps": additional_steps,
        "recommended_purge_cycles": 10,
        "notes": [
            "Po weekendzie materiał w cylindrze jest zdegradowany",
            "Wymagane dokładne przepłukanie",
            "Pierwsze wypraski na odpad",
        ],
    }


def get_shift_start_procedure(
    material_id: str,
    previous_material: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Procedura rozpoczęcia zmiany.
    """
    material = material_id.upper()
    
    if previous_material and previous_material.upper() != material:
        # Zmiana materiału
        return {
            "type": "material_change",
            "message": "Zmiana materiału wymaga pełnej procedury płukania",
            "see_module": "material_purging",
        }
    
    steps = [
        "1. Sprawdź parametry procesu z poprzedniej zmiany",
        "2. Sprawdź poziom materiału w leju",
        "3. Sprawdź raporty jakości z poprzedniej zmiany",
        "4. Sprawdź temperaturę formy i cylindra",
        "5. Wykonaj 2-3 cykle próbne",
        "6. Sprawdź jakość pierwszych wyprasek",
        "7. Porównaj wagę z poprzednią zmianą",
    ]
    
    if material in ["PA6", "PA66", "PA66_GF30", "PC", "PBT"]:
        steps.insert(1, "Sprawdź suszarkę - materiał musi być suchy!")
    
    return {
        "type": "shift_start",
        "material": material,
        "steps": steps,
        "estimated_time_min": 15,
        "documentation": [
            "Zapisz parametry na początku zmiany",
            "Porównaj z poprzednią zmianą",
            "Zanotuj wszelkie różnice",
        ],
    }


# =============================================================================
# EKSPORT DO DICT
# =============================================================================

def barrel_heating_to_dict(seq: BarrelHeatingSequence) -> Dict[str, Any]:
    """Konwertuj BarrelHeatingSequence do słownika."""
    return {
        "material_id": seq.material_id,
        "total_heating_time_min": seq.total_heating_time_min,
        "soak_time_min": seq.soak_time_min,
        "zones": [
            {
                "zone": z.zone.value,
                "target_temp_c": z.target_temp_c,
                "ramp_rate_c_per_min": z.ramp_rate_c_per_min,
                "soak_time_min": z.soak_time_min,
            }
            for z in seq.zones
        ],
        "startup_sequence": seq.startup_sequence,
        "warnings": seq.warnings,
        "first_shot_conditions": seq.first_shot_conditions,
    }


def hot_runner_startup_to_dict(seq: HotRunnerStartupSequence) -> Dict[str, Any]:
    """Konwertuj HotRunnerStartupSequence do słownika."""
    return {
        "system_type": seq.system_type,
        "num_zones": seq.num_zones,
        "manifold_temp_c": seq.manifold_temp_c,
        "nozzle_temp_c": seq.nozzle_temp_c,
        "phases": seq.phases,
        "total_time_min": seq.total_time_min,
        "balance_check": seq.balance_check,
        "warnings": seq.warnings,
    }


def startup_procedure_to_dict(proc: StartupProcedure) -> Dict[str, Any]:
    """Konwertuj StartupProcedure do słownika."""
    return {
        "startup_type": proc.startup_type.value,
        "material_id": proc.material_id,
        "total_time_min": proc.total_time_min,
        "phases": proc.phases,
        "barrel_heating": barrel_heating_to_dict(proc.barrel_heating) if proc.barrel_heating else None,
        "hot_runner": hot_runner_startup_to_dict(proc.hot_runner) if proc.hot_runner else None,
        "first_shot": {
            "injection_speed_percent": proc.first_shot.injection_speed_percent,
            "holding_pressure_percent": proc.first_shot.holding_pressure_percent,
            "holding_time_percent": proc.first_shot.holding_time_percent,
            "cooling_time_percent": proc.first_shot.cooling_time_percent,
            "notes": proc.first_shot.notes,
            "safety_checks": proc.first_shot.safety_checks,
        },
        "stabilization": {
            "min_cycles": proc.stabilization.min_cycles,
            "max_cycles": proc.stabilization.max_cycles,
            "criteria": proc.stabilization.criteria,
            "acceptance_limits": proc.stabilization.acceptance_limits,
        },
        "checklists": proc.checklists,
        "safety_notes": proc.safety_notes,
    }
