"""
Dosing and Decompression Calculations Module

Comprehensive calculations for:
- Screw peripheral speed (prędkość obwodowa ślimaka)
- Dosing time optimization (czas dozowania)
- Back pressure settings (przeciwciśnienie)
- Decompression parameters (dekompresja)
- Screw load monitoring (obciążenie ślimaka)
- Screw torque analysis (moment obrotowy)

Based on Scientific Molding principles and machine-specific knowledge.
"""

from dataclasses import dataclass
from enum import Enum
from typing import Optional
import math


class MaterialType(str, Enum):
    """Material types for dosing parameters."""
    PS = "PS"
    ABS = "ABS"
    SAN = "SAN"
    PMMA = "PMMA"
    PC = "PC"
    PC_ABS = "PC_ABS"
    PA = "PA"
    PA_GF = "PA_GF"
    POM = "POM"
    PBT = "PBT"
    PET = "PET"
    PP = "PP"
    PE = "PE"
    TPE = "TPE"
    TPU = "TPU"
    PVC = "PVC"
    PEEK = "PEEK"
    PPS = "PPS"
    LCP = "LCP"


@dataclass
class PeripheralSpeedRange:
    """Optimal peripheral speed range for material [m/s]."""
    min_speed: float
    max_speed: float
    recommended: float
    notes: str


@dataclass
class DecompressionParams:
    """Decompression parameters for material."""
    stroke_mm_min: float
    stroke_mm_max: float
    speed_mm_s_min: float
    speed_mm_s_max: float
    notes: str


@dataclass
class ScrewLoadRange:
    """Typical screw load range for material [%]."""
    min_load: float
    max_load: float
    optimal_min: float
    optimal_max: float
    notes: str


# Material reference tables based on industry knowledge
PERIPHERAL_SPEED_TABLE: dict[str, PeripheralSpeedRange] = {
    "PS": PeripheralSpeedRange(0.3, 0.6, 0.45, "Standardowe ustawienia"),
    "ABS": PeripheralSpeedRange(0.2, 0.5, 0.35, "Unikać przegrzania"),
    "SAN": PeripheralSpeedRange(0.2, 0.5, 0.35, "Podobnie do ABS"),
    "PMMA": PeripheralSpeedRange(0.1, 0.3, 0.2, "Wrażliwy na ścinanie"),
    "PC": PeripheralSpeedRange(0.05, 0.2, 0.12, "Bardzo wrażliwy termicznie"),
    "PC_ABS": PeripheralSpeedRange(0.1, 0.25, 0.18, "Kompromis PC/ABS"),
    "PA": PeripheralSpeedRange(0.3, 1.0, 0.6, "Toleruje wysokie prędkości"),
    "PA_GF": PeripheralSpeedRange(0.2, 0.5, 0.35, "Włókno szklane - ograniczenie"),
    "POM": PeripheralSpeedRange(0.1, 0.3, 0.2, "Ryzyko degradacji formaldehydu"),
    "PBT": PeripheralSpeedRange(0.15, 0.4, 0.25, "Wrażliwy na wilgoć"),
    "PET": PeripheralSpeedRange(0.1, 0.3, 0.2, "Kontrola IV"),
    "PP": PeripheralSpeedRange(0.3, 0.8, 0.5, "Elastyczne ustawienia"),
    "PE": PeripheralSpeedRange(0.3, 0.8, 0.5, "Podobnie do PP"),
    "TPE": PeripheralSpeedRange(0.1, 0.4, 0.25, "Zależne od twardości"),
    "TPU": PeripheralSpeedRange(0.1, 0.3, 0.2, "Niska prędkość zalecana"),
    "PVC": PeripheralSpeedRange(0.05, 0.15, 0.1, "Bardzo wrażliwy - degradacja HCl"),
    "PEEK": PeripheralSpeedRange(0.05, 0.15, 0.1, "Wysokotemperaturowy, ostrożnie"),
    "PPS": PeripheralSpeedRange(0.1, 0.25, 0.18, "Podobnie do PEEK"),
    "LCP": PeripheralSpeedRange(0.2, 0.5, 0.35, "Specyficzne wymagania"),
}

