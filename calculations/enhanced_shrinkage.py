"""
ARGUS v4.2 - Enhanced Shrinkage Database
Rozszerzona baza skurczu z uwzględnieniem kierunkowości.

Zawiera:
- Skurcz kierunkowy (flow/transverse)
- Wpływ parametrów procesu na skurcz
- Korekty dla wypełniaczy (GF, CF, minerals)
- Tolerancje wymiarowe
- Post-shrinkage (skurcz wtórny)
"""

from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum


# =============================================================================
# ENUMERACJE
# =============================================================================

class ShrinkageDirection(str, Enum):
    """Kierunek skurczu."""
    FLOW = "flow"  # W kierunku płynięcia
    TRANSVERSE = "transverse"  # Poprzeczny do kierunku płynięcia
    THICKNESS = "thickness"  # W kierunku grubości ścianki
    ISOTROPIC = "isotropic"  # Izotropowy (równy we wszystkich kierunkach)


class FillerType(str, Enum):
    """Typ wypełniacza."""
    NONE = "none"
    GLASS_FIBER = "glass_fiber"  # Włókno szklane
    CARBON_FIBER = "carbon_fiber"  # Włókno węglowe
    GLASS_BEADS = "glass_beads"  # Kulki szklane
    TALC = "talc"  # Talk
    CALCIUM_CARBONATE = "calcium_carbonate"  # Węglan wapnia
    MINERALS = "minerals"  # Wypełniacze mineralne
    WOOD_FLOUR = "wood_flour"  # Mączka drzewna


class ToleranceGrade(str, Enum):
    """Klasa tolerancji wg DIN 16901."""
    GRADE_1 = "1"  # Najdokładniejsza
    GRADE_2 = "2"  # Precyzyjna
    GRADE_3 = "3"  # Standardowa
    GRADE_4 = "4"  # Niska dokładność
    GRADE_5 = "5"  # Bardzo niska


# =============================================================================
# DATACLASSES
# =============================================================================

@dataclass
class DirectionalShrinkage:
    """Skurcz kierunkowy materiału."""
    material_id: str
    filler_type: FillerType
    filler_content_pct: float
    
    # Skurcz w kierunku płynięcia [%]
    shrinkage_flow_min: float
    shrinkage_flow_max: float
    shrinkage_flow_typical: float
    
    # Skurcz poprzeczny [%]
    shrinkage_transverse_min: float
    shrinkage_transverse_max: float
    shrinkage_transverse_typical: float
    
    # Anizotropia (stosunek transverse/flow)
    anisotropy_ratio: float
    
    # Post-shrinkage [%] (skurcz wtórny po 24h/7d)
    post_shrinkage_24h: float
    post_shrinkage_7d: float
    
    # Uwagi
    notes: List[str] = field(default_factory=list)


@dataclass
class ShrinkageFactors:
    """Wpływ parametrów procesu na skurcz."""
    # Wpływ temperatury stopu (per 10°C)
    melt_temp_factor: float  # + = więcej skurczu przy wyższej temp
    
    # Wpływ temperatury formy (per 10°C)
    mold_temp_factor: float
    
    # Wpływ ciśnienia docisku (per 100 bar)
    holding_pressure_factor: float  # - = mniej skurczu przy wyższym ciśnieniu
    
    # Wpływ czasu docisku (per 1s)
    holding_time_factor: float
    
    # Wpływ grubości ścianki (per 1mm)
    wall_thickness_factor: float  # + = więcej skurczu przy grubszej ściance
    
    # Wpływ prędkości wtrysku
    injection_speed_factor: float


@dataclass
class ToleranceCalculation:
    """Wynik obliczenia tolerancji."""
    nominal_dimension_mm: float
    shrinkage_pct: float
    mold_dimension_mm: float
    tolerance_grade: ToleranceGrade
    tolerance_mm: float
    min_dimension_mm: float
    max_dimension_mm: float
    notes: List[str]


@dataclass
class ShrinkageCompensation:
    """Kompensacja skurczu w formie."""
    material_id: str
    part_dimension_mm: float
    direction: ShrinkageDirection
    shrinkage_pct: float
    mold_dimension_mm: float
    safety_factor: float
    final_mold_dimension_mm: float


# =============================================================================
# BAZA SKURCZU KIERUNKOWEGO
# =============================================================================

