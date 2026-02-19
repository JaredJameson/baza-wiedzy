"""
INJECTION MOLD DESIGN - CAVITY CALCULATIONS
============================================

Moduł zawiera wzory do obliczeń związanych z gniazdami formy:
- Ugięcie płyty gniazda (deflection)
- Minimalna grubość ścianki gniazda
- Wytrzymałość gniazd prostokątnych
- Liczba gniazd w formie
- Wymiary robocze gniazda

Źródła:
- MISUMI Technical Tutorial
- Injection Mold Design Formula & Calculations (Madan Mohan, 2022)
- KEYENCE Machining Formula Collection
"""

import math
from dataclasses import dataclass
from enum import Enum
from typing import Optional, Tuple
import logging

logger = logging.getLogger(__name__)


# =============================================================================
# STAŁE MATERIAŁOWE
# =============================================================================

class MoldSteelGrade(Enum):
    """Gatunki stali na formy z modułem Younga"""
    P20 = "P20 (1.2311)"
    P20_NI = "P20+Ni (1.2738)"
    H13 = "H13 (1.2344)"
    H11 = "H11 (1.2343)"
    S136 = "S136 (STAVAX)"
    NAK80 = "NAK80"
    S7 = "S7"


# Moduł Younga dla stali [kgf/cm² i MPa]
ELASTIC_MODULUS = {
    # Standard: 2.1 × 10^6 kgf/cm² = 210,000 MPa = 210 GPa
    MoldSteelGrade.P20: {"kgf_cm2": 2.1e6, "mpa": 210000},
    MoldSteelGrade.P20_NI: {"kgf_cm2": 2.1e6, "mpa": 210000},
    MoldSteelGrade.H13: {"kgf_cm2": 2.15e6, "mpa": 215000},
    MoldSteelGrade.H11: {"kgf_cm2": 2.15e6, "mpa": 215000},
    MoldSteelGrade.S136: {"kgf_cm2": 2.0e6, "mpa": 200000},
    MoldSteelGrade.NAK80: {"kgf_cm2": 2.1e6, "mpa": 210000},
    MoldSteelGrade.S7: {"kgf_cm2": 2.07e6, "mpa": 207000},
}

# Typowe ciśnienia w gnieździe [kgf/cm²]
TYPICAL_CAVITY_PRESSURES = {
    "PP": 250,
    "PE": 250,
    "PS": 300,
    "ABS": 400,
    "PA": 450,
    "PA-GF": 500,
    "PC": 600,
    "POM": 500,
    "PMMA": 450,
    "PBT": 450,
    "PET": 500,
    "PEEK": 700,
    "PPS": 600,
    "default": 400
}


# =============================================================================
# 03-IMD: CAVITY PLATE DEFLECTION
# =============================================================================

@dataclass
class CavityDeflectionResult:
    """Wynik obliczeń ugięcia płyty gniazda"""
    max_deflection_mm: float
    is_acceptable: bool
    recommended_thickness_mm: Optional[float]
    safety_factor: float
    notes: list[str]


