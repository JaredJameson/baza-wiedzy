"""
Mold Layout Design.

Mold opening direction, parting design, cavity layout, and material selection.
Source: Injection Mold Design Engineering, Chapter 4

Key design decisions:
- Mold opening direction (Rule 4.1)
- Parting line and plane (Rules 4.2-4.4)
- Insert sizing (Rule 4.5)
- Cavity layout (Rule 4.6)
- Mold base sizing (Rule 4.7)
- Machine compatibility (Rule 4.8)
- Material selection (Rule 4.9, Tables 4.1-4.2)
"""

import math
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum


# =============================================================================
# ENUMS AND CONSTANTS
# =============================================================================

class CavityLayout(str, Enum):
    """Cavity layout patterns."""
    LINE = "line"  # Poor - high aspect ratio
    GRID = "grid"  # Best - compact and balanced
    CIRCULAR = "circular"  # Good for ≤8 cavities
    HYBRID = "hybrid"  # Special cases


class ProductionVolume(str, Enum):
    """Production volume classification."""
    LOW = "low"  # <10,000 cycles
    MODERATE = "moderate"  # 10k-1M cycles
    HIGH = "high"  # >1M cycles


class ApplicationType(str, Enum):
    """Application type for material selection."""
    NONABRASIVE_LOW_PRESSURE = "nonabrasive_low_pressure"
    SLIGHTLY_ABRASIVE = "slightly_abrasive"
    HIGHLY_ABRASIVE = "highly_abrasive"
    HIGH_PRESSURE = "high_pressure"
    CORROSIVE = "corrosive"


# =============================================================================
# MOLD MATERIAL SELECTION (Table 4.1)
# =============================================================================

MOLD_MATERIAL_RECOMMENDATIONS: Dict[str, Dict[str, List[str]]] = {
    "nonabrasive_low_pressure": {
        "low": ["Al alloys"],
        "moderate": ["Al alloys", "Cu alloys"],
        "high": ["Cu alloys", "P20", "SS420"],
    },
    "slightly_abrasive": {
        "low": ["Al alloys", "Cu alloys", "1045"],
        "moderate": ["Cu alloys", "P20", "4140", "S7"],
        "high": ["SS420", "S7", "D2", "A6"],
    },
    "highly_abrasive": {
        "low": ["P20", "S7"],
        "moderate": ["D2", "A6", "H13"],
        "high": ["H13"],
    },
    "high_pressure": {
        "low": ["1045", "4140", "P20"],
        "moderate": ["P20", "S7"],
        "high": ["D2", "A6"],
    },
    "corrosive": {
        "low": ["P20", "SS420"],
        "moderate": ["SS420"],
        "high": ["SS420"],
    },
}


# =============================================================================
# SURFACE TREATMENTS (Table 4.2)
# =============================================================================

@dataclass
class SurfaceTreatment:
    """Surface treatment properties."""
    name: str
    temperature_c: Optional[float]
    thickness: str
    hardness_rc: float
    friction_coeff: Optional[float]
    purpose: str


SURFACE_TREATMENTS: Dict[str, SurfaceTreatment] = {
    "diamond_chrome": SurfaceTreatment(
        "Diamond Chrome Plating", 60, "50 µm", 85, 0.15,
        "Super hard low-friction coating"
    ),
    "hard_chrome": SurfaceTreatment(
        "Hard Chrome Plating", 70, "up to 0.5 mm", 72, 0.20,
        "Hard coating, can be thickened for repair"
    ),
    "nickel_boron": SurfaceTreatment(
        "Nickel-Boron Nitriding", 600, "10 µm", 67, 0.05,
        "Very low friction, thin layer"
    ),
    "electroless_nickel": SurfaceTreatment(
        "Electroless Nickel", 80, "50 µm", 62, 0.40,
        "Lower cost alternative to chrome"
    ),
    "nickel_ptfe": SurfaceTreatment(
        "Nickel-PTFE", None, "varies", 45, 0.10,
        "Excellent release for deep ribs, low draft"
    ),
    "carburizing": SurfaceTreatment(
        "Carburizing (Case Hardening)", 900, "up to 6 mm depth", 60, None,
        "Case harden low carbon steels"
    ),
    "pvd_tin": SurfaceTreatment(
        "PVD Titanium Nitride", 500, "5 µm", 70, 0.10,
        "Very thin, very hard coating"
    ),
    "trd_sic": SurfaceTreatment(
        "TRD Silicon Carbide", None, "5 µm", 70, 0.10,
        "Very hard, high temperature process"
    ),
    "anodizing": SurfaceTreatment(
        "Aluminum Anodizing", None, "50 µm", 65, None,
        "For aluminum molds only"
    ),
}


