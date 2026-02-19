"""
Process Setup Service - Wirtualny Technolog Wtrysku.

Główny serwis prowadzący użytkownika przez proces ustawiania parametrów wtrysku:
1. Formularz projektu (część, materiał, forma, maszyna)
2. Obliczanie parametrów startowych
3. Wizard optymalizacji
4. Integracja z troubleshooting

Ten serwis to CORE ARGUS - replikuje wiedzę i metodykę doświadczonego technologa.
"""

import logging
import math
import uuid
from typing import Dict, Any, Optional, List, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum

logger = logging.getLogger(__name__)


# =============================================================================
# ENUMERATIONS
# =============================================================================

class ProjectPhase(str, Enum):
    """Faza projektu."""
    SETUP = "setup"                    # Wprowadzanie danych
    PARAMETERS_CALCULATED = "parameters_calculated"  # Parametry obliczone
    OPTIMIZATION = "optimization"      # W trakcie optymalizacji
    TROUBLESHOOTING = "troubleshooting"  # Rozwiązywanie problemów
    VALIDATED = "validated"            # Zatwierdzone
    PRODUCTION = "production"          # W produkcji


class OptimizationStep(str, Enum):
    """Krok w wizardzie optymalizacji."""
    INITIAL_TRIAL = "initial_trial"         # Pierwsza próba
    ACHIEVE_FILL = "achieve_fill"           # Uzyskanie wypełnienia
    DEFECT_IDENTIFICATION = "defect_id"     # Identyfikacja wad
    HOLDING_PRESSURE_OPT = "holding_opt"    # Optymalizacja docisku
    COOLING_TIME_OPT = "cooling_opt"        # Optymalizacja chłodzenia
    CYCLE_TIME_OPT = "cycle_opt"            # Optymalizacja cyklu
    VALIDATION = "validation"               # Walidacja końcowa
    COMPLETE = "complete"                   # Zakończone


class RunnerType(str, Enum):
    """Typ układu wlewowego."""
    COLD_RUNNER = "cold_runner"
    HOT_RUNNER = "hot_runner"


class GateType(str, Enum):
    """Typ wlewu."""
    EDGE = "edge"
    PIN = "pin"
    TUNNEL = "tunnel"
    VALVE = "valve"
    FAN = "fan"
    FILM = "film"


class InjectionSpeedClass(str, Enum):
    """Klasa prędkości wtrysku."""
    VERY_SLOW = "very_slow"    # <20 mm/s
    SLOW = "slow"              # 20-50 mm/s
    MEDIUM = "medium"          # 50-100 mm/s
    FAST = "fast"              # 100-200 mm/s
    VERY_FAST = "very_fast"    # >200 mm/s


# =============================================================================
# DATA CLASSES - Project Structure
# =============================================================================

@dataclass
class PartData:
    """Dane części."""
    name: str
    part_number: Optional[str] = None
    weight_g: float = 0.0
    volume_cm3: float = 0.0
    wall_thickness_mm: float = 2.0
    wall_thickness_min_mm: Optional[float] = None
    wall_thickness_max_mm: Optional[float] = None
    flow_length_mm: float = 100.0
    projected_area_cm2: float = 0.0
    surface_class: str = "standard"  # standard, technical, optical
    critical_dimensions: List[Dict[str, Any]] = field(default_factory=list)
    notes: str = ""


@dataclass
class MaterialData:
    """Dane materiału."""
    material_id: str
    manufacturer: Optional[str] = None
    grade: Optional[str] = None
    color: str = "natural"
    batch_number: Optional[str] = None
    # Parametry procesowe (z bazy lub podane)
    melt_temp_min_c: float = 200
    melt_temp_max_c: float = 280
    melt_temp_optimal_c: float = 240
    mold_temp_min_c: float = 20
    mold_temp_max_c: float = 80
    mold_temp_optimal_c: float = 50
    ejection_temp_c: float = 80
    # Właściwości
    density_solid: float = 1.0  # g/cm³
    thermal_diffusivity: float = 0.1  # mm²/s
    cavity_pressure_bar: float = 400
    shrinkage_pct: float = 1.0
    is_glass_filled: bool = False
    glass_content_pct: float = 0
    # Suszenie
    drying_required: bool = False
    drying_temp_c: Optional[float] = None
    drying_time_h: Optional[float] = None
    max_moisture_pct: Optional[float] = None


@dataclass
class MoldData:
    """Dane formy."""
    mold_number: str
    num_cavities: int = 1
    runner_type: RunnerType = RunnerType.COLD_RUNNER
    gate_type: GateType = GateType.EDGE
    gate_diameter_mm: Optional[float] = None
    hot_runner_zones: int = 0
    cooling_type: str = "conventional"  # conventional, conformal, baffles
    ejection_type: str = "pins"  # pins, stripper, air
    mold_temp_control: str = "water"  # water, oil


