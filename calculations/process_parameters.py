"""
Process Parameters Module.

Complete injection molding process parameters database:
- Material-specific temperatures (melt, mold, ejection)
- Injection parameters (pressure, speed, back pressure)
- Drying requirements for hygroscopic materials
- Cycle time components
- Machine selection guidelines

Source: PLASTWISE Knowledge Base + Material Datasheets
"""

from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum


# =============================================================================
# ENUMERATIONS
# =============================================================================

class InjectionSpeed(str, Enum):
    """Injection speed classification."""
    VERY_SLOW = "very_slow"  # <20 mm/s - sensitive materials
    SLOW = "slow"  # 20-50 mm/s - thick walls, visual parts
    MEDIUM = "medium"  # 50-100 mm/s - standard
    FAST = "fast"  # 100-200 mm/s - thin walls
    VERY_FAST = "very_fast"  # >200 mm/s - thin-wall packaging


class DryerType(str, Enum):
    """Dryer type for material drying."""
    NOT_REQUIRED = "not_required"  # PP, PE - non-hygroscopic
    HOT_AIR = "hot_air"  # Basic - low hygroscopic
    DEHUMIDIFYING = "dehumidifying"  # Standard - PA, PC, PBT
    VACUUM = "vacuum"  # Special - PET, very sensitive


class HygroscopicLevel(str, Enum):
    """Material hygroscopic level."""
    NONE = "none"  # PP, PE, PS
    LOW = "low"  # ABS, SAN
    MODERATE = "moderate"  # POM, PBT
    HIGH = "high"  # PA, PC
    EXTREME = "extreme"  # PET


# =============================================================================
# MATERIAL PROCESS PARAMETERS DATABASE
# =============================================================================

