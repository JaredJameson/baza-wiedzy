"""
ARGUS v4.2 - Process Windows Module
Okna procesowe z limitami parametrów.

Zawiera:
- Min/max parametrów dla materiałów
- Okna procesowe (bezpieczne/optymalne/niebezpieczne)
- Walidacja parametrów
- Rekomendacje optymalizacji
"""

from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum


# =============================================================================
# ENUMERACJE
# =============================================================================

class ParameterZone(str, Enum):
    """Strefa parametru."""
    CRITICAL_LOW = "critical_low"  # Poniżej minimum - problem!
    WARNING_LOW = "warning_low"  # Blisko minimum
    OPTIMAL = "optimal"  # Optymalny zakres
    WARNING_HIGH = "warning_high"  # Blisko maksimum
    CRITICAL_HIGH = "critical_high"  # Powyżej maksimum - problem!


class ProcessParameter(str, Enum):
    """Parametry procesu."""
    MELT_TEMP = "melt_temp"
    MOLD_TEMP = "mold_temp"
    INJECTION_SPEED = "injection_speed"
    INJECTION_PRESSURE = "injection_pressure"
    HOLDING_PRESSURE = "holding_pressure"
    HOLDING_TIME = "holding_time"
    COOLING_TIME = "cooling_time"
    BACK_PRESSURE = "back_pressure"
    SCREW_SPEED = "screw_speed"
    DECOMPRESSION = "decompression"


class WindowType(str, Enum):
    """Typ okna procesowego."""
    NARROW = "narrow"  # Wąskie okno - precyzyjne detale
    STANDARD = "standard"  # Standardowe
    WIDE = "wide"  # Szerokie - proste detale


# =============================================================================
# DATACLASSES
# =============================================================================

@dataclass
class ParameterLimits:
    """Limity pojedynczego parametru."""
    parameter: ProcessParameter
    unit: str
    
    # Limity absolutne
    absolute_min: float
    absolute_max: float
    
    # Zakres optymalny
    optimal_min: float
    optimal_max: float
    
    # Wartość typowa/startowa
    typical: float
    
    # Opisy stref
    critical_low_effect: str
    warning_low_effect: str
    warning_high_effect: str
    critical_high_effect: str


@dataclass
class ProcessWindow:
    """Okno procesowe dla materiału."""
    material_id: str
    window_type: WindowType
    parameters: Dict[ProcessParameter, ParameterLimits]
    
    # Dodatkowe ograniczenia
    max_residence_time_min: float
    max_shear_rate_s: float
    min_mold_temp_for_surface: float
    
    # Uwagi
    notes: List[str] = field(default_factory=list)
    critical_parameters: List[ProcessParameter] = field(default_factory=list)


@dataclass
class ParameterValidation:
    """Wynik walidacji parametru."""
    parameter: ProcessParameter
    value: float
    unit: str
    zone: ParameterZone
    is_valid: bool
    deviation_pct: float  # Odchylenie od optimum [%]
    message: str
    recommendation: Optional[str] = None


@dataclass
class ProcessValidation:
    """Wynik walidacji całego procesu."""
    material_id: str
    is_valid: bool
    overall_score: float  # 0-100
    parameter_validations: List[ParameterValidation]
    warnings: List[str]
    critical_issues: List[str]
    recommendations: List[str]


# =============================================================================
# BAZA OKIEN PROCESOWYCH
# =============================================================================

def _create_parameter_limits(
    param: ProcessParameter,
    unit: str,
    abs_min: float,
    abs_max: float,
    opt_min: float,
    opt_max: float,
    typical: float,
    effects: Tuple[str, str, str, str],
) -> ParameterLimits:
    """Helper do tworzenia limitów parametrów."""
    return ParameterLimits(
        parameter=param,
        unit=unit,
        absolute_min=abs_min,
        absolute_max=abs_max,
        optimal_min=opt_min,
        optimal_max=opt_max,
        typical=typical,
        critical_low_effect=effects[0],
        warning_low_effect=effects[1],
        warning_high_effect=effects[2],
        critical_high_effect=effects[3],
    )


