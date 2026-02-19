"""
Injection Velocity Profile Designer Module

Based on scientific molding methodology for multi-point velocity profiles.
Includes:
- Velocity zone recommendations by material
- Profile segment calculation
- Shear rate validation
- Defect-based profile adjustments
- Machine-specific translations

Reference: knowledge_base/dodatki/01-04 documentation
"""

import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class VelocityZone(Enum):
    """Injection velocity zones."""
    GATE = "gate"           # Gate passage zone (30-50%)
    BODY = "body"           # Main body fill (60-100%)
    RIBS = "ribs"           # Ribs and details (40-60%)
    END = "end"             # End of fill (15-40%)
    VP_TRANSITION = "vp"    # V/P switchover (10-30%)


class ProfileType(Enum):
    """Profile type recommendation."""
    CONSTANT = "constant"           # Single speed - 90% of parts
    SLOW_FAST = "slow_fast"         # Slow start, fast finish
    FAST_SLOW = "fast_slow"         # Fast start, slow finish
    MULTI_STAGE = "multi_stage"     # 3-10 segments
    SPECIALIZED = "specialized"     # Complex geometries


@dataclass
class VelocityZoneData:
    """Data for a velocity zone."""
    zone: VelocityZone
    speed_percent_min: float
    speed_percent_max: float
    speed_percent_recommended: float
    notes: str


@dataclass
class MaterialVelocitySpec:
    """Material-specific velocity specifications."""
    material: str
    shear_rate_limit: float  # 1/s
    recommended_speed_range: tuple[float, float]  # mm/s
    zone_modifiers: dict[VelocityZone, float]  # multipliers
    notes: str


@dataclass
class ProfileSegment:
    """Single segment of velocity profile."""
    segment_number: int
    position_start_mm: float
    position_end_mm: float
    velocity_mm_s: float
    velocity_percent: float
    zone: VelocityZone
    notes: str = ""


@dataclass
class VelocityProfile:
    """Complete velocity profile."""
    material: str
    screw_diameter_mm: float
    max_velocity_mm_s: float
    segments: list[ProfileSegment]
    profile_type: ProfileType
    total_stroke_mm: float
    recommendations: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


@dataclass
class ShearRateResult:
    """Shear rate calculation result."""
    shear_rate: float  # 1/s
    is_within_limit: bool
    limit: float
    margin_percent: float
    recommendation: str


@dataclass
class FlowRateResult:
    """Flow rate calculation result."""
    volumetric_flow_cm3_s: float
    mass_flow_g_s: float
    fill_time_s: float


# =============================================================================
# VELOCITY ZONE TABLES
# =============================================================================

VELOCITY_ZONES: dict[VelocityZone, VelocityZoneData] = {
    VelocityZone.GATE: VelocityZoneData(
        zone=VelocityZone.GATE,
        speed_percent_min=30,
        speed_percent_max=50,
        speed_percent_recommended=40,
        notes="Wolne przejście przez przewężkę - zapobiega jetting"
    ),
    VelocityZone.BODY: VelocityZoneData(
        zone=VelocityZone.BODY,
        speed_percent_min=60,
        speed_percent_max=100,
        speed_percent_recommended=80,
        notes="Szybkie wypełnienie głównej części - zapobiega hesitation marks"
    ),
    VelocityZone.RIBS: VelocityZoneData(
        zone=VelocityZone.RIBS,
        speed_percent_min=40,
        speed_percent_max=60,
        speed_percent_recommended=50,
        notes="Średnia prędkość dla żeber i detali"
    ),
    VelocityZone.END: VelocityZoneData(
        zone=VelocityZone.END,
        speed_percent_min=15,
        speed_percent_max=40,
        speed_percent_recommended=25,
        notes="Wolne zakończenie - zapobiega burn marks i flash"
    ),
    VelocityZone.VP_TRANSITION: VelocityZoneData(
        zone=VelocityZone.VP_TRANSITION,
        speed_percent_min=10,
        speed_percent_max=30,
        speed_percent_recommended=20,
        notes="Płynne przejście do fazy docisku"
    ),
}