DIRECTIONAL_SHRINKAGE_DB: Dict[str, DirectionalShrinkage] = {
    # =========================================================================
    # MATERIAŁY AMORFICZNE - mały skurcz, izotropowy
    # =========================================================================
    "ABS": DirectionalShrinkage(
        material_id="ABS",
        filler_type=FillerType.NONE,
        filler_content_pct=0,
        shrinkage_flow_min=0.4,
        shrinkage_flow_max=0.7,
        shrinkage_flow_typical=0.5,
        shrinkage_transverse_min=0.4,
        shrinkage_transverse_max=0.7,
        shrinkage_transverse_typical=0.5,
        anisotropy_ratio=1.0,
        post_shrinkage_24h=0.02,
        post_shrinkage_7d=0.05,
        notes=["Izotropowy skurcz", "Stabilny wymiarowo"],
    ),
    
    "PC": DirectionalShrinkage(
        material_id="PC",
        filler_type=FillerType.NONE,
        filler_content_pct=0,
        shrinkage_flow_min=0.5,
        shrinkage_flow_max=0.7,
        shrinkage_flow_typical=0.6,
        shrinkage_transverse_min=0.5,
        shrinkage_transverse_max=0.7,
        shrinkage_transverse_typical=0.6,
        anisotropy_ratio=1.0,
        post_shrinkage_24h=0.02,
        post_shrinkage_7d=0.05,
        notes=["Izotropowy", "Wrażliwy na naprężenia wewnętrzne"],
    ),
    
    "PC_ABS": DirectionalShrinkage(
        material_id="PC_ABS",
        filler_type=FillerType.NONE,
        filler_content_pct=0,
        shrinkage_flow_min=0.4,
        shrinkage_flow_max=0.6,
        shrinkage_flow_typical=0.5,
        shrinkage_transverse_min=0.4,
        shrinkage_transverse_max=0.6,
        shrinkage_transverse_typical=0.5,
        anisotropy_ratio=1.0,
        post_shrinkage_24h=0.02,
        post_shrinkage_7d=0.04,
        notes=["Dobra stabilność wymiarowa"],
    ),
    
    "PMMA": DirectionalShrinkage(
        material_id="PMMA",
        filler_type=FillerType.NONE,
        filler_content_pct=0,
        shrinkage_flow_min=0.3,
        shrinkage_flow_max=0.6,
        shrinkage_flow_typical=0.4,
        shrinkage_transverse_min=0.3,
        shrinkage_transverse_max=0.6,
        shrinkage_transverse_typical=0.4,
        anisotropy_ratio=1.0,
        post_shrinkage_24h=0.01,
        post_shrinkage_7d=0.02,
        notes=["Bardzo niski skurcz", "Doskonała stabilność"],
    ),
    
    "PS": DirectionalShrinkage(
        material_id="PS",
        filler_type=FillerType.NONE,
        filler_content_pct=0,
        shrinkage_flow_min=0.3,
        shrinkage_flow_max=0.6,
        shrinkage_flow_typical=0.4,
        shrinkage_transverse_min=0.3,
        shrinkage_transverse_max=0.6,
        shrinkage_transverse_typical=0.4,
        anisotropy_ratio=1.0,
        post_shrinkage_24h=0.01,
        post_shrinkage_7d=0.02,
        notes=["Niski skurcz", "Kruchy"],
    ),
    
    # =========================================================================
    # MATERIAŁY CZĘŚCIOWO KRYSTALICZNE - większy skurcz, zależny od kierunku
    # =========================================================================
    "PP": DirectionalShrinkage(
        material_id="PP",
        filler_type=FillerType.NONE,
        filler_content_pct=0,
        shrinkage_flow_min=1.2,
        shrinkage_flow_max=2.2,
        shrinkage_flow_typical=1.5,
        shrinkage_transverse_min=1.2,
        shrinkage_transverse_max=2.2,
        shrinkage_transverse_typical=1.6,
        anisotropy_ratio=1.07,
        post_shrinkage_24h=0.1,
        post_shrinkage_7d=0.2,
        notes=["Wysoki skurcz", "Znaczny post-shrinkage"],
    ),
    
    "PP_GF30": DirectionalShrinkage(
        material_id="PP_GF30",
        filler_type=FillerType.GLASS_FIBER,
        filler_content_pct=30,
        shrinkage_flow_min=0.3,
        shrinkage_flow_max=0.6,
        shrinkage_flow_typical=0.4,
        shrinkage_transverse_min=0.8,
        shrinkage_transverse_max=1.2,
        shrinkage_transverse_typical=1.0,
        anisotropy_ratio=2.5,
        post_shrinkage_24h=0.05,
        post_shrinkage_7d=0.08,
        notes=["SILNA ANIZOTROPIA!", "Włókna orientują się w kierunku flow"],
    ),
    
    "PE_HD": DirectionalShrinkage(
        material_id="PE_HD",
        filler_type=FillerType.NONE,
        filler_content_pct=0,
        shrinkage_flow_min=1.5,
        shrinkage_flow_max=3.0,
        shrinkage_flow_typical=2.0,
        shrinkage_transverse_min=1.5,
        shrinkage_transverse_max=3.5,
        shrinkage_transverse_typical=2.2,
        anisotropy_ratio=1.1,
        post_shrinkage_24h=0.15,
        post_shrinkage_7d=0.3,
        notes=["Bardzo wysoki skurcz", "Duża zmienność"],
    ),
    
    "PA6": DirectionalShrinkage(
        material_id="PA6",
        filler_type=FillerType.NONE,
        filler_content_pct=0,
        shrinkage_flow_min=0.8,
        shrinkage_flow_max=1.5,
        shrinkage_flow_typical=1.0,
        shrinkage_transverse_min=1.0,
        shrinkage_transverse_max=2.0,
        shrinkage_transverse_typical=1.2,
        anisotropy_ratio=1.2,
        post_shrinkage_24h=0.2,
        post_shrinkage_7d=0.5,
        notes=["Absorpcja wilgoci wpływa na wymiary!", "Post-conditioning required"],
    ),
    
    "PA66": DirectionalShrinkage(
        material_id="PA66",
        filler_type=FillerType.NONE,
        filler_content_pct=0,
        shrinkage_flow_min=0.8,
        shrinkage_flow_max=2.0,
        shrinkage_flow_typical=1.2,
        shrinkage_transverse_min=1.0,
        shrinkage_transverse_max=2.5,
        shrinkage_transverse_typical=1.5,
        anisotropy_ratio=1.25,
        post_shrinkage_24h=0.25,
        post_shrinkage_7d=0.6,
        notes=["Wyższy skurcz niż PA6", "Kondycjonowanie konieczne"],
    ),
    
    "PA6_GF30": DirectionalShrinkage(
        material_id="PA6_GF30",
        filler_type=FillerType.GLASS_FIBER,
        filler_content_pct=30,
        shrinkage_flow_min=0.2,
        shrinkage_flow_max=0.5,
        shrinkage_flow_typical=0.3,
        shrinkage_transverse_min=0.7,
        shrinkage_transverse_max=1.2,
        shrinkage_transverse_typical=0.9,
        anisotropy_ratio=3.0,
        post_shrinkage_24h=0.05,
        post_shrinkage_7d=0.1,
        notes=["WYSOKA ANIZOTROPIA!", "Orientacja włókien krytyczna"],
    ),
    
    "PA66_GF30": DirectionalShrinkage(
        material_id="PA66_GF30",
        filler_type=FillerType.GLASS_FIBER,
        filler_content_pct=30,
        shrinkage_flow_min=0.2,
        shrinkage_flow_max=0.6,
        shrinkage_flow_typical=0.35,
        shrinkage_transverse_min=0.8,
        shrinkage_transverse_max=1.3,
        shrinkage_transverse_typical=1.0,
        anisotropy_ratio=2.85,
        post_shrinkage_24h=0.05,
        post_shrinkage_7d=0.12,
        notes=["WYSOKA ANIZOTROPIA!", "Standardowy materiał automotive"],
    ),
    
    "POM": DirectionalShrinkage(
        material_id="POM",
        filler_type=FillerType.NONE,
        filler_content_pct=0,
        shrinkage_flow_min=1.8,
        shrinkage_flow_max=2.5,
        shrinkage_flow_typical=2.0,
        shrinkage_transverse_min=1.8,
        shrinkage_transverse_max=2.8,
        shrinkage_transverse_typical=2.2,
        anisotropy_ratio=1.1,
        post_shrinkage_24h=0.1,
        post_shrinkage_7d=0.15,
        notes=["Wysoki ale przewidywalny skurcz", "Doskonała stabilność"],
    ),
    
    "PBT": DirectionalShrinkage(
        material_id="PBT",
        filler_type=FillerType.NONE,
        filler_content_pct=0,
        shrinkage_flow_min=1.5,
        shrinkage_flow_max=2.2,
        shrinkage_flow_typical=1.8,
        shrinkage_transverse_min=1.5,
        shrinkage_transverse_max=2.5,
        shrinkage_transverse_typical=2.0,
        anisotropy_ratio=1.1,
        post_shrinkage_24h=0.08,
        post_shrinkage_7d=0.15,
        notes=["Wysoki skurcz", "Dobra krystaliczność"],
    ),
    
    "PBT_GF30": DirectionalShrinkage(
        material_id="PBT_GF30",
        filler_type=FillerType.GLASS_FIBER,
        filler_content_pct=30,
        shrinkage_flow_min=0.2,
        shrinkage_flow_max=0.5,
        shrinkage_flow_typical=0.35,
        shrinkage_transverse_min=0.8,
        shrinkage_transverse_max=1.2,
        shrinkage_transverse_typical=1.0,
        anisotropy_ratio=2.85,
        post_shrinkage_24h=0.03,
        post_shrinkage_7d=0.06,
        notes=["Anizotropowy", "Standardowy materiał elektronika"],
    ),
    
    "PET": DirectionalShrinkage(
        material_id="PET",
        filler_type=FillerType.NONE,
        filler_content_pct=0,
        shrinkage_flow_min=0.2,
        shrinkage_flow_max=0.8,
        shrinkage_flow_typical=0.4,
        shrinkage_transverse_min=0.2,
        shrinkage_transverse_max=0.8,
        shrinkage_transverse_typical=0.5,
        anisotropy_ratio=1.25,
        post_shrinkage_24h=0.05,
        post_shrinkage_7d=0.1,
        notes=["Zależny od stopnia krystalizacji"],
    ),
    
    # TPU/TPE
    "TPU": DirectionalShrinkage(
        material_id="TPU",
        filler_type=FillerType.NONE,
        filler_content_pct=0,
        shrinkage_flow_min=0.5,
        shrinkage_flow_max=1.5,
        shrinkage_flow_typical=0.8,
        shrinkage_transverse_min=0.5,
        shrinkage_transverse_max=1.5,
        shrinkage_transverse_typical=0.9,
        anisotropy_ratio=1.12,
        post_shrinkage_24h=0.1,
        post_shrinkage_7d=0.2,
        notes=["Zależny od twardości", "Elastic recovery"],
    ),
}