# Okna procesowe dla materiałów
PROCESS_WINDOWS: Dict[str, ProcessWindow] = {
    "ABS": ProcessWindow(
        material_id="ABS",
        window_type=WindowType.STANDARD,
        parameters={
            ProcessParameter.MELT_TEMP: _create_parameter_limits(
                ProcessParameter.MELT_TEMP, "°C",
                200, 270, 220, 250, 240,
                ("Niedotopienie, słabe spojenie", "Słaba powierzchnia", 
                 "Przebarwienia", "Degradacja, gazy"),
            ),
            ProcessParameter.MOLD_TEMP: _create_parameter_limits(
                ProcessParameter.MOLD_TEMP, "°C",
                20, 80, 40, 70, 60,
                ("Naprężenia, słaba powierzchnia", "Możliwe smugi", 
                 "Dłuższy cykl", "Deformacje"),
            ),
            ProcessParameter.INJECTION_SPEED: _create_parameter_limits(
                ProcessParameter.INJECTION_SPEED, "mm/s",
                20, 150, 50, 100, 80,
                ("Niedolewy, zimne spoiny", "Widoczne spoiny", 
                 "Jetting, palenie", "Degradacja, palenie"),
            ),
            ProcessParameter.HOLDING_PRESSURE: _create_parameter_limits(
                ProcessParameter.HOLDING_PRESSURE, "bar",
                200, 1000, 400, 700, 500,
                ("Zapadnięcia, pęcherze", "Lekkie zapadnięcia", 
                 "Naprężenia, wypływka", "Pęknięcia, zacieranie"),
            ),
            ProcessParameter.COOLING_TIME: _create_parameter_limits(
                ProcessParameter.COOLING_TIME, "s",
                5, 60, 10, 30, 15,
                ("Deformacje, wyrzut", "Ryzyko deformacji", 
                 "Zbędnie długi cykl", "Degradacja w cylindrze"),
            ),
        },
        max_residence_time_min=8,
        max_shear_rate_s=40000,
        min_mold_temp_for_surface=50,
        notes=["Szeroki zakres przetwórstwa", "Wrażliwy na wilgoć"],
        critical_parameters=[ProcessParameter.MELT_TEMP],
    ),
    
    "PA66": ProcessWindow(
        material_id="PA66",
        window_type=WindowType.NARROW,
        parameters={
            ProcessParameter.MELT_TEMP: _create_parameter_limits(
                ProcessParameter.MELT_TEMP, "°C",
                260, 310, 275, 295, 285,
                ("Niedotopienie, zimne spoiny", "Słabe właściwości", 
                 "Żółknięcie, degradacja", "Silna degradacja, gazy"),
            ),
            ProcessParameter.MOLD_TEMP: _create_parameter_limits(
                ProcessParameter.MOLD_TEMP, "°C",
                40, 120, 70, 95, 80,
                ("Niska krystaliczność, słabe prop.", "Matowa powierzchnia", 
                 "Skurcz, dłuższy cykl", "Deformacje"),
            ),
            ProcessParameter.INJECTION_SPEED: _create_parameter_limits(
                ProcessParameter.INJECTION_SPEED, "mm/s",
                30, 120, 50, 90, 70,
                ("Niedolewy, spoiny", "Widoczne linie", 
                 "Palenie, degradacja", "Ciemne smugi"),
            ),
            ProcessParameter.HOLDING_PRESSURE: _create_parameter_limits(
                ProcessParameter.HOLDING_PRESSURE, "bar",
                300, 1200, 500, 900, 700,
                ("Zapadnięcia, pęcherze", "Zapadnięcia", 
                 "Wypływka, naprężenia", "Pęknięcia formy"),
            ),
            ProcessParameter.BACK_PRESSURE: _create_parameter_limits(
                ProcessParameter.BACK_PRESSURE, "bar",
                20, 150, 50, 100, 70,
                ("Nierównomierne dozowanie", "Pęcherze", 
                 "Degradacja, czas cyklu", "Silna degradacja"),
            ),
        },
        max_residence_time_min=5,
        max_shear_rate_s=30000,
        min_mold_temp_for_surface=75,
        notes=["WĄSKIE OKNO!", "Krytyczne suszenie", "Wrażliwy na przegrzanie"],
        critical_parameters=[ProcessParameter.MELT_TEMP, ProcessParameter.MOLD_TEMP],
    ),
    
    "PA66_GF30": ProcessWindow(
        material_id="PA66_GF30",
        window_type=WindowType.NARROW,
        parameters={
            ProcessParameter.MELT_TEMP: _create_parameter_limits(
                ProcessParameter.MELT_TEMP, "°C",
                270, 320, 285, 305, 295,
                ("Niedotopienie", "Słabe właściwości", 
                 "Degradacja", "Silna degradacja"),
            ),
            ProcessParameter.MOLD_TEMP: _create_parameter_limits(
                ProcessParameter.MOLD_TEMP, "°C",
                60, 130, 85, 110, 95,
                ("Niska krystaliczność", "Słaba powierzchnia", 
                 "Dłuższy cykl", "Deformacje"),
            ),
            ProcessParameter.INJECTION_SPEED: _create_parameter_limits(
                ProcessParameter.INJECTION_SPEED, "mm/s",
                20, 100, 40, 80, 60,
                ("Niedolewy", "Widoczne włókna", 
                 "Łamanie włókien", "Degradacja włókien"),
            ),
            ProcessParameter.HOLDING_PRESSURE: _create_parameter_limits(
                ProcessParameter.HOLDING_PRESSURE, "bar",
                400, 1400, 600, 1000, 800,
                ("Zapadnięcia", "Pęcherze", 
                 "Wypływka", "Pęknięcia"),
            ),
        },
        max_residence_time_min=4,
        max_shear_rate_s=25000,
        min_mold_temp_for_surface=90,
        notes=["Wyższa temp formy dla GF", "Unikać wysokich prędkości"],
        critical_parameters=[ProcessParameter.MELT_TEMP, ProcessParameter.INJECTION_SPEED],
    ),
    
    "PC": ProcessWindow(
        material_id="PC",
        window_type=WindowType.NARROW,
        parameters={
            ProcessParameter.MELT_TEMP: _create_parameter_limits(
                ProcessParameter.MELT_TEMP, "°C",
                270, 330, 290, 310, 300,
                ("Niedotopienie, słabe spawy", "Naprężenia wewnętrzne", 
                 "Żółknięcie", "Degradacja, pęcherze"),
            ),
            ProcessParameter.MOLD_TEMP: _create_parameter_limits(
                ProcessParameter.MOLD_TEMP, "°C",
                60, 120, 80, 100, 90,
                ("Naprężenia, pękanie", "Słaba powierzchnia", 
                 "Dłuższy cykl", "Odkształcenia"),
            ),
            ProcessParameter.INJECTION_SPEED: _create_parameter_limits(
                ProcessParameter.INJECTION_SPEED, "mm/s",
                20, 100, 40, 70, 55,
                ("Niedolewy, spoiny", "Widoczne linie", 
                 "Jetting, naprężenia", "Palenie, degradacja"),
            ),
            ProcessParameter.HOLDING_PRESSURE: _create_parameter_limits(
                ProcessParameter.HOLDING_PRESSURE, "bar",
                400, 1200, 600, 900, 750,
                ("Zapadnięcia", "Lekkie wady", 
                 "Naprężenia wewnętrzne", "Pęknięcia, wypływka"),
            ),
        },
        max_residence_time_min=6,
        max_shear_rate_s=25000,
        min_mold_temp_for_surface=85,
        notes=["Wrażliwy na naprężenia", "Krytyczne suszenie", "Unikać ostrych krawędzi"],
        critical_parameters=[ProcessParameter.MELT_TEMP, ProcessParameter.MOLD_TEMP],
    ),
    
    "PP": ProcessWindow(
        material_id="PP",
        window_type=WindowType.WIDE,
        parameters={
            ProcessParameter.MELT_TEMP: _create_parameter_limits(
                ProcessParameter.MELT_TEMP, "°C",
                180, 280, 210, 250, 230,
                ("Niedotopienie", "Słabe właściwości", 
                 "Degradacja", "Silna degradacja"),
            ),
            ProcessParameter.MOLD_TEMP: _create_parameter_limits(
                ProcessParameter.MOLD_TEMP, "°C",
                10, 80, 25, 50, 40,
                ("Naprężenia", "Słaba powierzchnia", 
                 "Dłuższy cykl, skurcz", "Deformacje"),
            ),
            ProcessParameter.INJECTION_SPEED: _create_parameter_limits(
                ProcessParameter.INJECTION_SPEED, "mm/s",
                30, 200, 80, 150, 120,
                ("Niedolewy", "Widoczne spoiny", 
                 "Jetting", "Palenie"),
            ),
            ProcessParameter.HOLDING_PRESSURE: _create_parameter_limits(
                ProcessParameter.HOLDING_PRESSURE, "bar",
                150, 800, 300, 550, 400,
                ("Zapadnięcia", "Lekkie zapadnięcia", 
                 "Wypływka", "Pęknięcia formy"),
            ),
        },
        max_residence_time_min=15,
        max_shear_rate_s=50000,
        min_mold_temp_for_surface=30,
        notes=["Szerokie okno przetwórstwa", "Łatwy materiał", "Wysoki skurcz"],
        critical_parameters=[ProcessParameter.HOLDING_PRESSURE],
    ),
    
    "POM": ProcessWindow(
        material_id="POM",
        window_type=WindowType.STANDARD,
        parameters={
            ProcessParameter.MELT_TEMP: _create_parameter_limits(
                ProcessParameter.MELT_TEMP, "°C",
                180, 220, 190, 210, 200,
                ("Niedotopienie", "Słabe właściwości", 
                 "Degradacja, formaldehyd!", "NIEBEZPIECZEŃSTWO! Formaldehyd!"),
            ),
            ProcessParameter.MOLD_TEMP: _create_parameter_limits(
                ProcessParameter.MOLD_TEMP, "°C",
                60, 120, 80, 100, 90,
                ("Niska krystaliczność", "Słabe właściwości", 
                 "Dłuższy cykl", "Deformacje"),
            ),
            ProcessParameter.INJECTION_SPEED: _create_parameter_limits(
                ProcessParameter.INJECTION_SPEED, "mm/s",
                20, 100, 40, 80, 60,
                ("Niedolewy", "Słabe spoiny", 
                 "Jetting", "Degradacja"),
            ),
            ProcessParameter.HOLDING_PRESSURE: _create_parameter_limits(
                ProcessParameter.HOLDING_PRESSURE, "bar",
                300, 1000, 500, 800, 650,
                ("Zapadnięcia", "Pęcherze", 
                 "Wypływka", "Uszkodzenia formy"),
            ),
        },
        max_residence_time_min=5,
        max_shear_rate_s=30000,
        min_mold_temp_for_surface=80,
        notes=["UWAGA na max temp!", "Formaldehyd przy degradacji", "Wentylacja!"],
        critical_parameters=[ProcessParameter.MELT_TEMP],
    ),
    
    "PMMA": ProcessWindow(
        material_id="PMMA",
        window_type=WindowType.STANDARD,
        parameters={
            ProcessParameter.MELT_TEMP: _create_parameter_limits(
                ProcessParameter.MELT_TEMP, "°C",
                200, 270, 220, 250, 240,
                ("Niedotopienie", "Słaba przejrzystość", 
                 "Pęcherze, żółknięcie", "Degradacja, pęcherze"),
            ),
            ProcessParameter.MOLD_TEMP: _create_parameter_limits(
                ProcessParameter.MOLD_TEMP, "°C",
                40, 90, 60, 80, 70,
                ("Naprężenia wewnętrzne", "Efekt srebra", 
                 "Dłuższy cykl", "Przyklejanie"),
            ),
            ProcessParameter.INJECTION_SPEED: _create_parameter_limits(
                ProcessParameter.INJECTION_SPEED, "mm/s",
                15, 80, 30, 60, 45,
                ("Niedolewy", "Widoczne linie", 
                 "Jetting, pęcherze", "Degradacja"),
            ),
            ProcessParameter.HOLDING_PRESSURE: _create_parameter_limits(
                ProcessParameter.HOLDING_PRESSURE, "bar",
                400, 1000, 550, 800, 700,
                ("Zapadnięcia", "Wady optyczne", 
                 "Naprężenia", "Pęknięcia"),
            ),
        },
        max_residence_time_min=8,
        max_shear_rate_s=25000,
        min_mold_temp_for_surface=65,
        notes=["Wolne wtryskiwanie!", "Krytyczne dla optyki", "Suszenie wymagane"],
        critical_parameters=[ProcessParameter.INJECTION_SPEED, ProcessParameter.MOLD_TEMP],
    ),
    
    "PBT": ProcessWindow(
        material_id="PBT",
        window_type=WindowType.STANDARD,
        parameters={
            ProcessParameter.MELT_TEMP: _create_parameter_limits(
                ProcessParameter.MELT_TEMP, "°C",
                230, 280, 245, 265, 255,
                ("Niedotopienie", "Słabe właściwości", 
                 "Degradacja", "Silna degradacja"),
            ),
            ProcessParameter.MOLD_TEMP: _create_parameter_limits(
                ProcessParameter.MOLD_TEMP, "°C",
                40, 100, 60, 85, 75,
                ("Niska krystaliczność", "Słaba powierzchnia", 
                 "Dłuższy cykl", "Deformacje"),
            ),
            ProcessParameter.INJECTION_SPEED: _create_parameter_limits(
                ProcessParameter.INJECTION_SPEED, "mm/s",
                30, 100, 50, 80, 65,
                ("Niedolewy", "Widoczne spoiny", 
                 "Degradacja", "Palenie"),
            ),
            ProcessParameter.HOLDING_PRESSURE: _create_parameter_limits(
                ProcessParameter.HOLDING_PRESSURE, "bar",
                300, 1000, 500, 800, 650,
                ("Zapadnięcia", "Pęcherze", 
                 "Wypływka", "Uszkodzenia"),
            ),
        },
        max_residence_time_min=6,
        max_shear_rate_s=35000,
        min_mold_temp_for_surface=65,
        notes=["Suszenie krytyczne", "Podobny do PA ale łatwiejszy"],
        critical_parameters=[ProcessParameter.MELT_TEMP],
    ),
    
    "TPU": ProcessWindow(
        material_id="TPU",
        window_type=WindowType.STANDARD,
        parameters={
            ProcessParameter.MELT_TEMP: _create_parameter_limits(
                ProcessParameter.MELT_TEMP, "°C",
                170, 230, 190, 215, 200,
                ("Niedotopienie", "Słabe właściwości", 
                 "Degradacja", "Silna degradacja, pęcherze"),
            ),
            ProcessParameter.MOLD_TEMP: _create_parameter_limits(
                ProcessParameter.MOLD_TEMP, "°C",
                20, 60, 30, 50, 40,
                ("Naprężenia", "Słaba powierzchnia", 
                 "Przyklejanie", "Deformacje"),
            ),
            ProcessParameter.INJECTION_SPEED: _create_parameter_limits(
                ProcessParameter.INJECTION_SPEED, "mm/s",
                10, 60, 20, 45, 30,
                ("Niedolewy", "Słabe spoiny", 
                 "Pęcherze", "Degradacja"),
            ),
            ProcessParameter.HOLDING_PRESSURE: _create_parameter_limits(
                ProcessParameter.HOLDING_PRESSURE, "bar",
                100, 500, 200, 350, 280,
                ("Zapadnięcia", "Wady powierzchni", 
                 "Nadmierne upakowanie", "Deformacje"),
            ),
        },
        max_residence_time_min=5,
        max_shear_rate_s=20000,
        min_mold_temp_for_surface=35,
        notes=["Wolne wtryskiwanie!", "Niskie ciśnienie", "Suszenie krytyczne"],
        critical_parameters=[ProcessParameter.INJECTION_SPEED, ProcessParameter.MELT_TEMP],
    ),
}