def calculate_cavity_plate_deflection(
    plate_width_mm: float,        # B: Szerokość płyty gniazda [mm]
    pressure_area_width_mm: float, # b: Szerokość obszaru pod ciśnieniem [mm]
    spacer_distance_mm: float,     # L: Odległość między podpórkami [mm]
    pressure_area_length_mm: float, # l: Długość obszaru pod ciśnieniem [mm]
    plate_thickness_mm: float,     # h: Grubość płyty [mm]
    cavity_pressure_kgf_cm2: float, # p: Ciśnienie w gnieździe [kgf/cm²]
    steel_grade: MoldSteelGrade = MoldSteelGrade.P20,
    max_allowable_deflection_mm: float = 0.05
) -> CavityDeflectionResult:
    """
    Oblicza maksymalne ugięcie płyty gniazda (strona ruchoma).
    
    WZÓR (MISUMI #017):
    δmax = (5 × p × b × l⁴) / (32 × E × B × h³)
    
    Gdzie:
    - δmax: maksymalne ugięcie [mm]
    - p: ciśnienie w gnieździe [kgf/cm²]
    - b: szerokość obszaru pod ciśnieniem [mm → cm do obliczeń]
    - l: długość obszaru pod ciśnieniem [mm → cm]
    - B: szerokość płyty [mm → cm]
    - h: grubość płyty [mm → cm]
    - E: moduł Younga [kgf/cm²]
    
    UWAGA: Wzór jest przybliżeniem. W rzeczywistości płyta ma
    otwory pod wypychacze, kieszenie suwaków itp. co komplikuje
    dokładne obliczenia. Zaleca się dodanie marginesu bezpieczeństwa.
    
    Args:
        plate_width_mm: Szerokość płyty gniazda [mm]
        pressure_area_width_mm: Szerokość obszaru ciśnienia [mm]
        spacer_distance_mm: Odległość wewnętrzna między podpórkami [mm]
        pressure_area_length_mm: Długość obszaru ciśnienia [mm]
        plate_thickness_mm: Grubość płyty [mm]
        cavity_pressure_kgf_cm2: Ciśnienie w gnieździe [kgf/cm²]
        steel_grade: Gatunek stali
        max_allowable_deflection_mm: Maksymalne dopuszczalne ugięcie [mm]
        
    Returns:
        CavityDeflectionResult z ugięciem i oceną
    """
    notes = []
    
    # Konwersja mm → cm (wzór wymaga cm)
    B = plate_width_mm / 10
    b = pressure_area_width_mm / 10
    L = spacer_distance_mm / 10
    l = pressure_area_length_mm / 10
    h = plate_thickness_mm / 10
    p = cavity_pressure_kgf_cm2
    
    # Moduł Younga
    E = ELASTIC_MODULUS[steel_grade]["kgf_cm2"]
    
    # Obliczenie ugięcia
    # δmax = (5 × p × b × l⁴) / (32 × E × B × h³)
    numerator = 5 * p * b * (l ** 4)
    denominator = 32 * E * B * (h ** 3)
    
    if denominator == 0:
        raise ValueError("Denominator is zero - check input values")
    
    deflection_cm = numerator / denominator
    deflection_mm = deflection_cm * 10
    
    # Ocena
    is_acceptable = deflection_mm <= max_allowable_deflection_mm
    safety_factor = max_allowable_deflection_mm / deflection_mm if deflection_mm > 0 else float('inf')
    
    if not is_acceptable:
        notes.append(f"Ugięcie {deflection_mm:.4f}mm przekracza dopuszczalne {max_allowable_deflection_mm}mm")
        notes.append("Rozważ zwiększenie grubości płyty lub dodanie podpór")
    
    if safety_factor < 1.5:
        notes.append("Współczynnik bezpieczeństwa < 1.5 - rozważ dodatkowy margines")
    
    # Oblicz rekomendowaną grubość dla akceptowalnego ugięcia
    # h = ∛((5 × p × b × l⁴) / (32 × E × B × δmax))
    recommended_h_cm = ((5 * p * b * (l ** 4)) / (32 * E * B * (max_allowable_deflection_mm / 10))) ** (1/3)
    recommended_thickness_mm = recommended_h_cm * 10 if not is_acceptable else None
    
    return CavityDeflectionResult(
        max_deflection_mm=round(deflection_mm, 5),
        is_acceptable=is_acceptable,
        recommended_thickness_mm=round(recommended_thickness_mm, 1) if recommended_thickness_mm else None,
        safety_factor=round(safety_factor, 2),
        notes=notes
    )