# =============================================================================
# STANDARD MOLD BASE SIZES
# =============================================================================

STANDARD_MOLD_BASE_SIZES_MM = [
    200, 250, 300, 350, 400, 450, 500,
    550, 600, 650, 700, 750, 800,
    850, 900, 950, 1000
]

# Cooling line diameters
COOLING_LINE_DIAMETERS_MM = {
    "small": 4.76,   # 3/16 inch
    "medium": 9.53,  # 3/8 inch
    "large": 15.88,  # 5/8 inch
}


# =============================================================================
# PARTING DESIGN
# =============================================================================

def recommend_mold_opening_direction(
    part_shape: str = "box",
    has_side_walls: bool = True,
    largest_area_orientation: str = "horizontal"
) -> Dict[str, Any]:
    """
    Recommend mold opening direction (Rule 4.1).
    
    Args:
        part_shape: "box", "cylinder", "complex"
        has_side_walls: Part has walls normal to largest area
        largest_area_orientation: "horizontal" or "vertical"
    
    Returns:
        Opening direction recommendation
    """
    if part_shape == "cylinder":
        return {
            "direction": "axial",
            "rationale": "Simplest for cylindrical parts",
            "alternative": "radial (split cavity, adds cost)",
            "complexity": "LOW"
        }
    elif part_shape == "box" and has_side_walls:
        return {
            "direction": "normal_to_largest_area",
            "rationale": "Mold plates under compression resist plastic forces",
            "ejection": "From core side (B plate)",
            "complexity": "LOW"
        }
    else:
        return {
            "direction": "complex_analysis_needed",
            "rationale": "May require split cavity mold",
            "note": "Consider oblique opening directions",
            "complexity": "HIGH"
        }


def recommend_parting_line_location(
    has_visual_surfaces: bool = True,
    has_sealing_surfaces: bool = False,
    has_windows: bool = False
) -> Dict[str, Any]:
    """
    Recommend parting line location (Rule 4.2).
    
    Args:
        has_visual_surfaces: Part has aesthetic surfaces
        has_sealing_surfaces: Part has sealing/functional surfaces
        has_windows: Part has openings requiring shut-offs
    
    Returns:
        Parting line recommendations
    """
    recommendations = []
    
    if has_visual_surfaces:
        recommendations.append("Place on bottom edge or non-visual surface")
    
    if has_sealing_surfaces:
        recommendations.append("AVOID sealing surfaces - flash compromises seal")
    
    shut_off_count = 1 if has_windows else 0
    
    return {
        "recommendations": recommendations,
        "shut_offs_needed": shut_off_count,
        "parting_plane_type": "complex_nonplanar" if has_windows else "planar",
        "min_inclination_deg": 5.0,
        "note": "Parting line creates witness line and possible flash"
    }


# =============================================================================
# INSERT SIZING
# =============================================================================

def calculate_insert_dimensions(
    part_length_mm: float,
    part_width_mm: float,
    part_depth_mm: float,
    cooling_line_size: str = "medium"
) -> Dict[str, Any]:
    """
    Calculate core/cavity insert dimensions (Rule 4.5).
    
    Minimum 3× cooling line diameter above and below part.
    
    Args:
        part_length_mm: Part length
        part_width_mm: Part width
        part_depth_mm: Part depth (height)
        cooling_line_size: "small", "medium", or "large"
    
    Returns:
        Insert dimensions with allowances
    """
    cooling_d = COOLING_LINE_DIAMETERS_MM.get(cooling_line_size, 9.53)
    cooling_allowance = 3 * cooling_d
    
    # Insert dimensions = part + 2× cooling allowance
    insert_length = part_length_mm + 2 * cooling_allowance
    insert_width = part_width_mm + 2 * cooling_allowance
    
    # Height based on part depth + cooling above and below
    cavity_height = part_depth_mm / 2 + cooling_allowance  # Simplified
    core_height = part_depth_mm / 2 + cooling_allowance
    
    return {
        "insert_length_mm": round(insert_length, 1),
        "insert_width_mm": round(insert_width, 1),
        "cavity_insert_height_mm": round(cavity_height, 1),
        "core_insert_height_mm": round(core_height, 1),
        "cooling_line_diameter_mm": cooling_d,
        "cooling_allowance_mm": round(cooling_allowance, 1),
        "note": "3× cooling diameter minimum around part"
    }


