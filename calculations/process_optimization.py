"""
PROCESS OPTIMIZATION ENGINE
===========================

Silnik optymalizacji procesu integrujący wszystkie moduły ARGUS.

Workflow technologa:
1. Wprowadź dane części i materiału
2. Uzyskaj zalecane parametry startowe
3. Zidentyfikuj potencjalne problemy
4. Optymalizuj proces
5. Zapisz recepturę

Ten moduł łączy:
- startup_parameters (parametry wg grubości ścianki)
- parameter_correlation (matryca wpływów)
- startup_checklists (checklisty)
- setup_cards (karty procesu)
- defects_troubleshooting (rozwiązywanie problemów)
- unit_converter (konwersja jednostek)

Author: ARGUS System
Version: 1.0
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Tuple
from enum import Enum
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

# Import modułów ARGUS
from .startup_parameters import (
    get_startup_parameters,
    get_wall_thickness_recommendations,
    calculate_cooling_time,
    classify_wall_thickness,
    StartupParameters,
    WallThicknessCategory,
    MATERIAL_TEMPERATURES,
)
from .parameter_correlation import (
    get_defect_solutions,
    predict_change_effects,
    get_parameter_impact_summary,
    ProcessParameter,
    DefectType,
    EffectLevel,
)
from .startup_checklists import (
    get_checklist,
    get_critical_items,
    validate_checklist_results,
    ChecklistType,
    CheckItemPriority,
)
from .setup_cards import (
    SetupCardBuilder,
    SetupCard,
    export_setup_card_to_dict,
    export_setup_card_to_text,
)
from .unit_converter import (
    convert_pressure,
    convert_temperature,
    convert_force,
    PressureUnit,
    TemperatureUnit,
    ForceUnit,
    bar_to_psi,
    celsius_to_fahrenheit,
    kn_to_ton,
)


# =============================================================================
# ENUMERATIONS
# =============================================================================

class OptimizationGoal(str, Enum):
    """Cel optymalizacji."""
    MINIMIZE_CYCLE_TIME = "minimize_cycle_time"
    MINIMIZE_DEFECTS = "minimize_defects"
    MAXIMIZE_QUALITY = "maximize_quality"
    MINIMIZE_COST = "minimize_cost"
    BALANCE = "balance"


class ProcessStage(str, Enum):
    """Etap procesu."""
    INITIAL_SETUP = "initial_setup"
    FINE_TUNING = "fine_tuning"
    PRODUCTION = "production"
    TROUBLESHOOTING = "troubleshooting"


# =============================================================================
# DATA CLASSES
# =============================================================================

@dataclass
class PartSpecification:
    """Specyfikacja detalu."""
    part_number: str
    part_name: str
    material_id: str
    
    # Geometria
    wall_thickness_mm: float
    wall_thickness_min_mm: float = 0.0
    wall_thickness_max_mm: float = 0.0
    flow_length_mm: float = 100.0
    projected_area_cm2: float = 0.0
    part_volume_cm3: float = 0.0
    
    # Jakość
    surface_requirement: str = "standard"  # "technical", "standard", "high_gloss"
    dimensional_tolerance: str = "standard"  # "loose", "standard", "tight"
    
    # Masa (opcjonalnie - do walidacji)
    expected_weight_g: float = 0.0


@dataclass
class MoldSpecification:
    """Specyfikacja formy."""
    mold_id: str
    mold_name: str
    num_cavities: int
    
    # Wymiary
    stack_height_mm: float = 0.0
    
    # Wlew
    gate_type: str = "edge"
    hot_runner: bool = False
    
    # Chłodzenie
    cooling_circuits: int = 2
    
    # Wymagania
    min_clamping_force_kn: float = 0.0


@dataclass
class MachineCapabilities:
    """Możliwości maszyny."""
    machine_id: str
    machine_name: str
    
    # Siła zwarcia
    clamping_force_kn: float
    
    # Jednostka wtrysku
    screw_diameter_mm: float
    max_shot_volume_cm3: float
    max_injection_pressure_bar: float
    max_injection_speed_mm_s: float
    
    # Temperatury
    max_barrel_temp_c: float = 400.0
    max_mold_temp_c: float = 180.0


@dataclass
class ProcessRecommendation:
    """Rekomendacja procesowa."""
    parameter: str
    current_value: float
    recommended_value: float
    unit: str
    reason: str
    priority: str  # "critical", "important", "optional"
    expected_improvement: str


@dataclass
class OptimizationResult:
    """Wynik optymalizacji procesu."""
    # Status
    success: bool
    stage: ProcessStage
    
    # Parametry startowe
    startup_params: Optional[StartupParameters] = None
    
    # Rekomendacje
    recommendations: List[ProcessRecommendation] = field(default_factory=list)
    
    # Ostrzeżenia
    warnings: List[str] = field(default_factory=list)
    
    # Checklist
    required_checklist: Optional[ChecklistType] = None
    
    # Potencjalne problemy
    potential_issues: List[Dict[str, Any]] = field(default_factory=list)
    
    # Karta procesu (jeśli wygenerowana)
    setup_card: Optional[SetupCard] = None
    
    # Metadata
    generated_at: datetime = field(default_factory=datetime.now)
    notes: List[str] = field(default_factory=list)


# =============================================================================
# PROCESS OPTIMIZATION ENGINE
# =============================================================================

class ProcessOptimizationEngine:
    """
    Silnik optymalizacji procesu wtrysku.
    
    Integruje wszystkie moduły ARGUS w spójny workflow.
    """
    
    def __init__(self):
        self._part_spec: Optional[PartSpecification] = None
        self._mold_spec: Optional[MoldSpecification] = None
        self._machine: Optional[MachineCapabilities] = None
        self._current_params: Optional[StartupParameters] = None
        self._current_defects: List[DefectType] = []
        self._optimization_goal: OptimizationGoal = OptimizationGoal.BALANCE
    
    def set_part_specification(self, spec: PartSpecification) -> 'ProcessOptimizationEngine':
        """Ustawia specyfikację detalu."""
        self._part_spec = spec
        return self
    
    def set_mold_specification(self, spec: MoldSpecification) -> 'ProcessOptimizationEngine':
        """Ustawia specyfikację formy."""
        self._mold_spec = spec
        return self
    
    def set_machine(self, machine: MachineCapabilities) -> 'ProcessOptimizationEngine':
        """Ustawia maszynę."""
        self._machine = machine
        return self
    
    def set_optimization_goal(self, goal: OptimizationGoal) -> 'ProcessOptimizationEngine':
        """Ustawia cel optymalizacji."""
        self._optimization_goal = goal
        return self
    
    def report_defect(self, defect: DefectType) -> 'ProcessOptimizationEngine':
        """Zgłasza wystąpienie wady."""
        if defect not in self._current_defects:
            self._current_defects.append(defect)
        return self
    
    def clear_defects(self) -> 'ProcessOptimizationEngine':
        """Czyści listę zgłoszonych wad."""
        self._current_defects = []
        return self
    
    def generate_initial_parameters(self) -> OptimizationResult:
        """
        Generuje początkowe parametry procesu.
        
        Krok 1 workflow technologa.
        """
        result = OptimizationResult(
            success=True,
            stage=ProcessStage.INITIAL_SETUP,
        )
        
        if not self._part_spec:
            result.success = False
            result.warnings.append("Brak specyfikacji detalu")
            return result
        
        # Pobierz parametry startowe
        try:
            params = get_startup_parameters(
                material_id=self._part_spec.material_id,
                wall_thickness_mm=self._part_spec.wall_thickness_mm,
                flow_length_mm=self._part_spec.flow_length_mm,
            )
            result.startup_params = params
            self._current_params = params
            
            # Dodaj ostrzeżenia z parametrów
            result.warnings.extend(params.warnings)
            result.notes.extend(params.notes)
            
        except Exception as e:
            result.success = False
            result.warnings.append(f"Błąd generowania parametrów: {str(e)}")
            return result
        
        # Sprawdź zgodność z maszyną
        if self._machine:
            machine_warnings = self._validate_machine_compatibility(params)
            result.warnings.extend(machine_warnings)
        
        # Sprawdź wymagania formy
        if self._mold_spec:
            mold_warnings = self._validate_mold_requirements(params)
            result.warnings.extend(mold_warnings)
        
        # Określ wymaganą checklistę
        result.required_checklist = ChecklistType.PRE_PRODUCTION
        
        # Zidentyfikuj potencjalne problemy na podstawie geometrii
        potential_issues = self._identify_potential_issues()
        result.potential_issues = potential_issues
        
        return result
    
    def troubleshoot_defects(self) -> OptimizationResult:
        """
        Analizuje zgłoszone wady i generuje rekomendacje.
        
        Krok troubleshooting.
        """
        result = OptimizationResult(
            success=True,
            stage=ProcessStage.TROUBLESHOOTING,
        )
        
        if not self._current_defects:
            result.notes.append("Brak zgłoszonych wad do analizy")
            return result
        
        all_recommendations = []
        
        for defect in self._current_defects:
            # Pobierz rozwiązania dla wady
            solutions = get_defect_solutions(defect)
            
            for sol in solutions[:3]:  # Top 3 rozwiązania dla każdej wady
                param_info = sol.get("param_info")
                if param_info:
                    rec = ProcessRecommendation(
                        parameter=param_info.name_pl,
                        current_value=0.0,  # Nieznana aktualna wartość
                        recommended_value=0.0,
                        unit=param_info.unit,
                        reason=f"Redukcja wady: {defect.value}",
                        priority="critical" if sol["effectiveness"] == 2 else "important",
                        expected_improvement=sol["notes"],
                    )
                    rec.parameter = f"{sol['action_pl']} {param_info.name_pl}"
                    all_recommendations.append(rec)
        
        # Usuń duplikaty i posortuj wg priorytetu
        seen = set()
        unique_recs = []
        for rec in all_recommendations:
            if rec.parameter not in seen:
                seen.add(rec.parameter)
                unique_recs.append(rec)
        
        result.recommendations = sorted(
            unique_recs,
            key=lambda x: 0 if x.priority == "critical" else 1
        )
        
        return result
    
    def optimize_for_goal(self) -> OptimizationResult:
        """
        Optymalizuje parametry pod kątem wybranego celu.
        """
        result = OptimizationResult(
            success=True,
            stage=ProcessStage.FINE_TUNING,
        )
        
        if not self._current_params:
            result.success = False
            result.warnings.append("Najpierw wygeneruj parametry startowe")
            return result
        
        recommendations = []
        
        if self._optimization_goal == OptimizationGoal.MINIMIZE_CYCLE_TIME:
            recommendations = self._optimize_for_cycle_time()
        
        elif self._optimization_goal == OptimizationGoal.MINIMIZE_DEFECTS:
            recommendations = self._optimize_for_quality()
        
        elif self._optimization_goal == OptimizationGoal.MAXIMIZE_QUALITY:
            recommendations = self._optimize_for_quality()
        
        elif self._optimization_goal == OptimizationGoal.MINIMIZE_COST:
            recommendations = self._optimize_for_cost()
        
        else:  # BALANCE
            recommendations = self._optimize_balanced()
        
        result.recommendations = recommendations
        
        return result
    
    def generate_setup_card(
        self,
        creator_name: str = "ARGUS System"
    ) -> OptimizationResult:
        """
        Generuje kartę ustawień procesu.
        """
        result = OptimizationResult(
            success=True,
            stage=ProcessStage.PRODUCTION,
        )
        
        if not self._current_params or not self._part_spec:
            result.success = False
            result.warnings.append("Brak wymaganych danych do wygenerowania karty")
            return result
        
        params = self._current_params
        part = self._part_spec
        
        # Użyj buildera
        builder = SetupCardBuilder()
        
        # Podstawowe info
        builder.set_part_info(
            part_number=part.part_number,
            part_name=part.part_name,
            part_revision="A"
        )
        
        if self._mold_spec:
            builder.set_mold_info(
                mold_id=self._mold_spec.mold_id,
                mold_name=self._mold_spec.mold_name,
                num_cavities=self._mold_spec.num_cavities
            )
        
        # Materiał
        material_temps = MATERIAL_TEMPERATURES.get(part.material_id, {})
        builder.set_material(
            material_id=part.material_id,
            material_name=part.material_id,
            supplier="",
            grade="",
            drying_required=part.material_id.startswith("PA") or part.material_id.startswith("PC"),
            melt_temp_range=material_temps.get("melt_temp_range", (0, 0)),
            mold_temp_range=material_temps.get("mold_temp_range", (0, 0)),
        )
        
        # Temperatury
        builder.set_temperatures(
            barrel_zones=[
                params.barrel_zone_1_c,
                params.barrel_zone_2_c,
                params.barrel_zone_3_c,
                params.barrel_zone_4_c,
            ],
            nozzle=params.nozzle_temp_c,
            mold_fixed=params.mold_temp_c,
            mold_moving=params.mold_temp_c,
        )
        
        # Wtrysk
        builder.set_injection(
            peak_pressure=params.injection_pressure_bar,
            pack_pressure=params.holding_pressure_bar,
            fill_time=params.injection_time_s,
            shot_volume=part.part_volume_cm3 if part.part_volume_cm3 > 0 else 50.0,
            cushion_volume=params.cushion_mm * 3.14 * (22.5**2) / 1000,  # Przybliżenie dla Ø45
            transfer_position=params.cushion_mm + 10,
            transfer_percent=params.vp_switchover_percent,
        )
        
        # Docisk
        builder.set_holding(
            pressure=params.holding_pressure_bar,
            time=params.holding_time_s,
        )
        
        # Chłodzenie
        builder.set_cooling(
            cooling_time=params.cooling_time_s,
        )
        
        # Jakość
        builder.set_quality_targets(
            part_weight=part.expected_weight_g if part.expected_weight_g > 0 else 0.0,
            weight_tolerance=part.expected_weight_g * 0.01 if part.expected_weight_g > 0 else 0.0,
        )
        
        # Czas cyklu
        builder.set_cycle_time(params.cycle_time_s)
        
        # Twórca
        builder.set_creator(creator_name)
        
        # Notatki i ostrzeżenia
        for note in params.notes:
            builder.add_note(note)
        for warning in params.warnings:
            builder.add_warning(warning)
        
        # Zbuduj kartę
        card = builder.build()
        result.setup_card = card
        
        return result
    
    def get_full_workflow_summary(self) -> Dict[str, Any]:
        """
        Generuje pełne podsumowanie workflow.
        """
        summary = {
            "part": None,
            "mold": None,
            "machine": None,
            "parameters": None,
            "current_defects": [d.value for d in self._current_defects],
            "optimization_goal": self._optimization_goal.value,
            "checklist_required": None,
            "recommendations": [],
        }
        
        if self._part_spec:
            summary["part"] = {
                "number": self._part_spec.part_number,
                "name": self._part_spec.part_name,
                "material": self._part_spec.material_id,
                "wall_thickness_mm": self._part_spec.wall_thickness_mm,
            }
        
        if self._mold_spec:
            summary["mold"] = {
                "id": self._mold_spec.mold_id,
                "name": self._mold_spec.mold_name,
                "cavities": self._mold_spec.num_cavities,
            }
        
        if self._machine:
            summary["machine"] = {
                "id": self._machine.machine_id,
                "name": self._machine.machine_name,
                "clamping_kn": self._machine.clamping_force_kn,
            }
        
        if self._current_params:
            summary["parameters"] = {
                "melt_temp_c": self._current_params.melt_temp_c,
                "mold_temp_c": self._current_params.mold_temp_c,
                "injection_speed_mm_s": self._current_params.injection_speed_mm_s,
                "injection_pressure_bar": self._current_params.injection_pressure_bar,
                "holding_pressure_bar": self._current_params.holding_pressure_bar,
                "cooling_time_s": self._current_params.cooling_time_s,
                "cycle_time_s": self._current_params.cycle_time_s,
            }
        
        return summary
    
    # =========================================================================
    # PRIVATE METHODS
    # =========================================================================
    
    def _validate_machine_compatibility(
        self,
        params: StartupParameters
    ) -> List[str]:
        """Waliduje zgodność parametrów z maszyną."""
        warnings = []
        
        if not self._machine:
            return warnings
        
        # Sprawdź temperaturę
        if params.melt_temp_c > self._machine.max_barrel_temp_c:
            warnings.append(
                f"⚠️ Temperatura stopu ({params.melt_temp_c}°C) przekracza "
                f"max maszyny ({self._machine.max_barrel_temp_c}°C)"
            )
        
        # Sprawdź ciśnienie
        if params.injection_pressure_bar > self._machine.max_injection_pressure_bar:
            warnings.append(
                f"⚠️ Ciśnienie wtrysku ({params.injection_pressure_bar} bar) przekracza "
                f"max maszyny ({self._machine.max_injection_pressure_bar} bar)"
            )
        
        # Sprawdź prędkość
        if params.injection_speed_mm_s > self._machine.max_injection_speed_mm_s:
            warnings.append(
                f"⚠️ Prędkość wtrysku ({params.injection_speed_mm_s} mm/s) przekracza "
                f"max maszyny ({self._machine.max_injection_speed_mm_s} mm/s)"
            )
        
        return warnings
    
    def _validate_mold_requirements(
        self,
        params: StartupParameters
    ) -> List[str]:
        """Waliduje wymagania formy."""
        warnings = []
        
        if not self._mold_spec or not self._machine:
            return warnings
        
        # Sprawdź siłę zwarcia
        if self._mold_spec.min_clamping_force_kn > 0:
            if self._machine.clamping_force_kn < self._mold_spec.min_clamping_force_kn:
                warnings.append(
                    f"⚠️ Siła zwarcia maszyny ({self._machine.clamping_force_kn} kN) "
                    f"mniejsza niż wymagana dla formy ({self._mold_spec.min_clamping_force_kn} kN)"
                )
        
        return warnings
    
    def _identify_potential_issues(self) -> List[Dict[str, Any]]:
        """Identyfikuje potencjalne problemy na podstawie specyfikacji."""
        issues = []
        
        if not self._part_spec:
            return issues
        
        part = self._part_spec
        
        # Thin-wall issues
        wall_category = classify_wall_thickness(
            part.material_id,
            part.wall_thickness_mm
        )
        
        if wall_category == WallThicknessCategory.THIN_WALL:
            issues.append({
                "type": "thin_wall",
                "description": "Thin-wall molding wymaga wysokich prędkości wtrysku",
                "risk": "short_shot",
                "recommendation": "Upewnij się, że maszyna ma wystarczającą prędkość wtrysku",
            })
        
        # Thick-wall issues
        if wall_category == WallThicknessCategory.THICK_WALL:
            issues.append({
                "type": "thick_wall",
                "description": "Grube ścianki wymagają długiego czasu chłodzenia",
                "risk": "sink_marks, voids",
                "recommendation": "Zastosuj profil docisku i wydłuż czas chłodzenia",
            })
        
        # Długa droga płynięcia
        if part.flow_length_mm > 150:
            issues.append({
                "type": "long_flow",
                "description": f"Długa droga płynięcia ({part.flow_length_mm}mm)",
                "risk": "short_shot, weld_lines",
                "recommendation": "Rozważ wyższą temperaturę stopu i formy",
            })
        
        # Materiały higroskopijne
        if part.material_id.startswith("PA") or part.material_id.startswith("PC"):
            issues.append({
                "type": "hygroscopic",
                "description": f"Materiał {part.material_id} jest higroskopijny",
                "risk": "silver_streaks, degradation",
                "recommendation": "KRYTYCZNE: Sprawdź wilgotność przed produkcją!",
            })
        
        return issues
    
    def _optimize_for_cycle_time(self) -> List[ProcessRecommendation]:
        """Optymalizuje pod kątem czasu cyklu."""
        recommendations = []
        
        if not self._current_params:
            return recommendations
        
        params = self._current_params
        
        # Redukcja czasu chłodzenia (jeśli możliwe)
        if params.cooling_time_s > 15:
            recommendations.append(ProcessRecommendation(
                parameter="Czas chłodzenia",
                current_value=params.cooling_time_s,
                recommended_value=params.cooling_time_s * 0.9,
                unit="s",
                reason="Redukcja czasu cyklu",
                priority="important",
                expected_improvement="Skrócenie cyklu o ~10% (sprawdź jakość!)",
            ))
        
        # Zwiększenie prędkości wtrysku
        recommendations.append(ProcessRecommendation(
            parameter="Prędkość wtrysku",
            current_value=params.injection_speed_mm_s,
            recommended_value=params.injection_speed_mm_s * 1.1,
            unit="mm/s",
            reason="Skrócenie fazy wtrysku",
            priority="optional",
            expected_improvement="Skrócenie fazy wtrysku (uwaga na burn marks!)",
        ))
        
        return recommendations
    
    def _optimize_for_quality(self) -> List[ProcessRecommendation]:
        """Optymalizuje pod kątem jakości."""
        recommendations = []
        
        if not self._current_params:
            return recommendations
        
        params = self._current_params
        
        # Wyższa temperatura formy dla lepszego połysku
        recommendations.append(ProcessRecommendation(
            parameter="Temperatura formy",
            current_value=params.mold_temp_c,
            recommended_value=params.mold_temp_c + 10,
            unit="°C",
            reason="Poprawa jakości powierzchni",
            priority="important",
            expected_improvement="Lepszy połysk, silniejsze linie łączenia",
        ))
        
        # Wydłużenie czasu docisku
        recommendations.append(ProcessRecommendation(
            parameter="Czas docisku",
            current_value=params.holding_time_s,
            recommended_value=params.holding_time_s * 1.15,
            unit="s",
            reason="Lepsza kompensacja skurczu",
            priority="important",
            expected_improvement="Redukcja zapadnięć i pustych miejsc",
        ))
        
        return recommendations
    
    def _optimize_for_cost(self) -> List[ProcessRecommendation]:
        """Optymalizuje pod kątem kosztów."""
        recommendations = []
        
        if not self._current_params:
            return recommendations
        
        params = self._current_params
        
        # Niższa temperatura (oszczędność energii)
        recommendations.append(ProcessRecommendation(
            parameter="Temperatura stopu",
            current_value=params.melt_temp_c,
            recommended_value=max(params.melt_temp_range[0], params.melt_temp_c - 10),
            unit="°C",
            reason="Oszczędność energii",
            priority="optional",
            expected_improvement="Redukcja zużycia energii (sprawdź jakość!)",
        ))
        
        # Krótszy cykl
        recommendations.append(ProcessRecommendation(
            parameter="Czas cyklu",
            current_value=params.cycle_time_s,
            recommended_value=params.cycle_time_s * 0.95,
            unit="s",
            reason="Zwiększenie produktywności",
            priority="important",
            expected_improvement="Więcej sztuk na zmianę",
        ))
        
        return recommendations
    
    def _optimize_balanced(self) -> List[ProcessRecommendation]:
        """Optymalizacja zbalansowana."""
        recommendations = []
        
        # Połączenie najważniejszych rekomendacji
        quality_recs = self._optimize_for_quality()
        cycle_recs = self._optimize_for_cycle_time()
        
        # Weź po jednej z każdej kategorii
        if quality_recs:
            recommendations.append(quality_recs[0])
        if cycle_recs:
            recommendations.append(cycle_recs[0])
        
        return recommendations


# =============================================================================
# CONVENIENCE FUNCTIONS
# =============================================================================

def quick_parameter_lookup(
    material_id: str,
    wall_thickness_mm: float
) -> Dict[str, Any]:
    """
    Szybkie wyszukiwanie parametrów.
    
    Args:
        material_id: Identyfikator materiału (np. "PA66_GF30")
        wall_thickness_mm: Grubość ścianki [mm]
    
    Returns:
        Słownik z kluczowymi parametrami
    """
    params = get_startup_parameters(material_id, wall_thickness_mm)
    
    return {
        "material": material_id,
        "wall_thickness_mm": wall_thickness_mm,
        "wall_category": params.wall_category.value,
        "temperatures": {
            "melt_c": params.melt_temp_c,
            "melt_range_c": params.melt_temp_range,
            "mold_c": params.mold_temp_c,
            "mold_range_c": params.mold_temp_range,
            "barrel_profile_c": [
                params.barrel_zone_1_c,
                params.barrel_zone_2_c,
                params.barrel_zone_3_c,
                params.barrel_zone_4_c,
            ],
        },
        "injection": {
            "speed_mm_s": params.injection_speed_mm_s,
            "speed_range_mm_s": params.injection_speed_range,
            "pressure_bar": params.injection_pressure_bar,
            "profile": params.injection_speed_profile,
        },
        "holding": {
            "pressure_bar": params.holding_pressure_bar,
            "pressure_percent": params.holding_pressure_percent,
            "time_s": params.holding_time_s,
        },
        "timing": {
            "cooling_s": params.cooling_time_s,
            "cycle_s": params.cycle_time_s,
        },
        "vp_switchover_percent": params.vp_switchover_percent,
        "warnings": params.warnings,
        "notes": params.notes,
    }


def quick_defect_solutions(defect_name: str) -> List[Dict[str, str]]:
    """
    Szybkie wyszukiwanie rozwiązań dla wady.
    
    Args:
        defect_name: Nazwa wady (np. "sink_marks", "flash")
    
    Returns:
        Lista rozwiązań
    """
    try:
        defect = DefectType(defect_name)
    except ValueError:
        return [{"error": f"Nieznana wada: {defect_name}"}]
    
    solutions = get_defect_solutions(defect)
    
    return [
        {
            "action": f"{sol['action_pl']} {sol['param_info'].name_pl if sol.get('param_info') else sol['parameter'].value}",
            "effectiveness": "★★" if sol["effectiveness"] == 2 else "★",
            "notes": sol.get("notes", ""),
        }
        for sol in solutions[:5]
    ]


# =============================================================================
# MAIN (TEST)
# =============================================================================

if __name__ == "__main__":
    logger.info("=" * 70)
    logger.info("PROCESS OPTIMIZATION ENGINE - TEST")
    logger.info("=" * 70)
    
    # Utwórz silnik
    engine = ProcessOptimizationEngine()
    
    # Ustaw specyfikacje
    part = PartSpecification(
        part_number="PN-12345",
        part_name="Obudowa ECU",
        material_id="PA66_GF30",
        wall_thickness_mm=2.5,
        flow_length_mm=120,
        projected_area_cm2=150,
        part_volume_cm3=45,
        surface_requirement="standard",
        expected_weight_g=55,
    )
    
    mold = MoldSpecification(
        mold_id="M-001",
        mold_name="Forma obudowy 4gn",
        num_cavities=4,
        hot_runner=True,
        min_clamping_force_kn=2000,
    )
    
    machine = MachineCapabilities(
        machine_id="INJ-05",
        machine_name="ENGEL Victory 330",
        clamping_force_kn=3300,
        screw_diameter_mm=45,
        max_shot_volume_cm3=350,
        max_injection_pressure_bar=2200,
        max_injection_speed_mm_s=300,
    )
    
    # Skonfiguruj silnik
    engine.set_part_specification(part)
    engine.set_mold_specification(mold)
    engine.set_machine(machine)
    engine.set_optimization_goal(OptimizationGoal.BALANCE)
    
    # Krok 1: Wygeneruj parametry startowe
    logger.info("\n--- KROK 1: Parametry startowe ---")
    result = engine.generate_initial_parameters()
    
    if result.startup_params:
        p = result.startup_params
        logger.info(f"Materiał: {p.material_id}, Grubość: {p.wall_thickness_mm}mm ({p.wall_category.value})")
        logger.info(f"Temp. stopu: {p.melt_temp_c}°C")
        logger.info(f"Temp. formy: {p.mold_temp_c}°C")
        logger.info(f"Prędkość wtrysku: {p.injection_speed_mm_s} mm/s")
        logger.info(f"Ciśnienie wtrysku: {p.injection_pressure_bar} bar")
        logger.info(f"Czas cyklu: {p.cycle_time_s} s")
    
    if result.warnings:
        logger.info("\nOstrzeżenia:")
        for w in result.warnings:
            logger.info(f"  {w}")
    
    if result.potential_issues:
        logger.info("\nPotencjalne problemy:")
        for issue in result.potential_issues:
            logger.info(f"  - {issue['description']}")
    
    # Krok 2: Symuluj wystąpienie wady
    logger.info("\n--- KROK 2: Troubleshooting (sink marks) ---")
    engine.report_defect(DefectType.SINK_MARKS)
    troubleshoot_result = engine.troubleshoot_defects()
    
    logger.info("Rekomendacje:")
    for rec in troubleshoot_result.recommendations[:3]:
        logger.info(f"  [{rec.priority}] {rec.parameter}")
        logger.info(f"    Powód: {rec.reason}")
    
    # Krok 3: Optymalizacja
    logger.info("\n--- KROK 3: Optymalizacja (BALANCE) ---")
    opt_result = engine.optimize_for_goal()
    
    for rec in opt_result.recommendations:
        logger.info(f"  {rec.parameter}: {rec.current_value} → {rec.recommended_value} {rec.unit}")
        logger.info(f"    {rec.expected_improvement}")
    
    # Krok 4: Wygeneruj kartę procesu
    logger.info("\n--- KROK 4: Generowanie karty procesu ---")
    card_result = engine.generate_setup_card("Jan Technolog")
    
    if card_result.setup_card:
        logger.info(f"Karta wygenerowana: {card_result.setup_card.card_id}")
        logger.info(f"Checksum: {card_result.setup_card.calculate_checksum()}")
    
    # Podsumowanie
    logger.info("\n--- PODSUMOWANIE WORKFLOW ---")
    summary = engine.get_full_workflow_summary()
    logger.info(f"Detal: {summary['part']['number']} - {summary['part']['name']}")
    logger.info(f"Materiał: {summary['part']['material']}")
    logger.info(f"Forma: {summary['mold']['name']} ({summary['mold']['cavities']} gn.)")
    logger.info(f"Maszyna: {summary['machine']['name']}")
