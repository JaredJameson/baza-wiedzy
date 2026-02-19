"""
Optimization Wizard Service.

Prowadzi użytkownika przez iteracyjną optymalizację procesu wtrysku:
1. Pierwsza próba z parametrami startowymi
2. Uzyskanie pełnego wypełnienia
3. Identyfikacja i eliminacja wad
4. Optymalizacja docisku (test wagowy)
5. Optymalizacja czasu chłodzenia
6. Walidacja końcowa

Implementuje metodykę doświadczonego technologa wtrysku.
"""

import logging
from typing import Dict, Any, Optional, List, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import statistics

logger = logging.getLogger(__name__)


# =============================================================================
# ENUMERATIONS
# =============================================================================

class TrialResult(str, Enum):
    """Wynik próby wtrysku."""
    OK = "ok"                          # Wypraska OK
    SHORT_SHOT = "short_shot"          # Niedolew
    FLASH = "flash"                    # Wypływki
    SINK_MARKS = "sink_marks"          # Zapadnięcia
    SILVER_STREAKS = "silver_streaks"  # Srebrne smugi
    WELD_LINES = "weld_lines"          # Linie łączenia
    BURN_MARKS = "burn_marks"          # Przypalenia
    WARPAGE = "warpage"                # Odkształcenia
    JETTING = "jetting"                # Jetting
    OTHER_DEFECT = "other_defect"      # Inna wada
    DEFORMATION = "deformation"        # Deformacja po wypychaniu


class OptimizationPhase(str, Enum):
    """Faza optymalizacji."""
    INITIAL_TRIAL = "initial_trial"
    FILL_OPTIMIZATION = "fill_optimization"
    DEFECT_ELIMINATION = "defect_elimination"
    HOLDING_OPTIMIZATION = "holding_optimization"
    COOLING_OPTIMIZATION = "cooling_optimization"
    CYCLE_OPTIMIZATION = "cycle_optimization"
    VALIDATION = "validation"
    COMPLETE = "complete"


class AdjustmentDirection(str, Enum):
    """Kierunek korekty parametru."""
    INCREASE = "increase"
    DECREASE = "decrease"
    CHECK = "check"      # Sprawdź/zweryfikuj
    MAINTAIN = "maintain"  # Utrzymaj


# =============================================================================
# DATA CLASSES
# =============================================================================

@dataclass
class ParameterAdjustment:
    """Sugerowana korekta parametru."""
    parameter: str
    direction: AdjustmentDirection
    amount: str  # np. "+10°C", "-100 bar", "+20%"
    reason: str
    priority: int  # 1 = najważniejsza
    current_value: Optional[float] = None
    suggested_value: Optional[float] = None


@dataclass
class TrialData:
    """Dane z pojedynczej próby."""
    trial_id: str
    timestamp: datetime
    result: TrialResult
    weights: List[float] = field(default_factory=list)  # Wagi próbek
    weight_avg: Optional[float] = None
    weight_std: Optional[float] = None
    defect_type: Optional[str] = None  # Typ wady (sink_marks, flash, etc.)
    defect_location: Optional[str] = None
    notes: str = ""
    parameters_changed: Dict[str, Any] = field(default_factory=dict)
    image_urls: List[str] = field(default_factory=list)


@dataclass
class WeightTestResult:
    """Wynik testu wagowego docisku."""
    holding_pressure_bar: int
    weights: List[float]
    weight_avg: float
    weight_std: float
    is_stable: bool  # Czy waga się ustabilizowała


@dataclass
class OptimizationState:
    """Stan optymalizacji projektu."""
    project_id: str
    phase: OptimizationPhase
    trials: List[TrialData] = field(default_factory=list)
    weight_tests: List[WeightTestResult] = field(default_factory=list)
    
    # Tracking zmian
    parameters_history: List[Dict[str, Any]] = field(default_factory=list)
    
    # Wyniki
    optimal_holding_pressure: Optional[int] = None
    optimal_cooling_time: Optional[float] = None
    achieved_cycle_time: Optional[float] = None
    
    # Validation checklist
    validation_checks: Dict[str, bool] = field(default_factory=dict)


