"""
Surface Finish Database.

SPI standards, textures, and draft angle calculations for injection molding.
Source: Injection Mold Design Engineering, Chapter 2, Tables 2.1-2.3
"""

from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum


class SPIFinishLevel(str, Enum):
    """SPI Surface Finish Classifications."""
    A1 = "A1"  # Mirror finish (#3 diamond polish)
    A2 = "A2"  # High polish (#6 diamond polish)
    A3 = "A3"  # High polish (#15 diamond polish)
    B1 = "B1"  # Fine finish (#600 grit cloth)
    B2 = "B2"  # Fine finish (#400 grit cloth)
    B3 = "B3"  # Fine finish (#320 grit cloth)
    C1 = "C1"  # Medium finish (#600 stone)
    C2 = "C2"  # Medium finish (#400 stone)
    C3 = "C3"  # Medium finish (#320 stone)
    D1 = "D1"  # Textured finish (#600 oxide blast)
    D2 = "D2"  # Textured finish (#240 oxide blast)
    D3 = "D3"  # Textured finish (#24 oxide blast)


class CostLevel(str, Enum):
    """Relative cost levels for surface finishes."""
    VERY_HIGH = "very_high"
    HIGH = "high"
    MEDIUM_HIGH = "medium_high"
    MEDIUM = "medium"
    LOW_MEDIUM = "low_medium"
    LOW = "low"


@dataclass
class SPIFinish:
    """SPI Surface Finish specification."""
    level: SPIFinishLevel
    finishing_method: str
    microfinish_um: float  # µm
    surface_roughness_um: float  # Ra in µm
    appearance: str
    cost_level: CostLevel
    min_draft_angle: float  # degrees
    
    @property
    def texture_draft_adjustment(self) -> float:
        """Additional draft angle needed for this finish."""
        # +1° per 20 µm roughness
        return self.surface_roughness_um / 20.0


@dataclass
class TextureType:
    """Mold texture specification."""
    name: str
    depth_um: float  # µm
    spi_required: str  # Minimum SPI level before texturing
    application: str
    notes: str
    
    @property
    def additional_draft(self) -> float:
        """Additional draft angle required for texture depth."""
        # +1° per 20 µm texture depth
        return self.depth_um / 20.0


# =============================================================================
# SPI FINISH DATABASE
# Source: Chapter 2, Table 2.1
# =============================================================================

SPI_FINISHES: Dict[SPIFinishLevel, SPIFinish] = {
    SPIFinishLevel.A1: SPIFinish(
        level=SPIFinishLevel.A1,
        finishing_method="#3 diamond polish",
        microfinish_um=1.0,
        surface_roughness_um=0.01,
        appearance="Mirror finish",
        cost_level=CostLevel.VERY_HIGH,
        min_draft_angle=0.5
    ),
    SPIFinishLevel.A2: SPIFinish(
        level=SPIFinishLevel.A2,
        finishing_method="#6 diamond polish",
        microfinish_um=1.5,
        surface_roughness_um=0.02,
        appearance="High polish",
        cost_level=CostLevel.VERY_HIGH,
        min_draft_angle=0.5
    ),
    SPIFinishLevel.A3: SPIFinish(
        level=SPIFinishLevel.A3,
        finishing_method="#15 diamond polish",
        microfinish_um=2.0,
        surface_roughness_um=0.04,
        appearance="High polish",
        cost_level=CostLevel.HIGH,
        min_draft_angle=0.5
    ),
    SPIFinishLevel.B1: SPIFinish(
        level=SPIFinishLevel.B1,
        finishing_method="#600 grit cloth",
        microfinish_um=4.0,
        surface_roughness_um=0.08,
        appearance="Fine finish",
        cost_level=CostLevel.HIGH,
        min_draft_angle=0.5
    ),
    SPIFinishLevel.B2: SPIFinish(
        level=SPIFinishLevel.B2,
        finishing_method="#400 grit cloth",
        microfinish_um=5.0,
        surface_roughness_um=0.10,
        appearance="Fine finish",
        cost_level=CostLevel.MEDIUM_HIGH,
        min_draft_angle=0.5
    ),
    SPIFinishLevel.B3: SPIFinish(
        level=SPIFinishLevel.B3,
        finishing_method="#320 grit cloth",
        microfinish_um=6.0,
        surface_roughness_um=0.12,
        appearance="Fine finish",
        cost_level=CostLevel.MEDIUM_HIGH,
        min_draft_angle=1.0
    ),
    SPIFinishLevel.C1: SPIFinish(
        level=SPIFinishLevel.C1,
        finishing_method="#600 stone",
        microfinish_um=8.0,
        surface_roughness_um=0.20,
        appearance="Medium finish",
        cost_level=CostLevel.MEDIUM,
        min_draft_angle=1.0
    ),
    SPIFinishLevel.C2: SPIFinish(
        level=SPIFinishLevel.C2,
        finishing_method="#400 stone",
        microfinish_um=10.0,
        surface_roughness_um=0.25,
        appearance="Medium finish",
        cost_level=CostLevel.MEDIUM,
        min_draft_angle=1.0
    ),
    SPIFinishLevel.C3: SPIFinish(
        level=SPIFinishLevel.C3,
        finishing_method="#320 stone",
        microfinish_um=12.0,
        surface_roughness_um=0.30,
        appearance="Medium finish",
        cost_level=CostLevel.MEDIUM,
        min_draft_angle=1.5
    ),
    SPIFinishLevel.D1: SPIFinish(
        level=SPIFinishLevel.D1,
        finishing_method="#600 oxide blast",
        microfinish_um=20.0,
        surface_roughness_um=0.50,
        appearance="Light textured",
        cost_level=CostLevel.LOW_MEDIUM,
        min_draft_angle=1.5
    ),
    SPIFinishLevel.D2: SPIFinish(
        level=SPIFinishLevel.D2,
        finishing_method="#240 oxide blast",
        microfinish_um=30.0,
        surface_roughness_um=0.80,
        appearance="Coarse finish",
        cost_level=CostLevel.LOW_MEDIUM,
        min_draft_angle=2.0
    ),
    SPIFinishLevel.D3: SPIFinish(
        level=SPIFinishLevel.D3,
        finishing_method="#24 oxide blast",
        microfinish_um=160.0,
        surface_roughness_um=4.0,
        appearance="Sand-blasted finish",
        cost_level=CostLevel.LOW,
        min_draft_angle=2.0
    ),
}


