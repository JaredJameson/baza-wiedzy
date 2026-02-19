"""
Mold Materials Database.

Properties of mold steels and non-ferrous metals from Injection Mold Design Engineering.
Source: Appendix B - Mold Material Properties
"""

from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from enum import Enum
from functools import lru_cache


class MoldMaterialCategory(str, Enum):
    """Categories of mold materials."""
    NONFERROUS = "nonferrous"
    COMMON_STEEL = "common_steel"
    PREMIUM_STEEL = "premium_steel"


@dataclass
class MoldMaterial:
    """Mold material properties."""
    material: str
    category: MoldMaterialCategory
    description: str
    cost_per_kg: float  # USD/kg
    cost_per_cm3: float  # USD/cm³
    ultimate_strength_mpa: float
    modulus_mpa: Optional[float]
    yield_stress_mpa: Optional[float]
    hardness_hb: float
    thermal_conductivity: float  # W/m°C
    density_kg_m3: Optional[float]
    machining_rate_m3_h: float  # m³/h
    
    @property
    def relative_machinability(self) -> str:
        """Relative machinability rating."""
        if self.machining_rate_m3_h >= 0.005:
            return "excellent"
        elif self.machining_rate_m3_h >= 0.002:
            return "good"
        elif self.machining_rate_m3_h >= 0.001:
            return "moderate"
        else:
            return "difficult"
    
    @property
    def application_recommendation(self) -> str:
        """Recommended application based on properties."""
        if self.category == MoldMaterialCategory.NONFERROUS:
            if "Cu" in self.material:
                return "Core inserts requiring high thermal conductivity"
            else:
                return "Prototype molds, low-volume production (<10,000 shots)"
        elif self.category == MoldMaterialCategory.COMMON_STEEL:
            if self.material == "P20":
                return "General purpose production molds (100,000-500,000 shots)"
            elif self.material == "4140":
                return "Medium-duty molds with good fatigue resistance"
            else:
                return "Low-cost molds, mold bases"
        else:  # Premium steel
            if self.material == "H13":
                return "High-temperature, high-wear applications (1M+ shots)"
            elif self.material == "D2":
                return "Abrasive materials (glass-filled), high wear"
            elif self.material == "SS420":
                return "Corrosive materials (PVC, flame retardants), optical parts"
            elif self.material == "S7":
                return "High-impact applications, slides and lifters"
            else:
                return "Special high-performance applications"


# =============================================================================
# MOLD MATERIALS DATABASE
# Source: Injection Mold Design Engineering, Appendix B
# =============================================================================