# =============================================================================
# WSPÓŁCZYNNIKI WPŁYWU PARAMETRÓW
# =============================================================================

SHRINKAGE_FACTORS: Dict[str, ShrinkageFactors] = {
    "PP": ShrinkageFactors(
        melt_temp_factor=0.02,  # +0.02% per 10°C
        mold_temp_factor=0.03,
        holding_pressure_factor=-0.05,  # -0.05% per 100 bar
        holding_time_factor=-0.01,
        wall_thickness_factor=0.15,  # +0.15% per 1mm
        injection_speed_factor=-0.01,
    ),
    "PA66": ShrinkageFactors(
        melt_temp_factor=0.03,
        mold_temp_factor=0.04,
        holding_pressure_factor=-0.08,
        holding_time_factor=-0.02,
        wall_thickness_factor=0.2,
        injection_speed_factor=-0.02,
    ),
    "PA66_GF30": ShrinkageFactors(
        melt_temp_factor=0.01,
        mold_temp_factor=0.02,
        holding_pressure_factor=-0.03,
        holding_time_factor=-0.01,
        wall_thickness_factor=0.08,
        injection_speed_factor=-0.01,
    ),
    "PC": ShrinkageFactors(
        melt_temp_factor=0.01,
        mold_temp_factor=0.015,
        holding_pressure_factor=-0.03,
        holding_time_factor=-0.005,
        wall_thickness_factor=0.05,
        injection_speed_factor=-0.005,
    ),
    "ABS": ShrinkageFactors(
        melt_temp_factor=0.01,
        mold_temp_factor=0.01,
        holding_pressure_factor=-0.02,
        holding_time_factor=-0.005,
        wall_thickness_factor=0.04,
        injection_speed_factor=-0.005,
    ),
    "POM": ShrinkageFactors(
        melt_temp_factor=0.02,
        mold_temp_factor=0.025,
        holding_pressure_factor=-0.06,
        holding_time_factor=-0.015,
        wall_thickness_factor=0.12,
        injection_speed_factor=-0.01,
    ),
}


