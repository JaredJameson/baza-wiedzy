"""
Scientific Molding Calculations.

Formulas and calculations from Scientific Molding Pocket Guide (Routsis Training).
Chapter 10: Useful Calculations & Conversions.

These calculations support scientific injection molding methodology.
"""

from dataclasses import dataclass
from typing import Dict, Any, Optional, List
from enum import Enum
import math


# =============================================================================
# DATA CLASSES
# =============================================================================

@dataclass
class IntensificationRatioResult:
    """Result of intensification ratio calculation."""
    intensification_ratio: float
    plastic_pressure_bar: float
    hydraulic_pressure_bar: float
    method_used: str
    notes: List[str]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "intensification_ratio": round(self.intensification_ratio, 2),
            "plastic_pressure_bar": round(self.plastic_pressure_bar, 1),
            "hydraulic_pressure_bar": round(self.hydraulic_pressure_bar, 1),
            "method_used": self.method_used,
            "notes": self.notes
        }


@dataclass
class DryerSizingResult:
    """Result of dryer sizing calculation."""
    material_consumption_kg_hr: float
    recommended_dryer_capacity_kg: float
    drying_time_hours: float
    residence_time_hours: float
    hopper_capacity_kg: float
    notes: List[str]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "material_consumption_kg_hr": round(self.material_consumption_kg_hr, 2),
            "recommended_dryer_capacity_kg": round(self.recommended_dryer_capacity_kg, 1),
            "drying_time_hours": round(self.drying_time_hours, 1),
            "residence_time_hours": round(self.residence_time_hours, 1),
            "hopper_capacity_kg": round(self.hopper_capacity_kg, 1),
            "notes": self.notes
        }


@dataclass
class ScrewWearResult:
    """Result of screw/barrel wear calculation."""
    actual_clearance_mm: float
    design_clearance_mm: float
    wear_mm: float
    wear_percentage: float
    condition: str  # "good", "acceptable", "worn", "critical"
    notes: List[str]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "actual_clearance_mm": round(self.actual_clearance_mm, 3),
            "design_clearance_mm": round(self.design_clearance_mm, 3),
            "wear_mm": round(self.wear_mm, 3),
            "wear_percentage": round(self.wear_percentage, 1),
            "condition": self.condition,
            "notes": self.notes
        }


@dataclass
class BarrelResidenceTimeResult:
    """Result of barrel residence time calculation."""
    residence_time_minutes: float
    shot_capacity_g: float
    shot_weight_g: float
    shots_in_barrel: float
    is_acceptable: bool
    max_recommended_minutes: float
    notes: List[str]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "residence_time_minutes": round(self.residence_time_minutes, 1),
            "shot_capacity_g": round(self.shot_capacity_g, 1),
            "shot_weight_g": round(self.shot_weight_g, 1),
            "shots_in_barrel": round(self.shots_in_barrel, 1),
            "is_acceptable": self.is_acceptable,
            "max_recommended_minutes": self.max_recommended_minutes,
            "notes": self.notes
        }


@dataclass
class ChillerSizingResult:
    """Result of chiller/cooling requirements calculation."""
    heat_to_remove_kj: float
    cooling_power_kw: float
    cooling_flow_rate_lpm: float
    recommended_chiller_tons: float
    cooling_time_seconds: float
    notes: List[str]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "heat_to_remove_kj": round(self.heat_to_remove_kj, 2),
            "cooling_power_kw": round(self.cooling_power_kw, 2),
            "cooling_flow_rate_lpm": round(self.cooling_flow_rate_lpm, 1),
            "recommended_chiller_tons": round(self.recommended_chiller_tons, 1),
            "cooling_time_seconds": round(self.cooling_time_seconds, 1),
            "notes": self.notes
        }


# =============================================================================
# MATERIAL DATA
# =============================================================================

