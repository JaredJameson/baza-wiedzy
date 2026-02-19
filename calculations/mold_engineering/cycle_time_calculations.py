"""
CYCLE TIME AND MACHINE PARAMETERS CALCULATIONS
===============================================

Moduł obliczeń dla czasu cyklu wtrysku i parametrów wtryskarki.

Zawiera:
- Cycle time calculations (całkowity czas cyklu)
- Cooling time calculations (czas chłodzenia)
- Injection time calculations (czas wtrysku)
- Shot size and barrel capacity
- Machine selection (dobór wtryskarki)
- Plasticizing capacity
- Residence time calculations

Źródła:
- TORAY Plastics - Molding Cycle Estimation
- RJG Inc. - Cooling Time Calculations
- MISUMI Technical Tutorial
- Plastics Technology
- Team MFG Formulas
"""

import math
from enum import Enum
from dataclasses import dataclass, field
from typing import List, Optional, Tuple, Dict
import logging

logger = logging.getLogger(__name__)

# =============================================================================
# ENUMERATIONS
# =============================================================================

class MachineType(Enum):
    """Typ wtryskarki"""
    HYDRAULIC = "hydraulic"
    ELECTRIC = "electric"
    HYBRID = "hybrid"


class ClampType(Enum):
    """Typ zwarcia"""
    TOGGLE = "toggle"
    HYDRAULIC = "hydraulic_direct"
    TWO_PLATEN = "two_platen"


class RunnerType(Enum):
    """Typ systemu wlewowego"""
    COLD_RUNNER = "cold_runner"
    HOT_RUNNER = "hot_runner"
    INSULATED_RUNNER = "insulated_runner"


class EjectionMethod(Enum):
    """Metoda wypychania"""
    AUTOMATIC = "automatic"
    ROBOT = "robot"
    MANUAL = "manual"
    AIR = "air"


class MaterialCategory(Enum):
    """Kategoria materiału dla obliczeń"""
    GENERAL_PURPOSE = "general_purpose"  # PP, PE, PS
    ENGINEERING = "engineering"          # ABS, PC, PA, POM
    HIGH_PERFORMANCE = "high_performance" # PEEK, PPS, LCP


# =============================================================================
# CONSTANTS AND DATABASES
# =============================================================================

# Dyfuzyjność temperaturowa [m²/s] dla różnych tworzyw
THERMAL_DIFFUSIVITY = {
    "PP": 0.065e-6,
    "PE": 0.11e-6,
    "HDPE": 0.11e-6,
    "LDPE": 0.10e-6,
    "PS": 0.075e-6,
    "HIPS": 0.075e-6,
    "ABS": 0.08e-6,
    "PC": 0.11e-6,
    "PA6": 0.10e-6,
    "PA66": 0.10e-6,
    "POM": 0.09e-6,
    "PMMA": 0.09e-6,
    "PBT": 0.10e-6,
    "PET": 0.08e-6,
    "PVC": 0.08e-6,
    "TPU": 0.07e-6,
}

# Temperatury charakterystyczne [°C]
MATERIAL_TEMPERATURES = {
    # materiał: (temp_wtrysku, temp_formy, temp_wypychania, temp_HDT)
    "PP": (230, 40, 90, 100),
    "PE": (220, 30, 80, 80),
    "HDPE": (230, 40, 90, 80),
    "LDPE": (200, 30, 70, 75),
    "PS": (220, 40, 80, 85),
    "HIPS": (220, 40, 85, 90),
    "ABS": (240, 60, 90, 100),
    "PC": (290, 90, 130, 135),
    "PA6": (250, 80, 100, 75),
    "PA66": (280, 80, 110, 80),
    "POM": (200, 80, 110, 110),
    "PMMA": (230, 60, 90, 95),
    "PBT": (250, 60, 100, 65),
    "PET": (280, 30, 100, 75),
    "PVC": (190, 40, 70, 70),
}

# Gęstości stopu [g/cm³] (melt density dla PS = 0.93)
MELT_DENSITY = {
    "PS": 0.93,    # Referencja
    "PP": 0.74,
    "PE": 0.76,
    "HDPE": 0.76,
    "LDPE": 0.78,
    "ABS": 0.94,
    "PC": 1.08,
    "PA6": 0.98,
    "PA66": 1.00,
    "POM": 1.25,
    "PMMA": 1.05,
    "PBT": 1.20,
    "PVC": 1.30,
}

# Gęstości w temp. pokojowej [g/cm³]
SOLID_DENSITY = {
    "PS": 1.05,
    "PP": 0.91,
    "PE": 0.94,
    "HDPE": 0.95,
    "LDPE": 0.92,
    "ABS": 1.04,
    "PC": 1.20,
    "PA6": 1.13,
    "PA66": 1.14,
    "POM": 1.41,
    "PMMA": 1.18,
    "PBT": 1.31,
    "PVC": 1.40,
    "PET": 1.38,
}

# Typowe czasy maszyny (dry cycle) zależne od tonażu [s]
MACHINE_DRY_CYCLE = {
    # (min_tonnage, max_tonnage): (open_close_time, screw_time)
    (0, 80): (4, 1.5),
    (80, 200): (6, 2),
    (200, 500): (8, 3),
    (500, 1000): (12, 4),
    (1000, 2000): (15, 5),
    (2000, 5000): (20, 6),
}