DECOMPRESSION_TABLE: dict[str, DecompressionParams] = {
    "PS": DecompressionParams(2, 5, 20, 50, "Standardowa dekompresja"),
    "ABS": DecompressionParams(2, 5, 20, 50, "Standardowa dekompresja"),
    "SAN": DecompressionParams(2, 5, 20, 50, "Standardowa dekompresja"),
    "PMMA": DecompressionParams(2, 4, 15, 40, "Unikać pęcherzy"),
    "PC": DecompressionParams(1, 3, 10, 30, "Minimalna - ryzyko degradacji"),
    "PC_ABS": DecompressionParams(1, 4, 15, 40, "Ostrożnie"),
    "PA": DecompressionParams(3, 6, 20, 50, "Większa dekompresja OK"),
    "PA_GF": DecompressionParams(2, 5, 20, 50, "Standardowa"),
    "POM": DecompressionParams(0, 2, 5, 20, "MINIMALNA lub BRAK - degradacja!"),
    "PBT": DecompressionParams(1, 3, 10, 30, "Mała dekompresja"),
    "PET": DecompressionParams(0, 2, 5, 20, "Bardzo mała - IV drop"),
    "PP": DecompressionParams(3, 6, 20, 50, "Standardowa do większej"),
    "PE": DecompressionParams(3, 6, 20, 50, "Standardowa do większej"),
    "TPE": DecompressionParams(2, 5, 15, 40, "Zależne od typu"),
    "TPU": DecompressionParams(1, 3, 10, 30, "Mała - ryzyko pęcherzy"),
    "PVC": DecompressionParams(0, 2, 5, 15, "MINIMALNA - degradacja HCl"),
    "PEEK": DecompressionParams(1, 3, 10, 30, "Mała dekompresja"),
    "PPS": DecompressionParams(1, 3, 10, 30, "Mała dekompresja"),
    "LCP": DecompressionParams(2, 4, 15, 40, "Standardowa"),
}

SCREW_LOAD_TABLE: dict[str, ScrewLoadRange] = {
    "PS": ScrewLoadRange(15, 50, 25, 40, "Łatwy do plastyfikacji"),
    "ABS": ScrewLoadRange(25, 60, 35, 50, "Średnie obciążenie"),
    "SAN": ScrewLoadRange(25, 60, 35, 50, "Podobnie do ABS"),
    "PMMA": ScrewLoadRange(30, 65, 40, 55, "Wyższe obciążenie"),
    "PC": ScrewLoadRange(50, 80, 55, 70, "Wysokie obciążenie typowe"),
    "PC_ABS": ScrewLoadRange(40, 70, 50, 65, "Pośrednie"),
    "PA": ScrewLoadRange(20, 50, 30, 45, "Niskie obciążenie - niska lepkość"),
    "PA_GF": ScrewLoadRange(40, 75, 50, 65, "Włókno zwiększa obciążenie"),
    "POM": ScrewLoadRange(25, 55, 35, 50, "Średnie obciążenie"),
    "PBT": ScrewLoadRange(30, 60, 40, 55, "Średnie obciążenie"),
    "PET": ScrewLoadRange(35, 70, 45, 60, "Wyższe obciążenie"),
    "PP": ScrewLoadRange(15, 45, 20, 35, "Niskie obciążenie"),
    "PE": ScrewLoadRange(15, 45, 20, 35, "Niskie obciążenie"),
    "TPE": ScrewLoadRange(20, 55, 30, 45, "Zależne od twardości"),
    "TPU": ScrewLoadRange(30, 65, 40, 55, "Średnie do wysokiego"),
    "PVC": ScrewLoadRange(40, 75, 50, 65, "Wysokie obciążenie"),
    "PEEK": ScrewLoadRange(60, 90, 65, 80, "Bardzo wysokie obciążenie"),
    "PPS": ScrewLoadRange(50, 80, 55, 70, "Wysokie obciążenie"),
    "LCP": ScrewLoadRange(30, 60, 40, 55, "Średnie obciążenie"),
}

