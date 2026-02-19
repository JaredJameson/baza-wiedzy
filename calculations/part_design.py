"""
Part Design Calculations.

Engineering calculations for plastic part design elements.
Source: Injection Mold Design Engineering, Chapter 2 - Plastic Part Design
"""

import math
from typing import Dict, Any, Optional, Tuple, List
from dataclasses import dataclass


# =============================================================================
# SHRINKAGE DATA BY MATERIAL
# Source: Chapter 2, Table 2.2
# =============================================================================

SHRINKAGE_DATA: Dict[str, Dict[str, float]] = {
    # Material: {min, typical, max} in %
    "PE": {"min": 1.5, "typical": 2.5, "max": 4.0},
    "HDPE": {"min": 2.0, "typical": 3.0, "max": 4.0},
    "LDPE": {"min": 1.5, "typical": 2.5, "max": 4.0},
    "PP": {"min": 1.0, "typical": 2.0, "max": 3.0},
    "PS": {"min": 0.3, "typical": 0.5, "max": 0.7},
    "HIPS": {"min": 0.3, "typical": 0.5, "max": 0.7},
    "ABS": {"min": 0.4, "typical": 0.6, "max": 0.8},
    "SAN": {"min": 0.3, "typical": 0.5, "max": 0.7},
    "PVC": {"min": 0.2, "typical": 0.5, "max": 0.7},
    "PMMA": {"min": 0.3, "typical": 0.5, "max": 0.8},
    "PC": {"min": 0.5, "typical": 0.7, "max": 0.8},
    "POM": {"min": 1.5, "typical": 2.5, "max": 3.5},
    "PA6": {"min": 0.8, "typical": 1.5, "max": 2.5},
    "PA66": {"min": 0.8, "typical": 1.5, "max": 2.5},
    "PA6_GF30": {"min": 0.2, "typical": 0.5, "max": 0.8},
    "PA66_GF30": {"min": 0.2, "typical": 0.5, "max": 0.8},
    "PBT": {"min": 1.0, "typical": 1.5, "max": 2.5},
    "PBT_GF30": {"min": 0.2, "typical": 0.4, "max": 0.6},
    "PET": {"min": 1.0, "typical": 2.0, "max": 3.0},
    "PPO": {"min": 0.5, "typical": 0.7, "max": 1.0},
    "PPS": {"min": 0.1, "typical": 0.3, "max": 0.5},
    "PPS_GF40": {"min": 0.1, "typical": 0.2, "max": 0.3},
    "PEEK": {"min": 1.0, "typical": 1.3, "max": 1.5},
    "LCP": {"min": 0.0, "typical": 0.2, "max": 0.5},
}


# =============================================================================
# DIN 16742 TOLERANCE GROUPS
# Source: Chapter 2, Table 2.3
# =============================================================================

DIN_16742_GROUPS: Dict[str, int] = {
    # Material: tolerance group (1=tightest, 6=loosest)
    "PE": 5,
    "HDPE": 5,
    "LDPE": 6,
    "PP": 4,
    "PS": 2,
    "HIPS": 2,
    "ABS": 2,
    "SAN": 2,
    "PVC": 3,
    "PMMA": 2,
    "PC": 2,
    "POM": 3,
    "PA6": 4,
    "PA66": 4,
    "PA6_GF30": 3,
    "PA66_GF30": 3,
    "PBT": 3,
    "PBT_GF30": 2,
    "PET": 4,
    "PPO": 2,
    "PPS": 2,
    "PPS_GF40": 1,
    "PEEK": 2,
    "LCP": 1,
}


@dataclass
class RibDesign:
    """Calculated rib dimensions."""
    height: float  # mm
    width_base: float  # mm
    width_tip: float  # mm
    base_radius: float  # mm
    draft_angle: float  # degrees
    spacing: float  # mm (if multiple ribs)
    
    @property
    def aspect_ratio(self) -> float:
        """Height to width ratio."""
        return self.height / self.width_base