# Prędkości wtrysku [g/s] dla typowych maszyn
INJECTION_SPEED_BY_TONNAGE = {
    # tonnage: typical_injection_speed [g/s]
    50: 50,
    80: 80,
    100: 100,
    150: 130,
    200: 150,
    300: 200,
    400: 250,
    500: 300,
    650: 350,
    800: 400,
    1000: 500,
    1500: 700,
    2000: 900,
}

# Wydajność plastyfikacji [kg/h] dla PS (typowa)
PLASTICIZING_CAPACITY = {
    # screw_diameter_mm: capacity_kg_h (dla PS)
    25: 15,
    30: 25,
    35: 35,
    40: 50,
    45: 65,
    50: 85,
    55: 105,
    60: 130,
    70: 180,
    80: 240,
    90: 300,
}


# =============================================================================
# DATA CLASSES
# =============================================================================

@dataclass
class CycleTimeResult:
    """Wynik obliczeń czasu cyklu"""
    injection_time_s: float
    holding_time_s: float
    cooling_time_s: float
    mold_open_close_s: float
    ejection_time_s: float
    total_cycle_time_s: float
    parts_per_hour: float
    dominant_phase: str
    notes: List[str] = field(default_factory=list)


@dataclass
class CoolingTimeResult:
    """Wynik obliczeń czasu chłodzenia"""
    cooling_time_s: float
    wall_thickness_mm: float
    thermal_diffusivity: float
    melt_temp_C: float
    mold_temp_C: float
    eject_temp_C: float
    method: str
    notes: List[str] = field(default_factory=list)


@dataclass
class InjectionTimeResult:
    """Wynik obliczeń czasu wtrysku"""
    fill_time_s: float
    holding_time_s: float
    total_injection_time_s: float
    shot_weight_g: float
    injection_rate_g_s: float
    notes: List[str] = field(default_factory=list)


@dataclass
class ShotSizeResult:
    """Wynik obliczeń wielkości wtrysku"""
    part_weight_g: float
    runner_weight_g: float
    total_shot_weight_g: float
    num_cavities: int
    shot_volume_cm3: float
    utilization_percent: float
    is_optimal: bool
    notes: List[str] = field(default_factory=list)


@dataclass
class MachineSelectionResult:
    """Wynik doboru wtryskarki"""
    required_clamping_force_ton: float
    required_shot_capacity_g: float
    required_plasticizing_g_s: float
    recommended_tonnage: int
    recommended_shot_size_g: float
    screw_diameter_mm: float
    is_suitable: bool
    utilization_clamping: float
    utilization_shot: float
    notes: List[str] = field(default_factory=list)


@dataclass
class PlasticizingResult:
    """Wynik obliczeń plastyfikacji"""
    plasticizing_time_s: float
    plasticizing_capacity_g_s: float
    shot_weight_g: float
    screw_recovery_time_s: float
    is_bottleneck: bool
    notes: List[str] = field(default_factory=list)


@dataclass
class ResidenceTimeResult:
    """Wynik obliczeń czasu przebywania w cylindrze"""
    residence_time_s: float
    residence_time_min: float
    barrel_capacity_g: float
    shot_weight_g: float
    num_shots_in_barrel: float
    is_acceptable: bool
    max_recommended_s: float
    notes: List[str] = field(default_factory=list)


# =============================================================================
# COOLING TIME CALCULATIONS
# =============================================================================

def calculate_cooling_time(
    wall_thickness_mm: float,
    material: str = "ABS",
    melt_temp_C: float = None,
    mold_temp_C: float = None,
    eject_temp_C: float = None,
    method: str = "analytical"
) -> CoolingTimeResult:
    """
    Oblicza czas chłodzenia wypraski.
    
    Wzór analityczny (TORAY):
        tc = (h²/π²α) × ln[(8/π²) × (Tm-Tw)/(Te-Tw)]
        
    gdzie:
        h = grubość ścianki [m]
        α = dyfuzyjność temperaturowa [m²/s]
        Tm = temperatura wtrysku [°C]
        Tw = temperatura formy [°C]
        Te = temperatura wypychania [°C]
    
    Wzór empiryczny:
        tc ≈ (grubość_mm)² × współczynnik_materiału
    
    Args:
        wall_thickness_mm: Grubość ścianki [mm]
        material: Materiał tworzywa
        melt_temp_C: Temperatura wtrysku [°C]
        mold_temp_C: Temperatura formy [°C]
        eject_temp_C: Temperatura wypychania [°C]
        method: Metoda obliczeń ("analytical" lub "empirical")
        
    Returns:
        CoolingTimeResult z obliczeniami
    """
    notes = []
    material = material.upper()
    
    # Pobierz właściwości materiału
    alpha = THERMAL_DIFFUSIVITY.get(material, 0.08e-6)
    
    # Pobierz temperatury domyślne jeśli nie podano
    temps = MATERIAL_TEMPERATURES.get(material, (240, 50, 90, 100))
    if melt_temp_C is None:
        melt_temp_C = temps[0]
    if mold_temp_C is None:
        mold_temp_C = temps[1]
    if eject_temp_C is None:
        eject_temp_C = temps[2]
    
    notes.append(f"Materiał: {material}, α = {alpha*1e6:.3f}×10⁻⁶ m²/s")
    notes.append(f"Temperatury: wtrysk={melt_temp_C}°C, forma={mold_temp_C}°C, wypychanie={eject_temp_C}°C")
    
    # Konwersja grubości do metrów
    h_m = wall_thickness_mm / 1000
    
    if method == "analytical":
        # Wzór analityczny
        # tc = (h²/π²α) × ln[(8/π²) × (Tm-Tw)/(Te-Tw)]
        temp_ratio = (8 / math.pi**2) * (melt_temp_C - mold_temp_C) / (eject_temp_C - mold_temp_C)
        
        if temp_ratio <= 1:
            notes.append("⚠️ Temp. wypychania zbyt blisko temp. formy - użyto empirycznej metody")
            method = "empirical"
        else:
            cooling_time = (h_m**2 / (math.pi**2 * alpha)) * math.log(temp_ratio)
            notes.append(f"Metoda: analityczna (wzór TORAY)")
    
    if method == "empirical":
        # Wzór empiryczny: tc ≈ h² × k
        # gdzie k zależy od materiału (typowo 1.5-3.0 s/mm²)
        k_factors = {
            "PP": 2.5, "PE": 2.0, "HDPE": 2.0, "LDPE": 2.2,
            "PS": 2.0, "ABS": 2.2, "PC": 3.0, "PA6": 2.5,
            "PA66": 2.5, "POM": 2.8, "PMMA": 2.3, "PVC": 2.5
        }
        k = k_factors.get(material, 2.5)
        cooling_time = wall_thickness_mm**2 * k / 10  # Dzielenie przez 10 dla realistycznych wartości
        notes.append(f"Metoda: empiryczna (k = {k})")
    
    # Korekta dla grubych ścian
    if wall_thickness_mm > 4:
        factor = 1 + (wall_thickness_mm - 4) * 0.1
        cooling_time *= factor
        notes.append(f"Korekta dla grubej ścianki (×{factor:.2f})")
    
    # Minimum praktyczne
    cooling_time = max(cooling_time, 2.0)
    
    return CoolingTimeResult(
        cooling_time_s=round(cooling_time, 1),
        wall_thickness_mm=wall_thickness_mm,
        thermal_diffusivity=alpha,
        melt_temp_C=melt_temp_C,
        mold_temp_C=mold_temp_C,
        eject_temp_C=eject_temp_C,
        method=method,
        notes=notes
    )


