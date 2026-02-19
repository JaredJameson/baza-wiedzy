"""
Shrinkage and Warpage Analysis.

PVT modeling and shrinkage calculations for injection molding.
Source: Injection Mold Design Engineering, Chapter 10

Key concepts:
- PVT Tait equation (double-domain model)
- Volumetric and linear shrinkage
- Anisotropic shrinkage (flow vs transverse)
- Warpage prediction
- Steel-safe design philosophy
"""

import math
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum


# =============================================================================
# MATERIAL SHRINKAGE DATABASE
# Source: Chapter 10, Table 10.1
# =============================================================================

class MaterialType(str, Enum):
    """Material crystallinity type."""
    AMORPHOUS = "amorphous"
    SEMICRYSTALLINE = "semicrystalline"


@dataclass
class ShrinkageData:
    """Shrinkage data for a material."""
    material: str
    material_type: MaterialType
    volumetric_min: float  # %
    volumetric_max: float  # %
    linear_min: float      # %
    linear_max: float      # %
    anisotropic_ratio: str  # flow/transverse ratio
    notes: str = ""


SHRINKAGE_DATABASE: Dict[str, ShrinkageData] = {
    "ABS": ShrinkageData(
        "ABS", MaterialType.AMORPHOUS,
        1.0, 2.5, 0.3, 0.8, "1.0-1.2",
        "Cycolac MG47 example: S_v=1.55%, S_L=0.52%"
    ),
    "PC": ShrinkageData(
        "PC", MaterialType.AMORPHOUS,
        1.5, 2.5, 0.5, 0.7, "1.0-1.1",
        "High strength, good dimensional stability"
    ),
    "PS": ShrinkageData(
        "PS", MaterialType.AMORPHOUS,
        0.9, 1.8, 0.3, 0.6, "1.0",
        "Low shrinkage, HIPS used for warpage testing"
    ),
    "PMMA": ShrinkageData(
        "PMMA", MaterialType.AMORPHOUS,
        1.2, 2.4, 0.4, 0.8, "1.0-1.1",
        "Optical clarity, moderate shrinkage"
    ),
    "PP": ShrinkageData(
        "PP", MaterialType.SEMICRYSTALLINE,
        3.0, 7.5, 1.0, 2.5, "1.5-2.0",
        "High shrinkage, cooling rate sensitive"
    ),
    "PA6": ShrinkageData(
        "PA6", MaterialType.SEMICRYSTALLINE,
        2.4, 6.0, 0.8, 2.0, "1.3-1.8",
        "Hygroscopic, moisture affects shrinkage"
    ),
    "PA66": ShrinkageData(
        "PA66", MaterialType.SEMICRYSTALLINE,
        4.5, 6.0, 1.5, 2.0, "1.3-1.8",
        "Higher shrinkage than PA6"
    ),
    "POM": ShrinkageData(
        "POM", MaterialType.SEMICRYSTALLINE,
        9.0, 10.0, 3.0, 3.5, "1.5-2.0",
        "Very high shrinkage (Delrin 500)"
    ),
    "PBT": ShrinkageData(
        "PBT", MaterialType.SEMICRYSTALLINE,
        3.0, 6.0, 1.0, 2.0, "1.3-1.7",
        "Engineering plastic, moderate-high shrinkage"
    ),
    "PE": ShrinkageData(
        "PE", MaterialType.SEMICRYSTALLINE,
        4.5, 15.0, 1.5, 5.0, "1.5-2.0",
        "Very high shrinkage, wide range (LDPE to HDPE)"
    ),
}


def get_shrinkage_data(material: str) -> Optional[ShrinkageData]:
    """Get shrinkage data for material."""
    key = material.upper().replace("-", "").replace(" ", "")
    return SHRINKAGE_DATABASE.get(key)


