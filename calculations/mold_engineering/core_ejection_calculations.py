"""
INJECTION MOLD DESIGN - CORE PIN & EJECTION CALCULATIONS
=========================================================

Moduł zawiera wzory do obliczeń:
- Ugięcie sworzni rdzeniowych
- Siła wypychania
- Kąt pochylenia (draft angle)
- Wymiary robocze rdzenia

Źródła:
- MISUMI Technical Tutorial #011
- Injection Mold Design Formula & Calculations (Madan Mohan, 2022)
- David O. Kazmer - Injection Mold Design Engineering
- ACO Mold - Ejection Force Formula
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

class CorePinMaterial(Enum):
    """Materiały sworzni rdzeniowych"""
    STEEL_H13 = "H13 (1.2344)"
    STEEL_M2 = "M2 HSS"
    STEEL_A2 = "A2"
    STEEL_S7 = "S7"
    BRASS = "Brass"
    BERYLLIUM_COPPER = "BeCu"


# Moduł Younga [kgf/cm²] i [GPa]
CORE_PIN_MODULUS = {
    CorePinMaterial.STEEL_H13: {"kgf_cm2": 2.15e6, "gpa": 210},
    CorePinMaterial.STEEL_M2: {"kgf_cm2": 2.2e6, "gpa": 215},
    CorePinMaterial.STEEL_A2: {"kgf_cm2": 2.1e6, "gpa": 205},
    CorePinMaterial.STEEL_S7: {"kgf_cm2": 2.07e6, "gpa": 200},
    CorePinMaterial.BRASS: {"kgf_cm2": 1.0e6, "gpa": 100},
    CorePinMaterial.BERYLLIUM_COPPER: {"kgf_cm2": 1.3e6, "gpa": 130},
}


# Współczynniki tarcia tworzywo-stal
FRICTION_COEFFICIENTS = {
    "PP": 0.35,
    "PE": 0.30,
    "PS": 0.40,
    "ABS": 0.45,
    "PA": 0.25,      # Nylon ma niskie tarcie
    "PA-GF": 0.35,
    "PC": 0.50,
    "POM": 0.20,     # POM ma bardzo niskie tarcie
    "PMMA": 0.45,
    "PBT": 0.40,
    "PET": 0.40,
    "PPO": 0.45,
    "PPS": 0.40,
    "PEEK": 0.35,
    "TPE": 0.60,
    "TPU": 0.55,
    "default": 0.40
}


# Współczynniki rozszerzalności termicznej [1/°C]
THERMAL_EXPANSION = {
    "PP": 1.0e-4,
    "PE": 1.2e-4,
    "PS": 7.0e-5,
    "ABS": 8.8e-5,
    "PA": 8.0e-5,
    "PC": 6.8e-5,
    "POM": 1.0e-4,
    "PMMA": 7.0e-5,
    "PBT": 6.0e-5,
    "PET": 6.5e-5,
    "default": 8.0e-5
}


# =============================================================================
# 29-IMD: CORE PIN BENDING / DEFLECTION
# =============================================================================

@dataclass
class CorePinDeflectionResult:
    """Wynik obliczeń ugięcia sworznia"""
    max_deflection_mm: float
    is_acceptable: bool
    allowable_deflection_mm: float
    stress_mpa: float
    safety_factor: float
    recommended_diameter_mm: Optional[float]
    slenderness_ratio: float
    notes: list[str]


def calculate_core_pin_deflection_concentrated(
    pin_length_mm: float,
    pin_diameter_mm: float,
    concentrated_load_kgf: float,
    material: CorePinMaterial = CorePinMaterial.STEEL_H13,
    max_allowable_mm: float = 0.05
) -> CorePinDeflectionResult:
    """
    Oblicza ugięcie sworznia rdzeniowego pod obciążeniem skupionym na końcu.
    
    WZÓR (MISUMI #011 - Cantilever beam):
    δmax = (W × L³) / (3 × E × I)
    
    Gdzie:
    - δmax: maksymalne ugięcie [cm]
    - W: obciążenie skupione [kgf]
    - L: długość sworznia [cm]
    - E: moduł Younga [kgf/cm²]
    - I: moment bezwładności [cm⁴]
    
    Dla przekroju kołowego:
    I = (π × d⁴) / 64
    
    ZALECENIA:
    - L/d < 10 dla standardowych aplikacji
    - L/d < 5 dla wysokich ciśnień
    - Ugięcie < 0.05mm dla precyzyjnych części
    
    Args:
        pin_length_mm: Długość sworznia [mm]
        pin_diameter_mm: Średnica sworznia [mm]
        concentrated_load_kgf: Obciążenie skupione [kgf]
        material: Materiał sworznia
        max_allowable_mm: Maksymalne dopuszczalne ugięcie [mm]
        
    Returns:
        CorePinDeflectionResult
    """
    notes = []
    
    # Konwersja mm → cm
    L = pin_length_mm / 10
    d = pin_diameter_mm / 10
    W = concentrated_load_kgf
    
    E = CORE_PIN_MODULUS[material]["kgf_cm2"]
    
    # Moment bezwładności dla przekroju kołowego
    # I = π × d⁴ / 64
    I = math.pi * (d ** 4) / 64
    
    # Ugięcie
    # δmax = W × L³ / (3 × E × I)
    deflection_cm = (W * (L ** 3)) / (3 * E * I)
    deflection_mm = deflection_cm * 10
    
    # Stosunek smukłości
    slenderness = pin_length_mm / pin_diameter_mm
    
    # Naprężenie gnące
    # σ = M × c / I = W × L × (d/2) / I
    moment = W * L  # [kgf·cm]
    stress_kgf_cm2 = moment * (d / 2) / I
    stress_mpa = stress_kgf_cm2 * 0.0981
    
    # Granica plastyczności dla stali narzędziowej ~1200-1500 MPa
    yield_strength_mpa = 1200
    safety_factor = yield_strength_mpa / stress_mpa if stress_mpa > 0 else float('inf')
    
    # Ocena
    is_acceptable = deflection_mm <= max_allowable_mm
    
    # Notatki
    if slenderness > 10:
        notes.append(f"L/d = {slenderness:.1f} > 10 - sworzeń bardzo smukły!")
        notes.append("Rozważ większą średnicę lub podparcie")
    elif slenderness > 5:
        notes.append(f"L/d = {slenderness:.1f} > 5 - zalecana ostrożność")
    
    if not is_acceptable:
        notes.append(f"Ugięcie {deflection_mm:.4f}mm > {max_allowable_mm}mm")
        # Oblicz wymaganą średnicę
        # d⁴ = 64 × W × L³ / (3 × E × π × δmax)
        required_I = (W * (L ** 3)) / (3 * E * (max_allowable_mm / 10))
        required_d_cm = (required_I * 64 / math.pi) ** 0.25
        recommended_diameter = required_d_cm * 10
        notes.append(f"Zwiększ średnicę do min. {recommended_diameter:.1f}mm")
    else:
        recommended_diameter = None
    
    if safety_factor < 2:
        notes.append(f"Niski współczynnik bezpieczeństwa: {safety_factor:.2f}")
    
    return CorePinDeflectionResult(
        max_deflection_mm=round(deflection_mm, 5),
        is_acceptable=is_acceptable,
        allowable_deflection_mm=max_allowable_mm,
        stress_mpa=round(stress_mpa, 1),
        safety_factor=round(safety_factor, 2),
        recommended_diameter_mm=round(recommended_diameter, 1) if recommended_diameter else None,
        slenderness_ratio=round(slenderness, 1),
        notes=notes
    )


def calculate_core_pin_deflection_distributed(
    pin_length_mm: float,
    pin_diameter_mm: float,
    pressure_kgf_cm2: float,
    material: CorePinMaterial = CorePinMaterial.STEEL_H13,
    max_allowable_mm: float = 0.05
) -> CorePinDeflectionResult:
    """
    Oblicza ugięcie sworznia pod obciążeniem równomiernie rozłożonym.
    
    WZÓR (MISUMI #011):
    δmax = (w × L⁴) / (8 × E × I)
    
    Gdzie:
    - δmax: maksymalne ugięcie [cm]
    - w: obciążenie rozłożone [kgf/cm] = p × d
    - L: długość sworznia [cm]
    - E: moduł Younga [kgf/cm²]
    - I: moment bezwładności [cm⁴]
    
    Ta sytuacja występuje gdy tworzywo płynie wokół całej
    długości sworznia.
    
    Args:
        pin_length_mm: Długość sworznia [mm]
        pin_diameter_mm: Średnica sworznia [mm]
        pressure_kgf_cm2: Ciśnienie wtrysku [kgf/cm²]
        material: Materiał sworznia
        max_allowable_mm: Maksymalne dopuszczalne ugięcie [mm]
        
    Returns:
        CorePinDeflectionResult
    """
    notes = []
    
    # Konwersja mm → cm
    L = pin_length_mm / 10
    d = pin_diameter_mm / 10
    p = pressure_kgf_cm2
    
    E = CORE_PIN_MODULUS[material]["kgf_cm2"]
    
    # Moment bezwładności
    I = math.pi * (d ** 4) / 64
    
    # Obciążenie rozłożone [kgf/cm]
    # Ciśnienie działa na średnicę sworznia
    w = p * d
    
    # Ugięcie
    # δmax = w × L⁴ / (8 × E × I)
    deflection_cm = (w * (L ** 4)) / (8 * E * I)
    deflection_mm = deflection_cm * 10
    
    # Stosunek smukłości
    slenderness = pin_length_mm / pin_diameter_mm
    
    # Naprężenie gnące (max przy podstawie)
    # M_max = w × L² / 2
    M_max = w * (L ** 2) / 2
    stress_kgf_cm2 = M_max * (d / 2) / I
    stress_mpa = stress_kgf_cm2 * 0.0981
    
    yield_strength_mpa = 1200
    safety_factor = yield_strength_mpa / stress_mpa if stress_mpa > 0 else float('inf')
    
    is_acceptable = deflection_mm <= max_allowable_mm
    
    if slenderness > 10:
        notes.append(f"L/d = {slenderness:.1f} > 10 - sworzeń bardzo smukły!")
    
    if not is_acceptable:
        notes.append(f"Ugięcie {deflection_mm:.4f}mm > {max_allowable_mm}mm")
        # Oblicz wymaganą średnicę
        required_I = (w * (L ** 4)) / (8 * E * (max_allowable_mm / 10))
        required_d_cm = (required_I * 64 / math.pi) ** 0.25
        recommended_diameter = required_d_cm * 10
    else:
        recommended_diameter = None
    
    return CorePinDeflectionResult(
        max_deflection_mm=round(deflection_mm, 5),
        is_acceptable=is_acceptable,
        allowable_deflection_mm=max_allowable_mm,
        stress_mpa=round(stress_mpa, 1),
        safety_factor=round(safety_factor, 2),
        recommended_diameter_mm=round(recommended_diameter, 1) if recommended_diameter else None,
        slenderness_ratio=round(slenderness, 1),
        notes=notes
    )


# =============================================================================
# 44-IMD: EJECTION FORCE CALCULATION
# =============================================================================

@dataclass
class EjectionForceResult:
    """Wynik obliczeń siły wypychania"""
    ejection_force_kn: float
    ejection_force_kgf: float
    contact_area_cm2: float
    friction_coefficient: float
    shrinkage_stress_mpa: float
    is_within_machine_capacity: bool
    notes: list[str]


def calculate_ejection_force(
    contact_area_cm2: float,
    draft_angle_deg: float,
    material_type: str = "ABS",
    elastic_modulus_gpa: float = 2.3,
    thermal_expansion: float = 8.8e-5,
    solidification_temp_c: float = 100,
    ejection_temp_c: float = 60,
    friction_coefficient: float = None,
    machine_ejector_force_kn: float = None
) -> EjectionForceResult:
    """
    Oblicza siłę wypychania wypraski z formy.
    
    WZÓR (Kazmer):
    F_eject = µ × cos(α) × E × C_therm × ΔT × A_eff
    
    Gdzie:
    - F_eject: siła wypychania [kN]
    - µ: współczynnik tarcia tworzywo-stal
    - α: kąt pochylenia [°]
    - E: moduł sprężystości tworzywa [GPa]
    - C_therm: współczynnik rozszerzalności termicznej [1/°C]
    - ΔT: różnica temperatur (Tsolid - Tejection) [°C]
    - A_eff: efektywna powierzchnia kontaktu [cm²]
    
    PRAKTYCZNA ZASADA:
    ~2.5-3.0 kg/cm² powierzchni kontaktu
    
    Args:
        contact_area_cm2: Powierzchnia kontaktu z rdzeniem [cm²]
        draft_angle_deg: Kąt pochylenia [°]
        material_type: Typ tworzywa
        elastic_modulus_gpa: Moduł sprężystości [GPa]
        thermal_expansion: Współczynnik rozszerzalności [1/°C]
        solidification_temp_c: Temperatura krzepnięcia [°C]
        ejection_temp_c: Temperatura wypychania [°C]
        friction_coefficient: Współczynnik tarcia (opcjonalnie)
        machine_ejector_force_kn: Siła wypychacza maszyny [kN]
        
    Returns:
        EjectionForceResult
    """
    notes = []
    
    # Pobierz współczynnik tarcia
    if friction_coefficient is None:
        friction_coefficient = FRICTION_COEFFICIENTS.get(
            material_type, 
            FRICTION_COEFFICIENTS["default"]
        )
    
    # Pobierz rozszerzalność termiczną jeśli nie podano
    if thermal_expansion is None:
        thermal_expansion = THERMAL_EXPANSION.get(
            material_type,
            THERMAL_EXPANSION["default"]
        )
    
    # Konwersje
    draft_rad = math.radians(draft_angle_deg)
    E_mpa = elastic_modulus_gpa * 1000  # GPa → MPa
    delta_T = solidification_temp_c - ejection_temp_c
    A_m2 = contact_area_cm2 / 10000  # cm² → m²
    
    # Naprężenie skurczowe
    # σ_shrink = E × C_therm × ΔT
    shrinkage_stress_mpa = E_mpa * thermal_expansion * delta_T
    
    # Siła wypychania
    # F = µ × cos(α) × σ_shrink × A
    # Wynik w N, potem konwersja
    force_n = friction_coefficient * math.cos(draft_rad) * shrinkage_stress_mpa * 1e6 * A_m2
    force_kn = force_n / 1000
    force_kgf = force_n / 9.81
    
    # Sprawdź czy mieści się w możliwościach maszyny
    if machine_ejector_force_kn:
        # Uwzględnij opory układu wypychającego (20-50% więcej)
        required_with_margin = force_kn * 1.25
        is_within_capacity = required_with_margin <= machine_ejector_force_kn
        
        if not is_within_capacity:
            notes.append(f"Wymagana siła ({force_kn:.1f} kN × 1.25 = {required_with_margin:.1f} kN) "
                        f"> siła maszyny ({machine_ejector_force_kn} kN)")
    else:
        is_within_capacity = True
        notes.append("Nie sprawdzono z siłą maszyny")
    
    # Notatki
    notes.append(f"Praktyczna reguła: {contact_area_cm2 * 3 / 9.81:.1f} kN (przy 3 kg/cm²)")
    
    if draft_angle_deg < 0.5:
        notes.append("UWAGA: Kąt pochylenia < 0.5° - bardzo wysokie siły!")
    elif draft_angle_deg < 1.0:
        notes.append("Kąt pochylenia < 1° - rozważ zwiększenie")
    
    return EjectionForceResult(
        ejection_force_kn=round(force_kn, 2),
        ejection_force_kgf=round(force_kgf, 0),
        contact_area_cm2=contact_area_cm2,
        friction_coefficient=friction_coefficient,
        shrinkage_stress_mpa=round(shrinkage_stress_mpa, 2),
        is_within_machine_capacity=is_within_capacity,
        notes=notes
    )


def calculate_ejection_force_practical(
    contact_area_cm2: float,
    force_per_area_kgf_cm2: float = 3.0
) -> float:
    """
    Szybkie obliczenie siły wypychania metodą praktyczną.
    
    ZASADA:
    F = A × k
    
    Gdzie:
    - F: siła wypychania [kgf]
    - A: powierzchnia kontaktu [cm²]
    - k: współczynnik 2.5-3.5 kgf/cm² (typowo 3.0)
    
    Args:
        contact_area_cm2: Powierzchnia kontaktu [cm²]
        force_per_area_kgf_cm2: Siła na jednostkę powierzchni [kgf/cm²]
        
    Returns:
        Siła wypychania [kgf]
    """
    return contact_area_cm2 * force_per_area_kgf_cm2


# =============================================================================
# 43-IMD: DRAFT ANGLE
# =============================================================================

@dataclass
class DraftAngleResult:
    """Wynik obliczeń kąta pochylenia"""
    recommended_draft_deg: float
    min_draft_deg: float
    max_draft_deg: float
    taper_per_side_mm: float  # Na 25mm głębokości
    notes: list[str]


def calculate_draft_angle(
    depth_mm: float,
    surface_roughness_ra: float = 0.8,  # µm
    material_shrinkage_rate: float = 0.005,
    has_texture: bool = False,
    texture_depth_mm: float = 0.0,
    is_core_side: bool = False
) -> DraftAngleResult:
    """
    Oblicza zalecany kąt pochylenia.
    
    ZASADY:
    - Podstawa: 1° na 25mm głębokości (1° per inch)
    - Tekstura: +1° na każde 0.025mm głębokości tekstury
    - Rdzeń: +0.5° więcej niż gniazdo (skurcz na rdzeń)
    - Ra < 0.4µm (lustro): można zmniejszyć
    - Ra > 1.6µm: należy zwiększyć
    
    Args:
        depth_mm: Głębokość elementu [mm]
        surface_roughness_ra: Chropowatość [µm]
        material_shrinkage_rate: Skurcz materiału
        has_texture: Czy ma teksturę
        texture_depth_mm: Głębokość tekstury [mm]
        is_core_side: Czy strona rdzenia
        
    Returns:
        DraftAngleResult
    """
    notes = []
    
    # Bazowy kąt: 1° na 25mm
    base_draft = max(1.0, depth_mm / 25.0)
    
    # Korekta za chropowatość
    # Ra < 0.4 (lustro): -0.25°
    # Ra 0.4-0.8: 0
    # Ra 0.8-1.6: +0.25°
    # Ra > 1.6: +0.5°
    if surface_roughness_ra < 0.4:
        roughness_adj = -0.25
        notes.append("Lustrzana powierzchnia - mniejszy kąt możliwy")
    elif surface_roughness_ra <= 0.8:
        roughness_adj = 0
    elif surface_roughness_ra <= 1.6:
        roughness_adj = 0.25
    else:
        roughness_adj = 0.5
        notes.append("Wysoka chropowatość - zwiększony kąt")
    
    # Korekta za teksturę
    # +1° na każde 0.025mm (0.001") głębokości
    if has_texture and texture_depth_mm > 0:
        texture_adj = texture_depth_mm / 0.025
        notes.append(f"Tekstura {texture_depth_mm}mm: +{texture_adj:.1f}°")
    else:
        texture_adj = 0
    
    # Korekta za stronę rdzenia
    if is_core_side:
        core_adj = 0.5
        notes.append("Strona rdzenia: +0.5°")
    else:
        core_adj = 0
    
    # Korekta za skurcz materiału
    # Wysoki skurcz = większe trzymanie rdzenia
    if material_shrinkage_rate > 0.015:
        shrinkage_adj = 0.5
        notes.append("Wysoki skurcz materiału: +0.5°")
    elif material_shrinkage_rate > 0.010:
        shrinkage_adj = 0.25
    else:
        shrinkage_adj = 0
    
    # Suma
    recommended = base_draft + roughness_adj + texture_adj + core_adj + shrinkage_adj
    recommended = max(0.5, recommended)  # Minimum 0.5°
    
    # Zakres
    min_draft = max(0.25, recommended - 0.5)
    max_draft = recommended + 1.0
    
    # Pochylenie na boku [mm] dla 25mm głębokości
    # tan(α) = taper / depth
    taper = 25.0 * math.tan(math.radians(recommended))
    
    return DraftAngleResult(
        recommended_draft_deg=round(recommended, 2),
        min_draft_deg=round(min_draft, 2),
        max_draft_deg=round(max_draft, 2),
        taper_per_side_mm=round(taper, 3),
        notes=notes
    )


def calculate_dimension_change_from_draft(
    base_dimension_mm: float,
    depth_mm: float,
    draft_angle_deg: float,
    is_internal: bool = False
) -> Tuple[float, float]:
    """
    Oblicza zmianę wymiaru spowodowaną kątem pochylenia.
    
    WZÓR:
    Δd = 2 × h × tan(α)
    
    Gdzie:
    - Δd: zmiana wymiaru [mm]
    - h: głębokość [mm]
    - α: kąt pochylenia [°]
    
    Args:
        base_dimension_mm: Wymiar bazowy (na powierzchni podziału) [mm]
        depth_mm: Głębokość [mm]
        draft_angle_deg: Kąt pochylenia [°]
        is_internal: Czy wymiar wewnętrzny
        
    Returns:
        Tuple[dimension_at_top, dimension_at_bottom]
    """
    taper = depth_mm * math.tan(math.radians(draft_angle_deg))
    total_taper = 2 * taper  # Obie strony
    
    if is_internal:
        # Otwór: szerszy u góry (od strony wtrysku)
        dim_top = base_dimension_mm + total_taper
        dim_bottom = base_dimension_mm
    else:
        # Zewnętrzny: węższy u góry
        dim_top = base_dimension_mm
        dim_bottom = base_dimension_mm + total_taper
    
    return (round(dim_top, 3), round(dim_bottom, 3))


# =============================================================================
# 41-IMD: CORE WORKING DIMENSION
# =============================================================================

def calculate_core_working_dimension(
    nominal_dimension_mm: float,
    shrinkage_rate: float,
    tolerance_mm: float,
    is_hole: bool = True
) -> Tuple[float, float, float]:
    """
    Oblicza wymiar roboczy rdzenia z uwzględnieniem skurczu.
    
    WZÓR:
    - Dla otworów (rdzeń): D_core = D_part × (1 + S)
    - Część kurczy się NA rdzeń, więc rdzeń musi być większy
    
    TOLERANCJE:
    - Tolerancja rdzenia = 1/3 tolerancji części
    
    Args:
        nominal_dimension_mm: Wymiar nominalny otworu w części [mm]
        shrinkage_rate: Współczynnik skurczu (np. 0.005 = 0.5%)
        tolerance_mm: Tolerancja części [mm]
        is_hole: Czy to otwór (True) czy wymiar zewnętrzny (False)
        
    Returns:
        Tuple[nominal, min, max] - wymiary rdzenia
    """
    # Wymiar nominalny z kompensacją skurczu
    core_nominal = nominal_dimension_mm * (1 + shrinkage_rate)
    
    # Tolerancja rdzenia = 1/3 tolerancji części
    core_tolerance = tolerance_mm / 3
    
    if is_hole:
        # Dla otworu - rdzeń musi być większy
        # i tolerancja w plus (żeby otwór nie był za mały)
        core_min = core_nominal
        core_max = core_nominal + core_tolerance
    else:
        # Dla wymiarów zewnętrznych
        core_min = core_nominal - core_tolerance / 2
        core_max = core_nominal + core_tolerance / 2
    
    return (
        round(core_nominal, 4),
        round(core_min, 4),
        round(core_max, 4)
    )


# =============================================================================
# PRZYKŁADY UŻYCIA
# =============================================================================

if __name__ == "__main__":
    logger.info("=" * 60)
    logger.info("PRZYKŁADY OBLICZEŃ SWORZNI I WYPYCHANIA")
    logger.info("=" * 60)
    
    # Przykład 1: Ugięcie sworznia
    logger.info("\n1. UGIĘCIE SWORZNIA RDZENIOWEGO (obciążenie skupione)")
    
    # Sytuacja: sworzeń Ø8mm, długość 25mm, ciśnienie 250 kg/cm²
    # Obciążenie skupione = ciśnienie × powierzchnia końca
    load = 250 * math.pi * (0.8 ** 2) / 4  # kgf
    
    result = calculate_core_pin_deflection_concentrated(
        pin_length_mm=25,
        pin_diameter_mm=8,
        concentrated_load_kgf=load
    )
    logger.info(f"   Sworzeń: Ø8mm × 25mm")
    logger.info(f"   Obciążenie skupione: {load:.1f} kgf")
    logger.info(f"   Ugięcie: {result.max_deflection_mm:.5f} mm")
    logger.info(f"   Akceptowalne: {result.is_acceptable}")
    logger.info(f"   L/d = {result.slenderness_ratio}")
    logger.info(f"   Współczynnik bezpieczeństwa: {result.safety_factor}")
    for note in result.notes:
        logger.info(f"   - {note}")
    
    # Przykład 2: Ugięcie pod ciśnieniem rozłożonym
    logger.info("\n2. UGIĘCIE POD CIŚNIENIEM ROZŁOŻONYM")
    result2 = calculate_core_pin_deflection_distributed(
        pin_length_mm=35,
        pin_diameter_mm=12,
        pressure_kgf_cm2=300
    )
    logger.info(f"   Sworzeń: Ø12mm × 35mm")
    logger.info(f"   Ciśnienie: 300 kgf/cm²")
    logger.info(f"   Ugięcie: {result2.max_deflection_mm:.5f} mm")
    logger.info(f"   Naprężenie: {result2.stress_mpa} MPa")
    logger.info(f"   Współczynnik bezpieczeństwa: {result2.safety_factor}")
    
    # Przykład 3: Siła wypychania
    logger.info("\n3. SIŁA WYPYCHANIA")
    result3 = calculate_ejection_force(
        contact_area_cm2=150,  # Wewnętrzna powierzchnia obudowy
        draft_angle_deg=1.5,
        material_type="ABS",
        elastic_modulus_gpa=2.3,
        solidification_temp_c=100,
        ejection_temp_c=65,
        machine_ejector_force_kn=60
    )
    logger.info(f"   Powierzchnia kontaktu: {result3.contact_area_cm2} cm²")
    logger.info(f"   Współczynnik tarcia: {result3.friction_coefficient}")
    logger.info(f"   Naprężenie skurczowe: {result3.shrinkage_stress_mpa} MPa")
    logger.info(f"   Siła wypychania: {result3.ejection_force_kn} kN ({result3.ejection_force_kgf} kgf)")
    logger.info(f"   W zakresie maszyny: {result3.is_within_machine_capacity}")
    for note in result3.notes:
        logger.info(f"   - {note}")
    
    # Przykład 4: Szybka metoda
    logger.info("\n4. SZYBKA METODA (3 kg/cm²)")
    quick_force = calculate_ejection_force_practical(150, 3.0)
    logger.info(f"   Powierzchnia: 150 cm²")
    logger.info(f"   Siła: {quick_force} kgf = {quick_force/9.81:.1f} kN")
    
    # Przykład 5: Kąt pochylenia
    logger.info("\n5. KĄT POCHYLENIA")
    result5 = calculate_draft_angle(
        depth_mm=50,
        surface_roughness_ra=0.8,
        has_texture=True,
        texture_depth_mm=0.03,  # ~SPI-C1
        is_core_side=True
    )
    logger.info(f"   Głębokość: 50mm")
    logger.info(f"   Zalecany kąt: {result5.recommended_draft_deg}°")
    logger.info(f"   Zakres: {result5.min_draft_deg}° - {result5.max_draft_deg}°")
    logger.info(f"   Pochylenie na boku (25mm): {result5.taper_per_side_mm} mm")
    for note in result5.notes:
        logger.info(f"   - {note}")
    
    # Przykład 6: Wymiar roboczy rdzenia
    logger.info("\n6. WYMIAR ROBOCZY RDZENIA")
    nom, min_d, max_d = calculate_core_working_dimension(
        nominal_dimension_mm=10.0,  # Otwór Ø10
        shrinkage_rate=0.006,       # 0.6% dla ABS
        tolerance_mm=0.05,
        is_hole=True
    )
    logger.info(f"   Otwór nominalny: Ø10.0 mm")
    logger.info(f"   Skurcz: 0.6%")
    logger.info(f"   Wymiar rdzenia: Ø{nom} mm ({min_d} - {max_d})")