MATERIAL_PROCESS_PARAMS: Dict[str, Dict[str, Any]] = {
    
    # =========================================================================
    # POLYAMIDES (PA)
    # =========================================================================
    
    "PA6": {
        "material_id": "PA6",
        "family": "PA",
        "hygroscopic": HygroscopicLevel.HIGH,
        
        # Temperatures
        "melt_temp_min_c": 230,
        "melt_temp_max_c": 280,
        "melt_temp_optimal_c": 255,
        "mold_temp_min_c": 40,
        "mold_temp_max_c": 90,
        "mold_temp_optimal_c": 70,
        "ejection_temp_c": 80,
        
        # Barrel zones (rear to nozzle)
        "barrel_zone_1_c": 220,  # Feed zone
        "barrel_zone_2_c": 240,
        "barrel_zone_3_c": 250,
        "barrel_zone_4_c": 255,  # Metering zone
        "nozzle_temp_c": 250,
        
        # Injection parameters
        "injection_pressure_min_bar": 750,
        "injection_pressure_max_bar": 1400,
        "holding_pressure_percent": 50,  # % of injection pressure
        "back_pressure_bar": 50,
        "injection_speed": InjectionSpeed.MEDIUM,
        "screw_rpm_max": 100,
        
        # Drying
        "drying_required": True,
        "drying_temp_c": 80,
        "drying_time_hours": 4,
        "max_moisture_percent": 0.2,
        "dryer_type": DryerType.DEHUMIDIFYING,
        "dew_point_c": -30,
        
        # Residence time
        "max_residence_time_min": 6,
        
        # Shrinkage
        "shrinkage_min_percent": 0.7,
        "shrinkage_max_percent": 1.5,
        
        # Notes
        "notes": [
            "MANDATORY drying before processing",
            "High mold temp (70°C+) improves crystallinity",
            "Monitor moisture - silver streaks if wet",
            "Fast injection for thin walls"
        ]
    },
    
    "PA66": {
        "material_id": "PA66",
        "family": "PA",
        "hygroscopic": HygroscopicLevel.HIGH,
        
        "melt_temp_min_c": 270,
        "melt_temp_max_c": 300,
        "melt_temp_optimal_c": 285,
        "mold_temp_min_c": 60,
        "mold_temp_max_c": 100,
        "mold_temp_optimal_c": 80,
        "ejection_temp_c": 100,
        
        "barrel_zone_1_c": 260,
        "barrel_zone_2_c": 275,
        "barrel_zone_3_c": 280,
        "barrel_zone_4_c": 285,
        "nozzle_temp_c": 280,
        
        "injection_pressure_min_bar": 800,
        "injection_pressure_max_bar": 1500,
        "holding_pressure_percent": 50,
        "back_pressure_bar": 50,
        "injection_speed": InjectionSpeed.MEDIUM,
        "screw_rpm_max": 80,
        
        "drying_required": True,
        "drying_temp_c": 80,
        "drying_time_hours": 4,
        "max_moisture_percent": 0.2,
        "dryer_type": DryerType.DEHUMIDIFYING,
        "dew_point_c": -30,
        
        "max_residence_time_min": 5,
        "shrinkage_min_percent": 1.0,
        "shrinkage_max_percent": 2.0,
        
        "notes": [
            "Higher processing temp than PA6",
            "Narrower processing window",
            "Max 300°C - rapid degradation above"
        ]
    },
    
    "PA66-GF30": {
        "material_id": "PA66-GF30",
        "family": "PA",
        "hygroscopic": HygroscopicLevel.HIGH,
        
        "melt_temp_min_c": 280,
        "melt_temp_max_c": 310,
        "melt_temp_optimal_c": 295,
        "mold_temp_min_c": 80,
        "mold_temp_max_c": 120,
        "mold_temp_optimal_c": 100,
        "ejection_temp_c": 120,
        
        "barrel_zone_1_c": 270,
        "barrel_zone_2_c": 285,
        "barrel_zone_3_c": 290,
        "barrel_zone_4_c": 295,
        "nozzle_temp_c": 290,
        
        "injection_pressure_min_bar": 1000,
        "injection_pressure_max_bar": 1800,
        "holding_pressure_percent": 60,
        "back_pressure_bar": 30,  # Lower for filled
        "injection_speed": InjectionSpeed.FAST,
        "screw_rpm_max": 50,  # Lower for fiber
        
        "drying_required": True,
        "drying_temp_c": 80,
        "drying_time_hours": 4,
        "max_moisture_percent": 0.1,  # Stricter
        "dryer_type": DryerType.DEHUMIDIFYING,
        "dew_point_c": -40,
        
        "max_residence_time_min": 5,
        "shrinkage_min_percent": 0.3,
        "shrinkage_max_percent": 0.8,
        
        "notes": [
            "Glass fiber reduces shrinkage but adds anisotropy",
            "Higher mold temp for better surface",
            "Fast injection to maintain fiber orientation",
            "Low back pressure to avoid fiber breakage"
        ]
    },
    
    # =========================================================================
    # POLYCARBONATE (PC)
    # =========================================================================
    
    "PC": {
        "material_id": "PC",
        "family": "PC",
        "hygroscopic": HygroscopicLevel.HIGH,
        
        "melt_temp_min_c": 280,
        "melt_temp_max_c": 320,
        "melt_temp_optimal_c": 300,
        "mold_temp_min_c": 80,
        "mold_temp_max_c": 120,
        "mold_temp_optimal_c": 100,
        "ejection_temp_c": 110,
        
        "barrel_zone_1_c": 260,
        "barrel_zone_2_c": 280,
        "barrel_zone_3_c": 290,
        "barrel_zone_4_c": 300,
        "nozzle_temp_c": 295,
        
        "injection_pressure_min_bar": 800,
        "injection_pressure_max_bar": 1500,
        "holding_pressure_percent": 60,
        "back_pressure_bar": 70,
        "injection_speed": InjectionSpeed.MEDIUM,
        "screw_rpm_max": 60,
        
        "drying_required": True,
        "drying_temp_c": 120,
        "drying_time_hours": 4,
        "max_moisture_percent": 0.02,  # Very strict!
        "dryer_type": DryerType.DEHUMIDIFYING,
        "dew_point_c": -40,
        
        "max_residence_time_min": 6,
        "shrinkage_min_percent": 0.5,
        "shrinkage_max_percent": 0.7,
        
        "notes": [
            "CRITICAL: Max 0.02% moisture!",
            "High mold temp for optical clarity",
            "Sensitive to stress cracking",
            "Avoid sharp corners - stress concentration"
        ]
    },
    
    # =========================================================================
    # ABS
    # =========================================================================
    
    "ABS": {
        "material_id": "ABS",
        "family": "Styrenics",
        "hygroscopic": HygroscopicLevel.LOW,
        
        "melt_temp_min_c": 220,
        "melt_temp_max_c": 260,
        "melt_temp_optimal_c": 240,
        "mold_temp_min_c": 40,
        "mold_temp_max_c": 80,
        "mold_temp_optimal_c": 60,
        "ejection_temp_c": 80,
        
        "barrel_zone_1_c": 200,
        "barrel_zone_2_c": 220,
        "barrel_zone_3_c": 230,
        "barrel_zone_4_c": 240,
        "nozzle_temp_c": 235,
        
        "injection_pressure_min_bar": 600,
        "injection_pressure_max_bar": 1200,
        "holding_pressure_percent": 50,
        "back_pressure_bar": 50,
        "injection_speed": InjectionSpeed.MEDIUM,
        "screw_rpm_max": 80,
        
        "drying_required": True,
        "drying_temp_c": 80,
        "drying_time_hours": 2,
        "max_moisture_percent": 0.1,
        "dryer_type": DryerType.DEHUMIDIFYING,
        "dew_point_c": -20,
        
        "max_residence_time_min": 8,
        "shrinkage_min_percent": 0.4,
        "shrinkage_max_percent": 0.7,
        
        "notes": [
            "Good processing window",
            "Higher mold temp for gloss",
            "Sensitive to UV - consider ASA outdoors",
            "Good for electroplating"
        ]
    },
    
    # =========================================================================
    # POLYPROPYLENE (PP)
    # =========================================================================
    
    "PP": {
        "material_id": "PP",
        "family": "Polyolefin",
        "hygroscopic": HygroscopicLevel.NONE,
        
        "melt_temp_min_c": 200,
        "melt_temp_max_c": 280,
        "melt_temp_optimal_c": 240,
        "mold_temp_min_c": 20,
        "mold_temp_max_c": 60,
        "mold_temp_optimal_c": 40,
        "ejection_temp_c": 60,
        
        "barrel_zone_1_c": 180,
        "barrel_zone_2_c": 210,
        "barrel_zone_3_c": 230,
        "barrel_zone_4_c": 240,
        "nozzle_temp_c": 235,
        
        "injection_pressure_min_bar": 500,
        "injection_pressure_max_bar": 1000,
        "holding_pressure_percent": 40,
        "back_pressure_bar": 30,
        "injection_speed": InjectionSpeed.FAST,
        "screw_rpm_max": 150,
        
        "drying_required": False,
        "drying_temp_c": None,
        "drying_time_hours": None,
        "max_moisture_percent": None,
        "dryer_type": DryerType.NOT_REQUIRED,
        "dew_point_c": None,
        
        "max_residence_time_min": 15,
        "shrinkage_min_percent": 1.0,
        "shrinkage_max_percent": 2.5,
        
        "notes": [
            "No drying required",
            "Wide processing window",
            "High shrinkage - design for it",
            "Fast injection for thin-wall packaging"
        ]
    },
    
    "PP-GF30": {
        "material_id": "PP-GF30",
        "family": "Polyolefin",
        "hygroscopic": HygroscopicLevel.NONE,
        
        "melt_temp_min_c": 230,
        "melt_temp_max_c": 280,
        "melt_temp_optimal_c": 255,
        "mold_temp_min_c": 40,
        "mold_temp_max_c": 80,
        "mold_temp_optimal_c": 60,
        "ejection_temp_c": 80,
        
        "barrel_zone_1_c": 210,
        "barrel_zone_2_c": 235,
        "barrel_zone_3_c": 250,
        "barrel_zone_4_c": 255,
        "nozzle_temp_c": 250,
        
        "injection_pressure_min_bar": 800,
        "injection_pressure_max_bar": 1400,
        "holding_pressure_percent": 50,
        "back_pressure_bar": 20,
        "injection_speed": InjectionSpeed.FAST,
        "screw_rpm_max": 60,
        
        "drying_required": True,  # For glass fiber
        "drying_temp_c": 80,
        "drying_time_hours": 2,
        "max_moisture_percent": 0.1,
        "dryer_type": DryerType.HOT_AIR,
        "dew_point_c": None,
        
        "max_residence_time_min": 10,
        "shrinkage_min_percent": 0.3,
        "shrinkage_max_percent": 0.8,
        
        "notes": [
            "Dry to prevent surface defects",
            "Fast injection for fiber orientation",
            "Low back pressure - fiber breakage",
            "Higher warpage risk"
        ]
    },
    
    # =========================================================================
    # POM (POLYACETAL)
    # =========================================================================
    
    "POM": {
        "material_id": "POM",
        "family": "Acetal",
        "hygroscopic": HygroscopicLevel.MODERATE,
        
        "melt_temp_min_c": 190,
        "melt_temp_max_c": 230,
        "melt_temp_optimal_c": 210,
        "mold_temp_min_c": 60,
        "mold_temp_max_c": 120,
        "mold_temp_optimal_c": 90,
        "ejection_temp_c": 100,
        
        "barrel_zone_1_c": 170,
        "barrel_zone_2_c": 190,
        "barrel_zone_3_c": 200,
        "barrel_zone_4_c": 210,
        "nozzle_temp_c": 205,
        
        "injection_pressure_min_bar": 600,
        "injection_pressure_max_bar": 1200,
        "holding_pressure_percent": 70,  # High for crystallinity
        "back_pressure_bar": 30,
        "injection_speed": InjectionSpeed.MEDIUM,
        "screw_rpm_max": 80,
        
        "drying_required": True,
        "drying_temp_c": 80,
        "drying_time_hours": 2,
        "max_moisture_percent": 0.2,
        "dryer_type": DryerType.HOT_AIR,
        "dew_point_c": None,
        
        "max_residence_time_min": 5,  # Short - degrades
        "shrinkage_min_percent": 1.8,
        "shrinkage_max_percent": 2.5,
        
        "notes": [
            "Narrow processing window!",
            "Max 230°C - formaldehyde above",
            "High mold temp for crystallinity",
            "Excellent for gears and bearings"
        ]
    },
    
    # =========================================================================
    # PBT
    # =========================================================================
    
    "PBT": {
        "material_id": "PBT",
        "family": "Polyester",
        "hygroscopic": HygroscopicLevel.MODERATE,
        
        "melt_temp_min_c": 240,
        "melt_temp_max_c": 275,
        "melt_temp_optimal_c": 255,
        "mold_temp_min_c": 60,
        "mold_temp_max_c": 100,
        "mold_temp_optimal_c": 80,
        "ejection_temp_c": 100,
        
        "barrel_zone_1_c": 220,
        "barrel_zone_2_c": 240,
        "barrel_zone_3_c": 250,
        "barrel_zone_4_c": 255,
        "nozzle_temp_c": 250,
        
        "injection_pressure_min_bar": 700,
        "injection_pressure_max_bar": 1300,
        "holding_pressure_percent": 60,
        "back_pressure_bar": 50,
        "injection_speed": InjectionSpeed.FAST,
        "screw_rpm_max": 100,
        
        "drying_required": True,
        "drying_temp_c": 120,
        "drying_time_hours": 4,
        "max_moisture_percent": 0.04,
        "dryer_type": DryerType.DEHUMIDIFYING,
        "dew_point_c": -30,
        
        "max_residence_time_min": 8,
        "shrinkage_min_percent": 1.5,
        "shrinkage_max_percent": 2.2,
        
        "notes": [
            "Fast crystallization - short cycle times",
            "Good chemical resistance",
            "Often used with glass fiber",
            "Electrical connectors"
        ]
    },
    
    # =========================================================================
    # PMMA
    # =========================================================================
    
    "PMMA": {
        "material_id": "PMMA",
        "family": "Acrylic",
        "hygroscopic": HygroscopicLevel.LOW,
        
        "melt_temp_min_c": 220,
        "melt_temp_max_c": 260,
        "melt_temp_optimal_c": 240,
        "mold_temp_min_c": 40,
        "mold_temp_max_c": 80,
        "mold_temp_optimal_c": 60,
        "ejection_temp_c": 80,
        
        "barrel_zone_1_c": 200,
        "barrel_zone_2_c": 220,
        "barrel_zone_3_c": 235,
        "barrel_zone_4_c": 240,
        "nozzle_temp_c": 235,
        
        "injection_pressure_min_bar": 700,
        "injection_pressure_max_bar": 1400,
        "holding_pressure_percent": 50,
        "back_pressure_bar": 50,
        "injection_speed": InjectionSpeed.SLOW,  # For optics
        "screw_rpm_max": 60,
        
        "drying_required": True,
        "drying_temp_c": 80,
        "drying_time_hours": 4,
        "max_moisture_percent": 0.05,
        "dryer_type": DryerType.DEHUMIDIFYING,
        "dew_point_c": -20,
        
        "max_residence_time_min": 10,
        "shrinkage_min_percent": 0.4,
        "shrinkage_max_percent": 0.7,
        
        "notes": [
            "Optical clarity - slow injection",
            "Sensitive to stress cracking",
            "High mold temp for surface quality",
            "Watch for burnt streaks"
        ]
    },
    
    # =========================================================================
    # HIGH PERFORMANCE
    # =========================================================================
    
    "PEEK": {
        "material_id": "PEEK",
        "family": "High Performance",
        "hygroscopic": HygroscopicLevel.LOW,
        
        "melt_temp_min_c": 360,
        "melt_temp_max_c": 400,
        "melt_temp_optimal_c": 380,
        "mold_temp_min_c": 160,
        "mold_temp_max_c": 200,
        "mold_temp_optimal_c": 180,
        "ejection_temp_c": 180,
        
        "barrel_zone_1_c": 340,
        "barrel_zone_2_c": 360,
        "barrel_zone_3_c": 375,
        "barrel_zone_4_c": 380,
        "nozzle_temp_c": 375,
        
        "injection_pressure_min_bar": 1000,
        "injection_pressure_max_bar": 2000,
        "holding_pressure_percent": 60,
        "back_pressure_bar": 50,
        "injection_speed": InjectionSpeed.MEDIUM,
        "screw_rpm_max": 50,
        
        "drying_required": True,
        "drying_temp_c": 150,
        "drying_time_hours": 3,
        "max_moisture_percent": 0.1,
        "dryer_type": DryerType.DEHUMIDIFYING,
        "dew_point_c": -40,
        
        "max_residence_time_min": 10,
        "shrinkage_min_percent": 1.0,
        "shrinkage_max_percent": 1.5,
        
        "notes": [
            "Requires high-temp barrel/nozzle",
            "Very high mold temp - oil heating",
            "Expert material - narrow window",
            "Excellent for medical/aerospace"
        ]
    }
}


