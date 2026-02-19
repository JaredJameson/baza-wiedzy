"""
DFM Tools.

LangChain tools for Design for Manufacturability validation and part design.
"""

from typing import Dict, Any, List, Optional
from langchain_core.tools import tool


@tool
def validate_wall_thickness(
    wall_thickness: float,
    material: str,
    wall_variation: Optional[float] = None
) -> Dict[str, Any]:
    """
    Validate wall thickness against material recommendations.
    
    Args:
        wall_thickness: Nominal wall thickness in mm
        material: Material family (ABS, PP, PC, PA66, etc.)
        wall_variation: Maximum thickness variation in mm (optional)
    
    Returns:
        Validation result with any violations and recommendations.
    """
    
    from argus.calculations.dfm_rules import get_dfm_rules, NOMINAL_WALL_THICKNESS
    
    rules = get_dfm_rules()
    violations = rules.validate_wall_thickness(
        wall_thickness=wall_thickness,
        material=material,
        wall_thickness_variation=wall_variation
    )
    
    # Get material recommendations
    mat_key = material.upper().split("-")[0].split("_")[0]
    limits = NOMINAL_WALL_THICKNESS.get(mat_key, {})
    
    result = {
        "wall_thickness": wall_thickness,
        "material": material,
        "passed": len(violations) == 0,
        "violations_count": len(violations),
        "violations": [
            {
                "rule": v.rule_name,
                "severity": v.severity.value,
                "message": v.message,
                "action": v.action
            }
            for v in violations
        ],
        "material_limits": limits,
        "recommendation": f"Zalecana grubość dla {mat_key}: {limits.get('min', '?')}-{limits.get('max', '?')} mm"
    }
    
    return result


@tool
def validate_rib_design(
    rib_height: float,
    rib_width: float,
    wall_thickness: float,
    rib_spacing: Optional[float] = None,
    draft_angle: Optional[float] = None,
    base_radius: Optional[float] = None
) -> Dict[str, Any]:
    """
    Validate rib design against DFM rules.
    
    Rules:
    - Height ≤ 3×T (recommended 2-2.5×T)
    - Width = 0.5-0.75×T at base
    - Draft = 0.5-1.5° per side
    - Spacing ≥ 2×T between ribs
    - Base radius = 0.125-0.25×T
    
    Args:
        rib_height: Rib height in mm
        rib_width: Rib width at base in mm
        wall_thickness: Adjacent wall thickness in mm
        rib_spacing: Distance between ribs in mm (optional)
        draft_angle: Draft angle in degrees (optional)
        base_radius: Fillet radius at base in mm (optional)
    
    Returns:
        Validation result with violations and optimal dimensions.
    """
    
    from argus.calculations.dfm_rules import get_dfm_rules
    from argus.calculations.part_design import design_rib
    
    rules = get_dfm_rules()
    violations = rules.validate_rib_design(
        rib_height=rib_height,
        rib_width=rib_width,
        wall_thickness=wall_thickness,
        rib_spacing=rib_spacing,
        draft_angle=draft_angle,
        base_radius=base_radius
    )
    
    # Calculate optimal rib design
    optimal = design_rib(wall_thickness=wall_thickness)
    
    result = {
        "input": {
            "rib_height": rib_height,
            "rib_width": rib_width,
            "wall_thickness": wall_thickness
        },
        "passed": len(violations) == 0,
        "violations_count": len(violations),
        "violations": [
            {
                "rule": v.rule_name,
                "severity": v.severity.value,
                "message": v.message,
                "current": v.current_value,
                "recommended": v.recommended_value,
                "defect_risk": v.defect_risk
            }
            for v in violations
        ],
        "optimal_design": {
            "height_max": round(3.0 * wall_thickness, 2),
            "height_recommended": optimal.height,
            "width_range": f"{round(0.5*wall_thickness, 2)}-{round(0.75*wall_thickness, 2)} mm",
            "width_recommended": optimal.width_base,
            "draft_angle": f"{optimal.draft_angle}°",
            "base_radius": optimal.base_radius,
            "spacing_min": round(2.0 * wall_thickness, 2)
        }
    }
    
    return result


