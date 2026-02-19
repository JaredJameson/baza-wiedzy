"""
ARGUS v4.2 - Gate Seal & Cooling Study Module
Optymalizacja czasu docisku i chłodzenia.

Zawiera:
- Gate Seal Study (zamrożenie przewężki)
- Cooling Time Optimization
- Metodologia badań
- Interpretacja wyników
"""

from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum
import math


# =============================================================================
# ENUMERACJE
# =============================================================================

class StudyType(str, Enum):
    """Typ badania."""
    GATE_SEAL = "gate_seal"
    COOLING_TIME = "cooling_time"
    COMBINED = "combined"


class GateSealStatus(str, Enum):
    """Status zamrożenia przewężki."""
    NOT_SEALED = "not_sealed"  # Przewężka otwarta
    PARTIALLY_SEALED = "partially_sealed"  # Częściowo zamrożona
    FULLY_SEALED = "fully_sealed"  # W pełni zamrożona
    OVER_PACKED = "over_packed"  # Nadmierne upakowanie


class CoolingStatus(str, Enum):
    """Status chłodzenia."""
    UNDER_COOLED = "under_cooled"  # Niedostateczne chłodzenie
    OPTIMAL = "optimal"  # Optymalne
    OVER_COOLED = "over_cooled"  # Zbyt długie (strata czasu)


# =============================================================================
# DATACLASSES
# =============================================================================

@dataclass
class GateSealPoint:
    """Punkt danych z badania gate seal."""
    holding_time_s: float
    part_weight_g: float
    cushion_mm: float
    peak_pressure_bar: float
    notes: str = ""


@dataclass
class GateSealResult:
    """Wynik badania gate seal."""
    material_id: str
    gate_type: str
    gate_diameter_mm: float
    wall_thickness_mm: float
    
    # Wyniki
    data_points: List[GateSealPoint]
    seal_time_s: float  # Czas zamrożenia przewężki
    optimal_holding_time_s: float  # Optymalny czas docisku (seal + 10%)
    
    # Analiza
    weight_plateau_g: float  # Waga przy plateau
    weight_variation_pct: float  # Zmienność wagi
    status: GateSealStatus
    
    # Rekomendacje
    recommendations: List[str]
    warnings: List[str]


@dataclass
class CoolingPoint:
    """Punkt danych z badania cooling."""
    cooling_time_s: float
    part_temp_c: float
    dimension_mm: float
    warpage_mm: float
    notes: str = ""


@dataclass
class CoolingResult:
    """Wynik badania cooling time."""
    material_id: str
    wall_thickness_mm: float
    mold_temp_c: float
    
    # Wyniki
    data_points: List[CoolingPoint]
    min_cooling_time_s: float  # Minimalny czas dla wyrzutu
    optimal_cooling_time_s: float  # Optymalny czas
    
    # Analiza
    ejection_temp_c: float  # Temperatura wyrzutu
    dimensional_stability: bool
    status: CoolingStatus
    
    # Rekomendacje
    recommendations: List[str]


@dataclass
class StudyProcedure:
    """Procedura przeprowadzenia badania."""
    study_type: StudyType
    steps: List[Dict[str, Any]]
    parameters_to_vary: List[str]
    measurements_required: List[str]
    equipment_needed: List[str]
    estimated_time_min: int
    sample_size: int


# =============================================================================
# WSPÓŁCZYNNIKI ZAMROŻENIA PRZEWĘŻKI
# =============================================================================

# Czas zamrożenia przewężki [s] per mm średnicy dla różnych materiałów
GATE_FREEZE_COEFFICIENTS: Dict[str, float] = {
    "ABS": 2.5,
    "PC": 3.0,
    "PC_ABS": 2.8,
    "PA6": 2.2,
    "PA66": 2.4,
    "PA6_GF30": 2.0,
    "PA66_GF30": 2.2,
    "PP": 2.0,
    "PE_HD": 1.8,
    "POM": 2.3,
    "PBT": 2.5,
    "PMMA": 2.8,
    "PS": 2.2,
    "TPU": 3.5,
}

# Współczynniki dla typu przewężki
GATE_TYPE_FACTORS: Dict[str, float] = {
    "pin": 1.0,
    "edge": 1.2,
    "fan": 1.3,
    "tab": 1.1,
    "submarine": 0.9,
    "hot_tip": 0.8,
    "valve": 0.7,
}