@dataclass
class BossDesign:
    """Calculated boss dimensions."""
    outer_diameter: float  # mm
    inner_diameter: float  # mm
    height: float  # mm
    wall_thickness: float  # mm
    draft_angle: float  # degrees
    base_radius: float  # mm


@dataclass
class MoldDimension:
    """Mold dimension accounting for shrinkage."""
    part_dimension: float  # mm
    mold_dimension: float  # mm
    shrinkage_percent: float  # %
    shrinkage_mm: float  # mm
    tolerance_plus: float  # mm
    tolerance_minus: float  # mm


# =============================================================================
# CALCULATION FUNCTIONS
# =============================================================================

def design_rib(
    wall_thickness: float,
    required_height: Optional[float] = None,
    height_ratio: float = 2.5,
    width_ratio: float = 0.6,
    draft_angle: float = 1.0,
    spacing_ratio: float = 3.0
) -> RibDesign:
    """
    Calculate optimal rib dimensions based on wall thickness.
    
    Design rules (Chapter 2):
    - Height: H ≤ 3×T (recommend 2-2.5×T)
    - Width at base: W = 0.5-0.75×T (recommend 0.6×T)
    - Draft: 0.5-1.5° per side
    - Base radius: R = 0.125-0.25×T
    - Spacing: ≥ 2×T (recommend 3×T)
    
    Args:
        wall_thickness: Adjacent wall thickness in mm
        required_height: Specific height requirement (optional)
        height_ratio: Height/thickness ratio (default 2.5)
        width_ratio: Width/thickness ratio (default 0.6)
        draft_angle: Draft angle in degrees (default 1.0)
        spacing_ratio: Spacing/thickness ratio (default 3.0)
    
    Returns:
        RibDesign with calculated dimensions
    """
    
    # Calculate height
    if required_height:
        height = min(required_height, 3.0 * wall_thickness)  # Cap at 3×T
    else:
        height = height_ratio * wall_thickness
    
    # Calculate width at base
    width_base = width_ratio * wall_thickness
    
    # Calculate width at tip (accounting for draft)
    draft_rad = math.radians(draft_angle)
    width_reduction = 2 * height * math.tan(draft_rad)
    width_tip = max(width_base - width_reduction, 0.3 * wall_thickness)
    
    # Calculate base radius (0.125-0.25×T)
    base_radius = 0.2 * wall_thickness
    
    # Calculate spacing
    spacing = spacing_ratio * wall_thickness
    
    return RibDesign(
        height=round(height, 2),
        width_base=round(width_base, 2),
        width_tip=round(width_tip, 2),
        base_radius=round(base_radius, 2),
        draft_angle=draft_angle,
        spacing=round(spacing, 2)
    )


def design_boss(
    screw_diameter: float,
    wall_thickness: float,
    required_height: Optional[float] = None,
    draft_angle: float = 0.5
) -> BossDesign:
    """
    Calculate boss dimensions for self-tapping screws.
    
    Design rules (Chapter 2):
    - Hole ID = screw major diameter (for self-tap)
    - OD = 2×ID (standard rule)
    - Wall = 0.6×T (of adjacent wall)
    - Height ≤ 2.5×OD
    - Draft ≥ 0.5° per side
    
    Args:
        screw_diameter: Screw major diameter in mm
        wall_thickness: Adjacent wall thickness in mm
        required_height: Specific height (optional, default 2×OD)
        draft_angle: Draft angle in degrees (default 0.5)
    
    Returns:
        BossDesign with calculated dimensions
    """
    
    # Inner diameter = screw diameter (for self-tapping)
    inner_diameter = screw_diameter
    
    # Outer diameter = 2×ID
    outer_diameter = 2.0 * inner_diameter
    
    # Boss wall thickness = 0.6×T
    boss_wall = 0.6 * wall_thickness
    
    # Adjust OD if boss wall is too thin
    min_od = inner_diameter + 2 * boss_wall
    outer_diameter = max(outer_diameter, min_od)
    
    # Calculate actual wall thickness
    actual_wall = (outer_diameter - inner_diameter) / 2
    
    # Height (default 2×OD, max 2.5×OD)
    if required_height:
        height = min(required_height, 2.5 * outer_diameter)
    else:
        height = 2.0 * outer_diameter
    
    # Base radius (0.25×boss_wall)
    base_radius = 0.25 * actual_wall
    
    return BossDesign(
        outer_diameter=round(outer_diameter, 2),
        inner_diameter=round(inner_diameter, 2),
        height=round(height, 2),
        wall_thickness=round(actual_wall, 2),
        draft_angle=draft_angle,
        base_radius=round(base_radius, 2)
    )


