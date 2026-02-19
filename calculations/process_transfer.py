"""
Process Transfer Module

Transfer injection molding process parameters between different machines.
Based on 05_specyfika_maszyn_engel_arburg_kraussmaffei.md methodology.

Key formulas:
- Velocity: v₂ = v₁ × (D₁/D₂)²
- Flow rate conservation: Q₁ = Q₂
- Pressure scaling: P_specific = P_hydraulic × (D_cyl/D_screw)²
"""

import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class MachineManufacturer(Enum):
    """Major injection molding machine manufacturers."""
    ENGEL = "ENGEL"
    ARBURG = "ARBURG"
    KRAUSS_MAFFEI = "KraussMaffei"
    SUMITOMO_DEMAG = "Sumitomo Demag"
    FANUC = "Fanuc"
    HAITIAN = "Haitian"
    JSW = "JSW"
    NISSEI = "Nissei"
    HUSKY = "Husky"
    OTHER = "Other"


class DriveType(Enum):
    """Machine drive type."""
    HYDRAULIC = "hydraulic"
    ELECTRIC = "electric"
    HYBRID = "hybrid"


@dataclass
class MachineSpec:
    """Machine specification for process transfer."""
    name: str
    manufacturer: MachineManufacturer
    drive_type: DriveType
    screw_diameter_mm: float
    max_injection_speed_mm_s: float
    max_injection_pressure_bar: float
    clamping_force_kn: float
    shot_capacity_cm3: float
    hydraulic_cylinder_diameter_mm: Optional[float] = None  # for pressure calc


@dataclass
class ProcessParameters:
    """Process parameters to transfer."""
    # Injection
    injection_speed_mm_s: float
    injection_pressure_bar: float
    vp_position_mm: float
    cushion_mm: float

    # Holding
    holding_pressure_bar: float
    holding_time_s: float

    # Temperatures
    barrel_temps_c: list[float]
    mold_temp_c: float

    # Timing
    cooling_time_s: float
    cycle_time_s: float

    # Optional velocity profile
    velocity_profile: Optional[list[dict]] = None  # [{"position_mm": x, "velocity_mm_s": y}]


@dataclass
class TransferResult:
    """Result of process transfer calculation."""
    source_machine: MachineSpec
    target_machine: MachineSpec
    source_params: ProcessParameters
    transferred_params: ProcessParameters
    conversion_factors: dict
    adjustments_made: list[str]
    warnings: list[str]
    validation_checklist: list[dict]


# =============================================================================
# PARAMETER NAME MAPPING BETWEEN MANUFACTURERS
# =============================================================================

PARAMETER_NAMES: dict[str, dict[MachineManufacturer, str]] = {
    "injection_speed": {
        MachineManufacturer.ENGEL: "Einspritzgeschwindigkeit",
        MachineManufacturer.ARBURG: "Einspritzgeschwindigkeit",
        MachineManufacturer.KRAUSS_MAFFEI: "Einspritzgeschwindigkeit",
        MachineManufacturer.SUMITOMO_DEMAG: "Injection Speed",
        MachineManufacturer.FANUC: "Injection Velocity",
        MachineManufacturer.OTHER: "Injection Speed"
    },
    "holding_pressure": {
        MachineManufacturer.ENGEL: "Nachdruck",
        MachineManufacturer.ARBURG: "Nachdruck",
        MachineManufacturer.KRAUSS_MAFFEI: "Nachdruck",
        MachineManufacturer.SUMITOMO_DEMAG: "Holding Pressure",
        MachineManufacturer.FANUC: "Pack Pressure",
        MachineManufacturer.OTHER: "Holding Pressure"
    },
    "vp_position": {
        MachineManufacturer.ENGEL: "Umschaltpunkt",
        MachineManufacturer.ARBURG: "Umschaltpunkt",
        MachineManufacturer.KRAUSS_MAFFEI: "V/P-Umschaltpunkt",
        MachineManufacturer.SUMITOMO_DEMAG: "V/P Switchover",
        MachineManufacturer.FANUC: "VP Transfer Position",
        MachineManufacturer.OTHER: "V/P Position"
    },
    "back_pressure": {
        MachineManufacturer.ENGEL: "Staudruck",
        MachineManufacturer.ARBURG: "Staudruck",
        MachineManufacturer.KRAUSS_MAFFEI: "Staudruck",
        MachineManufacturer.SUMITOMO_DEMAG: "Back Pressure",
        MachineManufacturer.FANUC: "Screw Back Pressure",
        MachineManufacturer.OTHER: "Back Pressure"
    },
    "screw_speed": {
        MachineManufacturer.ENGEL: "Schneckendrehzahl",
        MachineManufacturer.ARBURG: "Plastifizierdrehzahl",
        MachineManufacturer.KRAUSS_MAFFEI: "Schneckendrehzahl",
        MachineManufacturer.SUMITOMO_DEMAG: "Screw Speed",
        MachineManufacturer.FANUC: "Screw RPM",
        MachineManufacturer.OTHER: "Screw Speed"
    }
}