def estimate_cooling_time_quick(wall_thickness_mm: float) -> float:
    """
    Szybkie szacowanie czasu chłodzenia.
    
    Reguła kciuka: tc = grubość × 10 + 5
    (dla typowych tworzyw)
    
    Args:
        wall_thickness_mm: Grubość ścianki [mm]
        
    Returns:
        Szacowany czas chłodzenia [s]
    """
    return wall_thickness_mm * 2.5 + 3


# =============================================================================
# INJECTION TIME CALCULATIONS
# =============================================================================

def calculate_injection_time(
    shot_weight_g: float,
    injection_rate_g_s: float = None,
    machine_tonnage: int = 200,
    holding_time_s: float = None,
    wall_thickness_mm: float = 2.5
) -> InjectionTimeResult:
    """
    Oblicza czas wtrysku (napełniania + docisku).
    
    Wzór:
        t_fill = W / V + t_start
        t_total = t_fill + t_holding
        
    gdzie:
        W = masa wtrysku [g]
        V = prędkość wtrysku [g/s]
        t_start = czas startu śruby (~1s)
    
    Args:
        shot_weight_g: Masa wtrysku [g]
        injection_rate_g_s: Prędkość wtrysku [g/s] (None = automatycznie)
        machine_tonnage: Tonaż maszyny [ton]
        holding_time_s: Czas docisku [s] (None = automatycznie)
        wall_thickness_mm: Grubość ścianki [mm]
        
    Returns:
        InjectionTimeResult z obliczeniami
    """
    notes = []
    
    # Prędkość wtrysku
    if injection_rate_g_s is None:
        # Znajdź najbliższy tonaż
        tonnages = sorted(INJECTION_SPEED_BY_TONNAGE.keys())
        closest = min(tonnages, key=lambda x: abs(x - machine_tonnage))
        injection_rate_g_s = INJECTION_SPEED_BY_TONNAGE[closest]
        notes.append(f"Prędkość wtrysku dla {closest}T: {injection_rate_g_s} g/s")
    
    # Czas napełniania
    screw_start_time = 1.0  # Typowy czas startu śruby
    fill_time = shot_weight_g / injection_rate_g_s + screw_start_time
    
    # Czas docisku (holding)
    if holding_time_s is None:
        # Reguła: 1-3s zależnie od grubości
        if wall_thickness_mm < 2:
            holding_time_s = 1.0
        elif wall_thickness_mm < 3:
            holding_time_s = 2.0
        else:
            holding_time_s = 3.0
        notes.append(f"Czas docisku (auto): {holding_time_s}s dla grubości {wall_thickness_mm}mm")
    
    total_injection_time = fill_time + holding_time_s
    
    notes.append(f"Czas napełniania: {fill_time:.2f}s")
    notes.append(f"Czas docisku: {holding_time_s}s")
    
    return InjectionTimeResult(
        fill_time_s=round(fill_time, 2),
        holding_time_s=holding_time_s,
        total_injection_time_s=round(total_injection_time, 2),
        shot_weight_g=shot_weight_g,
        injection_rate_g_s=injection_rate_g_s,
        notes=notes
    )


# =============================================================================
# TOTAL CYCLE TIME CALCULATION
# =============================================================================