# =============================================================================
# PARAMETER ADJUSTMENT RULES
# =============================================================================

ADJUSTMENT_RULES: Dict[str, Dict[str, Any]] = {
    
    # =========================================================================
    # SHORT SHOT (Niedolew)
    # =========================================================================
    "short_shot": {
        "description": "Forma nie wypełnia się całkowicie",
        "priority_adjustments": [
            ParameterAdjustment(
                parameter="injection_speed",
                direction=AdjustmentDirection.INCREASE,
                amount="+20%",
                reason="Szybszy wtrysk zapobiega zamarzaniu frontu",
                priority=1
            ),
            ParameterAdjustment(
                parameter="injection_pressure",
                direction=AdjustmentDirection.INCREASE,
                amount="+100 bar",
                reason="Wyższe ciśnienie przezwycięża opory przepływu",
                priority=2
            ),
            ParameterAdjustment(
                parameter="melt_temp",
                direction=AdjustmentDirection.INCREASE,
                amount="+10°C",
                reason="Wyższa temperatura zmniejsza lepkość",
                priority=3
            ),
            ParameterAdjustment(
                parameter="mold_temp",
                direction=AdjustmentDirection.INCREASE,
                amount="+10°C",
                reason="Cieplejsza forma opóźnia krzepnięcie",
                priority=4
            ),
            ParameterAdjustment(
                parameter="shot_size",
                direction=AdjustmentDirection.INCREASE,
                amount="+5%",
                reason="Większa dawka kompensuje niedobór materiału",
                priority=5
            ),
        ],
        "check_first": [
            "Czy wlew nie jest za mały lub zablokowany?",
            "Czy odpowietrzenie jest drożne?",
            "Czy materiał jest prawidłowo wysuszony?",
            "Czy nie ma zatorów w cylindrze?",
        ],
        "material_notes": {
            "PA": "PA wymaga wyższych temperatur i szybszego wtrysku",
            "PC": "PC ma wysoką lepkość - sprawdź ciśnienie",
            "GF": "Materiały GF wymagają szerszych kanałów i wlewów",
        }
    },
    
    # =========================================================================
    # FLASH (Wypływki)
    # =========================================================================
    "flash": {
        "description": "Materiał wycieka na podziałe formy",
        "priority_adjustments": [
            ParameterAdjustment(
                parameter="clamping_force",
                direction=AdjustmentDirection.CHECK,
                amount="Sprawdź",
                reason="Niewystarczająca siła zwarcia",
                priority=1
            ),
            ParameterAdjustment(
                parameter="switchover_position",
                direction=AdjustmentDirection.INCREASE,
                amount="+2-3 mm",
                reason="Wcześniejsze przełączenie V→P zmniejsza peak pressure",
                priority=2
            ),
            ParameterAdjustment(
                parameter="injection_pressure",
                direction=AdjustmentDirection.DECREASE,
                amount="-100 bar",
                reason="Niższe ciśnienie zmniejsza siłę rozpierającą",
                priority=3
            ),
            ParameterAdjustment(
                parameter="holding_pressure",
                direction=AdjustmentDirection.DECREASE,
                amount="-50 bar",
                reason="Niższy docisk zmniejsza siłę rozpierającą",
                priority=4
            ),
            ParameterAdjustment(
                parameter="melt_temp",
                direction=AdjustmentDirection.DECREASE,
                amount="-10°C",
                reason="Chłodniejszy materiał jest bardziej lepki",
                priority=5
            ),
        ],
        "check_first": [
            "Czy forma jest czysta i nie uszkodzona?",
            "Czy siła zwarcia jest wystarczająca dla tego rzutu?",
            "Czy nie ma zużycia na powierzchni podziału?",
            "Czy forma jest prawidłowo wycentrowana?",
        ],
        "critical_note": "Wypływki mogą uszkadzać formę - nie ignoruj!"
    },
    
    # =========================================================================
    # SINK MARKS (Zapadnięcia)
    # =========================================================================
    "sink_marks": {
        "description": "Wgłębienia na powierzchni przy żebrach/zgrubieniach",
        "priority_adjustments": [
            ParameterAdjustment(
                parameter="holding_pressure",
                direction=AdjustmentDirection.INCREASE,
                amount="+50 bar",
                reason="Wyższy docisk kompensuje skurcz",
                priority=1
            ),
            ParameterAdjustment(
                parameter="holding_time",
                direction=AdjustmentDirection.INCREASE,
                amount="+2s",
                reason="Dłuższy docisk utrzymuje ciśnienie podczas krzepnięcia",
                priority=2
            ),
            ParameterAdjustment(
                parameter="cooling_time",
                direction=AdjustmentDirection.INCREASE,
                amount="+3s",
                reason="Dłuższe chłodzenie zapewnia pełne skrzepnięcie",
                priority=3
            ),
            ParameterAdjustment(
                parameter="mold_temp",
                direction=AdjustmentDirection.DECREASE,
                amount="-10°C",
                reason="Chłodniejsza forma przyspiesza krzepnięcie",
                priority=4
            ),
            ParameterAdjustment(
                parameter="gate_size",
                direction=AdjustmentDirection.CHECK,
                amount="Sprawdź",
                reason="Za mały wlew zamraża się przed końcem docisku",
                priority=5
            ),
        ],
        "design_note": "Zapadnięcia przy żebrach >60% grubości ścianki są trudne do wyeliminowania parametrami - rozważ redesign",
        "rule_of_thumb": "Żebro powinno być <60% grubości ścianki bazowej"
    },
    
    # =========================================================================
    # SILVER STREAKS (Srebrne smugi)
    # =========================================================================
    "silver_streaks": {
        "description": "Srebrne/białe smugi na powierzchni",
        "priority_adjustments": [
            ParameterAdjustment(
                parameter="drying",
                direction=AdjustmentDirection.CHECK,
                amount="SPRAWDŹ SUSZENIE!",
                reason="90% srebrnych smug = wilgoć w materiale",
                priority=1
            ),
            ParameterAdjustment(
                parameter="back_pressure",
                direction=AdjustmentDirection.INCREASE,
                amount="+20 bar",
                reason="Wyższe przeciwciśnienie usuwa powietrze z cylindra",
                priority=2
            ),
            ParameterAdjustment(
                parameter="melt_temp",
                direction=AdjustmentDirection.DECREASE,
                amount="-10°C",
                reason="Niższa temp zmniejsza degradację",
                priority=3
            ),
            ParameterAdjustment(
                parameter="injection_speed",
                direction=AdjustmentDirection.DECREASE,
                amount="-20%",
                reason="Wolniejszy wtrysk zmniejsza ścinanie",
                priority=4
            ),
            ParameterAdjustment(
                parameter="decompression",
                direction=AdjustmentDirection.DECREASE,
                amount="-2 mm",
                reason="Mniejsza dekompresja zapobiega zasysaniu powietrza",
                priority=5
            ),
        ],
        "critical_note": "⚠️ DLA PA/PC/ABS: 90% srebrnych smug to WILGOĆ! Sprawdź najpierw suszenie!",
        "material_specific": {
            "PA": "PA jest bardzo higroskopijny - suszyć 80°C/4h, punkt rosy -30°C",
            "PA_GF": "PA-GF jeszcze bardziej wrażliwy na wilgoć",
            "PC": "PC suszyć 120°C/4h",
            "ABS": "ABS suszyć 80°C/3h",
        }
    },
    
    # =========================================================================
    # WELD LINES (Linie łączenia)
    # =========================================================================
    "weld_lines": {
        "description": "Widoczne linie gdzie spotykają się fronty płynącego materiału",
        "priority_adjustments": [
            ParameterAdjustment(
                parameter="mold_temp",
                direction=AdjustmentDirection.INCREASE,
                amount="+20°C",
                reason="Cieplejsza forma pozwala na lepsze łączenie frontów",
                priority=1
            ),
            ParameterAdjustment(
                parameter="melt_temp",
                direction=AdjustmentDirection.INCREASE,
                amount="+15°C",
                reason="Gorętszy materiał ma lepszą zdolność łączenia",
                priority=2
            ),
            ParameterAdjustment(
                parameter="injection_speed",
                direction=AdjustmentDirection.INCREASE,
                amount="+30%",
                reason="Szybszy wtrysk utrzymuje wysoką temp frontów",
                priority=3
            ),
            ParameterAdjustment(
                parameter="holding_pressure",
                direction=AdjustmentDirection.INCREASE,
                amount="+10%",
                reason="Wyższy docisk poprawia konsolidację",
                priority=4
            ),
        ],
        "gf_note": "Dla materiałów GF: linie łączenia mają tylko 40-60% wytrzymałości! Temp formy ma NAJWIĘKSZY wpływ.",
        "design_note": "Jeśli linia łączenia jest w krytycznym miejscu, rozważ zmianę lokalizacji wlewu"
    },
    
    # =========================================================================
    # BURN MARKS (Przypalenia)
    # =========================================================================
    "burn_marks": {
        "description": "Ciemne/brązowe plamy, często na końcach wypełniania",
        "priority_adjustments": [
            ParameterAdjustment(
                parameter="injection_speed",
                direction=AdjustmentDirection.DECREASE,
                amount="-30%",
                reason="Wolniejszy wtrysk zmniejsza sprężanie powietrza (diesel effect)",
                priority=1
            ),
            ParameterAdjustment(
                parameter="venting",
                direction=AdjustmentDirection.CHECK,
                amount="SPRAWDŹ ODPOWIETRZENIE",
                reason="Zablokowane odpowietrzenie = sprężanie powietrza",
                priority=2
            ),
            ParameterAdjustment(
                parameter="back_pressure",
                direction=AdjustmentDirection.DECREASE,
                amount="-20 bar",
                reason="Niższe przeciwciśnienie zmniejsza ścinanie",
                priority=3
            ),
            ParameterAdjustment(
                parameter="melt_temp",
                direction=AdjustmentDirection.DECREASE,
                amount="-15°C",
                reason="Niższa temp zmniejsza ryzyko degradacji",
                priority=4
            ),
        ],
        "critical_note": "Przypalenia to efekt diesla lub degradacji - NIGDY nie ignoruj!",
        "check_first": [
            "Czy odpowietrzenie nie jest zablokowane?",
            "Czy forma jest czysta (brak osadów)?",
            "Czy czas rezydencji nie jest za długi?",
        ]
    },
    
    # =========================================================================
    # WARPAGE (Odkształcenia)
    # =========================================================================
    "warpage": {
        "description": "Wypraska jest skrzywiona/zdeformowana",
        "priority_adjustments": [
            ParameterAdjustment(
                parameter="mold_temp_balance",
                direction=AdjustmentDirection.CHECK,
                amount="Wyrównaj temp stron formy",
                reason="Różnica temp między stronami powoduje różnicowy skurcz",
                priority=1
            ),
            ParameterAdjustment(
                parameter="cooling_time",
                direction=AdjustmentDirection.INCREASE,
                amount="+5s",
                reason="Dłuższe chłodzenie zapewnia równomierny skurcz",
                priority=2
            ),
            ParameterAdjustment(
                parameter="holding_pressure",
                direction=AdjustmentDirection.CHECK,
                amount="Optymalizuj profil",
                reason="Nieodpowiedni docisk powoduje nierównomierny skurcz",
                priority=3
            ),
            ParameterAdjustment(
                parameter="ejection_temp",
                direction=AdjustmentDirection.DECREASE,
                amount="-10°C",
                reason="Chłodniejsza wypraska jest sztywniejsza przy wypychaniu",
                priority=4
            ),
        ],
        "gf_note": "Materiały GF mają anizotropowy skurcz - odkształcenia są trudniejsze do eliminacji",
        "design_note": "Często problem konstrukcyjny - nierównomierna grubość ścianek"
    },
    
    # =========================================================================
    # DEFORMATION (Deformacja po wypychaniu)
    # =========================================================================
    "deformation": {
        "description": "Wypraska deformuje się podczas wypychania (za krótkie chłodzenie)",
        "priority_adjustments": [
            ParameterAdjustment(
                parameter="cooling_time",
                direction=AdjustmentDirection.INCREASE,
                amount="+2-3s",
                reason="Wypraska musi być wystarczająco twarda przed wypychaniem",
                priority=1
            ),
            ParameterAdjustment(
                parameter="mold_temp",
                direction=AdjustmentDirection.DECREASE,
                amount="-10°C",
                reason="Chłodniejsza forma przyspiesza krzepnięcie",
                priority=2
            ),
            ParameterAdjustment(
                parameter="ejection_speed",
                direction=AdjustmentDirection.DECREASE,
                amount="Wolniej",
                reason="Wolniejsze wypychanie zmniejsza siły",
                priority=3
            ),
        ],
        "test_method": "Zmniejszaj czas chłodzenia po 2s aż do deformacji, potem wróć +1s"
    },
}