# =============================================================================
# MATERIAL SHEAR RATE LIMITS & VELOCITY SPECS
# =============================================================================

MATERIAL_VELOCITY_SPECS: dict[str, MaterialVelocitySpec] = {
    # Standard Amorphous
    "PS": MaterialVelocitySpec(
        material="PS",
        shear_rate_limit=40000,
        recommended_speed_range=(50, 150),
        zone_modifiers={
            VelocityZone.GATE: 0.4,
            VelocityZone.BODY: 1.0,
            VelocityZone.RIBS: 0.6,
            VelocityZone.END: 0.3,
            VelocityZone.VP_TRANSITION: 0.2
        },
        notes="Dobre właściwości płynięcia, stabilny proces"
    ),
    "ABS": MaterialVelocitySpec(
        material="ABS",
        shear_rate_limit=40000,
        recommended_speed_range=(30, 100),
        zone_modifiers={
            VelocityZone.GATE: 0.4,
            VelocityZone.BODY: 0.9,
            VelocityZone.RIBS: 0.5,
            VelocityZone.END: 0.25,
            VelocityZone.VP_TRANSITION: 0.2
        },
        notes="Unikać wysokich prędkości - ryzyko spalenizn"
    ),
    "SAN": MaterialVelocitySpec(
        material="SAN",
        shear_rate_limit=35000,
        recommended_speed_range=(30, 80),
        zone_modifiers={
            VelocityZone.GATE: 0.35,
            VelocityZone.BODY: 0.85,
            VelocityZone.RIBS: 0.5,
            VelocityZone.END: 0.25,
            VelocityZone.VP_TRANSITION: 0.2
        },
        notes="Wrażliwy na ścinanie, wolniejsze prędkości"
    ),
    "PMMA": MaterialVelocitySpec(
        material="PMMA",
        shear_rate_limit=25000,
        recommended_speed_range=(20, 60),
        zone_modifiers={
            VelocityZone.GATE: 0.35,
            VelocityZone.BODY: 0.75,
            VelocityZone.RIBS: 0.45,
            VelocityZone.END: 0.2,
            VelocityZone.VP_TRANSITION: 0.15
        },
        notes="Niski limit shear rate - wolne prędkości"
    ),
    "PC": MaterialVelocitySpec(
        material="PC",
        shear_rate_limit=20000,
        recommended_speed_range=(20, 80),
        zone_modifiers={
            VelocityZone.GATE: 0.4,
            VelocityZone.BODY: 0.85,
            VelocityZone.RIBS: 0.5,
            VelocityZone.END: 0.25,
            VelocityZone.VP_TRANSITION: 0.2
        },
        notes="Wysoka lepkość, umiarkowane prędkości"
    ),
    "PC_ABS": MaterialVelocitySpec(
        material="PC_ABS",
        shear_rate_limit=25000,
        recommended_speed_range=(25, 90),
        zone_modifiers={
            VelocityZone.GATE: 0.4,
            VelocityZone.BODY: 0.9,
            VelocityZone.RIBS: 0.5,
            VelocityZone.END: 0.25,
            VelocityZone.VP_TRANSITION: 0.2
        },
        notes="Blend - średnie właściwości"
    ),

    # Crystalline
    "PP": MaterialVelocitySpec(
        material="PP",
        shear_rate_limit=100000,
        recommended_speed_range=(50, 200),
        zone_modifiers={
            VelocityZone.GATE: 0.5,
            VelocityZone.BODY: 1.0,
            VelocityZone.RIBS: 0.6,
            VelocityZone.END: 0.3,
            VelocityZone.VP_TRANSITION: 0.2
        },
        notes="Wysoki limit shear rate, szybkie prędkości możliwe"
    ),
    "PE_HD": MaterialVelocitySpec(
        material="PE_HD",
        shear_rate_limit=100000,
        recommended_speed_range=(50, 200),
        zone_modifiers={
            VelocityZone.GATE: 0.5,
            VelocityZone.BODY: 1.0,
            VelocityZone.RIBS: 0.6,
            VelocityZone.END: 0.3,
            VelocityZone.VP_TRANSITION: 0.2
        },
        notes="Wysoki limit shear rate, stabilny proces"
    ),
    "PE_LD": MaterialVelocitySpec(
        material="PE_LD",
        shear_rate_limit=100000,
        recommended_speed_range=(50, 180),
        zone_modifiers={
            VelocityZone.GATE: 0.45,
            VelocityZone.BODY: 0.95,
            VelocityZone.RIBS: 0.55,
            VelocityZone.END: 0.28,
            VelocityZone.VP_TRANSITION: 0.18
        },
        notes="Elastyczny materiał"
    ),
    "POM": MaterialVelocitySpec(
        material="POM",
        shear_rate_limit=40000,
        recommended_speed_range=(40, 120),
        zone_modifiers={
            VelocityZone.GATE: 0.45,
            VelocityZone.BODY: 0.95,
            VelocityZone.RIBS: 0.55,
            VelocityZone.END: 0.28,
            VelocityZone.VP_TRANSITION: 0.2
        },
        notes="Wrażliwy na degradację termiczną"
    ),

    # Engineering
    "PA6": MaterialVelocitySpec(
        material="PA6",
        shear_rate_limit=60000,
        recommended_speed_range=(40, 150),
        zone_modifiers={
            VelocityZone.GATE: 0.45,
            VelocityZone.BODY: 1.0,
            VelocityZone.RIBS: 0.6,
            VelocityZone.END: 0.3,
            VelocityZone.VP_TRANSITION: 0.2
        },
        notes="Niska lepkość, szybkie prędkości"
    ),
    "PA66": MaterialVelocitySpec(
        material="PA66",
        shear_rate_limit=50000,
        recommended_speed_range=(40, 140),
        zone_modifiers={
            VelocityZone.GATE: 0.45,
            VelocityZone.BODY: 0.95,
            VelocityZone.RIBS: 0.55,
            VelocityZone.END: 0.28,
            VelocityZone.VP_TRANSITION: 0.2
        },
        notes="Szybkie krzepnięcie, szybkie wtryskiwanie"
    ),
    "PA6_GF30": MaterialVelocitySpec(
        material="PA6_GF30",
        shear_rate_limit=40000,
        recommended_speed_range=(30, 100),
        zone_modifiers={
            VelocityZone.GATE: 0.4,
            VelocityZone.BODY: 0.85,
            VelocityZone.RIBS: 0.5,
            VelocityZone.END: 0.25,
            VelocityZone.VP_TRANSITION: 0.18
        },
        notes="Wzmocniony - niższe prędkości, ochrona włókien"
    ),
    "PA66_GF30": MaterialVelocitySpec(
        material="PA66_GF30",
        shear_rate_limit=35000,
        recommended_speed_range=(25, 90),
        zone_modifiers={
            VelocityZone.GATE: 0.38,
            VelocityZone.BODY: 0.8,
            VelocityZone.RIBS: 0.48,
            VelocityZone.END: 0.22,
            VelocityZone.VP_TRANSITION: 0.15
        },
        notes="Wzmocniony GF30 - wolniejsze dla ochrony włókien"
    ),
    "PBT": MaterialVelocitySpec(
        material="PBT",
        shear_rate_limit=50000,
        recommended_speed_range=(40, 130),
        zone_modifiers={
            VelocityZone.GATE: 0.45,
            VelocityZone.BODY: 0.95,
            VelocityZone.RIBS: 0.55,
            VelocityZone.END: 0.28,
            VelocityZone.VP_TRANSITION: 0.2
        },
        notes="Szybkie krzepnięcie, umiarkowane prędkości"
    ),
    "PET": MaterialVelocitySpec(
        material="PET",
        shear_rate_limit=40000,
        recommended_speed_range=(50, 200),
        zone_modifiers={
            VelocityZone.GATE: 0.5,
            VelocityZone.BODY: 1.0,
            VelocityZone.RIBS: 0.6,
            VelocityZone.END: 0.3,
            VelocityZone.VP_TRANSITION: 0.2
        },
        notes="Bardzo szybkie wtryskiwanie dla preform"
    ),

    # TPE
    "TPE": MaterialVelocitySpec(
        material="TPE",
        shear_rate_limit=20000,
        recommended_speed_range=(10, 50),
        zone_modifiers={
            VelocityZone.GATE: 0.35,
            VelocityZone.BODY: 0.7,
            VelocityZone.RIBS: 0.45,
            VelocityZone.END: 0.2,
            VelocityZone.VP_TRANSITION: 0.15
        },
        notes="Bardzo wolne prędkości - wrażliwy na ścinanie"
    ),
    "TPU": MaterialVelocitySpec(
        material="TPU",
        shear_rate_limit=15000,
        recommended_speed_range=(10, 40),
        zone_modifiers={
            VelocityZone.GATE: 0.3,
            VelocityZone.BODY: 0.65,
            VelocityZone.RIBS: 0.4,
            VelocityZone.END: 0.18,
            VelocityZone.VP_TRANSITION: 0.12
        },
        notes="Najwolniejsze prędkości - bardzo wrażliwy"
    ),
}