# =============================================================================
# TEXTURE DATABASE
# Source: Chapter 2, Table 2.2
# =============================================================================

TEXTURES: Dict[str, TextureType] = {
    "sand": TextureType(
        name="Sand",
        depth_um=50,
        spi_required="B",
        application="General purpose, hides minor defects",
        notes="Shallow texture for fine appearance"
    ),
    "fine_leather": TextureType(
        name="Fine Leather",
        depth_um=75,
        spi_required="B",
        application="Light leather appearance",
        notes="Shallow leather texture"
    ),
    "leather": TextureType(
        name="Leather",
        depth_um=125,
        spi_required="C",
        application="Automotive interiors, upholstery appearance",
        notes="Medium depth texture"
    ),
    "netting": TextureType(
        name="Netting",
        depth_um=150,
        spi_required="C",
        application="Grip surfaces, sporty appearance",
        notes="Medium-rough texture"
    ),
    "deep_leather": TextureType(
        name="Deep Leather",
        depth_um=200,
        spi_required="C",
        application="Heavy leather grain appearance",
        notes="Deep texture"
    ),
    "wood_grain": TextureType(
        name="Wood grain",
        depth_um=250,
        spi_required="D",
        application="Furniture, decorative panels",
        notes="Deep texture for natural wood appearance"
    ),
}


# =============================================================================
# DRAFT ANGLE EXAMPLES
# Source: Chapter 2, Table 2.3
# =============================================================================

DRAFT_EXAMPLES: List[Dict[str, Any]] = [
    {
        "surface_finish": "Class A1",
        "resin": "Acrylic (PMMA)",
        "roughness_um": 0.01,
        "draft_angle": 0.5,
        "notes": "Mirror finish, minimal roughness"
    },
    {
        "surface_finish": "Class B3",
        "resin": "ABS",
        "roughness_um": 0.12,
        "draft_angle": 1.5,
        "notes": "Fine finish, standard unfilled resin"
    },
    {
        "surface_finish": "Sand texture",
        "resin": "PC-GF20",
        "roughness_um": 50.0,
        "draft_angle": 2.0,
        "notes": "Texture + glass-filled material increases draft"
    },
    {
        "surface_finish": "Leather texture",
        "resin": "Soft PVC",
        "roughness_um": 125.0,
        "draft_angle": 4.0,
        "notes": "Deep texture with flexible material"
    },
    {
        "surface_finish": "Leather texture",
        "resin": "ABS",
        "roughness_um": 125.0,
        "draft_angle": 7.5,
        "notes": "Deep texture with rigid material requires more draft"
    },
]


# =============================================================================
# QUERY AND CALCULATION FUNCTIONS
# =============================================================================