MOLD_MATERIALS: Dict[str, MoldMaterial] = {
    # Nonferrous metals (Appendix B.1)
    "AL_7075_T6": MoldMaterial(
        material="Al 7075-T6",
        category=MoldMaterialCategory.NONFERROUS,
        description="Aircraft grade aluminum alloy with high strength and corrosion resistance",
        cost_per_kg=26.9,
        cost_per_cm3=0.076,
        ultimate_strength_mpa=565,
        modulus_mpa=71000,
        yield_stress_mpa=421,
        hardness_hb=150,
        thermal_conductivity=130,
        density_kg_m3=2810,
        machining_rate_m3_h=0.0091
    ),
    "AL_QC10": MoldMaterial(
        material="Al QC-10",
        category=MoldMaterialCategory.NONFERROUS,
        description="Aluminum alloy developed for molds with higher strength, hardness, and conductivity",
        cost_per_kg=20.7,
        cost_per_cm3=0.058,
        ultimate_strength_mpa=579,
        modulus_mpa=70000,
        yield_stress_mpa=525,
        hardness_hb=160,
        thermal_conductivity=160,
        density_kg_m3=2850,
        machining_rate_m3_h=0.0091
    ),
    "CU_17200": MoldMaterial(
        material="Cu 17200",
        category=MoldMaterialCategory.NONFERROUS,
        description="Beryllium-free copper alloy with high strength and thermal conductivity",
        cost_per_kg=61.2,
        cost_per_cm3=0.531,
        ultimate_strength_mpa=689,
        modulus_mpa=120000,
        yield_stress_mpa=517,
        hardness_hb=210,
        thermal_conductivity=259,
        density_kg_m3=8690,
        machining_rate_m3_h=0.0014
    ),
    
    # Common mold steels (Appendix B.2)
    "STEEL_1045": MoldMaterial(
        material="1045",
        category=MoldMaterialCategory.COMMON_STEEL,
        description="High strength carbon steel, low cost but poor corrosion and wear resistance",
        cost_per_kg=4.8,
        cost_per_cm3=0.037,
        ultimate_strength_mpa=752,
        modulus_mpa=207000,
        yield_stress_mpa=647,
        hardness_hb=225,
        thermal_conductivity=49.8,
        density_kg_m3=7850,
        machining_rate_m3_h=0.0021
    ),
    "STEEL_4140": MoldMaterial(
        material="4140",
        category=MoldMaterialCategory.COMMON_STEEL,
        description="Chrome alloyed steel with good fatigue, abrasion, and impact resistance",
        cost_per_kg=10.3,
        cost_per_cm3=0.081,
        ultimate_strength_mpa=778,
        modulus_mpa=200000,
        yield_stress_mpa=669,
        hardness_hb=259,
        thermal_conductivity=42.7,
        density_kg_m3=7850,
        machining_rate_m3_h=0.0012
    ),
    "P20": MoldMaterial(
        material="P20",
        category=MoldMaterialCategory.COMMON_STEEL,
        description="Common mold steel with good fatigue, abrasion, and impact resistance",
        cost_per_kg=11.6,
        cost_per_cm3=0.091,
        ultimate_strength_mpa=965,
        modulus_mpa=205000,
        yield_stress_mpa=830,
        hardness_hb=300,
        thermal_conductivity=32,
        density_kg_m3=7820,
        machining_rate_m3_h=0.001
    ),
    
    # Premium mold steels (Appendix B.3)
    "A6": MoldMaterial(
        material="A6",
        category=MoldMaterialCategory.PREMIUM_STEEL,
        description="Heat treatable to be very hard with good wear resistance and fatigue life",
        cost_per_kg=20.6,
        cost_per_cm3=0.165,
        ultimate_strength_mpa=2380,
        modulus_mpa=None,
        yield_stress_mpa=None,
        hardness_hb=650,
        thermal_conductivity=27,
        density_kg_m3=None,
        machining_rate_m3_h=0.0007
    ),
    "D2": MoldMaterial(
        material="D2",
        category=MoldMaterialCategory.PREMIUM_STEEL,
        description="High carbon/chrome steel for wear and abrasion resistance",
        cost_per_kg=19.7,
        cost_per_cm3=0.151,
        ultimate_strength_mpa=2200,
        modulus_mpa=None,
        yield_stress_mpa=None,
        hardness_hb=685,
        thermal_conductivity=21,
        density_kg_m3=None,
        machining_rate_m3_h=0.0007
    ),
    "H13": MoldMaterial(
        material="H13",
        category=MoldMaterialCategory.PREMIUM_STEEL,
        description="Heavily alloyed, hard steel with excellent temperature and wear resistance",
        cost_per_kg=46.7,
        cost_per_cm3=0.364,
        ultimate_strength_mpa=1990,
        modulus_mpa=None,
        yield_stress_mpa=None,
        hardness_hb=528,
        thermal_conductivity=24.3,
        density_kg_m3=None,
        machining_rate_m3_h=0.0002
    ),
    "S7": MoldMaterial(
        material="S7",
        category=MoldMaterialCategory.PREMIUM_STEEL,
        description="Excellent toughness and high strength but lower wear resistance",
        cost_per_kg=25.5,
        cost_per_cm3=0.199,
        ultimate_strength_mpa=1620,
        modulus_mpa=None,
        yield_stress_mpa=None,
        hardness_hb=369,
        thermal_conductivity=29,
        density_kg_m3=None,
        machining_rate_m3_h=0.001
    ),
    "SS420": MoldMaterial(
        material="SS420",
        category=MoldMaterialCategory.PREMIUM_STEEL,
        description="Excellent polishability and corrosion resistance with good hardness",
        cost_per_kg=63.6,
        cost_per_cm3=0.496,
        ultimate_strength_mpa=655,
        modulus_mpa=None,
        yield_stress_mpa=None,
        hardness_hb=195,
        thermal_conductivity=24.9,
        density_kg_m3=None,
        machining_rate_m3_h=0.0013
    )
}


# =============================================================================
# QUERY FUNCTIONS
# =============================================================================

@lru_cache(maxsize=200)
def get_mold_material(material_name: str) -> Optional[MoldMaterial]:
    """
    Get mold material by name (cached).

    Args:
        material_name: Material identifier (e.g., "P20", "H13", "Al 7075-T6")

    Returns:
        MoldMaterial or None if not found
    """
    # Normalize name
    key = material_name.upper().replace(" ", "_").replace("-", "_")

    # Direct lookup
    if key in MOLD_MATERIALS:
        return MOLD_MATERIALS[key]

    # Try with STEEL_ prefix
    if f"STEEL_{key}" in MOLD_MATERIALS:
        return MOLD_MATERIALS[f"STEEL_{key}"]

    # Try with AL_ prefix
    if f"AL_{key}" in MOLD_MATERIALS:
        return MOLD_MATERIALS[f"AL_{key}"]

    # Partial match
    for k, v in MOLD_MATERIALS.items():
        if key in k or k in key:
            return v
        if key in v.material.upper().replace(" ", "_").replace("-", "_"):
            return v

    return None