def calculate_minimum_plate_thickness(
    plate_width_mm: float,
    pressure_area_width_mm: float,
    spacer_distance_mm: float,
    pressure_area_length_mm: float,
    cavity_pressure_kgf_cm2: float,
    max_deflection_mm: float = 0.05,
    steel_grade: MoldSteelGrade = MoldSteelGrade.P20
) -> float:
    """
    Oblicza minimalną grubość płyty gniazda dla zadanego ugięcia.
    
    WZÓR (przekształcony):
    h = ∛((5 × p × b × L⁴) / (32 × E × B × δmax))
    
    Args:
        plate_width_mm: Szerokość płyty [mm]
        pressure_area_width_mm: Szerokość obszaru ciśnienia [mm]
        spacer_distance_mm: Odległość między podpórkami [mm]
        pressure_area_length_mm: Długość obszaru ciśnienia [mm]
        cavity_pressure_kgf_cm2: Ciśnienie w gnieździe [kgf/cm²]
        max_deflection_mm: Maksymalne dopuszczalne ugięcie [mm]
        steel_grade: Gatunek stali
        
    Returns:
        Minimalna grubość płyty [mm]
    """
    # Konwersja mm → cm
    B = plate_width_mm / 10
    b = pressure_area_width_mm / 10
    L = spacer_distance_mm / 10
    l = pressure_area_length_mm / 10
    p = cavity_pressure_kgf_cm2
    delta_max = max_deflection_mm / 10
    
    E = ELASTIC_MODULUS[steel_grade]["kgf_cm2"]
    
    # h = ∛((5 × p × b × L⁴) / (32 × E × B × δmax))
    h_cm = ((5 * p * b * (l ** 4)) / (32 * E * B * delta_max)) ** (1/3)
    
    return round(h_cm * 10, 1)


# =============================================================================
# 04-IMD: MINIMUM WALL THICKNESS OF MOLD CAVITY
# =============================================================================

@dataclass
class CavityWallThicknessResult:
    """Wynik obliczeń grubości ścianki gniazda"""
    min_wall_thickness_mm: float
    actual_deflection_mm: float
    is_adequate: bool
    notes: list[str]


def calculate_cavity_wall_thickness(
    cavity_length_mm: float,      # l: Długość wewnętrzna gniazda [mm]
    cavity_depth_mm: float,       # a: Głębokość ścianki bocznej [mm]
    cavity_height_mm: float,      # b: Wysokość gniazda [mm]
    cavity_pressure_kgf_cm2: float,  # p: Ciśnienie w gnieździe [kgf/cm²]
    max_strain_mm: float = 0.015, # σmax: Maksymalne dopuszczalne odkształcenie [mm]
    steel_grade: MoldSteelGrade = MoldSteelGrade.P20
) -> CavityWallThicknessResult:
    """
    Oblicza minimalną grubość ścianki bocznej gniazda prostokątnego.
    
    Dla gniazda z podziałem na powierzchni dolnej (bottom surface parting).
    
    WZÓR (MISUMI #139):
    h = √((p × l × a² × b) / (E × σmax))
    
    Gdzie:
    - h: grubość ścianki [mm]
    - p: ciśnienie wewnętrzne gniazda [kgf/cm²]
    - l: długość wewnętrzna gniazda [mm → cm]
    - a: głębokość ścianki bocznej odbierającej ciśnienie [mm → cm]
    - b: wysokość gniazda [mm → cm]
    - E: moduł sprężystości [kgf/cm²]
    - σmax: maksymalne dopuszczalne odkształcenie [mm → cm]
    
    TYPOWE WARTOŚCI:
    - Ciśnienie p: 200-600 kgf/cm² (ABS ~400, PC ~600)
    - σmax: 0.01-0.02 mm
    
    Args:
        cavity_length_mm: Długość wewnętrzna gniazda [mm]
        cavity_depth_mm: Głębokość ścianki bocznej [mm]
        cavity_height_mm: Wysokość gniazda [mm]
        cavity_pressure_kgf_cm2: Ciśnienie w gnieździe [kgf/cm²]
        max_strain_mm: Maksymalne dopuszczalne odkształcenie [mm]
        steel_grade: Gatunek stali
        
    Returns:
        CavityWallThicknessResult z minimalną grubością
    """
    notes = []
    
    # Konwersja mm → cm
    l = cavity_length_mm / 10
    a = cavity_depth_mm / 10
    b = cavity_height_mm / 10
    p = cavity_pressure_kgf_cm2
    sigma_max = max_strain_mm / 10
    
    E = ELASTIC_MODULUS[steel_grade]["kgf_cm2"]
    
    # h = √((p × l × a² × b) / (E × σmax))
    numerator = p * l * (a ** 2) * b
    denominator = E * sigma_max
    
    h_cm = math.sqrt(numerator / denominator)
    h_mm = h_cm * 10
    
    # Dodaj margines bezpieczeństwa 20%
    h_mm_safe = h_mm * 1.2
    
    # Sprawdź czy jest sensowna
    if h_mm < 10:
        notes.append("Obliczona grubość < 10mm - sprawdź dane wejściowe")
    if h_mm > 100:
        notes.append("Obliczona grubość > 100mm - rozważ wkładki lub inną konstrukcję")
    
    return CavityWallThicknessResult(
        min_wall_thickness_mm=round(h_mm_safe, 1),
        actual_deflection_mm=round(max_strain_mm, 4),
        is_adequate=True,
        notes=notes
    )