@dataclass
class MachineData:
    """Dane maszyny."""
    manufacturer: str
    model: str
    clamping_force_ton: float
    screw_diameter_mm: float
    max_shot_volume_cm3: float
    max_injection_pressure_bar: float = 2000
    max_injection_speed_mm_s: float = 200
    num_barrel_zones: int = 4
    # Obliczone wykorzystanie
    clamping_utilization_pct: float = 0
    shot_utilization_pct: float = 0


@dataclass
class BarrelTemperatures:
    """Temperatury stref cylindra."""
    zone_1: float  # Feed zone (lej)
    zone_2: float
    zone_3: float
    zone_4: float  # Metering zone (dozowanie)
    zone_5: Optional[float] = None  # Jeśli 5 stref
    nozzle: float = 0


@dataclass
class ProcessParameters:
    """Kompletne parametry procesu."""
    # Temperatury
    barrel_temps: BarrelTemperatures = None
    mold_temp_c: float = 0
    hot_runner_temp_c: Optional[float] = None
    
    # Dawkowanie
    shot_volume_cm3: float = 0
    metering_stroke_mm: float = 0
    cushion_mm: float = 5.0
    switchover_position_mm: float = 0
    decompression_mm: float = 3.0
    
    # Ciśnienia
    injection_pressure_bar: int = 0
    holding_pressure_1_bar: int = 0
    holding_pressure_2_bar: int = 0
    holding_pressure_1_pct: int = 0  # % ciśnienia wtrysku
    holding_pressure_2_pct: int = 0
    back_pressure_bar: int = 50
    
    # Prędkości
    injection_speed_mm_s: float = 0
    injection_speed_cm3_s: float = 0
    injection_speed_class: InjectionSpeedClass = InjectionSpeedClass.MEDIUM
    screw_rpm: int = 60
    
    # Czasy
    injection_time_s: float = 0
    holding_time_1_s: float = 0
    holding_time_2_s: float = 0
    cooling_time_s: float = 0
    mold_open_time_s: float = 2.0
    mold_close_time_s: float = 2.0
    cycle_time_s: float = 0
    cycles_per_hour: int = 0
    
    # Notatki i ostrzeżenia
    warnings: List[str] = field(default_factory=list)
    notes: List[str] = field(default_factory=list)


@dataclass
class TrialRecord:
    """Zapis pojedynczej próby."""
    trial_number: int
    timestamp: datetime
    parameters_snapshot: Dict[str, Any]
    result: str  # ok, short_shot, flash, defect, etc.
    defect_type: Optional[str] = None
    weight_g: Optional[float] = None
    weight_std_dev: Optional[float] = None
    notes: str = ""
    images: List[str] = field(default_factory=list)


@dataclass
class Project:
    """Kompletny projekt wtrysku."""
    id: str
    name: str
    created_at: datetime
    updated_at: datetime
    phase: ProjectPhase
    
    # Dane wejściowe
    part: PartData
    material: MaterialData
    mold: MoldData
    machine: MachineData
    
    # Obliczone parametry
    initial_parameters: Optional[ProcessParameters] = None
    current_parameters: Optional[ProcessParameters] = None
    final_parameters: Optional[ProcessParameters] = None
    
    # Optymalizacja
    optimization_step: OptimizationStep = OptimizationStep.INITIAL_TRIAL
    trials: List[TrialRecord] = field(default_factory=list)
    
    # Troubleshooting sessions
    troubleshooting_sessions: List[str] = field(default_factory=list)


# =============================================================================
# MATERIAL DATABASE INTEGRATION
# =============================================================================