# Współczynniki chłodzenia [s/mm²]
COOLING_COEFFICIENTS: Dict[str, float] = {
    "ABS": 1.5,
    "PC": 2.0,
    "PC_ABS": 1.8,
    "PA6": 1.6,
    "PA66": 1.7,
    "PA66_GF30": 1.4,
    "PP": 1.2,
    "PE_HD": 1.0,
    "POM": 1.5,
    "PBT": 1.6,
    "PMMA": 1.8,
    "PS": 1.3,
    "TPU": 2.5,
}

# Temperatura wyrzutu [°C]
EJECTION_TEMPERATURES: Dict[str, int] = {
    "ABS": 80,
    "PC": 100,
    "PC_ABS": 90,
    "PA6": 90,
    "PA66": 100,
    "PA66_GF30": 110,
    "PP": 70,
    "PE_HD": 60,
    "POM": 90,
    "PBT": 90,
    "PMMA": 85,
    "PS": 70,
    "TPU": 60,
}


# =============================================================================
# FUNKCJE - GATE SEAL STUDY
# =============================================================================

def estimate_gate_seal_time(
    material_id: str,
    gate_diameter_mm: float,
    gate_type: str = "pin",
    wall_thickness_mm: float = 2.0,
    mold_temp_c: float = 60,
) -> Dict[str, Any]:
    """
    Oszacuj czas zamrożenia przewężki.
    
    Args:
        material_id: ID materiału
        gate_diameter_mm: Średnica przewężki [mm]
        gate_type: Typ przewężki
        wall_thickness_mm: Grubość ścianki przy przewężce [mm]
        mold_temp_c: Temperatura formy [°C]
    
    Returns:
        Dict z oszacowaniem
    """
    material = material_id.upper()
    
    # Bazowy współczynnik
    base_coef = GATE_FREEZE_COEFFICIENTS.get(material, 2.5)
    gate_factor = GATE_TYPE_FACTORS.get(gate_type.lower(), 1.0)
    
    # Korekta na temperaturę formy (wyższa temp = dłuższy czas)
    temp_factor = 1 + (mold_temp_c - 60) * 0.01
    
    # Korekta na grubość ścianki
    thickness_factor = 1 + (wall_thickness_mm - 2.0) * 0.1
    
    # Oblicz czas zamrożenia
    seal_time = base_coef * gate_diameter_mm * gate_factor * temp_factor * thickness_factor
    
    # Optymalny czas docisku = seal time + 10-15%
    optimal_holding = seal_time * 1.15
    
    # Zakres do testowania
    test_range = [
        round(seal_time * 0.5, 1),  # Start
        round(seal_time * 0.7, 1),
        round(seal_time * 0.85, 1),
        round(seal_time, 1),
        round(seal_time * 1.15, 1),
        round(seal_time * 1.3, 1),  # End
    ]
    
    return {
        "material_id": material,
        "gate_diameter_mm": gate_diameter_mm,
        "gate_type": gate_type,
        "estimated_seal_time_s": round(seal_time, 1),
        "recommended_holding_time_s": round(optimal_holding, 1),
        "test_range_s": test_range,
        "factors": {
            "base_coefficient": base_coef,
            "gate_factor": gate_factor,
            "temp_factor": round(temp_factor, 2),
            "thickness_factor": round(thickness_factor, 2),
        },
        "notes": [
            "Wykonaj badanie z wagą części",
            "Gate seal = gdy waga się stabilizuje",
            "Zalecany holding = seal + 10-15%",
        ],
    }


def get_gate_seal_procedure(
    material_id: str,
    estimated_seal_time_s: float,
) -> StudyProcedure:
    """
    Pobierz procedurę badania gate seal.
    """
    test_times = [
        round(estimated_seal_time_s * f, 1)
        for f in [0.4, 0.6, 0.8, 1.0, 1.2, 1.4, 1.6]
    ]
    
    steps = [
        {
            "step": 1,
            "action": "Ustaw stabilne warunki procesu",
            "details": "Pełne wypełnienie, standardowe ciśnienie docisku",
        },
        {
            "step": 2,
            "action": "Przygotuj wagę precyzyjną",
            "details": "Dokładność min. 0.01g",
        },
        {
            "step": 3,
            "action": f"Wykonaj serie z czasami: {test_times}",
            "details": "5 próbek dla każdego czasu",
        },
        {
            "step": 4,
            "action": "Waż każdą próbkę",
            "details": "Zapisz wagę i odchylenie",
        },
        {
            "step": 5,
            "action": "Zapisz poduszkę i ciśnienie",
            "details": "Dla każdego ustawienia",
        },
        {
            "step": 6,
            "action": "Wykreśl krzywą wagi vs czas",
            "details": "Znajdź punkt plateau",
        },
        {
            "step": 7,
            "action": "Określ seal time",
            "details": "Gdzie waga przestaje rosnąć",
        },
    ]
    
    return StudyProcedure(
        study_type=StudyType.GATE_SEAL,
        steps=steps,
        parameters_to_vary=["holding_time"],
        measurements_required=[
            "Waga części [g]",
            "Poduszka [mm]",
            "Ciśnienie max [bar]",
            "Czas cyklu [s]",
        ],
        equipment_needed=[
            "Waga precyzyjna (0.01g)",
            "Stoper lub zapis maszyny",
            "Arkusz danych",
        ],
        estimated_time_min=60,
        sample_size=35,  # 7 ustawień x 5 próbek
    )


