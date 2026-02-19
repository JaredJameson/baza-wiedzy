"""
INJECTION MOLD DESIGN - CLAMPING FORCE CALCULATIONS
====================================================

Moduł zawiera wzory do obliczeń siły zwarcia formy:
- Podstawowa siła zwarcia
- Siła z uwzględnieniem ciśnienia w gnieździe
- Wpływ materiału na wymagane ciśnienie
- Dobór wtryskarki

Źródła:
- KEYENCE Machining Formula Collection
- Injection Mold Design Formula & Calculations (Madan Mohan, 2022)
- RJG Inc. - Clamp Force Guidelines
- TEAM MFG - Injection Molding Formulas
"""

import math
from dataclasses import dataclass
from enum import Enum
from typing import Optional, Dict, Tuple
import logging

logger = logging.getLogger(__name__)


# =============================================================================
# STAŁE MATERIAŁOWE - CIŚNIENIA WYPEŁNIANIA
# =============================================================================

class PlasticMaterial(Enum):
    """Typy tworzyw sztucznych"""
    PP = "Polypropylene"
    PE_LD = "LDPE"
    PE_HD = "HDPE"
    PS = "Polystyrene"
    HIPS = "High Impact PS"
    ABS = "ABS"
    SAN = "SAN"
    ASA = "ASA"
    PA6 = "Nylon 6"
    PA66 = "Nylon 66"
    PA6_GF30 = "PA6-GF30"
    PA66_GF30 = "PA66-GF30"
    PC = "Polycarbonate"
    PC_ABS = "PC/ABS"
    POM = "Acetal/POM"
    PMMA = "Acrylic/PMMA"
    PBT = "PBT"
    PBT_GF30 = "PBT-GF30"
    PET = "PET"
    PPO = "PPO/PPE"
    PPS = "PPS"
    PPS_GF40 = "PPS-GF40"
    PEEK = "PEEK"
    PEI = "PEI/Ultem"
    TPE = "TPE"
    TPU = "TPU"
    PVC_RIGID = "PVC Rigid"
    PVC_FLEX = "PVC Flexible"


# Współczynniki ciśnienia wypełniania [kg/cm²]
# Materiały o dobrej płynności: niższe wartości
# Materiały o słabej płynności: wyższe wartości
FILLING_PRESSURE_FACTORS = {
    # Dobra płynność (150-250 kg/cm²)
    PlasticMaterial.PP: {"min": 150, "typical": 200, "max": 300},
    PlasticMaterial.PE_LD: {"min": 120, "typical": 180, "max": 250},
    PlasticMaterial.PE_HD: {"min": 150, "typical": 200, "max": 300},
    PlasticMaterial.PS: {"min": 180, "typical": 250, "max": 350},
    PlasticMaterial.TPE: {"min": 120, "typical": 180, "max": 280},
    PlasticMaterial.TPU: {"min": 150, "typical": 220, "max": 320},
    PlasticMaterial.PVC_FLEX: {"min": 150, "typical": 200, "max": 300},
    
    # Średnia płynność (250-400 kg/cm²)
    PlasticMaterial.HIPS: {"min": 200, "typical": 280, "max": 380},
    PlasticMaterial.ABS: {"min": 250, "typical": 350, "max": 450},
    PlasticMaterial.SAN: {"min": 280, "typical": 380, "max": 480},
    PlasticMaterial.ASA: {"min": 250, "typical": 350, "max": 450},
    PlasticMaterial.PA6: {"min": 280, "typical": 380, "max": 500},
    PlasticMaterial.PA66: {"min": 300, "typical": 400, "max": 550},
    PlasticMaterial.POM: {"min": 300, "typical": 400, "max": 550},
    PlasticMaterial.PMMA: {"min": 280, "typical": 380, "max": 500},
    PlasticMaterial.PBT: {"min": 280, "typical": 380, "max": 500},
    PlasticMaterial.PVC_RIGID: {"min": 300, "typical": 400, "max": 550},
    
    # Słaba płynność / wypełnione (400-600 kg/cm²)
    PlasticMaterial.PA6_GF30: {"min": 400, "typical": 500, "max": 650},
    PlasticMaterial.PA66_GF30: {"min": 450, "typical": 550, "max": 700},
    PlasticMaterial.PC: {"min": 400, "typical": 500, "max": 650},
    PlasticMaterial.PC_ABS: {"min": 350, "typical": 450, "max": 600},
    PlasticMaterial.PBT_GF30: {"min": 400, "typical": 500, "max": 650},
    PlasticMaterial.PET: {"min": 350, "typical": 450, "max": 600},
    PlasticMaterial.PPO: {"min": 400, "typical": 500, "max": 650},
    PlasticMaterial.PPS: {"min": 450, "typical": 550, "max": 700},
    PlasticMaterial.PPS_GF40: {"min": 500, "typical": 600, "max": 750},
    
    # Wysoka wydajność (500-800 kg/cm²)
    PlasticMaterial.PEEK: {"min": 550, "typical": 700, "max": 900},
    PlasticMaterial.PEI: {"min": 500, "typical": 650, "max": 850},
}

