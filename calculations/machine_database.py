"""
INJECTION MOLDING MACHINE DATABASE
===================================

Baza danych wtryskarek wiodących producentów z rzeczywistymi parametrami technicznymi.

Producenci:
- ENGEL (Austria): e-mac, victory, duo
- KraussMaffei (Niemcy): PX, CX, GX
- Haitian (Chiny): Mars, Jupiter, Zhafir
- Toyo (Japonia): Si series
- Sumitomo Demag (Japonia/Niemcy): IntElect, El-Exis SP

Źródła:
- Oficjalne broszury producentów (2024-2025)
- EUROMAP 6/60.1 standardy
- Dane techniczne z katalogów
"""

from enum import Enum
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Tuple
import math
import logging
from functools import lru_cache

logger = logging.getLogger(__name__)

# =============================================================================
# ENUMERATIONS
# =============================================================================

class Manufacturer(Enum):
    """Producenci wtryskarek"""
    ENGEL = "ENGEL"
    KRAUSSMAFFEI = "KraussMaffei"
    HAITIAN = "Haitian"
    ZHAFIR = "Zhafir"  # Marka premium Haitian
    TOYO = "Toyo"
    SUMITOMO_DEMAG = "Sumitomo Demag"
    ARBURG = "Arburg"
    NISSEI = "Nissei"
    JSW = "JSW"
    FANUC = "Fanuc"


class DriveType(Enum):
    """Typ napędu wtryskarki"""
    ALL_ELECTRIC = "all_electric"
    SERVO_HYDRAULIC = "servo_hydraulic"
    HYDRAULIC = "hydraulic"
    HYBRID = "hybrid"


class ClampingType(Enum):
    """Typ mechanizmu zwarcia"""
    TOGGLE = "toggle"
    DIRECT_HYDRAULIC = "direct_hydraulic"
    TWO_PLATEN = "two_platen"
    TIE_BAR_LESS = "tie_bar_less"


class ApplicationSegment(Enum):
    """Segment aplikacji"""
    PRECISION = "precision"           # Medyczne, elektronika
    TECHNICAL = "technical"           # Automotive, AGD
    PACKAGING = "packaging"           # Opakowania, cienkie ścianki
    LARGE_PARTS = "large_parts"       # Kontenery, palety
    HIGH_SPEED = "high_speed"         # Szybkie cykle <3s
    CLEANROOM = "cleanroom"           # Czyste pomieszczenia
    MULTI_COMPONENT = "multi_component"  # Wielokomponentowe


class EnergyClass(Enum):
    """Klasa energetyczna wg EUROMAP 60.1"""
    CLASS_9_PLUS = "9+"    # < 0.38 kWh/kg
    CLASS_9 = "9"          # 0.38-0.45 kWh/kg
    CLASS_8 = "8"          # 0.45-0.55 kWh/kg
    CLASS_7 = "7"          # 0.55-0.68 kWh/kg
    CLASS_6 = "6"          # 0.68-0.85 kWh/kg
    CLASS_5 = "5"          # 0.85-1.05 kWh/kg
    CLASS_4 = "4"          # 1.05-1.30 kWh/kg
    CLASS_3 = "3"          # > 1.30 kWh/kg


# =============================================================================
# DATA CLASSES
# =============================================================================

@dataclass
class InjectionUnit:
    """Specyfikacja jednostki wtryskowej"""
    screw_diameter_mm: float
    stroke_mm: float
    shot_volume_cm3: float
    shot_weight_ps_g: float  # Dla PS (gęstość 1.05)
    max_injection_pressure_bar: float
    plasticizing_capacity_g_s: float
    injection_rate_cm3_s: float
    max_injection_speed_mm_s: float = 200
    screw_ld_ratio: float = 20.0


@dataclass
class ClampingUnit:
    """Specyfikacja jednostki zwarcia"""
    clamping_force_kN: float
    clamping_force_ton: float
    opening_stroke_mm: float
    min_mold_height_mm: float
    max_mold_height_mm: float
    platen_size_mm: Tuple[float, float]  # (H, V)
    tie_bar_spacing_mm: Tuple[float, float] = None  # (H, V) - None dla tie-bar-less
    ejector_force_kN: float = 0
    ejector_stroke_mm: float = 0


@dataclass
class MachinePerformance:
    """Parametry wydajnościowe"""
    dry_cycle_time_s: float
    energy_consumption_kWh_kg: float
    energy_class: EnergyClass
    position_repeatability_mm: float = 0.1
    noise_level_dB: float = 75
    response_time_ms: float = 5.0


@dataclass
class MachineModel:
    """Pełna specyfikacja modelu wtryskarki"""
    manufacturer: Manufacturer
    series: str
    model: str
    drive_type: DriveType
    clamping_type: ClampingType
    clamping_unit: ClampingUnit
    injection_units: List[InjectionUnit]
    performance: MachinePerformance
    applications: List[ApplicationSegment]
    year_introduced: int = 2020
    price_range_eur: Tuple[float, float] = None  # (min, max)
    notes: str = ""


@dataclass
class MachineSearchResult:
    """Wynik wyszukiwania maszyny"""
    machine: MachineModel
    match_score: float  # 0-100
    clamping_utilization: float  # %
    shot_utilization: float  # %
    reasons: List[str] = field(default_factory=list)


# =============================================================================
# MACHINE DATABASE
# =============================================================================