# =============================================================================
# FUNKCJE GŁÓWNE
# =============================================================================

def get_process_window(material_id: str) -> Optional[ProcessWindow]:
    """Pobierz okno procesowe dla materiału."""
    return PROCESS_WINDOWS.get(material_id.upper())


def get_all_process_windows() -> Dict[str, Dict[str, Any]]:
    """Pobierz okna procesowe dla wszystkich materiałów."""
    result = {}
    for mat_id, window in PROCESS_WINDOWS.items():
        result[mat_id] = {
            "window_type": window.window_type.value,
            "max_residence_time_min": window.max_residence_time_min,
            "critical_parameters": [p.value for p in window.critical_parameters],
            "notes": window.notes,
        }
    return result


def validate_parameter(
    material_id: str,
    parameter: ProcessParameter,
    value: float,
) -> ParameterValidation:
    """
    Zwaliduj pojedynczy parametr.
    
    Args:
        material_id: ID materiału
        parameter: Typ parametru
        value: Wartość parametru
    
    Returns:
        ParameterValidation
    """
    material = material_id.upper()
    window = get_process_window(material)
    
    if not window:
        return ParameterValidation(
            parameter=parameter,
            value=value,
            unit="?",
            zone=ParameterZone.OPTIMAL,
            is_valid=True,
            deviation_pct=0,
            message=f"Brak danych dla materiału {material}",
        )
    
    limits = window.parameters.get(parameter)
    if not limits:
        return ParameterValidation(
            parameter=parameter,
            value=value,
            unit="?",
            zone=ParameterZone.OPTIMAL,
            is_valid=True,
            deviation_pct=0,
            message=f"Brak limitów dla parametru {parameter.value}",
        )
    
    # Określ strefę
    if value < limits.absolute_min:
        zone = ParameterZone.CRITICAL_LOW
        is_valid = False
        message = limits.critical_low_effect
        deviation = ((limits.absolute_min - value) / limits.typical) * 100
    elif value < limits.optimal_min:
        zone = ParameterZone.WARNING_LOW
        is_valid = True
        message = limits.warning_low_effect
        deviation = ((limits.optimal_min - value) / limits.typical) * 100
    elif value <= limits.optimal_max:
        zone = ParameterZone.OPTIMAL
        is_valid = True
        message = "Wartość w optymalnym zakresie"
        deviation = 0
    elif value <= limits.absolute_max:
        zone = ParameterZone.WARNING_HIGH
        is_valid = True
        message = limits.warning_high_effect
        deviation = ((value - limits.optimal_max) / limits.typical) * 100
    else:
        zone = ParameterZone.CRITICAL_HIGH
        is_valid = False
        message = limits.critical_high_effect
        deviation = ((value - limits.absolute_max) / limits.typical) * 100
    
    # Rekomendacja
    recommendation = None
    if zone == ParameterZone.CRITICAL_LOW:
        recommendation = f"Zwiększ {parameter.value} do min. {limits.absolute_min} {limits.unit}"
    elif zone == ParameterZone.WARNING_LOW:
        recommendation = f"Rozważ zwiększenie do {limits.optimal_min} {limits.unit}"
    elif zone == ParameterZone.WARNING_HIGH:
        recommendation = f"Rozważ zmniejszenie do {limits.optimal_max} {limits.unit}"
    elif zone == ParameterZone.CRITICAL_HIGH:
        recommendation = f"Zmniejsz {parameter.value} do max. {limits.absolute_max} {limits.unit}"
    
    return ParameterValidation(
        parameter=parameter,
        value=value,
        unit=limits.unit,
        zone=zone,
        is_valid=is_valid,
        deviation_pct=round(deviation, 1),
        message=message,
        recommendation=recommendation,
    )