# Specific heat capacity (Cp) for common plastics [kJ/(kg·°C)]
MATERIAL_SPECIFIC_HEAT = {
    "ABS": 1.4,
    "PC": 1.2,
    "PC_ABS": 1.3,
    "PP": 1.9,
    "PE_HD": 2.3,
    "PE_LD": 2.3,
    "PA6": 1.7,
    "PA66": 1.7,
    "PA6_GF30": 1.4,
    "PA66_GF30": 1.4,
    "POM": 1.5,
    "PBT": 1.3,
    "PET": 1.2,
    "PMMA": 1.5,
    "PS": 1.3,
    "SAN": 1.4,
    "TPE": 1.8,
    "TPU": 1.8,
}

# Drying times for materials [hours]
MATERIAL_DRYING_TIME = {
    "ABS": 3.0,
    "PC": 4.0,
    "PC_ABS": 4.0,
    "PP": 0.0,  # Non-hygroscopic
    "PE_HD": 0.0,
    "PE_LD": 0.0,
    "PA6": 6.0,
    "PA66": 6.0,
    "PA6_GF30": 6.0,
    "PA66_GF30": 6.0,
    "POM": 3.0,
    "PBT": 4.0,
    "PET": 4.0,
    "PMMA": 4.0,
    "PS": 0.0,  # Non-hygroscopic
    "SAN": 3.0,
    "TPE": 2.0,
    "TPU": 3.0,
}

# Maximum residence time for materials [minutes]
MATERIAL_MAX_RESIDENCE_TIME = {
    "ABS": 8.0,
    "PC": 6.0,
    "PC_ABS": 6.0,
    "PP": 10.0,
    "PE_HD": 10.0,
    "PE_LD": 10.0,
    "PA6": 5.0,
    "PA66": 5.0,
    "PA6_GF30": 5.0,
    "PA66_GF30": 5.0,
    "POM": 4.0,  # Very sensitive to degradation
    "PBT": 6.0,
    "PET": 5.0,
    "PMMA": 8.0,
    "PS": 10.0,
    "SAN": 8.0,
    "TPE": 8.0,
    "TPU": 6.0,
}

# Typical melt temperatures [°C]
MATERIAL_MELT_TEMP = {
    "ABS": 240,
    "PC": 300,
    "PC_ABS": 270,
    "PP": 230,
    "PE_HD": 230,
    "PE_LD": 200,
    "PA6": 250,
    "PA66": 280,
    "PA6_GF30": 280,
    "PA66_GF30": 290,
    "POM": 200,
    "PBT": 250,
    "PET": 280,
    "PMMA": 240,
    "PS": 220,
    "SAN": 230,
    "TPE": 200,
    "TPU": 210,
}

# Typical ejection temperatures [°C]
MATERIAL_EJECT_TEMP = {
    "ABS": 80,
    "PC": 120,
    "PC_ABS": 100,
    "PP": 70,
    "PE_HD": 70,
    "PE_LD": 60,
    "PA6": 80,
    "PA66": 90,
    "PA6_GF30": 100,
    "PA66_GF30": 110,
    "POM": 90,
    "PBT": 100,
    "PET": 110,
    "PMMA": 80,
    "PS": 70,
    "SAN": 75,
    "TPE": 50,
    "TPU": 60,
}

# Material densities [g/cm³]
MATERIAL_DENSITY = {
    "ABS": 1.05,
    "PC": 1.20,
    "PC_ABS": 1.15,
    "PP": 0.91,
    "PE_HD": 0.95,
    "PE_LD": 0.92,
    "PA6": 1.13,
    "PA66": 1.14,
    "PA6_GF30": 1.36,
    "PA66_GF30": 1.37,
    "POM": 1.41,
    "PBT": 1.31,
    "PET": 1.37,
    "PMMA": 1.18,
    "PS": 1.05,
    "SAN": 1.08,
    "TPE": 1.10,
    "TPU": 1.20,
}


# =============================================================================
# CALCULATION FUNCTIONS
# =============================================================================