def calculate_cycle_time(
    wall_thickness_mm: float,
    shot_weight_g: float,
    material: str = "ABS",
    num_cavities: int = 1,
    machine_tonnage: int = 200,
    runner_type: RunnerType = RunnerType.COLD_RUNNER,
    ejection_method: EjectionMethod = EjectionMethod.AUTOMATIC,
    has_side_actions: bool = False,
    mold_temp_C: float = None,
    melt_temp_C: float = None
) -> CycleTimeResult:
    """
    Oblicza całkowity czas cyklu wtrysku.
    
    Wzór (TORAY):
        t = td + ti + tc
        
    gdzie:
        td = czas pośredni (dry cycle: otwarcie/zamknięcie, wypychanie)
        ti = czas wtrysku (napełnianie + docisk)
        tc = czas chłodzenia
    
    Args:
        wall_thickness_mm: Grubość ścianki [mm]
        shot_weight_g: Masa wtrysku [g]
        material: Materiał tworzywa
        num_cavities: Liczba gniazd
        machine_tonnage: Tonaż maszyny [ton]
        runner_type: Typ systemu wlewowego
        ejection_method: Metoda wypychania
        has_side_actions: Czy forma ma suwaki/mechanizmy boczne
        mold_temp_C: Temperatura formy [°C]
        melt_temp_C: Temperatura wtrysku [°C]
        
    Returns:
        CycleTimeResult z obliczeniami
    """
    notes = []
    
    # 1. Czas chłodzenia (dominujący!)
    cooling_result = calculate_cooling_time(
        wall_thickness_mm=wall_thickness_mm,
        material=material,
        mold_temp_C=mold_temp_C,
        melt_temp_C=melt_temp_C
    )
    cooling_time = cooling_result.cooling_time_s
    notes.append(f"Czas chłodzenia: {cooling_time}s (grubość {wall_thickness_mm}mm)")
    
    # 2. Czas wtrysku
    injection_result = calculate_injection_time(
        shot_weight_g=shot_weight_g,
        machine_tonnage=machine_tonnage,
        wall_thickness_mm=wall_thickness_mm
    )
    injection_time = injection_result.fill_time_s
    holding_time = injection_result.holding_time_s
    
    # 3. Czas otwarcia/zamknięcia formy (dry cycle)
    for (min_t, max_t), (open_close, screw) in MACHINE_DRY_CYCLE.items():
        if min_t <= machine_tonnage < max_t:
            mold_open_close = open_close
            break
    else:
        mold_open_close = 15  # Domyślnie dla dużych maszyn
    
    # Dodaj czas na mechanizmy boczne
    if has_side_actions:
        mold_open_close += 2
        notes.append("Dodano 2s na mechanizmy boczne")
    
    # 4. Czas wypychania
    ejection_times = {
        EjectionMethod.AUTOMATIC: 1.0,
        EjectionMethod.AIR: 1.5,
        EjectionMethod.ROBOT: 3.0,
        EjectionMethod.MANUAL: 5.0
    }
    ejection_time = ejection_times.get(ejection_method, 2.0)
    
    # Hot runner jest szybszy
    if runner_type == RunnerType.HOT_RUNNER:
        injection_time *= 0.8  # 20% szybsze napełnianie
        ejection_time -= 0.5   # Bez wypychania wlewka
        notes.append("Hot runner: szybszy wtrysk, bez wlewka")
    
    # 5. Całkowity czas cyklu
    total_cycle = injection_time + holding_time + cooling_time + mold_open_close + ejection_time
    
    # Określ dominującą fazę
    phases = {
        "cooling": cooling_time,
        "mold_movement": mold_open_close,
        "injection": injection_time + holding_time,
        "ejection": ejection_time
    }
    dominant_phase = max(phases, key=phases.get)
    
    # Części na godzinę
    parts_per_hour = (3600 / total_cycle) * num_cavities
    
    notes.append(f"Dominująca faza: {dominant_phase} ({phases[dominant_phase]:.1f}s)")
    notes.append(f"Części/godzinę: {parts_per_hour:.0f} (przy {num_cavities} gniazdach)")
    
    return CycleTimeResult(
        injection_time_s=round(injection_time, 1),
        holding_time_s=round(holding_time, 1),
        cooling_time_s=round(cooling_time, 1),
        mold_open_close_s=round(mold_open_close, 1),
        ejection_time_s=round(ejection_time, 1),
        total_cycle_time_s=round(total_cycle, 1),
        parts_per_hour=round(parts_per_hour, 0),
        dominant_phase=dominant_phase,
        notes=notes
    )


def estimate_cycle_time_quick(
    wall_thickness_mm: float,
    machine_tonnage: int = 200
) -> float:
    """
    Szybkie szacowanie czasu cyklu.
    
    Reguła ACO Mold:
        cycle = grubość × 10 + 5 (otwarcie) + korekty
    
    Args:
        wall_thickness_mm: Grubość ścianki [mm]
        machine_tonnage: Tonaż maszyny [ton]
        
    Returns:
        Szacowany czas cyklu [s]
    """
    base_cycle = wall_thickness_mm * 10 + 5
    
    # Korekta dla rozmiaru maszyny
    if machine_tonnage > 500:
        base_cycle += 3
    elif machine_tonnage > 200:
        base_cycle += 1
    
    return base_cycle


# =============================================================================
# SHOT SIZE AND BARREL CAPACITY
# =============================================================================