# Back pressure recommendations (bar specific pressure)
BACK_PRESSURE_TABLE: dict[str, tuple[float, float, str]] = {
    "PS": (50, 100, "Niskie przeciwciśnienie"),
    "ABS": (50, 150, "Standardowe"),
    "SAN": (50, 150, "Standardowe"),
    "PMMA": (80, 150, "Średnie - homogenizacja"),
    "PC": (100, 200, "Wyższe - lepsza homogenizacja"),
    "PC_ABS": (80, 180, "Średnie do wysokiego"),
    "PA": (50, 100, "Niskie - niska lepkość"),
    "PA_GF": (80, 150, "Wyższe dla włókien"),
    "POM": (30, 80, "Niskie - unikać degradacji"),
    "PBT": (50, 120, "Średnie"),
    "PET": (50, 100, "Niskie do średniego"),
    "PP": (30, 100, "Niskie"),
    "PE": (30, 100, "Niskie"),
    "TPE": (30, 100, "Niskie - delikatna struktura"),
    "TPU": (50, 120, "Średnie"),
    "PVC": (80, 150, "Średnie - ale ostrożnie"),
    "PEEK": (100, 200, "Wysokie"),
    "PPS": (100, 180, "Wysokie"),
    "LCP": (50, 120, "Średnie"),
}


@dataclass
class DosingCalculationResult:
    """Result of dosing calculations."""
    # Screw peripheral speed
    peripheral_speed_m_s: float
    peripheral_speed_status: str  # "optimal", "too_low", "too_high"
    recommended_speed_range: tuple[float, float]

    # RPM calculation
    screw_rpm: float
    recommended_rpm_range: tuple[float, float]

    # Dosing time
    dosing_time_s: float
    dosing_time_status: str  # "optimal", "too_short", "too_long"
    recommended_dosing_time_range: tuple[float, float]

    # Throughput
    throughput_g_s: float
    throughput_kg_h: float

    # Recommendations
    recommendations: list[str]
    warnings: list[str]


@dataclass
class DecompressionResult:
    """Result of decompression analysis."""
    recommended_stroke_mm: float
    stroke_range: tuple[float, float]
    recommended_speed_mm_s: float
    speed_range: tuple[float, float]
    notes: str
    warnings: list[str]


@dataclass
class ScrewLoadResult:
    """Result of screw load analysis."""
    current_load_percent: float
    load_status: str  # "optimal", "low", "high", "critical"
    optimal_range: tuple[float, float]
    typical_range: tuple[float, float]
    power_kw: Optional[float]
    recommendations: list[str]
    warnings: list[str]


def calculate_peripheral_speed(screw_diameter_mm: float, screw_rpm: float) -> float:
    """
    Calculate screw peripheral speed.

    Formula: Vs [m/s] = (π × D × n) / 60000
    Where:
        D = screw diameter [mm]
        n = screw RPM [1/min]

    Args:
        screw_diameter_mm: Screw diameter in mm
        screw_rpm: Screw rotational speed in RPM

    Returns:
        Peripheral speed in m/s
    """
    return (math.pi * screw_diameter_mm * screw_rpm) / 60000


def calculate_rpm_from_speed(screw_diameter_mm: float, peripheral_speed_m_s: float) -> float:
    """
    Calculate required RPM for target peripheral speed.

    Formula: n [obr/min] = (Vs × 60000) / (π × D)

    Args:
        screw_diameter_mm: Screw diameter in mm
        peripheral_speed_m_s: Target peripheral speed in m/s

    Returns:
        Required RPM
    """
    return (peripheral_speed_m_s * 60000) / (math.pi * screw_diameter_mm)


def calculate_dosing_time(shot_weight_g: float, throughput_g_s: float) -> float:
    """
    Calculate dosing time.

    Formula: t [s] = m [g] / Q [g/s]

    Args:
        shot_weight_g: Shot weight in grams
        throughput_g_s: Throughput in g/s

    Returns:
        Dosing time in seconds
    """
    if throughput_g_s <= 0:
        return 0
    return shot_weight_g / throughput_g_s


def calculate_throughput(shot_weight_g: float, dosing_time_s: float) -> float:
    """
    Calculate throughput from shot weight and dosing time.

    Formula: Q [g/s] = m [g] / t [s]

    Args:
        shot_weight_g: Shot weight in grams
        dosing_time_s: Dosing time in seconds

    Returns:
        Throughput in g/s
    """
    if dosing_time_s <= 0:
        return 0
    return shot_weight_g / dosing_time_s