# =============================================================================
# MANUFACTURER-SPECIFIC FEATURES
# =============================================================================

MANUFACTURER_FEATURES: dict[MachineManufacturer, dict] = {
    MachineManufacturer.ENGEL: {
        "controller": "CC300",
        "adaptive_systems": ["iQ weight control", "iQ melt control", "iQ flow control"],
        "max_velocity_stages": 10,
        "pressure_type": "specific",
        "sampling_rate_hz": 100,
        "special_features": [
            "e-flomo (electronic flow control)",
            "e-temp (temperature control)",
            "eco:graF (energy monitoring)"
        ],
        "notes": "ENGEL używa ciśnienia specyficznego jako domyślnego"
    },
    MachineManufacturer.ARBURG: {
        "controller": "SELOGICA / GESTICA",
        "adaptive_systems": ["FillAssist", "RecyclatePilot", "aXw Control"],
        "max_velocity_stages": 8,
        "pressure_type": "hydraulic_default",
        "sampling_rate_hz": 100,
        "special_features": [
            "Filling simulator",
            "Energy monitoring",
            "Freeformer integration"
        ],
        "notes": "ARBURG domyślnie pokazuje ciśnienie hydrauliczne"
    },
    MachineManufacturer.KRAUSS_MAFFEI: {
        "controller": "MC6",
        "adaptive_systems": ["APCplus (Adaptive Process Control)", "DataXplorer"],
        "max_velocity_stages": 10,
        "pressure_type": "specific",
        "sampling_rate_hz": 500,
        "special_features": [
            "socialProduction (networking)",
            "DataXplorer (analytics)",
            "High sampling rate"
        ],
        "notes": "KraussMaffei MC6 ma najwyższe próbkowanie 500Hz"
    },
    MachineManufacturer.SUMITOMO_DEMAG: {
        "controller": "NC5",
        "adaptive_systems": ["activeFlowBalance", "activeLock"],
        "max_velocity_stages": 8,
        "pressure_type": "specific",
        "sampling_rate_hz": 200,
        "special_features": [
            "IntElect (all-electric)",
            "activeMould protection"
        ],
        "notes": "Silne w maszynach elektrycznych"
    },
    MachineManufacturer.FANUC: {
        "controller": "FANUC CNC",
        "adaptive_systems": ["AI Metering", "AI Back Pressure"],
        "max_velocity_stages": 6,
        "pressure_type": "specific",
        "sampling_rate_hz": 100,
        "special_features": [
            "ROBOSHOT (all-electric)",
            "AI-based optimization",
            "CNC precision"
        ],
        "notes": "Technologia CNC, precyzyjne sterowanie"
    },
    MachineManufacturer.OTHER: {
        "controller": "Various",
        "adaptive_systems": [],
        "max_velocity_stages": 5,
        "pressure_type": "hydraulic_default",
        "sampling_rate_hz": 50,
        "special_features": [],
        "notes": "Parametry domyślne"
    }
}