def get_typical_shrinkage(material: str) -> Dict[str, float]:
    """
    Get typical (mid-range) shrinkage values for material.
    
    Args:
        material: Material name
    
    Returns:
        Dictionary with shrinkage values
    """
    data = get_shrinkage_data(material)
    
    if not data:
        return {"error": f"Material '{material}' not found"}
    
    return {
        "material": data.material,
        "material_type": data.material_type.value,
        "volumetric_typical_pct": (data.volumetric_min + data.volumetric_max) / 2,
        "linear_typical_pct": (data.linear_min + data.linear_max) / 2,
        "volumetric_range_pct": [data.volumetric_min, data.volumetric_max],
        "linear_range_pct": [data.linear_min, data.linear_max],
        "anisotropic_ratio": data.anisotropic_ratio
    }


# =============================================================================
# PVT TAIT MODEL
# Source: Chapter 10, Equations 10.1-10.6
# =============================================================================

@dataclass
class TaitCoefficients:
    """PVT Tait model coefficients."""
    material: str
    # Transition temperature
    b5: float  # °C - transition temp at P=0
    b6: float  # °C/MPa - pressure dependence
    # Solid state (below T_t)
    b1s: float  # cm³/g - reference volume
    b2s: float  # cm³/(g·°C) - thermal expansion
    b3s: float  # MPa - compressibility reference
    b4s: float  # 1/°C - compressibility temp sensitivity
    # Melt state (above T_t)
    b1m: float  # cm³/g
    b2m: float  # cm³/(g·°C)
    b3m: float  # MPa
    b4m: float  # 1/°C
    # Tait constant
    C: float = 0.0894  # Universal constant


# PVT coefficients for common materials (from Appendix A / Chapter 10)
PVT_COEFFICIENTS: Dict[str, TaitCoefficients] = {
    "ABS": TaitCoefficients(
        "ABS",
        b5=110, b6=0.25,
        b1s=0.92, b2s=0.00020, b3s=180, b4s=0.004,
        b1m=0.97, b2m=0.00065, b3m=140, b4m=0.005
    ),
    "PC": TaitCoefficients(
        "PC",
        b5=145, b6=0.30,
        b1s=0.82, b2s=0.00018, b3s=200, b4s=0.004,
        b1m=0.88, b2m=0.00055, b3m=160, b4m=0.005
    ),
    "PP": TaitCoefficients(
        "PP",
        b5=150, b6=0.20,
        b1s=1.05, b2s=0.00025, b3s=100, b4s=0.005,
        b1m=1.15, b2m=0.00080, b3m=80, b4m=0.006
    ),
    "PA66": TaitCoefficients(
        "PA66",
        b5=250, b6=0.25,
        b1s=0.85, b2s=0.00020, b3s=150, b4s=0.004,
        b1m=0.95, b2m=0.00060, b3m=120, b4m=0.005
    ),
    "POM": TaitCoefficients(
        "POM",
        b5=165, b6=0.20,
        b1s=0.68, b2s=0.00015, b3s=200, b4s=0.004,
        b1m=0.78, b2m=0.00050, b3m=160, b4m=0.005
    ),
}


def calculate_transition_temperature(
    b5: float,
    b6: float,
    pressure_mpa: float
) -> float:
    """
    Eq 10.1: Transition temperature.
    
    T_t = b5 + b6 × P
    """
    return b5 + b6 * pressure_mpa


def calculate_reference_volume(
    temperature_c: float,
    b1: float,
    b2: float,
    b5: float
) -> float:
    """
    Eq 10.2/10.3: Reference specific volume at P=0.
    
    v0(T) = b1 + b2 × (T - b5)
    """
    return b1 + b2 * (temperature_c - b5)


def calculate_compressibility(
    temperature_c: float,
    b3: float,
    b4: float,
    b5: float
) -> float:
    """
    Eq 10.4: Compressibility parameter.
    
    b(T) = b3 × exp(-b4 × (T - b5))
    """
    return b3 * math.exp(-b4 * (temperature_c - b5))


