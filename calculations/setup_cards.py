"""
SETUP CARDS MODULE
==================

System zarządzania kartami ustawień procesu (Setup Cards / Receptury).

Funkcje:
- Definiowanie struktury karty procesu
- Zapisywanie parametrów plastycznych (nie maszynowych!)
- Wersjonowanie receptur
- Eksport do różnych formatów
- Porównywanie kart

Zgodność z podejściem "Scientific Molding":
- Dokumentujemy parametry plastyczne, nie maszynowe
- Karta działa na każdej odpowiedniej maszynie

Author: ARGUS System
Version: 1.0
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any, Tuple
from enum import Enum
from datetime import datetime
import json
import hashlib
import logging

logger = logging.getLogger(__name__)


# =============================================================================
# ENUMERATIONS
# =============================================================================

class SetupCardStatus(str, Enum):
    """Status karty ustawień."""
    DRAFT = "draft"           # W przygotowaniu
    VALIDATED = "validated"   # Zwalidowana
    APPROVED = "approved"     # Zatwierdzona do produkcji
    ARCHIVED = "archived"     # Zarchiwizowana
    SUPERSEDED = "superseded" # Zastąpiona nowszą wersją


class ParameterType(str, Enum):
    """Typ parametru."""
    PLASTIC = "plastic"       # Parametr plastyczny (uniwersalny)
    MACHINE = "machine"       # Parametr maszynowy (specyficzny)
    QUALITY = "quality"       # Parametr jakościowy
    REFERENCE = "reference"   # Wartość referencyjna


# =============================================================================
# DATA CLASSES
# =============================================================================

@dataclass
class TemperatureProfile:
    """Profil temperatur cylindra i formy."""
    # Cylinder [°C]
    barrel_zone_1: float       # Strefa podajnika
    barrel_zone_2: float
    barrel_zone_3: float
    barrel_zone_4: float       # Strefa dozowania
    nozzle: float
    
    # Tolerancje
    barrel_tolerance: float = 5.0  # ±°C
    
    # Forma [°C]
    mold_temp_fixed: float = 0.0   # Strona stała
    mold_temp_moving: float = 0.0  # Strona ruchoma
    mold_tolerance: float = 3.0    # ±°C
    
    # Hot runner (jeśli dotyczy)
    hot_runner_zones: List[float] = field(default_factory=list)
    hot_runner_tolerance: float = 5.0


@dataclass
class InjectionProfile:
    """Profil wtrysku - PLASTIC PARAMETERS."""
    # Ciśnienia plastyczne [bar]
    peak_plastic_pressure: float     # Szczytowe ciśnienie w dyszy
    pack_plastic_pressure: float     # Ciśnienie docisku (plastyczne)
    
    # Czasy [s]
    fill_time: float                 # Czas napełnienia (cel)
    
    # Objętości [cm³]
    shot_volume: float               # Objętość strzału
    cushion_volume: float            # Poduszka (objętość)
    
    # Transfer (V/P switchover)
    transfer_position_mm: float      # Pozycja przełączenia [mm]
    transfer_percent: float          # % wypełnienia przy przełączeniu
    
    # Pola z domyślnymi wartościami na końcu
    fill_time_tolerance: float = 0.1 # ±s
    
    # Profile prędkości (opcjonalne)
    velocity_profile: List[Tuple[float, float]] = field(default_factory=list)  # [(pozycja%, prędkość%)]


@dataclass
class HoldingProfile:
    """Profil fazy docisku."""
    # Profil ciśnienia docisku
    # Format: [(czas_s, ciśnienie_bar), ...]
    pressure_profile: List[Tuple[float, float]] = field(default_factory=list)
    
    # Alternatywnie - pojedyncze wartości
    holding_pressure_bar: float = 0.0
    holding_time_s: float = 0.0
    
    # Gate seal study results
    gate_seal_time_s: Optional[float] = None


@dataclass
class CoolingProfile:
    """Profil chłodzenia."""
    cooling_time_s: float
    cooling_time_tolerance: float = 1.0  # ±s
    
    # Przepływy chłodziwa [l/min]
    coolant_flow_fixed: Optional[float] = None
    coolant_flow_moving: Optional[float] = None
    
    # Temperatury chłodziwa [°C]
    coolant_temp_in: Optional[float] = None
    coolant_temp_out_max: Optional[float] = None
    
    # Temperatura wypraski przy wypychaniu [°C]
    part_ejection_temp: Optional[float] = None


@dataclass
class QualityTargets:
    """Cele jakościowe."""
    # Masa [g]
    part_weight_nominal: float
    part_weight_tolerance: float  # ±g
    
    # Wymiary krytyczne
    critical_dimensions: List[Dict[str, Any]] = field(default_factory=list)
    # Format: [{"name": "długość", "nominal": 100.0, "tolerance": 0.1, "unit": "mm"}, ...]
    
    # Wizualne
    surface_requirements: str = ""
    color_requirements: str = ""
    
    # Funkcjonalne
    functional_requirements: List[str] = field(default_factory=list)


@dataclass
class MachineRequirements:
    """Wymagania maszynowe (minimalne)."""
    # Siła zwarcia
    min_clamping_force_kn: float
    recommended_clamping_force_kn: float
    
    # Jednostka wtrysku
    min_shot_capacity_cm3: float
    min_injection_pressure_bar: float
    min_injection_rate_cm3s: float
    
    # Rozmiar ślimaka
    screw_diameter_mm: float
    
    # Inne
    min_mold_height_mm: float
    max_mold_height_mm: float
    min_daylight_mm: float


@dataclass
class MaterialInfo:
    """Informacje o materiale."""
    material_id: str
    material_name: str
    supplier: str
    grade: str
    color: str = ""
    lot_number: str = ""
    
    # Suszenie
    drying_required: bool = False
    drying_temp_c: float = 0.0
    drying_time_h: float = 0.0
    max_moisture_percent: float = 0.0
    
    # Przetwórstwo
    melt_temp_range: Tuple[float, float] = (0.0, 0.0)
    mold_temp_range: Tuple[float, float] = (0.0, 0.0)


@dataclass
class SetupCard:
    """Kompletna karta ustawień procesu."""
    
    # === IDENTYFIKACJA ===
    card_id: str
    version: int
    status: SetupCardStatus
    
    # Detal
    part_number: str
    part_name: str
    part_revision: str
    
    # Forma
    mold_id: str
    mold_name: str
    num_cavities: int
    
    # === MATERIAŁ ===
    material: MaterialInfo
    
    # === PARAMETRY PROCESU ===
    temperatures: TemperatureProfile
    injection: InjectionProfile
    holding: HoldingProfile
    cooling: CoolingProfile
    
    # === JAKOŚĆ ===
    quality_targets: QualityTargets
    
    # === WYMAGANIA MASZYNOWE ===
    machine_requirements: MachineRequirements
    
    # === CZASY CYKLU ===
    target_cycle_time_s: float
    cycle_time_tolerance_s: float = 2.0
    
    # === METADATA ===
    created_by: str = ""
    created_at: Optional[datetime] = None
    approved_by: str = ""
    approved_at: Optional[datetime] = None
    last_modified_by: str = ""
    last_modified_at: Optional[datetime] = None
    
    # Notatki
    process_notes: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    
    # Historia zmian
    change_history: List[Dict[str, Any]] = field(default_factory=list)
    
    def calculate_checksum(self) -> str:
        """Oblicza checksum karty dla weryfikacji integralności."""
        data = {
            "part_number": self.part_number,
            "mold_id": self.mold_id,
            "material_id": self.material.material_id,
            "temperatures": {
                "barrel": [self.temperatures.barrel_zone_1, self.temperatures.barrel_zone_2,
                          self.temperatures.barrel_zone_3, self.temperatures.barrel_zone_4],
                "nozzle": self.temperatures.nozzle,
                "mold": [self.temperatures.mold_temp_fixed, self.temperatures.mold_temp_moving],
            },
            "injection": {
                "peak_pressure": self.injection.peak_plastic_pressure,
                "fill_time": self.injection.fill_time,
            },
            "holding": {
                "pressure": self.holding.holding_pressure_bar,
                "time": self.holding.holding_time_s,
            },
            "cooling_time": self.cooling.cooling_time_s,
            "cycle_time": self.target_cycle_time_s,
        }
        json_str = json.dumps(data, sort_keys=True)
        return hashlib.md5(json_str.encode()).hexdigest()[:8]


# =============================================================================
# SETUP CARD BUILDER
# =============================================================================

class SetupCardBuilder:
    """Builder do tworzenia kart ustawień."""
    
    def __init__(self):
        self._card = None
        self._reset()
    
    def _reset(self):
        """Resetuje builder."""
        self._part_info = {}
        self._mold_info = {}
        self._material_info = {}
        self._temperatures = {}
        self._injection = {}
        self._holding = {}
        self._cooling = {}
        self._quality = {}
        self._machine = {}
        self._metadata = {}
    
    def set_part_info(
        self,
        part_number: str,
        part_name: str,
        part_revision: str = "A"
    ) -> 'SetupCardBuilder':
        """Ustawia informacje o detalu."""
        self._part_info = {
            "part_number": part_number,
            "part_name": part_name,
            "part_revision": part_revision,
        }
        return self
    
    def set_mold_info(
        self,
        mold_id: str,
        mold_name: str,
        num_cavities: int
    ) -> 'SetupCardBuilder':
        """Ustawia informacje o formie."""
        self._mold_info = {
            "mold_id": mold_id,
            "mold_name": mold_name,
            "num_cavities": num_cavities,
        }
        return self
    
    def set_material(
        self,
        material_id: str,
        material_name: str,
        supplier: str,
        grade: str,
        color: str = "",
        drying_required: bool = False,
        drying_temp_c: float = 0.0,
        drying_time_h: float = 0.0,
        max_moisture: float = 0.0,
        melt_temp_range: Tuple[float, float] = (0.0, 0.0),
        mold_temp_range: Tuple[float, float] = (0.0, 0.0)
    ) -> 'SetupCardBuilder':
        """Ustawia informacje o materiale."""
        self._material_info = {
            "material_id": material_id,
            "material_name": material_name,
            "supplier": supplier,
            "grade": grade,
            "color": color,
            "drying_required": drying_required,
            "drying_temp_c": drying_temp_c,
            "drying_time_h": drying_time_h,
            "max_moisture_percent": max_moisture,
            "melt_temp_range": melt_temp_range,
            "mold_temp_range": mold_temp_range,
        }
        return self
    
    def set_temperatures(
        self,
        barrel_zones: List[float],  # [zone1, zone2, zone3, zone4]
        nozzle: float,
        mold_fixed: float,
        mold_moving: float,
        hot_runner_zones: List[float] = None
    ) -> 'SetupCardBuilder':
        """Ustawia profil temperatur."""
        self._temperatures = {
            "barrel_zone_1": barrel_zones[0] if len(barrel_zones) > 0 else 0,
            "barrel_zone_2": barrel_zones[1] if len(barrel_zones) > 1 else 0,
            "barrel_zone_3": barrel_zones[2] if len(barrel_zones) > 2 else 0,
            "barrel_zone_4": barrel_zones[3] if len(barrel_zones) > 3 else 0,
            "nozzle": nozzle,
            "mold_temp_fixed": mold_fixed,
            "mold_temp_moving": mold_moving,
            "hot_runner_zones": hot_runner_zones or [],
        }
        return self
    
    def set_injection(
        self,
        peak_pressure: float,
        pack_pressure: float,
        fill_time: float,
        shot_volume: float,
        cushion_volume: float,
        transfer_position: float,
        transfer_percent: float = 95.0
    ) -> 'SetupCardBuilder':
        """Ustawia parametry wtrysku."""
        self._injection = {
            "peak_plastic_pressure": peak_pressure,
            "pack_plastic_pressure": pack_pressure,
            "fill_time": fill_time,
            "shot_volume": shot_volume,
            "cushion_volume": cushion_volume,
            "transfer_position_mm": transfer_position,
            "transfer_percent": transfer_percent,
        }
        return self
    
    def set_holding(
        self,
        pressure: float,
        time: float,
        gate_seal_time: float = None
    ) -> 'SetupCardBuilder':
        """Ustawia parametry docisku."""
        self._holding = {
            "holding_pressure_bar": pressure,
            "holding_time_s": time,
            "gate_seal_time_s": gate_seal_time,
        }
        return self
    
    def set_cooling(
        self,
        cooling_time: float,
        coolant_flow_fixed: float = None,
        coolant_flow_moving: float = None,
        part_ejection_temp: float = None
    ) -> 'SetupCardBuilder':
        """Ustawia parametry chłodzenia."""
        self._cooling = {
            "cooling_time_s": cooling_time,
            "coolant_flow_fixed": coolant_flow_fixed,
            "coolant_flow_moving": coolant_flow_moving,
            "part_ejection_temp": part_ejection_temp,
        }
        return self
    
    def set_quality_targets(
        self,
        part_weight: float,
        weight_tolerance: float,
        critical_dimensions: List[Dict] = None,
        surface_requirements: str = "",
        functional_requirements: List[str] = None
    ) -> 'SetupCardBuilder':
        """Ustawia cele jakościowe."""
        self._quality = {
            "part_weight_nominal": part_weight,
            "part_weight_tolerance": weight_tolerance,
            "critical_dimensions": critical_dimensions or [],
            "surface_requirements": surface_requirements,
            "functional_requirements": functional_requirements or [],
        }
        return self
    
    def set_machine_requirements(
        self,
        min_clamping_kn: float,
        recommended_clamping_kn: float,
        min_shot_capacity: float,
        min_injection_pressure: float,
        screw_diameter: float
    ) -> 'SetupCardBuilder':
        """Ustawia wymagania maszynowe."""
        self._machine = {
            "min_clamping_force_kn": min_clamping_kn,
            "recommended_clamping_force_kn": recommended_clamping_kn,
            "min_shot_capacity_cm3": min_shot_capacity,
            "min_injection_pressure_bar": min_injection_pressure,
            "screw_diameter_mm": screw_diameter,
        }
        return self
    
    def set_cycle_time(
        self,
        target_cycle_time: float,
        tolerance: float = 2.0
    ) -> 'SetupCardBuilder':
        """Ustawia docelowy czas cyklu."""
        self._metadata["target_cycle_time_s"] = target_cycle_time
        self._metadata["cycle_time_tolerance_s"] = tolerance
        return self
    
    def set_creator(self, name: str) -> 'SetupCardBuilder':
        """Ustawia twórcę karty."""
        self._metadata["created_by"] = name
        return self
    
    def add_note(self, note: str) -> 'SetupCardBuilder':
        """Dodaje notatkę."""
        if "notes" not in self._metadata:
            self._metadata["notes"] = []
        self._metadata["notes"].append(note)
        return self
    
    def add_warning(self, warning: str) -> 'SetupCardBuilder':
        """Dodaje ostrzeżenie."""
        if "warnings" not in self._metadata:
            self._metadata["warnings"] = []
        self._metadata["warnings"].append(warning)
        return self
    
    def build(self, card_id: str = None) -> SetupCard:
        """Buduje kartę ustawień."""
        # Generuj ID jeśli nie podano
        if not card_id:
            timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
            card_id = f"SC-{self._part_info.get('part_number', 'XXX')}-{timestamp}"
        
        # Utwórz obiekty składowe
        material = MaterialInfo(
            material_id=self._material_info.get("material_id", ""),
            material_name=self._material_info.get("material_name", ""),
            supplier=self._material_info.get("supplier", ""),
            grade=self._material_info.get("grade", ""),
            color=self._material_info.get("color", ""),
            drying_required=self._material_info.get("drying_required", False),
            drying_temp_c=self._material_info.get("drying_temp_c", 0.0),
            drying_time_h=self._material_info.get("drying_time_h", 0.0),
            max_moisture_percent=self._material_info.get("max_moisture_percent", 0.0),
            melt_temp_range=self._material_info.get("melt_temp_range", (0.0, 0.0)),
            mold_temp_range=self._material_info.get("mold_temp_range", (0.0, 0.0)),
        )
        
        temperatures = TemperatureProfile(
            barrel_zone_1=self._temperatures.get("barrel_zone_1", 0.0),
            barrel_zone_2=self._temperatures.get("barrel_zone_2", 0.0),
            barrel_zone_3=self._temperatures.get("barrel_zone_3", 0.0),
            barrel_zone_4=self._temperatures.get("barrel_zone_4", 0.0),
            nozzle=self._temperatures.get("nozzle", 0.0),
            mold_temp_fixed=self._temperatures.get("mold_temp_fixed", 0.0),
            mold_temp_moving=self._temperatures.get("mold_temp_moving", 0.0),
            hot_runner_zones=self._temperatures.get("hot_runner_zones", []),
        )
        
        injection = InjectionProfile(
            peak_plastic_pressure=self._injection.get("peak_plastic_pressure", 0.0),
            pack_plastic_pressure=self._injection.get("pack_plastic_pressure", 0.0),
            fill_time=self._injection.get("fill_time", 0.0),
            shot_volume=self._injection.get("shot_volume", 0.0),
            cushion_volume=self._injection.get("cushion_volume", 0.0),
            transfer_position_mm=self._injection.get("transfer_position_mm", 0.0),
            transfer_percent=self._injection.get("transfer_percent", 95.0),
        )
        
        holding = HoldingProfile(
            holding_pressure_bar=self._holding.get("holding_pressure_bar", 0.0),
            holding_time_s=self._holding.get("holding_time_s", 0.0),
            gate_seal_time_s=self._holding.get("gate_seal_time_s"),
        )
        
        cooling = CoolingProfile(
            cooling_time_s=self._cooling.get("cooling_time_s", 0.0),
            coolant_flow_fixed=self._cooling.get("coolant_flow_fixed"),
            coolant_flow_moving=self._cooling.get("coolant_flow_moving"),
            part_ejection_temp=self._cooling.get("part_ejection_temp"),
        )
        
        quality_targets = QualityTargets(
            part_weight_nominal=self._quality.get("part_weight_nominal", 0.0),
            part_weight_tolerance=self._quality.get("part_weight_tolerance", 0.0),
            critical_dimensions=self._quality.get("critical_dimensions", []),
            surface_requirements=self._quality.get("surface_requirements", ""),
            functional_requirements=self._quality.get("functional_requirements", []),
        )
        
        machine_requirements = MachineRequirements(
            min_clamping_force_kn=self._machine.get("min_clamping_force_kn", 0.0),
            recommended_clamping_force_kn=self._machine.get("recommended_clamping_force_kn", 0.0),
            min_shot_capacity_cm3=self._machine.get("min_shot_capacity_cm3", 0.0),
            min_injection_pressure_bar=self._machine.get("min_injection_pressure_bar", 0.0),
            min_injection_rate_cm3s=self._machine.get("min_injection_rate_cm3s", 0.0),
            screw_diameter_mm=self._machine.get("screw_diameter_mm", 0.0),
            min_mold_height_mm=self._machine.get("min_mold_height_mm", 0.0),
            max_mold_height_mm=self._machine.get("max_mold_height_mm", 0.0),
            min_daylight_mm=self._machine.get("min_daylight_mm", 0.0),
        )
        
        # Utwórz kartę
        card = SetupCard(
            card_id=card_id,
            version=1,
            status=SetupCardStatus.DRAFT,
            
            part_number=self._part_info.get("part_number", ""),
            part_name=self._part_info.get("part_name", ""),
            part_revision=self._part_info.get("part_revision", "A"),
            
            mold_id=self._mold_info.get("mold_id", ""),
            mold_name=self._mold_info.get("mold_name", ""),
            num_cavities=self._mold_info.get("num_cavities", 1),
            
            material=material,
            temperatures=temperatures,
            injection=injection,
            holding=holding,
            cooling=cooling,
            quality_targets=quality_targets,
            machine_requirements=machine_requirements,
            
            target_cycle_time_s=self._metadata.get("target_cycle_time_s", 0.0),
            cycle_time_tolerance_s=self._metadata.get("cycle_time_tolerance_s", 2.0),
            
            created_by=self._metadata.get("created_by", ""),
            created_at=datetime.now(),
            
            process_notes=self._metadata.get("notes", []),
            warnings=self._metadata.get("warnings", []),
        )
        
        # Reset builder
        self._reset()
        
        return card


# =============================================================================
# EXPORT FUNCTIONS
# =============================================================================

def export_setup_card_to_dict(card: SetupCard) -> Dict[str, Any]:
    """Eksportuje kartę do formatu JSON-serializable."""
    return {
        "header": {
            "card_id": card.card_id,
            "version": card.version,
            "status": card.status.value,
            "checksum": card.calculate_checksum(),
            "created_by": card.created_by,
            "created_at": card.created_at.isoformat() if card.created_at else None,
            "approved_by": card.approved_by,
            "approved_at": card.approved_at.isoformat() if card.approved_at else None,
        },
        "part": {
            "number": card.part_number,
            "name": card.part_name,
            "revision": card.part_revision,
        },
        "mold": {
            "id": card.mold_id,
            "name": card.mold_name,
            "cavities": card.num_cavities,
        },
        "material": {
            "id": card.material.material_id,
            "name": card.material.material_name,
            "supplier": card.material.supplier,
            "grade": card.material.grade,
            "color": card.material.color,
            "drying": {
                "required": card.material.drying_required,
                "temp_c": card.material.drying_temp_c,
                "time_h": card.material.drying_time_h,
                "max_moisture_percent": card.material.max_moisture_percent,
            },
        },
        "temperatures": {
            "barrel_zones_c": [
                card.temperatures.barrel_zone_1,
                card.temperatures.barrel_zone_2,
                card.temperatures.barrel_zone_3,
                card.temperatures.barrel_zone_4,
            ],
            "barrel_tolerance_c": card.temperatures.barrel_tolerance,
            "nozzle_c": card.temperatures.nozzle,
            "mold_fixed_c": card.temperatures.mold_temp_fixed,
            "mold_moving_c": card.temperatures.mold_temp_moving,
            "mold_tolerance_c": card.temperatures.mold_tolerance,
            "hot_runner_zones_c": card.temperatures.hot_runner_zones,
        },
        "injection": {
            "peak_plastic_pressure_bar": card.injection.peak_plastic_pressure,
            "pack_plastic_pressure_bar": card.injection.pack_plastic_pressure,
            "fill_time_s": card.injection.fill_time,
            "fill_time_tolerance_s": card.injection.fill_time_tolerance,
            "shot_volume_cm3": card.injection.shot_volume,
            "cushion_volume_cm3": card.injection.cushion_volume,
            "transfer_position_mm": card.injection.transfer_position_mm,
            "transfer_percent": card.injection.transfer_percent,
        },
        "holding": {
            "pressure_bar": card.holding.holding_pressure_bar,
            "time_s": card.holding.holding_time_s,
            "gate_seal_time_s": card.holding.gate_seal_time_s,
            "pressure_profile": card.holding.pressure_profile,
        },
        "cooling": {
            "time_s": card.cooling.cooling_time_s,
            "tolerance_s": card.cooling.cooling_time_tolerance,
            "coolant_flow_fixed_lpm": card.cooling.coolant_flow_fixed,
            "coolant_flow_moving_lpm": card.cooling.coolant_flow_moving,
            "part_ejection_temp_c": card.cooling.part_ejection_temp,
        },
        "cycle_time": {
            "target_s": card.target_cycle_time_s,
            "tolerance_s": card.cycle_time_tolerance_s,
        },
        "quality": {
            "part_weight_g": card.quality_targets.part_weight_nominal,
            "weight_tolerance_g": card.quality_targets.part_weight_tolerance,
            "critical_dimensions": card.quality_targets.critical_dimensions,
            "surface_requirements": card.quality_targets.surface_requirements,
            "functional_requirements": card.quality_targets.functional_requirements,
        },
        "machine_requirements": {
            "min_clamping_kn": card.machine_requirements.min_clamping_force_kn,
            "recommended_clamping_kn": card.machine_requirements.recommended_clamping_force_kn,
            "min_shot_capacity_cm3": card.machine_requirements.min_shot_capacity_cm3,
            "min_injection_pressure_bar": card.machine_requirements.min_injection_pressure_bar,
            "screw_diameter_mm": card.machine_requirements.screw_diameter_mm,
        },
        "notes": card.process_notes,
        "warnings": card.warnings,
    }


def export_setup_card_to_text(card: SetupCard) -> str:
    """Generuje tekstową reprezentację karty (do druku)."""
    lines = []
    
    # Nagłówek
    lines.append("=" * 70)
    lines.append("KARTA USTAWIEŃ PROCESU / SETUP CARD")
    lines.append("=" * 70)
    lines.append("")
    lines.append(f"ID Karty: {card.card_id}    Wersja: {card.version}    Status: {card.status.value}")
    lines.append(f"Checksum: {card.calculate_checksum()}")
    lines.append("")
    
    # Detal i forma
    lines.append("-" * 70)
    lines.append("DETAL / PART")
    lines.append("-" * 70)
    lines.append(f"Numer:    {card.part_number}")
    lines.append(f"Nazwa:    {card.part_name}")
    lines.append(f"Rewizja:  {card.part_revision}")
    lines.append("")
    lines.append(f"Forma:    {card.mold_id} - {card.mold_name}")
    lines.append(f"Gniazda:  {card.num_cavities}")
    lines.append("")
    
    # Materiał
    lines.append("-" * 70)
    lines.append("MATERIAŁ / MATERIAL")
    lines.append("-" * 70)
    lines.append(f"Typ:      {card.material.material_id} - {card.material.material_name}")
    lines.append(f"Dostawca: {card.material.supplier}")
    lines.append(f"Gatunek:  {card.material.grade}")
    if card.material.color:
        lines.append(f"Kolor:    {card.material.color}")
    if card.material.drying_required:
        lines.append("")
        lines.append(f"⚠️ SUSZENIE WYMAGANE!")
        lines.append(f"   Temperatura: {card.material.drying_temp_c}°C")
        lines.append(f"   Czas:        {card.material.drying_time_h}h")
        lines.append(f"   Max wilgoć:  {card.material.max_moisture_percent}%")
    lines.append("")
    
    # Temperatury
    lines.append("-" * 70)
    lines.append("TEMPERATURY / TEMPERATURES")
    lines.append("-" * 70)
    lines.append("Cylinder [°C]:")
    lines.append(f"  Strefa 1 (podajnik): {card.temperatures.barrel_zone_1} ±{card.temperatures.barrel_tolerance}")
    lines.append(f"  Strefa 2:            {card.temperatures.barrel_zone_2} ±{card.temperatures.barrel_tolerance}")
    lines.append(f"  Strefa 3:            {card.temperatures.barrel_zone_3} ±{card.temperatures.barrel_tolerance}")
    lines.append(f"  Strefa 4 (dozowanie):{card.temperatures.barrel_zone_4} ±{card.temperatures.barrel_tolerance}")
    lines.append(f"  Dysza:               {card.temperatures.nozzle} ±{card.temperatures.barrel_tolerance}")
    lines.append("")
    lines.append("Forma [°C]:")
    lines.append(f"  Strona stała:        {card.temperatures.mold_temp_fixed} ±{card.temperatures.mold_tolerance}")
    lines.append(f"  Strona ruchoma:      {card.temperatures.mold_temp_moving} ±{card.temperatures.mold_tolerance}")
    
    if card.temperatures.hot_runner_zones:
        lines.append("")
        lines.append("Hot Runner [°C]:")
        for i, temp in enumerate(card.temperatures.hot_runner_zones, 1):
            lines.append(f"  Strefa {i}:           {temp} ±{card.temperatures.hot_runner_tolerance}")
    lines.append("")
    
    # Wtrysk
    lines.append("-" * 70)
    lines.append("WTRYSK / INJECTION (Parametry plastyczne)")
    lines.append("-" * 70)
    lines.append(f"Ciśnienie szczytowe (plastyczne): {card.injection.peak_plastic_pressure} bar")
    lines.append(f"Czas napełnienia:                 {card.injection.fill_time} ±{card.injection.fill_time_tolerance} s")
    lines.append(f"Objętość strzału:                 {card.injection.shot_volume} cm³")
    lines.append(f"Poduszka:                         {card.injection.cushion_volume} cm³")
    lines.append(f"Punkt przełączenia V/P:           {card.injection.transfer_position_mm} mm ({card.injection.transfer_percent}%)")
    lines.append("")
    
    # Docisk
    lines.append("-" * 70)
    lines.append("DOCISK / HOLDING")
    lines.append("-" * 70)
    lines.append(f"Ciśnienie docisku:    {card.holding.holding_pressure_bar} bar")
    lines.append(f"Czas docisku:         {card.holding.holding_time_s} s")
    if card.holding.gate_seal_time_s:
        lines.append(f"Gate seal time:       {card.holding.gate_seal_time_s} s")
    lines.append("")
    
    # Chłodzenie
    lines.append("-" * 70)
    lines.append("CHŁODZENIE / COOLING")
    lines.append("-" * 70)
    lines.append(f"Czas chłodzenia:      {card.cooling.cooling_time_s} ±{card.cooling.cooling_time_tolerance} s")
    if card.cooling.coolant_flow_fixed:
        lines.append(f"Przepływ (stała):     {card.cooling.coolant_flow_fixed} l/min")
    if card.cooling.coolant_flow_moving:
        lines.append(f"Przepływ (ruchoma):   {card.cooling.coolant_flow_moving} l/min")
    if card.cooling.part_ejection_temp:
        lines.append(f"Temp. wypychania:     {card.cooling.part_ejection_temp}°C")
    lines.append("")
    
    # Czas cyklu
    lines.append("-" * 70)
    lines.append("CZAS CYKLU / CYCLE TIME")
    lines.append("-" * 70)
    lines.append(f"Cel:      {card.target_cycle_time_s} ±{card.cycle_time_tolerance_s} s")
    lines.append("")
    
    # Jakość
    lines.append("-" * 70)
    lines.append("CELE JAKOŚCIOWE / QUALITY TARGETS")
    lines.append("-" * 70)
    lines.append(f"Masa wypraski: {card.quality_targets.part_weight_nominal} ±{card.quality_targets.part_weight_tolerance} g")
    if card.quality_targets.critical_dimensions:
        lines.append("")
        lines.append("Wymiary krytyczne:")
        for dim in card.quality_targets.critical_dimensions:
            lines.append(f"  {dim.get('name', 'N/A')}: {dim.get('nominal', 0)} ±{dim.get('tolerance', 0)} {dim.get('unit', 'mm')}")
    lines.append("")
    
    # Notatki i ostrzeżenia
    if card.warnings:
        lines.append("-" * 70)
        lines.append("⚠️ OSTRZEŻENIA / WARNINGS")
        lines.append("-" * 70)
        for w in card.warnings:
            lines.append(f"  • {w}")
        lines.append("")
    
    if card.process_notes:
        lines.append("-" * 70)
        lines.append("NOTATKI / NOTES")
        lines.append("-" * 70)
        for n in card.process_notes:
            lines.append(f"  • {n}")
        lines.append("")
    
    # Stopka
    lines.append("=" * 70)
    if card.created_by and card.created_at:
        lines.append(f"Utworzono: {card.created_by} @ {card.created_at.strftime('%Y-%m-%d %H:%M')}")
    if card.approved_by and card.approved_at:
        lines.append(f"Zatwierdzono: {card.approved_by} @ {card.approved_at.strftime('%Y-%m-%d %H:%M')}")
    lines.append("=" * 70)
    
    return "\n".join(lines)


# =============================================================================
# COMPARISON FUNCTIONS
# =============================================================================

def compare_setup_cards(card1: SetupCard, card2: SetupCard) -> Dict[str, Any]:
    """Porównuje dwie karty i zwraca różnice."""
    differences = {
        "card1_id": card1.card_id,
        "card2_id": card2.card_id,
        "temperature_diff": {},
        "injection_diff": {},
        "holding_diff": {},
        "cooling_diff": {},
        "other_diff": [],
    }
    
    # Temperatury
    temp_params = [
        ("barrel_zone_1", "Cylinder Z1"),
        ("barrel_zone_2", "Cylinder Z2"),
        ("barrel_zone_3", "Cylinder Z3"),
        ("barrel_zone_4", "Cylinder Z4"),
        ("nozzle", "Dysza"),
        ("mold_temp_fixed", "Forma stała"),
        ("mold_temp_moving", "Forma ruchoma"),
    ]
    
    for attr, name in temp_params:
        val1 = getattr(card1.temperatures, attr, 0)
        val2 = getattr(card2.temperatures, attr, 0)
        if abs(val1 - val2) > 0.1:
            differences["temperature_diff"][name] = {
                "card1": val1,
                "card2": val2,
                "diff": val2 - val1,
            }
    
    # Wtrysk
    inj_params = [
        ("peak_plastic_pressure", "Ciśnienie szczytowe", "bar"),
        ("fill_time", "Czas napełnienia", "s"),
        ("shot_volume", "Objętość strzału", "cm³"),
    ]
    
    for attr, name, unit in inj_params:
        val1 = getattr(card1.injection, attr, 0)
        val2 = getattr(card2.injection, attr, 0)
        if abs(val1 - val2) > 0.1:
            differences["injection_diff"][name] = {
                "card1": val1,
                "card2": val2,
                "diff": val2 - val1,
                "unit": unit,
            }
    
    # Docisk
    if abs(card1.holding.holding_pressure_bar - card2.holding.holding_pressure_bar) > 0.1:
        differences["holding_diff"]["Ciśnienie docisku"] = {
            "card1": card1.holding.holding_pressure_bar,
            "card2": card2.holding.holding_pressure_bar,
            "diff": card2.holding.holding_pressure_bar - card1.holding.holding_pressure_bar,
            "unit": "bar",
        }
    
    if abs(card1.holding.holding_time_s - card2.holding.holding_time_s) > 0.1:
        differences["holding_diff"]["Czas docisku"] = {
            "card1": card1.holding.holding_time_s,
            "card2": card2.holding.holding_time_s,
            "diff": card2.holding.holding_time_s - card1.holding.holding_time_s,
            "unit": "s",
        }
    
    # Chłodzenie
    if abs(card1.cooling.cooling_time_s - card2.cooling.cooling_time_s) > 0.1:
        differences["cooling_diff"]["Czas chłodzenia"] = {
            "card1": card1.cooling.cooling_time_s,
            "card2": card2.cooling.cooling_time_s,
            "diff": card2.cooling.cooling_time_s - card1.cooling.cooling_time_s,
            "unit": "s",
        }
    
    # Czas cyklu
    if abs(card1.target_cycle_time_s - card2.target_cycle_time_s) > 0.1:
        differences["other_diff"].append({
            "param": "Czas cyklu",
            "card1": card1.target_cycle_time_s,
            "card2": card2.target_cycle_time_s,
            "diff": card2.target_cycle_time_s - card1.target_cycle_time_s,
            "unit": "s",
        })
    
    # Podsumowanie
    total_diffs = (
        len(differences["temperature_diff"]) +
        len(differences["injection_diff"]) +
        len(differences["holding_diff"]) +
        len(differences["cooling_diff"]) +
        len(differences["other_diff"])
    )
    
    differences["summary"] = {
        "total_differences": total_diffs,
        "significant": total_diffs > 5,
    }
    
    return differences


# =============================================================================
# MAIN (TEST)
# =============================================================================

if __name__ == "__main__":
    # Test tworzenia karty
    builder = SetupCardBuilder()
    
    card = (builder
        .set_part_info("PN-12345", "Obudowa sterownika", "B")
        .set_mold_info("M-001", "Forma obudowy 4gn", 4)
        .set_material(
            material_id="PA66_GF30",
            material_name="Polyamide 66 30% Glass Filled",
            supplier="BASF",
            grade="Ultramid A3WG6",
            color="Black",
            drying_required=True,
            drying_temp_c=80,
            drying_time_h=4,
            max_moisture=0.15,
            melt_temp_range=(280, 310),
            mold_temp_range=(80, 120),
        )
        .set_temperatures(
            barrel_zones=[270, 285, 290, 295],
            nozzle=290,
            mold_fixed=100,
            mold_moving=100,
        )
        .set_injection(
            peak_pressure=1200,
            pack_pressure=800,
            fill_time=1.5,
            shot_volume=85,
            cushion_volume=5,
            transfer_position=15,
            transfer_percent=95,
        )
        .set_holding(pressure=650, time=8.0, gate_seal_time=6.5)
        .set_cooling(cooling_time=18.0, coolant_flow_fixed=12, coolant_flow_moving=10)
        .set_quality_targets(
            part_weight=45.5,
            weight_tolerance=0.5,
            critical_dimensions=[
                {"name": "Długość", "nominal": 120.0, "tolerance": 0.15, "unit": "mm"},
                {"name": "Szerokość", "nominal": 80.0, "tolerance": 0.10, "unit": "mm"},
            ],
            surface_requirements="Class B - brak widocznych wad",
        )
        .set_machine_requirements(
            min_clamping_kn=1500,
            recommended_clamping_kn=2000,
            min_shot_capacity=120,
            min_injection_pressure=1400,
            screw_diameter=45,
        )
        .set_cycle_time(32.0)
        .set_creator("Jan Kowalski")
        .add_note("Rozpocząć z niższą prędkością wtrysku i zwiększać stopniowo")
        .add_warning("SUSZENIE KRYTYCZNE - sprawdzić wilgotność przed produkcją!")
        .build()
    )
    
    # Wydrukuj kartę
    logger.info(export_setup_card_to_text(card))
    
    # Eksport do JSON
    logger.info("\n\n--- JSON Export (fragment) ---")
    json_data = export_setup_card_to_dict(card)
    logger.info(json.dumps(json_data["header"], indent=2))