def calculate_screw_load(current_torque_nm: float, max_torque_nm: float) -> float:
    """
    Calculate screw load percentage.

    Formula: Load [%] = (M_current / M_max) × 100

    Args:
        current_torque_nm: Current torque in Nm
        max_torque_nm: Maximum machine torque in Nm

    Returns:
        Screw load percentage
    """
    if max_torque_nm <= 0:
        return 0
    return (current_torque_nm / max_torque_nm) * 100


def calculate_power_from_torque(torque_nm: float, rpm: float) -> float:
    """
    Calculate power from torque and RPM.

    Formula: P [kW] = M [Nm] × n [rpm] / 9549

    Args:
        torque_nm: Torque in Nm
        rpm: Rotational speed in RPM

    Returns:
        Power in kW
    """
    return (torque_nm * rpm) / 9549


def calculate_torque_from_power(power_kw: float, rpm: float) -> float:
    """
    Calculate torque from power and RPM.

    Formula: M [Nm] = P [kW] × 9549 / n [rpm]

    Args:
        power_kw: Power in kW
        rpm: Rotational speed in RPM

    Returns:
        Torque in Nm
    """
    if rpm <= 0:
        return 0
    return (power_kw * 9549) / rpm


def analyze_dosing_parameters(
    material: str,
    screw_diameter_mm: float,
    screw_rpm: float,
    shot_weight_g: float,
    cooling_time_s: float,
    current_dosing_time_s: Optional[float] = None
) -> DosingCalculationResult:
    """
    Comprehensive dosing analysis.

    Args:
        material: Material type (e.g., "PA", "PC", "PP")
        screw_diameter_mm: Screw diameter in mm
        screw_rpm: Current screw RPM
        shot_weight_g: Shot weight in grams
        cooling_time_s: Cooling time in seconds
        current_dosing_time_s: Current dosing time (if known)

    Returns:
        DosingCalculationResult with analysis
    """
    recommendations = []
    warnings = []

    # Get material data
    material_upper = material.upper().replace("-", "_")
    speed_data = PERIPHERAL_SPEED_TABLE.get(material_upper)

    if not speed_data:
        # Default for unknown materials
        speed_data = PeripheralSpeedRange(0.2, 0.5, 0.35, "Wartości domyślne")
        warnings.append(f"Nieznany materiał '{material}' - użyto wartości domyślnych")

    # Calculate peripheral speed
    peripheral_speed = calculate_peripheral_speed(screw_diameter_mm, screw_rpm)

    # Evaluate speed status
    if peripheral_speed < speed_data.min_speed:
        speed_status = "too_low"
        recommendations.append(
            f"Prędkość obwodowa ({peripheral_speed:.3f} m/s) poniżej zalecanego minimum "
            f"({speed_data.min_speed} m/s). Rozważ zwiększenie obrotów."
        )
    elif peripheral_speed > speed_data.max_speed:
        speed_status = "too_high"
        warnings.append(
            f"UWAGA: Prędkość obwodowa ({peripheral_speed:.3f} m/s) przekracza zalecane maksimum "
            f"({speed_data.max_speed} m/s). Ryzyko degradacji materiału!"
        )
    else:
        speed_status = "optimal"

    # Calculate recommended RPM range
    rpm_min = calculate_rpm_from_speed(screw_diameter_mm, speed_data.min_speed)
    rpm_max = calculate_rpm_from_speed(screw_diameter_mm, speed_data.max_speed)
    rpm_recommended = calculate_rpm_from_speed(screw_diameter_mm, speed_data.recommended)

    # Calculate dosing time (target: 60-80% of cooling time)
    target_dosing_min = cooling_time_s * 0.6
    target_dosing_max = cooling_time_s * 0.8
    target_dosing_optimal = cooling_time_s * 0.7

    # Estimate throughput based on current dosing time or calculate from target
    if current_dosing_time_s and current_dosing_time_s > 0:
        dosing_time = current_dosing_time_s
        throughput = calculate_throughput(shot_weight_g, dosing_time)
    else:
        dosing_time = target_dosing_optimal
        throughput = calculate_throughput(shot_weight_g, dosing_time)

    # Evaluate dosing time status
    if dosing_time < target_dosing_min:
        dosing_status = "too_short"
        recommendations.append(
            f"Czas dozowania ({dosing_time:.1f}s) krótszy niż 60% czasu chłodzenia. "
            f"Rozważ zmniejszenie obrotów ślimaka lub przeciwciśnienia."
        )
    elif dosing_time > target_dosing_max:
        dosing_status = "too_long"
        recommendations.append(
            f"Czas dozowania ({dosing_time:.1f}s) dłuższy niż 80% czasu chłodzenia. "
            f"Może wydłużać cykl. Rozważ zwiększenie obrotów."
        )
    else:
        dosing_status = "optimal"

    throughput_kg_h = throughput * 3.6  # g/s to kg/h

    return DosingCalculationResult(
        peripheral_speed_m_s=round(peripheral_speed, 4),
        peripheral_speed_status=speed_status,
        recommended_speed_range=(speed_data.min_speed, speed_data.max_speed),
        screw_rpm=screw_rpm,
        recommended_rpm_range=(round(rpm_min, 1), round(rpm_max, 1)),
        dosing_time_s=round(dosing_time, 2),
        dosing_time_status=dosing_status,
        recommended_dosing_time_range=(round(target_dosing_min, 2), round(target_dosing_max, 2)),
        throughput_g_s=round(throughput, 2),
        throughput_kg_h=round(throughput_kg_h, 2),
        recommendations=recommendations,
        warnings=warnings
    )