def calculate_specific_volume_tait(
    pressure_mpa: float,
    temperature_c: float,
    coeffs: TaitCoefficients
) -> Dict[str, float]:
    """
    Eq 10.5: Full Tait equation for specific volume.
    
    v(P,T) = v0(T) × [1 - C × ln(1 + P/b(T))]
    
    Args:
        pressure_mpa: Pressure in MPa
        temperature_c: Temperature in °C
        coeffs: Tait coefficients for material
    
    Returns:
        Specific volume and intermediate values
    """
    # Transition temperature
    T_t = calculate_transition_temperature(coeffs.b5, coeffs.b6, pressure_mpa)
    
    # Select solid or melt state coefficients
    if temperature_c < T_t:
        b1, b2, b3, b4 = coeffs.b1s, coeffs.b2s, coeffs.b3s, coeffs.b4s
        state = "solid"
    else:
        b1, b2, b3, b4 = coeffs.b1m, coeffs.b2m, coeffs.b3m, coeffs.b4m
        state = "melt"
    
    # Reference volume at P=0
    v0 = calculate_reference_volume(temperature_c, b1, b2, coeffs.b5)
    
    # Compressibility
    b = calculate_compressibility(temperature_c, b3, b4, coeffs.b5)
    
    # Specific volume (Tait equation)
    v = v0 * (1 - coeffs.C * math.log(1 + pressure_mpa / b))
    
    # Density
    density = 1 / v
    
    return {
        "specific_volume_cm3_g": round(v, 4),
        "density_g_cm3": round(density, 4),
        "state": state,
        "transition_temp_c": round(T_t, 1),
        "reference_volume_v0": round(v0, 4),
        "compressibility_b": round(b, 1),
        "pressure_mpa": pressure_mpa,
        "temperature_c": temperature_c
    }


def get_pvt_coefficients(material: str) -> Optional[TaitCoefficients]:
    """Get PVT Tait coefficients for material."""
    key = material.upper().replace("-", "").replace(" ", "")
    return PVT_COEFFICIENTS.get(key)


# =============================================================================
# SHRINKAGE CALCULATIONS
# Source: Chapter 10, Equations 10.7-10.10
# =============================================================================

def calculate_volumetric_shrinkage(
    v_melt: float,
    v_final: float
) -> Dict[str, float]:
    """
    Eq 10.7: Volumetric shrinkage.
    
    S_v = (v_melt - v_final) / v_melt
    
    Args:
        v_melt: Specific volume at end of packing (cm³/g)
        v_final: Specific volume at room temp after ejection (cm³/g)
    
    Returns:
        Volumetric shrinkage
    """
    S_v = (v_melt - v_final) / v_melt
    
    return {
        "volumetric_shrinkage_fraction": round(S_v, 4),
        "volumetric_shrinkage_pct": round(S_v * 100, 2),
        "v_melt_cm3_g": v_melt,
        "v_final_cm3_g": v_final,
        "volume_change_cm3_g": round(v_melt - v_final, 4)
    }


def calculate_linear_shrinkage_isotropic(
    volumetric_shrinkage_pct: float
) -> Dict[str, float]:
    """
    Eq 10.8: Isotropic linear shrinkage.
    
    S_L = (1 - S_v)^(1/3) - 1 ≈ -S_v / 3
    
    Args:
        volumetric_shrinkage_pct: Volumetric shrinkage in %
    
    Returns:
        Linear shrinkage (isotropic)
    """
    S_v = volumetric_shrinkage_pct / 100
    
    # Exact formula
    S_L_exact = (1 - S_v) ** (1/3) - 1
    
    # Approximation (valid for S_v < 10%)
    S_L_approx = -S_v / 3
    
    return {
        "linear_shrinkage_pct": round(abs(S_L_exact) * 100, 3),
        "linear_shrinkage_approx_pct": round(abs(S_L_approx) * 100, 3),
        "volumetric_shrinkage_pct": volumetric_shrinkage_pct,
        "approximation_error_pct": round(abs(S_L_exact - S_L_approx) / abs(S_L_exact) * 100, 1) if S_L_exact != 0 else 0
    }