def calculate_shot_size(
    part_weight_g: float,
    num_cavities: int,
    runner_weight_g: float = None,
    material: str = "ABS",
    runner_type: RunnerType = RunnerType.COLD_RUNNER,
    machine_shot_capacity_g: float = None
) -> ShotSizeResult:
    """
    Oblicza wielkość wtrysku i wykorzystanie cylindra.
    
    Wzór:
        Shot = (n × part_weight + runner_weight) × (1 + shrinkage)
        
    Zasady:
        - GP materials (PP, PE, PS): 20-80% pojemności
        - Engineering (ABS, PC, PA): 30-50% pojemności
    
    Args:
        part_weight_g: Masa części [g]
        num_cavities: Liczba gniazd
        runner_weight_g: Masa wlewka [g] (None = automatycznie)
        material: Materiał tworzywa
        runner_type: Typ systemu wlewowego
        machine_shot_capacity_g: Pojemność wtrysku maszyny [g]
        
    Returns:
        ShotSizeResult z obliczeniami
    """
    notes = []
    material = material.upper()
    
    # Masa wlewka
    if runner_weight_g is None:
        if runner_type == RunnerType.HOT_RUNNER:
            runner_weight_g = 0
            notes.append("Hot runner: brak masy wlewka")
        else:
            # Szacowanie: 10-20% masy części
            runner_weight_g = part_weight_g * num_cavities * 0.15
            notes.append(f"Szacowana masa wlewka: {runner_weight_g:.1f}g")
    
    # Całkowita masa wtrysku
    total_shot_weight = part_weight_g * num_cavities + runner_weight_g
    
    # Objętość wtrysku
    density = SOLID_DENSITY.get(material, 1.05)
    shot_volume = total_shot_weight / density
    
    notes.append(f"Masa wtrysku: {total_shot_weight:.1f}g ({num_cavities} × {part_weight_g}g + {runner_weight_g:.1f}g wlewek)")
    notes.append(f"Objętość wtrysku: {shot_volume:.1f}cm³")
    
    # Sprawdź wykorzystanie cylindra
    utilization = 0
    is_optimal = True
    
    if machine_shot_capacity_g:
        utilization = (total_shot_weight / machine_shot_capacity_g) * 100
        
        # Określ kategorię materiału
        gp_materials = ["PP", "PE", "HDPE", "LDPE", "PS", "HIPS"]
        is_gp = material in gp_materials
        
        if is_gp:
            # 20-80% dla GP
            is_optimal = 20 <= utilization <= 80
            notes.append(f"Materiał GP: zalecane 20-80%, aktualne {utilization:.0f}%")
        else:
            # 30-50% dla engineering
            is_optimal = 30 <= utilization <= 50
            notes.append(f"Materiał inżynieryjny: zalecane 30-50%, aktualne {utilization:.0f}%")
        
        if utilization < 20:
            notes.append("⚠️ Za małe wykorzystanie - ryzyko degradacji materiału")
        elif utilization > 65:
            notes.append("⚠️ Za duże wykorzystanie - ryzyko niejednorodnego stopu")
    
    return ShotSizeResult(
        part_weight_g=part_weight_g,
        runner_weight_g=runner_weight_g,
        total_shot_weight_g=total_shot_weight,
        num_cavities=num_cavities,
        shot_volume_cm3=shot_volume,
        utilization_percent=utilization,
        is_optimal=is_optimal,
        notes=notes
    )


def convert_shot_capacity_for_material(
    ps_shot_capacity_g: float,
    target_material: str
) -> float:
    """
    Przelicza pojemność wtrysku z PS na inny materiał.
    
    Wzór:
        Capacity_material = Capacity_PS × (ρ_melt_PS / ρ_melt_material)
    
    Args:
        ps_shot_capacity_g: Pojemność dla PS [g]
        target_material: Docelowy materiał
        
    Returns:
        Pojemność dla docelowego materiału [g]
    """
    target_material = target_material.upper()
    
    ps_melt_density = MELT_DENSITY["PS"]
    target_melt_density = MELT_DENSITY.get(target_material, ps_melt_density)
    
    # Pojemność objętościowa jest stała, zmienia się masa
    return ps_shot_capacity_g * (target_melt_density / ps_melt_density)


# =============================================================================
# MACHINE SELECTION
# =============================================================================