def calculate_intensification_ratio(
    plastic_pressure_bar: Optional[float] = None,
    hydraulic_pressure_bar: Optional[float] = None,
    screw_diameter_mm: Optional[float] = None,
    hydraulic_cylinder_diameter_mm: Optional[float] = None,
    num_hydraulic_cylinders: int = 1
) -> IntensificationRatioResult:
    """
    Calculate Intensification Ratio using available data.

    From Scientific Molding Pocket Guide, Chapter 10:
    - Method 1: I = P_plastic / P_hydraulic
    - Method 2: I = (n × D²_hydraulic) / D²_screw
    - Method 3: Use known ratio to calculate pressures

    Args:
        plastic_pressure_bar: Actual plastic pressure (if known)
        hydraulic_pressure_bar: Hydraulic pressure (if known)
        screw_diameter_mm: Injection screw diameter
        hydraulic_cylinder_diameter_mm: Hydraulic cylinder diameter
        num_hydraulic_cylinders: Number of hydraulic cylinders (1 or 2)

    Returns:
        IntensificationRatioResult with calculated values
    """
    notes = []
    method_used = ""
    ratio = 0.0

    # Method 1: Direct pressure ratio
    if plastic_pressure_bar and hydraulic_pressure_bar:
        ratio = plastic_pressure_bar / hydraulic_pressure_bar
        method_used = "pressure_ratio"
        notes.append(f"Calculated from pressure measurements: {plastic_pressure_bar} bar / {hydraulic_pressure_bar} bar")

    # Method 2: From cylinder diameters
    elif screw_diameter_mm and hydraulic_cylinder_diameter_mm:
        d_screw = screw_diameter_mm
        d_hyd = hydraulic_cylinder_diameter_mm
        n = num_hydraulic_cylinders

        ratio = (n * (d_hyd ** 2)) / (d_screw ** 2)
        method_used = "cylinder_geometry"
        notes.append(f"Calculated from geometry: ({n} × {d_hyd}²) / {d_screw}²")

        # Calculate equivalent pressures (assuming 100 bar hydraulic)
        hydraulic_pressure_bar = 100.0
        plastic_pressure_bar = hydraulic_pressure_bar * ratio
        notes.append(f"At 100 bar hydraulic → {plastic_pressure_bar:.0f} bar plastic pressure")

    # Method 3: Estimate from screw diameter (typical range)
    elif screw_diameter_mm:
        # Typical intensification ratio ranges from 8:1 to 12:1
        # Larger screws tend to have lower ratios
        if screw_diameter_mm < 35:
            ratio = 12.0
        elif screw_diameter_mm < 50:
            ratio = 11.0
        elif screw_diameter_mm < 70:
            ratio = 10.0
        else:
            ratio = 9.0

        method_used = "estimated_from_screw"
        notes.append(f"Estimated from screw diameter {screw_diameter_mm}mm")
        notes.append("Check machine specifications for accurate value")

        hydraulic_pressure_bar = 100.0
        plastic_pressure_bar = hydraulic_pressure_bar * ratio

    else:
        raise ValueError("Insufficient data. Provide either: pressures, cylinder diameters, or screw diameter")

    # Add practical notes
    if ratio < 8:
        notes.append("⚠️ Low ratio - may need higher hydraulic pressure for filled materials")
    elif ratio > 14:
        notes.append("⚠️ High ratio - good for thin walls, but watch for flash")

    if 9 <= ratio <= 12:
        notes.append("✓ Typical intensification ratio for general-purpose molding")

    return IntensificationRatioResult(
        intensification_ratio=ratio,
        plastic_pressure_bar=plastic_pressure_bar or (hydraulic_pressure_bar * ratio if hydraulic_pressure_bar else 0),
        hydraulic_pressure_bar=hydraulic_pressure_bar or (plastic_pressure_bar / ratio if plastic_pressure_bar and ratio else 0),
        method_used=method_used,
        notes=notes
    )


