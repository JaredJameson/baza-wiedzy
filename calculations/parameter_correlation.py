"""
PARAMETER CORRELATION MATRIX
============================

Matryca korelacji między parametrami procesu a wadami/właściwościami.
Odpowiada na pytanie: "Co się stanie jak zmienię parametr X?"

Zastosowania:
1. Troubleshooting - jakie parametry wpływają na daną wadę
2. Optymalizacja - jak zmiana parametru wpłynie na inne aspekty
3. Szkolenie - zrozumienie zależności procesowych

Źródła:
- Arburg Practical Guide to Injection Moulding
- Scientific Molding (RJG Training)
- Paulson Training Programs
- BASF/LANXESS Processing Guides

Author: ARGUS System
Version: 1.0
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any
from enum import Enum
import logging

logger = logging.getLogger(__name__)


# =============================================================================
# ENUMERATIONS
# =============================================================================

class ProcessParameter(str, Enum):
    """Parametry procesu wtrysku."""
    # Ciśnienia
    INJECTION_PRESSURE = "injection_pressure"
    HOLDING_PRESSURE = "holding_pressure"
    BACK_PRESSURE = "back_pressure"
    CLAMPING_FORCE = "clamping_force"
    
    # Temperatury
    MELT_TEMP = "melt_temp"
    MOLD_TEMP = "mold_temp"
    
    # Prędkości
    INJECTION_SPEED = "injection_speed"
    SCREW_SPEED = "screw_speed"
    
    # Czasy
    COOLING_TIME = "cooling_time"
    HOLDING_TIME = "holding_time"
    
    # Pozycje
    VP_SWITCHOVER = "vp_switchover"
    CUSHION = "cushion"


class DefectType(str, Enum):
    """Typy wad wtryskowych."""
    SINK_MARKS = "sink_marks"
    FLASH = "flash"
    SHORT_SHOT = "short_shot"
    WARPAGE = "warpage"
    BURN_MARKS = "burn_marks"
    SILVER_STREAKS = "silver_streaks"
    WELD_LINES = "weld_lines"
    JETTING = "jetting"
    VOIDS = "voids"
    FLOW_MARKS = "flow_marks"
    GLOSS_ISSUES = "gloss_issues"
    BRITTLENESS = "brittleness"
    INTERNAL_STRESS = "internal_stress"
    DIMENSIONAL_ISSUES = "dimensional_issues"


class QualityAttribute(str, Enum):
    """Atrybuty jakościowe."""
    SURFACE_QUALITY = "surface_quality"
    DIMENSIONAL_ACCURACY = "dimensional_accuracy"
    MECHANICAL_STRENGTH = "mechanical_strength"
    CYCLE_TIME = "cycle_time"
    PART_WEIGHT = "part_weight"
    CRYSTALLINITY = "crystallinity"


class EffectLevel(str, Enum):
    """Poziom wpływu zmiany parametru."""
    STRONG_INCREASE = "strong_increase"      # ⬆⬆ Silnie zwiększa
    INCREASE = "increase"                     # ⬆ Zwiększa
    SLIGHT_INCREASE = "slight_increase"       # ↗ Nieznacznie zwiększa
    NO_EFFECT = "no_effect"                   # — Brak wpływu
    SLIGHT_DECREASE = "slight_decrease"       # ↘ Nieznacznie zmniejsza
    DECREASE = "decrease"                     # ⬇ Zmniejsza
    STRONG_DECREASE = "strong_decrease"       # ⬇⬇ Silnie zmniejsza


# =============================================================================
# EFFECT SYMBOLS (for display)
# =============================================================================

EFFECT_SYMBOLS = {
    EffectLevel.STRONG_INCREASE: "⬆⬆",
    EffectLevel.INCREASE: "⬆",
    EffectLevel.SLIGHT_INCREASE: "↗",
    EffectLevel.NO_EFFECT: "—",
    EffectLevel.SLIGHT_DECREASE: "↘",
    EffectLevel.DECREASE: "⬇",
    EffectLevel.STRONG_DECREASE: "⬇⬇",
}

EFFECT_DESCRIPTIONS_PL = {
    EffectLevel.STRONG_INCREASE: "Silnie zwiększa",
    EffectLevel.INCREASE: "Zwiększa",
    EffectLevel.SLIGHT_INCREASE: "Nieznacznie zwiększa",
    EffectLevel.NO_EFFECT: "Brak wpływu",
    EffectLevel.SLIGHT_DECREASE: "Nieznacznie zmniejsza",
    EffectLevel.DECREASE: "Zmniejsza",
    EffectLevel.STRONG_DECREASE: "Silnie zmniejsza",
}


# =============================================================================
# DATA CLASSES
# =============================================================================

@dataclass
class ParameterEffect:
    """Efekt zmiany parametru na wadę/atrybut."""
    parameter: ProcessParameter
    target: str  # DefectType lub QualityAttribute
    effect_when_increased: EffectLevel
    effect_when_decreased: EffectLevel
    notes: str = ""
    conditions: str = ""  # Warunki specjalne


@dataclass
class ParameterInfo:
    """Informacje o parametrze procesu."""
    parameter: ProcessParameter
    name_pl: str
    name_en: str
    unit: str
    typical_range: str
    description: str
    adjustment_step: str  # Typowy krok regulacji


# =============================================================================
# PARAMETER INFORMATION DATABASE
# =============================================================================

PARAMETER_INFO: Dict[ProcessParameter, ParameterInfo] = {
    ProcessParameter.INJECTION_PRESSURE: ParameterInfo(
        ProcessParameter.INJECTION_PRESSURE,
        "Ciśnienie wtrysku", "Injection Pressure",
        "bar", "500-1500 bar",
        "Siła wypychająca stop do gniazda formy",
        "50-100 bar"
    ),
    ProcessParameter.HOLDING_PRESSURE: ParameterInfo(
        ProcessParameter.HOLDING_PRESSURE,
        "Ciśnienie docisku", "Holding Pressure",
        "bar", "300-1000 bar (40-70% inj.)",
        "Ciśnienie kompensujące skurcz w fazie chłodzenia",
        "20-50 bar"
    ),
    ProcessParameter.BACK_PRESSURE: ParameterInfo(
        ProcessParameter.BACK_PRESSURE,
        "Przeciwciśnienie", "Back Pressure",
        "bar", "20-100 bar",
        "Ciśnienie na stop podczas plastyfikacji",
        "5-10 bar"
    ),
    ProcessParameter.CLAMPING_FORCE: ParameterInfo(
        ProcessParameter.CLAMPING_FORCE,
        "Siła zwarcia", "Clamping Force",
        "kN/ton", "Zależne od powierzchni",
        "Siła trzymająca formę zamkniętą",
        "10-50 kN"
    ),
    ProcessParameter.MELT_TEMP: ParameterInfo(
        ProcessParameter.MELT_TEMP,
        "Temperatura stopu", "Melt Temperature",
        "°C", "Zależne od materiału",
        "Temperatura uplastycznionego tworzywa",
        "5-10°C"
    ),
    ProcessParameter.MOLD_TEMP: ParameterInfo(
        ProcessParameter.MOLD_TEMP,
        "Temperatura formy", "Mold Temperature",
        "°C", "20-120°C",
        "Temperatura powierzchni gniazda formy",
        "5-10°C"
    ),
    ProcessParameter.INJECTION_SPEED: ParameterInfo(
        ProcessParameter.INJECTION_SPEED,
        "Prędkość wtrysku", "Injection Speed",
        "mm/s", "20-300 mm/s",
        "Szybkość posuwu ślimaka przy wtrysku",
        "10-20 mm/s"
    ),
    ProcessParameter.SCREW_SPEED: ParameterInfo(
        ProcessParameter.SCREW_SPEED,
        "Obroty ślimaka", "Screw Speed",
        "rpm", "40-150 rpm",
        "Prędkość obrotowa ślimaka przy plastyfikacji",
        "5-10 rpm"
    ),
    ProcessParameter.COOLING_TIME: ParameterInfo(
        ProcessParameter.COOLING_TIME,
        "Czas chłodzenia", "Cooling Time",
        "s", "5-60 s",
        "Czas na zestalenie wypraski w formie",
        "1-2 s"
    ),
    ProcessParameter.HOLDING_TIME: ParameterInfo(
        ProcessParameter.HOLDING_TIME,
        "Czas docisku", "Holding Time",
        "s", "2-20 s",
        "Czas działania ciśnienia docisku",
        "0.5-1 s"
    ),
    ProcessParameter.VP_SWITCHOVER: ParameterInfo(
        ProcessParameter.VP_SWITCHOVER,
        "Punkt przełączenia V/P", "V/P Switchover",
        "% lub mm", "90-98% wypełnienia",
        "Punkt przejścia z wtrysku na docisk",
        "1-2% lub 0.5 mm"
    ),
    ProcessParameter.CUSHION: ParameterInfo(
        ProcessParameter.CUSHION,
        "Poduszka", "Cushion",
        "mm", "2-8 mm",
        "Pozostały stop przed ślimakiem po wtrysku",
        "0.5-1 mm"
    ),
}


# =============================================================================
# DEFECT CORRELATION MATRIX
# Jak zmiana parametru wpływa na RYZYKO wystąpienia wady
# =============================================================================

# Format: {parametr: {wada: (efekt_przy_zwiększeniu, efekt_przy_zmniejszeniu, uwagi)}}

DEFECT_CORRELATION: Dict[ProcessParameter, Dict[DefectType, Tuple[EffectLevel, EffectLevel, str]]] = {
    
    # =========================================================================
    # CIŚNIENIE WTRYSKU
    # =========================================================================
    ProcessParameter.INJECTION_PRESSURE: {
        DefectType.SINK_MARKS: (
            EffectLevel.DECREASE,           # ↑ ciśnienie → ↓ zapadnięcia
            EffectLevel.INCREASE,           # ↓ ciśnienie → ↑ zapadnięcia
            "Lepsze wypełnienie kompensuje skurcz"
        ),
        DefectType.FLASH: (
            EffectLevel.STRONG_INCREASE,    # ↑ ciśnienie → ↑↑ flash
            EffectLevel.STRONG_DECREASE,
            "Zbyt wysokie ciśnienie otwiera formę"
        ),
        DefectType.SHORT_SHOT: (
            EffectLevel.STRONG_DECREASE,    # ↑ ciśnienie → ↓↓ short shot
            EffectLevel.STRONG_INCREASE,
            "Podstawowy parametr wypełnienia"
        ),
        DefectType.WARPAGE: (
            EffectLevel.INCREASE,           # ↑ ciśnienie → ↑ odkształcenia
            EffectLevel.SLIGHT_DECREASE,
            "Wyższe ciśnienie = wyższe naprężenia"
        ),
        DefectType.INTERNAL_STRESS: (
            EffectLevel.STRONG_INCREASE,
            EffectLevel.DECREASE,
            "Naprężenia zamrożone w materiale"
        ),
        DefectType.BURN_MARKS: (
            EffectLevel.SLIGHT_INCREASE,
            EffectLevel.SLIGHT_DECREASE,
            "Efekt pośredni przez kompresję powietrza"
        ),
        DefectType.JETTING: (
            EffectLevel.INCREASE,
            EffectLevel.DECREASE,
            "Związane głównie z prędkością"
        ),
    },
    
    # =========================================================================
    # CIŚNIENIE DOCISKU
    # =========================================================================
    ProcessParameter.HOLDING_PRESSURE: {
        DefectType.SINK_MARKS: (
            EffectLevel.STRONG_DECREASE,    # Kluczowy parametr!
            EffectLevel.STRONG_INCREASE,
            "KLUCZOWY PARAMETR dla zapadnięć"
        ),
        DefectType.FLASH: (
            EffectLevel.INCREASE,
            EffectLevel.DECREASE,
            "Zbyt wysoki docisk może otworzyć formę"
        ),
        DefectType.VOIDS: (
            EffectLevel.STRONG_DECREASE,
            EffectLevel.STRONG_INCREASE,
            "Docisk wypełnia puste miejsca"
        ),
        DefectType.WARPAGE: (
            EffectLevel.INCREASE,           # Za wysoki = naprężenia
            EffectLevel.SLIGHT_INCREASE,    # Za niski = nierówny skurcz
            "Optymalny docisk minimalizuje odkształcenia"
        ),
        DefectType.INTERNAL_STRESS: (
            EffectLevel.STRONG_INCREASE,
            EffectLevel.DECREASE,
            "Materiał amorficzny: REDUKCJA docisku!"
        ),
        DefectType.DIMENSIONAL_ISSUES: (
            EffectLevel.DECREASE,           # Lepsze wymiary (do pewnego momentu)
            EffectLevel.INCREASE,
            "Wpływa na skurcz i wymiary"
        ),
        DefectType.BRITTLENESS: (
            EffectLevel.INCREASE,
            EffectLevel.SLIGHT_DECREASE,
            "Wysokie naprężenia osłabiają materiał"
        ),
    },
    
    # =========================================================================
    # TEMPERATURA STOPU
    # =========================================================================
    ProcessParameter.MELT_TEMP: {
        DefectType.BURN_MARKS: (
            EffectLevel.STRONG_INCREASE,
            EffectLevel.STRONG_DECREASE,
            "Degradacja termiczna przy za wysokiej temp."
        ),
        DefectType.SHORT_SHOT: (
            EffectLevel.DECREASE,           # Lepsza płynność
            EffectLevel.INCREASE,
            "Wyższa temp. = lepsza płynność"
        ),
        DefectType.WELD_LINES: (
            EffectLevel.DECREASE,           # Lepsze zespawanie
            EffectLevel.INCREASE,
            "Gorętszy stop lepiej się łączy"
        ),
        DefectType.SILVER_STREAKS: (
            EffectLevel.INCREASE,           # Możliwa degradacja
            EffectLevel.DECREASE,
            "Za wysoka temp. może powodować degradację"
        ),
        DefectType.FLOW_MARKS: (
            EffectLevel.DECREASE,
            EffectLevel.INCREASE,
            "Lepsza płynność = mniej śladów"
        ),
        DefectType.WARPAGE: (
            EffectLevel.SLIGHT_DECREASE,    # Mniejsze naprężenia
            EffectLevel.SLIGHT_INCREASE,
            "Niższe naprężenia przy wyższej temp."
        ),
        DefectType.SINK_MARKS: (
            EffectLevel.SLIGHT_INCREASE,    # Większy skurcz
            EffectLevel.SLIGHT_DECREASE,
            "Wyższa temp. = większy skurcz"
        ),
        DefectType.GLOSS_ISSUES: (
            EffectLevel.DECREASE,           # Lepszy połysk
            EffectLevel.INCREASE,
            "Gorętszy stop daje lepszy połysk"
        ),
    },
    
    # =========================================================================
    # TEMPERATURA FORMY
    # =========================================================================
    ProcessParameter.MOLD_TEMP: {
        DefectType.GLOSS_ISSUES: (
            EffectLevel.STRONG_DECREASE,    # Wysoka temp. = wysoki połysk
            EffectLevel.STRONG_INCREASE,
            "KLUCZOWE dla powierzchni Class A"
        ),
        DefectType.WELD_LINES: (
            EffectLevel.DECREASE,
            EffectLevel.INCREASE,
            "Wolniejsze chłodzenie = lepsze zespawanie"
        ),
        DefectType.FLOW_MARKS: (
            EffectLevel.DECREASE,
            EffectLevel.INCREASE,
            "Cieplejsza forma = płynniejszy przepływ"
        ),
        DefectType.WARPAGE: (
            EffectLevel.SLIGHT_DECREASE,    # Równomierniejsze chłodzenie
            EffectLevel.INCREASE,
            "Równomierne chłodzenie zmniejsza odkształcenia"
        ),
        DefectType.SINK_MARKS: (
            EffectLevel.INCREASE,           # Wolniejsze chłodzenie = więcej skurczu
            EffectLevel.DECREASE,
            "Dłuższe chłodzenie = większy skurcz"
        ),
        DefectType.INTERNAL_STRESS: (
            EffectLevel.DECREASE,           # Relaksacja naprężeń
            EffectLevel.INCREASE,
            "Wyższa temp. = mniej naprężeń"
        ),
        DefectType.BRITTLENESS: (
            EffectLevel.DECREASE,
            EffectLevel.INCREASE,
            "Lepsze właściwości mechaniczne"
        ),
    },
    
    # =========================================================================
    # PRĘDKOŚĆ WTRYSKU
    # =========================================================================
    ProcessParameter.INJECTION_SPEED: {
        DefectType.SHORT_SHOT: (
            EffectLevel.STRONG_DECREASE,    # Szybsze = lepsze wypełnienie
            EffectLevel.STRONG_INCREASE,
            "Krytyczne dla thin-wall!"
        ),
        DefectType.BURN_MARKS: (
            EffectLevel.INCREASE,           # Za szybko = spalenie
            EffectLevel.DECREASE,
            "Efekt diesla przy szybkim wtrysku"
        ),
        DefectType.JETTING: (
            EffectLevel.STRONG_INCREASE,    # Klasyczny defekt
            EffectLevel.STRONG_DECREASE,
            "Zwolnij przy wlewie!"
        ),
        DefectType.WELD_LINES: (
            EffectLevel.DECREASE,           # Szybszy = gorętszy front
            EffectLevel.INCREASE,
            "Materiał nie stygnie podczas płynięcia"
        ),
        DefectType.FLOW_MARKS: (
            EffectLevel.SLIGHT_INCREASE,    # Zależy od geometrii
            EffectLevel.SLIGHT_DECREASE,
            "Profil slow-fast-slow optymalny"
        ),
        DefectType.FLASH: (
            EffectLevel.INCREASE,           # Wyższe ciśnienie szczytowe
            EffectLevel.DECREASE,
            "Ciśnienie szczytowe wzrasta"
        ),
        DefectType.SILVER_STREAKS: (
            EffectLevel.INCREASE,           # Ścinanie powoduje degradację
            EffectLevel.DECREASE,
            "Wrażliwe materiały: wolniej!"
        ),
    },
    
    # =========================================================================
    # CZAS CHŁODZENIA
    # =========================================================================
    ProcessParameter.COOLING_TIME: {
        DefectType.WARPAGE: (
            EffectLevel.DECREASE,           # Dłużej = stabilniejsze
            EffectLevel.STRONG_INCREASE,
            "Za krótki czas = deformacja przy wypychaniu"
        ),
        DefectType.SINK_MARKS: (
            EffectLevel.SLIGHT_DECREASE,
            EffectLevel.INCREASE,
            "Daj czas na skurcz w formie"
        ),
        DefectType.DIMENSIONAL_ISSUES: (
            EffectLevel.DECREASE,
            EffectLevel.INCREASE,
            "Stabilniejsze wymiary przy dłuższym chłodzeniu"
        ),
        DefectType.INTERNAL_STRESS: (
            EffectLevel.DECREASE,           # Relaksacja
            EffectLevel.INCREASE,
            "Dłuższy czas = mniej naprężeń"
        ),
    },
    
    # =========================================================================
    # CZAS DOCISKU
    # =========================================================================
    ProcessParameter.HOLDING_TIME: {
        DefectType.SINK_MARKS: (
            EffectLevel.STRONG_DECREASE,
            EffectLevel.STRONG_INCREASE,
            "Do zamrożenia wlewu!"
        ),
        DefectType.VOIDS: (
            EffectLevel.STRONG_DECREASE,
            EffectLevel.STRONG_INCREASE,
            "Kompensacja skurczu przez dłuższy docisk"
        ),
        DefectType.DIMENSIONAL_ISSUES: (
            EffectLevel.DECREASE,
            EffectLevel.INCREASE,
            "Stabilniejsze wymiary"
        ),
        DefectType.WARPAGE: (
            EffectLevel.SLIGHT_INCREASE,    # Za długo = naprężenia
            EffectLevel.SLIGHT_INCREASE,    # Za krótko = nierówny skurcz
            "Optymalny czas = do gate seal"
        ),
    },
    
    # =========================================================================
    # PRZECIWCIŚNIENIE
    # =========================================================================
    ProcessParameter.BACK_PRESSURE: {
        DefectType.SILVER_STREAKS: (
            EffectLevel.DECREASE,           # Lepsze odgazowanie
            EffectLevel.INCREASE,
            "Usuwanie gazów przez lej"
        ),
        DefectType.BURN_MARKS: (
            EffectLevel.SLIGHT_INCREASE,    # Więcej ciepła ścinania
            EffectLevel.SLIGHT_DECREASE,
            "Za wysokie = degradacja"
        ),
        DefectType.FLOW_MARKS: (
            EffectLevel.DECREASE,           # Lepsza homogenizacja
            EffectLevel.INCREASE,
            "Lepsze wymieszanie"
        ),
        DefectType.GLOSS_ISSUES: (
            EffectLevel.DECREASE,           # Lepsza homogenizacja
            EffectLevel.SLIGHT_INCREASE,
            "Równomierny kolor i połysk"
        ),
    },
    
    # =========================================================================
    # PUNKT PRZEŁĄCZENIA V/P
    # =========================================================================
    ProcessParameter.VP_SWITCHOVER: {
        # Uwaga: "zwiększenie" = później = więcej wypełnienia przed przełączeniem
        DefectType.SHORT_SHOT: (
            EffectLevel.DECREASE,           # Później = więcej wtrysku
            EffectLevel.INCREASE,
            "Za wczesne przełączenie = niedolanie"
        ),
        DefectType.FLASH: (
            EffectLevel.STRONG_INCREASE,    # Później = ryzyko przepełnienia
            EffectLevel.DECREASE,
            "Za późno = przepełnienie"
        ),
        DefectType.SINK_MARKS: (
            EffectLevel.SLIGHT_DECREASE,    # Więcej materiału
            EffectLevel.INCREASE,
            "Optymalnie: 95-98%"
        ),
    },
    
    # =========================================================================
    # PODUSZKA
    # =========================================================================
    ProcessParameter.CUSHION: {
        DefectType.SINK_MARKS: (
            EffectLevel.DECREASE,           # Więcej materiału do docisku
            EffectLevel.STRONG_INCREASE,
            "Brak poduszki = brak docisku!"
        ),
        DefectType.SHORT_SHOT: (
            EffectLevel.DECREASE,           # Więcej materiału
            EffectLevel.INCREASE,
            "Zbyt mała poduszka = niedolanie"
        ),
        DefectType.VOIDS: (
            EffectLevel.DECREASE,
            EffectLevel.INCREASE,
            "Poduszka umożliwia kompensację"
        ),
    },
}


# =============================================================================
# QUALITY ATTRIBUTE CORRELATION
# Jak zmiana parametru wpływa na ATRYBUT JAKOŚCIOWY
# =============================================================================

QUALITY_CORRELATION: Dict[ProcessParameter, Dict[QualityAttribute, Tuple[EffectLevel, EffectLevel, str]]] = {
    
    ProcessParameter.HOLDING_PRESSURE: {
        QualityAttribute.PART_WEIGHT: (
            EffectLevel.INCREASE,
            EffectLevel.DECREASE,
            "Wyższy docisk = więcej materiału"
        ),
        QualityAttribute.DIMENSIONAL_ACCURACY: (
            EffectLevel.INCREASE,           # Do pewnego punktu
            EffectLevel.DECREASE,
            "Optymalny docisk poprawia wymiary"
        ),
        QualityAttribute.MECHANICAL_STRENGTH: (
            EffectLevel.SLIGHT_DECREASE,    # Naprężenia osłabiają
            EffectLevel.SLIGHT_DECREASE,    # Za mało = pustki
            "Za wysoki = naprężenia, za niski = pustki"
        ),
    },
    
    ProcessParameter.MOLD_TEMP: {
        QualityAttribute.SURFACE_QUALITY: (
            EffectLevel.STRONG_INCREASE,
            EffectLevel.STRONG_DECREASE,
            "Kluczowe dla połysku i estetyki"
        ),
        QualityAttribute.CYCLE_TIME: (
            EffectLevel.INCREASE,           # Dłuższe chłodzenie
            EffectLevel.DECREASE,
            "Wyższa temp. = dłuższy cykl"
        ),
        QualityAttribute.CRYSTALLINITY: (
            EffectLevel.INCREASE,           # Dla materiałów częściowo krystalicznych
            EffectLevel.DECREASE,
            "Pełniejsza krystalizacja"
        ),
        QualityAttribute.MECHANICAL_STRENGTH: (
            EffectLevel.INCREASE,           # Lepsza struktura
            EffectLevel.DECREASE,
            "Lepsza krystalizacja = wyższa wytrzymałość"
        ),
    },
    
    ProcessParameter.COOLING_TIME: {
        QualityAttribute.CYCLE_TIME: (
            EffectLevel.STRONG_INCREASE,
            EffectLevel.STRONG_DECREASE,
            "80% czasu cyklu = chłodzenie"
        ),
        QualityAttribute.DIMENSIONAL_ACCURACY: (
            EffectLevel.INCREASE,
            EffectLevel.DECREASE,
            "Dłużej = stabilniejsze wymiary"
        ),
    },
    
    ProcessParameter.INJECTION_SPEED: {
        QualityAttribute.CYCLE_TIME: (
            EffectLevel.DECREASE,           # Szybciej
            EffectLevel.INCREASE,
            "Szybszy wtrysk = krótszy cykl"
        ),
        QualityAttribute.SURFACE_QUALITY: (
            EffectLevel.SLIGHT_DECREASE,    # Możliwe ślady
            EffectLevel.SLIGHT_INCREASE,
            "Wolniej = mniej śladów przepływu"
        ),
    },
}


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def get_parameter_effect_on_defect(
    parameter: ProcessParameter,
    defect: DefectType
) -> Optional[Tuple[EffectLevel, EffectLevel, str]]:
    """
    Pobiera wpływ zmiany parametru na wadę.
    
    Args:
        parameter: Parametr procesu
        defect: Typ wady
    
    Returns:
        Tuple (efekt_przy_zwiększeniu, efekt_przy_zmniejszeniu, uwagi) lub None
    """
    if parameter in DEFECT_CORRELATION:
        return DEFECT_CORRELATION[parameter].get(defect)
    return None


def get_defect_solutions(defect: DefectType) -> List[Dict[str, Any]]:
    """
    Znajduje parametry wpływające na daną wadę i sugeruje rozwiązania.
    
    Args:
        defect: Typ wady do rozwiązania
    
    Returns:
        Lista rozwiązań posortowana wg skuteczności
    """
    solutions = []
    
    for parameter, effects in DEFECT_CORRELATION.items():
        if defect in effects:
            effect_inc, effect_dec, notes = effects[defect]
            
            # Szukamy parametrów, które zmniejszają wadę
            if effect_inc in [EffectLevel.STRONG_DECREASE, EffectLevel.DECREASE]:
                solutions.append({
                    "parameter": parameter,
                    "action": "increase",
                    "action_pl": "Zwiększ",
                    "effect": effect_inc,
                    "effectiveness": 2 if effect_inc == EffectLevel.STRONG_DECREASE else 1,
                    "notes": notes,
                    "param_info": PARAMETER_INFO.get(parameter),
                })
            
            if effect_dec in [EffectLevel.STRONG_DECREASE, EffectLevel.DECREASE]:
                solutions.append({
                    "parameter": parameter,
                    "action": "decrease",
                    "action_pl": "Zmniejsz",
                    "effect": effect_dec,
                    "effectiveness": 2 if effect_dec == EffectLevel.STRONG_DECREASE else 1,
                    "notes": notes,
                    "param_info": PARAMETER_INFO.get(parameter),
                })
    
    # Sortuj wg skuteczności (malejąco)
    solutions.sort(key=lambda x: x["effectiveness"], reverse=True)
    
    return solutions


def get_parameter_impact_summary(parameter: ProcessParameter) -> Dict[str, Any]:
    """
    Generuje podsumowanie wpływu zmiany parametru.
    
    Args:
        parameter: Parametr procesu
    
    Returns:
        Podsumowanie wpływu na wady i atrybuty
    """
    summary = {
        "parameter": parameter,
        "info": PARAMETER_INFO.get(parameter),
        "defect_effects": {},
        "quality_effects": {},
        "increase_benefits": [],
        "increase_risks": [],
        "decrease_benefits": [],
        "decrease_risks": [],
    }
    
    # Wpływ na wady
    if parameter in DEFECT_CORRELATION:
        for defect, (eff_inc, eff_dec, notes) in DEFECT_CORRELATION[parameter].items():
            summary["defect_effects"][defect] = {
                "when_increased": {
                    "effect": eff_inc,
                    "symbol": EFFECT_SYMBOLS[eff_inc],
                    "description": EFFECT_DESCRIPTIONS_PL[eff_inc],
                },
                "when_decreased": {
                    "effect": eff_dec,
                    "symbol": EFFECT_SYMBOLS[eff_dec],
                    "description": EFFECT_DESCRIPTIONS_PL[eff_dec],
                },
                "notes": notes,
            }
            
            # Kategoryzuj korzyści i ryzyka
            if eff_inc in [EffectLevel.DECREASE, EffectLevel.STRONG_DECREASE]:
                summary["increase_benefits"].append(f"↓ {defect.value}")
            if eff_inc in [EffectLevel.INCREASE, EffectLevel.STRONG_INCREASE]:
                summary["increase_risks"].append(f"↑ {defect.value}")
            if eff_dec in [EffectLevel.DECREASE, EffectLevel.STRONG_DECREASE]:
                summary["decrease_benefits"].append(f"↓ {defect.value}")
            if eff_dec in [EffectLevel.INCREASE, EffectLevel.STRONG_INCREASE]:
                summary["decrease_risks"].append(f"↑ {defect.value}")
    
    # Wpływ na atrybuty jakościowe
    if parameter in QUALITY_CORRELATION:
        for attr, (eff_inc, eff_dec, notes) in QUALITY_CORRELATION[parameter].items():
            summary["quality_effects"][attr] = {
                "when_increased": {
                    "effect": eff_inc,
                    "symbol": EFFECT_SYMBOLS[eff_inc],
                },
                "when_decreased": {
                    "effect": eff_dec,
                    "symbol": EFFECT_SYMBOLS[eff_dec],
                },
                "notes": notes,
            }
    
    return summary


def predict_change_effects(
    parameter: ProcessParameter,
    direction: str,  # "increase" or "decrease"
) -> Dict[str, Any]:
    """
    Przewiduje efekty zmiany parametru.
    
    Args:
        parameter: Parametr do zmiany
        direction: "increase" lub "decrease"
    
    Returns:
        Przewidywane efekty
    """
    effects = {
        "parameter": parameter,
        "direction": direction,
        "direction_pl": "Zwiększenie" if direction == "increase" else "Zmniejszenie",
        "defects_improved": [],
        "defects_worsened": [],
        "quality_improved": [],
        "quality_worsened": [],
        "recommendations": [],
    }
    
    # Analiza wpływu na wady
    if parameter in DEFECT_CORRELATION:
        for defect, (eff_inc, eff_dec, notes) in DEFECT_CORRELATION[parameter].items():
            eff = eff_inc if direction == "increase" else eff_dec
            
            if eff in [EffectLevel.DECREASE, EffectLevel.STRONG_DECREASE]:
                effects["defects_improved"].append({
                    "defect": defect,
                    "effect": eff,
                    "symbol": EFFECT_SYMBOLS[eff],
                })
            elif eff in [EffectLevel.INCREASE, EffectLevel.STRONG_INCREASE]:
                effects["defects_worsened"].append({
                    "defect": defect,
                    "effect": eff,
                    "symbol": EFFECT_SYMBOLS[eff],
                })
    
    # Analiza wpływu na jakość
    if parameter in QUALITY_CORRELATION:
        for attr, (eff_inc, eff_dec, notes) in QUALITY_CORRELATION[parameter].items():
            eff = eff_inc if direction == "increase" else eff_dec
            
            if eff in [EffectLevel.INCREASE, EffectLevel.STRONG_INCREASE]:
                effects["quality_improved"].append({
                    "attribute": attr,
                    "effect": eff,
                })
            elif eff in [EffectLevel.DECREASE, EffectLevel.STRONG_DECREASE]:
                effects["quality_worsened"].append({
                    "attribute": attr,
                    "effect": eff,
                })
    
    # Generuj rekomendacje
    if effects["defects_worsened"]:
        effects["recommendations"].append(
            f"⚠️ Uwaga: {direction} {parameter.value} może pogorszyć: " +
            ", ".join([d["defect"].value for d in effects["defects_worsened"]])
        )
    
    if not effects["defects_improved"] and not effects["quality_improved"]:
        effects["recommendations"].append(
            "ℹ️ Ta zmiana nie przyniesie znaczących korzyści"
        )
    
    return effects


def generate_correlation_matrix_text() -> str:
    """
    Generuje tekstową reprezentację matrycy korelacji.
    
    Returns:
        Sformatowana tabela tekstowa
    """
    lines = []
    lines.append("=" * 100)
    lines.append("MATRYCA KORELACJI PARAMETRÓW PROCESU WTRYSKU")
    lines.append("=" * 100)
    lines.append("")
    lines.append("Legenda: ⬆⬆ silnie zwiększa | ⬆ zwiększa | ↗ nieznacznie zwiększa")
    lines.append("         ⬇⬇ silnie zmniejsza | ⬇ zmniejsza | ↘ nieznacznie zmniejsza | — brak wpływu")
    lines.append("")
    
    # Nagłówek
    defects = list(DefectType)[:8]  # Pierwsze 8 wad
    header = "Parametr".ljust(25)
    for d in defects:
        header += d.value[:10].center(12)
    lines.append(header)
    lines.append("-" * 100)
    
    # Wiersze dla każdego parametru
    for param in ProcessParameter:
        if param not in DEFECT_CORRELATION:
            continue
            
        row = PARAMETER_INFO[param].name_pl[:24].ljust(25)
        
        for defect in defects:
            if defect in DEFECT_CORRELATION[param]:
                eff_inc, eff_dec, _ = DEFECT_CORRELATION[param][defect]
                # Pokazujemy efekt przy zwiększeniu
                symbol = EFFECT_SYMBOLS[eff_inc]
            else:
                symbol = "—"
            row += symbol.center(12)
        
        lines.append(row)
    
    return "\n".join(lines)


# =============================================================================
# EXPORT
# =============================================================================

def export_correlation_data() -> Dict[str, Any]:
    """Eksportuje dane korelacji do formatu JSON."""
    return {
        "parameters": {
            p.value: {
                "name_pl": PARAMETER_INFO[p].name_pl,
                "name_en": PARAMETER_INFO[p].name_en,
                "unit": PARAMETER_INFO[p].unit,
                "typical_range": PARAMETER_INFO[p].typical_range,
            }
            for p in ProcessParameter if p in PARAMETER_INFO
        },
        "defect_correlation": {
            p.value: {
                d.value: {
                    "effect_when_increased": e[0].value,
                    "effect_when_decreased": e[1].value,
                    "notes": e[2],
                }
                for d, e in effects.items()
            }
            for p, effects in DEFECT_CORRELATION.items()
        },
        "quality_correlation": {
            p.value: {
                a.value: {
                    "effect_when_increased": e[0].value,
                    "effect_when_decreased": e[1].value,
                    "notes": e[2],
                }
                for a, e in effects.items()
            }
            for p, effects in QUALITY_CORRELATION.items()
        },
    }


# =============================================================================
# MAIN (TEST)
# =============================================================================

if __name__ == "__main__":
    # Test 1: Znajdź rozwiązania dla zapadnięć
    logger.info("="*60)
    logger.info("ROZWIĄZANIA DLA ZAPADNIĘĆ (SINK MARKS)")
    logger.info("="*60)
    
    solutions = get_defect_solutions(DefectType.SINK_MARKS)
    for i, sol in enumerate(solutions[:5], 1):
        param_name = PARAMETER_INFO[sol["parameter"]].name_pl
        logger.info(f"{i}. {sol['action_pl']} {param_name}")
        logger.info(f"   Skuteczność: {'★★' if sol['effectiveness'] == 2 else '★'}")
        logger.info(f"   Uwagi: {sol['notes']}")
        logger.info()
    
    # Test 2: Co się stanie jak zwiększymy ciśnienie docisku?
    logger.info("\n" + "="*60)
    logger.info("EFEKTY ZWIĘKSZENIA CIŚNIENIA DOCISKU")
    logger.info("="*60)
    
    effects = predict_change_effects(ProcessParameter.HOLDING_PRESSURE, "increase")
    
    logger.info("\nPoprawa:")
    for d in effects["defects_improved"]:
        logger.info(f"  {d['symbol']} {d['defect'].value}")
    
    logger.info("\nPogorszenie:")
    for d in effects["defects_worsened"]:
        logger.info(f"  {d['symbol']} {d['defect'].value}")
    
    logger.info("\nRekomendacje:")
    for r in effects["recommendations"]:
        logger.info(f"  {r}")
    
    # Test 3: Matryca tekstowa
    logger.info("\n")
    logger.info(generate_correlation_matrix_text())