def validate_process(
    material_id: str,
    parameters: Dict[str, float],
) -> ProcessValidation:
    """
    Zwaliduj cały proces.
    
    Args:
        material_id: ID materiału
        parameters: Dict z parametrami {melt_temp: 280, mold_temp: 80, ...}
    
    Returns:
        ProcessValidation
    """
    material = material_id.upper()
    window = get_process_window(material)
    
    validations = []
    warnings = []
    critical_issues = []
    recommendations = []
    
    # Mapowanie nazw parametrów
    param_map = {
        "melt_temp": ProcessParameter.MELT_TEMP,
        "mold_temp": ProcessParameter.MOLD_TEMP,
        "injection_speed": ProcessParameter.INJECTION_SPEED,
        "injection_pressure": ProcessParameter.INJECTION_PRESSURE,
        "holding_pressure": ProcessParameter.HOLDING_PRESSURE,
        "holding_time": ProcessParameter.HOLDING_TIME,
        "cooling_time": ProcessParameter.COOLING_TIME,
        "back_pressure": ProcessParameter.BACK_PRESSURE,
        "screw_speed": ProcessParameter.SCREW_SPEED,
    }
    
    for param_name, value in parameters.items():
        param = param_map.get(param_name)
        if param:
            validation = validate_parameter(material, param, value)
            validations.append(validation)
            
            if validation.zone in [ParameterZone.CRITICAL_LOW, ParameterZone.CRITICAL_HIGH]:
                critical_issues.append(f"{param.value}: {validation.message}")
                if validation.recommendation:
                    recommendations.append(validation.recommendation)
            elif validation.zone in [ParameterZone.WARNING_LOW, ParameterZone.WARNING_HIGH]:
                warnings.append(f"{param.value}: {validation.message}")
                if validation.recommendation:
                    recommendations.append(validation.recommendation)
    
    # Oblicz wynik
    is_valid = len(critical_issues) == 0
    
    # Score: 100 - deviations
    total_deviation = sum(abs(v.deviation_pct) for v in validations)
    score = max(0, min(100, 100 - total_deviation / max(1, len(validations))))
    
    # Dodatkowe ostrzeżenia z okna procesowego
    if window:
        for note in window.notes:
            if "UWAGA" in note or "KRYTYCZNE" in note.upper():
                warnings.append(note)
    
    return ProcessValidation(
        material_id=material,
        is_valid=is_valid,
        overall_score=round(score, 1),
        parameter_validations=validations,
        warnings=warnings,
        critical_issues=critical_issues,
        recommendations=recommendations,
    )