def calculate_dryer_sizing(
    shot_weight_g: float,
    cycle_time_s: float,
    material: str,
    drying_time_hours: Optional[float] = None,
    safety_factor: float = 1.2
) -> DryerSizingResult:
    """
    Calculate dryer capacity and material consumption.

    From Scientific Molding Pocket Guide, Chapter 10:
    - Material Consumption: kg/hr = (Shot_g × 3600) / (Cycle_s × 1000)
    - Dryer Capacity: C = Consumption × Drying_Time
    - Residence Time must exceed Drying Time

    Args:
        shot_weight_g: Total shot weight including runners [g]
        cycle_time_s: Total cycle time [seconds]
        material: Material type for drying time lookup
        drying_time_hours: Override drying time [hours]
        safety_factor: Capacity safety factor (default 1.2 = 20% extra)

    Returns:
        DryerSizingResult with capacity recommendations
    """
    notes = []

    # Get drying time
    if drying_time_hours is None:
        drying_time_hours = MATERIAL_DRYING_TIME.get(material.upper(), 4.0)
        notes.append(f"Using standard drying time for {material}: {drying_time_hours}h")

    # Check if material needs drying
    if drying_time_hours == 0:
        notes.append(f"⚠️ {material} is non-hygroscopic - drying not required")
        notes.append("However, pre-heating to 60-80°C can improve processability")
        drying_time_hours = 1.0  # Minimum for calculation

    # Calculate consumption
    # Formula: kg/hr = (Shot_g × 3600) / (Cycle_s × 1000)
    consumption_kg_hr = (shot_weight_g * 3600) / (cycle_time_s * 1000)

    # Calculate dryer capacity
    # Formula: Capacity = Consumption × Drying_Time × Safety_Factor
    dryer_capacity_kg = consumption_kg_hr * drying_time_hours * safety_factor

    # Calculate residence time (should be >= drying time)
    # Residence Time = Hopper Capacity / Consumption
    hopper_capacity_kg = dryer_capacity_kg  # Assume hopper = dryer capacity
    residence_time_hours = hopper_capacity_kg / consumption_kg_hr

    # Add recommendations
    notes.append(f"Material consumption: {consumption_kg_hr:.2f} kg/hr")
    notes.append(f"Production rate: {(3600 / cycle_time_s):.1f} shots/hr")

    if residence_time_hours < drying_time_hours:
        notes.append(f"⚠️ Residence time ({residence_time_hours:.1f}h) < Drying time ({drying_time_hours:.1f}h)")
        notes.append("Increase hopper size or reduce consumption")
    else:
        notes.append(f"✓ Residence time ({residence_time_hours:.1f}h) exceeds drying time")

    # Standard dryer sizes
    standard_sizes = [15, 25, 50, 75, 100, 150, 200, 300, 500]
    recommended_size = next((s for s in standard_sizes if s >= dryer_capacity_kg), dryer_capacity_kg * 1.5)
    notes.append(f"Recommended standard dryer: {recommended_size}kg capacity")

    return DryerSizingResult(
        material_consumption_kg_hr=consumption_kg_hr,
        recommended_dryer_capacity_kg=dryer_capacity_kg,
        drying_time_hours=drying_time_hours,
        residence_time_hours=residence_time_hours,
        hopper_capacity_kg=hopper_capacity_kg,
        notes=notes
    )