def get_decompression_recommendation(material: str) -> DecompressionResult:
    """
    Get decompression recommendations for material.

    Args:
        material: Material type

    Returns:
        DecompressionResult with recommendations
    """
    warnings = []

    material_upper = material.upper().replace("-", "_")
    decomp_data = DECOMPRESSION_TABLE.get(material_upper)

    if not decomp_data:
        decomp_data = DecompressionParams(2, 5, 20, 50, "Wartości domyślne")
        warnings.append(f"Nieznany materiał '{material}' - użyto wartości domyślnych")

    # Special warnings for sensitive materials
    if material_upper in ["POM", "PVC", "PET"]:
        warnings.append(
            f"UWAGA: {material_upper} jest bardzo wrażliwy na dekompresję. "
            f"Użyj minimalnej wartości lub całkowicie wyłącz dekompresję!"
        )
    elif material_upper == "PC":
        warnings.append(
            "PC jest wrażliwy na degradację termiczną. "
            "Stosuj minimalną dekompresję i niską prędkość."
        )

    # Calculate recommended values (middle of range)
    recommended_stroke = (decomp_data.stroke_mm_min + decomp_data.stroke_mm_max) / 2
    recommended_speed = (decomp_data.speed_mm_s_min + decomp_data.speed_mm_s_max) / 2

    return DecompressionResult(
        recommended_stroke_mm=round(recommended_stroke, 1),
        stroke_range=(decomp_data.stroke_mm_min, decomp_data.stroke_mm_max),
        recommended_speed_mm_s=round(recommended_speed, 1),
        speed_range=(decomp_data.speed_mm_s_min, decomp_data.speed_mm_s_max),
        notes=decomp_data.notes,
        warnings=warnings
    )