@tool
def validate_boss_design(
    outer_diameter: float,
    inner_diameter: float,
    height: float,
    wall_thickness: float,
    draft_angle: Optional[float] = None
) -> Dict[str, Any]:
    """
    Validate boss design for self-tapping screws.
    
    Rules:
    - OD = 2×ID (standard rule)
    - Boss wall = 0.6×T (of adjacent wall)
    - Height ≤ 2.5×OD
    - Draft ≥ 0.5° per side
    
    Args:
        outer_diameter: Boss outer diameter in mm
        inner_diameter: Boss inner (hole) diameter in mm
        height: Boss height in mm
        wall_thickness: Adjacent wall thickness in mm
        draft_angle: Draft angle in degrees (optional)
    
    Returns:
        Validation result with violations and optimal dimensions.
    """
    
    from argus.calculations.dfm_rules import get_dfm_rules
    from argus.calculations.part_design import design_boss
    
    rules = get_dfm_rules()
    violations = rules.validate_boss_design(
        outer_diameter=outer_diameter,
        inner_diameter=inner_diameter,
        height=height,
        wall_thickness=wall_thickness,
        draft_angle=draft_angle
    )
    
    # Calculate optimal boss design
    optimal = design_boss(
        screw_diameter=inner_diameter,
        wall_thickness=wall_thickness
    )
    
    result = {
        "input": {
            "outer_diameter": outer_diameter,
            "inner_diameter": inner_diameter,
            "height": height
        },
        "passed": len(violations) == 0,
        "violations_count": len(violations),
        "violations": [
            {
                "rule": v.rule_name,
                "severity": v.severity.value,
                "message": v.message,
                "current": v.current_value,
                "recommended": v.recommended_value,
                "defect_risk": v.defect_risk
            }
            for v in violations
        ],
        "optimal_design": {
            "outer_diameter": optimal.outer_diameter,
            "inner_diameter": optimal.inner_diameter,
            "height_max": round(2.5 * optimal.outer_diameter, 2),
            "wall_thickness": optimal.wall_thickness,
            "draft_angle": f"{optimal.draft_angle}°",
            "base_radius": optimal.base_radius
        }
    }
    
    return result


@tool
def calculate_shrinkage(
    part_dimension: float,
    material: str,
    shrinkage_type: str = "typical"
) -> Dict[str, Any]:
    """
    Calculate mold dimension accounting for material shrinkage.
    
    Formula: L_mold = L_part × (1 + S/100)
    
    Args:
        part_dimension: Desired part dimension in mm
        material: Material family (ABS, PP, PA66-GF30, etc.)
        shrinkage_type: "min", "typical", or "max"
    
    Returns:
        Mold dimension with shrinkage compensation and tolerances.
    """
    
    from argus.calculations.part_design import calculate_mold_dimension, get_shrinkage
    
    result = calculate_mold_dimension(
        part_dimension=part_dimension,
        material=material,
        shrinkage_type=shrinkage_type
    )
    
    shrinkage_data = get_shrinkage(material)
    
    return {
        "part_dimension": result.part_dimension,
        "mold_dimension": result.mold_dimension,
        "shrinkage_percent": result.shrinkage_percent,
        "shrinkage_mm": result.shrinkage_mm,
        "tolerance_plus_minus": result.tolerance_plus,
        "material": material,
        "material_shrinkage_range": shrinkage_data,
        "formula": "L_mold = L_part × (1 + S/100)"
    }


@tool
def design_optimal_rib(
    wall_thickness: float,
    required_height: Optional[float] = None
) -> Dict[str, Any]:
    """
    Design optimal rib dimensions based on wall thickness.
    
    Args:
        wall_thickness: Adjacent wall thickness in mm
        required_height: Specific height requirement in mm (optional)
    
    Returns:
        Complete rib design with all dimensions.
    """
    
    from argus.calculations.part_design import design_rib
    
    rib = design_rib(
        wall_thickness=wall_thickness,
        required_height=required_height
    )
    
    return {
        "wall_thickness": wall_thickness,
        "rib_design": {
            "height": rib.height,
            "width_base": rib.width_base,
            "width_tip": rib.width_tip,
            "base_radius": rib.base_radius,
            "draft_angle": rib.draft_angle,
            "spacing": rib.spacing,
            "aspect_ratio": round(rib.aspect_ratio, 2)
        },
        "design_rules": {
            "height": f"≤ {round(3*wall_thickness, 2)} mm (3×T)",
            "width": f"{round(0.5*wall_thickness, 2)}-{round(0.75*wall_thickness, 2)} mm (0.5-0.75×T)",
            "draft": "0.5-1.5° per side",
            "radius": f"{round(0.125*wall_thickness, 2)}-{round(0.25*wall_thickness, 2)} mm (0.125-0.25×T)",
            "spacing": f"≥ {round(2*wall_thickness, 2)} mm (2×T)"
        }
    }