# =============================================================================
# 05-IMD: NUMBER OF CAVITIES CALCULATION
# =============================================================================

@dataclass
class CavityCountResult:
    """Wynik obliczeń liczby gniazd"""
    recommended_cavities: int
    max_by_clamp_force: int
    max_by_shot_size: int
    max_by_platen_size: int
    economical_optimum: int
    standard_options: list[int]
    notes: list[str]


def calculate_number_of_cavities(
    # Dane wtryskarki
    machine_clamp_force_ton: float,
    machine_shot_size_cm3: float,
    machine_platen_width_mm: float,
    machine_platen_height_mm: float,
    
    # Dane części
    part_projected_area_cm2: float,
    part_volume_cm3: float,
    part_width_mm: float,
    part_length_mm: float,
    
    # Parametry procesu
    cavity_pressure_kgf_cm2: float = 400,
    runner_percentage: float = 0.15,  # 15% objętości na kanały
    
    # Wymagania produkcyjne
    annual_volume: int = 100000,
    operating_hours_per_year: int = 6000,
    target_cycle_time_s: float = 30.0
) -> CavityCountResult:
    """
    Oblicza optymalną liczbę gniazd w formie.
    
    METODY OBLICZEŃ:
    
    1. Z siły zwarcia (Tonnage method):
       N_clamp = F_machine / (p × A_part × SF)
       
    2. Z pojemności wtrysku (Shot size method):
       N_shot = (V_shot × η) / (V_part × (1 + runner%))
       
    3. Z wymiarów płyty (Platen size method):
       N_platen = (W_platen × H_platen) / (A_mold_per_cavity)
       
    4. Ekonomiczna (Production method):
       N_economic = (Annual_volume × Cycle_time) / (Operating_hours × 3600)
    
    Args:
        machine_clamp_force_ton: Siła zwarcia wtryskarki [ton]
        machine_shot_size_cm3: Pojemność wtrysku [cm³]
        machine_platen_width_mm: Szerokość płyty [mm]
        machine_platen_height_mm: Wysokość płyty [mm]
        part_projected_area_cm2: Powierzchnia rzutu części [cm²]
        part_volume_cm3: Objętość części [cm³]
        part_width_mm: Szerokość części [mm]
        part_length_mm: Długość części [mm]
        cavity_pressure_kgf_cm2: Ciśnienie w gnieździe [kgf/cm²]
        runner_percentage: Procent objętości na kanały (0-1)
        annual_volume: Roczne zapotrzebowanie [szt]
        operating_hours_per_year: Godziny pracy rocznie [h]
        target_cycle_time_s: Docelowy czas cyklu [s]
        
    Returns:
        CavityCountResult z rekomendacją i analizą
    """
    notes = []
    
    # 1. METODA SIŁY ZWARCIA
    # N = F / (p × A)
    # Dodajemy 20% na kanały i 20% margines bezpieczeństwa
    safety_factor = 1.2
    runner_area_factor = 1.2
    
    max_clamp = int(
        (machine_clamp_force_ton * 1000) /  # ton → kg
        (cavity_pressure_kgf_cm2 * part_projected_area_cm2 * runner_area_factor * safety_factor)
    )
    max_clamp = max(1, max_clamp)
    
    # 2. METODA POJEMNOŚCI WTRYSKU
    # Wykorzystanie 80% pojemności
    utilization = 0.80
    effective_shot = machine_shot_size_cm3 * utilization
    part_with_runner = part_volume_cm3 * (1 + runner_percentage)
    
    max_shot = int(effective_shot / part_with_runner)
    max_shot = max(1, max_shot)
    
    # 3. METODA WYMIARÓW PŁYTY
    # Zakładamy margines 80mm z każdej strony formy
    # i 10mm między gniazdami
    margin = 80  # mm
    spacing = 10  # mm
    
    available_width = machine_platen_width_mm - 2 * margin
    available_height = machine_platen_height_mm - 2 * margin
    
    cavities_x = int(available_width / (part_width_mm + spacing))
    cavities_y = int(available_height / (part_length_mm + spacing))
    
    max_platen = cavities_x * cavities_y
    max_platen = max(1, max_platen)
    
    # 4. METODA EKONOMICZNA
    # N = (Volume × Cycle) / (Hours × 3600)
    parts_needed_per_second = annual_volume / (operating_hours_per_year * 3600)
    parts_per_cycle = parts_needed_per_second * target_cycle_time_s
    
    economic_optimum = max(1, int(math.ceil(parts_per_cycle)))
    
    # Określ maksymalną możliwą liczbę gniazd
    max_possible = min(max_clamp, max_shot, max_platen)
    
    # Standardowe liczby gniazd
    standard_counts = [1, 2, 4, 8, 16, 24, 32, 48, 64, 96, 128]
    valid_standards = [n for n in standard_counts if n <= max_possible]
    
    # Znajdź najbliższą standardową liczbę do optimum ekonomicznego
    if valid_standards:
        recommended = min(valid_standards, key=lambda x: abs(x - economic_optimum))
        # Ale nie więcej niż możliwe
        recommended = min(recommended, max_possible)
    else:
        recommended = 1
    
    # Notatki
    if max_clamp < economic_optimum:
        notes.append(f"Siła zwarcia limituje do {max_clamp} gniazd (potrzeba {economic_optimum})")
    if max_shot < economic_optimum:
        notes.append(f"Pojemność wtrysku limituje do {max_shot} gniazd")
    if max_platen < economic_optimum:
        notes.append(f"Wymiary płyty limitują do {max_platen} gniazd")
    
    if recommended < economic_optimum:
        notes.append(f"Rozważ większą wtryskarkę dla optimum ekonomicznego ({economic_optimum} gniazd)")
    
    return CavityCountResult(
        recommended_cavities=recommended,
        max_by_clamp_force=max_clamp,
        max_by_shot_size=max_shot,
        max_by_platen_size=max_platen,
        economical_optimum=economic_optimum,
        standard_options=valid_standards,
        notes=notes
    )