def analyze_gate_seal_data(
    data_points: List[Dict[str, float]],
) -> Dict[str, Any]:
    """
    Analizuj dane z badania gate seal.
    
    Args:
        data_points: Lista {holding_time_s, weight_g, cushion_mm}
    
    Returns:
        Dict z analizą
    """
    if len(data_points) < 3:
        return {"error": "Potrzeba minimum 3 punktów danych"}
    
    # Sortuj po czasie
    sorted_data = sorted(data_points, key=lambda x: x["holding_time_s"])
    
    # Znajdź plateau (gdzie przyrost wagi < 0.5%)
    seal_time = None
    plateau_weight = sorted_data[-1]["weight_g"]
    
    for i in range(1, len(sorted_data)):
        prev_weight = sorted_data[i-1]["weight_g"]
        curr_weight = sorted_data[i]["weight_g"]
        
        weight_change_pct = abs(curr_weight - prev_weight) / prev_weight * 100
        
        if weight_change_pct < 0.5 and seal_time is None:
            seal_time = sorted_data[i-1]["holding_time_s"]
            plateau_weight = curr_weight
    
    if seal_time is None:
        seal_time = sorted_data[-2]["holding_time_s"]  # Przedostatni punkt
    
    # Oblicz zmienność
    weights = [p["weight_g"] for p in sorted_data]
    avg_weight = sum(weights) / len(weights)
    variation = max(weights) - min(weights)
    variation_pct = (variation / avg_weight) * 100
    
    # Status
    if seal_time and plateau_weight:
        status = GateSealStatus.FULLY_SEALED.value
    else:
        status = GateSealStatus.PARTIALLY_SEALED.value
    
    # Optymalny czas
    optimal_time = seal_time * 1.15 if seal_time else sorted_data[-1]["holding_time_s"]
    
    return {
        "seal_time_s": round(seal_time, 1) if seal_time else None,
        "optimal_holding_time_s": round(optimal_time, 1),
        "plateau_weight_g": round(plateau_weight, 2),
        "weight_variation_pct": round(variation_pct, 2),
        "status": status,
        "data_points_count": len(data_points),
        "recommendations": [
            f"Ustaw czas docisku na {round(optimal_time, 1)}s",
            f"Oczekiwana waga: {round(plateau_weight, 2)}g ± 0.5%",
        ],
    }


# =============================================================================
# FUNKCJE - COOLING TIME STUDY
# =============================================================================

def estimate_cooling_time(
    material_id: str,
    wall_thickness_mm: float,
    mold_temp_c: float = 60,
    melt_temp_c: float = 250,
) -> Dict[str, Any]:
    """
    Oszacuj czas chłodzenia.
    
    Używa uproszczonego wzoru:
    t_cooling = (s²/α) * ln(8/π² * (T_melt - T_mold)/(T_eject - T_mold))
    
    gdzie α = dyfuzyjność termiczna
    """
    material = material_id.upper()
    
    # Pobierz współczynniki
    cooling_coef = COOLING_COEFFICIENTS.get(material, 1.5)
    eject_temp = EJECTION_TEMPERATURES.get(material, 80)
    
    # Uproszczone obliczenie
    # t = k * s² * ln((T_melt - T_mold) / (T_eject - T_mold))
    temp_ratio = (melt_temp_c - mold_temp_c) / max(1, eject_temp - mold_temp_c)
    log_term = math.log(temp_ratio) if temp_ratio > 1 else 1
    
    base_cooling = cooling_coef * (wall_thickness_mm ** 2) * log_term
    
    # Minimum praktyczne
    min_cooling = max(5, base_cooling * 0.8)
    optimal_cooling = base_cooling
    
    # Zakres do testowania
    test_range = [
        round(min_cooling * 0.8, 1),
        round(min_cooling, 1),
        round(optimal_cooling * 0.9, 1),
        round(optimal_cooling, 1),
        round(optimal_cooling * 1.1, 1),
        round(optimal_cooling * 1.25, 1),
    ]
    
    return {
        "material_id": material,
        "wall_thickness_mm": wall_thickness_mm,
        "mold_temp_c": mold_temp_c,
        "melt_temp_c": melt_temp_c,
        "ejection_temp_c": eject_temp,
        "estimated_cooling_time_s": round(optimal_cooling, 1),
        "minimum_cooling_time_s": round(min_cooling, 1),
        "test_range_s": test_range,
        "notes": [
            "Sprawdź temperaturę części po wyrzucie",
            "Monitoruj odkształcenia i wymiary",
            "Zbyt krótki czas = deformacje przy wyrzucie",
        ],
    }