# =============================================================================
# PROFILE TYPE DECISION CRITERIA
# =============================================================================

@dataclass
class ProfileDecisionCriteria:
    """Criteria for profile type decision."""
    wall_thickness_mm: float
    flow_length_mm: float
    has_ribs: bool = False
    has_bosses: bool = False
    has_thin_sections: bool = False
    has_thick_sections: bool = False
    surface_quality_critical: bool = False
    is_optical: bool = False


def decide_profile_type(
    material: str,
    criteria: ProfileDecisionCriteria
) -> tuple[ProfileType, str]:
    """
    Decide which profile type to use based on part geometry.

    Based on 03_profil_wolno_szybko_vs_staly.md:
    "90% of cases need only constant speed"
    """
    reasons = []

    # Check for specialized requirements
    if criteria.is_optical:
        return ProfileType.MULTI_STAGE, "Część optyczna - wymaga wielostopniowego profilu"

    if criteria.has_thin_sections and criteria.has_thick_sections:
        reasons.append("Zmienne grubości ścianek")

    if criteria.has_ribs and criteria.surface_quality_critical:
        reasons.append("Żebra + krytyczna jakość powierzchni")

    # Wall thickness ratio
    if criteria.flow_length_mm / criteria.wall_thickness_mm > 150:
        reasons.append("Wysoki stosunek drogi płynięcia do grubości (>150)")

    # Material specific
    material_spec = MATERIAL_VELOCITY_SPECS.get(material.upper())
    if material_spec and material_spec.shear_rate_limit < 25000:
        reasons.append(f"Niski limit shear rate ({material})")

    # Decision
    if len(reasons) >= 2:
        return ProfileType.MULTI_STAGE, "; ".join(reasons)
    elif len(reasons) == 1:
        return ProfileType.SLOW_FAST, reasons[0]
    else:
        return ProfileType.CONSTANT, "Standardowa geometria - profil stały wystarczający"