# =============================================================================
# CAVITY LAYOUT
# =============================================================================

def recommend_cavity_layout(
    num_cavities: int,
    part_length_mm: float,
    part_width_mm: float
) -> Dict[str, Any]:
    """
    Recommend cavity layout pattern (Rule 4.6).
    
    Args:
        num_cavities: Number of cavities
        part_length_mm: Part length
        part_width_mm: Part width
    
    Returns:
        Layout recommendation with dimensions
    """
    # Determine best layout
    if num_cavities == 1:
        layout = CavityLayout.GRID
        rows, cols = 1, 1
        note = "Single cavity"
    elif num_cavities == 2:
        layout = CavityLayout.LINE
        rows, cols = 1, 2
        note = "2 cavities in line"
    elif num_cavities <= 4:
        layout = CavityLayout.GRID
        rows, cols = 2, 2
        note = "2×2 grid optimal"
    elif num_cavities <= 8:
        if num_cavities == 6:
            layout = CavityLayout.HYBRID
            rows, cols = 2, 3
            note = "2×3 hybrid layout"
        else:
            layout = CavityLayout.GRID
            rows, cols = 2, 4
            note = "2×4 grid"
    elif num_cavities <= 16:
        layout = CavityLayout.GRID
        rows, cols = 4, 4
        note = "4×4 grid optimal"
    elif num_cavities <= 32:
        layout = CavityLayout.GRID
        rows, cols = 4, 8
        note = "4×8 grid"
    else:
        layout = CavityLayout.GRID
        rows = int(math.sqrt(num_cavities))
        cols = math.ceil(num_cavities / rows)
        note = f"{rows}×{cols} grid"
    
    # Spacing (typically 1.5-2× part dimension)
    spacing_x = part_length_mm * 1.5
    spacing_y = part_width_mm * 1.5
    
    # Bounding envelope
    envelope_length = cols * (part_length_mm + spacing_x) - spacing_x
    envelope_width = rows * (part_width_mm + spacing_y) - spacing_y
    
    # Check aspect ratio (should be < 2:1)
    aspect_ratio = max(envelope_length, envelope_width) / min(envelope_length, envelope_width)
    aspect_ok = aspect_ratio < 2.0
    
    return {
        "layout": layout.value,
        "rows": rows,
        "columns": cols,
        "spacing_x_mm": round(spacing_x, 1),
        "spacing_y_mm": round(spacing_y, 1),
        "envelope_length_mm": round(envelope_length, 1),
        "envelope_width_mm": round(envelope_width, 1),
        "aspect_ratio": round(aspect_ratio, 2),
        "aspect_ratio_ok": aspect_ok,
        "note": note
    }


# =============================================================================
# MOLD BASE SIZING
# =============================================================================

def calculate_mold_base_size(
    cavity_envelope_length_mm: float,
    cavity_envelope_width_mm: float,
    part_depth_mm: float
) -> Dict[str, Any]:
    """
    Calculate mold base dimensions (Rule 4.7).
    
    Args:
        cavity_envelope_length_mm: Length of cavity layout
        cavity_envelope_width_mm: Width of cavity layout
        part_depth_mm: Part depth for ejector travel
    
    Returns:
        Mold base specification
    """
    # Component clearance (≥0.5× typical component = 25mm pins)
    component_clearance = 50  # mm (conservative)
    
    # Required mold size
    required_length = cavity_envelope_length_mm + 2 * component_clearance
    required_width = cavity_envelope_width_mm + 2 * component_clearance
    
    # Find nearest standard size
    def nearest_standard(dim):
        for std in STANDARD_MOLD_BASE_SIZES_MM:
            if std >= dim:
                return std
        return STANDARD_MOLD_BASE_SIZES_MM[-1]
    
    mold_length = nearest_standard(required_length)
    mold_width = nearest_standard(required_width)
    
    # Plate heights (simplified)
    a_plate_height = part_depth_mm / 2 + 30  # Cavity side
    b_plate_height = part_depth_mm / 2 + 50  # Core side
    ejector_travel = part_depth_mm + 10  # Part depth + margin
    
    return {
        "mold_length_mm": mold_length,
        "mold_width_mm": mold_width,
        "a_plate_height_mm": round(a_plate_height, 0),
        "b_plate_height_mm": round(b_plate_height, 0),
        "ejector_travel_mm": round(ejector_travel, 0),
        "component_clearance_mm": component_clearance,
        "standard_sizes_used": True
    }