def get_material_data(material_id: str) -> MaterialData:
    """
    Pobierz dane materiału z bazy.
    
    Integruje się z MATERIAL_PROCESS_PARAMS i PLASTIC_MATERIALS.
    """
    
    try:
        from argus.calculations.process_parameters import MATERIAL_PROCESS_PARAMS
        from argus.calculations.plastic_materials import PLASTIC_MATERIALS
    except ImportError:
        logger.warning("Material databases not available")
        return MaterialData(material_id=material_id)
    
    # Normalizuj ID - próbuj różne warianty (underscore i hyphen)
    mat_id_underscore = material_id.upper().replace("-", "_").replace(" ", "_")
    mat_id_hyphen = material_id.upper().replace("_", "-").replace(" ", "-")

    # Znajdź klucz w słowniku (może być z _ lub -)
    mat_id = mat_id_underscore  # Default
    if mat_id_underscore in MATERIAL_PROCESS_PARAMS:
        mat_id = mat_id_underscore
    elif mat_id_hyphen in MATERIAL_PROCESS_PARAMS:
        mat_id = mat_id_hyphen

    # Szukaj w process_parameters (pełniejsze dane)
    if mat_id in MATERIAL_PROCESS_PARAMS:
        params = MATERIAL_PROCESS_PARAMS[mat_id]
        
        is_gf = "GF" in mat_id or "_GF" in mat_id or "-GF" in mat_id
        gf_content = 0
        if is_gf:
            # Wyciągnij % GF z nazwy (np. PA66_GF30 -> 30)
            import re
            match = re.search(r'GF(\d+)', mat_id)
            if match:
                gf_content = int(match.group(1))
        
        return MaterialData(
            material_id=mat_id,
            melt_temp_min_c=params.get("melt_temp_min_c", 200),
            melt_temp_max_c=params.get("melt_temp_max_c", 280),
            melt_temp_optimal_c=params.get("melt_temp_optimal_c", 240),
            mold_temp_min_c=params.get("mold_temp_min_c", 20),
            mold_temp_max_c=params.get("mold_temp_max_c", 80),
            mold_temp_optimal_c=params.get("mold_temp_optimal_c", 50),
            ejection_temp_c=params.get("ejection_temp_c", 80),
            cavity_pressure_bar=params.get("injection_pressure_min_bar", 400),
            shrinkage_pct=(params.get("shrinkage_min_percent", 1) + params.get("shrinkage_max_percent", 2)) / 2,
            is_glass_filled=is_gf,
            glass_content_pct=gf_content,
            drying_required=params.get("drying_required", False),
            drying_temp_c=params.get("drying_temp_c"),
            drying_time_h=params.get("drying_time_hours"),
            max_moisture_pct=params.get("max_moisture_percent"),
        )
    
    # Fallback do plastic_materials
    if mat_id in PLASTIC_MATERIALS:
        mat = PLASTIC_MATERIALS[mat_id]
        return MaterialData(
            material_id=mat_id,
            manufacturer=mat.supplier,
            grade=mat.grade,
            melt_temp_min_c=mat.melt_temp_min,
            melt_temp_max_c=mat.melt_temp_max,
            melt_temp_optimal_c=(mat.melt_temp_min + mat.melt_temp_max) / 2,
            mold_temp_min_c=mat.coolant_temp_min,
            mold_temp_max_c=mat.coolant_temp_max,
            mold_temp_optimal_c=(mat.coolant_temp_min + mat.coolant_temp_max) / 2,
            density_solid=mat.density_solid / 1000,  # kg/m³ -> g/cm³
            thermal_diffusivity=mat.thermal_diffusivity * 1e6,  # m²/s -> mm²/s
            shrinkage_pct=(mat.shrinkage_min + mat.shrinkage_max) / 2,
            drying_required=mat.is_hygroscopic,
            drying_temp_c=mat.drying_temp,
            drying_time_h=mat.drying_time,
        )
    
    logger.warning(f"Material {material_id} not found in database")
    return MaterialData(material_id=material_id)


# =============================================================================
# THERMAL DIFFUSIVITY DATABASE
# =============================================================================

THERMAL_DIFFUSIVITY = {
    # mm²/s - do obliczeń czasu chłodzenia
    "PP": 0.096,
    "PE": 0.11,
    "PS": 0.078,
    "ABS": 0.084,
    "PC": 0.107,
    "PMMA": 0.097,
    "PA6": 0.078,
    "PA66": 0.075,
    "PA66_GF30": 0.12,
    "POM": 0.088,
    "PBT": 0.095,
    "PBT_GF30": 0.14,
    "PPO": 0.095,
    "PET": 0.078,
    "TPU": 0.12,
}


# =============================================================================
# PROCESS SETUP SERVICE
# =============================================================================