def calculate_screw_wear(
    barrel_diameter_mm: float,
    screw_diameter_mm: float,
    design_clearance_mm: Optional[float] = None
) -> ScrewWearResult:
    """
    Calculate screw/barrel wear and condition assessment.

    From Scientific Molding Pocket Guide, Chapter 10:
    - Design Clearance: C_design = 0.001 × D_screw (rule of thumb)
    - Actual Clearance: C_actual = (D_barrel - D_screw) / 2
    - Wear: W = C_actual - C_design

    Args:
        barrel_diameter_mm: Measured barrel inner diameter
        screw_diameter_mm: Measured screw flight diameter
        design_clearance_mm: Original design clearance (if known)

    Returns:
        ScrewWearResult with wear assessment
    """
    notes = []

    # Calculate actual clearance (radial)
    actual_clearance_mm = (barrel_diameter_mm - screw_diameter_mm) / 2

    # Calculate design clearance if not provided
    if design_clearance_mm is None:
        # Rule of thumb: 0.001 × screw diameter (0.1% of diameter)
        design_clearance_mm = 0.001 * screw_diameter_mm
        notes.append(f"Design clearance estimated: 0.001 × {screw_diameter_mm}mm = {design_clearance_mm:.3f}mm")

    # Calculate wear
    wear_mm = actual_clearance_mm - design_clearance_mm

    # Calculate wear percentage relative to design clearance
    wear_percentage = (wear_mm / design_clearance_mm) * 100 if design_clearance_mm > 0 else 0

    # Assess condition
    if wear_percentage <= 0:
        condition = "excellent"
        notes.append("✓ Clearance within design specification")
    elif wear_percentage <= 50:
        condition = "good"
        notes.append("✓ Minor wear - acceptable for production")
    elif wear_percentage <= 100:
        condition = "acceptable"
        notes.append("⚠️ Moderate wear - monitor closely")
        notes.append("Consider scheduling replacement in next maintenance")
    elif wear_percentage <= 200:
        condition = "worn"
        notes.append("⚠️ Significant wear - plan replacement soon")
        notes.append("May see: inconsistent shot weight, poor color mixing")
    else:
        condition = "critical"
        notes.append("🚨 Critical wear - replace immediately")
        notes.append("Risks: material degradation, poor homogenization, process inconsistency")

    # Add measurement recommendations
    notes.append(f"Measured clearance: {actual_clearance_mm:.3f}mm (diameter gap: {barrel_diameter_mm - screw_diameter_mm:.3f}mm)")
    notes.append(f"Design specification: {design_clearance_mm:.3f}mm clearance")

    # Industry standards
    max_acceptable_clearance = design_clearance_mm * 3  # 3× design is common max
    notes.append(f"Max acceptable clearance: {max_acceptable_clearance:.3f}mm")

    return ScrewWearResult(
        actual_clearance_mm=actual_clearance_mm,
        design_clearance_mm=design_clearance_mm,
        wear_mm=wear_mm,
        wear_percentage=wear_percentage,
        condition=condition,
        notes=notes
    )


def calculate_barrel_residence_time(
    shot_weight_g: float,
    cycle_time_s: float,
    screw_diameter_mm: float,
    barrel_length_mm: Optional[float] = None,
    l_d_ratio: float = 20.0,
    material: str = "ABS",
    material_density: Optional[float] = None
) -> BarrelResidenceTimeResult:
    """
    Calculate barrel residence time to prevent material degradation.

    From Scientific Molding Pocket Guide, Chapter 10:
    - Barrel Capacity = π/4 × D² × L × density
    - Residence Time = (Barrel Capacity / Shot Weight) × Cycle Time

    Args:
        shot_weight_g: Total shot weight [g]
        cycle_time_s: Cycle time [seconds]
        screw_diameter_mm: Screw diameter [mm]
        barrel_length_mm: Barrel length (if known) [mm]
        l_d_ratio: L/D ratio (default 20:1)
        material: Material type for max residence lookup
        material_density: Material density [g/cm³]

    Returns:
        BarrelResidenceTimeResult with residence time assessment
    """
    notes = []

    # Get barrel length
    if barrel_length_mm is None:
        barrel_length_mm = screw_diameter_mm * l_d_ratio
        notes.append(f"Barrel length estimated from L/D={l_d_ratio}: {barrel_length_mm:.0f}mm")

    # Get material density
    if material_density is None:
        material_density = MATERIAL_DENSITY.get(material.upper(), 1.1)
        notes.append(f"Using density for {material}: {material_density} g/cm³")

    # Calculate barrel capacity
    # Volume in cm³ = π/4 × (D_cm)² × L_cm
    d_cm = screw_diameter_mm / 10
    l_cm = barrel_length_mm / 10
    barrel_volume_cm3 = (math.pi / 4) * (d_cm ** 2) * l_cm
    barrel_capacity_g = barrel_volume_cm3 * material_density

    # Account for typical fill ratio (about 50-70% of theoretical)
    fill_ratio = 0.6
    effective_capacity_g = barrel_capacity_g * fill_ratio

    # Calculate number of shots in barrel
    shots_in_barrel = effective_capacity_g / shot_weight_g

    # Calculate residence time
    residence_time_s = shots_in_barrel * cycle_time_s
    residence_time_min = residence_time_s / 60

    # Get max recommended residence time
    max_residence_min = MATERIAL_MAX_RESIDENCE_TIME.get(material.upper(), 8.0)

    # Assess acceptability
    is_acceptable = residence_time_min <= max_residence_min

    # Add notes
    notes.append(f"Barrel capacity: {barrel_capacity_g:.0f}g theoretical, {effective_capacity_g:.0f}g effective")
    notes.append(f"Shots in barrel: {shots_in_barrel:.1f}")

    if is_acceptable:
        notes.append(f"✓ Residence time ({residence_time_min:.1f} min) within limit ({max_residence_min} min)")
    else:
        notes.append(f"⚠️ Residence time ({residence_time_min:.1f} min) exceeds limit ({max_residence_min} min)")
        notes.append("Risks: material degradation, color change, reduced properties")
        notes.append("Solutions: reduce cycle time, use smaller barrel, increase shot weight")

    # Recommendations for optimization
    if shots_in_barrel > 5:
        notes.append("ℹ️ Consider: machine may be oversized for this part")
    elif shots_in_barrel < 1.5:
        notes.append("ℹ️ Consider: machine may be undersized for this part")

    return BarrelResidenceTimeResult(
        residence_time_minutes=residence_time_min,
        shot_capacity_g=effective_capacity_g,
        shot_weight_g=shot_weight_g,
        shots_in_barrel=shots_in_barrel,
        is_acceptable=is_acceptable,
        max_recommended_minutes=max_residence_min,
        notes=notes
    )