# =============================================================================
# 06-IMD: CAVITY STRENGTH CALCULATION (Rectangular)
# =============================================================================

@dataclass 
class CavityStrengthResult:
    """Wynik obliczeń wytrzymałości gniazda"""
    wall_stress_mpa: float
    safety_factor: float
    is_safe: bool
    max_pressure_mpa: float
    notes: list[str]


def calculate_rectangular_cavity_strength(
    wall_thickness_mm: float,
    cavity_length_mm: float,
    cavity_width_mm: float,
    cavity_depth_mm: float,
    cavity_pressure_mpa: float,
    yield_strength_mpa: float = 800,  # Typowe dla P20
    safety_factor_required: float = 2.0
) -> CavityStrengthResult:
    """
    Oblicza wytrzymałość prostokątnego gniazda.
    
    TEORIA:
    Ścianki gniazda traktowane są jak płyty obciążone ciśnieniem.
    Naprężenia obliczane wg teorii płyt cienkich.
    
    WZÓR przybliżony dla ścianki prostokątnej:
    σ = β × p × (L/t)²
    
    Gdzie:
    - σ: naprężenie [MPa]
    - β: współczynnik zależny od warunków brzegowych (~0.3-0.75)
    - p: ciśnienie [MPa]
    - L: większy wymiar ścianki [mm]
    - t: grubość ścianki [mm]
    
    Args:
        wall_thickness_mm: Grubość ścianki [mm]
        cavity_length_mm: Długość gniazda [mm]
        cavity_width_mm: Szerokość gniazda [mm]
        cavity_depth_mm: Głębokość gniazda [mm]
        cavity_pressure_mpa: Ciśnienie w gnieździe [MPa]
        yield_strength_mpa: Granica plastyczności stali [MPa]
        safety_factor_required: Wymagany współczynnik bezpieczeństwa
        
    Returns:
        CavityStrengthResult z oceną wytrzymałości
    """
    notes = []
    
    # Współczynnik β dla ścianki utwierdzonej na krawędziach
    # (konserwatywne założenie)
    beta = 0.5
    
    # Znajdź krytyczny wymiar (większy z długości/szerokości)
    L = max(cavity_length_mm, cavity_width_mm, cavity_depth_mm)
    t = wall_thickness_mm
    
    # Oblicz naprężenie
    # σ = β × p × (L/t)²
    stress_mpa = beta * cavity_pressure_mpa * ((L / t) ** 2)
    
    # Współczynnik bezpieczeństwa
    actual_sf = yield_strength_mpa / stress_mpa if stress_mpa > 0 else float('inf')
    
    is_safe = actual_sf >= safety_factor_required
    
    # Maksymalne dopuszczalne ciśnienie
    max_pressure = yield_strength_mpa / (safety_factor_required * beta * ((L / t) ** 2))
    
    # Notatki
    if not is_safe:
        notes.append(f"Współczynnik bezpieczeństwa {actual_sf:.2f} < {safety_factor_required}")
        notes.append(f"Zwiększ grubość ścianki lub użyj mocniejszej stali")
    
    if L / t > 20:
        notes.append(f"Stosunek L/t = {L/t:.1f} > 20 - ścianka bardzo smukła")
    
    return CavityStrengthResult(
        wall_stress_mpa=round(stress_mpa, 1),
        safety_factor=round(actual_sf, 2),
        is_safe=is_safe,
        max_pressure_mpa=round(max_pressure, 1),
        notes=notes
    )


