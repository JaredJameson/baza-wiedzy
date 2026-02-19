"""
DFM Rules - Design for Manufacturability.

Validation rules for plastic part design based on injection molding constraints.
Source: Injection Mold Design Engineering, Chapter 2 - Plastic Part Design
"""

from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum


class DFMSeverity(str, Enum):
    """Severity levels for DFM violations."""
    CRITICAL = "critical"  # Will cause molding failure
    HIGH = "high"          # Likely to cause defects
    MEDIUM = "medium"      # May cause quality issues
    LOW = "low"            # Suboptimal but acceptable


class DFMCategory(str, Enum):
    """Categories of DFM rules."""
    WALL_THICKNESS = "wall_thickness"
    RIB_DESIGN = "rib_design"
    BOSS_DESIGN = "boss_design"
    DRAFT_ANGLE = "draft_angle"
    CORNER_RADIUS = "corner_radius"
    UNDERCUT = "undercut"
    GATE_LOCATION = "gate_location"


@dataclass
class DFMViolation:
    """A DFM rule violation."""
    rule_id: str
    rule_name: str
    category: DFMCategory
    severity: DFMSeverity
    message: str
    current_value: Any
    recommended_value: Any
    action: str
    defect_risk: List[str] = field(default_factory=list)


@dataclass
class DFMValidationResult:
    """Result of DFM validation."""
    passed: bool
    violations: List[DFMViolation] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    score: float = 100.0  # 0-100 DFM score


# =============================================================================
# NOMINAL WALL THICKNESS BY MATERIAL
# Source: Chapter 2, Table 2.1
# =============================================================================

NOMINAL_WALL_THICKNESS: Dict[str, Dict[str, float]] = {
    # Material: {min, typical, max} in mm
    "PE": {"min": 0.75, "typical": 1.5, "max": 3.0},
    "HDPE": {"min": 0.75, "typical": 1.5, "max": 3.0},
    "LDPE": {"min": 0.75, "typical": 1.5, "max": 3.0},
    "PP": {"min": 1.0, "typical": 2.0, "max": 3.0},
    "PS": {"min": 1.0, "typical": 1.5, "max": 3.5},
    "HIPS": {"min": 1.0, "typical": 1.5, "max": 3.5},
    "ABS": {"min": 1.25, "typical": 2.0, "max": 3.5},
    "SAN": {"min": 1.25, "typical": 2.0, "max": 3.5},
    "PVC": {"min": 1.25, "typical": 2.0, "max": 3.5},
    "PMMA": {"min": 1.5, "typical": 2.5, "max": 6.0},
    "PC": {"min": 1.0, "typical": 2.5, "max": 4.0},
    "POM": {"min": 0.75, "typical": 1.5, "max": 3.0},
    "PA6": {"min": 0.75, "typical": 1.5, "max": 3.0},
    "PA66": {"min": 0.75, "typical": 1.5, "max": 3.0},
    "PBT": {"min": 1.0, "typical": 2.0, "max": 3.0},
    "PET": {"min": 1.0, "typical": 2.0, "max": 4.0},
    "PPO": {"min": 1.25, "typical": 2.0, "max": 3.5},
    "PPS": {"min": 0.75, "typical": 1.5, "max": 3.0},
    "PEEK": {"min": 1.0, "typical": 2.0, "max": 3.0},
    "LCP": {"min": 0.5, "typical": 1.0, "max": 3.0},
}


# =============================================================================
# DFM RULES
# Source: Chapter 2 Decision Rules
# =============================================================================