# =============================================================================
# CALCULATION FUNCTIONS
# =============================================================================

def calculate_volumetric_flow_rate(
    screw_diameter_mm: float,
    velocity_mm_s: float
) -> float:
    """
    Calculate volumetric flow rate.

    Formula: Q = π × (D/2)² × v / 1000
    Returns: cm³/s
    """
    radius_mm = screw_diameter_mm / 2
    area_mm2 = math.pi * radius_mm ** 2
    flow_mm3_s = area_mm2 * velocity_mm_s
    flow_cm3_s = flow_mm3_s / 1000
    return flow_cm3_s


def calculate_shear_rate_gate(
    volumetric_flow_cm3_s: float,
    gate_width_mm: float,
    gate_height_mm: float
) -> float:
    """
    Calculate shear rate in gate (rectangular).

    Formula: γ̇ = (6 × Q) / (W × H²)
    where Q in mm³/s

    Returns: 1/s
    """
    q_mm3_s = volumetric_flow_cm3_s * 1000
    shear_rate = (6 * q_mm3_s) / (gate_width_mm * gate_height_mm ** 2)
    return shear_rate


def calculate_shear_rate_circular(
    volumetric_flow_cm3_s: float,
    diameter_mm: float
) -> float:
    """
    Calculate shear rate in circular gate/runner.

    Formula: γ̇ = (32 × Q) / (π × D³)

    Returns: 1/s
    """
    q_mm3_s = volumetric_flow_cm3_s * 1000
    shear_rate = (32 * q_mm3_s) / (math.pi * diameter_mm ** 3)
    return shear_rate