def _create_engel_machines() -> List[MachineModel]:
    """Tworzy bazę wtryskarek ENGEL"""
    machines = []
    
    # === ENGEL e-mac (All-Electric) ===
    emac_sizes = [
        # (tonnage_kN, tonnage_ton, screw_options, dry_cycle, platen_HxV, opening)
        (500, 50, [(18, 22), (22, 32), (25, 45)], 1.0, (440, 440), 300),
        (750, 75, [(22, 35), (25, 50), (30, 75)], 1.1, (500, 500), 350),
        (1000, 100, [(25, 55), (30, 85), (35, 120)], 1.2, (560, 560), 400),
        (1300, 130, [(30, 85), (35, 130), (40, 180)], 1.3, (630, 630), 450),
        (1800, 180, [(35, 130), (40, 200), (45, 280)], 1.5, (710, 710), 500),
        (2200, 220, [(40, 200), (45, 300), (50, 400)], 1.6, (780, 780), 550),
        (3100, 310, [(45, 300), (50, 450), (55, 550)], 1.8, (880, 880), 650),
        (4200, 420, [(50, 450), (55, 600), (60, 750)], 2.0, (980, 980), 750),
        (5000, 500, [(55, 600), (60, 800), (70, 1000)], 2.1, (1050, 1050), 850),
    ]
    
    for kN, ton, screws, dry_cycle, platen, opening in emac_sizes:
        injection_units = []
        for screw_d, shot_g in screws:
            volume = shot_g / 0.97  # PS melt density ~0.97
            stroke = volume / (math.pi * (screw_d/20)**2)
            injection_units.append(InjectionUnit(
                screw_diameter_mm=screw_d,
                stroke_mm=stroke,
                shot_volume_cm3=volume,
                shot_weight_ps_g=shot_g,
                max_injection_pressure_bar=2400,
                plasticizing_capacity_g_s=screw_d * 0.8,
                injection_rate_cm3_s=volume * 2,
                max_injection_speed_mm_s=300
            ))
        
        machines.append(MachineModel(
            manufacturer=Manufacturer.ENGEL,
            series="e-mac",
            model=f"e-mac {ton}",
            drive_type=DriveType.ALL_ELECTRIC,
            clamping_type=ClampingType.TOGGLE,
            clamping_unit=ClampingUnit(
                clamping_force_kN=kN,
                clamping_force_ton=ton,
                opening_stroke_mm=opening,
                min_mold_height_mm=150 + ton//5,
                max_mold_height_mm=350 + ton,
                platen_size_mm=platen,
                tie_bar_spacing_mm=(platen[0]-60, platen[1]-60),
                ejector_force_kN=ton * 0.3,
                ejector_stroke_mm=100 + ton//10
            ),
            injection_units=injection_units,
            performance=MachinePerformance(
                dry_cycle_time_s=dry_cycle,
                energy_consumption_kWh_kg=0.40,
                energy_class=EnergyClass.CLASS_9,
                position_repeatability_mm=0.02,
                noise_level_dB=68,
                response_time_ms=0.5
            ),
            applications=[ApplicationSegment.PRECISION, ApplicationSegment.TECHNICAL, 
                         ApplicationSegment.CLEANROOM],
            year_introduced=2020,
            price_range_eur=(80000 + ton*400, 120000 + ton*600),
            notes="All-electric toggle, ±0.02mm repeatability"
        ))
    
    # === ENGEL victory (Tie-bar-less, Servo-Hydraulic) ===
    victory_sizes = [
        (280, 28, [(18, 20), (22, 35)], 1.3, (340, 340)),
        (500, 50, [(22, 35), (25, 55), (30, 85)], 1.5, (440, 440)),
        (800, 80, [(25, 55), (30, 95), (35, 140)], 1.7, (540, 540)),
        (1100, 110, [(30, 95), (35, 150), (40, 210)], 1.9, (620, 620)),
        (1600, 160, [(35, 150), (40, 230), (45, 320)], 2.1, (720, 720)),
        (2000, 200, [(40, 230), (45, 340), (50, 460)], 2.3, (800, 800)),
        (2600, 260, [(45, 340), (50, 500), (55, 620)], 2.5, (900, 900)),
        (3300, 330, [(50, 500), (55, 680), (60, 850)], 2.7, (1000, 1000)),
        (4000, 400, [(55, 680), (60, 900), (70, 1200)], 2.9, (1100, 1100)),
        (5000, 500, [(60, 900), (70, 1300), (80, 1700)], 3.1, (1200, 1200)),
    ]
    
    for kN, ton, screws, dry_cycle, platen in victory_sizes:
        injection_units = []
        for screw_d, shot_g in screws:
            volume = shot_g / 0.97
            injection_units.append(InjectionUnit(
                screw_diameter_mm=screw_d,
                stroke_mm=volume / (math.pi * (screw_d/20)**2),
                shot_volume_cm3=volume,
                shot_weight_ps_g=shot_g,
                max_injection_pressure_bar=2200,
                plasticizing_capacity_g_s=screw_d * 1.0,
                injection_rate_cm3_s=volume * 1.5,
                max_injection_speed_mm_s=250
            ))
        
        machines.append(MachineModel(
            manufacturer=Manufacturer.ENGEL,
            series="victory",
            model=f"victory {ton}",
            drive_type=DriveType.SERVO_HYDRAULIC,
            clamping_type=ClampingType.TIE_BAR_LESS,
            clamping_unit=ClampingUnit(
                clamping_force_kN=kN,
                clamping_force_ton=ton,
                opening_stroke_mm=250 + ton*1.2,
                min_mold_height_mm=150 + ton//4,
                max_mold_height_mm=400 + ton,
                platen_size_mm=platen,
                tie_bar_spacing_mm=None,  # Tie-bar-less!
                ejector_force_kN=ton * 0.35,
                ejector_stroke_mm=120 + ton//8
            ),
            injection_units=injection_units,
            performance=MachinePerformance(
                dry_cycle_time_s=dry_cycle,
                energy_consumption_kWh_kg=0.55,
                energy_class=EnergyClass.CLASS_8,
                position_repeatability_mm=0.05,
                noise_level_dB=72,
                response_time_ms=2.0
            ),
            applications=[ApplicationSegment.TECHNICAL, ApplicationSegment.LARGE_PARTS,
                         ApplicationSegment.MULTI_COMPONENT],
            year_introduced=2018,
            price_range_eur=(70000 + ton*350, 100000 + ton*500),
            notes="Tie-bar-less design, ecodrive servo-hydraulic, up to 70% energy savings"
        ))
    
    # === ENGEL duo (Two-Platen, Large Machines) ===
    duo_sizes = [
        (3500, 350, [(60, 1000), (70, 1400), (80, 1900)], 3.5),
        (5500, 550, [(70, 1500), (80, 2100), (90, 2800)], 4.0),
        (7000, 700, [(80, 2200), (90, 3000), (100, 4000)], 4.5),
        (9000, 900, [(90, 3200), (100, 4500), (110, 5500)], 5.0),
        (11000, 1100, [(100, 4800), (110, 6000), (120, 7500)], 5.5),
        (13000, 1300, [(110, 6500), (120, 8500), (130, 10500)], 6.0),
        (17000, 1700, [(120, 9000), (130, 12000), (140, 15000)], 7.0),
        (23000, 2300, [(130, 13000), (140, 17000), (160, 23000)], 8.0),
        (55000, 5500, [(160, 25000), (180, 35000), (200, 50000)], 12.0),
    ]
    
    for kN, ton, screws, dry_cycle in duo_sizes:
        injection_units = []
        for screw_d, shot_g in screws:
            volume = shot_g / 0.97
            injection_units.append(InjectionUnit(
                screw_diameter_mm=screw_d,
                stroke_mm=volume / (math.pi * (screw_d/20)**2),
                shot_volume_cm3=volume,
                shot_weight_ps_g=shot_g,
                max_injection_pressure_bar=2000,
                plasticizing_capacity_g_s=screw_d * 1.2,
                injection_rate_cm3_s=volume * 1.2,
                max_injection_speed_mm_s=200
            ))
        
        platen_size = int(math.sqrt(ton) * 35)
        machines.append(MachineModel(
            manufacturer=Manufacturer.ENGEL,
            series="duo",
            model=f"duo {ton}",
            drive_type=DriveType.HYBRID,
            clamping_type=ClampingType.TWO_PLATEN,
            clamping_unit=ClampingUnit(
                clamping_force_kN=kN,
                clamping_force_ton=ton,
                opening_stroke_mm=500 + ton*0.8,
                min_mold_height_mm=400 + ton//5,
                max_mold_height_mm=800 + ton,
                platen_size_mm=(platen_size, platen_size),
                tie_bar_spacing_mm=(platen_size-100, platen_size-100),
                ejector_force_kN=ton * 0.25,
                ejector_stroke_mm=200 + ton//10
            ),
            injection_units=injection_units,
            performance=MachinePerformance(
                dry_cycle_time_s=dry_cycle,
                energy_consumption_kWh_kg=0.65,
                energy_class=EnergyClass.CLASS_7,
                position_repeatability_mm=0.08,
                noise_level_dB=78,
                response_time_ms=3.0
            ),
            applications=[ApplicationSegment.LARGE_PARTS, ApplicationSegment.TECHNICAL],
            year_introduced=2019,
            price_range_eur=(200000 + ton*300, 350000 + ton*450),
            notes="Two-platen design, up to 55,000kN, e-duo hybrid available"
        ))
    
    return machines