def select_injection_machine(
    projected_area_cm2: float,
    shot_weight_g: float,
    material: str = "ABS",
    wall_thickness_mm: float = 2.5,
    cycle_time_s: float = None,
    safety_factor: float = 1.2
) -> MachineSelectionResult:
    """
    Dobiera wtryskarkę na podstawie wymagań formy.
    
    Kryteria:
        1. Siła zwarcia: F = A × P × SF
        2. Pojemność wtrysku: 20-65% dla optymalnej jakości
        3. Wydajność plastyfikacji: shot / cycle_time
    
    Args:
        projected_area_cm2: Rzutowana powierzchnia [cm²]
        shot_weight_g: Masa wtrysku [g]
        material: Materiał tworzywa
        wall_thickness_mm: Grubość ścianki [mm]
        cycle_time_s: Czas cyklu [s] (None = szacowany)
        safety_factor: Współczynnik bezpieczeństwa
        
    Returns:
        MachineSelectionResult z doborem
    """
    notes = []
    material = material.upper()
    
    # 1. Wymagana siła zwarcia
    # Ciśnienie w gnieździe zależy od materiału
    cavity_pressures = {
        "PP": 250, "PE": 200, "HDPE": 250, "LDPE": 200,
        "PS": 300, "ABS": 350, "PC": 400, "PA6": 350,
        "PA66": 350, "POM": 400, "PMMA": 350, "PVC": 300
    }
    cavity_pressure = cavity_pressures.get(material, 350)  # kg/cm²
    
    required_clamping = projected_area_cm2 * cavity_pressure / 1000 * safety_factor  # ton
    notes.append(f"Siła zwarcia: {projected_area_cm2}cm² × {cavity_pressure}kg/cm² × {safety_factor} = {required_clamping:.0f}T")
    
    # 2. Wymagana pojemność wtrysku (40% wykorzystania jako cel)
    required_shot_capacity = shot_weight_g / 0.40
    notes.append(f"Pojemność wtrysku: {shot_weight_g}g / 40% = {required_shot_capacity:.0f}g")
    
    # 3. Wymagana wydajność plastyfikacji
    if cycle_time_s is None:
        cycle_time_s = estimate_cycle_time_quick(wall_thickness_mm)
    
    required_plasticizing = shot_weight_g / cycle_time_s  # g/s
    notes.append(f"Plastyfikacja: {shot_weight_g}g / {cycle_time_s}s = {required_plasticizing:.1f}g/s")
    
    # Dobierz standardowy tonaż
    standard_tonnages = [50, 80, 100, 150, 200, 250, 300, 400, 500, 650, 800, 1000, 1300, 1600, 2000]
    recommended_tonnage = min(t for t in standard_tonnages if t >= required_clamping)
    
    # Typowa pojemność dla danego tonażu (przybliżenie: 1g na 1T)
    typical_shot_capacity = recommended_tonnage * 1.2  # g dla PS
    
    # Przelicz na docelowy materiał
    shot_capacity_material = convert_shot_capacity_for_material(typical_shot_capacity, material)
    
    # Średnica ślimaka (przybliżenie)
    screw_diameter = math.sqrt(typical_shot_capacity / 0.785 / 4) * 10  # mm (przy skoku 4D)
    screw_diameter = round(screw_diameter / 5) * 5  # Zaokrąglij do 5mm
    
    # Sprawdź odpowiedniość
    utilization_clamping = (required_clamping / recommended_tonnage) * 100
    utilization_shot = (shot_weight_g / shot_capacity_material) * 100
    
    is_suitable = (
        utilization_clamping <= 90 and
        20 <= utilization_shot <= 65 and
        required_plasticizing < shot_capacity_material / 3  # Plastyfikacja w ~3s
    )
    
    if utilization_clamping > 85:
        notes.append("⚠️ Wysokie wykorzystanie siły zwarcia - rozważ większą maszynę")
    if utilization_shot > 65:
        notes.append("⚠️ Wysokie wykorzystanie wtrysku - rozważ większy cylinder")
    if utilization_shot < 20:
        notes.append("⚠️ Niskie wykorzystanie wtrysku - rozważ mniejszy cylinder")
    
    return MachineSelectionResult(
        required_clamping_force_ton=round(required_clamping, 0),
        required_shot_capacity_g=round(required_shot_capacity, 0),
        required_plasticizing_g_s=round(required_plasticizing, 1),
        recommended_tonnage=recommended_tonnage,
        recommended_shot_size_g=round(shot_capacity_material, 0),
        screw_diameter_mm=screw_diameter,
        is_suitable=is_suitable,
        utilization_clamping=round(utilization_clamping, 1),
        utilization_shot=round(utilization_shot, 1),
        notes=notes
    )


# =============================================================================
# PLASTICIZING CAPACITY
# =============================================================================

def calculate_plasticizing_time(
    shot_weight_g: float,
    screw_diameter_mm: float = 50,
    material: str = "ABS",
    utilization_percent: float = 70
) -> PlasticizingResult:
    """
    Oblicza czas plastyfikacji (screw recovery).
    
    Wzór:
        t_plast = shot_weight / (plasticizing_capacity × utilization)
    
    Args:
        shot_weight_g: Masa wtrysku [g]
        screw_diameter_mm: Średnica ślimaka [mm]
        material: Materiał tworzywa
        utilization_percent: Wykorzystanie wydajności [%]
        
    Returns:
        PlasticizingResult z obliczeniami
    """
    notes = []
    material = material.upper()
    
    # Znajdź wydajność dla danej średnicy
    diameters = sorted(PLASTICIZING_CAPACITY.keys())
    closest = min(diameters, key=lambda x: abs(x - screw_diameter_mm))
    base_capacity_kg_h = PLASTICIZING_CAPACITY[closest]
    
    # Przelicz na g/s
    base_capacity_g_s = base_capacity_kg_h * 1000 / 3600
    
    # Korekta dla materiału (PS = 1.0)
    material_factors = {
        "PS": 1.0, "PP": 1.3, "PE": 1.4, "HDPE": 1.3,
        "ABS": 0.85, "PC": 0.7, "PA6": 0.9, "PA66": 0.85,
        "POM": 0.8, "PMMA": 0.75, "PVC": 0.6
    }
    material_factor = material_factors.get(material, 0.85)
    
    actual_capacity_g_s = base_capacity_g_s * material_factor * (utilization_percent / 100)
    
    notes.append(f"Ślimak Ø{closest}mm: {base_capacity_kg_h}kg/h dla PS")
    notes.append(f"Współczynnik dla {material}: {material_factor}")
    notes.append(f"Efektywna wydajność: {actual_capacity_g_s:.1f}g/s")
    
    # Czas plastyfikacji
    plasticizing_time = shot_weight_g / actual_capacity_g_s
    
    # Czy to wąskie gardło?
    # Typowy czas chłodzenia to ~10-30s, plastyfikacja powinna być krótsza
    is_bottleneck = plasticizing_time > 15
    
    if is_bottleneck:
        notes.append("⚠️ Plastyfikacja może być wąskim gardłem cyklu")
    
    return PlasticizingResult(
        plasticizing_time_s=round(plasticizing_time, 1),
        plasticizing_capacity_g_s=round(actual_capacity_g_s, 1),
        shot_weight_g=shot_weight_g,
        screw_recovery_time_s=round(plasticizing_time, 1),
        is_bottleneck=is_bottleneck,
        notes=notes
    )