class DFMRules:
    """
    DFM validation rules for plastic part design.
    
    Based on Injection Mold Design Engineering, Chapter 2.
    """
    
    # Rib design constraints
    RIB_HEIGHT_MAX_RATIO = 3.0  # H ≤ 3×T
    RIB_WIDTH_MIN_RATIO = 0.5  # W ≥ 0.5×T
    RIB_WIDTH_MAX_RATIO = 0.75  # W ≤ 0.75×T (to avoid sink marks)
    RIB_DRAFT_MIN = 0.5  # degrees
    RIB_DRAFT_MAX = 1.5  # degrees
    RIB_SPACING_MIN_RATIO = 2.0  # spacing ≥ 2×T
    RIB_RADIUS_MIN_RATIO = 0.125  # R ≥ 0.125×T at base
    RIB_RADIUS_MAX_RATIO = 0.25  # R ≤ 0.25×T at base
    
    # Boss design constraints
    BOSS_OD_RATIO = 2.0  # OD = 2×ID (for self-tapping screws)
    BOSS_WALL_RATIO = 0.6  # wall = 0.6×T
    BOSS_HEIGHT_MAX_RATIO = 2.5  # H ≤ 2.5×OD
    BOSS_DRAFT_MIN = 0.5  # degrees
    
    # Corner radius constraints
    CORNER_RADIUS_MIN_RATIO = 0.5  # R ≥ 0.5×T
    CORNER_RADIUS_MAX_RATIO = 0.75  # R ≤ 0.75×T
    
    # Draft angle constraints
    DRAFT_MIN_TEXTURED = 1.5  # degrees per 0.025mm texture depth
    DRAFT_MIN_POLISHED = 0.5  # degrees minimum
    
    # Wall thickness constraints
    WALL_VARIATION_MAX_RATIO = 0.25  # ±25% variation max
    
    def __init__(self):
        pass
    
    def validate_wall_thickness(
        self,
        wall_thickness: float,
        material: str,
        wall_thickness_variation: Optional[float] = None
    ) -> List[DFMViolation]:
        """
        Validate wall thickness against material recommendations.
        
        Args:
            wall_thickness: Nominal wall thickness in mm
            material: Material family (ABS, PP, PC, etc.)
            wall_thickness_variation: Max variation from nominal (optional)
        
        Returns:
            List of violations
        """
        violations = []
        
        # Normalize material
        mat_key = material.upper().split("-")[0].split("_")[0]
        
        limits = NOMINAL_WALL_THICKNESS.get(mat_key)
        if not limits:
            # Try partial match
            for key in NOMINAL_WALL_THICKNESS:
                if key in mat_key or mat_key in key:
                    limits = NOMINAL_WALL_THICKNESS[key]
                    break
        
        if limits:
            if wall_thickness < limits["min"]:
                violations.append(DFMViolation(
                    rule_id="RULE_CH2_001",
                    rule_name="Minimum Wall Thickness",
                    category=DFMCategory.WALL_THICKNESS,
                    severity=DFMSeverity.CRITICAL,
                    message=f"Wall thickness {wall_thickness}mm below minimum {limits['min']}mm for {mat_key}",
                    current_value=wall_thickness,
                    recommended_value=f"{limits['min']}-{limits['typical']}mm",
                    action=f"Increase wall thickness to at least {limits['min']}mm",
                    defect_risk=["short_shot", "weld_lines", "incomplete_fill"]
                ))
            
            elif wall_thickness > limits["max"]:
                violations.append(DFMViolation(
                    rule_id="RULE_CH2_002",
                    rule_name="Maximum Wall Thickness",
                    category=DFMCategory.WALL_THICKNESS,
                    severity=DFMSeverity.HIGH,
                    message=f"Wall thickness {wall_thickness}mm exceeds maximum {limits['max']}mm for {mat_key}",
                    current_value=wall_thickness,
                    recommended_value=f"{limits['typical']}-{limits['max']}mm",
                    action=f"Reduce wall thickness or use ribs for stiffness",
                    defect_risk=["sink_marks", "voids", "warpage", "long_cycle_time"]
                ))
        
        # Check wall thickness variation
        if wall_thickness_variation:
            max_var = wall_thickness * self.WALL_VARIATION_MAX_RATIO
            if wall_thickness_variation > max_var:
                violations.append(DFMViolation(
                    rule_id="RULE_CH2_003",
                    rule_name="Wall Thickness Uniformity",
                    category=DFMCategory.WALL_THICKNESS,
                    severity=DFMSeverity.HIGH,
                    message=f"Wall thickness variation {wall_thickness_variation}mm exceeds ±25% ({max_var}mm)",
                    current_value=wall_thickness_variation,
                    recommended_value=f"≤{max_var:.2f}mm",
                    action="Redesign for uniform wall thickness or add transitions",
                    defect_risk=["sink_marks", "warpage", "differential_shrinkage"]
                ))
        
        return violations
    
    def validate_rib_design(
        self,
        rib_height: float,
        rib_width: float,
        wall_thickness: float,
        rib_spacing: Optional[float] = None,
        draft_angle: Optional[float] = None,
        base_radius: Optional[float] = None
    ) -> List[DFMViolation]:
        """
        Validate rib design against DFM rules.
        
        Args:
            rib_height: Rib height in mm
            rib_width: Rib width at base in mm
            wall_thickness: Adjacent wall thickness in mm
            rib_spacing: Distance between ribs (optional)
            draft_angle: Rib draft angle in degrees (optional)
            base_radius: Fillet radius at rib base (optional)
        
        Returns:
            List of violations
        """
        violations = []
        
        # Height check: H ≤ 3×T
        max_height = self.RIB_HEIGHT_MAX_RATIO * wall_thickness
        if rib_height > max_height:
            violations.append(DFMViolation(
                rule_id="RULE_CH2_004",
                rule_name="Rib Height Limit",
                category=DFMCategory.RIB_DESIGN,
                severity=DFMSeverity.HIGH,
                message=f"Rib height {rib_height}mm exceeds 3×T limit ({max_height}mm)",
                current_value=rib_height,
                recommended_value=f"≤{max_height:.2f}mm",
                action="Reduce rib height or add support ribs",
                defect_risk=["rib_bowing", "difficult_ejection", "surface_defects"]
            ))
        
        # Width check: 0.5×T ≤ W ≤ 0.75×T
        min_width = self.RIB_WIDTH_MIN_RATIO * wall_thickness
        max_width = self.RIB_WIDTH_MAX_RATIO * wall_thickness
        
        if rib_width < min_width:
            violations.append(DFMViolation(
                rule_id="RULE_CH2_005a",
                rule_name="Rib Width Minimum",
                category=DFMCategory.RIB_DESIGN,
                severity=DFMSeverity.MEDIUM,
                message=f"Rib width {rib_width}mm below 0.5×T ({min_width}mm)",
                current_value=rib_width,
                recommended_value=f"{min_width:.2f}-{max_width:.2f}mm",
                action="Increase rib width for strength",
                defect_risk=["weak_rib", "incomplete_fill"]
            ))
        
        if rib_width > max_width:
            violations.append(DFMViolation(
                rule_id="RULE_CH2_005b",
                rule_name="Rib Width Maximum",
                category=DFMCategory.RIB_DESIGN,
                severity=DFMSeverity.HIGH,
                message=f"Rib width {rib_width}mm exceeds 0.75×T ({max_width}mm) - sink mark risk",
                current_value=rib_width,
                recommended_value=f"{min_width:.2f}-{max_width:.2f}mm",
                action="Reduce rib width to prevent sink marks opposite rib",
                defect_risk=["sink_marks"]
            ))
        
        # Spacing check: spacing ≥ 2×T
        if rib_spacing:
            min_spacing = self.RIB_SPACING_MIN_RATIO * wall_thickness
            if rib_spacing < min_spacing:
                violations.append(DFMViolation(
                    rule_id="RULE_CH2_006",
                    rule_name="Rib Spacing",
                    category=DFMCategory.RIB_DESIGN,
                    severity=DFMSeverity.MEDIUM,
                    message=f"Rib spacing {rib_spacing}mm below 2×T ({min_spacing}mm)",
                    current_value=rib_spacing,
                    recommended_value=f"≥{min_spacing:.2f}mm",
                    action="Increase rib spacing or reduce rib count",
                    defect_risk=["cooling_issues", "sink_marks"]
                ))
        
        # Draft angle check
        if draft_angle is not None:
            if draft_angle < self.RIB_DRAFT_MIN:
                violations.append(DFMViolation(
                    rule_id="RULE_CH2_007",
                    rule_name="Rib Draft Angle",
                    category=DFMCategory.RIB_DESIGN,
                    severity=DFMSeverity.HIGH,
                    message=f"Rib draft {draft_angle}° below minimum {self.RIB_DRAFT_MIN}°",
                    current_value=draft_angle,
                    recommended_value=f"{self.RIB_DRAFT_MIN}-{self.RIB_DRAFT_MAX}°",
                    action="Increase rib draft angle for ejection",
                    defect_risk=["ejection_problems", "surface_drag"]
                ))
        
        # Base radius check
        if base_radius is not None:
            min_radius = self.RIB_RADIUS_MIN_RATIO * wall_thickness
            max_radius = self.RIB_RADIUS_MAX_RATIO * wall_thickness
            
            if base_radius < min_radius:
                violations.append(DFMViolation(
                    rule_id="RULE_CH2_008",
                    rule_name="Rib Base Radius",
                    category=DFMCategory.RIB_DESIGN,
                    severity=DFMSeverity.MEDIUM,
                    message=f"Base radius {base_radius}mm below 0.125×T ({min_radius}mm)",
                    current_value=base_radius,
                    recommended_value=f"{min_radius:.2f}-{max_radius:.2f}mm",
                    action="Add fillet at rib base to reduce stress concentration",
                    defect_risk=["stress_concentration", "cracking"]
                ))
        
        return violations
    
    def validate_boss_design(
        self,
        outer_diameter: float,
        inner_diameter: float,
        height: float,
        wall_thickness: float,
        draft_angle: Optional[float] = None
    ) -> List[DFMViolation]:
        """
        Validate boss design for self-tapping screws.
        
        Args:
            outer_diameter: Boss outer diameter in mm
            inner_diameter: Boss inner (hole) diameter in mm
            height: Boss height in mm
            wall_thickness: Adjacent wall thickness in mm
            draft_angle: Boss draft angle in degrees (optional)
        
        Returns:
            List of violations
        """
        violations = []
        
        # OD/ID ratio check: OD = 2×ID
        expected_od = self.BOSS_OD_RATIO * inner_diameter
        od_tolerance = 0.2 * expected_od
        
        if outer_diameter < expected_od - od_tolerance:
            violations.append(DFMViolation(
                rule_id="RULE_CH2_009",
                rule_name="Boss Wall Thickness",
                category=DFMCategory.BOSS_DESIGN,
                severity=DFMSeverity.HIGH,
                message=f"Boss OD {outer_diameter}mm too thin for ID {inner_diameter}mm (expect OD=2×ID)",
                current_value=outer_diameter,
                recommended_value=f"~{expected_od:.2f}mm",
                action="Increase boss OD for screw holding strength",
                defect_risk=["boss_cracking", "screw_pullout"]
            ))
        
        # Height check: H ≤ 2.5×OD
        max_height = self.BOSS_HEIGHT_MAX_RATIO * outer_diameter
        if height > max_height:
            violations.append(DFMViolation(
                rule_id="RULE_CH2_010",
                rule_name="Boss Height",
                category=DFMCategory.BOSS_DESIGN,
                severity=DFMSeverity.MEDIUM,
                message=f"Boss height {height}mm exceeds 2.5×OD ({max_height}mm)",
                current_value=height,
                recommended_value=f"≤{max_height:.2f}mm",
                action="Reduce boss height or add support ribs",
                defect_risk=["boss_deflection", "ejection_issues"]
            ))
        
        # Boss wall vs nominal wall check
        boss_wall = (outer_diameter - inner_diameter) / 2
        expected_boss_wall = self.BOSS_WALL_RATIO * wall_thickness
        
        if boss_wall > expected_boss_wall * 1.5:
            violations.append(DFMViolation(
                rule_id="RULE_CH2_011",
                rule_name="Boss Wall vs Part Wall",
                category=DFMCategory.BOSS_DESIGN,
                severity=DFMSeverity.HIGH,
                message=f"Boss wall {boss_wall:.2f}mm too thick vs 0.6×T ({expected_boss_wall:.2f}mm)",
                current_value=boss_wall,
                recommended_value=f"~{expected_boss_wall:.2f}mm",
                action="Reduce boss wall thickness to prevent sink marks",
                defect_risk=["sink_marks"]
            ))
        
        # Draft check
        if draft_angle is not None and draft_angle < self.BOSS_DRAFT_MIN:
            violations.append(DFMViolation(
                rule_id="RULE_CH2_012",
                rule_name="Boss Draft Angle",
                category=DFMCategory.BOSS_DESIGN,
                severity=DFMSeverity.HIGH,
                message=f"Boss draft {draft_angle}° below minimum {self.BOSS_DRAFT_MIN}°",
                current_value=draft_angle,
                recommended_value=f"≥{self.BOSS_DRAFT_MIN}°",
                action="Add draft angle for ejection",
                defect_risk=["ejection_problems"]
            ))
        
        return violations
    
    def validate_draft_angle(
        self,
        draft_angle: float,
        surface_depth_mm: float = 0,
        is_textured: bool = False
    ) -> List[DFMViolation]:
        """
        Validate draft angle for ejection.
        
        Args:
            draft_angle: Draft angle in degrees
            surface_depth_mm: Texture depth in mm (if textured)
            is_textured: Whether surface is textured
        
        Returns:
            List of violations
        """
        violations = []
        
        if is_textured and surface_depth_mm > 0:
            # 1.5° per 0.025mm texture depth
            required_draft = self.DRAFT_MIN_TEXTURED * (surface_depth_mm / 0.025)
            
            if draft_angle < required_draft:
                violations.append(DFMViolation(
                    rule_id="RULE_CH2_013",
                    rule_name="Textured Surface Draft",
                    category=DFMCategory.DRAFT_ANGLE,
                    severity=DFMSeverity.HIGH,
                    message=f"Draft {draft_angle}° insufficient for {surface_depth_mm}mm texture depth",
                    current_value=draft_angle,
                    recommended_value=f"≥{required_draft:.1f}°",
                    action=f"Increase draft to {required_draft:.1f}° for textured surface",
                    defect_risk=["surface_drag", "texture_damage"]
                ))
        else:
            # Polished surface minimum
            if draft_angle < self.DRAFT_MIN_POLISHED:
                violations.append(DFMViolation(
                    rule_id="RULE_CH2_014",
                    rule_name="Minimum Draft Angle",
                    category=DFMCategory.DRAFT_ANGLE,
                    severity=DFMSeverity.HIGH,
                    message=f"Draft {draft_angle}° below minimum {self.DRAFT_MIN_POLISHED}°",
                    current_value=draft_angle,
                    recommended_value=f"≥{self.DRAFT_MIN_POLISHED}°",
                    action="Add minimum draft angle for ejection",
                    defect_risk=["ejection_problems", "surface_defects"]
                ))
        
        return violations
    
    def validate_all(
        self,
        part_data: Dict[str, Any]
    ) -> DFMValidationResult:
        """
        Run all DFM validations on part data.
        
        Args:
            part_data: Dictionary with part geometry and material info
                - material: Material family
                - wall_thickness: Nominal wall thickness
                - ribs: List of {height, width, spacing, draft, radius}
                - bosses: List of {od, id, height, draft}
                - draft_angles: List of {angle, textured, depth}
        
        Returns:
            DFMValidationResult with all violations
        """
        all_violations = []
        warnings = []
        
        # Wall thickness validation
        if "wall_thickness" in part_data and "material" in part_data:
            violations = self.validate_wall_thickness(
                wall_thickness=part_data["wall_thickness"],
                material=part_data["material"],
                wall_thickness_variation=part_data.get("wall_thickness_variation")
            )
            all_violations.extend(violations)
        
        # Rib validation
        for rib in part_data.get("ribs", []):
            violations = self.validate_rib_design(
                rib_height=rib["height"],
                rib_width=rib["width"],
                wall_thickness=part_data.get("wall_thickness", 2.0),
                rib_spacing=rib.get("spacing"),
                draft_angle=rib.get("draft"),
                base_radius=rib.get("radius")
            )
            all_violations.extend(violations)
        
        # Boss validation
        for boss in part_data.get("bosses", []):
            violations = self.validate_boss_design(
                outer_diameter=boss["od"],
                inner_diameter=boss["id"],
                height=boss["height"],
                wall_thickness=part_data.get("wall_thickness", 2.0),
                draft_angle=boss.get("draft")
            )
            all_violations.extend(violations)
        
        # Draft angle validation
        for draft in part_data.get("draft_angles", []):
            violations = self.validate_draft_angle(
                draft_angle=draft["angle"],
                surface_depth_mm=draft.get("depth", 0),
                is_textured=draft.get("textured", False)
            )
            all_violations.extend(violations)
        
        # Calculate DFM score
        score = 100.0
        for v in all_violations:
            if v.severity == DFMSeverity.CRITICAL:
                score -= 25
            elif v.severity == DFMSeverity.HIGH:
                score -= 15
            elif v.severity == DFMSeverity.MEDIUM:
                score -= 8
            else:
                score -= 3
        
        score = max(0, score)
        passed = len([v for v in all_violations if v.severity in [DFMSeverity.CRITICAL, DFMSeverity.HIGH]]) == 0
        
        return DFMValidationResult(
            passed=passed,
            violations=all_violations,
            warnings=warnings,
            score=score
        )


# Singleton instance
_dfm_rules: Optional[DFMRules] = None


def get_dfm_rules() -> DFMRules:
    """Get or create DFMRules instance."""
    global _dfm_rules
    if _dfm_rules is None:
        _dfm_rules = DFMRules()
    return _dfm_rules


def validate_dfm(part_data: Dict[str, Any]) -> DFMValidationResult:
    """Convenience function to validate DFM."""
    return get_dfm_rules().validate_all(part_data)