# =============================================================================
# TOLERANCJE WG DIN 16901
# =============================================================================

# Tolerancje ogólne dla tworzyw [mm] w zależności od wymiaru nominalnego
# Format: (min_dim, max_dim): {grade: tolerance}
DIN_16901_TOLERANCES: Dict[Tuple[int, int], Dict[ToleranceGrade, float]] = {
    (0, 3): {
        ToleranceGrade.GRADE_1: 0.08,
        ToleranceGrade.GRADE_2: 0.12,
        ToleranceGrade.GRADE_3: 0.20,
        ToleranceGrade.GRADE_4: 0.32,
        ToleranceGrade.GRADE_5: 0.50,
    },
    (3, 6): {
        ToleranceGrade.GRADE_1: 0.10,
        ToleranceGrade.GRADE_2: 0.16,
        ToleranceGrade.GRADE_3: 0.26,
        ToleranceGrade.GRADE_4: 0.42,
        ToleranceGrade.GRADE_5: 0.66,
    },
    (6, 10): {
        ToleranceGrade.GRADE_1: 0.12,
        ToleranceGrade.GRADE_2: 0.20,
        ToleranceGrade.GRADE_3: 0.32,
        ToleranceGrade.GRADE_4: 0.52,
        ToleranceGrade.GRADE_5: 0.82,
    },
    (10, 18): {
        ToleranceGrade.GRADE_1: 0.14,
        ToleranceGrade.GRADE_2: 0.24,
        ToleranceGrade.GRADE_3: 0.38,
        ToleranceGrade.GRADE_4: 0.62,
        ToleranceGrade.GRADE_5: 1.00,
    },
    (18, 30): {
        ToleranceGrade.GRADE_1: 0.16,
        ToleranceGrade.GRADE_2: 0.28,
        ToleranceGrade.GRADE_3: 0.46,
        ToleranceGrade.GRADE_4: 0.74,
        ToleranceGrade.GRADE_5: 1.20,
    },
    (30, 50): {
        ToleranceGrade.GRADE_1: 0.20,
        ToleranceGrade.GRADE_2: 0.34,
        ToleranceGrade.GRADE_3: 0.56,
        ToleranceGrade.GRADE_4: 0.90,
        ToleranceGrade.GRADE_5: 1.40,
    },
    (50, 80): {
        ToleranceGrade.GRADE_1: 0.24,
        ToleranceGrade.GRADE_2: 0.40,
        ToleranceGrade.GRADE_3: 0.66,
        ToleranceGrade.GRADE_4: 1.10,
        ToleranceGrade.GRADE_5: 1.70,
    },
    (80, 120): {
        ToleranceGrade.GRADE_1: 0.28,
        ToleranceGrade.GRADE_2: 0.48,
        ToleranceGrade.GRADE_3: 0.78,
        ToleranceGrade.GRADE_4: 1.26,
        ToleranceGrade.GRADE_5: 2.00,
    },
    (120, 180): {
        ToleranceGrade.GRADE_1: 0.32,
        ToleranceGrade.GRADE_2: 0.56,
        ToleranceGrade.GRADE_3: 0.92,
        ToleranceGrade.GRADE_4: 1.48,
        ToleranceGrade.GRADE_5: 2.40,
    },
    (180, 250): {
        ToleranceGrade.GRADE_1: 0.38,
        ToleranceGrade.GRADE_2: 0.66,
        ToleranceGrade.GRADE_3: 1.08,
        ToleranceGrade.GRADE_4: 1.74,
        ToleranceGrade.GRADE_5: 2.80,
    },
}