# =============================================================================
# MACHINE COMPATIBILITY
# =============================================================================

def check_machine_compatibility(
    mold_length_mm: float,
    mold_width_mm: float,
    mold_height_mm: float,
    shot_volume_cc: float,
    clamp_force_kn: float,
    machine_tie_bar_h_mm: float = 800,
    machine_tie_bar_v_mm: float = 630,
    machine_min_daylight_mm: float = 350,
    machine_max_daylight_mm: float = 800,
    machine_max_shot_cc: float = 490,
    machine_clamp_kn: float = 3200
) -> Dict[str, Any]:
    """
    Check mold-machine compatibility (Rule 4.8).
    
    Args:
        mold_length_mm: Mold length
        mold_width_mm: Mold width
        mold_height_mm: Mold stack height
        shot_volume_cc: Required shot volume
        clamp_force_kn: Required clamp force
        machine_*: Machine specifications
    
    Returns:
        Compatibility check results
    """
    issues = []
    
    # Tie bar clearance
    if mold_length_mm > machine_tie_bar_h_mm:
        issues.append(f"Mold length {mold_length_mm}mm > tie bar spacing {machine_tie_bar_h_mm}mm")
    if mold_width_mm > machine_tie_bar_v_mm:
        issues.append(f"Mold width {mold_width_mm}mm > tie bar spacing {machine_tie_bar_v_mm}mm")
    
    # Daylight
    if mold_height_mm < machine_min_daylight_mm:
        issues.append(f"Mold height {mold_height_mm}mm < min daylight {machine_min_daylight_mm}mm")
    if mold_height_mm > machine_max_daylight_mm:
        issues.append(f"Mold height {mold_height_mm}mm > max daylight {machine_max_daylight_mm}mm")
    
    # Shot volume (optimal 25-50%)
    shot_percent = (shot_volume_cc / machine_max_shot_cc) * 100
    if shot_percent < 25:
        issues.append(f"Shot volume {shot_percent:.0f}% < 25% (poor velocity control)")
    if shot_percent > 50:
        issues.append(f"Shot volume {shot_percent:.0f}% > 50% (degradation risk)")
    
    # Clamp tonnage
    if clamp_force_kn > machine_clamp_kn:
        issues.append(f"Required clamp {clamp_force_kn}kN > machine {machine_clamp_kn}kN")
    
    clamp_utilization = (clamp_force_kn / machine_clamp_kn) * 100
    
    return {
        "compatible": len(issues) == 0,
        "issues": issues,
        "shot_volume_percent": round(shot_percent, 1),
        "clamp_utilization_percent": round(clamp_utilization, 1),
        "optimal_shot_range": "25-50%",
        "status": "OK" if len(issues) == 0 else "ISSUES FOUND"
    }


# =============================================================================
# MATERIAL SELECTION
# =============================================================================

def recommend_mold_material(
    production_volume: str,
    application_type: str,
    fiber_filled: bool = False,
    corrosive_resin: bool = False
) -> Dict[str, Any]:
    """
    Recommend mold material (Rule 4.9, Table 4.1).
    
    Args:
        production_volume: "low", "moderate", "high"
        application_type: From ApplicationType enum
        fiber_filled: Using fiber-filled resin
        corrosive_resin: Using PVC or flame retardant
    
    Returns:
        Material recommendations
    """
    # Override for special cases
    if fiber_filled:
        application_type = "highly_abrasive"
    if corrosive_resin:
        application_type = "corrosive"
    
    # Get recommendations
    if application_type in MOLD_MATERIAL_RECOMMENDATIONS:
        materials = MOLD_MATERIAL_RECOMMENDATIONS[application_type].get(
            production_volume, ["P20"]
        )
    else:
        materials = ["P20"]  # Default
    
    # Primary recommendation
    primary = materials[0] if materials else "P20"
    
    return {
        "recommended_materials": materials,
        "primary_recommendation": primary,
        "production_volume": production_volume,
        "application_type": application_type,
        "notes": get_material_notes(primary)
    }


