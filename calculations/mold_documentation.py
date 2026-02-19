"""
MOLD DOCUMENTATION MODULE
=========================

Kompleksowa dokumentacja form wtryskowych.

Zawiera:
- Podstawowe dane formy
- Schemat chłodzenia (obiegi, przepływy)
- Konfiguracja hot runnera
- Historia napraw i modyfikacji
- Wymiary gniazd i rdzeni
- Specjalne wymagania (odpowietrzenie, suwaki)
- Procedury konserwacji

Author: ARGUS System
Version: 1.0
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Tuple
from enum import Enum
from datetime import datetime, date
import json
import logging

logger = logging.getLogger(__name__)


# =============================================================================
# ENUMERATIONS
# =============================================================================

class MoldType(str, Enum):
    """Typ formy."""
    TWO_PLATE = "two_plate"           # Forma dwupłytowa
    THREE_PLATE = "three_plate"       # Forma trzypłytowa
    STACK = "stack"                   # Forma piętrowa
    HOT_RUNNER = "hot_runner"         # Z gorącym kanałem
    COLD_RUNNER = "cold_runner"       # Z zimnym kanałem
    INSULATED_RUNNER = "insulated"    # Z kanałem izolowanym


class MoldStatus(str, Enum):
    """Status formy."""
    ACTIVE = "active"                 # W produkcji
    MAINTENANCE = "maintenance"       # W konserwacji
    REPAIR = "repair"                 # W naprawie
    STORAGE = "storage"               # W magazynie
    QUALIFICATION = "qualification"   # W kwalifikacji
    RETIRED = "retired"               # Wycofana


class CoolingCircuitType(str, Enum):
    """Typ obiegu chłodzenia."""
    SERIES = "series"                 # Szeregowy
    PARALLEL = "parallel"             # Równoległy
    BAFFLE = "baffle"                 # Z przegrodą
    BUBBLER = "bubbler"               # Fontannowy
    SPIRAL = "spiral"                 # Spiralny
    CONFORMAL = "conformal"           # Konformalny (druk 3D)


class HotRunnerType(str, Enum):
    """Typ systemu hot runner."""
    INTERNALLY_HEATED = "internally_heated"
    EXTERNALLY_HEATED = "externally_heated"
    VALVE_GATE = "valve_gate"
    THERMAL_GATE = "thermal_gate"
    EDGE_GATE = "edge_gate"


class GateType(str, Enum):
    """Typ wlewu."""
    SPRUE = "sprue"                   # Wlew bezpośredni
    EDGE = "edge"                     # Krawędziowy
    TAB = "tab"                       # Języczkowy
    SUBMARINE = "submarine"           # Tunelowy (podwodny)
    CASHEW = "cashew"                 # Nerkowiec
    DIAPHRAGM = "diaphragm"           # Membranowy
    RING = "ring"                     # Pierścieniowy
    FAN = "fan"                       # Wachlarzowy
    FILM = "film"                     # Filmowy
    HOT_TIP = "hot_tip"               # Gorący punkt
    VALVE = "valve"                   # Zaworowy


class MaintenanceType(str, Enum):
    """Typ konserwacji."""
    PREVENTIVE = "preventive"         # Prewencyjna
    CORRECTIVE = "corrective"         # Korekcyjna
    CLEANING = "cleaning"             # Czyszczenie
    INSPECTION = "inspection"         # Inspekcja
    REPAIR = "repair"                 # Naprawa
    MODIFICATION = "modification"     # Modyfikacja


# =============================================================================
# DATA CLASSES - COOLING SYSTEM
# =============================================================================

@dataclass
class CoolingCircuit:
    """Pojedynczy obieg chłodzenia."""
    circuit_id: str
    name: str
    circuit_type: CoolingCircuitType
    location: str  # "fixed", "moving", "core_1", etc.
    
    # Parametry fizyczne
    channel_diameter_mm: float
    channel_length_mm: float
    num_channels: int
    
    # Połączenia
    inlet_connector: str   # Typ złączki wlotowej
    outlet_connector: str  # Typ złączki wylotowej
    inlet_position: str    # Opis pozycji wlotu
    outlet_position: str   # Opis pozycji wylotu
    
    # Parametry procesowe (zalecane)
    recommended_flow_l_min: float
    recommended_temp_c: float
    max_pressure_bar: float = 6.0
    
    # Notatki
    notes: str = ""
    
    # Schemat (opcjonalnie - odnośnik do pliku)
    diagram_file: str = ""


@dataclass
class CoolingSystem:
    """Kompletny system chłodzenia formy."""
    circuits: List[CoolingCircuit]
    
    # Ogólne zalecenia
    total_flow_l_min: float
    coolant_type: str  # "water", "oil", "water_glycol"
    recommended_delta_t_c: float = 3.0  # Max różnica temp. IN/OUT
    
    # Termostat
    recommended_unit_kw: float = 0.0
    
    # Schemat ogólny
    system_diagram_file: str = ""
    
    # Uwagi specjalne
    special_notes: List[str] = field(default_factory=list)


# =============================================================================
# DATA CLASSES - HOT RUNNER
# =============================================================================

@dataclass
class HotRunnerZone:
    """Strefa grzewcza hot runnera."""
    zone_id: str
    zone_name: str
    zone_type: str  # "manifold", "nozzle", "sprue"
    
    # Grzałka
    heater_type: str
    heater_power_w: float
    heater_resistance_ohm: float
    
    # Czujnik
    thermocouple_type: str  # "J", "K", etc.
    thermocouple_position: str
    
    # Parametry procesowe
    setpoint_temp_c: float
    min_temp_c: float
    max_temp_c: float
    startup_temp_c: float  # Temperatura rozruchu
    
    # Kontroler
    controller_channel: int
    
    notes: str = ""


@dataclass
class HotRunnerNozzle:
    """Dysza hot runnera."""
    nozzle_id: str
    nozzle_type: str
    gate_type: GateType
    
    # Wymiary
    nozzle_length_mm: float
    tip_diameter_mm: float
    gate_diameter_mm: float
    
    # Powiązania
    cavity_number: int
    heating_zone_id: str
    
    # Valve gate (jeśli dotyczy)
    is_valve_gate: bool = False
    valve_pin_diameter_mm: float = 0.0
    actuator_type: str = ""  # "pneumatic", "hydraulic"
    
    notes: str = ""


@dataclass
class HotRunnerSystem:
    """Kompletny system hot runner."""
    system_id: str
    manufacturer: str
    model: str
    
    hr_type: HotRunnerType
    num_drops: int
    
    # Strefy
    zones: List[HotRunnerZone]
    nozzles: List[HotRunnerNozzle]
    
    # Kontroler
    controller_manufacturer: str
    controller_model: str
    num_zones: int
    
    # Parametry ogólne
    total_power_kw: float
    operating_voltage: int  # V
    
    # Rozruch
    startup_sequence: List[str] = field(default_factory=list)
    preheat_time_min: int = 30
    
    # Dokumentacja
    manual_file: str = ""
    wiring_diagram_file: str = ""
    
    # Serwis
    service_contact: str = ""
    last_service_date: Optional[date] = None
    
    notes: List[str] = field(default_factory=list)


# =============================================================================
# DATA CLASSES - MOLD MECHANICS
# =============================================================================

@dataclass
class Slide:
    """Suwak formy."""
    slide_id: str
    name: str
    location: str  # "left", "right", "top", "bottom", etc.
    
    # Typ napędu
    actuation_type: str  # "angle_pin", "hydraulic", "pneumatic", "cam"
    
    # Wymiary
    stroke_mm: float
    
    # Bezpieczeństwo
    interlock_type: str  # Typ blokady
    sensor_type: str     # Typ czujnika pozycji
    
    # Konserwacja
    lubrication_type: str
    lubrication_interval_shots: int
    
    notes: str = ""


@dataclass
class Lifter:
    """Wyrzutnik kształtowy (lifter)."""
    lifter_id: str
    name: str
    location: str
    
    angle_deg: float
    stroke_mm: float
    
    notes: str = ""


@dataclass
class Ejection:
    """System wypychania."""
    ejector_type: str  # "pins", "stripper_plate", "air", "combined"
    
    # Wypychacze
    num_ejector_pins: int
    ejector_pin_diameters: List[float]
    ejector_stroke_mm: float
    
    # Stripper plate (jeśli dotyczy)
    has_stripper_plate: bool = False
    
    # Wypychanie pneumatyczne (jeśli dotyczy)
    has_air_poppet: bool = False
    
    # Parametry
    ejection_force_kn: float = 0.0
    recommended_speed_mm_s: float = 50.0
    
    notes: str = ""


# =============================================================================
# DATA CLASSES - MAINTENANCE
# =============================================================================

@dataclass
class MaintenanceRecord:
    """Rekord konserwacji/naprawy."""
    record_id: str
    date: date
    maintenance_type: MaintenanceType
    
    description: str
    actions_taken: List[str]
    parts_replaced: List[str]
    
    performed_by: str
    duration_hours: float
    cost: float = 0.0
    
    # Shot count przy konserwacji
    shot_count_at_maintenance: int = 0
    
    # Następna konserwacja
    next_maintenance_shots: Optional[int] = None
    next_maintenance_date: Optional[date] = None
    
    notes: str = ""
    attachments: List[str] = field(default_factory=list)


@dataclass
class MaintenanceSchedule:
    """Harmonogram konserwacji."""
    # Po ilości strzałów
    cleaning_interval_shots: int = 50000
    lubrication_interval_shots: int = 10000
    inspection_interval_shots: int = 100000
    
    # Czasowe
    rust_prevention_interval_days: int = 90
    full_service_interval_months: int = 12
    
    # Checklista
    cleaning_checklist: List[str] = field(default_factory=list)
    lubrication_points: List[str] = field(default_factory=list)
    inspection_points: List[str] = field(default_factory=list)


# =============================================================================
# DATA CLASSES - CAVITY/CORE
# =============================================================================

@dataclass
class CavityCore:
    """Informacje o gnieździe/rdzeniu."""
    cavity_number: int
    
    # Materiał
    steel_type: str
    hardness_hrc: float
    
    # Wymiary kluczowe
    key_dimensions: List[Dict[str, Any]] = field(default_factory=list)
    # Format: [{"name": "średnica", "nominal": 50.0, "tolerance": 0.02, "unit": "mm"}]
    
    # Wykończenie powierzchni
    surface_finish_ra: float = 0.0  # Ra [μm]
    surface_treatment: str = ""     # "nitriding", "chrome", "DLC", etc.
    texture: str = ""               # "polished", "EDM", "etched", etc.
    
    # Odpowietrzenie
    venting_locations: List[str] = field(default_factory=list)
    vent_depth_mm: float = 0.0
    
    # Uwagi
    notes: str = ""


# =============================================================================
# MAIN DATA CLASS - MOLD DOCUMENTATION
# =============================================================================

@dataclass
class MoldDocumentation:
    """Kompletna dokumentacja formy."""
    
    # === IDENTYFIKACJA (wymagane) ===
    mold_id: str
    mold_name: str
    mold_type: MoldType
    status: MoldStatus
    
    # Detal (wymagane)
    part_number: str
    part_name: str
    
    # === PODSTAWOWE DANE (wymagane) ===
    num_cavities: int
    shot_weight_g: float
    
    # Materiał formy (wymagane)
    mold_base_steel: str
    cavity_steel: str
    core_steel: str
    
    # Wymiary formy (wymagane)
    mold_width_mm: float
    mold_height_mm: float
    mold_depth_mm: float
    mold_weight_kg: float
    
    # Stack height (wymagane)
    stack_height_mm: float
    min_mold_height_mm: float
    max_mold_height_mm: float
    
    # === WLEW (wymagane) ===
    gate_type: GateType
    gate_location: str
    
    # === POLA OPCJONALNE Z DOMYŚLNYMI WARTOŚCIAMI ===
    part_drawing: str = ""
    runner_weight_g: float = 0.0
    sprue_diameter_mm: float = 0.0
    runner_layout: str = ""  # "balanced", "H-pattern", "fish-bone", etc.
    
    # === SYSTEMY ===
    cooling_system: Optional[CoolingSystem] = None
    hot_runner: Optional[HotRunnerSystem] = None
    ejection: Optional[Ejection] = None
    
    # Suwaki i liftery
    slides: List[Slide] = field(default_factory=list)
    lifters: List[Lifter] = field(default_factory=list)
    
    # Gniazda/rdzenie
    cavities: List[CavityCore] = field(default_factory=list)
    
    # === WYMAGANIA MASZYNOWE ===
    min_clamping_force_kn: float = 0.0
    recommended_clamping_force_kn: float = 0.0
    min_injection_unit_cm3: float = 0.0
    min_platen_size_mm: Tuple[float, float] = (0.0, 0.0)
    tie_bar_spacing_mm: Tuple[float, float] = (0.0, 0.0)
    locating_ring_diameter_mm: float = 0.0
    
    # === DOKUMENTACJA ===
    mold_drawing_file: str = ""
    assembly_drawing_file: str = ""
    spare_parts_list_file: str = ""
    
    # === HISTORIA ===
    build_date: Optional[date] = None
    builder: str = ""
    total_shot_count: int = 0
    last_shot_count_update: Optional[date] = None
    
    # Konserwacja
    maintenance_schedule: Optional[MaintenanceSchedule] = None
    maintenance_history: List[MaintenanceRecord] = field(default_factory=list)
    
    # === NOTATKI ===
    special_requirements: List[str] = field(default_factory=list)
    known_issues: List[str] = field(default_factory=list)
    tips_and_tricks: List[str] = field(default_factory=list)
    
    # === METADATA ===
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    created_by: str = ""
    updated_by: str = ""


# =============================================================================
# BUILDER CLASS
# =============================================================================

class MoldDocumentationBuilder:
    """Builder do tworzenia dokumentacji formy."""
    
    def __init__(self, mold_id: str, mold_name: str):
        self._mold_id = mold_id
        self._mold_name = mold_name
        self._data = {}
        self._cooling_circuits = []
        self._hr_zones = []
        self._hr_nozzles = []
        self._slides = []
        self._lifters = []
        self._cavities = []
        self._maintenance_records = []
    
    def set_basic_info(
        self,
        mold_type: MoldType,
        part_number: str,
        part_name: str,
        num_cavities: int,
        shot_weight_g: float
    ) -> 'MoldDocumentationBuilder':
        self._data["mold_type"] = mold_type
        self._data["part_number"] = part_number
        self._data["part_name"] = part_name
        self._data["num_cavities"] = num_cavities
        self._data["shot_weight_g"] = shot_weight_g
        return self
    
    def set_mold_dimensions(
        self,
        width_mm: float,
        height_mm: float,
        depth_mm: float,
        weight_kg: float,
        stack_height_mm: float
    ) -> 'MoldDocumentationBuilder':
        self._data["mold_width_mm"] = width_mm
        self._data["mold_height_mm"] = height_mm
        self._data["mold_depth_mm"] = depth_mm
        self._data["mold_weight_kg"] = weight_kg
        self._data["stack_height_mm"] = stack_height_mm
        return self
    
    def set_materials(
        self,
        mold_base: str,
        cavity_steel: str,
        core_steel: str
    ) -> 'MoldDocumentationBuilder':
        self._data["mold_base_steel"] = mold_base
        self._data["cavity_steel"] = cavity_steel
        self._data["core_steel"] = core_steel
        return self
    
    def set_gate_info(
        self,
        gate_type: GateType,
        gate_location: str,
        sprue_diameter: float = 0.0,
        runner_layout: str = ""
    ) -> 'MoldDocumentationBuilder':
        self._data["gate_type"] = gate_type
        self._data["gate_location"] = gate_location
        self._data["sprue_diameter_mm"] = sprue_diameter
        self._data["runner_layout"] = runner_layout
        return self
    
    def add_cooling_circuit(
        self,
        circuit_id: str,
        name: str,
        circuit_type: CoolingCircuitType,
        location: str,
        channel_diameter_mm: float,
        channel_length_mm: float,
        num_channels: int,
        recommended_flow_l_min: float,
        recommended_temp_c: float,
        inlet_connector: str = "1/4 NPT",
        outlet_connector: str = "1/4 NPT",
        inlet_position: str = "",
        outlet_position: str = "",
        notes: str = ""
    ) -> 'MoldDocumentationBuilder':
        circuit = CoolingCircuit(
            circuit_id=circuit_id,
            name=name,
            circuit_type=circuit_type,
            location=location,
            channel_diameter_mm=channel_diameter_mm,
            channel_length_mm=channel_length_mm,
            num_channels=num_channels,
            inlet_connector=inlet_connector,
            outlet_connector=outlet_connector,
            inlet_position=inlet_position,
            outlet_position=outlet_position,
            recommended_flow_l_min=recommended_flow_l_min,
            recommended_temp_c=recommended_temp_c,
            notes=notes,
        )
        self._cooling_circuits.append(circuit)
        return self
    
    def set_hot_runner(
        self,
        manufacturer: str,
        model: str,
        hr_type: HotRunnerType,
        num_drops: int,
        controller_manufacturer: str,
        controller_model: str,
        total_power_kw: float,
        operating_voltage: int = 230
    ) -> 'MoldDocumentationBuilder':
        self._data["hr_manufacturer"] = manufacturer
        self._data["hr_model"] = model
        self._data["hr_type"] = hr_type
        self._data["hr_num_drops"] = num_drops
        self._data["hr_controller_manufacturer"] = controller_manufacturer
        self._data["hr_controller_model"] = controller_model
        self._data["hr_total_power_kw"] = total_power_kw
        self._data["hr_operating_voltage"] = operating_voltage
        return self
    
    def add_hr_zone(
        self,
        zone_id: str,
        zone_name: str,
        zone_type: str,
        heater_power_w: float,
        setpoint_temp_c: float,
        controller_channel: int,
        min_temp_c: float = 0.0,
        max_temp_c: float = 350.0,
        startup_temp_c: float = 0.0
    ) -> 'MoldDocumentationBuilder':
        zone = HotRunnerZone(
            zone_id=zone_id,
            zone_name=zone_name,
            zone_type=zone_type,
            heater_type="cartridge",
            heater_power_w=heater_power_w,
            heater_resistance_ohm=0.0,
            thermocouple_type="J",
            thermocouple_position="",
            setpoint_temp_c=setpoint_temp_c,
            min_temp_c=min_temp_c,
            max_temp_c=max_temp_c,
            startup_temp_c=startup_temp_c or setpoint_temp_c,
            controller_channel=controller_channel,
        )
        self._hr_zones.append(zone)
        return self
    
    def add_slide(
        self,
        slide_id: str,
        name: str,
        location: str,
        actuation_type: str,
        stroke_mm: float,
        interlock_type: str = "mechanical",
        sensor_type: str = "proximity"
    ) -> 'MoldDocumentationBuilder':
        slide = Slide(
            slide_id=slide_id,
            name=name,
            location=location,
            actuation_type=actuation_type,
            stroke_mm=stroke_mm,
            interlock_type=interlock_type,
            sensor_type=sensor_type,
            lubrication_type="grease",
            lubrication_interval_shots=10000,
        )
        self._slides.append(slide)
        return self
    
    def set_ejection(
        self,
        ejector_type: str,
        num_pins: int,
        stroke_mm: float,
        has_stripper_plate: bool = False,
        has_air_poppet: bool = False
    ) -> 'MoldDocumentationBuilder':
        self._data["ejection"] = Ejection(
            ejector_type=ejector_type,
            num_ejector_pins=num_pins,
            ejector_pin_diameters=[],
            ejector_stroke_mm=stroke_mm,
            has_stripper_plate=has_stripper_plate,
            has_air_poppet=has_air_poppet,
        )
        return self
    
    def set_machine_requirements(
        self,
        min_clamping_kn: float,
        recommended_clamping_kn: float,
        min_injection_cm3: float,
        locating_ring_diameter: float
    ) -> 'MoldDocumentationBuilder':
        self._data["min_clamping_force_kn"] = min_clamping_kn
        self._data["recommended_clamping_force_kn"] = recommended_clamping_kn
        self._data["min_injection_unit_cm3"] = min_injection_cm3
        self._data["locating_ring_diameter_mm"] = locating_ring_diameter
        return self
    
    def set_maintenance_schedule(
        self,
        cleaning_interval: int = 50000,
        lubrication_interval: int = 10000,
        inspection_interval: int = 100000
    ) -> 'MoldDocumentationBuilder':
        self._data["maintenance_schedule"] = MaintenanceSchedule(
            cleaning_interval_shots=cleaning_interval,
            lubrication_interval_shots=lubrication_interval,
            inspection_interval_shots=inspection_interval,
        )
        return self
    
    def add_special_requirement(self, requirement: str) -> 'MoldDocumentationBuilder':
        if "special_requirements" not in self._data:
            self._data["special_requirements"] = []
        self._data["special_requirements"].append(requirement)
        return self
    
    def add_known_issue(self, issue: str) -> 'MoldDocumentationBuilder':
        if "known_issues" not in self._data:
            self._data["known_issues"] = []
        self._data["known_issues"].append(issue)
        return self
    
    def add_tip(self, tip: str) -> 'MoldDocumentationBuilder':
        if "tips_and_tricks" not in self._data:
            self._data["tips_and_tricks"] = []
        self._data["tips_and_tricks"].append(tip)
        return self
    
    def build(self) -> MoldDocumentation:
        """Buduje dokumentację formy."""
        
        # Utwórz cooling system jeśli są obiegi
        cooling_system = None
        if self._cooling_circuits:
            total_flow = sum(c.recommended_flow_l_min for c in self._cooling_circuits)
            cooling_system = CoolingSystem(
                circuits=self._cooling_circuits,
                total_flow_l_min=total_flow,
                coolant_type="water",
            )
        
        # Utwórz hot runner jeśli są dane
        hot_runner = None
        if "hr_manufacturer" in self._data:
            hot_runner = HotRunnerSystem(
                system_id=f"HR-{self._mold_id}",
                manufacturer=self._data.get("hr_manufacturer", ""),
                model=self._data.get("hr_model", ""),
                hr_type=self._data.get("hr_type", HotRunnerType.VALVE_GATE),
                num_drops=self._data.get("hr_num_drops", 1),
                zones=self._hr_zones,
                nozzles=self._hr_nozzles,
                controller_manufacturer=self._data.get("hr_controller_manufacturer", ""),
                controller_model=self._data.get("hr_controller_model", ""),
                num_zones=len(self._hr_zones),
                total_power_kw=self._data.get("hr_total_power_kw", 0.0),
                operating_voltage=self._data.get("hr_operating_voltage", 230),
            )
        
        return MoldDocumentation(
            mold_id=self._mold_id,
            mold_name=self._mold_name,
            mold_type=self._data.get("mold_type", MoldType.TWO_PLATE),
            status=MoldStatus.ACTIVE,
            
            part_number=self._data.get("part_number", ""),
            part_name=self._data.get("part_name", ""),
            
            num_cavities=self._data.get("num_cavities", 1),
            shot_weight_g=self._data.get("shot_weight_g", 0.0),
            
            mold_base_steel=self._data.get("mold_base_steel", "P20"),
            cavity_steel=self._data.get("cavity_steel", "H13"),
            core_steel=self._data.get("core_steel", "H13"),
            
            mold_width_mm=self._data.get("mold_width_mm", 0.0),
            mold_height_mm=self._data.get("mold_height_mm", 0.0),
            mold_depth_mm=self._data.get("mold_depth_mm", 0.0),
            mold_weight_kg=self._data.get("mold_weight_kg", 0.0),
            stack_height_mm=self._data.get("stack_height_mm", 0.0),
            min_mold_height_mm=self._data.get("min_mold_height_mm", 0.0),
            max_mold_height_mm=self._data.get("max_mold_height_mm", 0.0),
            
            gate_type=self._data.get("gate_type", GateType.EDGE),
            gate_location=self._data.get("gate_location", ""),
            sprue_diameter_mm=self._data.get("sprue_diameter_mm", 0.0),
            runner_layout=self._data.get("runner_layout", ""),
            
            cooling_system=cooling_system,
            hot_runner=hot_runner,
            ejection=self._data.get("ejection"),
            
            slides=self._slides,
            lifters=self._lifters,
            cavities=self._cavities,
            
            min_clamping_force_kn=self._data.get("min_clamping_force_kn", 0.0),
            recommended_clamping_force_kn=self._data.get("recommended_clamping_force_kn", 0.0),
            min_injection_unit_cm3=self._data.get("min_injection_unit_cm3", 0.0),
            locating_ring_diameter_mm=self._data.get("locating_ring_diameter_mm", 0.0),
            
            maintenance_schedule=self._data.get("maintenance_schedule"),
            
            special_requirements=self._data.get("special_requirements", []),
            known_issues=self._data.get("known_issues", []),
            tips_and_tricks=self._data.get("tips_and_tricks", []),
            
            created_at=datetime.now(),
            updated_at=datetime.now(),
        )


# =============================================================================
# EXPORT FUNCTIONS
# =============================================================================

def export_mold_documentation_to_dict(doc: MoldDocumentation) -> Dict[str, Any]:
    """Eksportuje dokumentację do formatu JSON."""
    result = {
        "identification": {
            "mold_id": doc.mold_id,
            "mold_name": doc.mold_name,
            "mold_type": doc.mold_type.value,
            "status": doc.status.value,
            "part_number": doc.part_number,
            "part_name": doc.part_name,
        },
        "basic_data": {
            "num_cavities": doc.num_cavities,
            "shot_weight_g": doc.shot_weight_g,
            "runner_weight_g": doc.runner_weight_g,
        },
        "dimensions": {
            "width_mm": doc.mold_width_mm,
            "height_mm": doc.mold_height_mm,
            "depth_mm": doc.mold_depth_mm,
            "weight_kg": doc.mold_weight_kg,
            "stack_height_mm": doc.stack_height_mm,
        },
        "materials": {
            "mold_base": doc.mold_base_steel,
            "cavity": doc.cavity_steel,
            "core": doc.core_steel,
        },
        "gating": {
            "type": doc.gate_type.value,
            "location": doc.gate_location,
            "sprue_diameter_mm": doc.sprue_diameter_mm,
            "runner_layout": doc.runner_layout,
        },
        "machine_requirements": {
            "min_clamping_kn": doc.min_clamping_force_kn,
            "recommended_clamping_kn": doc.recommended_clamping_force_kn,
            "min_injection_cm3": doc.min_injection_unit_cm3,
            "locating_ring_mm": doc.locating_ring_diameter_mm,
        },
        "special_requirements": doc.special_requirements,
        "known_issues": doc.known_issues,
        "tips": doc.tips_and_tricks,
    }
    
    # Cooling system
    if doc.cooling_system:
        result["cooling_system"] = {
            "total_flow_l_min": doc.cooling_system.total_flow_l_min,
            "coolant_type": doc.cooling_system.coolant_type,
            "circuits": [
                {
                    "id": c.circuit_id,
                    "name": c.name,
                    "type": c.circuit_type.value,
                    "location": c.location,
                    "channel_diameter_mm": c.channel_diameter_mm,
                    "recommended_flow_l_min": c.recommended_flow_l_min,
                    "recommended_temp_c": c.recommended_temp_c,
                    "inlet": c.inlet_position,
                    "outlet": c.outlet_position,
                }
                for c in doc.cooling_system.circuits
            ],
        }
    
    # Hot runner
    if doc.hot_runner:
        result["hot_runner"] = {
            "manufacturer": doc.hot_runner.manufacturer,
            "model": doc.hot_runner.model,
            "type": doc.hot_runner.hr_type.value,
            "num_drops": doc.hot_runner.num_drops,
            "total_power_kw": doc.hot_runner.total_power_kw,
            "zones": [
                {
                    "id": z.zone_id,
                    "name": z.zone_name,
                    "type": z.zone_type,
                    "power_w": z.heater_power_w,
                    "setpoint_c": z.setpoint_temp_c,
                    "channel": z.controller_channel,
                }
                for z in doc.hot_runner.zones
            ],
        }
    
    # Slides
    if doc.slides:
        result["slides"] = [
            {
                "id": s.slide_id,
                "name": s.name,
                "location": s.location,
                "actuation": s.actuation_type,
                "stroke_mm": s.stroke_mm,
            }
            for s in doc.slides
        ]
    
    return result


def export_mold_documentation_to_text(doc: MoldDocumentation) -> str:
    """Generuje tekstową dokumentację formy."""
    lines = []
    
    lines.append("=" * 70)
    lines.append("DOKUMENTACJA FORMY / MOLD DOCUMENTATION")
    lines.append("=" * 70)
    lines.append("")
    
    # Identyfikacja
    lines.append(f"ID Formy:     {doc.mold_id}")
    lines.append(f"Nazwa:        {doc.mold_name}")
    lines.append(f"Typ:          {doc.mold_type.value}")
    lines.append(f"Status:       {doc.status.value}")
    lines.append("")
    lines.append(f"Detal:        {doc.part_number} - {doc.part_name}")
    lines.append(f"Gniazd:       {doc.num_cavities}")
    lines.append(f"Masa strzału: {doc.shot_weight_g} g")
    lines.append("")
    
    # Wymiary
    lines.append("-" * 70)
    lines.append("WYMIARY FORMY")
    lines.append("-" * 70)
    lines.append(f"Szerokość:    {doc.mold_width_mm} mm")
    lines.append(f"Wysokość:     {doc.mold_height_mm} mm")
    lines.append(f"Głębokość:    {doc.mold_depth_mm} mm")
    lines.append(f"Masa:         {doc.mold_weight_kg} kg")
    lines.append(f"Stack height: {doc.stack_height_mm} mm")
    lines.append("")
    
    # Materiały
    lines.append("-" * 70)
    lines.append("MATERIAŁY")
    lines.append("-" * 70)
    lines.append(f"Podstawa:     {doc.mold_base_steel}")
    lines.append(f"Gniazdo:      {doc.cavity_steel}")
    lines.append(f"Rdzeń:        {doc.core_steel}")
    lines.append("")
    
    # Wlew
    lines.append("-" * 70)
    lines.append("SYSTEM WLEWOWY")
    lines.append("-" * 70)
    lines.append(f"Typ wlewu:    {doc.gate_type.value}")
    lines.append(f"Lokalizacja:  {doc.gate_location}")
    if doc.runner_layout:
        lines.append(f"Układ kanałów:{doc.runner_layout}")
    lines.append("")
    
    # Chłodzenie
    if doc.cooling_system:
        lines.append("-" * 70)
        lines.append("SYSTEM CHŁODZENIA")
        lines.append("-" * 70)
        lines.append(f"Całkowity przepływ: {doc.cooling_system.total_flow_l_min} l/min")
        lines.append(f"Czynnik:            {doc.cooling_system.coolant_type}")
        lines.append("")
        lines.append("Obiegi:")
        for c in doc.cooling_system.circuits:
            lines.append(f"  [{c.circuit_id}] {c.name}")
            lines.append(f"      Lokalizacja: {c.location}")
            lines.append(f"      Typ:         {c.circuit_type.value}")
            lines.append(f"      Przepływ:    {c.recommended_flow_l_min} l/min @ {c.recommended_temp_c}°C")
            lines.append(f"      IN:          {c.inlet_position}")
            lines.append(f"      OUT:         {c.outlet_position}")
            lines.append("")
    
    # Hot runner
    if doc.hot_runner:
        lines.append("-" * 70)
        lines.append("HOT RUNNER")
        lines.append("-" * 70)
        lines.append(f"Producent:    {doc.hot_runner.manufacturer}")
        lines.append(f"Model:        {doc.hot_runner.model}")
        lines.append(f"Typ:          {doc.hot_runner.hr_type.value}")
        lines.append(f"Ilość dysz:   {doc.hot_runner.num_drops}")
        lines.append(f"Moc całk.:    {doc.hot_runner.total_power_kw} kW")
        lines.append(f"Kontroler:    {doc.hot_runner.controller_manufacturer} {doc.hot_runner.controller_model}")
        lines.append("")
        lines.append("Strefy grzewcze:")
        for z in doc.hot_runner.zones:
            lines.append(f"  [{z.zone_id}] {z.zone_name} ({z.zone_type})")
            lines.append(f"      Moc: {z.heater_power_w}W | Temp: {z.setpoint_temp_c}°C | CH: {z.controller_channel}")
        lines.append("")
    
    # Suwaki
    if doc.slides:
        lines.append("-" * 70)
        lines.append("SUWAKI / SLIDES")
        lines.append("-" * 70)
        for s in doc.slides:
            lines.append(f"  [{s.slide_id}] {s.name}")
            lines.append(f"      Lokalizacja: {s.location}")
            lines.append(f"      Napęd:       {s.actuation_type}")
            lines.append(f"      Skok:        {s.stroke_mm} mm")
        lines.append("")
    
    # Wymagania maszynowe
    lines.append("-" * 70)
    lines.append("WYMAGANIA MASZYNOWE")
    lines.append("-" * 70)
    lines.append(f"Siła zwarcia min.:      {doc.min_clamping_force_kn} kN")
    lines.append(f"Siła zwarcia zalecana:  {doc.recommended_clamping_force_kn} kN")
    lines.append(f"Jednostka wtrysku min.: {doc.min_injection_unit_cm3} cm³")
    lines.append(f"Pierścień centrujący:   Ø{doc.locating_ring_diameter_mm} mm")
    lines.append("")
    
    # Specjalne wymagania
    if doc.special_requirements:
        lines.append("-" * 70)
        lines.append("⚠️ SPECJALNE WYMAGANIA")
        lines.append("-" * 70)
        for req in doc.special_requirements:
            lines.append(f"  • {req}")
        lines.append("")
    
    # Znane problemy
    if doc.known_issues:
        lines.append("-" * 70)
        lines.append("🔧 ZNANE PROBLEMY")
        lines.append("-" * 70)
        for issue in doc.known_issues:
            lines.append(f"  • {issue}")
        lines.append("")
    
    # Wskazówki
    if doc.tips_and_tricks:
        lines.append("-" * 70)
        lines.append("💡 WSKAZÓWKI")
        lines.append("-" * 70)
        for tip in doc.tips_and_tricks:
            lines.append(f"  • {tip}")
        lines.append("")
    
    # Konserwacja
    if doc.maintenance_schedule:
        lines.append("-" * 70)
        lines.append("📅 HARMONOGRAM KONSERWACJI")
        lines.append("-" * 70)
        ms = doc.maintenance_schedule
        lines.append(f"  Czyszczenie:      co {ms.cleaning_interval_shots:,} strzałów")
        lines.append(f"  Smarowanie:       co {ms.lubrication_interval_shots:,} strzałów")
        lines.append(f"  Inspekcja:        co {ms.inspection_interval_shots:,} strzałów")
        lines.append("")
    
    lines.append("=" * 70)
    if doc.updated_at:
        lines.append(f"Ostatnia aktualizacja: {doc.updated_at.strftime('%Y-%m-%d %H:%M')}")
    lines.append("=" * 70)
    
    return "\n".join(lines)


# =============================================================================
# MAIN (TEST)
# =============================================================================

if __name__ == "__main__":
    # Przykładowa dokumentacja formy
    builder = MoldDocumentationBuilder("M-2024-001", "Forma obudowy ECU 4gn")
    
    doc = (builder
        .set_basic_info(
            mold_type=MoldType.HOT_RUNNER,
            part_number="ECU-HOUSING-01",
            part_name="Obudowa sterownika ECU",
            num_cavities=4,
            shot_weight_g=180
        )
        .set_mold_dimensions(
            width_mm=496,
            height_mm=596,
            depth_mm=520,
            weight_kg=850,
            stack_height_mm=520
        )
        .set_materials(
            mold_base="P20",
            cavity_steel="H13 (52 HRC)",
            core_steel="H13 (50 HRC)"
        )
        .set_gate_info(
            gate_type=GateType.VALVE,
            gate_location="Centralny - spód detalu",
            runner_layout="H-pattern balanced"
        )
        .add_cooling_circuit(
            circuit_id="C1",
            name="Cavity fixed side",
            circuit_type=CoolingCircuitType.PARALLEL,
            location="fixed",
            channel_diameter_mm=10,
            channel_length_mm=800,
            num_channels=4,
            recommended_flow_l_min=12,
            recommended_temp_c=80,
            inlet_position="Góra lewa - niebieski",
            outlet_position="Góra prawa - czerwony"
        )
        .add_cooling_circuit(
            circuit_id="C2",
            name="Core moving side",
            circuit_type=CoolingCircuitType.BAFFLE,
            location="moving",
            channel_diameter_mm=10,
            channel_length_mm=600,
            num_channels=4,
            recommended_flow_l_min=10,
            recommended_temp_c=80,
            inlet_position="Dół lewa - niebieski",
            outlet_position="Dół prawa - czerwony"
        )
        .set_hot_runner(
            manufacturer="Mold-Masters",
            model="Master-Series 4-drop",
            hr_type=HotRunnerType.VALVE_GATE,
            num_drops=4,
            controller_manufacturer="Mold-Masters",
            controller_model="TempMaster M2",
            total_power_kw=8.5,
            operating_voltage=230
        )
        .add_hr_zone("Z1", "Manifold główny", "manifold", 2500, 295, 1)
        .add_hr_zone("Z2", "Dysza 1", "nozzle", 750, 290, 2)
        .add_hr_zone("Z3", "Dysza 2", "nozzle", 750, 290, 3)
        .add_hr_zone("Z4", "Dysza 3", "nozzle", 750, 290, 4)
        .add_hr_zone("Z5", "Dysza 4", "nozzle", 750, 290, 5)
        .add_slide("S1", "Suwak lewy - otwór montażowy", "left", "angle_pin", 35)
        .add_slide("S2", "Suwak prawy - otwór montażowy", "right", "angle_pin", 35)
        .set_ejection("pins", 24, 80, has_air_poppet=True)
        .set_machine_requirements(
            min_clamping_kn=2500,
            recommended_clamping_kn=3000,
            min_injection_cm3=250,
            locating_ring_diameter=125
        )
        .set_maintenance_schedule(50000, 10000, 100000)
        .add_special_requirement("Materiał: PA66-GF30 - SUSZENIE OBOWIĄZKOWE!")
        .add_special_requirement("Hot runner: nagrzewać przed formą (różnica max 30°C)")
        .add_special_requirement("Suwaki: sprawdzić blokady przed każdym uruchomieniem")
        .add_known_issue("Gniazdo #3 - tendencja do słabszego połysku - sprawdzić odpowietrzenie")
        .add_tip("Przy pierwszym uruchomieniu po weekendzie - 10 cykli rozgrzewkowych")
        .add_tip("Optymalna temp. formy dla połysku: 100°C ±5°C")
        .build()
    )
    
    # Wydrukuj dokumentację
    logger.info(export_mold_documentation_to_text(doc))