# =============================================================================
# TRANSFER CHECKLIST
# =============================================================================

TRANSFER_CHECKLIST = [
    {
        "category": "Przed transferem",
        "items": [
            {"item": "Sprawdź średnicę ślimaka źródłowej maszyny", "critical": True},
            {"item": "Sprawdź średnicę ślimaka docelowej maszyny", "critical": True},
            {"item": "Potwierdź typ ciśnienia (specyficzne vs hydrauliczne)", "critical": True},
            {"item": "Zapisz pełne parametry procesu źródłowego", "critical": True},
            {"item": "Sprawdź wydajność plastyfikacji obu maszyn", "critical": False}
        ]
    },
    {
        "category": "Przeliczenia",
        "items": [
            {"item": "Przelicz prędkość wtrysku: v₂ = v₁ × (D₁/D₂)²", "critical": True},
            {"item": "Przelicz pozycję V/P proporcjonalnie", "critical": True},
            {"item": "Przelicz poduszkę proporcjonalnie", "critical": True},
            {"item": "Przelicz ciśnienie jeśli zmiana typu", "critical": True},
            {"item": "Zachowaj temperatury bez zmian", "critical": False}
        ]
    },
    {
        "category": "Walidacja po transferze",
        "items": [
            {"item": "Wykonaj 5 cykli stabilizacyjnych", "critical": True},
            {"item": "Sprawdź wagę wypraski", "critical": True},
            {"item": "Sprawdź wymiary krytyczne", "critical": True},
            {"item": "Sprawdź jakość powierzchni", "critical": False},
            {"item": "Porównaj czas cyklu", "critical": False},
            {"item": "Zweryfikuj powtarzalność (min. 20 sztuk)", "critical": True}
        ]
    },
    {
        "category": "Dokumentacja",
        "items": [
            {"item": "Zapisz parametry docelowe", "critical": True},
            {"item": "Udokumentuj różnice w zachowaniu", "critical": False},
            {"item": "Zaktualizuj kartę procesu", "critical": True}
        ]
    }
]


# =============================================================================
# CALCULATION FUNCTIONS
# =============================================================================

def calculate_velocity_transfer(
    source_velocity_mm_s: float,
    source_screw_diameter_mm: float,
    target_screw_diameter_mm: float
) -> float:
    """
    Calculate transferred velocity for different screw diameters.

    Formula: v₂ = v₁ × (D₁/D₂)²

    This maintains constant volumetric flow rate (Q = A × v).
    """
    diameter_ratio = source_screw_diameter_mm / target_screw_diameter_mm
    target_velocity = source_velocity_mm_s * (diameter_ratio ** 2)
    return round(target_velocity, 1)


def calculate_position_transfer(
    source_position_mm: float,
    source_screw_diameter_mm: float,
    target_screw_diameter_mm: float
) -> float:
    """
    Calculate transferred position (VP, cushion) for different screw diameters.

    Maintains constant volume: V = A × L
    L₂ = L₁ × (D₁/D₂)²
    """
    diameter_ratio = source_screw_diameter_mm / target_screw_diameter_mm
    target_position = source_position_mm * (diameter_ratio ** 2)
    return round(target_position, 1)


def convert_pressure_hydraulic_to_specific(
    hydraulic_pressure_bar: float,
    hydraulic_cylinder_diameter_mm: float,
    screw_diameter_mm: float
) -> float:
    """
    Convert hydraulic pressure to specific (plastic) pressure.

    Formula: P_specific = P_hydraulic × (D_cylinder / D_screw)²

    Used when transferring from ARBURG (hydraulic) to ENGEL/KM (specific).
    """
    ratio = hydraulic_cylinder_diameter_mm / screw_diameter_mm
    specific_pressure = hydraulic_pressure_bar * (ratio ** 2)
    return round(specific_pressure, 0)