def analyze_screw_load(
    material: str,
    current_torque_nm: float,
    max_torque_nm: float,
    screw_rpm: Optional[float] = None
) -> ScrewLoadResult:
    """
    Analyze screw load and provide diagnostics.

    Args:
        material: Material type
        current_torque_nm: Current torque in Nm
        max_torque_nm: Maximum machine torque in Nm
        screw_rpm: Current RPM (for power calculation)

    Returns:
        ScrewLoadResult with analysis
    """
    recommendations = []
    warnings = []

    # Calculate load percentage
    load_percent = calculate_screw_load(current_torque_nm, max_torque_nm)

    # Get material-specific data
    material_upper = material.upper().replace("-", "_")
    load_data = SCREW_LOAD_TABLE.get(material_upper)

    if not load_data:
        load_data = ScrewLoadRange(20, 70, 30, 60, "Wartości domyślne")
        warnings.append(f"Nieznany materiał '{material}' - użyto wartości domyślnych")

    # Determine status
    if load_percent < 30:
        load_status = "low"
        recommendations.append(
            f"Obciążenie ślimaka ({load_percent:.1f}%) poniżej optymalnego zakresu. "
            f"Sprawdź: temperaturę cylindra, przeciwciśnienie, obroty."
        )
    elif load_percent > 90:
        load_status = "critical"
        warnings.append(
            f"KRYTYCZNE: Obciążenie ślimaka ({load_percent:.1f}%) przekracza 90%! "
            f"Ryzyko uszkodzenia. Natychmiast zmniejsz obroty lub zwiększ temperatury."
        )
    elif load_percent > load_data.optimal_max:
        load_status = "high"
        recommendations.append(
            f"Obciążenie ({load_percent:.1f}%) powyżej optymalnego ({load_data.optimal_max}%). "
            f"Rozważ zwiększenie temperatur strefy zasilania."
        )
    elif load_percent < load_data.optimal_min:
        load_status = "low"
        recommendations.append(
            f"Obciążenie ({load_percent:.1f}%) poniżej optymalnego ({load_data.optimal_min}%). "
            f"Sprawdź granulat i zasilanie."
        )
    else:
        load_status = "optimal"

    # Calculate power if RPM provided
    power_kw = None
    if screw_rpm and screw_rpm > 0:
        power_kw = round(calculate_power_from_torque(current_torque_nm, screw_rpm), 2)

    return ScrewLoadResult(
        current_load_percent=round(load_percent, 1),
        load_status=load_status,
        optimal_range=(load_data.optimal_min, load_data.optimal_max),
        typical_range=(load_data.min_load, load_data.max_load),
        power_kw=power_kw,
        recommendations=recommendations,
        warnings=warnings
    )


def get_back_pressure_recommendation(material: str) -> dict:
    """
    Get back pressure recommendations for material.

    Args:
        material: Material type

    Returns:
        Dictionary with back pressure recommendations
    """
    material_upper = material.upper().replace("-", "_")
    bp_data = BACK_PRESSURE_TABLE.get(material_upper)

    if not bp_data:
        bp_data = (50, 150, "Wartości domyślne")

    min_bar, max_bar, notes = bp_data

    # Convert to hydraulic pressure (assuming 10:1 ratio typical)
    hydraulic_ratio = 10

    return {
        "material": material,
        "specific_pressure_bar": {
            "min": min_bar,
            "max": max_bar,
            "recommended": round((min_bar + max_bar) / 2, 0)
        },
        "hydraulic_pressure_bar": {
            "min": round(min_bar / hydraulic_ratio, 1),
            "max": round(max_bar / hydraulic_ratio, 1),
            "recommended": round((min_bar + max_bar) / 2 / hydraulic_ratio, 1)
        },
        "notes": notes,
        "conversion_note": f"Przy założeniu przekładni ciśnienia ~{hydraulic_ratio}:1"
    }


def get_all_material_parameters(material: str) -> dict:
    """
    Get all dosing-related parameters for a material.

    Args:
        material: Material type

    Returns:
        Dictionary with all parameters
    """
    material_upper = material.upper().replace("-", "_")

    speed_data = PERIPHERAL_SPEED_TABLE.get(material_upper)
    decomp_data = DECOMPRESSION_TABLE.get(material_upper)
    load_data = SCREW_LOAD_TABLE.get(material_upper)
    bp_data = BACK_PRESSURE_TABLE.get(material_upper)

    return {
        "material": material,
        "peripheral_speed": {
            "min_m_s": speed_data.min_speed if speed_data else 0.2,
            "max_m_s": speed_data.max_speed if speed_data else 0.5,
            "recommended_m_s": speed_data.recommended if speed_data else 0.35,
            "notes": speed_data.notes if speed_data else "Brak danych"
        } if speed_data else None,
        "decompression": {
            "stroke_mm_min": decomp_data.stroke_mm_min if decomp_data else 2,
            "stroke_mm_max": decomp_data.stroke_mm_max if decomp_data else 5,
            "speed_mm_s_min": decomp_data.speed_mm_s_min if decomp_data else 20,
            "speed_mm_s_max": decomp_data.speed_mm_s_max if decomp_data else 50,
            "notes": decomp_data.notes if decomp_data else "Brak danych"
        } if decomp_data else None,
        "screw_load": {
            "typical_min_percent": load_data.min_load if load_data else 20,
            "typical_max_percent": load_data.max_load if load_data else 70,
            "optimal_min_percent": load_data.optimal_min if load_data else 30,
            "optimal_max_percent": load_data.optimal_max if load_data else 60,
            "notes": load_data.notes if load_data else "Brak danych"
        } if load_data else None,
        "back_pressure": {
            "specific_bar_min": bp_data[0] if bp_data else 50,
            "specific_bar_max": bp_data[1] if bp_data else 150,
            "notes": bp_data[2] if bp_data else "Brak danych"
        } if bp_data else None
    }