def calculate_chiller_requirements(
    shot_weight_g: float,
    cycle_time_s: float,
    material: str,
    wall_thickness_mm: float,
    melt_temp_c: Optional[float] = None,
    eject_temp_c: Optional[float] = None,
    coolant_temp_c: float = 20.0,
    num_cavities: int = 1
) -> ChillerSizingResult:
    """
    Calculate cooling/chiller requirements.

    From Scientific Molding Pocket Guide, Chapter 10:
    - Cooling Time: t = 2 sec/mm² × H² (simplified)
    - Heat to Remove: Q = M × Cp × ΔT
    - Cooling Power: P = Q / cycle_time
    - Flow Rate: V = P / (4.18 × ΔT_coolant)

    Args:
        shot_weight_g: Shot weight [g]
        cycle_time_s: Cycle time [seconds]
        material: Material type
        wall_thickness_mm: Maximum wall thickness [mm]
        melt_temp_c: Melt temperature [°C]
        eject_temp_c: Ejection temperature [°C]
        coolant_temp_c: Coolant supply temperature [°C]
        num_cavities: Number of cavities

    Returns:
        ChillerSizingResult with cooling requirements
    """
    notes = []
    material = material.upper()

    # Get material properties
    cp = MATERIAL_SPECIFIC_HEAT.get(material, 1.5)  # kJ/(kg·°C)

    if melt_temp_c is None:
        melt_temp_c = MATERIAL_MELT_TEMP.get(material, 250)
        notes.append(f"Using typical melt temp for {material}: {melt_temp_c}°C")

    if eject_temp_c is None:
        eject_temp_c = MATERIAL_EJECT_TEMP.get(material, 80)
        notes.append(f"Using typical ejection temp for {material}: {eject_temp_c}°C")

    # Calculate cooling time (simplified formula)
    # t = 2 sec/mm² × H²
    cooling_time_s = 2.0 * (wall_thickness_mm ** 2)
    notes.append(f"Estimated cooling time: {cooling_time_s:.1f}s (for {wall_thickness_mm}mm wall)")

    # Calculate heat to remove per shot
    # Q = M × Cp × ΔT (kJ)
    mass_kg = shot_weight_g / 1000
    delta_t = melt_temp_c - eject_temp_c
    heat_per_shot_kj = mass_kg * cp * delta_t

    # Account for all cavities
    total_heat_kj = heat_per_shot_kj * num_cavities

    # Calculate cooling power required
    # P = Q / cycle_time (kW)
    cooling_power_kw = total_heat_kj / cycle_time_s

    # Calculate flow rate needed
    # Assuming 5°C temperature rise in coolant
    delta_t_coolant = 5.0  # °C
    # V = P / (4.18 × ΔT) [L/s]
    # 4.18 kJ/(kg·°C) = specific heat of water
    flow_rate_ls = cooling_power_kw / (4.18 * delta_t_coolant)
    flow_rate_lpm = flow_rate_ls * 60

    # Calculate chiller capacity in refrigeration tons
    # 1 ton = 3.517 kW
    chiller_tons = cooling_power_kw / 3.517

    # Add safety factor
    chiller_tons_with_safety = chiller_tons * 1.25

    # Add notes and recommendations
    notes.append(f"Heat removal per shot: {heat_per_shot_kj:.2f} kJ")
    notes.append(f"Total heat removal ({num_cavities} cavities): {total_heat_kj:.2f} kJ/cycle")
    notes.append(f"Cooling power: {cooling_power_kw:.2f} kW")
    notes.append(f"Chiller capacity: {chiller_tons:.2f} tons (with safety: {chiller_tons_with_safety:.2f} tons)")

    # Flow recommendations
    if flow_rate_lpm < 10:
        notes.append("ℹ️ Low flow - ensure adequate turbulent flow in channels")
    else:
        notes.append(f"✓ Flow rate {flow_rate_lpm:.1f} L/min should provide good heat transfer")

    return ChillerSizingResult(
        heat_to_remove_kj=total_heat_kj,
        cooling_power_kw=cooling_power_kw,
        cooling_flow_rate_lpm=flow_rate_lpm,
        recommended_chiller_tons=chiller_tons_with_safety,
        cooling_time_seconds=cooling_time_s,
        notes=notes
    )