# Typowe ciśnienia (uproszczone) [ton/in²]
CLAMP_FORCE_PER_INCH2 = {
    PlasticMaterial.PP: 2.0,
    PlasticMaterial.PE_LD: 1.8,
    PlasticMaterial.PE_HD: 2.0,
    PlasticMaterial.PS: 2.5,
    PlasticMaterial.ABS: 3.0,
    PlasticMaterial.PA6: 3.5,
    PlasticMaterial.PA66: 4.0,
    PlasticMaterial.PA6_GF30: 4.5,
    PlasticMaterial.PA66_GF30: 5.0,
    PlasticMaterial.PC: 4.5,
    PlasticMaterial.PC_ABS: 4.0,
    PlasticMaterial.POM: 4.0,
    PlasticMaterial.PMMA: 3.5,
    PlasticMaterial.PBT: 3.5,
    PlasticMaterial.PBT_GF30: 4.5,
    PlasticMaterial.PPS: 5.0,
    PlasticMaterial.PEEK: 6.0,
    PlasticMaterial.PEI: 5.5,
}


# =============================================================================
# 07-IMD: CLAMPING FORCE CALCULATION
# =============================================================================

@dataclass
class ClampingForceResult:
    """Wynik obliczeń siły zwarcia"""
    required_force_ton: float
    required_force_kn: float
    projected_area_cm2: float
    filling_pressure_kg_cm2: float
    safety_margin_percent: float
    recommended_machine_ton: int
    notes: list[str]


def calculate_clamping_force(
    projected_area_cm2: float,
    material: PlasticMaterial = None,
    filling_pressure_kg_cm2: float = None,
    runner_area_cm2: float = 0,
    safety_factor: float = 1.1,
    use_max_pressure: bool = False
) -> ClampingForceResult:
    """
    Oblicza wymaganą siłę zwarcia formy wtryskowej.
    
    WZÓR PODSTAWOWY:
    F = (Am × Pv) / 1000
    
    Gdzie:
    - F: siła zwarcia [ton]
    - Am: powierzchnia rzutu gniazd + kanałów [cm²]
    - Pv: ciśnienie wypełniania [kg/cm²]
    
    UWAGI:
    - Ciśnienie w gnieździe: typowo 300-500 kg/cm²
    - Dla materiałów z dobrą płynnością: 150-300 kg/cm²
    - Dla materiałów ze słabą płynnością: 400-600 kg/cm²
    
    Args:
        projected_area_cm2: Powierzchnia rzutu części [cm²]
        material: Typ materiału (do określenia ciśnienia)
        filling_pressure_kg_cm2: Ciśnienie wypełniania [kg/cm²] (nadpisuje materiał)
        runner_area_cm2: Powierzchnia rzutu kanałów [cm²]
        safety_factor: Współczynnik bezpieczeństwa (1.0-1.3)
        use_max_pressure: Użyj maksymalnego ciśnienia dla materiału
        
    Returns:
        ClampingForceResult z wymaganą siłą zwarcia
    """
    notes = []
    
    # Określ ciśnienie wypełniania
    if filling_pressure_kg_cm2 is not None:
        pressure = filling_pressure_kg_cm2
    elif material is not None:
        pressure_data = FILLING_PRESSURE_FACTORS.get(material)
        if pressure_data:
            if use_max_pressure:
                pressure = pressure_data["max"]
            else:
                pressure = pressure_data["typical"]
        else:
            pressure = 400  # domyślne
            notes.append(f"Brak danych dla {material.value}, użyto domyślne 400 kg/cm²")
    else:
        pressure = 400  # domyślne
        notes.append("Nie podano materiału ani ciśnienia, użyto domyślne 400 kg/cm²")
    
    # Całkowita powierzchnia rzutu
    total_area = projected_area_cm2 + runner_area_cm2
    
    # Oblicz siłę zwarcia
    # F = (Am × Pv) / 1000
    force_ton = (total_area * pressure) / 1000
    
    # Z marginesem bezpieczeństwa
    force_with_safety = force_ton * safety_factor
    
    # Konwersja na kN
    force_kn = force_with_safety * 9.81
    
    # Dobierz standardową wtryskarkę
    standard_machines = [50, 80, 100, 120, 150, 180, 200, 250, 300, 350, 
                        400, 450, 500, 550, 600, 650, 700, 800, 900, 1000,
                        1100, 1300, 1500, 1800, 2000, 2500, 3000, 3500, 4000]
    
    recommended = next((m for m in standard_machines if m >= force_with_safety), 4000)
    
    # Notatki
    if force_with_safety > 1000:
        notes.append("Wymagana duża wtryskarka (>1000T)")
    
    if runner_area_cm2 == 0:
        notes.append("Nie uwzględniono kanałów - dodaj ~10-20% dla cold runner")
    
    return ClampingForceResult(
        required_force_ton=round(force_with_safety, 1),
        required_force_kn=round(force_kn, 0),
        projected_area_cm2=total_area,
        filling_pressure_kg_cm2=pressure,
        safety_margin_percent=(safety_factor - 1) * 100,
        recommended_machine_ton=recommended,
        notes=notes
    )