def get_spi_finish(level: str) -> Optional[SPIFinish]:
    """
    Get SPI finish by level.
    
    Args:
        level: SPI level (A1, A2, ..., D3)
    
    Returns:
        SPIFinish or None
    """
    try:
        spi_level = SPIFinishLevel(level.upper())
        return SPI_FINISHES.get(spi_level)
    except ValueError:
        # Try partial match
        for spi_level, finish in SPI_FINISHES.items():
            if level.upper() in spi_level.value:
                return finish
        return None


def get_texture(name: str) -> Optional[TextureType]:
    """
    Get texture by name.
    
    Args:
        name: Texture name (sand, leather, wood_grain, etc.)
    
    Returns:
        TextureType or None
    """
    key = name.lower().replace(" ", "_").replace("-", "_")
    
    if key in TEXTURES:
        return TEXTURES[key]
    
    # Partial match
    for k, v in TEXTURES.items():
        if key in k or k in key:
            return v
        if key in v.name.lower():
            return v
    
    return None


def calculate_draft_angle(
    base_draft: float = 1.0,
    texture_depth_um: float = 0,
    surface_roughness_um: float = 0,
    is_glass_filled: bool = False,
    is_flexible: bool = False,
    is_core_side: bool = False
) -> Dict[str, Any]:
    """
    Calculate required draft angle for surface and material.
    
    Formula: φ_draft = φ_base + (Δr / 20)
    Where Δr is texture depth or surface roughness in µm
    
    Args:
        base_draft: Base draft angle in degrees (default 1.0)
        texture_depth_um: Texture depth in µm
        surface_roughness_um: Surface roughness Ra in µm
        is_glass_filled: True for glass-filled materials (+0.5°)
        is_flexible: True for flexible materials (soft PVC, TPE) (-0.5°)
        is_core_side: True for core side (shrinks onto core) (+0.5°)
    
    Returns:
        Draft angle calculation result
    """
    
    # Use max of texture depth and roughness
    roughness = max(texture_depth_um, surface_roughness_um)
    
    # Calculate texture adjustment: +1° per 20 µm
    texture_adjustment = roughness / 20.0
    
    # Material adjustments
    material_adjustment = 0.0
    adjustments = []
    
    if is_glass_filled:
        material_adjustment += 0.5
        adjustments.append("+0.5° for glass-filled material")
    
    if is_flexible:
        material_adjustment -= 0.5
        adjustments.append("-0.5° for flexible material")
    
    if is_core_side:
        material_adjustment += 0.5
        adjustments.append("+0.5° for core side (shrinkage onto core)")
    
    # Total draft
    total_draft = base_draft + texture_adjustment + material_adjustment
    total_draft = max(0.5, total_draft)  # Minimum 0.5°
    
    return {
        "base_draft_degrees": base_draft,
        "texture_roughness_um": roughness,
        "texture_adjustment_degrees": round(texture_adjustment, 2),
        "material_adjustment_degrees": round(material_adjustment, 2),
        "total_draft_degrees": round(total_draft, 2),
        "adjustments": adjustments,
        "formula": "φ = φ_base + (roughness_µm / 20)",
        "recommendation": f"{total_draft:.1f}° minimum draft angle"
    }


def select_surface_finish(
    appearance: str = "standard",
    hides_defects: bool = False,
    optical: bool = False,
    max_cost_level: Optional[str] = None
) -> List[Dict[str, Any]]:
    """
    Select appropriate surface finish based on requirements.
    
    Args:
        appearance: "mirror", "polished", "fine", "medium", "textured"
        hides_defects: True if finish should hide defects
        optical: True for optical clarity parts
        max_cost_level: Maximum cost level (low, medium, high, very_high)
    
    Returns:
        List of suitable finishes sorted by recommendation
    """
    
    results = []
    
    cost_order = {
        CostLevel.LOW: 1,
        CostLevel.LOW_MEDIUM: 2,
        CostLevel.MEDIUM: 3,
        CostLevel.MEDIUM_HIGH: 4,
        CostLevel.HIGH: 5,
        CostLevel.VERY_HIGH: 6
    }
    
    max_cost = 6  # Default allow all
    if max_cost_level:
        cost_map = {
            "low": 2,
            "medium": 4,
            "high": 5,
            "very_high": 6
        }
        max_cost = cost_map.get(max_cost_level.lower(), 6)
    
    for level, finish in SPI_FINISHES.items():
        score = 50
        reasons = []
        
        # Cost check
        if cost_order[finish.cost_level] > max_cost:
            continue
        
        # Appearance matching
        if appearance.lower() == "mirror" and "Mirror" in finish.appearance:
            score += 40
            reasons.append("Mirror finish requested")
        elif appearance.lower() in ["polished", "high"] and "polish" in finish.appearance.lower():
            score += 30
            reasons.append("Polished finish")
        elif appearance.lower() == "fine" and "Fine" in finish.appearance:
            score += 30
            reasons.append("Fine finish")
        elif appearance.lower() == "medium" and "Medium" in finish.appearance:
            score += 30
            reasons.append("Medium finish")
        elif appearance.lower() == "textured" and level.value.startswith("D"):
            score += 30
            reasons.append("Textured finish")
        
        # Hides defects preference
        if hides_defects:
            if level.value.startswith("D"):
                score += 25
                reasons.append("Textured surface hides defects")
            elif level.value.startswith("C"):
                score += 15
                reasons.append("Medium finish reduces defect visibility")
            elif level.value.startswith("A"):
                score -= 20
                reasons.append("Warning: High polish makes defects very visible")
        
        # Optical parts
        if optical:
            if level.value in ["A1", "A2"]:
                score += 35
                reasons.append("Required for optical clarity")
            else:
                score -= 30
                reasons.append("Not suitable for optical parts")
        
        if reasons:
            results.append({
                "level": level.value,
                "finish": finish.appearance,
                "method": finish.finishing_method,
                "roughness_um": finish.surface_roughness_um,
                "min_draft": finish.min_draft_angle,
                "cost_level": finish.cost_level.value,
                "score": score,
                "reasons": reasons
            })
    
    # Sort by score
    results.sort(key=lambda x: x["score"], reverse=True)
    
    return results[:5]