def get_cooling_study_procedure(
    material_id: str,
    estimated_cooling_time_s: float,
) -> StudyProcedure:
    """
    Pobierz procedurę badania cooling time.
    """
    test_times = [
        round(estimated_cooling_time_s * f, 1)
        for f in [0.6, 0.8, 0.9, 1.0, 1.1, 1.2]
    ]
    
    steps = [
        {
            "step": 1,
            "action": "Ustaw stabilne warunki procesu",
            "details": "Gate seal już zoptymalizowany",
        },
        {
            "step": 2,
            "action": "Przygotuj pirometr i suwmiarkę",
            "details": "Do pomiaru temp i wymiarów",
        },
        {
            "step": 3,
            "action": f"Wykonaj serie z czasami: {test_times}",
            "details": "5 próbek dla każdego czasu",
        },
        {
            "step": 4,
            "action": "Zmierz temperaturę części",
            "details": "Natychmiast po wyrzucie",
        },
        {
            "step": 5,
            "action": "Zmierz wymiary krytyczne",
            "details": "Po ustabilizowaniu (24h)",
        },
        {
            "step": 6,
            "action": "Oceń odkształcenia",
            "details": "Wizualnie i wymiarowo",
        },
        {
            "step": 7,
            "action": "Określ minimum cooling",
            "details": "Brak deformacji, wymiary OK",
        },
    ]
    
    return StudyProcedure(
        study_type=StudyType.COOLING_TIME,
        steps=steps,
        parameters_to_vary=["cooling_time"],
        measurements_required=[
            "Temperatura części po wyrzucie [°C]",
            "Wymiary krytyczne [mm]",
            "Odkształcenie/warpage [mm]",
            "Czas cyklu [s]",
        ],
        equipment_needed=[
            "Pirometr bezdotykowy",
            "Suwmiarka/mikrometer",
            "Płyta pomiarowa",
            "Stoper",
        ],
        estimated_time_min=45,
        sample_size=30,  # 6 ustawień x 5 próbek
    )


def analyze_cooling_data(
    data_points: List[Dict[str, float]],
    target_dimension_mm: float,
    tolerance_mm: float = 0.1,
) -> Dict[str, Any]:
    """
    Analizuj dane z badania cooling.
    
    Args:
        data_points: Lista {cooling_time_s, temp_c, dimension_mm, warpage_mm}
        target_dimension_mm: Wymiar docelowy
        tolerance_mm: Tolerancja
    
    Returns:
        Dict z analizą
    """
    if len(data_points) < 3:
        return {"error": "Potrzeba minimum 3 punktów danych"}
    
    sorted_data = sorted(data_points, key=lambda x: x["cooling_time_s"])
    
    # Znajdź minimalny czas gdzie:
    # - temp < temp wyrzutu
    # - wymiar w tolerancji
    # - warpage akceptowalny
    
    min_acceptable_time = None
    optimal_time = None
    
    for point in sorted_data:
        # Sprawdź kryteria
        in_tolerance = abs(point["dimension_mm"] - target_dimension_mm) <= tolerance_mm
        low_warpage = point.get("warpage_mm", 0) <= 0.5
        
        if in_tolerance and low_warpage:
            if min_acceptable_time is None:
                min_acceptable_time = point["cooling_time_s"]
            optimal_time = point["cooling_time_s"]
    
    if min_acceptable_time is None:
        min_acceptable_time = sorted_data[-1]["cooling_time_s"]
        optimal_time = min_acceptable_time
        status = CoolingStatus.UNDER_COOLED.value
        recommendations = ["Zwiększ czas chłodzenia", "Obniż temperaturę formy"]
    else:
        status = CoolingStatus.OPTIMAL.value
        recommendations = [
            f"Ustaw czas chłodzenia na {round(min_acceptable_time, 1)}s",
            f"Margines bezpieczeństwa: +{round(optimal_time - min_acceptable_time, 1)}s",
        ]
    
    return {
        "minimum_cooling_time_s": round(min_acceptable_time, 1),
        "optimal_cooling_time_s": round(optimal_time, 1) if optimal_time else None,
        "status": status,
        "data_points_count": len(data_points),
        "target_dimension_mm": target_dimension_mm,
        "tolerance_mm": tolerance_mm,
        "recommendations": recommendations,
    }