def validate_shear_rate(
    material: str,
    shear_rate: float
) -> ShearRateResult:
    """
    Validate shear rate against material limit.
    """
    material_upper = material.upper().replace("-", "_")
    spec = MATERIAL_VELOCITY_SPECS.get(material_upper)

    if not spec:
        return ShearRateResult(
            shear_rate=shear_rate,
            is_within_limit=True,
            limit=40000,  # default
            margin_percent=0,
            recommendation="Nieznany materiał - przyjęto domyślny limit 40000 1/s"
        )

    limit = spec.shear_rate_limit
    margin = ((limit - shear_rate) / limit) * 100

    if shear_rate > limit:
        return ShearRateResult(
            shear_rate=shear_rate,
            is_within_limit=False,
            limit=limit,
            margin_percent=margin,
            recommendation=f"⚠️ PRZEKROCZONY LIMIT! Zmniejsz prędkość o {abs(margin):.1f}%"
        )
    elif margin < 10:
        return ShearRateResult(
            shear_rate=shear_rate,
            is_within_limit=True,
            limit=limit,
            margin_percent=margin,
            recommendation=f"⚡ Blisko limitu ({margin:.1f}% marginesu) - rozważ redukcję prędkości"
        )
    else:
        return ShearRateResult(
            shear_rate=shear_rate,
            is_within_limit=True,
            limit=limit,
            margin_percent=margin,
            recommendation=f"✅ OK - {margin:.1f}% marginesu do limitu"
        )


def calculate_fill_time(
    shot_volume_cm3: float,
    volumetric_flow_cm3_s: float
) -> float:
    """
    Calculate estimated fill time.

    Formula: t = V / Q
    Returns: seconds
    """
    return shot_volume_cm3 / volumetric_flow_cm3_s


def calculate_freeze_time(
    wall_thickness_mm: float,
    thermal_diffusivity_mm2_s: float = 0.1  # typical for most plastics
) -> float:
    """
    Calculate freeze time for thin wall.

    Formula: t_freeze = h² / (π² × α)
    Returns: seconds
    """
    return (wall_thickness_mm ** 2) / (math.pi ** 2 * thermal_diffusivity_mm2_s)


# =============================================================================
# PROFILE GENERATION
# =============================================================================