# =============================================================================
# MACHINE PARAMETERS DATABASE
# =============================================================================

MACHINE_PARAMETERS: Dict[str, Dict[str, Any]] = {
    "small": {  # 25-100 ton
        "clamp_force_range_ton": (25, 100),
        "shot_volume_range_cm3": (10, 150),
        "typical_screw_mm": [18, 22, 25, 28, 30, 32],
        "max_injection_pressure_bar": 2200,
        "dry_cycle_s": 1.5,
        "typical_applications": ["Connectors", "Small housings", "Medical"]
    },
    "medium": {  # 100-500 ton
        "clamp_force_range_ton": (100, 500),
        "shot_volume_range_cm3": (100, 1000),
        "typical_screw_mm": [35, 40, 45, 50, 55, 60],
        "max_injection_pressure_bar": 2000,
        "dry_cycle_s": 2.0,
        "typical_applications": ["Automotive", "Consumer", "Housings"]
    },
    "large": {  # 500-2000 ton
        "clamp_force_range_ton": (500, 2000),
        "shot_volume_range_cm3": (500, 5000),
        "typical_screw_mm": [70, 80, 90, 100, 110, 120],
        "max_injection_pressure_bar": 1800,
        "dry_cycle_s": 3.0,
        "typical_applications": ["Bumpers", "Large housings", "Containers"]
    }
}