# =============================================================================
# OPTIMIZATION WIZARD SERVICE
# =============================================================================

class OptimizationWizardService:
    """
    Serwis prowadzący przez optymalizację procesu wtrysku.
    
    Workflow:
    1. Initial trial - pierwsza próba
    2. Fill optimization - uzyskanie wypełnienia
    3. Defect elimination - eliminacja wad
    4. Holding optimization - test wagowy docisku
    5. Cooling optimization - minimalizacja chłodzenia
    6. Validation - walidacja końcowa
    """
    
    # In-memory storage
    _states: Dict[str, OptimizationState] = {}
    
    def get_state(self, project_id: str) -> OptimizationState:
        """Pobierz lub utwórz stan optymalizacji."""
        if project_id not in self._states:
            self._states[project_id] = OptimizationState(
                project_id=project_id,
                phase=OptimizationPhase.INITIAL_TRIAL
            )
        return self._states[project_id]
    
    def get_current_step(self, project_id: str) -> Dict[str, Any]:
        """
        Pobierz informacje o aktualnym kroku optymalizacji.
        """
        state = self.get_state(project_id)
        
        step_info = {
            "phase": state.phase.value,
            "instructions": [],
            "expected_actions": [],
            "next_step_conditions": [],
        }
        
        if state.phase == OptimizationPhase.INITIAL_TRIAL:
            step_info["title"] = "Krok 1: Pierwsza próba"
            step_info["instructions"] = [
                "Wykonaj 5-10 wtrysków z parametrami startowymi",
                "Oceń wizualnie wypraski",
                "Zważ kilka próbek dla referencji",
            ]
            step_info["expected_actions"] = [
                "record_trial - zapisz wynik próby"
            ]
            step_info["possible_results"] = [
                {"code": "ok", "description": "Wypraski OK - przejdź do optymalizacji docisku"},
                {"code": "short_shot", "description": "Niedolew - przejdź do optymalizacji wypełnienia"},
                {"code": "defect", "description": "Wada - przejdź do troubleshootingu"},
            ]
            
        elif state.phase == OptimizationPhase.FILL_OPTIMIZATION:
            step_info["title"] = "Krok 2: Uzyskanie wypełnienia"
            step_info["instructions"] = [
                "Forma nie wypełnia się całkowicie",
                "Wykonuj kolejne korekty według priorytetów",
                "Po każdej korekcie wykonaj próbę",
            ]
            step_info["adjustments"] = ADJUSTMENT_RULES["short_shot"]["priority_adjustments"]
            step_info["check_first"] = ADJUSTMENT_RULES["short_shot"]["check_first"]
            
        elif state.phase == OptimizationPhase.DEFECT_ELIMINATION:
            step_info["title"] = "Krok 3: Eliminacja wad"
            step_info["instructions"] = [
                "Zidentyfikuj typ wady",
                "Wykonaj korekty według reguł",
                "Po każdej korekcie oceń efekt",
            ]
            step_info["available_defects"] = list(ADJUSTMENT_RULES.keys())
            
        elif state.phase == OptimizationPhase.HOLDING_OPTIMIZATION:
            step_info["title"] = "Krok 4: Optymalizacja docisku (test wagowy)"
            step_info["instructions"] = [
                "Ustaw docisk na 40% ciśnienia wtrysku",
                "Zważ 10 wyprasek",
                "Zwiększ docisk o 50 bar",
                "Zważ kolejne 10 wyprasek",
                "Powtarzaj aż waga się ustabilizuje",
            ]
            step_info["weight_tests"] = [
                {"pressure": t.holding_pressure_bar, "avg": t.weight_avg, "std": t.weight_std}
                for t in state.weight_tests
            ]
            step_info["expected_actions"] = [
                "record_weight_test - zapisz test wagowy"
            ]
            
        elif state.phase == OptimizationPhase.COOLING_OPTIMIZATION:
            step_info["title"] = "Krok 5: Optymalizacja czasu chłodzenia"
            step_info["instructions"] = [
                "Zmniejsz czas chłodzenia o 2s",
                "Sprawdź czy wypraska się nie deformuje",
                "Jeśli OK - zmniejsz o kolejne 2s",
                "Jeśli deformacja - wróć do poprzedniego + 1s marginesu",
            ]
            step_info["optimal_cooling"] = state.optimal_cooling_time
            
        elif state.phase == OptimizationPhase.VALIDATION:
            step_info["title"] = "Krok 6: Walidacja końcowa"
            step_info["checklist"] = [
                {"item": "weight_stable", "label": "Waga stabilna (±0.5%)", "checked": state.validation_checks.get("weight_stable", False)},
                {"item": "dimensions_ok", "label": "Wymiary w tolerancji", "checked": state.validation_checks.get("dimensions_ok", False)},
                {"item": "visual_ok", "label": "Brak wad wizualnych", "checked": state.validation_checks.get("visual_ok", False)},
                {"item": "cycle_acceptable", "label": "Czas cyklu akceptowalny", "checked": state.validation_checks.get("cycle_acceptable", False)},
            ]
            
        elif state.phase == OptimizationPhase.COMPLETE:
            step_info["title"] = "Optymalizacja zakończona"
            step_info["summary"] = {
                "optimal_holding_pressure": state.optimal_holding_pressure,
                "optimal_cooling_time": state.optimal_cooling_time,
                "achieved_cycle_time": state.achieved_cycle_time,
                "trials_count": len(state.trials),
            }
        
        return step_info
    
    def record_trial(
        self,
        project_id: str,
        result: str,
        weights: Optional[List[float]] = None,
        defect_type: Optional[str] = None,
        defect_location: Optional[str] = None,
        notes: str = "",
        parameters_changed: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Zapisz wynik próby i przejdź do odpowiedniego kroku.
        """
        state = self.get_state(project_id)
        
        # Oblicz statystyki wagi
        weight_avg = None
        weight_std = None
        if weights and len(weights) > 0:
            weight_avg = statistics.mean(weights)
            if len(weights) > 1:
                weight_std = statistics.stdev(weights)
        
        # Utwórz rekord próby
        trial = TrialData(
            trial_id=f"T{len(state.trials) + 1:03d}",
            timestamp=datetime.utcnow(),
            result=TrialResult(result),
            weights=weights or [],
            weight_avg=weight_avg,
            weight_std=weight_std,
            defect_type=defect_type,
            defect_location=defect_location,
            notes=notes,
            parameters_changed=parameters_changed or {},
        )
        state.trials.append(trial)
        
        # Decyzja o następnym kroku
        response = {
            "trial_id": trial.trial_id,
            "recorded": True,
        }
        
        if result == "ok":
            if state.phase in [OptimizationPhase.INITIAL_TRIAL, OptimizationPhase.FILL_OPTIMIZATION]:
                state.phase = OptimizationPhase.HOLDING_OPTIMIZATION
                response["message"] = "Wypełnienie OK. Przejdź do optymalizacji docisku."
                response["next_phase"] = state.phase.value
            elif state.phase == OptimizationPhase.DEFECT_ELIMINATION:
                state.phase = OptimizationPhase.HOLDING_OPTIMIZATION
                response["message"] = "Wada wyeliminowana. Przejdź do optymalizacji docisku."
                response["next_phase"] = state.phase.value
        
        elif result == "short_shot":
            state.phase = OptimizationPhase.FILL_OPTIMIZATION
            response["message"] = "Niedolew - rozpocznij optymalizację wypełnienia."
            response["adjustments"] = self._get_adjustments("short_shot")
            response["next_phase"] = state.phase.value
        
        elif result in ["flash", "sink_marks", "silver_streaks", "weld_lines", "burn_marks", "warpage"]:
            state.phase = OptimizationPhase.DEFECT_ELIMINATION
            response["message"] = f"Wykryto wadę: {result}. Wykonaj korekty."
            response["adjustments"] = self._get_adjustments(result)
            response["next_phase"] = state.phase.value
        
        elif result == "deformation":
            # Przy teście chłodzenia - za krótki czas
            response["message"] = "Deformacja - czas chłodzenia za krótki."
            response["adjustments"] = self._get_adjustments("deformation")
        
        return response
    
    def record_weight_test(
        self,
        project_id: str,
        holding_pressure_bar: int,
        weights: List[float]
    ) -> Dict[str, Any]:
        """
        Zapisz wynik testu wagowego docisku.
        """
        state = self.get_state(project_id)
        
        weight_avg = statistics.mean(weights)
        weight_std = statistics.stdev(weights) if len(weights) > 1 else 0
        
        # Sprawdź czy waga się ustabilizowała (odch. std < 0.5% średniej)
        is_stable = weight_std < (weight_avg * 0.005)
        
        test = WeightTestResult(
            holding_pressure_bar=holding_pressure_bar,
            weights=weights,
            weight_avg=weight_avg,
            weight_std=weight_std,
            is_stable=is_stable,
        )
        state.weight_tests.append(test)
        
        response = {
            "test_number": len(state.weight_tests),
            "holding_pressure_bar": holding_pressure_bar,
            "weight_avg": round(weight_avg, 2),
            "weight_std": round(weight_std, 3),
            "is_stable": is_stable,
        }
        
        # Sprawdź czy mamy stabilizację przez 2 kolejne testy
        if len(state.weight_tests) >= 2:
            last_two = state.weight_tests[-2:]
            if all(t.is_stable for t in last_two):
                # Sprawdź czy waga się nie zmienia między testami
                weight_change = abs(last_two[1].weight_avg - last_two[0].weight_avg)
                if weight_change < (last_two[0].weight_avg * 0.003):  # <0.3% zmiana
                    state.optimal_holding_pressure = last_two[0].holding_pressure_bar
                    state.phase = OptimizationPhase.COOLING_OPTIMIZATION
                    response["message"] = (
                        f"Waga ustabilizowana przy {state.optimal_holding_pressure} bar. "
                        "Przejdź do optymalizacji chłodzenia."
                    )
                    response["optimal_holding_pressure"] = state.optimal_holding_pressure
                    response["next_phase"] = state.phase.value
                    return response
        
        # Sugestia następnego testu
        response["suggestion"] = f"Zwiększ docisk o 50 bar i powtórz test"
        response["next_pressure"] = holding_pressure_bar + 50
        
        return response
    
    def record_cooling_test(
        self,
        project_id: str,
        cooling_time_s: float,
        result: str  # "ok" or "deformation"
    ) -> Dict[str, Any]:
        """
        Zapisz wynik testu czasu chłodzenia.
        """
        state = self.get_state(project_id)
        
        if result == "deformation":
            # Wróć do poprzedniego czasu + 1s marginesu
            optimal_time = cooling_time_s + 2 + 1  # +2s (krok który zawiódł) +1s margines
            state.optimal_cooling_time = optimal_time
            state.phase = OptimizationPhase.VALIDATION
            
            return {
                "result": "deformation",
                "optimal_cooling_time": optimal_time,
                "message": f"Optymalny czas chłodzenia: {optimal_time}s. Przejdź do walidacji.",
                "next_phase": state.phase.value,
            }
        else:
            return {
                "result": "ok",
                "current_cooling_time": cooling_time_s,
                "suggestion": f"Zmniejsz czas chłodzenia o 2s (do {cooling_time_s - 2}s) i sprawdź ponownie",
                "next_cooling_time": cooling_time_s - 2,
            }
    
    def update_validation_check(
        self,
        project_id: str,
        check_item: str,
        passed: bool
    ) -> Dict[str, Any]:
        """
        Aktualizuj checklist walidacji.
        """
        state = self.get_state(project_id)
        state.validation_checks[check_item] = passed
        
        # Sprawdź czy wszystkie przeszły
        required_checks = ["weight_stable", "dimensions_ok", "visual_ok", "cycle_acceptable"]
        all_passed = all(state.validation_checks.get(c, False) for c in required_checks)
        
        if all_passed:
            state.phase = OptimizationPhase.COMPLETE
            return {
                "all_checks_passed": True,
                "message": "Wszystkie walidacje przeszły! Optymalizacja zakończona.",
                "next_phase": state.phase.value,
            }
        
        return {
            "check_item": check_item,
            "passed": passed,
            "remaining_checks": [c for c in required_checks if not state.validation_checks.get(c, False)],
        }
    
    def get_adjustments_for_defect(self, defect_type: str) -> Dict[str, Any]:
        """
        Pobierz rekomendowane korekty dla typu wady.
        """
        return self._get_adjustments(defect_type)
    
    def _get_adjustments(self, defect_type: str) -> Dict[str, Any]:
        """Helper - pobierz korekty z ADJUSTMENT_RULES."""
        
        if defect_type not in ADJUSTMENT_RULES:
            return {
                "error": f"Unknown defect type: {defect_type}",
                "available_types": list(ADJUSTMENT_RULES.keys())
            }
        
        rules = ADJUSTMENT_RULES[defect_type]
        
        return {
            "defect_type": defect_type,
            "description": rules.get("description"),
            "priority_adjustments": [
                {
                    "parameter": adj.parameter,
                    "direction": adj.direction.value,
                    "amount": adj.amount,
                    "reason": adj.reason,
                    "priority": adj.priority,
                }
                for adj in rules.get("priority_adjustments", [])
            ],
            "check_first": rules.get("check_first", []),
            "critical_note": rules.get("critical_note"),
            "design_note": rules.get("design_note"),
            "material_notes": rules.get("material_specific", {}),
        }
    
    def get_optimization_summary(self, project_id: str) -> Dict[str, Any]:
        """
        Podsumowanie optymalizacji.
        """
        state = self.get_state(project_id)
        
        return {
            "project_id": project_id,
            "phase": state.phase.value,
            "trials_count": len(state.trials),
            "trials_summary": {
                "ok": sum(1 for t in state.trials if t.result == TrialResult.OK),
                "short_shot": sum(1 for t in state.trials if t.result == TrialResult.SHORT_SHOT),
                "defects": sum(1 for t in state.trials if t.result not in [TrialResult.OK, TrialResult.SHORT_SHOT]),
            },
            "weight_tests_count": len(state.weight_tests),
            "optimal_holding_pressure": state.optimal_holding_pressure,
            "optimal_cooling_time": state.optimal_cooling_time,
            "validation_status": state.validation_checks,
            "is_complete": state.phase == OptimizationPhase.COMPLETE,
        }


# =============================================================================
# SINGLETON
# =============================================================================

_service: Optional[OptimizationWizardService] = None


def get_optimization_wizard_service() -> OptimizationWizardService:
    """Get singleton OptimizationWizardService."""
    global _service
    if _service is None:
        _service = OptimizationWizardService()
    return _service