def generate_base_profile(
    material: str,
    screw_diameter_mm: float,
    stroke_mm: float,
    max_velocity_mm_s: float,
    criteria: Optional[ProfileDecisionCriteria] = None
) -> VelocityProfile:
    """
    Generate a base velocity profile for given material and parameters.

    Args:
        material: Material type (e.g., "PA66_GF30")
        screw_diameter_mm: Screw diameter in mm
        stroke_mm: Injection stroke in mm
        max_velocity_mm_s: Maximum injection velocity in mm/s
        criteria: Optional part geometry criteria

    Returns:
        VelocityProfile with segments and recommendations
    """
    material_upper = material.upper().replace("-", "_")
    spec = MATERIAL_VELOCITY_SPECS.get(material_upper)

    if not spec:
        # Use default ABS-like specs
        spec = MATERIAL_VELOCITY_SPECS["ABS"]

    # Decide profile type
    if criteria:
        profile_type, reason = decide_profile_type(material, criteria)
    else:
        profile_type = ProfileType.SLOW_FAST
        reason = "Domyślny profil slow-fast (bez danych o geometrii)"

    segments: list[ProfileSegment] = []
    recommendations: list[str] = []
    warnings: list[str] = []

    # Calculate positions
    cushion_mm = 5.0  # typical cushion
    effective_stroke = stroke_mm - cushion_mm

    if profile_type == ProfileType.CONSTANT:
        # Single speed profile
        optimal_velocity = max_velocity_mm_s * 0.8  # 80% of max
        segments.append(ProfileSegment(
            segment_number=1,
            position_start_mm=stroke_mm,
            position_end_mm=cushion_mm,
            velocity_mm_s=optimal_velocity,
            velocity_percent=80.0,
            zone=VelocityZone.BODY,
            notes="Stała prędkość"
        ))
        recommendations.append("Profil stały - optymalne dla standardowych części")

    elif profile_type == ProfileType.SLOW_FAST:
        # 3-segment slow-fast profile
        gate_zone = effective_stroke * 0.1  # 10% for gate
        main_zone = effective_stroke * 0.8  # 80% for body
        end_zone = effective_stroke * 0.1   # 10% for end

        # Segment 1: Gate (slow)
        gate_velocity = max_velocity_mm_s * spec.zone_modifiers[VelocityZone.GATE]
        segments.append(ProfileSegment(
            segment_number=1,
            position_start_mm=stroke_mm,
            position_end_mm=stroke_mm - gate_zone,
            velocity_mm_s=gate_velocity,
            velocity_percent=spec.zone_modifiers[VelocityZone.GATE] * 100,
            zone=VelocityZone.GATE,
            notes="Wolne przejście przez przewężkę"
        ))

        # Segment 2: Body (fast)
        body_velocity = max_velocity_mm_s * spec.zone_modifiers[VelocityZone.BODY]
        segments.append(ProfileSegment(
            segment_number=2,
            position_start_mm=stroke_mm - gate_zone,
            position_end_mm=stroke_mm - gate_zone - main_zone,
            velocity_mm_s=body_velocity,
            velocity_percent=spec.zone_modifiers[VelocityZone.BODY] * 100,
            zone=VelocityZone.BODY,
            notes="Szybkie wypełnienie"
        ))

        # Segment 3: End (slow)
        end_velocity = max_velocity_mm_s * spec.zone_modifiers[VelocityZone.END]
        segments.append(ProfileSegment(
            segment_number=3,
            position_start_mm=stroke_mm - gate_zone - main_zone,
            position_end_mm=cushion_mm,
            velocity_mm_s=end_velocity,
            velocity_percent=spec.zone_modifiers[VelocityZone.END] * 100,
            zone=VelocityZone.END,
            notes="Wolne zakończenie"
        ))

        recommendations.append("Profil slow-fast - wolny start, szybkie wypełnienie, wolne zakończenie")

    elif profile_type == ProfileType.MULTI_STAGE:
        # 5-segment profile for complex parts
        gate_zone = effective_stroke * 0.08
        body1_zone = effective_stroke * 0.35
        ribs_zone = effective_stroke * 0.22
        body2_zone = effective_stroke * 0.25
        end_zone = effective_stroke * 0.10

        # Segment 1: Gate
        segments.append(ProfileSegment(
            segment_number=1,
            position_start_mm=stroke_mm,
            position_end_mm=stroke_mm - gate_zone,
            velocity_mm_s=max_velocity_mm_s * spec.zone_modifiers[VelocityZone.GATE],
            velocity_percent=spec.zone_modifiers[VelocityZone.GATE] * 100,
            zone=VelocityZone.GATE,
            notes="Przejście przez przewężkę"
        ))

        # Segment 2: Body 1
        segments.append(ProfileSegment(
            segment_number=2,
            position_start_mm=stroke_mm - gate_zone,
            position_end_mm=stroke_mm - gate_zone - body1_zone,
            velocity_mm_s=max_velocity_mm_s * spec.zone_modifiers[VelocityZone.BODY],
            velocity_percent=spec.zone_modifiers[VelocityZone.BODY] * 100,
            zone=VelocityZone.BODY,
            notes="Wypełnienie główne"
        ))

        # Segment 3: Ribs
        segments.append(ProfileSegment(
            segment_number=3,
            position_start_mm=stroke_mm - gate_zone - body1_zone,
            position_end_mm=stroke_mm - gate_zone - body1_zone - ribs_zone,
            velocity_mm_s=max_velocity_mm_s * spec.zone_modifiers[VelocityZone.RIBS],
            velocity_percent=spec.zone_modifiers[VelocityZone.RIBS] * 100,
            zone=VelocityZone.RIBS,
            notes="Wypełnienie żeber i detali"
        ))

        # Segment 4: Body 2
        segments.append(ProfileSegment(
            segment_number=4,
            position_start_mm=stroke_mm - gate_zone - body1_zone - ribs_zone,
            position_end_mm=stroke_mm - gate_zone - body1_zone - ribs_zone - body2_zone,
            velocity_mm_s=max_velocity_mm_s * spec.zone_modifiers[VelocityZone.BODY] * 0.9,
            velocity_percent=spec.zone_modifiers[VelocityZone.BODY] * 90,
            zone=VelocityZone.BODY,
            notes="Kontynuacja wypełnienia"
        ))

        # Segment 5: End
        segments.append(ProfileSegment(
            segment_number=5,
            position_start_mm=stroke_mm - gate_zone - body1_zone - ribs_zone - body2_zone,
            position_end_mm=cushion_mm,
            velocity_mm_s=max_velocity_mm_s * spec.zone_modifiers[VelocityZone.END],
            velocity_percent=spec.zone_modifiers[VelocityZone.END] * 100,
            zone=VelocityZone.END,
            notes="Zakończenie wypełnienia"
        ))

        recommendations.append("Profil wielostopniowy - 5 segmentów dla złożonej geometrii")

    else:
        # Default to slow-fast
        return generate_base_profile(
            material, screw_diameter_mm, stroke_mm, max_velocity_mm_s, None
        )

    # Add material-specific recommendations
    recommendations.append(f"Limit shear rate dla {material}: {spec.shear_rate_limit:,} 1/s")
    recommendations.append(f"Zalecany zakres prędkości: {spec.recommended_speed_range[0]}-{spec.recommended_speed_range[1]} mm/s")

    # Validate velocities
    for seg in segments:
        if seg.velocity_mm_s > max_velocity_mm_s:
            warnings.append(f"Segment {seg.segment_number}: prędkość przekracza maksimum maszyny")

    return VelocityProfile(
        material=material,
        screw_diameter_mm=screw_diameter_mm,
        max_velocity_mm_s=max_velocity_mm_s,
        segments=segments,
        profile_type=profile_type,
        total_stroke_mm=stroke_mm,
        recommendations=recommendations,
        warnings=warnings
    )