def calculate_mold_dimension(
    part_dimension: float,
    material: str,
    shrinkage_type: str = "typical"
) -> MoldDimension:
    """
    Calculate mold dimension accounting for shrinkage.
    
    Formula: L_mold = L_part × (1 + S/100)
    
    Args:
        part_dimension: Desired part dimension in mm
        material: Material family
        shrinkage_type: "min", "typical", or "max"
    
    Returns:
        MoldDimension with calculated values
    """
    
    # Get shrinkage data
    mat_key = material.upper().replace("-", "_").replace(" ", "_")
    
    shrinkage_data = SHRINKAGE_DATA.get(mat_key)
    if not shrinkage_data:
        # Try partial match
        for key in SHRINKAGE_DATA:
            if mat_key in key or key in mat_key:
                shrinkage_data = SHRINKAGE_DATA[key]
                break
    
    if not shrinkage_data:
        shrinkage_data = {"min": 0.5, "typical": 1.0, "max": 2.0}  # Default
    
    shrinkage_pct = shrinkage_data.get(shrinkage_type, shrinkage_data["typical"])
    
    # Calculate mold dimension
    mold_dimension = part_dimension * (1 + shrinkage_pct / 100)
    shrinkage_mm = mold_dimension - part_dimension
    
    # Calculate tolerance based on DIN 16742
    tol_group = DIN_16742_GROUPS.get(mat_key, 3)
    
    # Simplified tolerance calculation (full DIN 16742 table is complex)
    # Base tolerance increases with dimension and group number
    base_tol = 0.1 + 0.002 * part_dimension
    group_factor = 0.5 + 0.15 * tol_group
    tolerance = base_tol * group_factor
    
    return MoldDimension(
        part_dimension=part_dimension,
        mold_dimension=round(mold_dimension, 3),
        shrinkage_percent=shrinkage_pct,
        shrinkage_mm=round(shrinkage_mm, 3),
        tolerance_plus=round(tolerance, 3),
        tolerance_minus=round(tolerance, 3)
    )


def get_shrinkage(material: str) -> Dict[str, float]:
    """
    Get shrinkage data for a material.
    
    Args:
        material: Material family
    
    Returns:
        Dictionary with min, typical, max shrinkage percentages
    """
    
    mat_key = material.upper().replace("-", "_").replace(" ", "_")
    
    shrinkage_data = SHRINKAGE_DATA.get(mat_key)
    if shrinkage_data:
        return shrinkage_data
    
    # Try partial match
    for key in SHRINKAGE_DATA:
        if mat_key in key or key in mat_key:
            return SHRINKAGE_DATA[key]
    
    return {"min": 0.5, "typical": 1.0, "max": 2.0, "note": "Default values - material not found"}