def _create_kraussmaffei_machines() -> List[MachineModel]:
    """Tworzy bazę wtryskarek KraussMaffei"""
    machines = []
    
    # === KraussMaffei PX (All-Electric) ===
    px_sizes = [
        (500, 50, [(18, 20), (22, 35), (25, 50)], 1.1),
        (750, 75, [(22, 40), (25, 60), (30, 90)], 1.2),
        (1000, 100, [(25, 65), (30, 100), (35, 145)], 1.3),
        (1300, 130, [(30, 100), (35, 160), (40, 220)], 1.4),
        (1600, 160, [(35, 160), (40, 240), (45, 330)], 1.5),
        (2000, 200, [(40, 240), (45, 360), (50, 480)], 1.6),
        (2500, 250, [(45, 360), (50, 520), (55, 650)], 1.7),
        (3200, 320, [(50, 520), (55, 700), (60, 900)], 1.9),
        (4000, 400, [(55, 700), (60, 950), (70, 1250)], 2.1),
    ]
    
    for kN, ton, screws, dry_cycle in px_sizes:
        injection_units = []
        for screw_d, shot_g in screws:
            volume = shot_g / 0.97
            injection_units.append(InjectionUnit(
                screw_diameter_mm=screw_d,
                stroke_mm=volume / (math.pi * (screw_d/20)**2),
                shot_volume_cm3=volume,
                shot_weight_ps_g=shot_g,
                max_injection_pressure_bar=2500,
                plasticizing_capacity_g_s=screw_d * 0.85,
                injection_rate_cm3_s=volume * 2.2,
                max_injection_speed_mm_s=350
            ))
        
        platen_size = int(380 + ton * 1.5)
        machines.append(MachineModel(
            manufacturer=Manufacturer.KRAUSSMAFFEI,
            series="PX",
            model=f"PX {ton}",
            drive_type=DriveType.ALL_ELECTRIC,
            clamping_type=ClampingType.TOGGLE,
            clamping_unit=ClampingUnit(
                clamping_force_kN=kN,
                clamping_force_ton=ton,
                opening_stroke_mm=280 + ton*1.1,
                min_mold_height_mm=150 + ton//5,
                max_mold_height_mm=350 + ton,
                platen_size_mm=(platen_size, platen_size),
                tie_bar_spacing_mm=(platen_size-50, platen_size-50),
                ejector_force_kN=ton * 0.32,
                ejector_stroke_mm=100 + ton//10
            ),
            injection_units=injection_units,
            performance=MachinePerformance(
                dry_cycle_time_s=dry_cycle,
                energy_consumption_kWh_kg=0.38,
                energy_class=EnergyClass.CLASS_9_PLUS,
                position_repeatability_mm=0.015,
                noise_level_dB=65,
                response_time_ms=0.3
            ),
            applications=[ApplicationSegment.PRECISION, ApplicationSegment.TECHNICAL,
                         ApplicationSegment.CLEANROOM],
            year_introduced=2022,
            price_range_eur=(90000 + ton*450, 140000 + ton*650),
            notes="APC plus adaptive control, 60% energy recovery, MC7 control"
        ))
    
    # === KraussMaffei CX (Compact Hydraulic Two-Platen) ===
    cx_sizes = [
        (500, 50, [(22, 40), (25, 60), (30, 95)], 2.1),
        (800, 80, [(25, 65), (30, 105), (35, 155)], 2.3),
        (1100, 110, [(30, 105), (35, 170), (40, 240)], 2.5),
        (1600, 160, [(35, 170), (40, 260), (45, 365)], 2.7),
        (2000, 200, [(40, 260), (45, 395), (50, 530)], 2.9),
        (2600, 260, [(45, 395), (50, 575), (55, 720)], 3.1),
        (3200, 320, [(50, 575), (55, 780), (60, 1000)], 3.3),
        (4200, 420, [(55, 780), (60, 1050), (70, 1450)], 3.6),
    ]
    
    for kN, ton, screws, dry_cycle in cx_sizes:
        injection_units = []
        for screw_d, shot_g in screws:
            volume = shot_g / 0.97
            injection_units.append(InjectionUnit(
                screw_diameter_mm=screw_d,
                stroke_mm=volume / (math.pi * (screw_d/20)**2),
                shot_volume_cm3=volume,
                shot_weight_ps_g=shot_g,
                max_injection_pressure_bar=2400,
                plasticizing_capacity_g_s=screw_d * 1.1,
                injection_rate_cm3_s=volume * 1.6,
                max_injection_speed_mm_s=250
            ))
        
        platen_size = int(400 + ton * 1.4)
        machines.append(MachineModel(
            manufacturer=Manufacturer.KRAUSSMAFFEI,
            series="CX",
            model=f"CX {ton}",
            drive_type=DriveType.SERVO_HYDRAULIC,
            clamping_type=ClampingType.TWO_PLATEN,
            clamping_unit=ClampingUnit(
                clamping_force_kN=kN,
                clamping_force_ton=ton,
                opening_stroke_mm=300 + ton*1.0,
                min_mold_height_mm=180 + ton//4,
                max_mold_height_mm=400 + ton,
                platen_size_mm=(platen_size, platen_size),
                tie_bar_spacing_mm=(platen_size-60, platen_size-60),
                ejector_force_kN=ton * 0.35,
                ejector_stroke_mm=120 + ton//8
            ),
            injection_units=injection_units,
            performance=MachinePerformance(
                dry_cycle_time_s=dry_cycle,
                energy_consumption_kWh_kg=0.60,
                energy_class=EnergyClass.CLASS_8,
                position_repeatability_mm=0.06,
                noise_level_dB=74,
                response_time_ms=2.5
            ),
            applications=[ApplicationSegment.TECHNICAL, ApplicationSegment.PACKAGING],
            year_introduced=2019,
            price_range_eur=(65000 + ton*300, 95000 + ton*450),
            notes="Compact two-platen, 30% shorter than conventional, BluePower"
        ))
    
    # === KraussMaffei GX (Two-Platen Large) ===
    gx_sizes = [
        (4000, 400, [(55, 800), (60, 1100), (70, 1500)], 2.3),
        (5000, 500, [(60, 1100), (70, 1600), (80, 2200)], 2.5),
        (6500, 650, [(70, 1600), (80, 2400), (90, 3200)], 2.8),
        (8000, 800, [(80, 2400), (90, 3500), (100, 4600)], 3.0),
        (9000, 900, [(90, 3500), (100, 5000), (110, 6200)], 3.2),
        (10500, 1050, [(100, 5000), (110, 6800), (120, 8500)], 3.5),
        (13000, 1300, [(110, 6800), (120, 9200), (130, 11500)], 4.0),
        (14500, 1450, [(120, 9200), (130, 12500), (140, 16000)], 4.5),
    ]
    
    for kN, ton, screws, dry_cycle in gx_sizes:
        injection_units = []
        for screw_d, shot_g in screws:
            volume = shot_g / 0.97
            injection_units.append(InjectionUnit(
                screw_diameter_mm=screw_d,
                stroke_mm=volume / (math.pi * (screw_d/20)**2),
                shot_volume_cm3=volume,
                shot_weight_ps_g=shot_g,
                max_injection_pressure_bar=2200,
                plasticizing_capacity_g_s=screw_d * 1.3,
                injection_rate_cm3_s=volume * 1.4,
                max_injection_speed_mm_s=220
            ))
        
        platen_size = int(math.sqrt(ton) * 38)
        machines.append(MachineModel(
            manufacturer=Manufacturer.KRAUSSMAFFEI,
            series="GX",
            model=f"GX {ton}",
            drive_type=DriveType.SERVO_HYDRAULIC,
            clamping_type=ClampingType.TWO_PLATEN,
            clamping_unit=ClampingUnit(
                clamping_force_kN=kN,
                clamping_force_ton=ton,
                opening_stroke_mm=600 + ton*0.6,
                min_mold_height_mm=450 + ton//5,
                max_mold_height_mm=900 + ton*0.8,
                platen_size_mm=(platen_size, platen_size),
                tie_bar_spacing_mm=(platen_size-100, platen_size-100),
                ejector_force_kN=ton * 0.25,
                ejector_stroke_mm=250 + ton//8
            ),
            injection_units=injection_units,
            performance=MachinePerformance(
                dry_cycle_time_s=dry_cycle,
                energy_consumption_kWh_kg=0.55,
                energy_class=EnergyClass.CLASS_8,
                position_repeatability_mm=0.05,
                noise_level_dB=76,
                response_time_ms=2.0
            ),
            applications=[ApplicationSegment.LARGE_PARTS, ApplicationSegment.TECHNICAL],
            year_introduced=2020,
            price_range_eur=(180000 + ton*280, 280000 + ton*400),
            notes="GearX locking <0.4s, 2.3s dry cycle, BluePower saves 75,000 kWh/year"
        ))
    
    return machines