def get_optimal_parameters(material_id: str) -> Dict[str, Dict[str, Any]]:
    """Pobierz optymalne parametry dla materiału."""
    material = material_id.upper()
    window = get_process_window(material)
    
    if not window:
        return {"error": f"Brak danych dla {material}"}
    
    result = {}
    for param, limits in window.parameters.items():
        result[param.value] = {
            "unit": limits.unit,
            "typical": limits.typical,
            "optimal_range": [limits.optimal_min, limits.optimal_max],
            "absolute_limits": [limits.absolute_min, limits.absolute_max],
        }
    
    result["_metadata"] = {
        "material_id": material,
        "window_type": window.window_type.value,
        "max_residence_time_min": window.max_residence_time_min,
        "critical_parameters": [p.value for p in window.critical_parameters],
    }
    
    return result


def compare_parameters_to_optimal(
    material_id: str,
    parameters: Dict[str, float],
) -> Dict[str, Any]:
    """
    Porównaj aktualne parametry z optymalnymi.
    
    Returns:
        Dict z analizą różnic
    """
    material = material_id.upper()
    window = get_process_window(material)
    
    if not window:
        return {"error": f"Brak danych dla {material}"}
    
    comparison = []
    
    param_map = {
        "melt_temp": ProcessParameter.MELT_TEMP,
        "mold_temp": ProcessParameter.MOLD_TEMP,
        "injection_speed": ProcessParameter.INJECTION_SPEED,
        "holding_pressure": ProcessParameter.HOLDING_PRESSURE,
        "cooling_time": ProcessParameter.COOLING_TIME,
        "back_pressure": ProcessParameter.BACK_PRESSURE,
    }
    
    for param_name, value in parameters.items():
        param = param_map.get(param_name)
        if param and param in window.parameters:
            limits = window.parameters[param]
            
            # Różnica od typowej wartości
            diff_from_typical = value - limits.typical
            diff_pct = (diff_from_typical / limits.typical) * 100
            
            # Czy w zakresie optymalnym
            in_optimal = limits.optimal_min <= value <= limits.optimal_max
            
            comparison.append({
                "parameter": param.value,
                "current": value,
                "typical": limits.typical,
                "optimal_range": [limits.optimal_min, limits.optimal_max],
                "difference": round(diff_from_typical, 2),
                "difference_pct": round(diff_pct, 1),
                "in_optimal_range": in_optimal,
                "unit": limits.unit,
            })
    
    return {
        "material_id": material,
        "comparison": comparison,
        "all_optimal": all(c["in_optimal_range"] for c in comparison),
    }