def convert_pressure_specific_to_hydraulic(
    specific_pressure_bar: float,
    hydraulic_cylinder_diameter_mm: float,
    screw_diameter_mm: float
) -> float:
    """
    Convert specific (plastic) pressure to hydraulic pressure.

    Formula: P_hydraulic = P_specific × (D_screw / D_cylinder)²

    Used when transferring from ENGEL/KM (specific) to ARBURG (hydraulic).
    """
    ratio = screw_diameter_mm / hydraulic_cylinder_diameter_mm
    hydraulic_pressure = specific_pressure_bar * (ratio ** 2)
    return round(hydraulic_pressure, 0)


def calculate_intensification_ratio(
    hydraulic_cylinder_diameter_mm: float,
    screw_diameter_mm: float
) -> float:
    """
    Calculate pressure intensification ratio.

    Ratio = (D_cylinder / D_screw)²
    """
    ratio = (hydraulic_cylinder_diameter_mm / screw_diameter_mm) ** 2
    return round(ratio, 2)


def calculate_volumetric_flow_rate(
    screw_diameter_mm: float,
    velocity_mm_s: float
) -> float:
    """
    Calculate volumetric flow rate.

    Q = π × (D/2)² × v
    Returns: cm³/s
    """
    area_mm2 = math.pi * (screw_diameter_mm / 2) ** 2
    flow_mm3_s = area_mm2 * velocity_mm_s
    return round(flow_mm3_s / 1000, 2)


# =============================================================================
# MAIN TRANSFER FUNCTION
# =============================================================================