# =============================================================================
# DEFECT-BASED PROFILE ADJUSTMENTS
# =============================================================================

DEFECT_PROFILE_ADJUSTMENTS: dict[str, dict] = {
    "jetting": {
        "zone": VelocityZone.GATE,
        "action": "reduce",
        "factor": 0.7,
        "description": "Zmniejsz prędkość w strefie przewężki o 30%",
        "explanation": "Jetting powstaje gdy strumień tworzywa 'wstrzykuje' się zbyt szybko"
    },
    "burn_marks": {
        "zone": VelocityZone.END,
        "action": "reduce",
        "factor": 0.5,
        "description": "Zmniejsz prędkość końcową o 50%",
        "explanation": "Spalenizny powstają gdy powietrze nie zdąży ujść - wolniejsze zakończenie"
    },
    "short_shot": {
        "zone": VelocityZone.BODY,
        "action": "increase",
        "factor": 1.2,
        "description": "Zwiększ prędkość główną o 20%",
        "explanation": "Niedolew może wynikać z zamrożenia - szybsze wypełnienie"
    },
    "flow_marks": {
        "zone": VelocityZone.GATE,
        "action": "increase",
        "factor": 1.3,
        "description": "Zwiększ prędkość startową o 30%",
        "explanation": "Ślady płynięcia - szybsze przejście przez przewężkę"
    },
    "gate_blush": {
        "zone": VelocityZone.GATE,
        "action": "reduce",
        "factor": 0.6,
        "description": "Zmniejsz prędkość przy przewężce o 40%",
        "explanation": "Zamglenie przy przewężce - zbyt wysokie ścinanie"
    },
    "weld_lines": {
        "zone": VelocityZone.BODY,
        "action": "increase",
        "factor": 1.15,
        "description": "Zwiększ prędkość główną o 15%",
        "explanation": "Linie łączenia - wyższa temperatura frontu stopu"
    },
    "hesitation_marks": {
        "zone": VelocityZone.RIBS,
        "action": "increase",
        "factor": 1.25,
        "description": "Zwiększ prędkość w strefie żeber o 25%",
        "explanation": "Ślady zatrzymania - szybsze wypełnienie cienkich sekcji"
    },
    "silver_streaks": {
        "zone": VelocityZone.GATE,
        "action": "reduce",
        "factor": 0.7,
        "description": "Zmniejsz prędkość startową o 30%",
        "explanation": "Smugi srebrne - redukcja ścinania, sprawdź suszenie"
    },
    "warpage": {
        "zone": VelocityZone.BODY,
        "action": "balance",
        "factor": 1.0,
        "description": "Wyrównaj profil prędkości",
        "explanation": "Odkształcenia - równomierny profil dla jednorodnego wypełnienia"
    },
}