def validate_scientific_process(
    material: str,
    shot_weight_g: float,
    cycle_time_s: float,
    screw_diameter_mm: float,
    barrel_capacity_g: Optional[float] = None,
    hydraulic_pressure_bar: Optional[float] = None,
    intensification_ratio: Optional[float] = None,
    melt_temp_c: Optional[float] = None,
    mold_temp_c: Optional[float] = None,
) -> Dict[str, Any]:
    """
    Validate process parameters against scientific molding principles.

    Checks:
    1. Barrel residence time
    2. Shot size vs barrel capacity
    3. Pressure capability
    4. Temperature ranges

    Args:
        material: Material type
        shot_weight_g: Shot weight [g]
        cycle_time_s: Cycle time [seconds]
        screw_diameter_mm: Screw diameter [mm]
        barrel_capacity_g: Known barrel capacity [g]
        hydraulic_pressure_bar: Available hydraulic pressure [bar]
        intensification_ratio: Known intensification ratio
        melt_temp_c: Current melt temperature [°C]
        mold_temp_c: Current mold temperature [°C]

    Returns:
        Validation results with pass/fail for each check
    """
    material = material.upper()
    validations = []
    overall_status = "pass"

    # 1. Check barrel utilization (20-80% recommended)
    if barrel_capacity_g:
        utilization = (shot_weight_g / barrel_capacity_g) * 100
        if utilization < 20:
            validations.append({
                "check": "barrel_utilization",
                "status": "warning",
                "value": f"{utilization:.1f}%",
                "target": "20-80%",
                "message": "Low utilization - risk of material degradation"
            })
            if overall_status == "pass":
                overall_status = "warning"
        elif utilization > 80:
            validations.append({
                "check": "barrel_utilization",
                "status": "warning",
                "value": f"{utilization:.1f}%",
                "target": "20-80%",
                "message": "High utilization - risk of incomplete melting"
            })
            if overall_status == "pass":
                overall_status = "warning"
        else:
            validations.append({
                "check": "barrel_utilization",
                "status": "pass",
                "value": f"{utilization:.1f}%",
                "target": "20-80%",
                "message": "Good barrel utilization"
            })

    # 2. Check residence time
    residence = calculate_barrel_residence_time(
        shot_weight_g=shot_weight_g,
        cycle_time_s=cycle_time_s,
        screw_diameter_mm=screw_diameter_mm,
        material=material
    )

    if not residence.is_acceptable:
        validations.append({
            "check": "residence_time",
            "status": "fail",
            "value": f"{residence.residence_time_minutes:.1f} min",
            "target": f"<{residence.max_recommended_minutes} min",
            "message": "Residence time too long - risk of degradation"
        })
        overall_status = "fail"
    else:
        validations.append({
            "check": "residence_time",
            "status": "pass",
            "value": f"{residence.residence_time_minutes:.1f} min",
            "target": f"<{residence.max_recommended_minutes} min",
            "message": "Residence time acceptable"
        })

    # 3. Check pressure capability
    if hydraulic_pressure_bar and intensification_ratio:
        available_plastic_pressure = hydraulic_pressure_bar * intensification_ratio
        # Most materials need 500-1500 bar plastic pressure
        if available_plastic_pressure < 500:
            validations.append({
                "check": "pressure_capability",
                "status": "warning",
                "value": f"{available_plastic_pressure:.0f} bar",
                "target": ">500 bar",
                "message": "Low plastic pressure capability"
            })
            if overall_status == "pass":
                overall_status = "warning"
        else:
            validations.append({
                "check": "pressure_capability",
                "status": "pass",
                "value": f"{available_plastic_pressure:.0f} bar",
                "target": ">500 bar",
                "message": "Adequate pressure capability"
            })

    # 4. Check temperature against material limits
    if melt_temp_c:
        typical_melt = MATERIAL_MELT_TEMP.get(material, 250)
        tolerance = 30  # ±30°C typical range

        if abs(melt_temp_c - typical_melt) > tolerance:
            validations.append({
                "check": "melt_temperature",
                "status": "warning",
                "value": f"{melt_temp_c}°C",
                "target": f"{typical_melt}±{tolerance}°C",
                "message": f"Melt temperature outside typical range for {material}"
            })
            if overall_status == "pass":
                overall_status = "warning"
        else:
            validations.append({
                "check": "melt_temperature",
                "status": "pass",
                "value": f"{melt_temp_c}°C",
                "target": f"{typical_melt}±{tolerance}°C",
                "message": "Melt temperature within range"
            })

    return {
        "overall_status": overall_status,
        "material": material,
        "validations": validations,
        "recommendations": _generate_recommendations(validations),
        "scientific_molding_compliance": overall_status == "pass"
    }