# =============================================================================
# FUNCTIONS
# =============================================================================

def get_process_parameters(material: str) -> Optional[Dict[str, Any]]:
    """
    Get complete process parameters for a material.
    
    Args:
        material: Material ID (e.g., "PA6", "PC", "ABS")
    
    Returns:
        Process parameters dict or None if not found
    """
    return MATERIAL_PROCESS_PARAMS.get(material.upper())


def get_barrel_profile(material: str) -> Optional[Dict[str, int]]:
    """
    Get recommended barrel temperature profile.
    
    Args:
        material: Material ID
    
    Returns:
        Dict with zone temperatures
    """
    params = get_process_parameters(material)
    if not params:
        return None
    
    return {
        "zone_1_feed": params.get("barrel_zone_1_c"),
        "zone_2": params.get("barrel_zone_2_c"),
        "zone_3": params.get("barrel_zone_3_c"),
        "zone_4_metering": params.get("barrel_zone_4_c"),
        "nozzle": params.get("nozzle_temp_c")
    }


def get_drying_requirements(material: str) -> Dict[str, Any]:
    """
    Get drying requirements for a material.
    
    Args:
        material: Material ID
    
    Returns:
        Drying specification dict
    """
    params = get_process_parameters(material)
    if not params:
        return {"error": f"Material {material} not found"}
    
    if not params.get("drying_required"):
        return {
            "required": False,
            "note": f"{material} is non-hygroscopic - drying not required"
        }
    
    return {
        "required": True,
        "temperature_c": params.get("drying_temp_c"),
        "time_hours": params.get("drying_time_hours"),
        "max_moisture_percent": params.get("max_moisture_percent"),
        "dryer_type": str(params.get("dryer_type", "")),
        "dew_point_c": params.get("dew_point_c"),
        "warning": f"Max {params.get('max_moisture_percent')}% moisture for {material}"
    }