# =============================================================================
# FUNKCJE GŁÓWNE
# =============================================================================

def get_directional_shrinkage(material_id: str) -> Optional[DirectionalShrinkage]:
    """Pobierz dane skurczu kierunkowego dla materiału."""
    return DIRECTIONAL_SHRINKAGE_DB.get(material_id.upper())


def get_all_directional_shrinkage() -> Dict[str, Dict[str, Any]]:
    """Pobierz dane skurczu dla wszystkich materiałów."""
    result = {}
    for mat_id, data in DIRECTIONAL_SHRINKAGE_DB.items():
        result[mat_id] = {
            "flow_typical": data.shrinkage_flow_typical,
            "transverse_typical": data.shrinkage_transverse_typical,
            "anisotropy_ratio": data.anisotropy_ratio,
            "filler_type": data.filler_type.value,
            "filler_content_pct": data.filler_content_pct,
            "post_shrinkage_7d": data.post_shrinkage_7d,
        }
    return result


def calculate_shrinkage_with_process(
    material_id: str,
    direction: ShrinkageDirection = ShrinkageDirection.FLOW,
    melt_temp_c: Optional[float] = None,
    mold_temp_c: Optional[float] = None,
    holding_pressure_bar: Optional[float] = None,
    holding_time_s: Optional[float] = None,
    wall_thickness_mm: Optional[float] = None,
    injection_speed_mm_s: Optional[float] = None,
) -> Dict[str, Any]:
    """
    Oblicz skurcz z uwzględnieniem parametrów procesu.
    
    Args:
        material_id: ID materiału
        direction: Kierunek skurczu
        melt_temp_c: Temperatura stopu (opcjonalna korekta)
        mold_temp_c: Temperatura formy
        holding_pressure_bar: Ciśnienie docisku
        holding_time_s: Czas docisku
        wall_thickness_mm: Grubość ścianki
        injection_speed_mm_s: Prędkość wtrysku
    
    Returns:
        Dict z obliczonym skurczem i korektami
    """
    material = material_id.upper()
    shrinkage_data = get_directional_shrinkage(material)
    
    if not shrinkage_data:
        return {"error": f"Unknown material: {material}"}
    
    # Bazowy skurcz
    if direction == ShrinkageDirection.FLOW:
        base_shrinkage = shrinkage_data.shrinkage_flow_typical
    elif direction == ShrinkageDirection.TRANSVERSE:
        base_shrinkage = shrinkage_data.shrinkage_transverse_typical
    else:
        # Izotropowy - średnia
        base_shrinkage = (shrinkage_data.shrinkage_flow_typical + 
                         shrinkage_data.shrinkage_transverse_typical) / 2
    
    # Pobierz współczynniki
    factors = SHRINKAGE_FACTORS.get(material)
    
    corrections = []
    total_correction = 0
    
    if factors:
        # Korekta temperatury stopu (vs typowe 240°C dla PA66, 230°C dla PP, itp.)
        ref_melt_temps = {"PP": 230, "PA66": 280, "PA6": 260, "PC": 300, "ABS": 240, "POM": 200}
        ref_temp = ref_melt_temps.get(material, 250)
        
        if melt_temp_c:
            delta = (melt_temp_c - ref_temp) / 10
            correction = delta * factors.melt_temp_factor
            corrections.append(f"Temp stopu: {correction:+.3f}%")
            total_correction += correction
        
        # Korekta temperatury formy
        ref_mold_temps = {"PP": 40, "PA66": 80, "PA6": 70, "PC": 80, "ABS": 60, "POM": 80}
        ref_mold = ref_mold_temps.get(material, 60)
        
        if mold_temp_c:
            delta = (mold_temp_c - ref_mold) / 10
            correction = delta * factors.mold_temp_factor
            corrections.append(f"Temp formy: {correction:+.3f}%")
            total_correction += correction
        
        # Korekta ciśnienia docisku
        if holding_pressure_bar:
            delta = (holding_pressure_bar - 500) / 100  # vs 500 bar ref
            correction = delta * factors.holding_pressure_factor
            corrections.append(f"Ciśnienie docisku: {correction:+.3f}%")
            total_correction += correction
        
        # Korekta grubości ścianki
        if wall_thickness_mm:
            delta = wall_thickness_mm - 2.5  # vs 2.5mm ref
            correction = delta * factors.wall_thickness_factor
            corrections.append(f"Grubość ścianki: {correction:+.3f}%")
            total_correction += correction
    
    final_shrinkage = base_shrinkage + total_correction
    final_shrinkage = max(0.1, final_shrinkage)  # Min 0.1%
    
    return {
        "material_id": material,
        "direction": direction.value,
        "base_shrinkage_pct": base_shrinkage,
        "corrections": corrections,
        "total_correction_pct": round(total_correction, 4),
        "final_shrinkage_pct": round(final_shrinkage, 3),
        "shrinkage_range_pct": [
            shrinkage_data.shrinkage_flow_min if direction == ShrinkageDirection.FLOW 
            else shrinkage_data.shrinkage_transverse_min,
            shrinkage_data.shrinkage_flow_max if direction == ShrinkageDirection.FLOW 
            else shrinkage_data.shrinkage_transverse_max,
        ],
        "anisotropy_ratio": shrinkage_data.anisotropy_ratio,
        "post_shrinkage_7d_pct": shrinkage_data.post_shrinkage_7d,
    }