def transfer_process(
    source_machine: MachineSpec,
    target_machine: MachineSpec,
    source_params: ProcessParameters
) -> TransferResult:
    """
    Transfer process parameters from source to target machine.

    Handles:
    - Velocity scaling for different screw diameters
    - Position scaling (VP, cushion)
    - Pressure type conversion (hydraulic vs specific)
    - Velocity profile transfer
    """
    adjustments = []
    warnings = []

    # Calculate diameter ratio
    diameter_ratio = source_machine.screw_diameter_mm / target_machine.screw_diameter_mm

    # Transfer velocity
    new_velocity = calculate_velocity_transfer(
        source_params.injection_speed_mm_s,
        source_machine.screw_diameter_mm,
        target_machine.screw_diameter_mm
    )
    adjustments.append(
        f"Prędkość: {source_params.injection_speed_mm_s} → {new_velocity} mm/s "
        f"(współczynnik: {diameter_ratio**2:.3f})"
    )

    # Check velocity limits
    if new_velocity > target_machine.max_injection_speed_mm_s:
        warnings.append(
            f"⚠️ Przeliczona prędkość ({new_velocity} mm/s) przekracza "
            f"maksimum maszyny ({target_machine.max_injection_speed_mm_s} mm/s)"
        )
        new_velocity = target_machine.max_injection_speed_mm_s

    # Transfer positions
    new_vp_position = calculate_position_transfer(
        source_params.vp_position_mm,
        source_machine.screw_diameter_mm,
        target_machine.screw_diameter_mm
    )
    new_cushion = calculate_position_transfer(
        source_params.cushion_mm,
        source_machine.screw_diameter_mm,
        target_machine.screw_diameter_mm
    )
    adjustments.append(
        f"Pozycja V/P: {source_params.vp_position_mm} → {new_vp_position} mm"
    )
    adjustments.append(
        f"Poduszka: {source_params.cushion_mm} → {new_cushion} mm"
    )

    # Handle pressure conversion
    source_features = MANUFACTURER_FEATURES.get(
        source_machine.manufacturer, MANUFACTURER_FEATURES[MachineManufacturer.OTHER]
    )
    target_features = MANUFACTURER_FEATURES.get(
        target_machine.manufacturer, MANUFACTURER_FEATURES[MachineManufacturer.OTHER]
    )

    new_injection_pressure = source_params.injection_pressure_bar
    new_holding_pressure = source_params.holding_pressure_bar

    if source_features["pressure_type"] != target_features["pressure_type"]:
        # Need pressure conversion
        if (source_features["pressure_type"] == "hydraulic_default" and
                target_features["pressure_type"] == "specific"):
            # Hydraulic to specific
            if source_machine.hydraulic_cylinder_diameter_mm:
                new_injection_pressure = convert_pressure_hydraulic_to_specific(
                    source_params.injection_pressure_bar,
                    source_machine.hydraulic_cylinder_diameter_mm,
                    source_machine.screw_diameter_mm
                )
                new_holding_pressure = convert_pressure_hydraulic_to_specific(
                    source_params.holding_pressure_bar,
                    source_machine.hydraulic_cylinder_diameter_mm,
                    source_machine.screw_diameter_mm
                )
                adjustments.append(
                    f"Ciśnienie (hyd→spec): {source_params.injection_pressure_bar} → "
                    f"{new_injection_pressure} bar"
                )
            else:
                warnings.append(
                    "⚠️ Brak średnicy cylindra hydraulicznego - "
                    "przeliczenie ciśnienia niemożliwe"
                )

        elif (source_features["pressure_type"] == "specific" and
              target_features["pressure_type"] == "hydraulic_default"):
            # Specific to hydraulic
            if target_machine.hydraulic_cylinder_diameter_mm:
                new_injection_pressure = convert_pressure_specific_to_hydraulic(
                    source_params.injection_pressure_bar,
                    target_machine.hydraulic_cylinder_diameter_mm,
                    target_machine.screw_diameter_mm
                )
                new_holding_pressure = convert_pressure_specific_to_hydraulic(
                    source_params.holding_pressure_bar,
                    target_machine.hydraulic_cylinder_diameter_mm,
                    target_machine.screw_diameter_mm
                )
                adjustments.append(
                    f"Ciśnienie (spec→hyd): {source_params.injection_pressure_bar} → "
                    f"{new_injection_pressure} bar"
                )
            else:
                warnings.append(
                    "⚠️ Brak średnicy cylindra hydraulicznego - "
                    "przeliczenie ciśnienia niemożliwe"
                )

    # Check pressure limits
    if new_injection_pressure > target_machine.max_injection_pressure_bar:
        warnings.append(
            f"⚠️ Przeliczone ciśnienie ({new_injection_pressure} bar) przekracza "
            f"maksimum maszyny ({target_machine.max_injection_pressure_bar} bar)"
        )

    # Transfer velocity profile if present
    new_velocity_profile = None
    if source_params.velocity_profile:
        new_velocity_profile = []
        for point in source_params.velocity_profile:
            new_pos = calculate_position_transfer(
                point["position_mm"],
                source_machine.screw_diameter_mm,
                target_machine.screw_diameter_mm
            )
            new_vel = calculate_velocity_transfer(
                point["velocity_mm_s"],
                source_machine.screw_diameter_mm,
                target_machine.screw_diameter_mm
            )
            new_velocity_profile.append({
                "position_mm": new_pos,
                "velocity_mm_s": min(new_vel, target_machine.max_injection_speed_mm_s)
            })
        adjustments.append(
            f"Przeniesiono profil prędkości ({len(new_velocity_profile)} punktów)"
        )

    # Check velocity stages compatibility
    source_max_stages = source_features.get("max_velocity_stages", 5)
    target_max_stages = target_features.get("max_velocity_stages", 5)

    if new_velocity_profile and len(new_velocity_profile) > target_max_stages:
        warnings.append(
            f"⚠️ Profil ma {len(new_velocity_profile)} punktów, "
            f"maszyna docelowa obsługuje max {target_max_stages}"
        )

    # Create transferred parameters
    transferred_params = ProcessParameters(
        injection_speed_mm_s=new_velocity,
        injection_pressure_bar=new_injection_pressure,
        vp_position_mm=new_vp_position,
        cushion_mm=new_cushion,
        holding_pressure_bar=new_holding_pressure,
        holding_time_s=source_params.holding_time_s,  # unchanged
        barrel_temps_c=source_params.barrel_temps_c.copy(),  # unchanged
        mold_temp_c=source_params.mold_temp_c,  # unchanged
        cooling_time_s=source_params.cooling_time_s,  # unchanged
        cycle_time_s=source_params.cycle_time_s,  # unchanged (will likely change in practice)
        velocity_profile=new_velocity_profile
    )

    # Build validation checklist
    validation_checklist = []
    for category in TRANSFER_CHECKLIST:
        for item in category["items"]:
            validation_checklist.append({
                "category": category["category"],
                "item": item["item"],
                "critical": item["critical"],
                "checked": False
            })

    return TransferResult(
        source_machine=source_machine,
        target_machine=target_machine,
        source_params=source_params,
        transferred_params=transferred_params,
        conversion_factors={
            "diameter_ratio": round(diameter_ratio, 3),
            "velocity_factor": round(diameter_ratio ** 2, 3),
            "position_factor": round(diameter_ratio ** 2, 3),
            "source_flow_rate_cm3_s": calculate_volumetric_flow_rate(
                source_machine.screw_diameter_mm,
                source_params.injection_speed_mm_s
            ),
            "target_flow_rate_cm3_s": calculate_volumetric_flow_rate(
                target_machine.screw_diameter_mm,
                new_velocity
            )
        },
        adjustments_made=adjustments,
        warnings=warnings,
        validation_checklist=validation_checklist
    )


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def get_parameter_name(
    parameter: str,
    manufacturer: MachineManufacturer
) -> str:
    """Get manufacturer-specific parameter name."""
    names = PARAMETER_NAMES.get(parameter, {})
    return names.get(manufacturer, names.get(MachineManufacturer.OTHER, parameter))