# =============================================================================
# 188-IMD: CAVITY WORKING DIMENSION
# =============================================================================

def calculate_cavity_working_dimension(
    nominal_dimension_mm: float,
    shrinkage_rate: float,  # np. 0.005 dla 0.5%
    tolerance_mm: float,
    is_hole: bool = False
) -> Tuple[float, float, float]:
    """
    Oblicza wymiar roboczy gniazda z uwzględnieniem skurczu.
    
    WZÓR:
    - Dla wymiarów zewnętrznych: D_cavity = D_part × (1 + S)
    - Dla otworów: D_cavity = D_part × (1 + S) - może być mniejszy
    
    Gdzie:
    - D_cavity: wymiar gniazda
    - D_part: wymiar nominalny części
    - S: współczynnik skurczu (0.001-0.030)
    
    TOLERANCJE GNIAZDA:
    - Zazwyczaj 1/3 tolerancji części
    
    Args:
        nominal_dimension_mm: Wymiar nominalny części [mm]
        shrinkage_rate: Współczynnik skurczu (np. 0.005 = 0.5%)
        tolerance_mm: Tolerancja części [mm]
        is_hole: Czy to otwór (True) czy wymiar zewnętrzny (False)
        
    Returns:
        Tuple[nominal, min, max] - wymiary gniazda
    """
    # Wymiar nominalny z kompensacją skurczu
    cavity_nominal = nominal_dimension_mm * (1 + shrinkage_rate)
    
    # Tolerancja gniazda = 1/3 tolerancji części
    cavity_tolerance = tolerance_mm / 3
    
    if is_hole:
        # Dla otworów - część kurczy się NA rdzeń
        # więc rdzeń musi być większy
        cavity_min = cavity_nominal
        cavity_max = cavity_nominal + cavity_tolerance
    else:
        # Dla wymiarów zewnętrznych - część kurczy się OD gniazda
        cavity_min = cavity_nominal - cavity_tolerance / 2
        cavity_max = cavity_nominal + cavity_tolerance / 2
    
    return (
        round(cavity_nominal, 4),
        round(cavity_min, 4),
        round(cavity_max, 4)
    )