def calculate_clamping_force_from_cavity_pressure(
    projected_area_cm2: float,
    post_gate_pressure_psi: float,
    end_of_cavity_pressure_psi: float,
    runner_area_cm2: float = 0,
    safety_factor: float = 1.1
) -> ClampingForceResult:
    """
    Oblicza siłę zwarcia na podstawie rzeczywistych ciśnień w gnieździe.
    
    METODA RJG:
    Średnie ciśnienie = (P_post_gate + P_end_of_cavity) / 2
    F [ton/in²] = P_avg [psi] / 2000
    
    Ta metoda daje dokładniejsze wyniki gdy dostępne są dane
    z czujników ciśnienia w formie.
    
    Args:
        projected_area_cm2: Powierzchnia rzutu [cm²]
        post_gate_pressure_psi: Ciśnienie za przewężką [psi]
        end_of_cavity_pressure_psi: Ciśnienie na końcu gniazda [psi]
        runner_area_cm2: Powierzchnia kanałów [cm²]
        safety_factor: Współczynnik bezpieczeństwa
        
    Returns:
        ClampingForceResult
    """
    notes = []
    
    # Średnie ciśnienie w gnieździe
    avg_pressure_psi = (post_gate_pressure_psi + end_of_cavity_pressure_psi) / 2
    
    # Konwersja na ton/in²
    clamp_per_in2 = avg_pressure_psi / 2000
    
    # Konwersja cm² na in²
    total_area_cm2 = projected_area_cm2 + runner_area_cm2
    total_area_in2 = total_area_cm2 / 6.4516
    
    # Siła zwarcia
    force_ton = clamp_per_in2 * total_area_in2 * safety_factor
    
    # Konwersja ciśnienia na kg/cm²
    pressure_kg_cm2 = avg_pressure_psi * 0.0703
    
    # Standardowa maszyna
    standard_machines = [50, 80, 100, 120, 150, 180, 200, 250, 300, 350, 
                        400, 450, 500, 550, 600, 650, 700, 800, 900, 1000]
    recommended = next((m for m in standard_machines if m >= force_ton), 1000)
    
    notes.append(f"Średnie ciśnienie w gnieździe: {avg_pressure_psi:.0f} psi")
    notes.append(f"Siła zwarcia na in²: {clamp_per_in2:.2f} ton/in²")
    
    return ClampingForceResult(
        required_force_ton=round(force_ton, 1),
        required_force_kn=round(force_ton * 9.81, 0),
        projected_area_cm2=total_area_cm2,
        filling_pressure_kg_cm2=round(pressure_kg_cm2, 0),
        safety_margin_percent=(safety_factor - 1) * 100,
        recommended_machine_ton=recommended,
        notes=notes
    )


# =============================================================================
# 165-IMD: MACHINE CLAMPING FORCE SPECIFICATIONS
# =============================================================================

@dataclass
class MachineClampingSpec:
    """Specyfikacja siły zwarcia wtryskarki"""
    nominal_force_ton: int
    nominal_force_kn: float
    max_mold_width_mm: int
    max_mold_height_mm: int
    min_mold_thickness_mm: int
    max_mold_thickness_mm: int
    max_daylight_mm: int
    ejector_stroke_mm: int
    ejector_force_kn: float