# =============================================================================
# EKSPORT DO DICT
# =============================================================================

def parameter_validation_to_dict(v: ParameterValidation) -> Dict[str, Any]:
    """Konwertuj ParameterValidation do słownika."""
    return {
        "parameter": v.parameter.value,
        "value": v.value,
        "unit": v.unit,
        "zone": v.zone.value,
        "is_valid": v.is_valid,
        "deviation_pct": v.deviation_pct,
        "message": v.message,
        "recommendation": v.recommendation,
    }


def process_validation_to_dict(v: ProcessValidation) -> Dict[str, Any]:
    """Konwertuj ProcessValidation do słownika."""
    return {
        "material_id": v.material_id,
        "is_valid": v.is_valid,
        "overall_score": v.overall_score,
        "parameter_validations": [parameter_validation_to_dict(pv) for pv in v.parameter_validations],
        "warnings": v.warnings,
        "critical_issues": v.critical_issues,
        "recommendations": v.recommendations,
    }


def process_window_to_dict(w: ProcessWindow) -> Dict[str, Any]:
    """Konwertuj ProcessWindow do słownika."""
    params = {}
    for param, limits in w.parameters.items():
        params[param.value] = {
            "unit": limits.unit,
            "absolute_min": limits.absolute_min,
            "absolute_max": limits.absolute_max,
            "optimal_min": limits.optimal_min,
            "optimal_max": limits.optimal_max,
            "typical": limits.typical,
        }
    
    return {
        "material_id": w.material_id,
        "window_type": w.window_type.value,
        "parameters": params,
        "max_residence_time_min": w.max_residence_time_min,
        "max_shear_rate_s": w.max_shear_rate_s,
        "min_mold_temp_for_surface": w.min_mold_temp_for_surface,
        "notes": w.notes,
        "critical_parameters": [p.value for p in w.critical_parameters],
    }