# =============================================================================
# FUNKCJE - COMBINED OPTIMIZATION
# =============================================================================

def optimize_cycle_time(
    material_id: str,
    gate_diameter_mm: float,
    wall_thickness_mm: float,
    gate_type: str = "pin",
    mold_temp_c: float = 60,
    melt_temp_c: float = 250,
) -> Dict[str, Any]:
    """
    Optymalizacja całego czasu cyklu.
    
    Łączy gate seal i cooling time.
    """
    material = material_id.upper()
    
    # Gate seal
    gate_seal = estimate_gate_seal_time(
        material, gate_diameter_mm, gate_type, wall_thickness_mm, mold_temp_c
    )
    
    # Cooling
    cooling = estimate_cooling_time(
        material, wall_thickness_mm, mold_temp_c, melt_temp_c
    )
    
    # Całkowity czas cyklu
    holding_time = gate_seal["recommended_holding_time_s"]
    cooling_time = cooling["estimated_cooling_time_s"]
    
    # Szacowany czas cyklu (holding + cooling + open/close + inject)
    injection_time = 2.0  # Szacunek
    machine_movements = 3.0  # Open, close, eject
    
    total_cycle = holding_time + cooling_time + injection_time + machine_movements
    
    # Potencjał optymalizacji
    min_holding = gate_seal["estimated_seal_time_s"] * 1.05
    min_cooling = cooling["minimum_cooling_time_s"]
    min_cycle = min_holding + min_cooling + injection_time + machine_movements
    
    savings_s = total_cycle - min_cycle
    savings_pct = (savings_s / total_cycle) * 100 if total_cycle > 0 else 0
    
    return {
        "material_id": material,
        "estimated_cycle_time_s": round(total_cycle, 1),
        "breakdown": {
            "holding_time_s": round(holding_time, 1),
            "cooling_time_s": round(cooling_time, 1),
            "injection_time_s": injection_time,
            "machine_movements_s": machine_movements,
        },
        "optimization_potential": {
            "minimum_cycle_s": round(min_cycle, 1),
            "potential_savings_s": round(savings_s, 1),
            "potential_savings_pct": round(savings_pct, 1),
        },
        "recommendations": [
            "Przeprowadź gate seal study dla dokładnego holding time",
            "Przeprowadź cooling study dla minimalnego cooling time",
            f"Potencjalna redukcja cyklu: {round(savings_pct, 1)}%",
        ],
        "gate_seal_details": gate_seal,
        "cooling_details": cooling,
    }


def get_combined_study_procedure() -> StudyProcedure:
    """Procedura kombinowanego badania gate seal + cooling."""
    steps = [
        {"step": 1, "action": "Faza 1: Gate Seal Study", "duration_min": 60},
        {"step": 2, "action": "Analiza gate seal - określ holding time", "duration_min": 15},
        {"step": 3, "action": "Faza 2: Cooling Study", "duration_min": 45},
        {"step": 4, "action": "Analiza cooling - określ min cooling", "duration_min": 15},
        {"step": 5, "action": "Walidacja - 20 cykli z optymalnymi parametrami", "duration_min": 20},
        {"step": 6, "action": "Pomiary SPC - waga, wymiary", "duration_min": 15},
    ]
    
    return StudyProcedure(
        study_type=StudyType.COMBINED,
        steps=steps,
        parameters_to_vary=["holding_time", "cooling_time"],
        measurements_required=[
            "Waga części [g]",
            "Poduszka [mm]",
            "Temperatura wyrzutu [°C]",
            "Wymiary krytyczne [mm]",
            "Czas cyklu [s]",
        ],
        equipment_needed=[
            "Waga precyzyjna",
            "Pirometr",
            "Suwmiarka",
            "Arkusz danych",
        ],
        estimated_time_min=170,
        sample_size=65,
    )


# =============================================================================
# EKSPORT DO DICT
# =============================================================================

def study_procedure_to_dict(proc: StudyProcedure) -> Dict[str, Any]:
    """Konwertuj StudyProcedure do słownika."""
    return {
        "study_type": proc.study_type.value,
        "steps": proc.steps,
        "parameters_to_vary": proc.parameters_to_vary,
        "measurements_required": proc.measurements_required,
        "equipment_needed": proc.equipment_needed,
        "estimated_time_min": proc.estimated_time_min,
        "sample_size": proc.sample_size,
    }