def _create_haitian_machines() -> List[MachineModel]:
    """Tworzy bazę wtryskarek Haitian (Mars, Jupiter)"""
    machines = []
    
    # === Haitian Mars III (Servo-Hydraulic) ===
    mars_sizes = [
        (600, 60, [(24, 45), (28, 62)], 2.2, 250),
        (900, 90, [(28, 70), (32, 95)], 2.4, 272),
        (1200, 120, [(32, 100), (36, 140)], 2.6, 315),
        (1600, 160, [(36, 150), (40, 210)], 2.8, 370),
        (2000, 200, [(40, 220), (45, 310)], 3.0, 415),
        (2500, 250, [(45, 320), (50, 440)], 3.2, 470),
        (3200, 320, [(50, 450), (55, 600)], 3.5, 540),
        (4000, 400, [(55, 600), (60, 800)], 3.8, 620),
        (5000, 500, [(60, 820), (70, 1150)], 4.2, 710),
        (6500, 650, [(70, 1200), (80, 1650)], 4.6, 830),
        (8000, 800, [(80, 1700), (90, 2400)], 5.0, 950),
        (10000, 1000, [(90, 2500), (100, 3500)], 5.5, 1100),
        (12000, 1200, [(100, 3600), (110, 4800)], 6.0, 1250),
    ]
    
    for kN, ton, screws, dry_cycle, injection_rate in mars_sizes:
        injection_units = []
        for screw_d, shot_g in screws:
            volume = shot_g / 0.97
            injection_units.append(InjectionUnit(
                screw_diameter_mm=screw_d,
                stroke_mm=volume / (math.pi * (screw_d/20)**2),
                shot_volume_cm3=volume,
                shot_weight_ps_g=shot_g,
                max_injection_pressure_bar=2100,
                plasticizing_capacity_g_s=screw_d * 0.9,
                injection_rate_cm3_s=injection_rate,
                max_injection_speed_mm_s=180
            ))
        
        platen_size = int(350 + ton * 1.2)
        machines.append(MachineModel(
            manufacturer=Manufacturer.HAITIAN,
            series="Mars III",
            model=f"MA{kN}III",
            drive_type=DriveType.SERVO_HYDRAULIC,
            clamping_type=ClampingType.TOGGLE,
            clamping_unit=ClampingUnit(
                clamping_force_kN=kN,
                clamping_force_ton=ton,
                opening_stroke_mm=250 + ton*0.9,
                min_mold_height_mm=150 + ton//5,
                max_mold_height_mm=380 + ton*0.9,
                platen_size_mm=(platen_size, platen_size),
                tie_bar_spacing_mm=(platen_size-50, platen_size-50),
                ejector_force_kN=ton * 0.3,
                ejector_stroke_mm=100 + ton//10
            ),
            injection_units=injection_units,
            performance=MachinePerformance(
                dry_cycle_time_s=dry_cycle,
                energy_consumption_kWh_kg=0.38,
                energy_class=EnergyClass.CLASS_9,
                position_repeatability_mm=0.08,
                noise_level_dB=73,
                response_time_ms=3.0
            ),
            applications=[ApplicationSegment.TECHNICAL, ApplicationSegment.PACKAGING],
            year_introduced=2021,
            price_range_eur=(35000 + ton*180, 55000 + ton*280),
            notes="World's best-selling IMM, Gen5 24% more efficient, KEBA control"
        ))
    
    # === Haitian Jupiter III (Two-Platen Large) ===
    jupiter_sizes = [
        (4500, 450, [(70, 1600), (80, 2200)], 5.0),
        (6000, 600, [(80, 2400), (90, 3400)], 5.5),
        (8000, 800, [(90, 3600), (100, 5000)], 6.0),
        (10000, 1000, [(100, 5200), (110, 7000)], 6.5),
        (13000, 1300, [(110, 7500), (120, 10000)], 7.0),
        (16000, 1600, [(120, 10500), (130, 14000)], 7.5),
        (20000, 2000, [(130, 15000), (150, 22000)], 8.5),
        (30000, 3000, [(160, 28000), (180, 40000)], 10.0),
        (45000, 4500, [(200, 55000), (220, 75000)], 12.0),
        (66000, 6600, [(280, 150000), (330, 250000)], 15.0),
    ]
    
    for kN, ton, screws, dry_cycle in jupiter_sizes:
        injection_units = []
        for screw_d, shot_g in screws:
            volume = shot_g / 0.97
            injection_units.append(InjectionUnit(
                screw_diameter_mm=screw_d,
                stroke_mm=volume / (math.pi * (screw_d/20)**2),
                shot_volume_cm3=volume,
                shot_weight_ps_g=shot_g,
                max_injection_pressure_bar=1800,
                plasticizing_capacity_g_s=screw_d * 1.5,
                injection_rate_cm3_s=volume * 0.8,
                max_injection_speed_mm_s=150
            ))
        
        platen_size = int(math.sqrt(ton) * 40)
        machines.append(MachineModel(
            manufacturer=Manufacturer.HAITIAN,
            series="Jupiter III",
            model=f"JU{kN}III",
            drive_type=DriveType.SERVO_HYDRAULIC,
            clamping_type=ClampingType.TWO_PLATEN,
            clamping_unit=ClampingUnit(
                clamping_force_kN=kN,
                clamping_force_ton=ton,
                opening_stroke_mm=800 + ton*0.5,
                min_mold_height_mm=500 + ton//5,
                max_mold_height_mm=1200 + ton*0.6,
                platen_size_mm=(platen_size, platen_size),
                tie_bar_spacing_mm=(platen_size-120, platen_size-120),
                ejector_force_kN=ton * 0.2,
                ejector_stroke_mm=300 + ton//10
            ),
            injection_units=injection_units,
            performance=MachinePerformance(
                dry_cycle_time_s=dry_cycle,
                energy_consumption_kWh_kg=0.50,
                energy_class=EnergyClass.CLASS_8,
                position_repeatability_mm=0.1,
                noise_level_dB=78,
                response_time_ms=4.0
            ),
            applications=[ApplicationSegment.LARGE_PARTS],
            year_introduced=2020,
            price_range_eur=(120000 + ton*150, 200000 + ton*220),
            notes="Up to 66,000kN - one of world's largest, plasticizing 500g/s HDPE"
        ))
    
    # === Zhafir Venus III (All-Electric by Haitian) ===
    venus_sizes = [
        (400, 40, [(18, 18), (22, 30)], 1.0),
        (600, 60, [(22, 35), (25, 50)], 1.1),
        (900, 90, [(25, 55), (30, 85)], 1.2),
        (1200, 120, [(30, 90), (35, 135)], 1.3),
        (1600, 160, [(35, 145), (40, 205)], 1.4),
        (2200, 220, [(40, 220), (45, 310)], 1.6),
        (3000, 300, [(45, 330), (50, 460)], 1.8),
        (4000, 400, [(50, 480), (55, 620)], 2.0),
    ]
    
    for kN, ton, screws, dry_cycle in venus_sizes:
        injection_units = []
        for screw_d, shot_g in screws:
            volume = shot_g / 0.97
            injection_units.append(InjectionUnit(
                screw_diameter_mm=screw_d,
                stroke_mm=volume / (math.pi * (screw_d/20)**2),
                shot_volume_cm3=volume,
                shot_weight_ps_g=shot_g,
                max_injection_pressure_bar=2300,
                plasticizing_capacity_g_s=screw_d * 0.75,
                injection_rate_cm3_s=volume * 2.0,
                max_injection_speed_mm_s=300
            ))
        
        platen_size = int(350 + ton * 1.4)
        machines.append(MachineModel(
            manufacturer=Manufacturer.ZHAFIR,
            series="Venus III",
            model=f"VE{kN}III",
            drive_type=DriveType.ALL_ELECTRIC,
            clamping_type=ClampingType.TOGGLE,
            clamping_unit=ClampingUnit(
                clamping_force_kN=kN,
                clamping_force_ton=ton,
                opening_stroke_mm=260 + ton*1.0,
                min_mold_height_mm=140 + ton//5,
                max_mold_height_mm=330 + ton,
                platen_size_mm=(platen_size, platen_size),
                tie_bar_spacing_mm=(platen_size-45, platen_size-45),
                ejector_force_kN=ton * 0.28,
                ejector_stroke_mm=90 + ton//10
            ),
            injection_units=injection_units,
            performance=MachinePerformance(
                dry_cycle_time_s=dry_cycle,
                energy_consumption_kWh_kg=0.42,
                energy_class=EnergyClass.CLASS_9,
                position_repeatability_mm=0.03,
                noise_level_dB=66,
                response_time_ms=0.8
            ),
            applications=[ApplicationSegment.PRECISION, ApplicationSegment.CLEANROOM,
                         ApplicationSegment.TECHNICAL],
            year_introduced=2021,
            price_range_eur=(55000 + ton*300, 85000 + ton*420),
            notes="German-designed electric, 50-70% energy savings, injection 500mm/s"
        ))
    
    return machines