def calculate_mold_dimension(
    part_dimension_mm: float,
    material_id: str,
    direction: ShrinkageDirection = ShrinkageDirection.FLOW,
    shrinkage_override_pct: Optional[float] = None,
    safety_factor: float = 1.0,
) -> ShrinkageCompensation:
    """
    Oblicz wymiar formy z kompensacją skurczu.
    
    Args:
        part_dimension_mm: Wymiar nominalny detalu
        material_id: ID materiału
        direction: Kierunek skurczu
        shrinkage_override_pct: Nadpisanie wartości skurczu
        safety_factor: Współczynnik bezpieczeństwa (1.0 = brak korekty)
    
    Returns:
        ShrinkageCompensation
    """
    material = material_id.upper()
    shrinkage_data = get_directional_shrinkage(material)
    
    if shrinkage_override_pct is not None:
        shrinkage = shrinkage_override_pct
    elif shrinkage_data:
        if direction == ShrinkageDirection.FLOW:
            shrinkage = shrinkage_data.shrinkage_flow_typical
        else:
            shrinkage = shrinkage_data.shrinkage_transverse_typical
    else:
        shrinkage = 1.0  # Domyślnie 1%
    
    # Wymiar formy = wymiar detalu / (1 - skurcz/100)
    mold_dimension = part_dimension_mm / (1 - shrinkage / 100)
    
    # Z współczynnikiem bezpieczeństwa
    final_mold = mold_dimension * safety_factor
    
    return ShrinkageCompensation(
        material_id=material,
        part_dimension_mm=part_dimension_mm,
        direction=direction,
        shrinkage_pct=shrinkage,
        mold_dimension_mm=round(mold_dimension, 4),
        safety_factor=safety_factor,
        final_mold_dimension_mm=round(final_mold, 4),
    )