# Typowe specyfikacje wtryskarek
MACHINE_SPECIFICATIONS = {
    80: MachineClampingSpec(80, 785, 420, 420, 150, 360, 650, 100, 30),
    120: MachineClampingSpec(120, 1177, 470, 470, 170, 410, 750, 110, 40),
    150: MachineClampingSpec(150, 1471, 520, 520, 180, 450, 850, 120, 50),
    200: MachineClampingSpec(200, 1962, 560, 560, 200, 500, 950, 130, 60),
    250: MachineClampingSpec(250, 2452, 610, 610, 220, 550, 1050, 140, 70),
    300: MachineClampingSpec(300, 2943, 660, 660, 250, 600, 1150, 150, 85),
    350: MachineClampingSpec(350, 3433, 710, 710, 270, 650, 1250, 160, 100),
    400: MachineClampingSpec(400, 3924, 760, 760, 300, 700, 1350, 170, 115),
    500: MachineClampingSpec(500, 4905, 860, 810, 350, 800, 1500, 190, 140),
    650: MachineClampingSpec(650, 6376, 960, 910, 400, 900, 1700, 210, 180),
    800: MachineClampingSpec(800, 7848, 1060, 1010, 450, 1000, 1900, 230, 220),
    1000: MachineClampingSpec(1000, 9810, 1160, 1110, 500, 1100, 2100, 260, 280),
    1300: MachineClampingSpec(1300, 12753, 1310, 1260, 550, 1250, 2400, 300, 350),
    1600: MachineClampingSpec(1600, 15696, 1460, 1410, 600, 1400, 2700, 340, 420),
    2000: MachineClampingSpec(2000, 19620, 1660, 1560, 700, 1600, 3100, 400, 520),
}


def get_machine_specification(tonnage: int) -> Optional[MachineClampingSpec]:
    """
    Pobiera specyfikację wtryskarki dla danego tonażu.
    
    Args:
        tonnage: Siła zwarcia [ton]
        
    Returns:
        MachineClampingSpec lub None jeśli brak danych
    """
    return MACHINE_SPECIFICATIONS.get(tonnage)


def select_machine_for_mold(
    required_force_ton: float,
    mold_width_mm: float,
    mold_height_mm: float,
    mold_thickness_mm: float,
    ejector_stroke_mm: float = 50
) -> Tuple[int, MachineClampingSpec, list[str]]:
    """
    Dobiera wtryskarkę dla danej formy.
    
    Sprawdza:
    - Siłę zwarcia
    - Wymiary płyty
    - Grubość formy
    - Skok wypychacza
    
    Args:
        required_force_ton: Wymagana siła zwarcia [ton]
        mold_width_mm: Szerokość formy [mm]
        mold_height_mm: Wysokość formy [mm]
        mold_thickness_mm: Grubość formy [mm]
        ejector_stroke_mm: Wymagany skok wypychacza [mm]
        
    Returns:
        Tuple[tonnage, spec, notes]
    """
    notes = []
    
    for tonnage, spec in sorted(MACHINE_SPECIFICATIONS.items()):
        issues = []
        
        # Sprawdź siłę
        if tonnage < required_force_ton:
            issues.append("siła zwarcia")
            continue
        
        # Sprawdź wymiary płyty
        if mold_width_mm > spec.max_mold_width_mm:
            issues.append("szerokość formy")
        if mold_height_mm > spec.max_mold_height_mm:
            issues.append("wysokość formy")
        
        # Sprawdź grubość
        if mold_thickness_mm < spec.min_mold_thickness_mm:
            issues.append("min. grubość formy")
        if mold_thickness_mm > spec.max_mold_thickness_mm:
            issues.append("max. grubość formy")
        
        # Sprawdź skok wypychacza
        if ejector_stroke_mm > spec.ejector_stroke_mm:
            issues.append("skok wypychacza")
        
        if not issues:
            notes.append(f"Dobrano wtryskarkę {tonnage}T")
            
            # Sprawdź margines
            force_utilization = (required_force_ton / tonnage) * 100
            if force_utilization > 90:
                notes.append(f"Wykorzystanie siły: {force_utilization:.0f}% - rozważ większą maszynę")
            elif force_utilization < 50:
                notes.append(f"Wykorzystanie siły: {force_utilization:.0f}% - maszyna przewymiarowana")
            
            return tonnage, spec, notes
        else:
            notes.append(f"{tonnage}T: nie spełnia - {', '.join(issues)}")
    
    notes.append("Brak odpowiedniej wtryskarki w bazie")
    return None, None, notes