def get_texture_draft_requirements(texture_name: str, material: str = "ABS") -> Dict[str, Any]:
    """
    Get draft angle requirements for a specific texture.
    
    Args:
        texture_name: Texture name
        material: Material type for adjustment
    
    Returns:
        Draft requirements with recommendations
    """
    
    texture = get_texture(texture_name)
    
    if not texture:
        return {"error": f"Texture '{texture_name}' not found"}
    
    # Material-specific adjustments
    is_flexible = material.lower() in ["pvc_soft", "soft_pvc", "tpe", "tpu", "silicone"]
    is_glass_filled = "gf" in material.lower() or "glass" in material.lower()
    
    draft = calculate_draft_angle(
        base_draft=1.0,
        texture_depth_um=texture.depth_um,
        is_glass_filled=is_glass_filled,
        is_flexible=is_flexible
    )
    
    return {
        "texture": texture.name,
        "depth_um": texture.depth_um,
        "spi_required_before_texture": texture.spi_required,
        "material": material,
        "required_draft_degrees": draft["total_draft_degrees"],
        "draft_breakdown": draft,
        "application": texture.application,
        "notes": texture.notes
    }


def compare_finishes(level1: str, level2: str) -> Dict[str, Any]:
    """
    Compare two SPI finish levels.
    
    Args:
        level1: First SPI level
        level2: Second SPI level
    
    Returns:
        Comparison table
    """
    
    finish1 = get_spi_finish(level1)
    finish2 = get_spi_finish(level2)
    
    if not finish1:
        return {"error": f"Finish '{level1}' not found"}
    if not finish2:
        return {"error": f"Finish '{level2}' not found"}
    
    return {
        "finishes": [level1, level2],
        "comparison": {
            "Method": [finish1.finishing_method, finish2.finishing_method],
            "Appearance": [finish1.appearance, finish2.appearance],
            "Roughness (µm)": [finish1.surface_roughness_um, finish2.surface_roughness_um],
            "Min Draft (°)": [finish1.min_draft_angle, finish2.min_draft_angle],
            "Cost Level": [finish1.cost_level.value, finish2.cost_level.value]
        },
        "roughness_ratio": round(max(finish1.surface_roughness_um, finish2.surface_roughness_um) / 
                                 max(0.001, min(finish1.surface_roughness_um, finish2.surface_roughness_um)), 1)
    }


def list_all_finishes() -> List[Dict[str, Any]]:
    """List all SPI finishes with key properties."""
    
    results = []
    for level, finish in SPI_FINISHES.items():
        results.append({
            "level": level.value,
            "method": finish.finishing_method,
            "microfinish_um": finish.microfinish_um,
            "roughness_um": finish.surface_roughness_um,
            "appearance": finish.appearance,
            "cost": finish.cost_level.value,
            "min_draft": finish.min_draft_angle
        })
    
    return results


def list_all_textures() -> List[Dict[str, Any]]:
    """List all textures with draft requirements."""
    
    results = []
    for key, texture in TEXTURES.items():
        results.append({
            "texture": texture.name,
            "depth_um": texture.depth_um,
            "additional_draft": round(texture.additional_draft, 1),
            "spi_required": texture.spi_required,
            "application": texture.application
        })
    
    return results