def get_din_tolerance(
    dimension_mm: float,
    grade: ToleranceGrade = ToleranceGrade.GRADE_3,
) -> Optional[float]:
    """Pobierz tolerancję wg DIN 16901."""
    for (min_dim, max_dim), tolerances in DIN_16901_TOLERANCES.items():
        if min_dim <= dimension_mm < max_dim:
            return tolerances.get(grade)
    return None


def calculate_tolerance(
    nominal_dimension_mm: float,
    material_id: str,
    direction: ShrinkageDirection = ShrinkageDirection.FLOW,
    grade: ToleranceGrade = ToleranceGrade.GRADE_3,
) -> ToleranceCalculation:
    """
    Oblicz tolerancję wymiarową dla wypraski.
    
    Args:
        nominal_dimension_mm: Wymiar nominalny detalu
        material_id: ID materiału
        direction: Kierunek skurczu
        grade: Klasa tolerancji DIN 16901
    
    Returns:
        ToleranceCalculation
    """
    material = material_id.upper()
    shrinkage_data = get_directional_shrinkage(material)
    
    if shrinkage_data:
        shrinkage = (shrinkage_data.shrinkage_flow_typical 
                    if direction == ShrinkageDirection.FLOW 
                    else shrinkage_data.shrinkage_transverse_typical)
    else:
        shrinkage = 1.0
    
    mold_dim = nominal_dimension_mm / (1 - shrinkage / 100)
    tolerance = get_din_tolerance(nominal_dimension_mm, grade) or 0.5
    
    notes = []
    if shrinkage_data and shrinkage_data.anisotropy_ratio > 1.5:
        notes.append(f"UWAGA: Wysoka anizotropia ({shrinkage_data.anisotropy_ratio:.1f}x)")
    if shrinkage_data and shrinkage_data.post_shrinkage_7d > 0.1:
        notes.append(f"Post-shrinkage może dodać {shrinkage_data.post_shrinkage_7d}%")
    
    return ToleranceCalculation(
        nominal_dimension_mm=nominal_dimension_mm,
        shrinkage_pct=shrinkage,
        mold_dimension_mm=round(mold_dim, 4),
        tolerance_grade=grade,
        tolerance_mm=tolerance,
        min_dimension_mm=round(nominal_dimension_mm - tolerance/2, 4),
        max_dimension_mm=round(nominal_dimension_mm + tolerance/2, 4),
        notes=notes,
    )