class ProcessSetupService:
    """
    Główny serwis wirtualnego technologa wtrysku.
    
    Funkcjonalności:
    - Tworzenie i zarządzanie projektami
    - Obliczanie parametrów startowych
    - Prowadzenie przez optymalizację
    - Integracja z troubleshooting
    """
    
    # In-memory storage (do zamiany na Redis/DB)
    _projects: Dict[str, Project] = {}
    
    # ==== PROJECT MANAGEMENT ====
    
    def create_project(
        self,
        name: str,
        part: Dict[str, Any],
        material_id: str,
        mold: Dict[str, Any],
        machine: Dict[str, Any],
        material_override: Optional[Dict[str, Any]] = None
    ) -> Project:
        """
        Utwórz nowy projekt wtrysku.
        
        Args:
            name: Nazwa projektu
            part: Dane części (dict)
            material_id: ID materiału (np. "PA66-GF30")
            mold: Dane formy (dict)
            machine: Dane maszyny (dict)
            material_override: Opcjonalne nadpisanie parametrów materiału
        
        Returns:
            Nowy projekt
        """
        
        project_id = str(uuid.uuid4())
        now = datetime.utcnow()
        
        # Pobierz dane materiału z bazy
        material_data = get_material_data(material_id)
        
        # Override jeśli podane
        if material_override:
            for key, value in material_override.items():
                if hasattr(material_data, key):
                    setattr(material_data, key, value)
        
        # Utwórz struktury danych
        part_data = PartData(
            name=part.get("name", "Unnamed Part"),
            part_number=part.get("part_number"),
            weight_g=part.get("weight_g", 0),
            volume_cm3=part.get("volume_cm3", 0),
            wall_thickness_mm=part.get("wall_thickness_mm", 2.0),
            wall_thickness_min_mm=part.get("wall_thickness_min_mm"),
            wall_thickness_max_mm=part.get("wall_thickness_max_mm"),
            flow_length_mm=part.get("flow_length_mm", 100),
            projected_area_cm2=part.get("projected_area_cm2", 0),
            surface_class=part.get("surface_class", "standard"),
        )
        
        mold_data = MoldData(
            mold_number=mold.get("mold_number", "MOLD-001"),
            num_cavities=mold.get("num_cavities", 1),
            runner_type=RunnerType(mold.get("runner_type", "cold_runner")),
            gate_type=GateType(mold.get("gate_type", "edge")),
            gate_diameter_mm=mold.get("gate_diameter_mm"),
            hot_runner_zones=mold.get("hot_runner_zones", 0),
            cooling_type=mold.get("cooling_type", "conventional"),
        )
        
        machine_data = MachineData(
            manufacturer=machine.get("manufacturer", "Unknown"),
            model=machine.get("model", "Unknown"),
            clamping_force_ton=machine.get("clamping_force_ton", 100),
            screw_diameter_mm=machine.get("screw_diameter_mm", 35),
            max_shot_volume_cm3=machine.get("max_shot_volume_cm3", 100),
            max_injection_pressure_bar=machine.get("max_injection_pressure_bar", 2000),
            max_injection_speed_mm_s=machine.get("max_injection_speed_mm_s", 200),
            num_barrel_zones=machine.get("num_barrel_zones", 4),
        )
        
        # Oblicz wykorzystanie maszyny
        if part_data.projected_area_cm2 > 0:
            required_clamping = self._estimate_clamping_force(
                part_data.projected_area_cm2,
                mold_data.num_cavities,
                material_data.cavity_pressure_bar
            )
            machine_data.clamping_utilization_pct = (
                required_clamping / machine_data.clamping_force_ton * 100
            )
        
        shot_volume = self._calculate_shot_volume(part_data, mold_data, material_data)
        machine_data.shot_utilization_pct = (
            shot_volume / machine_data.max_shot_volume_cm3 * 100
        )
        
        # Utwórz projekt
        project = Project(
            id=project_id,
            name=name,
            created_at=now,
            updated_at=now,
            phase=ProjectPhase.SETUP,
            part=part_data,
            material=material_data,
            mold=mold_data,
            machine=machine_data,
        )
        
        self._projects[project_id] = project
        
        logger.info(f"Created project {project_id}: {name}")
        return project
    
    def get_project(self, project_id: str) -> Optional[Project]:
        """Pobierz projekt."""
        return self._projects.get(project_id)
    
    def list_projects(self) -> List[Dict[str, Any]]:
        """Lista projektów."""
        return [
            {
                "id": p.id,
                "name": p.name,
                "phase": p.phase.value,
                "material": p.material.material_id,
                "created_at": p.created_at.isoformat(),
            }
            for p in self._projects.values()
        ]
    
    # ==== PARAMETER CALCULATION ====
    
    def calculate_initial_parameters(self, project_id: str) -> ProcessParameters:
        """
        Oblicz parametry startowe dla projektu.
        
        Implementuje pełny algorytm technologa:
        1. Temperatury cylindra (profil rosnący)
        2. Temperatura formy
        3. Dawka i punkt przełączenia
        4. Ciśnienia
        5. Prędkość wtrysku
        6. Czasy
        """
        
        project = self.get_project(project_id)
        if not project:
            raise ValueError(f"Project {project_id} not found")
        
        part = project.part
        material = project.material
        mold = project.mold
        machine = project.machine
        
        params = ProcessParameters()
        
        # 1. TEMPERATURY CYLINDRA
        params.barrel_temps = self._calculate_barrel_temperatures(material, machine)
        
        # 2. TEMPERATURA FORMY
        params.mold_temp_c = self._calculate_mold_temperature(material, part)
        
        # 3. TEMPERATURA HOT RUNNER
        if mold.runner_type == RunnerType.HOT_RUNNER:
            params.hot_runner_temp_c = material.melt_temp_optimal_c
        
        # 4. DAWKA
        params.shot_volume_cm3 = self._calculate_shot_volume(part, mold, material)
        screw_area = math.pi * (machine.screw_diameter_mm / 2) ** 2
        params.metering_stroke_mm = (params.shot_volume_cm3 * 1000 / screw_area)
        
        # 5. PODUSZKA (3-5% skoku lub min 3mm)
        params.cushion_mm = max(3.0, params.metering_stroke_mm * 0.05)
        params.metering_stroke_mm += params.cushion_mm
        
        # 6. PUNKT PRZEŁĄCZENIA V→P (90-98% wypełnienia)
        params.switchover_position_mm = params.cushion_mm + (
            (params.metering_stroke_mm - params.cushion_mm) * 0.05
        )  # 5% przed końcem = 95% wypełnienia
        
        # 7. CIŚNIENIA
        params.injection_pressure_bar = self._calculate_injection_pressure(
            material, part, mold
        )
        
        # Docisk jako % ciśnienia wtrysku
        if material.is_glass_filled:
            params.holding_pressure_1_pct = 70
            params.holding_pressure_2_pct = 50
        else:
            params.holding_pressure_1_pct = 60
            params.holding_pressure_2_pct = 40
        
        params.holding_pressure_1_bar = int(
            params.injection_pressure_bar * params.holding_pressure_1_pct / 100
        )
        params.holding_pressure_2_bar = int(
            params.injection_pressure_bar * params.holding_pressure_2_pct / 100
        )
        
        # Przeciwciśnienie
        params.back_pressure_bar = self._calculate_back_pressure(material)
        
        # 8. PRĘDKOŚĆ WTRYSKU
        params.injection_speed_mm_s, params.injection_speed_class = (
            self._calculate_injection_speed(material, part, mold)
        )
        params.injection_speed_cm3_s = (
            params.injection_speed_mm_s * screw_area / 1000
        )
        
        # 9. CZASY
        params.injection_time_s = self._estimate_injection_time(
            part, params.injection_speed_cm3_s
        )
        
        params.holding_time_1_s = self._calculate_holding_time(part, mold)
        params.holding_time_2_s = params.holding_time_1_s * 0.5
        
        params.cooling_time_s = self._calculate_cooling_time(
            part, material, params.mold_temp_c
        )
        
        # 10. CZAS CYKLU
        params.cycle_time_s = (
            params.injection_time_s +
            params.holding_time_1_s +
            params.holding_time_2_s +
            params.cooling_time_s +
            params.mold_open_time_s +
            params.mold_close_time_s
        )
        
        if params.cycle_time_s > 0:
            params.cycles_per_hour = int(3600 / params.cycle_time_s)
        
        # 11. OBROTY ŚLIMAKA
        params.screw_rpm = self._calculate_screw_rpm(material, machine)
        
        # 12. DEKOMPRESJA
        params.decompression_mm = self._calculate_decompression(material, mold)
        
        # 13. OSTRZEŻENIA I NOTATKI
        params.warnings, params.notes = self._generate_warnings_and_notes(
            material, part, mold, machine, params
        )
        
        # Zapisz w projekcie
        project.initial_parameters = params
        project.current_parameters = params
        project.phase = ProjectPhase.PARAMETERS_CALCULATED
        project.updated_at = datetime.utcnow()
        
        logger.info(f"Calculated initial parameters for project {project_id}")
        return params
    
    # ==== CALCULATION HELPERS ====
    
    def _calculate_barrel_temperatures(
        self,
        material: MaterialData,
        machine: MachineData
    ) -> BarrelTemperatures:
        """
        Oblicz profil temperatur cylindra.
        
        Zasada: rosnący od leja do dyszy
        - Strefa 1: T_opt - 30°C (chłodniejsza dla lepszego podawania)
        - Strefa 2: T_opt - 15°C
        - Strefa 3: T_opt - 5°C
        - Strefa 4: T_opt (pełne uplastycznienie)
        - Dysza: T_opt - 5°C (zapobiega kapaniu)
        """
        
        T_opt = material.melt_temp_optimal_c
        
        temps = BarrelTemperatures(
            zone_1=T_opt - 30,
            zone_2=T_opt - 15,
            zone_3=T_opt - 5,
            zone_4=T_opt,
            nozzle=T_opt - 5
        )
        
        # Dla 5 stref
        if machine.num_barrel_zones >= 5:
            temps.zone_5 = T_opt
            temps.zone_4 = T_opt - 5
            temps.zone_3 = T_opt - 10
        
        return temps
    
    def _calculate_mold_temperature(
        self,
        material: MaterialData,
        part: PartData
    ) -> float:
        """
        Oblicz temperaturę formy.
        
        Korekty:
        - GF: +10°C dla lepszego wykończenia
        - Optyczne: +15°C
        - Grube ścianki: -5°C
        """
        
        T_base = material.mold_temp_optimal_c
        
        if material.is_glass_filled:
            T_base += 10
        
        if part.surface_class == "optical":
            T_base += 15
        elif part.surface_class == "technical":
            T_base += 5
        
        if part.wall_thickness_max_mm and part.wall_thickness_max_mm > 4.0:
            T_base -= 5
        
        return min(T_base, material.mold_temp_max_c)
    
    def _calculate_shot_volume(
        self,
        part: PartData,
        mold: MoldData,
        material: MaterialData
    ) -> float:
        """
        Oblicz objętość dawki.
        
        Dawka = (objętość_części × gniazda × (1 + skurcz)) + układ_wlewowy
        """
        
        # Objętość części
        if part.volume_cm3 > 0:
            part_vol = part.volume_cm3
        elif part.weight_g > 0 and material.density_solid > 0:
            part_vol = part.weight_g / material.density_solid
        else:
            # Estymacja z wymiarów
            part_vol = 10.0
        
        # Suma dla wszystkich gniazd
        total_parts = part_vol * mold.num_cavities
        
        # Układ wlewowy
        if mold.runner_type == RunnerType.COLD_RUNNER:
            runner_vol = total_parts * 0.15  # ~15% na zimny kanał
        else:
            runner_vol = 0
        
        # Naddatek na skurcz
        shrinkage_factor = 1 + material.shrinkage_pct / 100
        
        return (total_parts + runner_vol) * shrinkage_factor
    
    def _estimate_clamping_force(
        self,
        projected_area_cm2: float,
        num_cavities: int,
        cavity_pressure_bar: float
    ) -> float:
        """
        Oszacuj wymaganą siłę zwarcia.
        
        F = A × p × n × k
        k = współczynnik bezpieczeństwa (1.1-1.2)
        """
        
        total_area = projected_area_cm2 * num_cavities
        force_kN = total_area * cavity_pressure_bar / 1000
        force_ton = force_kN / 9.81 * 1.15  # z marginesem 15%
        
        return force_ton
    
    def _calculate_injection_pressure(
        self,
        material: MaterialData,
        part: PartData,
        mold: MoldData
    ) -> int:
        """
        Oblicz ciśnienie wtrysku.
        
        P = P_cavity × (1 + L/s × k)
        """
        
        P_cavity = material.cavity_pressure_bar
        L = part.flow_length_mm
        s = part.wall_thickness_mm
        
        # Współczynnik strat zależny od wlewu
        k_gate = {
            GateType.EDGE: 0.012,
            GateType.PIN: 0.015,
            GateType.TUNNEL: 0.018,
            GateType.VALVE: 0.010,
            GateType.FAN: 0.011,
            GateType.FILM: 0.010,
        }.get(mold.gate_type, 0.015)
        
        if s <= 0:
            s = 2.0
        
        P_inj = P_cavity * (1 + (L / s) * k_gate)
        
        # Zaokrąglij do 50 bar
        return int(round(P_inj / 50) * 50)
    
    def _calculate_back_pressure(self, material: MaterialData) -> int:
        """
        Oblicz przeciwciśnienie.
        
        Typowo 30-100 bar, wyższe dla GF i mieszania kolorów.
        """
        
        if material.is_glass_filled:
            return 80  # Wyższe dla lepszego mieszania włókien
        else:
            return 50  # Standard
    
    def _calculate_injection_speed(
        self,
        material: MaterialData,
        part: PartData,
        mold: MoldData
    ) -> Tuple[float, InjectionSpeedClass]:
        """
        Oblicz prędkość wtrysku.
        
        Zależy od:
        - Grubości ścianki (cieńsze = szybciej)
        - Materiału (wrażliwe = wolniej)
        - Powierzchni (optyczna = wolniej)
        """
        
        # Bazowa prędkość wg grubości ścianki
        s = part.wall_thickness_mm
        
        if s < 1.0:
            base_speed = 150  # Thin wall - fast
            speed_class = InjectionSpeedClass.FAST
        elif s < 2.0:
            base_speed = 100
            speed_class = InjectionSpeedClass.MEDIUM
        elif s < 3.5:
            base_speed = 70
            speed_class = InjectionSpeedClass.MEDIUM
        else:
            base_speed = 50  # Thick wall - slow
            speed_class = InjectionSpeedClass.SLOW
        
        # Korekty
        if part.surface_class == "optical":
            base_speed *= 0.7  # Wolniej dla jakości powierzchni
            speed_class = InjectionSpeedClass.SLOW
        
        if material.is_glass_filled:
            base_speed *= 0.9  # Trochę wolniej dla GF
        
        return base_speed, speed_class
    
    def _estimate_injection_time(
        self,
        part: PartData,
        injection_speed_cm3_s: float
    ) -> float:
        """Oszacuj czas wtrysku."""
        
        if injection_speed_cm3_s <= 0:
            return 2.0
        
        vol = part.volume_cm3 if part.volume_cm3 > 0 else 20
        time = vol / injection_speed_cm3_s
        
        return max(0.5, round(time * 2) / 2)  # Min 0.5s, zaokrąglone do 0.5s
    
    def _calculate_holding_time(
        self,
        part: PartData,
        mold: MoldData
    ) -> float:
        """
        Oblicz czas docisku.
        
        Reguła: czas docisku aż do zamrożenia wlewu.
        Typowo 2-8s zależnie od grubości wlewu.
        """
        
        if mold.gate_diameter_mm:
            gate_d = mold.gate_diameter_mm
        else:
            # Estymacja z grubości ścianki
            gate_d = part.wall_thickness_mm * 0.6
        
        # Czas zamarzania wlewu (empiryczny)
        if gate_d < 1.0:
            return 2.0
        elif gate_d < 2.0:
            return 4.0
        elif gate_d < 3.0:
            return 6.0
        else:
            return 8.0
    
    def _calculate_cooling_time(
        self,
        part: PartData,
        material: MaterialData,
        mold_temp: float
    ) -> float:
        """
        Oblicz czas chłodzenia - wzór Ballman-Shusman.
        
        t_c = (s² / π²α) × ln(8/π² × (T_m - T_w) / (T_e - T_w))
        """
        
        s = part.wall_thickness_mm
        
        # Dyfuzyjność cieplna
        mat_key = material.material_id.split("_")[0]  # PA66_GF30 -> PA66
        alpha = THERMAL_DIFFUSIVITY.get(
            material.material_id,
            THERMAL_DIFFUSIVITY.get(mat_key, 0.09)
        )
        
        T_m = material.melt_temp_optimal_c
        T_w = mold_temp
        T_e = material.ejection_temp_c
        
        if T_e <= T_w:
            T_e = T_w + 20
        
        ratio = (8 / (math.pi ** 2)) * ((T_m - T_w) / (T_e - T_w))
        
        if ratio <= 0:
            return 10.0
        
        t_c = (s ** 2 / (math.pi ** 2 * alpha)) * math.log(ratio)
        
        # Min 5s, zaokrąglone do 0.5s
        return max(5.0, round(t_c * 2) / 2)
    
    def _calculate_screw_rpm(
        self,
        material: MaterialData,
        machine: MachineData
    ) -> int:
        """
        Oblicz obroty ślimaka.
        
        Zasada: prędkość obwodowa max 0.2-0.5 m/s
        """
        
        D = machine.screw_diameter_mm
        
        # Max prędkość obwodowa [m/s]
        if material.is_glass_filled:
            v_max = 0.2  # Wolniej dla GF (ścieranie)
        else:
            v_max = 0.3
        
        # RPM = v × 60 / (π × D/1000)
        rpm_max = v_max * 60 * 1000 / (math.pi * D)
        
        return min(int(rpm_max), 100)  # Max 100 RPM
    
    def _calculate_decompression(
        self,
        material: MaterialData,
        mold: MoldData
    ) -> float:
        """
        Oblicz dekompresję.
        
        Hot runner: minimalna (0-2mm)
        Cold runner: 2-5mm
        """
        
        if mold.runner_type == RunnerType.HOT_RUNNER:
            return 1.0  # Minimalna dla HR
        else:
            return 3.0  # Standard dla zimnego kanału
    
    def _generate_warnings_and_notes(
        self,
        material: MaterialData,
        part: PartData,
        mold: MoldData,
        machine: MachineData,
        params: ProcessParameters
    ) -> Tuple[List[str], List[str]]:
        """Generuj ostrzeżenia i notatki."""
        
        warnings = []
        notes = []
        
        # Suszenie
        if material.drying_required:
            warnings.append(
                f"⚠️ {material.material_id} wymaga suszenia: "
                f"{material.drying_temp_c}°C / {material.drying_time_h}h / "
                f"max {material.max_moisture_pct}% wilgotności"
            )
        
        # GF - temp formy
        if material.is_glass_filled:
            notes.append(
                f"Dla GF{material.glass_content_pct}% użyj wysokiej temp formy "
                f"({int(params.mold_temp_c)}°C) dla lepszego wykończenia powierzchni"
            )
        
        # Wykorzystanie maszyny
        if machine.clamping_utilization_pct > 85:
            warnings.append(
                f"⚠️ Wysokie wykorzystanie siły zwarcia ({machine.clamping_utilization_pct:.0f}%) - "
                "rozważ większą maszynę"
            )
        
        if machine.shot_utilization_pct > 70:
            warnings.append(
                f"⚠️ Wysokie wykorzystanie objętości wtrysku ({machine.shot_utilization_pct:.0f}%)"
            )
        elif machine.shot_utilization_pct < 20:
            notes.append(
                f"Niskie wykorzystanie objętości ({machine.shot_utilization_pct:.0f}%) - "
                "rozważ mniejszą jednostkę wtryskową"
            )
        
        # Docisk
        notes.append(
            "Rozpocznij od niższego ciśnienia docisku i zwiększaj stopniowo "
            "obserwując wagę wyprasek"
        )
        
        # Czas cyklu
        if params.cycle_time_s > 60:
            notes.append(
                f"Długi czas cyklu ({params.cycle_time_s:.1f}s) - "
                "rozważ optymalizację chłodzenia"
            )
        
        return warnings, notes
    
    # ==== SERIALIZATION ====
    
    def project_to_dict(self, project: Project) -> Dict[str, Any]:
        """Serializuj projekt do dict."""
        
        return {
            "id": project.id,
            "name": project.name,
            "phase": project.phase.value,
            "created_at": project.created_at.isoformat(),
            "updated_at": project.updated_at.isoformat(),
            "part": {
                "name": project.part.name,
                "weight_g": project.part.weight_g,
                "wall_thickness_mm": project.part.wall_thickness_mm,
                "flow_length_mm": project.part.flow_length_mm,
                "projected_area_cm2": project.part.projected_area_cm2,
                "surface_class": project.part.surface_class,
            },
            "material": {
                "material_id": project.material.material_id,
                "manufacturer": project.material.manufacturer,
                "is_glass_filled": project.material.is_glass_filled,
                "drying_required": project.material.drying_required,
            },
            "mold": {
                "mold_number": project.mold.mold_number,
                "num_cavities": project.mold.num_cavities,
                "runner_type": project.mold.runner_type.value,
                "gate_type": project.mold.gate_type.value,
            },
            "machine": {
                "manufacturer": project.machine.manufacturer,
                "model": project.machine.model,
                "clamping_force_ton": project.machine.clamping_force_ton,
                "clamping_utilization_pct": project.machine.clamping_utilization_pct,
                "shot_utilization_pct": project.machine.shot_utilization_pct,
            },
            "initial_parameters": self.parameters_to_dict(project.initial_parameters) if project.initial_parameters else None,
            "current_parameters": self.parameters_to_dict(project.current_parameters) if project.current_parameters else None,
            "optimization_step": project.optimization_step.value,
            "trials_count": len(project.trials),
        }
    
    def parameters_to_dict(self, params: ProcessParameters) -> Dict[str, Any]:
        """Serializuj parametry do dict."""
        
        if not params:
            return None
        
        return {
            "temperatures": {
                "barrel": {
                    "zone_1": params.barrel_temps.zone_1 if params.barrel_temps else None,
                    "zone_2": params.barrel_temps.zone_2 if params.barrel_temps else None,
                    "zone_3": params.barrel_temps.zone_3 if params.barrel_temps else None,
                    "zone_4": params.barrel_temps.zone_4 if params.barrel_temps else None,
                    "zone_5": params.barrel_temps.zone_5 if params.barrel_temps else None,
                    "nozzle": params.barrel_temps.nozzle if params.barrel_temps else None,
                },
                "mold_c": params.mold_temp_c,
                "hot_runner_c": params.hot_runner_temp_c,
            },
            "dosing": {
                "shot_volume_cm3": round(params.shot_volume_cm3, 1),
                "metering_stroke_mm": round(params.metering_stroke_mm, 1),
                "cushion_mm": round(params.cushion_mm, 1),
                "switchover_position_mm": round(params.switchover_position_mm, 1),
                "decompression_mm": round(params.decompression_mm, 1),
            },
            "pressures": {
                "injection_bar": params.injection_pressure_bar,
                "holding_1_bar": params.holding_pressure_1_bar,
                "holding_1_pct": params.holding_pressure_1_pct,
                "holding_2_bar": params.holding_pressure_2_bar,
                "holding_2_pct": params.holding_pressure_2_pct,
                "back_pressure_bar": params.back_pressure_bar,
            },
            "speeds": {
                "injection_mm_s": round(params.injection_speed_mm_s, 0),
                "injection_cm3_s": round(params.injection_speed_cm3_s, 1),
                "injection_class": params.injection_speed_class.value,
                "screw_rpm": params.screw_rpm,
            },
            "times": {
                "injection_s": round(params.injection_time_s, 1),
                "holding_1_s": round(params.holding_time_1_s, 1),
                "holding_2_s": round(params.holding_time_2_s, 1),
                "cooling_s": round(params.cooling_time_s, 1),
                "mold_open_s": params.mold_open_time_s,
                "mold_close_s": params.mold_close_time_s,
                "cycle_total_s": round(params.cycle_time_s, 1),
                "cycles_per_hour": params.cycles_per_hour,
            },
            "warnings": params.warnings,
            "notes": params.notes,
        }


# =============================================================================
# SINGLETON
# =============================================================================

_service: Optional[ProcessSetupService] = None


def get_process_setup_service() -> ProcessSetupService:
    """Get singleton ProcessSetupService."""
    global _service
    if _service is None:
        _service = ProcessSetupService()
    return _service