def get_profile_adjustment_for_defect(
    defect: str,
    current_profile: VelocityProfile
) -> tuple[VelocityProfile, str]:
    """
    Get recommended profile adjustment for a defect.

    Returns:
        Tuple of (adjusted_profile, explanation)
    """
    defect_lower = defect.lower().replace(" ", "_").replace("-", "_")
    adjustment = DEFECT_PROFILE_ADJUSTMENTS.get(defect_lower)

    if not adjustment:
        return current_profile, f"Brak rekomendacji profilu dla wady: {defect}"

    # Create adjusted profile
    new_segments = []
    for seg in current_profile.segments:
        if seg.zone == adjustment["zone"]:
            new_velocity = seg.velocity_mm_s * adjustment["factor"]
            new_percent = seg.velocity_percent * adjustment["factor"]
            new_segments.append(ProfileSegment(
                segment_number=seg.segment_number,
                position_start_mm=seg.position_start_mm,
                position_end_mm=seg.position_end_mm,
                velocity_mm_s=new_velocity,
                velocity_percent=new_percent,
                zone=seg.zone,
                notes=f"{seg.notes} [SKORYGOWANO: {adjustment['description']}]"
            ))
        else:
            new_segments.append(seg)

    adjusted_profile = VelocityProfile(
        material=current_profile.material,
        screw_diameter_mm=current_profile.screw_diameter_mm,
        max_velocity_mm_s=current_profile.max_velocity_mm_s,
        segments=new_segments,
        profile_type=current_profile.profile_type,
        total_stroke_mm=current_profile.total_stroke_mm,
        recommendations=current_profile.recommendations + [adjustment["description"]],
        warnings=current_profile.warnings
    )

    return adjusted_profile, adjustment["explanation"]


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def get_velocity_zones() -> dict[str, VelocityZoneData]:
    """Get all velocity zone definitions."""
    return {zone.value: data for zone, data in VELOCITY_ZONES.items()}


def get_material_velocity_spec(material: str) -> Optional[MaterialVelocitySpec]:
    """Get velocity specification for material."""
    return MATERIAL_VELOCITY_SPECS.get(material.upper().replace("-", "_"))


def list_supported_materials() -> list[str]:
    """List all materials with velocity specifications."""
    return list(MATERIAL_VELOCITY_SPECS.keys())


def get_defect_adjustments() -> dict[str, dict]:
    """Get all defect-based profile adjustments."""
    return DEFECT_PROFILE_ADJUSTMENTS


def profile_to_dict(profile: VelocityProfile) -> dict:
    """Convert profile to dictionary for API response."""
    return {
        "material": profile.material,
        "screw_diameter_mm": profile.screw_diameter_mm,
        "max_velocity_mm_s": profile.max_velocity_mm_s,
        "profile_type": profile.profile_type.value,
        "total_stroke_mm": profile.total_stroke_mm,
        "segments": [
            {
                "segment_number": s.segment_number,
                "position_start_mm": s.position_start_mm,
                "position_end_mm": s.position_end_mm,
                "velocity_mm_s": round(s.velocity_mm_s, 1),
                "velocity_percent": round(s.velocity_percent, 1),
                "zone": s.zone.value,
                "notes": s.notes
            }
            for s in profile.segments
        ],
        "recommendations": profile.recommendations,
        "warnings": profile.warnings
    }