# =============================================================================
# RESIDENCE TIME
# =============================================================================

def calculate_residence_time(
    shot_weight_g: float,
    cycle_time_s: float,
    barrel_capacity_g: float,
    material: str = "ABS"
) -> ResidenceTimeResult:
    """
    Oblicza czas przebywania materiału w cylindrze.
    
    Wzór:
        residence_time = (barrel_capacity / shot_weight) × cycle_time
        
    Zalecenia:
        - Max 5-10 min dla większości tworzyw
        - Max 3-5 min dla wrażliwych (PVC, POM)
    
    Args:
        shot_weight_g: Masa wtrysku [g]
        cycle_time_s: Czas cyklu [s]
        barrel_capacity_g: Pojemność cylindra [g]
        material: Materiał tworzywa
        
    Returns:
        ResidenceTimeResult z obliczeniami
    """
    notes = []
    material = material.upper()
    
    # Liczba wtrysków w cylindrze
    num_shots = barrel_capacity_g / shot_weight_g
    
    # Czas przebywania
    residence_time_s = num_shots * cycle_time_s
    residence_time_min = residence_time_s / 60
    
    # Maksymalny zalecany czas
    sensitive_materials = ["PVC", "POM", "PA6", "PA66", "PET"]
    if material in sensitive_materials:
        max_recommended_min = 4
    else:
        max_recommended_min = 8
    
    max_recommended_s = max_recommended_min * 60
    
    is_acceptable = residence_time_s <= max_recommended_s
    
    notes.append(f"Wtrysków w cylindrze: {num_shots:.1f}")
    notes.append(f"Czas przebywania: {residence_time_min:.1f} min")
    notes.append(f"Max zalecany dla {material}: {max_recommended_min} min")
    
    if not is_acceptable:
        notes.append("⚠️ Zbyt długi czas przebywania - ryzyko degradacji!")
        notes.append("Rozważ mniejszy cylinder lub szybszy cykl")
    
    return ResidenceTimeResult(
        residence_time_s=round(residence_time_s, 0),
        residence_time_min=round(residence_time_min, 1),
        barrel_capacity_g=barrel_capacity_g,
        shot_weight_g=shot_weight_g,
        num_shots_in_barrel=round(num_shots, 1),
        is_acceptable=is_acceptable,
        max_recommended_s=max_recommended_s,
        notes=notes
    )


# =============================================================================
# UTILITY FUNCTIONS
# =============================================================================

def get_machine_specifications(tonnage: int) -> Dict:
    """
    Zwraca typowe specyfikacje wtryskarki dla danego tonażu.
    
    Args:
        tonnage: Siła zwarcia [ton]
        
    Returns:
        Słownik ze specyfikacjami
    """
    # Przybliżone specyfikacje typowej wtryskarki
    specs = {
        "clamping_force_ton": tonnage,
        "shot_capacity_ps_g": tonnage * 1.2,
        "screw_diameter_mm": round(math.sqrt(tonnage) * 1.5, 0),
        "injection_pressure_bar": min(2500, 1500 + tonnage),
        "injection_rate_cm3_s": tonnage * 0.5,
        "platen_size_mm": round(math.sqrt(tonnage) * 30, -1),
        "max_mold_height_mm": round(math.sqrt(tonnage) * 15, -1),
        "dry_cycle_s": 2 + tonnage / 200,
        "typical_power_kW": round(tonnage * 0.1, 0),
    }
    return specs


def calculate_production_output(
    cycle_time_s: float,
    num_cavities: int,
    efficiency_percent: float = 85,
    shift_hours: float = 8
) -> Dict:
    """
    Oblicza wydajność produkcji.
    
    Args:
        cycle_time_s: Czas cyklu [s]
        num_cavities: Liczba gniazd
        efficiency_percent: Efektywność OEE [%]
        shift_hours: Godziny na zmianę
        
    Returns:
        Słownik z wydajnością
    """
    theoretical_parts_hour = (3600 / cycle_time_s) * num_cavities
    actual_parts_hour = theoretical_parts_hour * (efficiency_percent / 100)
    parts_per_shift = actual_parts_hour * shift_hours
    parts_per_day = parts_per_shift * 3  # 3 zmiany
    parts_per_month = parts_per_day * 22  # 22 dni robocze
    
    return {
        "theoretical_parts_hour": round(theoretical_parts_hour, 0),
        "actual_parts_hour": round(actual_parts_hour, 0),
        "parts_per_shift": round(parts_per_shift, 0),
        "parts_per_day": round(parts_per_day, 0),
        "parts_per_month": round(parts_per_month, 0),
        "cycles_per_hour": round(3600 / cycle_time_s, 1),
        "efficiency_percent": efficiency_percent
    }


# =============================================================================
# EXAMPLE USAGE
# =============================================================================