def calculate_cycle_time_estimate(
    wall_thickness_mm: float,
    material: str,
    mold_temp_c: Optional[float] = None
) -> Dict[str, Any]:
    """
    Estimate cycle time components.
    
    Args:
        wall_thickness_mm: Wall thickness
        material: Material ID
        mold_temp_c: Mold temperature (uses optimal if not provided)
    
    Returns:
        Cycle time breakdown
    """
    params = get_process_parameters(material)
    if not params:
        return {"error": f"Material {material} not found"}
    
    if mold_temp_c is None:
        mold_temp_c = params.get("mold_temp_optimal_c", 60)
    
    # Simple cooling time estimate (s = k * h^2)
    # Using thermal diffusivity from typical values
    alpha = 0.1  # mm²/s typical for polymers
    ejection_temp = params.get("ejection_temp_c", 80)
    melt_temp = params.get("melt_temp_optimal_c", 250)
    
    # Simplified Menges formula
    import math
    temp_ratio = (melt_temp - mold_temp_c) / (ejection_temp - mold_temp_c)
    if temp_ratio > 1:
        cooling_time = (wall_thickness_mm ** 2) / (math.pi ** 2 * alpha) * math.log(4 * temp_ratio / math.pi)
    else:
        cooling_time = 10  # Minimum
    
    # Injection time estimate (1-3s typical)
    injection_time = 1.5
    
    # Other times
    mold_open_close = 3.0
    ejection = 1.0
    
    total = cooling_time + injection_time + mold_open_close + ejection
    
    return {
        "material": material,
        "wall_thickness_mm": wall_thickness_mm,
        "cooling_time_s": round(cooling_time, 1),
        "injection_time_s": injection_time,
        "mold_open_close_s": mold_open_close,
        "ejection_s": ejection,
        "total_cycle_s": round(total, 1),
        "cooling_percent": round(cooling_time / total * 100, 0),
        "note": "Cooling typically 50-70% of cycle"
    }