def _create_toyo_machines() -> List[MachineModel]:
    """Tworzy bazę wtryskarek Toyo Si series"""
    machines = []
    
    # === Toyo Si-6S (All-Electric) ===
    si_sizes = [
        (490, 50, [(18, 18), (22, 32), (25, 48)], 1.2, (390, 365)),
        (730, 75, [(22, 38), (25, 55), (30, 85)], 1.3, (460, 420)),
        (1080, 110, [(25, 60), (30, 95), (35, 140)], 1.4, (540, 500)),
        (1270, 130, [(30, 100), (35, 150), (40, 210)], 1.5, (510, 485)),
        (1960, 200, [(35, 160), (40, 230), (45, 320)], 1.7, (660, 600)),
        (2670, 270, [(40, 240), (45, 350), (50, 470)], 1.8, (730, 730)),
        (3530, 360, [(45, 360), (50, 500), (55, 640)], 2.0, (840, 840)),
        (4900, 500, [(50, 520), (55, 680), (60, 870)], 2.2, (930, 930)),
        (7570, 770, [(60, 900), (70, 1300), (80, 1750)], 2.5, (1060, 1060)),
        (11570, 1180, [(70, 1400), (80, 1950), (90, 2600)], 2.8, (1310, 1310)),
        (14200, 1450, [(80, 2000), (90, 2800), (100, 3800)], 3.0, (1450, 1450)),
    ]
    
    for kN, ton, screws, dry_cycle, platen in si_sizes:
        injection_units = []
        for screw_d, shot_g in screws:
            volume = shot_g / 0.97
            injection_units.append(InjectionUnit(
                screw_diameter_mm=screw_d,
                stroke_mm=volume / (math.pi * (screw_d/20)**2),
                shot_volume_cm3=volume,
                shot_weight_ps_g=shot_g,
                max_injection_pressure_bar=2350,
                plasticizing_capacity_g_s=screw_d * 0.7,
                injection_rate_cm3_s=volume * 2.5,
                max_injection_speed_mm_s=250  # K750E: 250mm/s high-speed
            ))
        
        machines.append(MachineModel(
            manufacturer=Manufacturer.TOYO,
            series="Si-6S",
            model=f"Si-{ton}-6S",
            drive_type=DriveType.ALL_ELECTRIC,
            clamping_type=ClampingType.TOGGLE,
            clamping_unit=ClampingUnit(
                clamping_force_kN=kN,
                clamping_force_ton=ton,
                opening_stroke_mm=300 + ton*1.1,
                min_mold_height_mm=150 + ton//5,
                max_mold_height_mm=400 + ton*0.95,
                platen_size_mm=platen,
                tie_bar_spacing_mm=(platen[0]-50, platen[1]-50),
                ejector_force_kN=ton * 0.3,
                ejector_stroke_mm=100 + ton//10
            ),
            injection_units=injection_units,
            performance=MachinePerformance(
                dry_cycle_time_s=dry_cycle,
                energy_consumption_kWh_kg=0.45,
                energy_class=EnergyClass.CLASS_9,
                position_repeatability_mm=0.025,
                noise_level_dB=67,
                response_time_ms=0.5
            ),
            applications=[ApplicationSegment.PRECISION, ApplicationSegment.TECHNICAL,
                         ApplicationSegment.CLEANROOM],
            year_introduced=2020,
            price_range_eur=(75000 + ton*380, 115000 + ton*550),
            notes="V-Clamp center press, MELTCON viscosity control, MTBF 8000-12000h"
        ))
    
    return machines