def calculate_linear_shrinkage_anisotropic(
    linear_shrinkage_pct: float,
    anisotropic_correction_pct: float = 0.2
) -> Dict[str, float]:
    """
    Eq 10.9-10.10: Anisotropic linear shrinkage.
    
    S_L_flow = S_L + ΔS_aniso
    S_L_trans = S_L - ΔS_aniso
    
    Args:
        linear_shrinkage_pct: Isotropic linear shrinkage in %
        anisotropic_correction_pct: Anisotropy correction in %
    
    Returns:
        Flow and transverse direction shrinkage
    """
    S_L = linear_shrinkage_pct
    dS = anisotropic_correction_pct
    
    S_L_flow = S_L + dS
    S_L_trans = S_L - dS
    
    ratio = S_L_flow / S_L_trans if S_L_trans > 0 else 1.0
    
    return {
        "shrinkage_flow_pct": round(S_L_flow, 3),
        "shrinkage_transverse_pct": round(S_L_trans, 3),
        "anisotropic_ratio": round(ratio, 2),
        "isotropic_shrinkage_pct": linear_shrinkage_pct,
        "anisotropic_correction_pct": anisotropic_correction_pct,
        "notes": "Flow direction typically higher for semicrystalline materials"
    }


# =============================================================================
# COMPLETE SHRINKAGE ANALYSIS
# =============================================================================

def analyze_shrinkage(
    material: str,
    packing_pressure_mpa: float,
    melt_temperature_c: float,
    mold_temperature_c: float,
    room_temperature_c: float = 23,
    anisotropic: bool = False,
    flow_length_mm: float = 100
) -> Dict[str, Any]:
    """
    Complete shrinkage analysis using PVT model.
    
    Args:
        material: Material name
        packing_pressure_mpa: Packing pressure in MPa
        melt_temperature_c: Melt temperature at end of packing
        mold_temperature_c: Mold/ejection temperature
        room_temperature_c: Final room temperature
        anisotropic: Calculate anisotropic shrinkage
        flow_length_mm: Flow length for anisotropy estimation
    
    Returns:
        Complete shrinkage analysis
    """
    # Get material data
    shrinkage_data = get_shrinkage_data(material)
    pvt_coeffs = get_pvt_coefficients(material)
    
    if not shrinkage_data:
        return {"error": f"Material '{material}' not found in shrinkage database"}
    
    result = {
        "material": material,
        "material_type": shrinkage_data.material_type.value,
        "conditions": {
            "packing_pressure_mpa": packing_pressure_mpa,
            "melt_temperature_c": melt_temperature_c,
            "mold_temperature_c": mold_temperature_c,
            "room_temperature_c": room_temperature_c
        }
    }
    
    # If PVT coefficients available, use Tait model
    if pvt_coeffs:
        # Specific volume at packing conditions (melt state)
        v_packing = calculate_specific_volume_tait(
            packing_pressure_mpa, melt_temperature_c, pvt_coeffs
        )
        
        # Specific volume at ejection (solid state, elevated temp)
        v_ejection = calculate_specific_volume_tait(
            0.1, mold_temperature_c, pvt_coeffs  # ~atmospheric pressure
        )
        
        # Specific volume at room temperature
        v_final = calculate_specific_volume_tait(
            0.1, room_temperature_c, pvt_coeffs
        )
        
        result["pvt_analysis"] = {
            "v_packing_cm3_g": v_packing["specific_volume_cm3_g"],
            "v_ejection_cm3_g": v_ejection["specific_volume_cm3_g"],
            "v_final_cm3_g": v_final["specific_volume_cm3_g"],
            "density_final_g_cm3": v_final["density_g_cm3"]
        }
        
        # Calculate volumetric shrinkage
        vol_shrink = calculate_volumetric_shrinkage(
            v_packing["specific_volume_cm3_g"],
            v_final["specific_volume_cm3_g"]
        )
        
        # Calculate linear shrinkage
        lin_shrink = calculate_linear_shrinkage_isotropic(
            vol_shrink["volumetric_shrinkage_pct"]
        )
        
        result["calculated_shrinkage"] = {
            "volumetric_pct": vol_shrink["volumetric_shrinkage_pct"],
            "linear_isotropic_pct": lin_shrink["linear_shrinkage_pct"]
        }
    else:
        # Use typical values from database
        result["calculated_shrinkage"] = {
            "volumetric_pct": (shrinkage_data.volumetric_min + shrinkage_data.volumetric_max) / 2,
            "linear_isotropic_pct": (shrinkage_data.linear_min + shrinkage_data.linear_max) / 2,
            "notes": "Using typical values (no PVT coefficients available)"
        }
    
    # Add anisotropic analysis if requested
    if anisotropic:
        # Estimate anisotropy based on material type and flow length
        if shrinkage_data.material_type == MaterialType.SEMICRYSTALLINE:
            # Higher anisotropy for semicrystalline with long flow
            aniso_correction = 0.2 + (flow_length_mm / 500) * 0.3  # 0.2-0.5%
        else:
            # Lower anisotropy for amorphous
            aniso_correction = 0.05 + (flow_length_mm / 500) * 0.1  # 0.05-0.15%
        
        aniso = calculate_linear_shrinkage_anisotropic(
            result["calculated_shrinkage"]["linear_isotropic_pct"],
            aniso_correction
        )
        result["anisotropic_shrinkage"] = aniso
    
    # Add reference ranges from database
    result["reference_ranges"] = {
        "volumetric_pct": [shrinkage_data.volumetric_min, shrinkage_data.volumetric_max],
        "linear_pct": [shrinkage_data.linear_min, shrinkage_data.linear_max],
        "anisotropic_ratio": shrinkage_data.anisotropic_ratio
    }
    
    # Steel-safe recommendations
    linear = result["calculated_shrinkage"]["linear_isotropic_pct"]
    result["mold_design"] = {
        "shrinkage_for_cavity_pct": round(linear - 0.1, 2),  # Steel safe - can enlarge
        "shrinkage_for_core_pct": round(linear + 0.1, 2),    # Steel safe - can reduce
        "mid_range_pct": round(linear, 2),
        "philosophy": "Steel safe - cavity smaller, core larger than expected"
    }
    
    return result