def recommend_machine_size(
    projected_area_cm2: float,
    shot_weight_g: float,
    material: str
) -> Dict[str, Any]:
    """
    Recommend machine size based on requirements.
    
    Args:
        projected_area_cm2: Part projected area
        shot_weight_g: Total shot weight
        material: Material ID
    
    Returns:
        Machine recommendation
    """
    params = get_process_parameters(material)
    if not params:
        return {"error": f"Material {material} not found"}
    
    # Estimate required clamp force
    # Using cavity pressure approach
    cavity_pressure_bar = params.get("injection_pressure_max_bar", 1200) * 0.5
    clamp_force_ton = projected_area_cm2 * cavity_pressure_bar / 1000 * 1.1
    
    # Estimate shot volume
    density = 1.1  # g/cm³ typical
    shot_volume_cm3 = shot_weight_g / density
    
    # Find suitable machine class
    if clamp_force_ton < 100:
        machine_class = "small"
    elif clamp_force_ton < 500:
        machine_class = "medium"
    else:
        machine_class = "large"
    
    machine = MACHINE_PARAMETERS.get(machine_class, {})
    
    return {
        "projected_area_cm2": projected_area_cm2,
        "shot_weight_g": shot_weight_g,
        "material": material,
        "required_clamp_force_ton": round(clamp_force_ton, 0),
        "required_shot_volume_cm3": round(shot_volume_cm3, 0),
        "recommended_class": machine_class,
        "clamp_range_ton": machine.get("clamp_force_range_ton"),
        "shot_range_cm3": machine.get("shot_volume_range_cm3"),
        "typical_applications": machine.get("typical_applications", [])
    }