# =============================================================================
# 180-IMD: APPROXIMATE CLAMPING FORCE BY MATERIAL WEIGHT
# =============================================================================

def estimate_clamping_force_by_weight(
    part_weight_g: float,
    material: PlasticMaterial,
    num_cavities: int = 1,
    wall_thickness_mm: float = 2.5
) -> ClampingForceResult:
    """
    Szacuje siłę zwarcia na podstawie wagi części.
    
    METODA EMPIRYCZNA:
    - Dla standardowej grubości ścianki (1.5mm):
      F [ton] = weight [oz] × material_factor × cavities
    - Korekta dla grubości: ±20% dla każdego 0.5mm
    
    Ta metoda jest mniej dokładna niż metoda powierzchni rzutu,
    ale użyteczna do szybkich szacunków.
    
    Args:
        part_weight_g: Waga części [g]
        material: Typ materiału
        num_cavities: Liczba gniazd
        wall_thickness_mm: Grubość ścianki [mm]
        
    Returns:
        ClampingForceResult (przybliżony)
    """
    notes = []
    notes.append("UWAGA: To jest metoda przybliżona!")
    notes.append("Dla dokładnych obliczeń użyj powierzchni rzutu")
    
    # Konwersja g → oz
    weight_oz = part_weight_g * 0.03527
    
    # Współczynnik materiału (empiryczny)
    # ton na uncję dla standardowej grubości 1.5mm
    material_factors = {
        PlasticMaterial.PP: 0.7,
        PlasticMaterial.PE_LD: 0.6,
        PlasticMaterial.PE_HD: 0.7,
        PlasticMaterial.PS: 0.8,
        PlasticMaterial.ABS: 1.0,
        PlasticMaterial.PA6: 1.1,
        PlasticMaterial.PA66: 1.2,
        PlasticMaterial.PA6_GF30: 1.4,
        PlasticMaterial.PA66_GF30: 1.5,
        PlasticMaterial.PC: 1.3,
        PlasticMaterial.PC_ABS: 1.2,
        PlasticMaterial.POM: 1.2,
    }
    
    factor = material_factors.get(material, 1.0)
    
    # Korekta za grubość ścianki
    # Referencyjna: 1.5mm
    thickness_correction = 1.0 + (wall_thickness_mm - 1.5) * 0.4 / 1.5
    thickness_correction = max(0.6, min(thickness_correction, 1.6))
    
    # Szacunkowa siła
    base_force = weight_oz * factor * num_cavities * thickness_correction
    
    # Dodaj 30% na runner i bezpieczeństwo
    force_with_margin = base_force * 1.3
    
    # Standardowa maszyna
    standard_machines = [50, 80, 100, 120, 150, 180, 200, 250, 300, 350, 400]
    recommended = next((m for m in standard_machines if m >= force_with_margin), 400)
    
    return ClampingForceResult(
        required_force_ton=round(force_with_margin, 1),
        required_force_kn=round(force_with_margin * 9.81, 0),
        projected_area_cm2=0,  # Nieznane w tej metodzie
        filling_pressure_kg_cm2=0,
        safety_margin_percent=30,
        recommended_machine_ton=recommended,
        notes=notes
    )


# =============================================================================
# 182-IMD: CLAMPING UNIT SPECIFICATIONS
# =============================================================================

@dataclass
class ClampingUnitForces:
    """Siły w jednostce zamykającej"""
    closing_force_kn: float      # Siła zamykania
    opening_force_kn: float      # Siła otwierania
    max_daylight_force_kn: float # Siła przy max. świetle
    breakaway_force_kn: float    # Siła oderwania