def get_manufacturer_features(manufacturer: MachineManufacturer) -> dict:
    """Get features for a manufacturer."""
    return MANUFACTURER_FEATURES.get(
        manufacturer,
        MANUFACTURER_FEATURES[MachineManufacturer.OTHER]
    )


def get_transfer_checklist() -> list[dict]:
    """Get the complete transfer checklist."""
    return TRANSFER_CHECKLIST


def list_manufacturers() -> list[str]:
    """List all supported manufacturers."""
    return [m.value for m in MachineManufacturer]


def result_to_dict(result: TransferResult) -> dict:
    """Convert result to dictionary for API response."""
    return {
        "source_machine": {
            "name": result.source_machine.name,
            "manufacturer": result.source_machine.manufacturer.value,
            "screw_diameter_mm": result.source_machine.screw_diameter_mm,
            "drive_type": result.source_machine.drive_type.value
        },
        "target_machine": {
            "name": result.target_machine.name,
            "manufacturer": result.target_machine.manufacturer.value,
            "screw_diameter_mm": result.target_machine.screw_diameter_mm,
            "drive_type": result.target_machine.drive_type.value
        },
        "source_parameters": {
            "injection_speed_mm_s": result.source_params.injection_speed_mm_s,
            "injection_pressure_bar": result.source_params.injection_pressure_bar,
            "vp_position_mm": result.source_params.vp_position_mm,
            "cushion_mm": result.source_params.cushion_mm,
            "holding_pressure_bar": result.source_params.holding_pressure_bar,
            "holding_time_s": result.source_params.holding_time_s,
            "barrel_temps_c": result.source_params.barrel_temps_c,
            "mold_temp_c": result.source_params.mold_temp_c,
            "cooling_time_s": result.source_params.cooling_time_s,
            "cycle_time_s": result.source_params.cycle_time_s
        },
        "transferred_parameters": {
            "injection_speed_mm_s": result.transferred_params.injection_speed_mm_s,
            "injection_pressure_bar": result.transferred_params.injection_pressure_bar,
            "vp_position_mm": result.transferred_params.vp_position_mm,
            "cushion_mm": result.transferred_params.cushion_mm,
            "holding_pressure_bar": result.transferred_params.holding_pressure_bar,
            "holding_time_s": result.transferred_params.holding_time_s,
            "barrel_temps_c": result.transferred_params.barrel_temps_c,
            "mold_temp_c": result.transferred_params.mold_temp_c,
            "cooling_time_s": result.transferred_params.cooling_time_s,
            "cycle_time_s": result.transferred_params.cycle_time_s,
            "velocity_profile": result.transferred_params.velocity_profile
        },
        "conversion_factors": result.conversion_factors,
        "adjustments_made": result.adjustments_made,
        "warnings": result.warnings,
        "validation_checklist": result.validation_checklist
    }