def calculate_corner_radius(
    wall_thickness: float,
    is_inside: bool = True
) -> Dict[str, float]:
    """
    Calculate recommended corner radii.
    
    Rules (Chapter 2):
    - Inside corner: R = 0.5×T to 0.75×T
    - Outside corner: R = R_inside + T
    
    Args:
        wall_thickness: Wall thickness in mm
        is_inside: Whether this is an inside corner
    
    Returns:
        Dictionary with recommended radii
    """
    
    if is_inside:
        r_min = 0.5 * wall_thickness
        r_max = 0.75 * wall_thickness
        r_typical = 0.6 * wall_thickness
    else:
        # Outside = inside + wall thickness
        r_min = 0.5 * wall_thickness + wall_thickness
        r_max = 0.75 * wall_thickness + wall_thickness
        r_typical = 0.6 * wall_thickness + wall_thickness
    
    return {
        "min": round(r_min, 2),
        "typical": round(r_typical, 2),
        "max": round(r_max, 2),
        "corner_type": "inside" if is_inside else "outside"
    }


def calculate_draft_angle(
    depth: float,
    texture_depth_mm: float = 0,
    is_core: bool = False
) -> Dict[str, Any]:
    """
    Calculate recommended draft angle.
    
    Rules (Chapter 2):
    - Minimum: 0.5° for polished surfaces
    - Textured: 1.5° per 0.025mm texture depth
    - Core side: add 0.5° extra
    
    Args:
        depth: Draw depth in mm
        texture_depth_mm: Texture depth in mm (0 for polished)
        is_core: Whether this is core side (adds extra draft)
    
    Returns:
        Dictionary with recommended draft angles
    """
    
    # Base draft for polished
    base_draft = 0.5
    
    # Add draft for texture
    if texture_depth_mm > 0:
        texture_draft = 1.5 * (texture_depth_mm / 0.025)
        total_draft = base_draft + texture_draft
    else:
        total_draft = base_draft
    
    # Add extra for core side (shrinks onto core)
    if is_core:
        total_draft += 0.5
    
    # Calculate total draft in mm at the base
    draft_mm = depth * math.tan(math.radians(total_draft))
    
    return {
        "draft_angle_degrees": round(total_draft, 2),
        "draft_per_side_mm": round(draft_mm, 3),
        "depth_mm": depth,
        "is_textured": texture_depth_mm > 0,
        "texture_depth_mm": texture_depth_mm,
        "is_core": is_core,
        "recommendation": f"{total_draft:.1f}° minimum draft for {depth}mm depth"
    }


def calculate_snap_fit(
    wall_thickness: float,
    material: str,
    deflection: float,
    length: float
) -> Dict[str, Any]:
    """
    Calculate cantilever snap-fit parameters.
    
    Simplified formula for cantilever deflection:
    y = (ε × L²) / (1.5 × t)
    
    Where:
    - y = deflection
    - ε = allowable strain (material dependent)
    - L = cantilever length
    - t = thickness at base
    
    Args:
        wall_thickness: Cantilever base thickness in mm
        material: Material for strain limit
        deflection: Required deflection in mm
        length: Cantilever length in mm
    
    Returns:
        Dictionary with snap-fit parameters
    """
    
    # Allowable strain by material family (single use)
    ALLOWABLE_STRAIN = {
        "ABS": 0.02,
        "PC": 0.02,
        "PA": 0.04,
        "PA6": 0.04,
        "PA66": 0.04,
        "POM": 0.04,
        "PP": 0.03,
        "PE": 0.05,
    }
    
    mat_key = material.upper().split("-")[0].split("_")[0]
    max_strain = ALLOWABLE_STRAIN.get(mat_key, 0.02)
    
    # Calculate max deflection for given geometry
    max_deflection = (max_strain * length**2) / (1.5 * wall_thickness)
    
    # Check if required deflection is achievable
    is_feasible = deflection <= max_deflection
    
    # Calculate required length for desired deflection
    required_length = math.sqrt((1.5 * wall_thickness * deflection) / max_strain)
    
    return {
        "max_deflection_mm": round(max_deflection, 2),
        "required_deflection_mm": deflection,
        "is_feasible": is_feasible,
        "allowable_strain": max_strain,
        "required_length_mm": round(required_length, 2),
        "actual_length_mm": length,
        "material": material,
        "recommendation": "Feasible" if is_feasible else f"Increase length to {required_length:.1f}mm or reduce deflection"
    }