if __name__ == "__main__":
    logger.info("=" * 70)
    logger.info("CYCLE TIME & MACHINE PARAMETERS - PRZYKŁADY UŻYCIA")
    logger.info("=" * 70)
    
    # Przykład 1: Czas chłodzenia
    logger.info("\n1. CZAS CHŁODZENIA")
    logger.info("-" * 40)
    cooling = calculate_cooling_time(
        wall_thickness_mm=2.5,
        material="ABS",
        melt_temp_C=240,
        mold_temp_C=60
    )
    logger.info(f"Grubość: {cooling.wall_thickness_mm}mm")
    logger.info(f"Materiał: ABS")
    logger.info(f"Czas chłodzenia: {cooling.cooling_time_s}s")
    
    # Przykład 2: Czas wtrysku
    logger.info("\n2. CZAS WTRYSKU")
    logger.info("-" * 40)
    injection = calculate_injection_time(
        shot_weight_g=150,
        machine_tonnage=200,
        wall_thickness_mm=2.5
    )
    logger.info(f"Masa wtrysku: {injection.shot_weight_g}g")
    logger.info(f"Czas napełniania: {injection.fill_time_s}s")
    logger.info(f"Czas docisku: {injection.holding_time_s}s")
    logger.info(f"Razem: {injection.total_injection_time_s}s")
    
    # Przykład 3: Całkowity czas cyklu
    logger.info("\n3. CAŁKOWITY CZAS CYKLU")
    logger.info("-" * 40)
    cycle = calculate_cycle_time(
        wall_thickness_mm=2.5,
        shot_weight_g=150,
        material="ABS",
        num_cavities=4,
        machine_tonnage=200,
        ejection_method=EjectionMethod.AUTOMATIC
    )
    logger.info(f"Wtrysk: {cycle.injection_time_s}s")
    logger.info(f"Docisk: {cycle.holding_time_s}s")
    logger.info(f"Chłodzenie: {cycle.cooling_time_s}s")
    logger.info(f"Otwarcie/zamknięcie: {cycle.mold_open_close_s}s")
    logger.info(f"Wypychanie: {cycle.ejection_time_s}s")
    logger.info(f"RAZEM: {cycle.total_cycle_time_s}s")
    logger.info(f"Części/godz: {cycle.parts_per_hour}")
    logger.info(f"Dominująca faza: {cycle.dominant_phase}")
    
    # Przykład 4: Shot size
    logger.info("\n4. WIELKOŚĆ WTRYSKU")
    logger.info("-" * 40)
    shot = calculate_shot_size(
        part_weight_g=25,
        num_cavities=4,
        material="ABS",
        machine_shot_capacity_g=250
    )
    logger.info(f"Masa części: {shot.part_weight_g}g × {shot.num_cavities} gniazd")
    logger.info(f"Masa wlewka: {shot.runner_weight_g:.1f}g")
    logger.info(f"Całkowity wtrysk: {shot.total_shot_weight_g:.1f}g")
    logger.info(f"Wykorzystanie cylindra: {shot.utilization_percent:.0f}%")
    logger.info(f"Optymalne: {'TAK' if shot.is_optimal else 'NIE'}")
    
    # Przykład 5: Dobór maszyny
    logger.info("\n5. DOBÓR WTRYSKARKI")
    logger.info("-" * 40)
    machine = select_injection_machine(
        projected_area_cm2=150,
        shot_weight_g=120,
        material="ABS",
        wall_thickness_mm=2.5
    )
    logger.info(f"Wymagana siła zwarcia: {machine.required_clamping_force_ton}T")
    logger.info(f"Zalecany tonaż: {machine.recommended_tonnage}T")
    logger.info(f"Średnica ślimaka: {machine.screw_diameter_mm}mm")
    logger.info(f"Wykorzystanie zwarcia: {machine.utilization_clamping}%")
    logger.info(f"Wykorzystanie wtrysku: {machine.utilization_shot}%")
    logger.info(f"Odpowiednia: {'TAK' if machine.is_suitable else 'NIE'}")
    
    # Przykład 6: Czas plastyfikacji
    logger.info("\n6. CZAS PLASTYFIKACJI")
    logger.info("-" * 40)
    plast = calculate_plasticizing_time(
        shot_weight_g=150,
        screw_diameter_mm=50,
        material="ABS"
    )
    logger.info(f"Wydajność: {plast.plasticizing_capacity_g_s}g/s")
    logger.info(f"Czas plastyfikacji: {plast.plasticizing_time_s}s")
    logger.info(f"Wąskie gardło: {'TAK' if plast.is_bottleneck else 'NIE'}")
    
    # Przykład 7: Czas przebywania
    logger.info("\n7. CZAS PRZEBYWANIA W CYLINDRZE")
    logger.info("-" * 40)
    residence = calculate_residence_time(
        shot_weight_g=150,
        cycle_time_s=25,
        barrel_capacity_g=400,
        material="ABS"
    )
    logger.info(f"Wtrysków w cylindrze: {residence.num_shots_in_barrel}")
    logger.info(f"Czas przebywania: {residence.residence_time_min} min")
    logger.info(f"Max zalecany: {residence.max_recommended_s/60} min")
    logger.info(f"Akceptowalny: {'TAK' if residence.is_acceptable else 'NIE'}")
    
    # Przykład 8: Wydajność produkcji
    logger.info("\n8. WYDAJNOŚĆ PRODUKCJI")
    logger.info("-" * 40)
    output = calculate_production_output(
        cycle_time_s=25,
        num_cavities=4,
        efficiency_percent=85
    )
    logger.info(f"Cykli/godz: {output['cycles_per_hour']}")
    logger.info(f"Części/godz (teoretycznie): {output['theoretical_parts_hour']}")
    logger.info(f"Części/godz (rzeczywiste @85%): {output['actual_parts_hour']}")
    logger.info(f"Części/zmiana (8h): {output['parts_per_shift']}")
    logger.info(f"Części/miesiąc: {output['parts_per_month']}")
    
    logger.info("\n" + "=" * 70)
    logger.info("KONIEC PRZYKŁADÓW")
    logger.info("=" * 70)