@tool
def design_optimal_boss(
    screw_diameter: float,
    wall_thickness: float,
    required_height: Optional[float] = None
) -> Dict[str, Any]:
    """
    Design optimal boss dimensions for self-tapping screws.
    
    Args:
        screw_diameter: Screw major diameter in mm
        wall_thickness: Adjacent wall thickness in mm
        required_height: Specific height requirement in mm (optional)
    
    Returns:
        Complete boss design with all dimensions.
    """
    
    from argus.calculations.part_design import design_boss
    
    boss = design_boss(
        screw_diameter=screw_diameter,
        wall_thickness=wall_thickness,
        required_height=required_height
    )
    
    return {
        "screw_diameter": screw_diameter,
        "wall_thickness": wall_thickness,
        "boss_design": {
            "outer_diameter": boss.outer_diameter,
            "inner_diameter": boss.inner_diameter,
            "height": boss.height,
            "wall_thickness": boss.wall_thickness,
            "draft_angle": boss.draft_angle,
            "base_radius": boss.base_radius
        },
        "design_rules": {
            "od_rule": "OD = 2×ID (for self-tapping screws)",
            "wall_rule": "Boss wall = 0.6× adjacent wall",
            "height_rule": f"Height ≤ {round(2.5*boss.outer_diameter, 2)} mm (2.5×OD)",
            "draft_rule": "≥ 0.5° per side"
        }
    }


@tool
def validate_full_dfm(
    material: str,
    wall_thickness: float,
    ribs: Optional[List[Dict[str, float]]] = None,
    bosses: Optional[List[Dict[str, float]]] = None,
    draft_angles: Optional[List[Dict[str, Any]]] = None
) -> Dict[str, Any]:
    """
    Run complete DFM validation on part design.
    
    Args:
        material: Material family
        wall_thickness: Nominal wall thickness in mm
        ribs: List of rib specs [{height, width, spacing, draft, radius}]
        bosses: List of boss specs [{od, id, height, draft}]
        draft_angles: List of draft specs [{angle, textured, depth}]
    
    Returns:
        Complete DFM validation result with score and all violations.
    """
    
    from argus.calculations.dfm_rules import validate_dfm
    
    part_data = {
        "material": material,
        "wall_thickness": wall_thickness,
        "ribs": ribs or [],
        "bosses": bosses or [],
        "draft_angles": draft_angles or []
    }
    
    result = validate_dfm(part_data)
    
    return {
        "dfm_score": result.score,
        "passed": result.passed,
        "total_violations": len(result.violations),
        "critical_violations": len([v for v in result.violations if v.severity.value == "critical"]),
        "high_violations": len([v for v in result.violations if v.severity.value == "high"]),
        "violations": [
            {
                "rule_id": v.rule_id,
                "rule_name": v.rule_name,
                "category": v.category.value,
                "severity": v.severity.value,
                "message": v.message,
                "current_value": v.current_value,
                "recommended": v.recommended_value,
                "action": v.action,
                "defect_risk": v.defect_risk
            }
            for v in result.violations
        ],
        "warnings": result.warnings,
        "summary": f"DFM Score: {result.score}/100 - {'PASSED' if result.passed else 'NEEDS ATTENTION'}"
    }


@tool
def get_material_shrinkage(material: str) -> Dict[str, Any]:
    """
    Get shrinkage data for a specific material.
    
    Args:
        material: Material family (ABS, PP, PA66-GF30, etc.)
    
    Returns:
        Shrinkage range (min, typical, max) as percentages.
    """
    
    from argus.calculations.part_design import get_shrinkage, DIN_16742_GROUPS
    
    shrinkage = get_shrinkage(material)
    mat_key = material.upper().replace("-", "_").replace(" ", "_").split("_")[0]
    
    # Handle GF materials
    if "GF" in material.upper():
        mat_key = material.upper().replace("-", "_").replace(" ", "_")
    
    tol_group = DIN_16742_GROUPS.get(mat_key, 3)
    
    return {
        "material": material,
        "shrinkage_min_percent": shrinkage.get("min"),
        "shrinkage_typical_percent": shrinkage.get("typical"),
        "shrinkage_max_percent": shrinkage.get("max"),
        "din_16742_tolerance_group": tol_group,
        "notes": shrinkage.get("note", "Values from Chapter 2 reference data"),
        "glass_filled_note": "Glass-filled materials have lower, anisotropic shrinkage" if "GF" in material.upper() else None
    }


# =============================================================================
# SURFACE FINISH TOOLS
# =============================================================================