# =============================================================================
# QUICK TRANSFER FUNCTIONS
# =============================================================================

def quick_velocity_transfer(
    source_velocity_mm_s: float,
    source_screw_mm: float,
    target_screw_mm: float
) -> dict:
    """
    Quick velocity transfer calculation.
    """
    target_velocity = calculate_velocity_transfer(
        source_velocity_mm_s,
        source_screw_mm,
        target_screw_mm
    )

    return {
        "source": {
            "velocity_mm_s": source_velocity_mm_s,
            "screw_diameter_mm": source_screw_mm
        },
        "target": {
            "velocity_mm_s": target_velocity,
            "screw_diameter_mm": target_screw_mm
        },
        "factor": round((source_screw_mm / target_screw_mm) ** 2, 3),
        "formula": "v₂ = v₁ × (D₁/D₂)²",
        "explanation": "Zachowanie stałego natężenia przepływu objętościowego"
    }


def quick_position_transfer(
    source_position_mm: float,
    source_screw_mm: float,
    target_screw_mm: float
) -> dict:
    """
    Quick position transfer calculation.
    """
    target_position = calculate_position_transfer(
        source_position_mm,
        source_screw_mm,
        target_screw_mm
    )

    return {
        "source": {
            "position_mm": source_position_mm,
            "screw_diameter_mm": source_screw_mm
        },
        "target": {
            "position_mm": target_position,
            "screw_diameter_mm": target_screw_mm
        },
        "factor": round((source_screw_mm / target_screw_mm) ** 2, 3),
        "formula": "L₂ = L₁ × (D₁/D₂)²",
        "explanation": "Zachowanie stałej objętości wtrysku"
    }


def quick_pressure_conversion(
    pressure_bar: float,
    from_type: str,
    hydraulic_cylinder_mm: float,
    screw_mm: float
) -> dict:
    """
    Quick pressure conversion between hydraulic and specific.
    """
    if from_type == "hydraulic":
        result = convert_pressure_hydraulic_to_specific(
            pressure_bar, hydraulic_cylinder_mm, screw_mm
        )
        return {
            "input": {"hydraulic_pressure_bar": pressure_bar},
            "output": {"specific_pressure_bar": result},
            "intensification_ratio": calculate_intensification_ratio(
                hydraulic_cylinder_mm, screw_mm
            ),
            "formula": "P_spec = P_hyd × (D_cyl/D_screw)²"
        }
    else:
        result = convert_pressure_specific_to_hydraulic(
            pressure_bar, hydraulic_cylinder_mm, screw_mm
        )
        return {
            "input": {"specific_pressure_bar": pressure_bar},
            "output": {"hydraulic_pressure_bar": result},
            "intensification_ratio": calculate_intensification_ratio(
                hydraulic_cylinder_mm, screw_mm
            ),
            "formula": "P_hyd = P_spec × (D_screw/D_cyl)²"
        }