def get_anisotropic_materials() -> List[str]:
    """Pobierz listę materiałów z wysoką anizotropią (ratio > 1.5)."""
    return [
        mat_id for mat_id, data in DIRECTIONAL_SHRINKAGE_DB.items()
        if data.anisotropy_ratio > 1.5
    ]


def get_shrinkage_comparison(
    material_ids: List[str],
) -> Dict[str, Any]:
    """Porównaj skurcz dla kilku materiałów."""
    comparison = []
    for mat_id in material_ids:
        data = get_directional_shrinkage(mat_id.upper())
        if data:
            comparison.append({
                "material_id": mat_id.upper(),
                "flow_pct": data.shrinkage_flow_typical,
                "transverse_pct": data.shrinkage_transverse_typical,
                "anisotropy": data.anisotropy_ratio,
                "post_shrinkage_7d": data.post_shrinkage_7d,
                "filler": f"{data.filler_type.value} {data.filler_content_pct}%" if data.filler_content_pct > 0 else "none",
            })
    
    return {
        "materials": comparison,
        "lowest_shrinkage": min(comparison, key=lambda x: x["flow_pct"])["material_id"] if comparison else None,
        "most_anisotropic": max(comparison, key=lambda x: x["anisotropy"])["material_id"] if comparison else None,
    }


# =============================================================================
# EKSPORT DO DICT
# =============================================================================

def directional_shrinkage_to_dict(data: DirectionalShrinkage) -> Dict[str, Any]:
    """Konwertuj DirectionalShrinkage do słownika."""
    return {
        "material_id": data.material_id,
        "filler_type": data.filler_type.value,
        "filler_content_pct": data.filler_content_pct,
        "shrinkage_flow": {
            "min": data.shrinkage_flow_min,
            "max": data.shrinkage_flow_max,
            "typical": data.shrinkage_flow_typical,
        },
        "shrinkage_transverse": {
            "min": data.shrinkage_transverse_min,
            "max": data.shrinkage_transverse_max,
            "typical": data.shrinkage_transverse_typical,
        },
        "anisotropy_ratio": data.anisotropy_ratio,
        "post_shrinkage": {
            "24h": data.post_shrinkage_24h,
            "7d": data.post_shrinkage_7d,
        },
        "notes": data.notes,
    }


def shrinkage_compensation_to_dict(comp: ShrinkageCompensation) -> Dict[str, Any]:
    """Konwertuj ShrinkageCompensation do słownika."""
    return {
        "material_id": comp.material_id,
        "part_dimension_mm": comp.part_dimension_mm,
        "direction": comp.direction.value,
        "shrinkage_pct": comp.shrinkage_pct,
        "mold_dimension_mm": comp.mold_dimension_mm,
        "safety_factor": comp.safety_factor,
        "final_mold_dimension_mm": comp.final_mold_dimension_mm,
    }


def tolerance_calculation_to_dict(calc: ToleranceCalculation) -> Dict[str, Any]:
    """Konwertuj ToleranceCalculation do słownika."""
    return {
        "nominal_dimension_mm": calc.nominal_dimension_mm,
        "shrinkage_pct": calc.shrinkage_pct,
        "mold_dimension_mm": calc.mold_dimension_mm,
        "tolerance_grade": calc.tolerance_grade.value,
        "tolerance_mm": calc.tolerance_mm,
        "dimension_range_mm": [calc.min_dimension_mm, calc.max_dimension_mm],
        "notes": calc.notes,
    }