# =============================================================================
# PRZYKŁADY UŻYCIA
# =============================================================================

if __name__ == "__main__":
    logger.info("=" * 60)
    logger.info("PRZYKŁADY OBLICZEŃ GNIAZDA FORMY")
    logger.info("=" * 60)
    
    # Przykład 1: Ugięcie płyty
    logger.info("\n1. UGIĘCIE PŁYTY GNIAZDA")
    result = calculate_cavity_plate_deflection(
        plate_width_mm=400,
        pressure_area_width_mm=150,
        spacer_distance_mm=250,
        pressure_area_length_mm=120,
        plate_thickness_mm=50,
        cavity_pressure_kgf_cm2=400,
        steel_grade=MoldSteelGrade.P20
    )
    logger.info(f"   Maksymalne ugięcie: {result.max_deflection_mm} mm")
    logger.info(f"   Akceptowalne: {result.is_acceptable}")
    logger.info(f"   Współczynnik bezpieczeństwa: {result.safety_factor}")
    
    # Przykład 2: Grubość ścianki gniazda
    logger.info("\n2. MINIMALNA GRUBOŚĆ ŚCIANKI GNIAZDA")
    result2 = calculate_cavity_wall_thickness(
        cavity_length_mm=60,      # Mniejsze gniazdo
        cavity_depth_mm=25,       # Płytsze
        cavity_height_mm=40,      
        cavity_pressure_kgf_cm2=350,  # Typowe dla ABS
        max_strain_mm=0.02        # Typowe dopuszczalne odkształcenie
    )
    logger.info(f"   Gniazdo: 60×40×25mm, ciśnienie 350 kgf/cm²")
    logger.info(f"   Minimalna grubość (z marginesem 20%): {result2.min_wall_thickness_mm} mm")
    
    # Przykład 3: Liczba gniazd
    logger.info("\n3. LICZBA GNIAZD W FORMIE")
    result3 = calculate_number_of_cavities(
        machine_clamp_force_ton=200,
        machine_shot_size_cm3=500,
        machine_platen_width_mm=700,
        machine_platen_height_mm=600,
        part_projected_area_cm2=25,
        part_volume_cm3=15,
        part_width_mm=50,
        part_length_mm=80,
        cavity_pressure_kgf_cm2=400,
        annual_volume=500000,
        target_cycle_time_s=25
    )
    logger.info(f"   Rekomendowana liczba gniazd: {result3.recommended_cavities}")
    logger.info(f"   Max. z siły zwarcia: {result3.max_by_clamp_force}")
    logger.info(f"   Max. z shot size: {result3.max_by_shot_size}")
    logger.info(f"   Max. z płyty: {result3.max_by_platen_size}")
    logger.info(f"   Optimum ekonomiczne: {result3.economical_optimum}")
    logger.info(f"   Standardowe opcje: {result3.standard_options}")
    
    # Przykład 4: Wymiar roboczy gniazda
    logger.info("\n4. WYMIAR ROBOCZY GNIAZDA")
    nom, min_d, max_d = calculate_cavity_working_dimension(
        nominal_dimension_mm=100.0,
        shrinkage_rate=0.006,  # 0.6% dla ABS
        tolerance_mm=0.1,
        is_hole=False
    )
    logger.info(f"   Wymiar nominalny części: 100.0 mm")
    logger.info(f"   Skurcz: 0.6%")
    logger.info(f"   Wymiar gniazda: {nom} mm ({min_d} - {max_d})")