def generate_process_sheet(
    material: str,
    part_name: str = "Part",
    num_cavities: int = 1
) -> Dict[str, Any]:
    """
    Generate a complete process parameter sheet.
    
    Args:
        material: Material ID
        part_name: Part name for the sheet
        num_cavities: Number of cavities
    
    Returns:
        Complete process sheet
    """
    params = get_process_parameters(material)
    if not params:
        return {"error": f"Material {material} not found"}
    
    barrel = get_barrel_profile(material)
    drying = get_drying_requirements(material)
    
    return {
        "header": {
            "part_name": part_name,
            "material": material,
            "family": params.get("family"),
            "cavities": num_cavities,
            "date": "Generated by ARGUS"
        },
        "temperatures": {
            "barrel_profile": barrel,
            "mold_cavity_c": params.get("mold_temp_optimal_c"),
            "mold_core_c": params.get("mold_temp_optimal_c"),
            "melt_range_c": f"{params.get('melt_temp_min_c')}-{params.get('melt_temp_max_c')}",
            "ejection_temp_c": params.get("ejection_temp_c")
        },
        "injection": {
            "pressure_range_bar": f"{params.get('injection_pressure_min_bar')}-{params.get('injection_pressure_max_bar')}",
            "holding_pressure_percent": params.get("holding_pressure_percent"),
            "back_pressure_bar": params.get("back_pressure_bar"),
            "speed": str(params.get("injection_speed", "")),
            "screw_rpm_max": params.get("screw_rpm_max")
        },
        "drying": drying if drying.get("required") else {"required": False},
        "limits": {
            "max_residence_time_min": params.get("max_residence_time_min"),
            "shrinkage_range_percent": f"{params.get('shrinkage_min_percent')}-{params.get('shrinkage_max_percent')}"
        },
        "notes": params.get("notes", [])
    }


def get_all_materials() -> List[str]:
    """Get list of all available materials."""
    return list(MATERIAL_PROCESS_PARAMS.keys())


def get_process_statistics() -> Dict[str, Any]:
    """Get statistics about the process parameters database."""
    hygroscopic_counts = {}
    families = {}
    
    for mat_id, params in MATERIAL_PROCESS_PARAMS.items():
        hyg = str(params.get("hygroscopic", "unknown"))
        hygroscopic_counts[hyg] = hygroscopic_counts.get(hyg, 0) + 1
        
        fam = params.get("family", "unknown")
        families[fam] = families.get(fam, 0) + 1
    
    return {
        "total_materials": len(MATERIAL_PROCESS_PARAMS),
        "by_family": families,
        "by_hygroscopic_level": hygroscopic_counts,
        "drying_required": sum(1 for p in MATERIAL_PROCESS_PARAMS.values() if p.get("drying_required"))
    }