# =============================================================================
# WARPAGE RISK ASSESSMENT
# =============================================================================

def assess_warpage_risk(
    wall_thickness_variation_pct: float,
    cooling_uniformity: str = "uniform",  # uniform, moderate, poor
    flow_length_mm: float = 100,
    material_type: MaterialType = MaterialType.AMORPHOUS,
    has_ribs: bool = False,
    rib_perpendicular_to_flow: bool = False
) -> Dict[str, Any]:
    """
    Assess warpage risk based on part design and processing.
    
    Args:
        wall_thickness_variation_pct: Wall thickness variation in %
        cooling_uniformity: Cooling system quality
        flow_length_mm: Maximum flow length
        material_type: Amorphous or semicrystalline
        has_ribs: Part has reinforcing ribs
        rib_perpendicular_to_flow: Ribs perpendicular to flow direction
    
    Returns:
        Warpage risk assessment
    """
    risk_factors = []
    risk_score = 0  # 0-100
    
    # Wall thickness variation
    if wall_thickness_variation_pct > 30:
        risk_factors.append("High wall thickness variation (>30%) - major warpage risk")
        risk_score += 40
    elif wall_thickness_variation_pct > 15:
        risk_factors.append("Moderate wall thickness variation (15-30%)")
        risk_score += 20
    
    # Cooling uniformity
    if cooling_uniformity == "poor":
        risk_factors.append("Poor cooling uniformity - differential shrinkage likely")
        risk_score += 30
    elif cooling_uniformity == "moderate":
        risk_factors.append("Moderate cooling uniformity")
        risk_score += 15
    
    # Material type
    mat_type_str = material_type.value if hasattr(material_type, 'value') else material_type
    if mat_type_str == "semicrystalline" or material_type == MaterialType.SEMICRYSTALLINE:
        risk_factors.append("Semicrystalline material - higher shrinkage sensitivity")
        risk_score += 15
    
    # Flow length
    if flow_length_mm > 200:
        risk_factors.append("Long flow length (>200mm) - orientation effects")
        risk_score += 10
    
    # Rib design
    if has_ribs and rib_perpendicular_to_flow:
        risk_factors.append("Ribs perpendicular to flow - warpage around ribs likely")
        risk_score += 20
    
    # Risk level
    if risk_score >= 60:
        risk_level = "HIGH"
        recommendations = [
            "Use uniform wall thickness",
            "Improve cooling system uniformity",
            "Consider conformal cooling",
            "Use simulation to optimize",
            "Consider gate relocation"
        ]
    elif risk_score >= 30:
        risk_level = "MODERATE"
        recommendations = [
            "Review wall thickness uniformity",
            "Check cooling system balance",
            "Monitor warpage during trials"
        ]
    else:
        risk_level = "LOW"
        recommendations = [
            "Standard design practices acceptable"
        ]
    
    return {
        "risk_level": risk_level,
        "risk_score": risk_score,
        "risk_factors": risk_factors,
        "recommendations": recommendations,
        "inputs": {
            "wall_thickness_variation_pct": wall_thickness_variation_pct,
            "cooling_uniformity": cooling_uniformity,
            "flow_length_mm": flow_length_mm,
            "material_type": material_type.value if hasattr(material_type, 'value') else material_type,
            "has_ribs": has_ribs
        }
    }