@lru_cache(maxsize=10)
def get_materials_by_category(category: MoldMaterialCategory) -> List[MoldMaterial]:
    """Get all materials in a category (cached)."""
    return [m for m in MOLD_MATERIALS.values() if m.category == category]


def select_mold_material(
    production_volume: int,
    requires_corrosion_resistance: bool = False,
    requires_high_thermal_conductivity: bool = False,
    material_is_abrasive: bool = False,
    max_cost_per_kg: Optional[float] = None
) -> List[Dict[str, Any]]:
    """
    Select suitable mold materials based on requirements.
    
    Args:
        production_volume: Expected number of shots
        requires_corrosion_resistance: For PVC, flame retardants
        requires_high_thermal_conductivity: For fast cooling
        material_is_abrasive: For glass-filled materials
        max_cost_per_kg: Budget constraint
    
    Returns:
        List of suitable materials with scores
    """
    
    results = []
    
    for key, mat in MOLD_MATERIALS.items():
        score = 50  # Base score
        reasons = []
        
        # Production volume scoring
        if production_volume < 10000:
            if mat.category == MoldMaterialCategory.NONFERROUS:
                score += 30
                reasons.append("Aluminum ideal for low-volume/prototype")
        elif production_volume < 100000:
            if mat.category == MoldMaterialCategory.COMMON_STEEL:
                score += 25
                reasons.append("Common steel good for medium volume")
        elif production_volume < 500000:
            if mat.material == "P20":
                score += 30
                reasons.append("P20 standard for production molds")
            elif mat.category == MoldMaterialCategory.PREMIUM_STEEL:
                score += 20
                reasons.append("Premium steel for high volume")
        else:  # > 500,000 shots
            if mat.category == MoldMaterialCategory.PREMIUM_STEEL:
                score += 35
                reasons.append("Premium steel required for 500K+ shots")
        
        # Corrosion resistance
        if requires_corrosion_resistance:
            if mat.material == "SS420":
                score += 40
                reasons.append("SS420 excellent for corrosive materials")
            elif mat.category == MoldMaterialCategory.NONFERROUS:
                score += 15
                reasons.append("Non-ferrous has good corrosion resistance")
            elif mat.category == MoldMaterialCategory.COMMON_STEEL:
                score -= 20
                reasons.append("Carbon steel poor for corrosive materials")
        
        # Thermal conductivity
        if requires_high_thermal_conductivity:
            if mat.thermal_conductivity >= 100:
                score += 35
                reasons.append(f"High thermal conductivity ({mat.thermal_conductivity} W/m°C)")
            elif mat.thermal_conductivity >= 40:
                score += 15
                reasons.append("Moderate thermal conductivity")
        
        # Abrasive materials
        if material_is_abrasive:
            if mat.material in ["D2", "H13"]:
                score += 40
                reasons.append("Excellent wear resistance for abrasive materials")
            elif mat.hardness_hb >= 500:
                score += 25
                reasons.append(f"High hardness ({mat.hardness_hb} HB) for wear")
            elif mat.category == MoldMaterialCategory.NONFERROUS:
                score -= 30
                reasons.append("Aluminum not suitable for abrasive materials")
        
        # Cost constraint
        if max_cost_per_kg and mat.cost_per_kg > max_cost_per_kg:
            score -= 50
            reasons.append(f"Exceeds budget (${mat.cost_per_kg}/kg > ${max_cost_per_kg}/kg)")
        
        if score > 40:  # Threshold for recommendation
            results.append({
                "material": mat.material,
                "category": mat.category.value,
                "score": score,
                "reasons": reasons,
                "cost_per_kg": mat.cost_per_kg,
                "hardness_hb": mat.hardness_hb,
                "thermal_conductivity": mat.thermal_conductivity,
                "application": mat.application_recommendation
            })
    
    # Sort by score
    results.sort(key=lambda x: x["score"], reverse=True)
    
    return results[:5]  # Top 5


def estimate_mold_material_cost(
    material_name: str,
    volume_cm3: float
) -> Dict[str, Any]:
    """
    Estimate material cost for mold.
    
    Args:
        material_name: Material identifier
        volume_cm3: Estimated mold volume in cm³
    
    Returns:
        Cost estimate with machining time
    """
    
    mat = get_mold_material(material_name)
    
    if not mat:
        return {"error": f"Material '{material_name}' not found"}
    
    material_cost = mat.cost_per_cm3 * volume_cm3
    machining_time_h = volume_cm3 / (mat.machining_rate_m3_h * 1e6)  # Convert m³ to cm³
    
    return {
        "material": mat.material,
        "volume_cm3": volume_cm3,
        "material_cost_usd": round(material_cost, 2),
        "machining_time_hours": round(machining_time_h, 1),
        "cost_per_cm3": mat.cost_per_cm3,
        "machining_rate_cm3_h": mat.machining_rate_m3_h * 1e6,
        "machinability": mat.relative_machinability,
        "recommendation": mat.application_recommendation
    }