# Troubleshooting diagnostics
DOSING_DIAGNOSTICS = {
    "high_screw_load": {
        "symptoms": ["Obciążenie ślimaka >70%", "Wysoki moment obrotowy", "Trudności z plastyfikacją"],
        "causes": [
            "Za niska temperatura strefy zasilania",
            "Za wysokie obroty ślimaka",
            "Za wysokie przeciwciśnienie",
            "Zimny granulat",
            "Nieodpowiedni profil temperatur"
        ],
        "solutions": [
            "Zwiększ temperaturę strefy zasilania o 10-20°C",
            "Zmniejsz obroty ślimaka",
            "Zmniejsz przeciwciśnienie",
            "Sprawdź, czy granulat nie jest wilgotny lub zbyt zimny",
            "Dostosuj profil temperatur cylindra"
        ]
    },
    "low_screw_load": {
        "symptoms": ["Obciążenie ślimaka <30%", "Niski moment obrotowy", "Niestabilne dozowanie"],
        "causes": [
            "Za wysoka temperatura strefy zasilania",
            "Za niskie obroty",
            "Problemy z zasilaniem granulatem",
            "Zużyty ślimak"
        ],
        "solutions": [
            "Zmniejsz temperaturę strefy zasilania",
            "Zwiększ obroty ślimaka",
            "Sprawdź zasilanie granulatem",
            "Sprawdź stan ślimaka i cylindra"
        ]
    },
    "inconsistent_dosing": {
        "symptoms": ["Niestabilny czas dozowania", "Wahania masy wtrysku", "Zmienny moment obrotowy"],
        "causes": [
            "Niestabilne zasilanie granulatem",
            "Nieprawidłowe chłodzenie strefy zasilania",
            "Zużycie ślimaka/cylindra",
            "Nieodpowiednie przeciwciśnienie"
        ],
        "solutions": [
            "Sprawdź podajnik i lej zasypowy",
            "Sprawdź chłodzenie gardzieli",
            "Wykonaj pomiar zużycia układu plastyfikacji",
            "Dostosuj przeciwciśnienie dla stabilnej plastyfikacji"
        ]
    },
    "material_degradation": {
        "symptoms": ["Przebarwienia", "Spalenizna", "Zmiana właściwości", "Nieprzyjemny zapach"],
        "causes": [
            "Za wysoka prędkość obwodowa",
            "Za wysokie przeciwciśnienie",
            "Za długi czas przebywania materiału",
            "Nadmierna dekompresja"
        ],
        "solutions": [
            "Zmniejsz obroty ślimaka",
            "Zmniejsz przeciwciśnienie",
            "Skróć czas cyklu lub użyj mniejszego cylindra",
            "Zredukuj lub wyłącz dekompresję"
        ]
    }
}


def get_dosing_diagnostics(problem_type: str) -> dict:
    """
    Get diagnostics for dosing problems.

    Args:
        problem_type: Type of problem (e.g., "high_screw_load")

    Returns:
        Dictionary with symptoms, causes, and solutions
    """
    return DOSING_DIAGNOSTICS.get(problem_type, {
        "symptoms": ["Nieznany problem"],
        "causes": ["Wymaga szczegółowej analizy"],
        "solutions": ["Skontaktuj się z ekspertem"]
    })


def list_available_diagnostics() -> list[dict]:
    """List all available diagnostic categories."""
    return [
        {
            "id": key,
            "name": key.replace("_", " ").title(),
            "symptoms_count": len(data["symptoms"])
        }
        for key, data in DOSING_DIAGNOSTICS.items()
    ]