def get_material_notes(material: str) -> str:
    """Get notes for material."""
    notes = {
        "Al alloys": "Low cost, high thermal conductivity, low strength - prototypes/low volume",
        "Cu alloys": "High thermal conductivity, moderate strength - good heat transfer",
        "P20": "Most common, good balance of properties - standard production",
        "SS420": "Stainless steel - corrosion resistance for PVC, flame retardants",
        "H13": "Hot work tool steel - highly abrasive materials, high volume",
        "D2": "Tool steel - high wear resistance",
        "S7": "Shock resistant - moderate wear and pressure",
        "1045": "Low carbon steel - low cost, low volume",
        "4140": "Alloy steel - moderate strength and cost",
    }
    return notes.get(material, "Standard mold material")


def recommend_surface_treatment(
    application: str
) -> Dict[str, Any]:
    """
    Recommend surface treatment (Table 4.2).
    
    Args:
        application: "abrasion", "release", "corrosion", "general"
    
    Returns:
        Surface treatment recommendations
    """
    if application == "abrasion":
        treatments = ["diamond_chrome", "pvd_tin", "hard_chrome"]
        note = "High hardness for abrasive materials"
    elif application == "release":
        treatments = ["nickel_ptfe", "nickel_boron"]
        note = "Low friction for difficult release"
    elif application == "corrosion":
        treatments = ["hard_chrome", "electroless_nickel"]
        note = "Corrosion resistance coating"
    else:
        treatments = ["hard_chrome", "electroless_nickel"]
        note = "General purpose coating"
    
    details = []
    for t in treatments:
        if t in SURFACE_TREATMENTS:
            st = SURFACE_TREATMENTS[t]
            details.append({
                "name": st.name,
                "hardness_rc": st.hardness_rc,
                "friction": st.friction_coeff,
                "thickness": st.thickness
            })
    
    return {
        "recommended_treatments": treatments,
        "details": details,
        "note": note
    }


# =============================================================================
# COMPLETE MOLD LAYOUT DESIGN
# =============================================================================

def design_mold_layout(
    part_length_mm: float,
    part_width_mm: float,
    part_depth_mm: float,
    num_cavities: int,
    material: str,
    production_volume: str = "moderate",
    has_windows: bool = False,
    fiber_filled: bool = False
) -> Dict[str, Any]:
    """
    Complete mold layout design.
    
    Args:
        part_length_mm: Part length
        part_width_mm: Part width
        part_depth_mm: Part depth
        num_cavities: Number of cavities
        material: Plastic material
        production_volume: "low", "moderate", "high"
        has_windows: Part has openings
        fiber_filled: Using fiber-filled resin
    
    Returns:
        Complete mold layout specification
    """
    # 1. Opening direction
    opening = recommend_mold_opening_direction(
        part_shape="box",
        has_side_walls=True
    )
    
    # 2. Parting line
    parting = recommend_parting_line_location(
        has_visual_surfaces=True,
        has_windows=has_windows
    )
    
    # 3. Insert sizing
    inserts = calculate_insert_dimensions(
        part_length_mm, part_width_mm, part_depth_mm,
        cooling_line_size="medium"
    )
    
    # 4. Cavity layout
    layout = recommend_cavity_layout(
        num_cavities, 
        inserts["insert_length_mm"],
        inserts["insert_width_mm"]
    )
    
    # 5. Mold base sizing
    mold_base = calculate_mold_base_size(
        layout["envelope_length_mm"],
        layout["envelope_width_mm"],
        part_depth_mm
    )
    
    # 6. Material selection
    app_type = "highly_abrasive" if fiber_filled else "slightly_abrasive"
    mold_material = recommend_mold_material(
        production_volume, app_type, fiber_filled
    )
    
    # 7. Surface treatment
    surface = recommend_surface_treatment(
        "abrasion" if fiber_filled else "general"
    )
    
    return {
        "part_dimensions": {
            "length_mm": part_length_mm,
            "width_mm": part_width_mm,
            "depth_mm": part_depth_mm
        },
        "opening_direction": opening,
        "parting_design": parting,
        "insert_dimensions": inserts,
        "cavity_layout": layout,
        "mold_base": mold_base,
        "mold_material": mold_material,
        "surface_treatment": surface,
        "summary": {
            "num_cavities": num_cavities,
            "mold_size_mm": f"{mold_base['mold_length_mm']}×{mold_base['mold_width_mm']}",
            "primary_material": mold_material["primary_recommendation"],
            "layout_pattern": layout["layout"]
        }
    }