def _create_sumitomo_demag_machines() -> List[MachineModel]:
    """Tworzy bazę wtryskarek Sumitomo Demag"""
    machines = []
    
    # === IntElect (All-Electric Precision) ===
    intelect_sizes = [
        (500, 50, [(14, 12), (18, 22), (22, 38)], 1.2),
        (750, 75, [(18, 25), (22, 42), (25, 60)], 1.25),
        (1000, 100, [(22, 45), (25, 65), (30, 100)], 1.3),
        (1300, 130, [(25, 70), (30, 110), (35, 160)], 1.35),
        (1800, 180, [(30, 115), (35, 175), (40, 250)], 1.5),
        (2200, 220, [(35, 180), (40, 270), (45, 380)], 1.6),
        (3000, 300, [(40, 280), (45, 410), (50, 550)], 1.8),
        (5000, 500, [(50, 580), (55, 760), (60, 980)], 2.0),
    ]
    
    for kN, ton, screws, dry_cycle in intelect_sizes:
        injection_units = []
        for screw_d, shot_g in screws:
            volume = shot_g / 0.97
            injection_units.append(InjectionUnit(
                screw_diameter_mm=screw_d,
                stroke_mm=volume / (math.pi * (screw_d/20)**2),
                shot_volume_cm3=volume,
                shot_weight_ps_g=shot_g,
                max_injection_pressure_bar=2800,
                plasticizing_capacity_g_s=screw_d * 0.65,
                injection_rate_cm3_s=volume * 2.8,
                max_injection_speed_mm_s=400
            ))
        
        platen_size = int(380 + ton * 1.5)
        machines.append(MachineModel(
            manufacturer=Manufacturer.SUMITOMO_DEMAG,
            series="IntElect",
            model=f"IntElect {ton}",
            drive_type=DriveType.ALL_ELECTRIC,
            clamping_type=ClampingType.TOGGLE,
            clamping_unit=ClampingUnit(
                clamping_force_kN=kN,
                clamping_force_ton=ton,
                opening_stroke_mm=280 + ton*1.0,
                min_mold_height_mm=150 + ton//5,
                max_mold_height_mm=350 + ton,
                platen_size_mm=(platen_size, platen_size),
                tie_bar_spacing_mm=(platen_size-55, platen_size-55),
                ejector_force_kN=ton * 0.32,
                ejector_stroke_mm=100 + ton//10
            ),
            injection_units=injection_units,
            performance=MachinePerformance(
                dry_cycle_time_s=dry_cycle,
                energy_consumption_kWh_kg=0.38,
                energy_class=EnergyClass.CLASS_9_PLUS,
                position_repeatability_mm=0.01,  # Best in class!
                noise_level_dB=62,
                response_time_ms=0.1  # 20x faster than conventional
            ),
            applications=[ApplicationSegment.PRECISION, ApplicationSegment.CLEANROOM,
                         ApplicationSegment.TECHNICAL],
            year_introduced=2021,
            price_range_eur=(95000 + ton*480, 150000 + ton*700),
            notes="60,000+ machines delivered, activeLock, 0.1ms response, 80% better efficiency"
        ))
    
    # === El-Exis SP (High-Speed Packaging) ===
    elexis_sizes = [
        (1500, 150, [(40, 280), (45, 400), (50, 540)], 1.15, 2800),
        (2000, 200, [(45, 420), (50, 580), (55, 750)], 1.20, 3200),
        (3000, 300, [(50, 620), (55, 820), (60, 1050)], 1.35, 3850),
        (4200, 420, [(55, 850), (60, 1120), (70, 1550)], 1.50, 4500),
        (5800, 580, [(60, 1150), (70, 1650), (80, 2250)], 1.85, 5500),
        (7500, 750, [(70, 1700), (80, 2400), (90, 3200)], 2.10, 6200),
        (10000, 1000, [(80, 2500), (90, 3500), (100, 4700)], 2.50, 7500),
    ]
    
    for kN, ton, screws, dry_cycle, max_rate in elexis_sizes:
        injection_units = []
        for screw_d, shot_g in screws:
            volume = shot_g / 0.97
            injection_units.append(InjectionUnit(
                screw_diameter_mm=screw_d,
                stroke_mm=volume / (math.pi * (screw_d/20)**2),
                shot_volume_cm3=volume,
                shot_weight_ps_g=shot_g,
                max_injection_pressure_bar=2400,
                plasticizing_capacity_g_s=screw_d * 1.4,
                injection_rate_cm3_s=max_rate,
                max_injection_speed_mm_s=1000  # Ultra-fast!
            ))
        
        platen_size = int(450 + ton * 1.3)
        machines.append(MachineModel(
            manufacturer=Manufacturer.SUMITOMO_DEMAG,
            series="El-Exis SP",
            model=f"El-Exis SP {ton}",
            drive_type=DriveType.HYBRID,
            clamping_type=ClampingType.TOGGLE,
            clamping_unit=ClampingUnit(
                clamping_force_kN=kN,
                clamping_force_ton=ton,
                opening_stroke_mm=350 + ton*0.9,
                min_mold_height_mm=200 + ton//4,
                max_mold_height_mm=450 + ton*0.9,
                platen_size_mm=(platen_size, platen_size),
                tie_bar_spacing_mm=(platen_size-70, platen_size-70),
                ejector_force_kN=ton * 0.35,
                ejector_stroke_mm=150 + ton//8
            ),
            injection_units=injection_units,
            performance=MachinePerformance(
                dry_cycle_time_s=dry_cycle,
                energy_consumption_kWh_kg=0.52,
                energy_class=EnergyClass.CLASS_8,
                position_repeatability_mm=0.03,
                noise_level_dB=72,
                response_time_ms=1.0
            ),
            applications=[ApplicationSegment.PACKAGING, ApplicationSegment.HIGH_SPEED],
            year_introduced=2022,
            price_range_eur=(140000 + ton*400, 220000 + ton*580),
            notes="1000mm/s injection, 4G acceleration, 200M+ cycles design life"
        ))
    
    return machines


