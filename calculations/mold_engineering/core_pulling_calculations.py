"""
CORE PULLING MECHANISMS CALCULATIONS
=====================================

Moduł obliczeń dla mechanizmów wysuwania rdzeni bocznych w formach wtryskowych.

Zawiera:
- Slider + angle pin calculations (suwak + sworzeń skośny)
- Lifter calculations (wypychacz skośny)  
- Hydraulic/pneumatic cylinder sizing
- Unscrewing mechanism calculations
- Core pulling force and stroke calculations
- Undercut analysis

Źródła:
- MoldMaking Technology
- Spark Mould Design Guidelines
- PFA Inc. Hydraulic Cylinder Sizing
- DME Servomold Documentation
- David O. Kazmer - Injection Mold Design Engineering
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

class CorePullType(Enum):
    """Typ mechanizmu wysuwania rdzenia"""
    ANGLE_PIN = "angle_pin"              # Sworzeń skośny (najpopularniejszy)
    HYDRAULIC = "hydraulic"              # Cylinder hydrauliczny
    PNEUMATIC = "pneumatic"              # Cylinder pneumatyczny
    CAM = "cam"                          # Krzywka
    RACK_PINION = "rack_pinion"          # Zębatka i zębnik
    LIFTER = "lifter"                    # Wypychacz skośny
    UNSCREWING = "unscrewing"            # Odkręcanie (gwinty)
    COLLAPSIBLE_CORE = "collapsible_core" # Rdzeń składany


class SliderPosition(Enum):
    """Pozycja suwaka względem formy"""
    TOP = "top"          # Na górze
    BOTTOM = "bottom"    # Na dole
    LEFT = "left"        # Z lewej
    RIGHT = "right"      # Z prawej
    ANGLED = "angled"    # Pod kątem


class UnderCutType(Enum):
    """Typ podcięcia"""
    EXTERNAL = "external"      # Zewnętrzne (otwory, wgłębienia)
    INTERNAL = "internal"      # Wewnętrzne (występy, żebra)
    THREAD_EXTERNAL = "thread_external"  # Gwint zewnętrzny
    THREAD_INTERNAL = "thread_internal"  # Gwint wewnętrzny
    SNAP_FIT = "snap_fit"      # Zatrzask
    SIDE_HOLE = "side_hole"    # Otwór boczny


class CylinderMountStyle(Enum):
    """Styl montażu cylindra"""
    FLANGE_FRONT = "flange_front"    # Kołnierz przedni
    FLANGE_REAR = "flange_rear"      # Kołnierz tylny
    CLEVIS = "clevis"                # Widełki
    TRUNNION = "trunnion"            # Czop obrotowy
    FOOT = "foot"                    # Stopa


# =============================================================================
# CONSTANTS AND DATABASES
# =============================================================================

# Typowe kąty sworznia skośnego
ANGLE_PIN_ANGLES = {
    "standard": 20,      # Standardowy kąt [°]
    "short_stroke": 15,  # Krótki skok
    "long_stroke": 25,   # Długi skok (max zalecany)
    "maximum": 30        # Maksymalny (nie zalecany)
}

# Typowe kąty wypychacza skośnego (lifter)
LIFTER_ANGLES = {
    "minimum": 3,        # Minimalny [°]
    "standard": 5,       # Standardowy
    "typical_range": (5, 15),  # Typowy zakres
    "maximum_safe": 30   # Maksymalny bezpieczny
}

# Współczynniki tarcia dla różnych par materiałów
FRICTION_COEFFICIENTS_CORE = {
    "steel_steel_dry": 0.35,
    "steel_steel_lubricated": 0.15,
    "steel_bronze": 0.20,
    "steel_plastic_abs": 0.45,
    "steel_plastic_pp": 0.35,
    "steel_plastic_pa": 0.40,
    "steel_plastic_pom": 0.30,
    "steel_plastic_pc": 0.50,
    "steel_plastic_pe": 0.25,
}

# Ciśnienia hydrauliczne typowe dla wtryskarek
HYDRAULIC_PRESSURES = {
    "low": 70,           # [bar] - niskie
    "standard": 140,     # [bar] - standardowe
    "high": 200,         # [bar] - wysokie
    "max": 250           # [bar] - maksymalne
}

# Współczynniki bezpieczeństwa
SAFETY_FACTORS = {
    "core_pull_force": 1.5,      # Siła wysuwania rdzenia
    "hydraulic_cylinder": 1.25,  # Cylinder hydrauliczny
    "angle_pin_strength": 2.0,   # Wytrzymałość sworznia
    "lifter_deflection": 1.3     # Ugięcie wypychacza
}


# =============================================================================
# DATA CLASSES
# =============================================================================

@dataclass
class CorePullStrokeResult:
    """Wynik obliczeń skoku wysuwania rdzenia"""
    undercut_depth_mm: float
    safety_clearance_mm: float
    shrinkage_allowance_mm: float
    total_stroke_mm: float
    recommended_stroke_mm: float
    notes: List[str] = field(default_factory=list)


@dataclass
class AnglePinResult:
    """Wynik obliczeń sworznia skośnego"""
    angle_deg: float
    pin_length_mm: float
    effective_length_mm: float
    lateral_travel_mm: float
    mold_opening_mm: float
    pin_diameter_mm: float
    bending_force_N: float
    is_safe: bool
    notes: List[str] = field(default_factory=list)


@dataclass
class LifterResult:
    """Wynik obliczeń wypychacza skośnego"""
    lifter_angle_deg: float
    ejector_stroke_mm: float
    lateral_travel_mm: float
    lifter_length_mm: float
    cross_section_mm2: float
    deflection_mm: float
    max_safe_angle_deg: float
    is_safe: bool
    notes: List[str] = field(default_factory=list)


@dataclass
class CorePullForceResult:
    """Wynik obliczeń siły wysuwania rdzenia"""
    friction_force_N: float
    shrinkage_force_N: float
    vacuum_force_N: float
    total_pull_force_N: float
    total_pull_force_kN: float
    recommended_force_N: float
    safety_factor: float
    notes: List[str] = field(default_factory=list)


@dataclass 
class HydraulicCylinderResult:
    """Wynik doboru cylindra hydraulicznego"""
    required_force_N: float
    bore_diameter_mm: float
    rod_diameter_mm: float
    push_force_N: float
    pull_force_N: float
    stroke_mm: float
    pressure_bar: float
    cylinder_type: str
    is_adequate: bool
    notes: List[str] = field(default_factory=list)


@dataclass
class UnscrewingResult:
    """Wynik obliczeń mechanizmu odkręcania"""
    thread_pitch_mm: float
    thread_turns: float
    rotation_deg: float
    axial_travel_mm: float
    torque_Nm: float
    motor_power_W: float
    cycle_time_s: float
    mechanism_type: str
    notes: List[str] = field(default_factory=list)


@dataclass
class SliderDesignResult:
    """Wynik projektowania suwaka"""
    slider_width_mm: float
    slider_height_mm: float
    slider_length_mm: float
    guide_length_mm: float
    wedge_angle_deg: float
    wedge_overlap_mm: float
    spring_force_N: float
    spring_compression_mm: float
    notes: List[str] = field(default_factory=list)


# =============================================================================
# CORE PULLING STROKE CALCULATIONS
# =============================================================================

def calculate_core_pull_stroke(
    undercut_depth_mm: float,
    shrinkage_percent: float = 1.5,
    part_dimension_mm: float = 100.0,
    safety_clearance_mm: float = 3.0,
    is_round_part: bool = False
) -> CorePullStrokeResult:
    """
    Oblicza wymagany skok wysuwania rdzenia.
    
    Wzór: S = H + δ + c
    gdzie:
        S = całkowity skok
        H = głębokość podcięcia
        δ = naddatek na skurcz
        c = luz bezpieczeństwa
    
    Args:
        undercut_depth_mm: Głębokość podcięcia [mm]
        shrinkage_percent: Skurcz materiału [%]
        part_dimension_mm: Wymiar części w kierunku wysuwania [mm]
        safety_clearance_mm: Luz bezpieczeństwa [mm]
        is_round_part: Czy część jest okrągła (dla Haf mold)
        
    Returns:
        CorePullStrokeResult z obliczeniami
    """
    notes = []
    
    # Naddatek na skurcz
    shrinkage_allowance = part_dimension_mm * (shrinkage_percent / 100)
    notes.append(f"Naddatek skurczu: {shrinkage_allowance:.2f}mm dla {shrinkage_percent}%")
    
    # Dla części okrągłych (Haf mold) - specjalne obliczenie
    if is_round_part:
        # S = √(R² - (R-H)²) dla Haf mold
        # Uproszczenie: S ≈ √(2*R*H) dla małych H
        R = part_dimension_mm / 2
        if undercut_depth_mm < R:
            stroke_haf = math.sqrt(R**2 - (R - undercut_depth_mm)**2)
            notes.append(f"Część okrągła (Haf): geometryczny skok = {stroke_haf:.2f}mm")
            undercut_depth_mm = max(undercut_depth_mm, stroke_haf)
    
    # Całkowity skok
    total_stroke = undercut_depth_mm + shrinkage_allowance + safety_clearance_mm
    
    # Zalecany skok (zaokrąglony w górę do 5mm)
    recommended_stroke = math.ceil(total_stroke / 5) * 5
    
    # Dodatkowe zalecenia
    if undercut_depth_mm > 20:
        notes.append("Duża głębokość podcięcia - rozważ cylinder hydrauliczny")
    
    if total_stroke > 50:
        notes.append("Długi skok - sprawdź stabilność prowadzenia suwaka")
    
    return CorePullStrokeResult(
        undercut_depth_mm=undercut_depth_mm,
        safety_clearance_mm=safety_clearance_mm,
        shrinkage_allowance_mm=shrinkage_allowance,
        total_stroke_mm=total_stroke,
        recommended_stroke_mm=recommended_stroke,
        notes=notes
    )


# =============================================================================
# ANGLE PIN (SWORZEŃ SKOŚNY) CALCULATIONS
# =============================================================================

def calculate_angle_pin(
    lateral_stroke_mm: float,
    mold_opening_mm: float = None,
    angle_deg: float = None,
    pin_material_yield_MPa: float = 800,
    core_pull_force_N: float = 5000,
    safety_factor: float = 2.0
) -> AnglePinResult:
    """
    Oblicza parametry sworznia skośnego (angle pin).
    
    Wzory:
        tan(α) = S / H  (kąt z geometrii)
        L = S / sin(α)  (długość efektywna)
        
    gdzie:
        α = kąt sworznia
        S = skok boczny (lateral stroke)
        H = otwarcie formy (mold opening)
        L = długość sworznia
    
    Args:
        lateral_stroke_mm: Wymagany skok boczny [mm]
        mold_opening_mm: Otwarcie formy [mm] (opcjonalne jeśli podano kąt)
        angle_deg: Kąt sworznia [°] (opcjonalne jeśli podano otwarcie)
        pin_material_yield_MPa: Granica plastyczności materiału [MPa]
        core_pull_force_N: Siła wysuwania rdzenia [N]
        safety_factor: Współczynnik bezpieczeństwa
        
    Returns:
        AnglePinResult z obliczeniami
    """
    notes = []
    
    # Oblicz kąt lub otwarcie formy
    if angle_deg is not None:
        # Dany kąt - oblicz otwarcie formy
        angle_rad = math.radians(angle_deg)
        mold_opening_mm = lateral_stroke_mm / math.tan(angle_rad)
        notes.append(f"Obliczone otwarcie formy: {mold_opening_mm:.1f}mm")
    elif mold_opening_mm is not None:
        # Dane otwarcie - oblicz kąt
        angle_rad = math.atan(lateral_stroke_mm / mold_opening_mm)
        angle_deg = math.degrees(angle_rad)
        notes.append(f"Obliczony kąt sworznia: {angle_deg:.1f}°")
    else:
        # Użyj standardowego kąta 20°
        angle_deg = 20
        angle_rad = math.radians(angle_deg)
        mold_opening_mm = lateral_stroke_mm / math.tan(angle_rad)
        notes.append(f"Użyto standardowego kąta 20°, otwarcie: {mold_opening_mm:.1f}mm")
    
    # Sprawdź zakres kąta
    if angle_deg < 15:
        notes.append("⚠️ Kąt < 15° - bardzo długi skok otwierania")
    elif angle_deg > 25:
        notes.append("⚠️ Kąt > 25° - wysokie siły boczne, ryzyko zacięcia")
    elif angle_deg > 30:
        notes.append("❌ Kąt > 30° - nie zalecany, zbyt wysokie siły")
    
    # Długość efektywna sworznia
    effective_length = lateral_stroke_mm / math.sin(math.radians(angle_deg))
    
    # Całkowita długość (z zapasem na mocowanie)
    pin_length = effective_length * 1.5  # Typowo 1.5x długość efektywna
    
    # Oblicz średnicę sworznia na podstawie siły zginającej
    # Moment zginający: M = F * L * cos(α)
    # Naprężenie: σ = 32*M / (π*d³)
    # Minimalna średnica: d = ³√(32*M*SF / (π*σ_yield))
    
    bending_moment = core_pull_force_N * effective_length * math.cos(math.radians(angle_deg)) / 1000  # [Nm]
    bending_force = core_pull_force_N * math.cos(math.radians(angle_deg))
    
    # Minimalna średnica
    min_diameter = (32 * bending_moment * 1000 * safety_factor / 
                   (math.pi * pin_material_yield_MPa)) ** (1/3)
    
    # Zaokrąglij do standardowych średnic
    standard_diameters = [6, 8, 10, 12, 16, 20, 25, 30, 35, 40]
    pin_diameter = min(d for d in standard_diameters if d >= min_diameter)
    
    notes.append(f"Minimalna średnica: {min_diameter:.1f}mm → wybrano {pin_diameter}mm")
    
    # Sprawdź bezpieczeństwo
    is_safe = (angle_deg <= 30 and pin_diameter >= min_diameter)
    
    return AnglePinResult(
        angle_deg=angle_deg,
        pin_length_mm=pin_length,
        effective_length_mm=effective_length,
        lateral_travel_mm=lateral_stroke_mm,
        mold_opening_mm=mold_opening_mm,
        pin_diameter_mm=pin_diameter,
        bending_force_N=bending_force,
        is_safe=is_safe,
        notes=notes
    )


def calculate_angle_pin_from_stroke(
    ejector_stroke_mm: float,
    required_travel_mm: float,
    min_angle_deg: float = 5,
    max_angle_deg: float = 25
) -> Tuple[float, float]:
    """
    Oblicza kąt sworznia skośnego na podstawie skoku wypychacza.
    
    Wzór: tan(α) = S / H
    gdzie S = przesuw boczny, H = skok wypychacza
    
    Zasada: 1° daje ~0.017" (0.43mm) przesuwu na 1" (25.4mm) skoku
    
    Args:
        ejector_stroke_mm: Dostępny skok wypychacza [mm]
        required_travel_mm: Wymagany przesuw boczny [mm]
        min_angle_deg: Minimalny akceptowalny kąt
        max_angle_deg: Maksymalny akceptowalny kąt
        
    Returns:
        Tuple (kąt [°], rzeczywisty przesuw [mm])
    """
    # Oblicz wymagany kąt
    angle_rad = math.atan(required_travel_mm / ejector_stroke_mm)
    angle_deg = math.degrees(angle_rad)
    
    # Ogranicz do zakresu
    angle_deg = max(min_angle_deg, min(max_angle_deg, angle_deg))
    
    # Przelicz rzeczywisty przesuw
    actual_travel = ejector_stroke_mm * math.tan(math.radians(angle_deg))
    
    return (angle_deg, actual_travel)


# =============================================================================
# LIFTER (WYPYCHACZ SKOŚNY) CALCULATIONS
# =============================================================================

def calculate_lifter(
    undercut_depth_mm: float,
    ejector_stroke_mm: float,
    shrinkage_allowance_mm: float = 0.2,
    clearance_mm: float = 0.1,
    lifter_material: str = "4507",  # HRC 50-52
    friction_coefficient: float = 0.31
) -> LifterResult:
    """
    Oblicza parametry wypychacza skośnego (lifter).
    
    Wzory:
        tan(α) = S / H
        gdzie: S = przesuw boczny, H = skok wypychacza
        
    Maksymalny bezpieczny kąt: θ < arctan(1/μ) - margines
    
    Args:
        undercut_depth_mm: Głębokość podcięcia [mm]
        ejector_stroke_mm: Skok wypychacza [mm]
        shrinkage_allowance_mm: Naddatek na skurcz [mm]
        clearance_mm: Luz [mm]
        lifter_material: Materiał wypychacza
        friction_coefficient: Współczynnik tarcia
        
    Returns:
        LifterResult z obliczeniami
    """
    notes = []
    
    # Całkowity wymagany przesuw boczny
    total_lateral_travel = undercut_depth_mm + shrinkage_allowance_mm + clearance_mm
    
    # Oblicz kąt wypychacza
    angle_rad = math.atan(total_lateral_travel / ejector_stroke_mm)
    lifter_angle = math.degrees(angle_rad)
    
    # Maksymalny bezpieczny kąt (z analizy tarcia)
    # tan(θ_max) = 1/μ (warunek samozaciskania)
    max_safe_angle = math.degrees(math.atan(1 / friction_coefficient)) - 5  # -5° margines
    
    notes.append(f"Współczynnik tarcia μ = {friction_coefficient}")
    notes.append(f"Maksymalny bezpieczny kąt: {max_safe_angle:.1f}°")
    
    # Sprawdź kąt
    is_safe = lifter_angle <= max_safe_angle
    
    if lifter_angle > max_safe_angle:
        notes.append(f"❌ Kąt {lifter_angle:.1f}° > max {max_safe_angle:.1f}° - ryzyko zacięcia!")
        notes.append("Rozważ: większy skok wypychacza lub inny mechanizm")
    elif lifter_angle > 15:
        notes.append(f"⚠️ Kąt {lifter_angle:.1f}° jest duży - zapewnij dobre smarowanie")
    elif lifter_angle < 3:
        notes.append(f"⚠️ Kąt {lifter_angle:.1f}° jest bardzo mały - sprawdź czy wystarczający")
    
    # Długość wypychacza (z głębokości wypychania + zapas)
    lifter_length = ejector_stroke_mm * 1.5 + 50  # Typowa długość
    
    # Przekrój (typowy kwadratowy lub prostokątny)
    # Minimalna szerokość zależy od siły i długości
    min_width = 10  # mm - typowa minimalna szerokość
    cross_section = min_width ** 2  # mm²
    
    # Ugięcie (uproszczone dla belki wspornikowej)
    # δ = F*L³ / (3*E*I)
    E_steel = 210000  # MPa
    I = min_width ** 4 / 12  # mm⁴
    F_lateral = 1000  # Typowa siła boczna [N]
    cantilever_length = lifter_length * 0.4  # Część niewsparta
    
    deflection = (F_lateral * cantilever_length**3) / (3 * E_steel * I)
    
    if deflection > 0.1:
        notes.append(f"⚠️ Ugięcie {deflection:.3f}mm - rozważ zwiększenie przekroju")
    
    return LifterResult(
        lifter_angle_deg=lifter_angle,
        ejector_stroke_mm=ejector_stroke_mm,
        lateral_travel_mm=total_lateral_travel,
        lifter_length_mm=lifter_length,
        cross_section_mm2=cross_section,
        deflection_mm=deflection,
        max_safe_angle_deg=max_safe_angle,
        is_safe=is_safe,
        notes=notes
    )


# =============================================================================
# CORE PULLING FORCE CALCULATIONS
# =============================================================================

def calculate_core_pull_force(
    core_surface_area_mm2: float,
    core_perimeter_mm: float,
    core_length_mm: float,
    material: str = "ABS",
    shrinkage_percent: float = 0.5,
    draft_angle_deg: float = 1.0,
    mold_temp_C: float = 50,
    ejection_temp_C: float = 80,
    friction_coefficient: float = None,
    include_vacuum: bool = True
) -> CorePullForceResult:
    """
    Oblicza siłę wysuwania rdzenia bocznego.
    
    Wzór (Kazmer):
        F = μ * cos(draft) * E * α * ΔT * A_contact
        
    gdzie:
        μ = współczynnik tarcia
        E = moduł Younga tworzywa
        α = współczynnik rozszerzalności
        ΔT = różnica temperatur
        A_contact = powierzchnia kontaktu
    
    Uproszczony wzór empiryczny:
        F ≈ 2.5-3.5 kg/cm² powierzchni rdzenia
    
    Args:
        core_surface_area_mm2: Powierzchnia rdzenia [mm²]
        core_perimeter_mm: Obwód rdzenia [mm]
        core_length_mm: Długość rdzenia [mm]
        material: Materiał tworzywa
        shrinkage_percent: Skurcz [%]
        draft_angle_deg: Kąt pochylenia [°]
        mold_temp_C: Temperatura formy [°C]
        ejection_temp_C: Temperatura wypychania [°C]
        friction_coefficient: Współczynnik tarcia (None = automatyczny)
        include_vacuum: Czy uwzględnić siłę podciśnienia
        
    Returns:
        CorePullForceResult z obliczeniami
    """
    notes = []
    
    # Wybierz współczynnik tarcia na podstawie materiału
    material_friction = {
        "ABS": 0.45, "PP": 0.35, "PA": 0.40, "PA6": 0.40, "PA66": 0.40,
        "POM": 0.30, "PC": 0.50, "PE": 0.25, "HDPE": 0.25, "LDPE": 0.25,
        "PS": 0.40, "PMMA": 0.45, "PBT": 0.35, "PET": 0.38,
    }
    
    if friction_coefficient is None:
        friction_coefficient = material_friction.get(material.upper(), 0.40)
        notes.append(f"Współczynnik tarcia dla {material}: μ = {friction_coefficient}")
    
    # Właściwości materiałów (uproszczone)
    material_props = {
        "ABS": {"E": 2300, "alpha": 8.8e-5},
        "PP": {"E": 1500, "alpha": 1.5e-4},
        "PA": {"E": 3000, "alpha": 8.0e-5},
        "PA6": {"E": 2800, "alpha": 8.5e-5},
        "PA66": {"E": 3200, "alpha": 8.0e-5},
        "POM": {"E": 3100, "alpha": 1.1e-4},
        "PC": {"E": 2400, "alpha": 6.5e-5},
        "PE": {"E": 1000, "alpha": 2.0e-4},
        "HDPE": {"E": 1100, "alpha": 1.5e-4},
        "PS": {"E": 3200, "alpha": 7.0e-5},
    }
    
    props = material_props.get(material.upper(), {"E": 2300, "alpha": 1.0e-4})
    E_MPa = props["E"]
    alpha = props["alpha"]
    
    # Różnica temperatur
    delta_T = ejection_temp_C - mold_temp_C
    
    # Powierzchnia kontaktu (boczna powierzchnia rdzenia)
    contact_area_mm2 = core_perimeter_mm * core_length_mm
    contact_area_cm2 = contact_area_mm2 / 100
    
    # Siła tarcia (wzór Kazmera)
    draft_rad = math.radians(draft_angle_deg)
    shrinkage_strain = shrinkage_percent / 100
    
    # Naprężenie od skurczu
    shrink_stress_MPa = E_MPa * alpha * delta_T
    
    # Siła tarcia
    friction_force = (friction_coefficient * math.cos(draft_rad) * 
                     shrink_stress_MPa * contact_area_mm2)
    
    notes.append(f"Naprężenie od skurczu: {shrink_stress_MPa:.2f} MPa")
    
    # Siła od skurczu (docisk na rdzeń)
    # Przybliżenie: F_shrink = E * ε * A / (1-ν²)
    poisson = 0.35  # Typowy współczynnik Poissona
    shrinkage_force = E_MPa * shrinkage_strain * contact_area_mm2 / (1 - poisson**2)
    
    # Siła od podciśnienia (jeśli brak odpowietrzenia)
    vacuum_force = 0
    if include_vacuum:
        # Ciśnienie atmosferyczne działa na rzutowaną powierzchnię
        atmospheric_pressure = 0.1  # MPa (1 bar)
        projected_area = core_surface_area_mm2  # Rzut prostopadły
        vacuum_force = atmospheric_pressure * projected_area * 0.5  # 50% efektywności
        notes.append(f"Siła podciśnienia: {vacuum_force:.0f} N (zakładając 50% efektywności)")
    
    # Całkowita siła wysuwania
    total_force = friction_force + vacuum_force
    
    # Reguła kciuka: 2.5-3.5 kg/cm² (dla porównania)
    rule_of_thumb_force = contact_area_cm2 * 30 * 9.81  # 3 kg/cm² w N
    notes.append(f"Reguła empiryczna (3 kg/cm²): {rule_of_thumb_force:.0f} N")
    
    # Użyj większej z wartości dla bezpieczeństwa
    design_force = max(total_force, rule_of_thumb_force)
    
    # Zalecana siła z współczynnikiem bezpieczeństwa
    safety_factor = SAFETY_FACTORS["core_pull_force"]
    recommended_force = design_force * safety_factor
    
    return CorePullForceResult(
        friction_force_N=friction_force,
        shrinkage_force_N=shrinkage_force,
        vacuum_force_N=vacuum_force,
        total_pull_force_N=design_force,
        total_pull_force_kN=design_force / 1000,
        recommended_force_N=recommended_force,
        safety_factor=safety_factor,
        notes=notes
    )


def estimate_core_pull_force_simple(
    core_contact_area_cm2: float,
    force_per_area_kg_cm2: float = 3.0
) -> float:
    """
    Uproszczone szacowanie siły wysuwania rdzenia.
    
    Reguła kciuka: 2.5-3.5 kg/cm² powierzchni kontaktu
    
    Args:
        core_contact_area_cm2: Powierzchnia kontaktu [cm²]
        force_per_area_kg_cm2: Siła jednostkowa [kg/cm²]
        
    Returns:
        Siła wysuwania [N]
    """
    return core_contact_area_cm2 * force_per_area_kg_cm2 * 9.81


# =============================================================================
# HYDRAULIC CYLINDER SIZING
# =============================================================================

def calculate_hydraulic_cylinder(
    required_force_N: float,
    stroke_mm: float,
    pressure_bar: float = 140,
    safety_factor: float = 1.25,
    cylinder_type: str = "standard"
) -> HydraulicCylinderResult:
    """
    Dobór cylindra hydraulicznego do wysuwania rdzenia.
    
    Wzory:
        F_push = P × (π × B²) / 4
        F_pull = P × (π × B² - π × R²) / 4
        B = √(4 × F / (π × P))
        
    gdzie:
        F = siła [N]
        P = ciśnienie [Pa]
        B = średnica tłoka (bore) [m]
        R = średnica tłoczyska (rod) [m]
    
    Args:
        required_force_N: Wymagana siła [N]
        stroke_mm: Wymagany skok [mm]
        pressure_bar: Ciśnienie hydrauliczne [bar]
        safety_factor: Współczynnik bezpieczeństwa
        cylinder_type: Typ cylindra ("standard", "compact", "locking")
        
    Returns:
        HydraulicCylinderResult z doborem
    """
    notes = []
    
    # Przelicz jednostki
    pressure_Pa = pressure_bar * 100000  # bar -> Pa
    
    # Wymagana siła z SF
    design_force = required_force_N * safety_factor
    
    # Oblicz minimalną średnicę tłoka (bore)
    # F = P × A  =>  A = F / P  =>  B = √(4A/π)
    bore_area_m2 = design_force / pressure_Pa
    bore_diameter_m = math.sqrt(4 * bore_area_m2 / math.pi)
    bore_diameter_mm = bore_diameter_m * 1000
    
    # Standardowe średnice [mm]
    standard_bores = [25, 32, 40, 50, 63, 80, 100, 125, 160, 200, 250]
    
    # Wybierz najbliższą większą standardową średnicę
    selected_bore = min(b for b in standard_bores if b >= bore_diameter_mm)
    
    notes.append(f"Obliczona średnica: {bore_diameter_mm:.1f}mm → wybrano {selected_bore}mm")
    
    # Średnica tłoczyska (typowo 0.5-0.7 × średnica tłoka)
    rod_ratios = {25: 12, 32: 16, 40: 20, 50: 25, 63: 32, 80: 40, 
                  100: 50, 125: 63, 160: 80, 200: 100, 250: 125}
    rod_diameter = rod_ratios.get(selected_bore, selected_bore // 2)
    
    # Oblicz rzeczywiste siły
    bore_area_mm2 = math.pi * selected_bore**2 / 4
    rod_area_mm2 = math.pi * rod_diameter**2 / 4
    
    push_force = pressure_bar * 0.1 * bore_area_mm2  # bar × mm² → N (0.1 = 100kPa/bar / 1000)
    # Poprawka: 1 bar = 0.1 N/mm²
    push_force = pressure_bar * 0.1 * bore_area_mm2
    pull_force = pressure_bar * 0.1 * (bore_area_mm2 - rod_area_mm2)
    
    notes.append(f"Siła wypychania (push): {push_force:.0f} N")
    notes.append(f"Siła cofania (pull): {pull_force:.0f} N")
    
    # Sprawdź adekwatność
    is_adequate = push_force >= required_force_N and pull_force >= required_force_N * 0.7
    
    if not is_adequate:
        notes.append("⚠️ Siła cofania może być niewystarczająca!")
        notes.append("Rozważ cylinder z blokadą hydrauliczną (locking)")
    
    # Zalecenia dotyczące typu
    if required_force_N > 50000:
        notes.append("Duża siła - rozważ cylinder z blokadą (KOR-LOK)")
        cylinder_type = "locking"
    
    if stroke_mm > 200:
        notes.append("Długi skok - sprawdź wyboczenie tłoczyska")
    
    return HydraulicCylinderResult(
        required_force_N=required_force_N,
        bore_diameter_mm=selected_bore,
        rod_diameter_mm=rod_diameter,
        push_force_N=push_force,
        pull_force_N=pull_force,
        stroke_mm=stroke_mm,
        pressure_bar=pressure_bar,
        cylinder_type=cylinder_type,
        is_adequate=is_adequate,
        notes=notes
    )


def calculate_injection_force_on_core(
    projected_area_mm2: float,
    injection_pressure_bar: float = 1000,
    safety_factor: float = 1.25
) -> float:
    """
    Oblicza siłę od ciśnienia wtrysku działającą na rdzeń boczny.
    
    F = P × A_projected
    
    Args:
        projected_area_mm2: Rzutowana powierzchnia rdzenia [mm²]
        injection_pressure_bar: Ciśnienie wtrysku [bar]
        safety_factor: Współczynnik bezpieczeństwa
        
    Returns:
        Siła [N]
    """
    # 1 bar = 0.1 N/mm²
    force = injection_pressure_bar * 0.1 * projected_area_mm2 * safety_factor
    return force


# =============================================================================
# UNSCREWING MECHANISM CALCULATIONS  
# =============================================================================

def calculate_unscrewing_mechanism(
    thread_pitch_mm: float,
    thread_length_mm: float,
    thread_diameter_mm: float,
    material: str = "PP",
    num_cavities: int = 1,
    cycle_time_target_s: float = None,
    mechanism_type: str = "servo"
) -> UnscrewingResult:
    """
    Oblicza parametry mechanizmu odkręcania dla gwintów.
    
    Wzory:
        Liczba obrotów = L / P
        Kąt obrotu = liczba obrotów × 360°
        Moment = F × r × μ
        
    gdzie:
        L = długość gwintu
        P = skok gwintu
        r = promień gwintu
        μ = współczynnik tarcia
    
    Args:
        thread_pitch_mm: Skok gwintu [mm]
        thread_length_mm: Długość gwintu [mm]
        thread_diameter_mm: Średnica gwintu [mm]
        material: Materiał tworzywa
        num_cavities: Liczba gniazd
        cycle_time_target_s: Docelowy czas cyklu [s]
        mechanism_type: Typ mechanizmu ("servo", "hydraulic", "rack_pinion")
        
    Returns:
        UnscrewingResult z obliczeniami
    """
    notes = []
    
    # Liczba zwojów gwintu
    thread_turns = thread_length_mm / thread_pitch_mm
    
    # Kąt obrotu
    rotation_deg = thread_turns * 360
    
    # Przesuw osiowy = długość gwintu
    axial_travel = thread_length_mm
    
    notes.append(f"Liczba zwojów: {thread_turns:.1f}")
    notes.append(f"Obrót: {rotation_deg:.0f}° ({thread_turns:.1f} pełnych obrotów)")
    
    # Współczynniki tarcia
    friction_map = {
        "PP": 0.35, "PE": 0.25, "ABS": 0.45, "PC": 0.50,
        "POM": 0.30, "PA": 0.40, "PBT": 0.35
    }
    mu = friction_map.get(material.upper(), 0.40)
    
    # Moment odkręcania
    # Przybliżenie: T = F_contact × r × μ
    # F_contact zależy od skurczu i nacisku
    thread_radius_m = thread_diameter_mm / 2000  # mm -> m
    
    # Empiryczne przybliżenie momentu [Nm]
    # Typowo 0.5-5 Nm dla małych gwintów, 5-50 Nm dla dużych
    contact_pressure_MPa = 2.0  # Typowy nacisk od skurczu
    contact_area_mm2 = math.pi * thread_diameter_mm * thread_length_mm * 0.5  # ~50% kontaktu
    contact_force_N = contact_pressure_MPa * contact_area_mm2
    
    torque_Nm = contact_force_N * thread_radius_m * mu
    
    # Całkowity moment dla wszystkich gniazd (jeśli jeden napęd)
    total_torque = torque_Nm * num_cavities
    
    notes.append(f"Moment na gniazdo: {torque_Nm:.2f} Nm")
    notes.append(f"Całkowity moment ({num_cavities} gniazd): {total_torque:.2f} Nm")
    
    # Czas odkręcania
    if cycle_time_target_s:
        # Zakładając 30% cyklu na odkręcanie
        unscrew_time_s = cycle_time_target_s * 0.3
    else:
        # Typowa prędkość servo: 60-120 RPM
        rpm = 90  # Typowa prędkość
        unscrew_time_s = (rotation_deg / 360) / (rpm / 60)
    
    # Moc silnika
    # P = T × ω = T × 2π × n / 60
    rpm_estimated = (rotation_deg / 360) / (unscrew_time_s) * 60 if unscrew_time_s > 0 else 90
    omega = 2 * math.pi * rpm_estimated / 60
    motor_power_W = total_torque * omega * 1.3  # +30% na straty
    
    notes.append(f"Szacowany czas odkręcania: {unscrew_time_s:.2f} s")
    notes.append(f"Wymagana moc silnika: {motor_power_W:.0f} W")
    
    # Zalecenia
    if thread_turns > 10:
        notes.append("⚠️ Wiele zwojów - serwo lub silnik elektryczny zalecany")
        mechanism_type = "servo"
    
    if total_torque > 100:
        notes.append("⚠️ Wysoki moment - sprawdź wytrzymałość przekładni")
    
    return UnscrewingResult(
        thread_pitch_mm=thread_pitch_mm,
        thread_turns=thread_turns,
        rotation_deg=rotation_deg,
        axial_travel_mm=axial_travel,
        torque_Nm=total_torque,
        motor_power_W=motor_power_W,
        cycle_time_s=unscrew_time_s,
        mechanism_type=mechanism_type,
        notes=notes
    )


# =============================================================================
# SLIDER DESIGN CALCULATIONS
# =============================================================================

def calculate_slider_design(
    slider_stroke_mm: float,
    core_pull_force_N: float,
    injection_force_N: float,
    angle_pin_angle_deg: float = 20,
    wedge_angle_deg: float = None
) -> SliderDesignResult:
    """
    Oblicza parametry projektowe suwaka.
    
    Zasady:
    - Kąt klina (wedge) = kąt sworznia + 2-3°
    - Długość prowadzenia > 3/4 długości suwaka po wysunięciu
    - Sprężyna: kompresja 40% przy pełnym skoku
    
    Args:
        slider_stroke_mm: Skok suwaka [mm]
        core_pull_force_N: Siła wysuwania rdzenia [N]
        injection_force_N: Siła od ciśnienia wtrysku [N]
        angle_pin_angle_deg: Kąt sworznia skośnego [°]
        wedge_angle_deg: Kąt klina [°] (None = automatyczny)
        
    Returns:
        SliderDesignResult z parametrami
    """
    notes = []
    
    # Kąt klina (wedge block)
    if wedge_angle_deg is None:
        wedge_angle_deg = angle_pin_angle_deg + 3  # Typowo 2-3° więcej
    
    notes.append(f"Kąt klina: {wedge_angle_deg}° (sworzeń: {angle_pin_angle_deg}°)")
    
    # Wymiary suwaka (empiryczne zasady)
    # Szerokość: zależy od siły - min 50mm dla małych sił
    min_width = max(50, injection_force_N / 5000 * 10)  # Przybliżenie
    slider_width = math.ceil(min_width / 10) * 10  # Zaokrąglij do 10mm
    
    # Wysokość: ~1.5× szerokość lub więcej dla stabilności
    slider_height = slider_width * 1.5
    
    # Długość: skok + zapas na prowadzenie
    # Zasada: min 3/4 długości suwaka musi pozostać w prowadnicy
    min_guide_in_slide = slider_stroke_mm * 0.75
    slider_length = slider_stroke_mm + min_guide_in_slide + 20  # +20mm zapas
    
    # Długość prowadzenia T
    guide_length = slider_length + slider_stroke_mm  # Całkowita długość prowadnicy
    
    # Zakrycie klina (overlap)
    # Zasada: min 2/3 wysokości suwaka
    wedge_overlap = slider_height * 0.7
    
    notes.append(f"Wymiary suwaka: {slider_width}×{slider_height}×{slider_length:.0f} mm")
    notes.append(f"Zakrycie klina: {wedge_overlap:.0f} mm (min 2/3 wysokości)")
    
    # Sprężyna powrotna
    # Zasada: siła sprężyny > 1.5× ciężar suwaka (dla górnego suwaka)
    # Kompresja: 40% przy pełnym skoku
    
    # Szacunkowy ciężar suwaka (stal, gęstość 7850 kg/m³)
    slider_volume_m3 = (slider_width * slider_height * slider_length) / 1e9
    slider_mass_kg = slider_volume_m3 * 7850
    slider_weight_N = slider_mass_kg * 9.81
    
    # Siła sprężyny (min 1.5× ciężar)
    spring_force = max(slider_weight_N * 1.5, core_pull_force_N * 0.3)
    
    # Kompresja sprężyny przy pełnym skoku
    spring_compression = slider_stroke_mm * 0.4
    
    notes.append(f"Ciężar suwaka: {slider_weight_N:.0f} N ({slider_mass_kg:.1f} kg)")
    notes.append(f"Siła sprężyny: {spring_force:.0f} N")
    
    # Sprawdzenie
    if slider_stroke_mm > slider_length * 0.5:
        notes.append("⚠️ Długi skok względem suwaka - ryzyko niestabilności")
    
    return SliderDesignResult(
        slider_width_mm=slider_width,
        slider_height_mm=slider_height,
        slider_length_mm=slider_length,
        guide_length_mm=guide_length,
        wedge_angle_deg=wedge_angle_deg,
        wedge_overlap_mm=wedge_overlap,
        spring_force_N=spring_force,
        spring_compression_mm=spring_compression,
        notes=notes
    )


# =============================================================================
# UTILITY FUNCTIONS
# =============================================================================

def recommend_core_pull_type(
    undercut_depth_mm: float,
    core_pull_force_N: float,
    is_internal: bool = False,
    has_threads: bool = False,
    available_ejector_stroke_mm: float = 100
) -> Tuple[CorePullType, List[str]]:
    """
    Rekomenduje typ mechanizmu wysuwania rdzenia.
    
    Args:
        undercut_depth_mm: Głębokość podcięcia [mm]
        core_pull_force_N: Wymagana siła [N]
        is_internal: Czy podcięcie wewnętrzne
        has_threads: Czy ma gwinty
        available_ejector_stroke_mm: Dostępny skok wypychacza [mm]
        
    Returns:
        Tuple (zalecany typ, lista powodów)
    """
    reasons = []
    
    # Gwinty -> odkręcanie
    if has_threads:
        reasons.append("Gwint wymaga odkręcania")
        return (CorePullType.UNSCREWING, reasons)
    
    # Podcięcia wewnętrzne z małym skokiem -> lifter
    if is_internal and undercut_depth_mm < 10:
        required_angle = math.degrees(math.atan(undercut_depth_mm / available_ejector_stroke_mm))
        if required_angle < 15:
            reasons.append(f"Wewnętrzne podcięcie {undercut_depth_mm}mm")
            reasons.append(f"Wymagany kąt liftera: {required_angle:.1f}°")
            return (CorePullType.LIFTER, reasons)
    
    # Duża siła -> hydrauliczny
    if core_pull_force_N > 30000:
        reasons.append(f"Duża siła {core_pull_force_N/1000:.1f} kN")
        reasons.append("Cylinder hydrauliczny dla większej siły")
        return (CorePullType.HYDRAULIC, reasons)
    
    # Długi skok -> hydrauliczny lub rack & pinion
    if undercut_depth_mm > 50:
        reasons.append(f"Długi skok {undercut_depth_mm}mm")
        if core_pull_force_N > 10000:
            reasons.append("Hydrauliczny dla długiego skoku i siły")
            return (CorePullType.HYDRAULIC, reasons)
        else:
            reasons.append("Możliwy angle pin z dużym kątem lub hydraulika")
            return (CorePullType.ANGLE_PIN, reasons)
    
    # Standardowy przypadek -> angle pin
    reasons.append(f"Standardowe podcięcie {undercut_depth_mm}mm")
    reasons.append(f"Siła {core_pull_force_N/1000:.1f} kN w normalnym zakresie")
    reasons.append("Sworzeń skośny - najpopularniejszy i ekonomiczny")
    return (CorePullType.ANGLE_PIN, reasons)


def get_core_pull_mechanisms_comparison() -> List[Dict]:
    """
    Zwraca porównanie mechanizmów wysuwania rdzeni.
    
    Returns:
        Lista słowników z porównaniem
    """
    return [
        {
            "type": "Angle Pin (Sworzeń skośny)",
            "stroke_range_mm": "5-50",
            "force_range_kN": "1-30",
            "advantages": ["Prosty", "Tani", "Niezawodny", "Automatyczny"],
            "disadvantages": ["Ograniczony skok", "Wymaga otwarcia formy"],
            "typical_applications": ["Otwory boczne", "Zatrzaski", "Występy"],
            "angle_range_deg": "15-25"
        },
        {
            "type": "Lifter (Wypychacz skośny)",
            "stroke_range_mm": "2-15",
            "force_range_kN": "0.5-10",
            "advantages": ["Kompaktowy", "Wewnętrzne podcięcia", "Automatyczny"],
            "disadvantages": ["Mały skok", "Ryzyko zacięcia przy dużych kątach"],
            "typical_applications": ["Wewnętrzne zatrzaski", "Żebra", "Podcięcia wewnętrzne"],
            "angle_range_deg": "3-15"
        },
        {
            "type": "Hydraulic Cylinder",
            "stroke_range_mm": "10-500+",
            "force_range_kN": "5-500+",
            "advantages": ["Duża siła", "Długi skok", "Regulowany"],
            "disadvantages": ["Drogi", "Wymaga układu hydraulicznego", "Konserwacja"],
            "typical_applications": ["Duże rdzenie", "Długie podcięcia", "Wysokie siły"],
            "angle_range_deg": "N/A"
        },
        {
            "type": "Unscrewing (Odkręcanie)",
            "stroke_range_mm": "Zależny od gwintu",
            "force_range_kN": "1-50",
            "advantages": ["Dla gwintów", "Precyzyjny", "Nieograniczona liczba zwojów"],
            "disadvantages": ["Złożony", "Drogi", "Dłuższy cykl"],
            "typical_applications": ["Nakrętki", "Korki", "Złączki gwintowane"],
            "angle_range_deg": "N/A"
        },
        {
            "type": "Collapsible Core (Rdzeń składany)",
            "stroke_range_mm": "Zależny od średnicy",
            "force_range_kN": "5-100",
            "advantages": ["Dla wewnętrznych gwintów", "Szybszy niż odkręcanie"],
            "disadvantages": ["Ograniczona średnica", "Drogi", "Złożony"],
            "typical_applications": ["Wewnętrzne gwinty", "Podcięcia wewnętrzne"],
            "angle_range_deg": "N/A"
        }
    ]


# =============================================================================
# EXAMPLE USAGE
# =============================================================================

if __name__ == "__main__":
    logger.info("=" * 70)
    logger.info("CORE PULLING MECHANISMS - PRZYKŁADY UŻYCIA")
    logger.info("=" * 70)
    
    # Przykład 1: Obliczenie skoku wysuwania
    logger.info("\n1. SKOK WYSUWANIA RDZENIA")
    logger.info("-" * 40)
    stroke = calculate_core_pull_stroke(
        undercut_depth_mm=15,
        shrinkage_percent=1.5,
        part_dimension_mm=80,
        safety_clearance_mm=3
    )
    logger.info(f"Głębokość podcięcia: {stroke.undercut_depth_mm}mm")
    logger.info(f"Naddatek skurczu: {stroke.shrinkage_allowance_mm:.2f}mm")
    logger.info(f"Luz bezpieczeństwa: {stroke.safety_clearance_mm}mm")
    logger.info(f"Całkowity skok: {stroke.total_stroke_mm:.1f}mm")
    logger.info(f"Zalecany skok: {stroke.recommended_stroke_mm}mm")
    
    # Przykład 2: Sworzeń skośny
    logger.info("\n2. SWORZEŃ SKOŚNY (ANGLE PIN)")
    logger.info("-" * 40)
    pin = calculate_angle_pin(
        lateral_stroke_mm=20,
        angle_deg=20,
        core_pull_force_N=8000
    )
    logger.info(f"Kąt: {pin.angle_deg}°")
    logger.info(f"Otwarcie formy: {pin.mold_opening_mm:.1f}mm")
    logger.info(f"Długość efektywna: {pin.effective_length_mm:.1f}mm")
    logger.info(f"Średnica sworznia: {pin.pin_diameter_mm}mm")
    logger.info(f"Bezpieczny: {'TAK' if pin.is_safe else 'NIE'}")
    
    # Przykład 3: Wypychacz skośny (lifter)
    logger.info("\n3. WYPYCHACZ SKOŚNY (LIFTER)")
    logger.info("-" * 40)
    lifter = calculate_lifter(
        undercut_depth_mm=5,
        ejector_stroke_mm=60
    )
    logger.info(f"Kąt liftera: {lifter.lifter_angle_deg:.1f}°")
    logger.info(f"Przesuw boczny: {lifter.lateral_travel_mm:.2f}mm")
    logger.info(f"Max bezpieczny kąt: {lifter.max_safe_angle_deg:.1f}°")
    logger.info(f"Bezpieczny: {'TAK' if lifter.is_safe else 'NIE'}")
    
    # Przykład 4: Siła wysuwania rdzenia
    logger.info("\n4. SIŁA WYSUWANIA RDZENIA")
    logger.info("-" * 40)
    force = calculate_core_pull_force(
        core_surface_area_mm2=500,
        core_perimeter_mm=50,
        core_length_mm=30,
        material="PP",
        shrinkage_percent=2.0
    )
    logger.info(f"Siła tarcia: {force.friction_force_N:.0f} N")
    logger.info(f"Siła podciśnienia: {force.vacuum_force_N:.0f} N")
    logger.info(f"Całkowita siła: {force.total_pull_force_N:.0f} N ({force.total_pull_force_kN:.2f} kN)")
    logger.info(f"Zalecana siła (SF={force.safety_factor}): {force.recommended_force_N:.0f} N")
    
    # Przykład 5: Dobór cylindra hydraulicznego
    logger.info("\n5. CYLINDER HYDRAULICZNY")
    logger.info("-" * 40)
    cylinder = calculate_hydraulic_cylinder(
        required_force_N=15000,
        stroke_mm=40,
        pressure_bar=140
    )
    logger.info(f"Średnica tłoka: {cylinder.bore_diameter_mm}mm")
    logger.info(f"Średnica tłoczyska: {cylinder.rod_diameter_mm}mm")
    logger.info(f"Siła wypychania: {cylinder.push_force_N:.0f} N")
    logger.info(f"Siła cofania: {cylinder.pull_force_N:.0f} N")
    logger.info(f"Adekwatny: {'TAK' if cylinder.is_adequate else 'NIE'}")
    
    # Przykład 6: Mechanizm odkręcania
    logger.info("\n6. MECHANIZM ODKRĘCANIA")
    logger.info("-" * 40)
    unscrew = calculate_unscrewing_mechanism(
        thread_pitch_mm=2.5,
        thread_length_mm=15,
        thread_diameter_mm=30,
        material="PP",
        num_cavities=4
    )
    logger.info(f"Skok gwintu: {unscrew.thread_pitch_mm}mm")
    logger.info(f"Liczba zwojów: {unscrew.thread_turns:.1f}")
    logger.info(f"Obrót: {unscrew.rotation_deg:.0f}°")
    logger.info(f"Moment: {unscrew.torque_Nm:.2f} Nm")
    logger.info(f"Moc silnika: {unscrew.motor_power_W:.0f} W")
    
    # Przykład 7: Rekomendacja typu
    logger.info("\n7. REKOMENDACJA MECHANIZMU")
    logger.info("-" * 40)
    rec_type, reasons = recommend_core_pull_type(
        undercut_depth_mm=15,
        core_pull_force_N=8000,
        is_internal=False
    )
    logger.info(f"Zalecany typ: {rec_type.value}")
    for r in reasons:
        logger.info(f"  - {r}")
    
    logger.info("\n" + "=" * 70)
    logger.info("KONIEC PRZYKŁADÓW")
    logger.info("=" * 70)