@tool
def get_spi_finish_info(spi_level: str) -> Dict[str, Any]:
    """
    Get SPI surface finish specification.
    
    SPI levels: A1 (mirror) to D3 (sand-blasted)
    
    Args:
        spi_level: SPI level (A1, A2, A3, B1, B2, B3, C1, C2, C3, D1, D2, D3)
    
    Returns:
        Finish specification with method, roughness, cost, and draft requirements.
    """
    
    from argus.calculations.surface_finish import get_spi_finish
    
    finish = get_spi_finish(spi_level)
    
    if not finish:
        return {
            "error": f"SPI level '{spi_level}' not found",
            "valid_levels": ["A1", "A2", "A3", "B1", "B2", "B3", "C1", "C2", "C3", "D1", "D2", "D3"]
        }
    
    return {
        "level": finish.level.value,
        "finishing_method": finish.finishing_method,
        "microfinish_um": finish.microfinish_um,
        "surface_roughness_um": finish.surface_roughness_um,
        "appearance": finish.appearance,
        "cost_level": finish.cost_level.value,
        "min_draft_angle": finish.min_draft_angle,
        "notes": [
            f"Higher finish levels require all lower-level methods successively",
            f"Cost increases exponentially with finish level",
            f"High polish (A-level) makes defects highly visible"
        ]
    }


@tool
def select_surface_finish_for_application(
    appearance: str = "standard",
    hides_defects: bool = False,
    optical: bool = False,
    max_cost: Optional[str] = None
) -> Dict[str, Any]:
    """
    Select appropriate SPI surface finish based on requirements.
    
    Args:
        appearance: "mirror", "polished", "fine", "medium", "textured"
        hides_defects: True if finish should hide defects
        optical: True for optical clarity parts
        max_cost: Maximum cost level (low, medium, high, very_high)
    
    Returns:
        Recommended finishes with scores and reasons.
    """
    
    from argus.calculations.surface_finish import select_surface_finish
    
    results = select_surface_finish(
        appearance=appearance,
        hides_defects=hides_defects,
        optical=optical,
        max_cost_level=max_cost
    )
    
    return {
        "requirements": {
            "appearance": appearance,
            "hides_defects": hides_defects,
            "optical": optical,
            "max_cost": max_cost
        },
        "recommendations": results,
        "notes": [
            "SPI A-level: Mirror/optical quality (highest cost)",
            "SPI B-level: Fine finish for visible surfaces",
            "SPI C-level: Medium finish for functional surfaces",
            "SPI D-level: Textured/sand-blasted (lowest cost, hides defects)"
        ]
    }


@tool
def calculate_draft_for_texture(
    texture_name: str,
    material: str = "ABS",
    base_draft: float = 1.0
) -> Dict[str, Any]:
    """
    Calculate required draft angle for textured surface.
    
    Formula: φ = φ_base + (texture_depth / 20)
    (+1° per 20 µm of texture depth)
    
    Args:
        texture_name: Texture type (sand, leather, wood_grain, netting)
        material: Material name (affects draft adjustment)
        base_draft: Base draft angle in degrees (default 1.0)
    
    Returns:
        Required draft angle with breakdown.
    """
    
    from argus.calculations.surface_finish import get_texture_draft_requirements
    
    result = get_texture_draft_requirements(texture_name, material)
    
    if "error" in result:
        return {
            "error": result["error"],
            "available_textures": ["sand", "leather", "netting", "wood_grain", "fine_leather", "deep_leather"]
        }
    
    return result


@tool
def calculate_draft_angle_full(
    base_draft: float = 1.0,
    texture_depth_um: float = 0,
    surface_roughness_um: float = 0,
    is_glass_filled: bool = False,
    is_flexible: bool = False,
    is_core_side: bool = False
) -> Dict[str, Any]:
    """
    Calculate complete draft angle with all adjustments.
    
    Base formula: φ = φ_base + (roughness_or_depth / 20)
    Adjustments:
    - Glass-filled: +0.5°
    - Flexible material: -0.5°
    - Core side: +0.5°
    
    Args:
        base_draft: Base draft angle in degrees (default 1.0, min 0.5)
        texture_depth_um: Texture depth in µm
        surface_roughness_um: Surface roughness Ra in µm
        is_glass_filled: True for glass-filled materials
        is_flexible: True for flexible materials (soft PVC, TPE)
        is_core_side: True for core side (shrinks onto core)
    
    Returns:
        Complete draft calculation with all adjustments.
    """
    
    from argus.calculations.surface_finish import calculate_draft_angle
    
    return calculate_draft_angle(
        base_draft=base_draft,
        texture_depth_um=texture_depth_um,
        surface_roughness_um=surface_roughness_um,
        is_glass_filled=is_glass_filled,
        is_flexible=is_flexible,
        is_core_side=is_core_side
    )


@tool
def list_spi_finishes() -> List[Dict[str, Any]]:
    """
    List all SPI surface finish levels.
    
    Returns:
        Complete list of SPI finishes with properties.
    """
    
    from argus.calculations.surface_finish import list_all_finishes
    
    return list_all_finishes()


@tool
def list_textures() -> List[Dict[str, Any]]:
    """
    List all available mold textures.
    
    Returns:
        List of textures with depth and draft requirements.
    """
    
    from argus.calculations.surface_finish import list_all_textures
    
    return list_all_textures()