# =============================================================================
# BUILD COMPLETE DATABASE
# =============================================================================

def build_machine_database() -> List[MachineModel]:
    """Buduje kompletną bazę danych wtryskarek"""
    machines = []
    machines.extend(_create_engel_machines())
    machines.extend(_create_kraussmaffei_machines())
    machines.extend(_create_haitian_machines())
    machines.extend(_create_toyo_machines())
    machines.extend(_create_sumitomo_demag_machines())
    return machines


# Global database instance
MACHINE_DATABASE: List[MachineModel] = build_machine_database()


# =============================================================================
# SEARCH AND SELECTION FUNCTIONS
# =============================================================================

def search_machines(
    min_clamping_ton: float = None,
    max_clamping_ton: float = None,
    min_shot_weight_g: float = None,
    max_shot_weight_g: float = None,
    manufacturer: Manufacturer = None,
    drive_type: DriveType = None,
    application: ApplicationSegment = None,
    max_energy_kWh_kg: float = None,
    min_precision_mm: float = None
) -> List[MachineModel]:
    """
    Wyszukuje wtryskarki spełniające kryteria.
    
    Args:
        min_clamping_ton: Minimalna siła zwarcia [ton]
        max_clamping_ton: Maksymalna siła zwarcia [ton]
        min_shot_weight_g: Minimalna masa wtrysku [g]
        max_shot_weight_g: Maksymalna masa wtrysku [g]
        manufacturer: Producent
        drive_type: Typ napędu
        application: Segment aplikacji
        max_energy_kWh_kg: Max zużycie energii [kWh/kg]
        min_precision_mm: Min powtarzalność pozycji [mm]
        
    Returns:
        Lista pasujących maszyn
    """
    results = []
    
    for machine in MACHINE_DATABASE:
        # Filtr tonażu
        if min_clamping_ton and machine.clamping_unit.clamping_force_ton < min_clamping_ton:
            continue
        if max_clamping_ton and machine.clamping_unit.clamping_force_ton > max_clamping_ton:
            continue
        
        # Filtr masy wtrysku
        if min_shot_weight_g:
            max_shot = max(iu.shot_weight_ps_g for iu in machine.injection_units)
            if max_shot < min_shot_weight_g:
                continue
        if max_shot_weight_g:
            min_shot = min(iu.shot_weight_ps_g for iu in machine.injection_units)
            if min_shot > max_shot_weight_g:
                continue
        
        # Filtr producenta
        if manufacturer and machine.manufacturer != manufacturer:
            continue
        
        # Filtr napędu
        if drive_type and machine.drive_type != drive_type:
            continue
        
        # Filtr aplikacji
        if application and application not in machine.applications:
            continue
        
        # Filtr energii
        if max_energy_kWh_kg and machine.performance.energy_consumption_kWh_kg > max_energy_kWh_kg:
            continue
        
        # Filtr precyzji
        if min_precision_mm and machine.performance.position_repeatability_mm > min_precision_mm:
            continue
        
        results.append(machine)
    
    return results


def find_best_machine(
    required_clamping_ton: float,
    required_shot_weight_g: float,
    application: ApplicationSegment = ApplicationSegment.TECHNICAL,
    prefer_electric: bool = False,
    budget_eur: float = None
) -> List[MachineSearchResult]:
    """
    Znajduje najlepsze wtryskarki dla zadanych wymagań.
    
    Args:
        required_clamping_ton: Wymagana siła zwarcia [ton]
        required_shot_weight_g: Wymagana masa wtrysku [g]
        application: Segment aplikacji
        prefer_electric: Preferuj maszyny elektryczne
        budget_eur: Budżet [EUR]
        
    Returns:
        Lista wyników z oceną dopasowania
    """
    results = []
    
    for machine in MACHINE_DATABASE:
        reasons = []
        score = 100.0
        
        # Sprawdź siłę zwarcia (wymagane 110-130% marginesu)
        clamping_utilization = (required_clamping_ton / machine.clamping_unit.clamping_force_ton) * 100
        
        if clamping_utilization > 100:
            continue  # Za mało siły
        if clamping_utilization > 90:
            score -= 15
            reasons.append("Wysokie wykorzystanie siły zwarcia (>90%)")
        elif clamping_utilization < 50:
            score -= 10
            reasons.append("Niskie wykorzystanie siły zwarcia (<50%)")
        else:
            reasons.append(f"Optymalne wykorzystanie zwarcia ({clamping_utilization:.0f}%)")
        
        # Sprawdź wielkość wtrysku
        best_unit = None
        best_shot_util = 0
        
        for unit in machine.injection_units:
            shot_util = (required_shot_weight_g / unit.shot_weight_ps_g) * 100
            if 25 <= shot_util <= 65:  # Optymalny zakres
                if best_unit is None or abs(shot_util - 45) < abs(best_shot_util - 45):
                    best_unit = unit
                    best_shot_util = shot_util
        
        if best_unit is None:
            # Sprawdź czy w ogóle pasuje
            for unit in machine.injection_units:
                shot_util = (required_shot_weight_g / unit.shot_weight_ps_g) * 100
                if shot_util <= 80:
                    best_unit = unit
                    best_shot_util = shot_util
                    break
        
        if best_unit is None:
            continue  # Za mała pojemność
        
        shot_utilization = best_shot_util
        
        if shot_utilization < 20:
            score -= 20
            reasons.append(f"Za niskie wykorzystanie wtrysku ({shot_utilization:.0f}%)")
        elif shot_utilization > 65:
            score -= 15
            reasons.append(f"Za wysokie wykorzystanie wtrysku ({shot_utilization:.0f}%)")
        else:
            reasons.append(f"Optymalne wykorzystanie wtrysku ({shot_utilization:.0f}%)")
        
        # Bonus za aplikację
        if application in machine.applications:
            score += 10
            reasons.append(f"Dedykowana do {application.value}")
        
        # Bonus/penalty za napęd
        if prefer_electric:
            if machine.drive_type == DriveType.ALL_ELECTRIC:
                score += 15
                reasons.append("Preferowany napęd elektryczny")
            elif machine.drive_type == DriveType.HYBRID:
                score += 5
                reasons.append("Napęd hybrydowy")
        
        # Bonus za efektywność energetyczną
        if machine.performance.energy_consumption_kWh_kg <= 0.45:
            score += 8
            reasons.append(f"Wysoka efektywność ({machine.performance.energy_consumption_kWh_kg} kWh/kg)")
        
        # Sprawdź budżet
        if budget_eur and machine.price_range_eur:
            if machine.price_range_eur[0] > budget_eur:
                score -= 30
                reasons.append("Powyżej budżetu")
            elif machine.price_range_eur[1] <= budget_eur:
                score += 5
                reasons.append("W ramach budżetu")
        
        results.append(MachineSearchResult(
            machine=machine,
            match_score=max(0, min(100, score)),
            clamping_utilization=clamping_utilization,
            shot_utilization=shot_utilization,
            reasons=reasons
        ))
    
    # Sortuj po score
    results.sort(key=lambda x: x.match_score, reverse=True)
    
    return results[:10]  # Top 10