def _generate_recommendations(validations: List[Dict]) -> List[str]:
    """Generate recommendations based on validation results."""
    recommendations = []

    for v in validations:
        if v["status"] == "fail":
            if v["check"] == "residence_time":
                recommendations.append("Reduce cycle time or use smaller barrel")
                recommendations.append("Consider increasing shot size (multi-cavity)")
            elif v["check"] == "barrel_utilization":
                if "Low" in v.get("message", ""):
                    recommendations.append("Consider smaller machine or larger mold")
                else:
                    recommendations.append("Consider larger machine")
        elif v["status"] == "warning":
            if v["check"] == "pressure_capability":
                recommendations.append("May need higher clamping force for thick walls or filled materials")
            elif v["check"] == "melt_temperature":
                recommendations.append("Verify material data sheet for recommended processing range")

    if not recommendations:
        recommendations.append("Process parameters meet scientific molding guidelines")

    return recommendations


# =============================================================================
# EXPORTS
# =============================================================================

__all__ = [
    # Data classes
    "IntensificationRatioResult",
    "DryerSizingResult",
    "ScrewWearResult",
    "BarrelResidenceTimeResult",
    "ChillerSizingResult",
    # Functions
    "calculate_intensification_ratio",
    "calculate_dryer_sizing",
    "calculate_screw_wear",
    "calculate_barrel_residence_time",
    "calculate_chiller_requirements",
    "validate_scientific_process",
    # Data
    "MATERIAL_SPECIFIC_HEAT",
    "MATERIAL_DRYING_TIME",
    "MATERIAL_MAX_RESIDENCE_TIME",
    "MATERIAL_MELT_TEMP",
    "MATERIAL_EJECT_TEMP",
    "MATERIAL_DENSITY",
]