def calculate_clamping_unit_forces(
    machine_tonnage: int,
    cylinder_diameter_mm: float,
    system_pressure_bar: float = 140,
    mechanical_advantage: float = 25  # Dla układu kolanowego: 20-50
) -> ClampingUnitForces:
    """
    Oblicza siły w jednostce zamykającej.
    
    WZORY:
    - Siła zamykania = A_cylinder × P_system × mechanical_advantage / 1000
    - Siła otwierania ≈ 10-15% siły zamykania
    
    Args:
        machine_tonnage: Nominalna siła zwarcia [ton]
        cylinder_diameter_mm: Średnica cylindra [mm]
        system_pressure_bar: Ciśnienie systemowe [bar]
        mechanical_advantage: Przełożenie mechaniczne (kolanowe)
        
    Returns:
        ClampingUnitForces
    """
    # Powierzchnia cylindra [cm²]
    cylinder_area_cm2 = math.pi * (cylinder_diameter_mm / 20) ** 2
    
    # Ciśnienie [kg/cm²]
    pressure_kg_cm2 = system_pressure_bar * 1.02
    
    # Siła zamykania z przełożeniem mechanicznym
    closing_force_kn = (cylinder_area_cm2 * pressure_kg_cm2 * mechanical_advantage) / 100
    
    # Siła otwierania (typowo 10-15% siły zamykania)
    opening_force_kn = closing_force_kn * 0.12
    
    # Siła przy max świetle (bez przełożenia)
    max_daylight_force_kn = (cylinder_area_cm2 * pressure_kg_cm2) / 100
    
    # Siła oderwania (breakaway)
    breakaway_force_kn = machine_tonnage * 9.81 * 0.05  # ~5% siły zwarcia
    
    return ClampingUnitForces(
        closing_force_kn=round(closing_force_kn, 1),
        opening_force_kn=round(opening_force_kn, 1),
        max_daylight_force_kn=round(max_daylight_force_kn, 1),
        breakaway_force_kn=round(breakaway_force_kn, 1)
    )


# =============================================================================
# PRZYKŁADY UŻYCIA
# =============================================================================

if __name__ == "__main__":
    logger.info("=" * 60)
    logger.info("PRZYKŁADY OBLICZEŃ SIŁY ZWARCIA")
    logger.info("=" * 60)
    
    # Przykład 1: Podstawowe obliczenie
    logger.info("\n1. PODSTAWOWE OBLICZENIE SIŁY ZWARCIA")
    result = calculate_clamping_force(
        projected_area_cm2=85,  # Np. obudowa
        material=PlasticMaterial.ABS,
        runner_area_cm2=12,
        safety_factor=1.1
    )
    logger.info(f"   Powierzchnia rzutu: {result.projected_area_cm2} cm²")
    logger.info(f"   Ciśnienie wypełniania: {result.filling_pressure_kg_cm2} kg/cm²")
    logger.info(f"   Wymagana siła: {result.required_force_ton} ton ({result.required_force_kn} kN)")
    logger.info(f"   Rekomendowana maszyna: {result.recommended_machine_ton}T")
    
    # Przykład 2: Z rzeczywistym ciśnieniem w gnieździe
    logger.info("\n2. Z CIŚNIENIEM W GNIEŹDZIE (metoda RJG)")
    result2 = calculate_clamping_force_from_cavity_pressure(
        projected_area_cm2=85,
        post_gate_pressure_psi=9000,
        end_of_cavity_pressure_psi=3000,
        runner_area_cm2=12
    )
    logger.info(f"   Wymagana siła: {result2.required_force_ton} ton")
    for note in result2.notes:
        logger.info(f"   - {note}")
    
    # Przykład 3: Różne materiały
    logger.info("\n3. PORÓWNANIE MATERIAŁÓW (ta sama część 85 cm²)")
    materials = [
        PlasticMaterial.PP,
        PlasticMaterial.ABS,
        PlasticMaterial.PA66_GF30,
        PlasticMaterial.PC,
        PlasticMaterial.PEEK
    ]
    
    for mat in materials:
        res = calculate_clamping_force(
            projected_area_cm2=85,
            material=mat,
            safety_factor=1.1
        )
        logger.info(f"   {mat.value:20s}: {res.required_force_ton:6.1f} ton (p={res.filling_pressure_kg_cm2} kg/cm²)")
    
    # Przykład 4: Dobór wtryskarki
    logger.info("\n4. DOBÓR WTRYSKARKI DLA FORMY")
    tonnage, spec, notes = select_machine_for_mold(
        required_force_ton=180,
        mold_width_mm=450,
        mold_height_mm=400,
        mold_thickness_mm=380,
        ejector_stroke_mm=80
    )
    if spec:
        logger.info(f"   Dobrano: {tonnage}T")
        logger.info(f"   Max płyta: {spec.max_mold_width_mm}×{spec.max_mold_height_mm} mm")
        logger.info(f"   Zakres grubości: {spec.min_mold_thickness_mm}-{spec.max_mold_thickness_mm} mm")
    for note in notes:
        logger.info(f"   - {note}")