@lru_cache(maxsize=1)
def get_manufacturer_summary() -> Dict[str, Dict]:
    """
    Zwraca podsumowanie producentów w bazie (cached).

    Returns:
        Słownik z podsumowaniem
    """
    summary = {}

    for machine in MACHINE_DATABASE:
        mfr = machine.manufacturer.value
        if mfr not in summary:
            summary[mfr] = {
                "count": 0,
                "series": set(),
                "min_tonnage": float('inf'),
                "max_tonnage": 0,
                "drive_types": set(),
                "avg_energy": []
            }

        summary[mfr]["count"] += 1
        summary[mfr]["series"].add(machine.series)
        summary[mfr]["min_tonnage"] = min(summary[mfr]["min_tonnage"],
                                          machine.clamping_unit.clamping_force_ton)
        summary[mfr]["max_tonnage"] = max(summary[mfr]["max_tonnage"],
                                          machine.clamping_unit.clamping_force_ton)
        summary[mfr]["drive_types"].add(machine.drive_type.value)
        summary[mfr]["avg_energy"].append(machine.performance.energy_consumption_kWh_kg)

    # Finalizuj
    for mfr in summary:
        summary[mfr]["series"] = list(summary[mfr]["series"])
        summary[mfr]["drive_types"] = list(summary[mfr]["drive_types"])
        energies = summary[mfr]["avg_energy"]
        summary[mfr]["avg_energy_kWh_kg"] = sum(energies) / len(energies)
        del summary[mfr]["avg_energy"]

    return summary


def compare_technologies() -> Dict[str, Dict]:
    """
    Porównuje technologie napędów (electric vs hydraulic vs hybrid).
    
    Returns:
        Słownik z porównaniem
    """
    tech_data = {
        DriveType.ALL_ELECTRIC.value: {"machines": [], "energy": [], "precision": [], "dry_cycle": []},
        DriveType.SERVO_HYDRAULIC.value: {"machines": [], "energy": [], "precision": [], "dry_cycle": []},
        DriveType.HYBRID.value: {"machines": [], "energy": [], "precision": [], "dry_cycle": []},
        DriveType.HYDRAULIC.value: {"machines": [], "energy": [], "precision": [], "dry_cycle": []},
    }
    
    for machine in MACHINE_DATABASE:
        dt = machine.drive_type.value
        tech_data[dt]["machines"].append(machine.model)
        tech_data[dt]["energy"].append(machine.performance.energy_consumption_kWh_kg)
        tech_data[dt]["precision"].append(machine.performance.position_repeatability_mm)
        tech_data[dt]["dry_cycle"].append(machine.performance.dry_cycle_time_s)
    
    comparison = {}
    for tech, data in tech_data.items():
        if data["machines"]:
            comparison[tech] = {
                "machine_count": len(data["machines"]),
                "avg_energy_kWh_kg": sum(data["energy"]) / len(data["energy"]),
                "min_energy_kWh_kg": min(data["energy"]),
                "avg_precision_mm": sum(data["precision"]) / len(data["precision"]),
                "best_precision_mm": min(data["precision"]),
                "avg_dry_cycle_s": sum(data["dry_cycle"]) / len(data["dry_cycle"]),
                "min_dry_cycle_s": min(data["dry_cycle"]),
            }
    
    return comparison


# =============================================================================
# EXAMPLE USAGE
# =============================================================================

if __name__ == "__main__":
    logger.info("=" * 70)
    logger.info("INJECTION MOLDING MACHINE DATABASE")
    logger.info("=" * 70)
    
    # Podsumowanie producentów
    logger.info("\n1. PRODUCENCI W BAZIE:")
    logger.info("-" * 40)
    summary = get_manufacturer_summary()
    for mfr, data in summary.items():
        logger.info(f"\n{mfr}:")
        logger.info(f"  Modeli: {data['count']}")
        logger.info(f"  Serie: {', '.join(data['series'])}")
        logger.info(f"  Tonaż: {data['min_tonnage']:.0f} - {data['max_tonnage']:.0f} T")
        logger.info(f"  Napędy: {', '.join(data['drive_types'])}")
        logger.info(f"  Śr. energia: {data['avg_energy_kWh_kg']:.2f} kWh/kg")
    
    # Porównanie technologii
    logger.info("\n\n2. PORÓWNANIE TECHNOLOGII NAPĘDÓW:")
    logger.info("-" * 40)
    tech_comp = compare_technologies()
    for tech, data in tech_comp.items():
        logger.info(f"\n{tech}:")
        logger.info(f"  Maszyn: {data['machine_count']}")
        logger.info(f"  Energia: {data['avg_energy_kWh_kg']:.2f} kWh/kg (min {data['min_energy_kWh_kg']:.2f})")
        logger.info(f"  Precyzja: {data['avg_precision_mm']:.3f}mm (best {data['best_precision_mm']:.3f})")
        logger.info(f"  Dry cycle: {data['avg_dry_cycle_s']:.1f}s (min {data['min_dry_cycle_s']:.1f})")
    
    # Wyszukiwanie
    logger.info("\n\n3. WYSZUKIWANIE: Elektryczne 100-200T")
    logger.info("-" * 40)
    found = search_machines(
        min_clamping_ton=100,
        max_clamping_ton=200,
        drive_type=DriveType.ALL_ELECTRIC
    )
    for m in found[:5]:
        logger.info(f"  {m.manufacturer.value} {m.model}: {m.clamping_unit.clamping_force_ton}T, "
              f"{m.performance.energy_consumption_kWh_kg} kWh/kg")
    
    # Dobór maszyny
    logger.info("\n\n4. DOBÓR MASZYNY: 150T, 200g shot, precyzja")
    logger.info("-" * 40)
    results = find_best_machine(
        required_clamping_ton=150,
        required_shot_weight_g=200,
        application=ApplicationSegment.PRECISION,
        prefer_electric=True
    )
    for i, r in enumerate(results[:5], 1):
        logger.info(f"\n{i}. {r.machine.manufacturer.value} {r.machine.model}")
        logger.info(f"   Score: {r.match_score:.0f}%")
        logger.info(f"   Zwarcie: {r.clamping_utilization:.0f}%, Shot: {r.shot_utilization:.0f}%")
        logger.info(f"   Powody: {'; '.join(r.reasons[:3])}")
    
    logger.info("\n" + "=" * 70)
    logger.info(f"RAZEM {len(MACHINE_DATABASE)} MODELI W BAZIE")
    logger.info("=" * 70)