# =============================================================================
# TOLERANCE GUIDELINES (SPI Standards)
# =============================================================================

def check_tolerance_feasibility(
    dimension_mm: float,
    tolerance_mm: float,
    material: str,
    process_control: str = "standard"  # standard, controlled, high
) -> Dict[str, Any]:
    """
    Check if tolerance is achievable based on SPI guidelines.
    
    SPI Standards:
    - Tight: ±0.1%
    - Standard: ±0.4%
    - Commercial: >±0.4%
    
    Args:
        dimension_mm: Part dimension in mm
        tolerance_mm: Required tolerance in mm
        material: Material name
        process_control: Level of process control
    
    Returns:
        Tolerance feasibility assessment
    """
    shrinkage_data = get_shrinkage_data(material)
    
    if not shrinkage_data:
        return {"error": f"Material '{material}' not found"}
    
    # Calculate tolerance percentage
    tolerance_pct = (tolerance_mm / dimension_mm) * 100
    
    # SPI classification
    if tolerance_pct <= 0.1:
        spi_class = "Tight"
        achievable = process_control == "high" and shrinkage_data.material_type == MaterialType.AMORPHOUS
        requirements = [
            "Controlled processing (packing pressure monitoring)",
            "Temperature control",
            "Steel safe design",
            "Prototype molding recommended",
            "Process optimization required"
        ]
    elif tolerance_pct <= 0.4:
        spi_class = "Standard"
        achievable = process_control in ["standard", "controlled", "high"]
        requirements = [
            "Good design practices",
            "Mid-range processing conditions",
            "Uniform wall thickness"
        ]
    else:
        spi_class = "Commercial"
        achievable = True
        requirements = [
            "No special measures needed"
        ]
    
    # Material-specific notes
    if shrinkage_data.material_type == MaterialType.SEMICRYSTALLINE and tolerance_pct <= 0.1:
        notes = "Tight tolerance very difficult with semicrystalline materials"
        achievable = False
    elif shrinkage_data.material_type == MaterialType.AMORPHOUS and tolerance_pct <= 0.1:
        notes = "Tight tolerance achievable with controlled processing"
    else:
        notes = f"Standard tolerance achievable for {material}"
    
    return {
        "dimension_mm": dimension_mm,
        "tolerance_mm": tolerance_mm,
        "tolerance_pct": round(tolerance_pct, 2),
        "spi_class": spi_class,
        "achievable": achievable,
        "material": material,
        "material_type": shrinkage_data.material_type.value,
        "process_control_required": process_control,
        "requirements": requirements,
        "notes": notes
    }


def list_all_materials() -> List[str]:
    """List all materials in shrinkage database."""
    return list(SHRINKAGE_DATABASE.keys())
