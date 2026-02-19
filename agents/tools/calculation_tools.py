"""
Calculation Tools.

LangChain tools for engineering calculations.
"""

import math
from typing import Optional, Dict, Any
from dataclasses import dataclass
from langchain_core.tools import tool
from argus.calculations.startup_parameters import get_startup_parameters, SurfaceRequirement, PartComplexity


# =============================================================================
# MATERIAL THERMAL PROPERTIES
# =============================================================================

THERMAL_PROPERTIES = {
    "PA66": {"alpha": 0.09, "t_melt": 270, "t_eject": 120},
    "PA66_GF30": {"alpha": 0.11, "t_melt": 285, "t_eject": 130},
    "PA6": {"alpha": 0.09, "t_melt": 250, "t_eject": 110},
    "PP": {"alpha": 0.08, "t_melt": 230, "t_eject": 90},
    "ABS": {"alpha": 0.08, "t_melt": 240, "t_eject": 95},
    "PC": {"alpha": 0.10, "t_melt": 300, "t_eject": 120},
    "POM": {"alpha": 0.09, "t_melt": 205, "t_eject": 100},
    "PBT": {"alpha": 0.10, "t_melt": 250, "t_eject": 110},
    "PMMA": {"alpha": 0.09, "t_melt": 240, "t_eject": 95},
    "PE": {"alpha": 0.10, "t_melt": 220, "t_eject": 80},
    "HDPE": {"alpha": 0.10, "t_melt": 230, "t_eject": 80},
    "PS": {"alpha": 0.08, "t_melt": 220, "t_eject": 85},
}

# Cavity pressure by material [bar]
CAVITY_PRESSURE = {
    "PA66": 500, "PA66_GF30": 600, "PA6": 450,
    "PP": 350, "PE": 300, "HDPE": 350,
    "ABS": 400, "PC": 550, "POM": 500,
    "PBT": 450, "PMMA": 400, "PS": 350,
}


# =============================================================================
# TOOLS
# =============================================================================

@tool
def calculate_cooling_time(
    wall_thickness: float,
    material: str,
    mold_temp: Optional[float] = None
) -> Dict[str, Any]:
    """
    Calculate cooling time using Ballman-Shusman equation.
    
    Args:
        wall_thickness: Maximum wall thickness in mm
        material: Material type (PA66, PP, ABS, PC, etc.)
        mold_temp: Mold temperature in °C (optional, uses default for material)
    
    Returns:
        Cooling time in seconds with calculation details.
    
    Formula:
        t_c = (s²/π²α) × ln(8/π² × (T_m-T_w)/(T_e-T_w))
    
    Where:
        s = wall thickness [mm]
        α = thermal diffusivity [mm²/s]
        T_m = melt temperature [°C]
        T_w = mold wall temperature [°C]
        T_e = ejection temperature [°C]
    """
    
    # Normalize material name
    mat_key = material.upper().replace("-", "_").replace(" ", "_")
    
    # Get thermal properties
    props = THERMAL_PROPERTIES.get(mat_key)
    if not props:
        # Try base material
        for key in THERMAL_PROPERTIES:
            if key in mat_key or mat_key in key:
                props = THERMAL_PROPERTIES[key]
                break
    
    if not props:
        return {
            "error": f"Unknown material: {material}",
            "available": list(THERMAL_PROPERTIES.keys())
        }
    
    alpha = props["alpha"]  # mm²/s
    t_melt = props["t_melt"]  # °C
    t_eject = props["t_eject"]  # °C
    t_mold = mold_temp if mold_temp else (t_eject - 30)  # Default mold temp
    
    # Ballman-Shusman calculation
    s = wall_thickness
    
    # Temperature ratio
    temp_ratio = (8 / (math.pi ** 2)) * ((t_melt - t_mold) / (t_eject - t_mold))
    
    if temp_ratio <= 0:
        return {
            "error": "Invalid temperature configuration",
            "detail": "Ejection temp must be between mold and melt temp"
        }
    
    # Cooling time
    cooling_time = (s ** 2 / (math.pi ** 2 * alpha)) * math.log(temp_ratio)
    
    # Safety factor 1.1-1.2
    cooling_time_safe = cooling_time * 1.15
    
    return {
        "artifact_type": "cooling_time",
        "inputs": {
            "wall_thickness": f"{wall_thickness} mm",
            "material": material,
            "thermal_diffusivity": f"{alpha} mm²/s",
            "melt_temp": f"{t_melt} °C",
            "mold_temp": f"{t_mold} °C",
            "ejection_temp": f"{t_eject} °C"
        },
        "outputs": {
            "cooling_time": round(cooling_time, 1),
            "cooling_time_with_safety": round(cooling_time_safe, 1),
            "unit": "seconds"
        },
        "metadata": {
            "formula": "t = (s²/π²α) × ln(8/π² × (Tm-Tw)/(Te-Tw))",
            "recommendation": f"Ustawić czas chłodzenia na {round(cooling_time_safe, 0)} sekund",
            "category": "process_setup",
            "complexity": "moderate",
            "accuracy": "high"
        }
    }


@tool
def calculate_clamping_force(
    projected_area: float,
    material: str,
    num_cavities: int = 1,
    safety_factor: float = 1.15
) -> Dict[str, Any]:
    """
    Calculate required clamping force for injection molding.
    
    Args:
        projected_area: Projected area of part + runners in cm²
        material: Material type for cavity pressure estimation
        num_cavities: Number of cavities in the mold
        safety_factor: Safety factor (default 1.15)
    
    Returns:
        Required clamping force in tonnes with calculation details.
    
    Formula:
        F = A × p × k
    
    Where:
        A = projected area [cm²]
        p = cavity pressure [bar]
        k = safety factor
    """
    
    # Normalize material name
    mat_key = material.upper().replace("-", "_").replace(" ", "_")
    
    # Get cavity pressure
    pressure = CAVITY_PRESSURE.get(mat_key)
    if not pressure:
        # Try base material
        for key in CAVITY_PRESSURE:
            if key in mat_key or mat_key in key:
                pressure = CAVITY_PRESSURE[key]
                break
    
    if not pressure:
        pressure = 450  # Default medium pressure
    
    # Total projected area
    total_area = projected_area * num_cavities

    # Calculate force - CORRECTED v2 formula
    # Physical derivation:
    # - 1 bar = 10 N/cm²
    # - F [N] = A [cm²] × P [bar] × 10
    # - F [kN] = (A × P × 10) / 1000 = A × P / 100
    # - F [ton] = F [kN] / 10 = A × P / 1000

    # Direct calculation with safety factor
    force_kn = (total_area * pressure * safety_factor) / 100
    force_tonnes = force_kn / 10

    # Also calculate without safety factor for reference
    force_kn_base = (total_area * pressure) / 100
    force_tonnes_base = force_kn_base / 10
    
    # Recommend machine size (round up to standard sizes)
    standard_sizes = [50, 80, 100, 150, 200, 250, 300, 400, 500, 650, 800, 1000, 1300, 1600, 2000]
    recommended_tonnage = next(
        (size for size in standard_sizes if size >= force_tonnes),
        force_tonnes
    )

    return {
        "artifact_type": "clamping_force",
        "inputs": {
            "projected_area": f"{projected_area} cm²",
            "total_area": f"{total_area} cm²",
            "cavity_count": str(num_cavities),
            "injection_pressure": f"{pressure} bar",
            "safety_factor": str(safety_factor)
        },
        "outputs": {
            "required_force_base": round(force_tonnes_base, 1),
            "required_force_with_safety": round(force_tonnes, 1),
            "required_force_kn": round(force_kn, 1),
            "recommended_machine_size": recommended_tonnage,
            "unit": "tonnes"
        },
        "metadata": {
            "formula": "F [ton] = A [cm²] × P [bar] × SF / 1000",
            "formula_v2": "CORRECTED - verified with Keyence & industry standards",
            "recommendation": f"Wybrać maszynę o sile zwarcia min. {round(force_tonnes, 0)}t, zalecana: {recommended_tonnage}t",
            "category": "process_setup",
            "complexity": "simple",
            "accuracy": "high",
            "machine_utilization": round((force_tonnes / recommended_tonnage) * 100, 1) if recommended_tonnage > 0 else 0
        }
    }


@tool
def calculate_cycle_time(
    cooling_time: float,
    injection_time: float = 2.0,
    holding_time: Optional[float] = None,
    mold_open_close_time: float = 3.0,
    ejection_time: float = 1.5,
    robot_time: float = 0.0
) -> Dict[str, Any]:
    """
    Calculate total cycle time breakdown.
    
    Args:
        cooling_time: Cooling time in seconds
        injection_time: Injection time in seconds (default 2.0)
        holding_time: Holding/packing time in seconds (default = 0.5 × cooling)
        mold_open_close_time: Mold movement time in seconds (default 3.0)
        ejection_time: Part ejection time in seconds (default 1.5)
        robot_time: Robot handling time if applicable (default 0)
    
    Returns:
        Complete cycle time breakdown.
    """
    
    # Estimate holding time if not provided
    if holding_time is None:
        holding_time = cooling_time * 0.5
    
    # Calculate components
    dry_cycle = mold_open_close_time + ejection_time + robot_time
    wet_cycle = injection_time + holding_time + cooling_time
    total_cycle = dry_cycle + wet_cycle
    
    # Productivity calculations
    cycles_per_hour = 3600 / total_cycle if total_cycle > 0 else 0
    
    return {
        "artifact_type": "cycle_time",
        "inputs": {
            "cooling_time": f"{cooling_time} s",
            "injection_time": f"{injection_time} s",
            "holding_time": f"{holding_time} s",
            "mold_open_close_time": f"{mold_open_close_time} s",
            "ejection_time": f"{ejection_time} s",
            "robot_time": f"{robot_time} s"
        },
        "outputs": {
            "total_cycle_time": round(total_cycle, 1),
            "wet_cycle": round(wet_cycle, 1),
            "dry_cycle": round(dry_cycle, 1),
            "unit": "seconds",
            "cycles_per_hour": round(cycles_per_hour, 0),
            "breakdown": {
                "injection_time": round(injection_time, 1),
                "holding_time": round(holding_time, 1),
                "cooling_time": round(cooling_time, 1),
                "mold_open_close": round(mold_open_close_time, 1),
                "ejection": round(ejection_time, 1),
                "robot": round(robot_time, 1)
            }
        },
        "metadata": {
            "formula": "Tc = T_wtrysk + T_dociśnienie + T_chłodzenie + T_otwarcie/zamknięcie + T_wyrzut + T_robot",
            "recommendation": f"Przy tym cyklu możliwe {round(cycles_per_hour, 0)} wtryśnięć/godzinę",
            "category": "process_setup",
            "complexity": "simple",
            "accuracy": "high"
        }
    }


@tool
def calculate_shot_weight(
    part_weight: float,
    num_cavities: int = 1,
    runner_percentage: float = 15.0
) -> Dict[str, Any]:
    """
    Calculate required shot weight.
    
    Args:
        part_weight: Weight of single part in grams
        num_cavities: Number of cavities
        runner_percentage: Runner weight as percentage of parts (default 15%)
    
    Returns:
        Shot weight with machine sizing recommendation.
    """
    
    # Calculate weights
    parts_weight = part_weight * num_cavities
    runner_weight = parts_weight * (runner_percentage / 100)
    total_shot = parts_weight + runner_weight
    
    # Machine should use 20-80% of barrel capacity
    min_barrel = total_shot / 0.8
    max_barrel = total_shot / 0.2
    
    return {
        "artifact_type": "shot_size",
        "inputs": {
            "part_weight": f"{part_weight} g",
            "num_cavities": str(num_cavities),
            "runner_percentage": f"{runner_percentage}%"
        },
        "outputs": {
            "shot_weight": round(total_shot, 1),
            "parts_weight": round(parts_weight, 1),
            "runner_weight": round(runner_weight, 1),
            "unit": "grams",
            "min_barrel_capacity": round(min_barrel, 0),
            "max_barrel_capacity": round(max_barrel, 0)
        },
        "metadata": {
            "recommendation": f"Wybrać maszynę o pojemności wtrysku {round(min_barrel, 0)}-{round(max_barrel, 0)} g",
            "category": "process_setup",
            "complexity": "simple",
            "accuracy": "high"
        }
    }


@tool
def calculate_gate_size(
    wall_thickness: float,
    gate_type: str = "point",
    material: str = "PP"
) -> Dict[str, Any]:
    """
    Calculate recommended gate dimensions.
    
    Args:
        wall_thickness: Wall thickness at gate location in mm
        gate_type: Type of gate (point, tunnel, edge, fan)
        material: Material type
    
    Returns:
        Recommended gate dimensions.
    """
    
    s = wall_thickness
    
    # Gate sizing rules
    gates = {}
    
    if gate_type.lower() == "point":
        # Point gate: d = 0.6 × √(s × A)
        # Simplified for unknown area: d ≈ 0.7 × s
        d = 0.7 * s
        gates = {
            "type": "Przewężka punktowa",
            "diameter": round(max(d, 0.8), 2),
            "diameter_range": f"{round(max(d*0.8, 0.6), 2)}-{round(d*1.2, 2)} mm",
            "formula": "d = 0.6 × √(s × A) lub ~0.7 × s"
        }
    
    elif gate_type.lower() == "tunnel":
        # Tunnel gate: d = 0.8 × √s
        d = 0.8 * math.sqrt(s)
        gates = {
            "type": "Przewężka tunelowa",
            "diameter": round(max(d, 0.8), 2),
            "diameter_range": f"{round(max(d*0.8, 0.6), 2)}-{round(d*1.2, 2)} mm",
            "angle": "30-45°",
            "formula": "d = 0.8 × √s"
        }
    
    elif gate_type.lower() == "edge":
        # Edge gate: h = 0.7-0.8 × s, w = 2-3 × h
        h = 0.75 * s
        w = 2.5 * h
        gates = {
            "type": "Przewężka krawędziowa",
            "height": round(max(h, 0.5), 2),
            "width": round(max(w, 1.5), 2),
            "height_range": f"{round(0.7*s, 2)}-{round(0.8*s, 2)} mm",
            "width_range": f"{round(2*h, 2)}-{round(3*h, 2)} mm",
            "formula": "h = 0.7-0.8 × s, w = 2-3 × h"
        }
    
    elif gate_type.lower() == "fan":
        # Fan gate: similar to edge but wider
        h = 0.75 * s
        w = 4 * h
        gates = {
            "type": "Przewężka wachlarzowa",
            "height": round(max(h, 0.5), 2),
            "width": round(max(w, 3), 2),
            "formula": "h = 0.7-0.8 × s, w = 4-6 × h"
        }
    
    else:
        return {
            "error": f"Unknown gate type: {gate_type}",
            "available_types": ["point", "tunnel", "edge", "fan"]
        }
    
    return {
        "artifact_type": "gate_size",
        "inputs": {
            "wall_thickness": f"{wall_thickness} mm",
            "gate_type": gate_type,
            "material": material
        },
        "outputs": gates,
        "metadata": {
            "formula": gates.get("formula", ""),
            "recommendation": f"Dla grubości ścianki {wall_thickness}mm zalecana {gates.get('type', gate_type)}",
            "category": "mold_design",
            "complexity": "moderate",
            "accuracy": "medium"
        }
    }


@tool
def calculate_shrinkage(
    nominal_dimension: float,
    material: str,
    direction: str = "parallel"
) -> Dict[str, Any]:
    """
    Calculate mold dimension accounting for shrinkage.
    
    Args:
        nominal_dimension: Desired part dimension in mm
        material: Material type
        direction: Shrinkage direction (parallel or perpendicular to flow)
    
    Returns:
        Required mold dimension and shrinkage details.
    """
    
    # Shrinkage values (%)
    SHRINKAGE = {
        "PA66_GF30": {"parallel": 0.3, "perpendicular": 0.8},
        "PA66": {"parallel": 1.5, "perpendicular": 1.5},
        "PA6": {"parallel": 1.2, "perpendicular": 1.2},
        "PP": {"parallel": 1.5, "perpendicular": 1.5},
        "ABS": {"parallel": 0.5, "perpendicular": 0.5},
        "PC": {"parallel": 0.6, "perpendicular": 0.6},
        "POM": {"parallel": 2.0, "perpendicular": 2.0},
        "PE": {"parallel": 2.0, "perpendicular": 2.0},
    }
    
    # Normalize
    mat_key = material.upper().replace("-", "_").replace(" ", "_")
    
    shrink_data = SHRINKAGE.get(mat_key)
    if not shrink_data:
        for key in SHRINKAGE:
            if key in mat_key or mat_key in key:
                shrink_data = SHRINKAGE[key]
                break
    
    if not shrink_data:
        return {
            "error": f"Shrinkage data not found for: {material}",
            "available": list(SHRINKAGE.keys())
        }
    
    shrinkage_pct = shrink_data.get(direction.lower(), shrink_data["parallel"])
    
    # Calculate mold dimension
    # L_mold = L_part × (1 + S/100)
    mold_dimension = nominal_dimension * (1 + shrinkage_pct / 100)
    
    return {
        "artifact_type": "shrinkage",
        "inputs": {
            "nominal_dimension": f"{nominal_dimension} mm",
            "material": material,
            "direction": direction
        },
        "outputs": {
            "mold_dimension": round(mold_dimension, 3),
            "shrinkage_percent": shrinkage_pct,
            "shrinkage_mm": round(mold_dimension - nominal_dimension, 3),
            "unit": "mm"
        },
        "metadata": {
            "formula": "L_forma = L_wypraska × (1 + S/100)",
            "recommendation": f"Wymiar formy: {round(mold_dimension, 3)}mm (skurcz {shrinkage_pct}%)",
            "category": "mold_design",
            "complexity": "simple",
            "accuracy": "high",
            "note": "Dla wypełniaczy włóknistych skurcz różny równolegle i prostopadle do kierunku płynięcia"
        }
    }


@tool
def calculate_dosing_stroke(
    shot_weight: float,
    screw_diameter: float,
    material_density: float = 1.1
) -> Dict[str, Any]:
    """
    Calculate required dosing stroke for shot weight.

    Args:
        shot_weight: Total shot weight in grams
        screw_diameter: Screw diameter in mm
        material_density: Material density in g/cm³ (default 1.1)

    Returns:
        Required dosing stroke in mm with cushion recommendations.

    Formula:
        V = m / ρ  [cm³]
        L = V / (π × (D/2)² / 100)  [mm]
    """

    # Calculate volume
    volume_cm3 = shot_weight / material_density

    # Calculate stroke
    # A = π × r² [mm²] = π × (D/2)²
    screw_area_mm2 = math.pi * (screw_diameter / 2) ** 2
    screw_area_cm2 = screw_area_mm2 / 100  # Convert to cm²

    dosing_stroke = volume_cm3 / screw_area_cm2 * 10  # Convert cm to mm

    # Cushion recommendation (3-10mm typically)
    cushion_min = 3.0
    cushion_max = min(10.0, dosing_stroke * 0.1)
    cushion_recommended = max(cushion_min, min(5.0, cushion_max))

    # Total stroke needed
    total_stroke = dosing_stroke + cushion_recommended

    # Decompression recommendation
    decomp_before = 3.0  # mm
    decomp_after = 5.0  # mm

    return {
        "artifact_type": "dosing_stroke",
        "inputs": {
            "shot_weight": f"{shot_weight} g",
            "screw_diameter": f"{screw_diameter} mm",
            "material_density": f"{material_density} g/cm³",
            "calculated_volume": f"{round(volume_cm3, 2)} cm³"
        },
        "outputs": {
            "dosing_stroke": round(dosing_stroke, 1),
            "cushion": round(cushion_recommended, 1),
            "total_stroke": round(total_stroke, 1),
            "unit": "mm",
            "cushion_range": f"{cushion_min}-{cushion_max:.1f} mm",
            "decompression_before": f"{decomp_before} mm",
            "decompression_after": f"{decomp_after} mm"
        },
        "metadata": {
            "formula": "L = (m/ρ) / (π×(D/2)²/100) × 10",
            "recommendation": f"Dawka: {round(dosing_stroke, 1)}mm, poduszka: {round(cushion_recommended, 1)}mm, razem: {round(total_stroke, 1)}mm",
            "category": "process_setup",
            "complexity": "moderate",
            "accuracy": "high"
        }
    }

@tool
def generate_startup_params(
    material: str,
    wall_thickness_mm: float,
    flow_length_mm: float = 100.0,
    surface_requirement: str = "standard",
    part_complexity: str = "moderate"
) -> Dict[str, Any]:
    """
    Generate complete startup parameters for injection molding process.

    Args:
        material: Material code (e.g., "PA66_GF30", "ABS", "PP")
        wall_thickness_mm: Nominal wall thickness in mm
        flow_length_mm: Approximate flow path length in mm (default 100)
        surface_requirement: Surface requirements (technical, standard, high_gloss, textured)
        part_complexity: Part geometry complexity (simple, moderate, complex)

    Returns:
        Complete startup parameters including temperatures, pressures, speeds, and times.

    Formula:
        Based on material-specific knowledge databases from:
        - Arburg Practical Guide
        - LANXESS Processing Data
        - Scientific Molding Principles (RJG)
        - Material supplier datasheets
    """

    # Convert string enums
    try:
        surface = SurfaceRequirement(surface_requirement.lower())
    except ValueError:
        surface = SurfaceRequirement.STANDARD

    try:
        complexity = PartComplexity(part_complexity.lower())
    except ValueError:
        complexity = PartComplexity.MODERATE

    # Get startup parameters
    try:
        params = get_startup_parameters(
            material_id=material,
            wall_thickness_mm=wall_thickness_mm,
            flow_length_mm=flow_length_mm,
            surface_requirement=surface,
            part_complexity=complexity
        )
    except Exception as e:
        return {
            "error": f"Unable to generate parameters for {material}: {str(e)}",
            "suggestion": "Check material code or use standard parameters"
        }

    return {
        "artifact_type": "startup_parameters",
        "inputs": {
            "material": material,
            "wall_thickness": f"{wall_thickness_mm} mm",
            "flow_length": f"{flow_length_mm} mm",
            "surface_requirement": surface_requirement,
            "part_complexity": part_complexity,
            "wall_category": params.wall_category.value
        },
        "outputs": {
            "temperatures": {
                "melt_temp": params.melt_temp_c,
                "melt_temp_range": f"{params.melt_temp_range[0]}-{params.melt_temp_range[1]} °C",
                "mold_temp": params.mold_temp_c,
                "mold_temp_range": f"{params.mold_temp_range[0]}-{params.mold_temp_range[1]} °C",
                "barrel_zones": [
                    params.barrel_zone_1_c,
                    params.barrel_zone_2_c,
                    params.barrel_zone_3_c,
                    params.barrel_zone_4_c
                ],
                "nozzle_temp": params.nozzle_temp_c,
                "unit": "°C"
            },
            "pressures": {
                "injection_pressure": params.injection_pressure_bar,
                "injection_pressure_max": params.injection_pressure_max_bar,
                "holding_pressure": params.holding_pressure_bar,
                "holding_pressure_percent": f"{params.holding_pressure_percent}%",
                "back_pressure": params.back_pressure_bar,
                "unit": "bar"
            },
            "speeds": {
                "injection_speed": params.injection_speed_mm_s,
                "injection_speed_range": f"{params.injection_speed_range[0]}-{params.injection_speed_range[1]} mm/s",
                "injection_speed_profile": params.injection_speed_profile,
                "screw_rpm": params.screw_rpm,
                "screw_rpm_range": f"{params.screw_rpm_range[0]}-{params.screw_rpm_range[1]} RPM"
            },
            "times": {
                "injection_time": params.injection_time_s,
                "holding_time": params.holding_time_s,
                "cooling_time": params.cooling_time_s,
                "cycle_time": params.cycle_time_s,
                "unit": "seconds"
            },
            "process_control": {
                "vp_switchover": f"{params.vp_switchover_percent}%",
                "cushion": params.cushion_mm,
                "cushion_range": f"{params.cushion_range[0]}-{params.cushion_range[1]} mm"
            }
        },
        "metadata": {
            "formula": "Based on material databases: Arburg, LANXESS, RJG Scientific Molding",
            "recommendation": f"Parametry startowe dla {material}, grubość {wall_thickness_mm}mm. Rozpocznij od tych wartości i optymalizuj proces.",
            "category": "process_setup",
            "complexity": "complex",
            "accuracy": "high",
            "notes": params.notes,
            "warnings": params.warnings
        }
    }


# =============================================================================
# HYBRID TOOLS - Phase B: Combining Deterministic + RAG
# =============================================================================

@tool
async def suggest_parameters_with_context(
    material: str,
    wall_thickness_mm: float,
    part_type: Optional[str] = None,
    surface_requirement: Optional[str] = None
) -> Dict[str, Any]:
    """
    Calculate startup parameters with handbook context and processing tips.

    **HYBRID TOOL**: Combines:
    1. Deterministic parameter calculation (formulas + material databases)
    2. Processing tips from Injection Molding Handbook (RAG)
    3. Common defects prevention for this material (RAG)

    This is the ENHANCED parameter calculation that provides:
    - WHAT parameters to use (deterministic calculation)
    - WHY these values work (handbook theory)
    - WHAT TO AVOID (common issues + prevention)

    Args:
        material: Material grade (PP-H, PA6, ABS, PC, etc.)
        wall_thickness_mm: Nominal wall thickness in mm
        part_type: Optional part type (thin_wall, thick_section, optical, etc.)
        surface_requirement: Optional surface quality (high_gloss, textured, standard)

    Returns:
        {
            "calculated_params": {
                "temperatures": {...},
                "pressures": {...},
                "speeds": {...},
                "times": {...}
            },
            "handbook_tips": [
                {
                    "tip": "For PP-H thin-wall parts increase injection speed...",
                    "source": "Injection Molding Handbook, Ch. 5, p.420",
                    "relevance_score": 0.87
                }
            ],
            "common_issues": [
                {
                    "defect": "short_shot",
                    "probability": "medium",
                    "prevention": "Ensure gate seal time > 50% cooling time",
                    "source": "Handbook Ch. 8"
                }
            ],
            "material_notes": [
                "PP-H has high shrinkage (1.5-2.0%)",
                "Prone to warpage in thin sections"
            ],
            "confidence": "high"
        }
    """
    from argus.db.session import get_async_session
    from argus.db.models import EmbeddingType
    from argus.rag.hybrid_retriever import HybridRetriever, SearchStrategy

    # STEP 1: Deterministic calculation using existing function
    base_result = get_startup_params_tool(material, wall_thickness_mm, part_type, surface_requirement)

    if "error" in base_result:
        return base_result

    # STEP 2: RAG - Processing tips for this material + thickness
    db = await get_async_session()

    async with db:
        retriever = HybridRetriever(db)

        # Query 1: Material-specific processing recommendations
        tips_query = f"Processing recommendations for {material} at {wall_thickness_mm}mm wall thickness"
        if part_type:
            tips_query += f" for {part_type} parts"
        if surface_requirement and surface_requirement != "standard":
            tips_query += f" with {surface_requirement} finish"

        tips_results = await retriever.retrieve(
            query=tips_query,
            top_k=3,
            embedding_types=[EmbeddingType.CORE_KB],
            strategy=SearchStrategy.HYBRID,
            metadata_filter={"book_title": "Injection Molding Handbook"}
        )

        # Query 2: Common defects and prevention for this material
        defects_query = f"Common defects problems and troubleshooting for {material}"
        if wall_thickness_mm < 2.0:
            defects_query += " thin wall molding"
        elif wall_thickness_mm > 5.0:
            defects_query += " thick section molding"

        defects_results = await retriever.retrieve(
            query=defects_query,
            top_k=3,
            embedding_types=[EmbeddingType.CORE_KB],
            strategy=SearchStrategy.HYBRID,
            metadata_filter={"book_title": "Injection Molding Handbook"}
        )

    # STEP 3: Extract handbook tips
    handbook_tips = []
    if tips_results and tips_results.results:
        for result in tips_results.results[:3]:
            tip_text = result.content[:300].strip()
            if tip_text:
                handbook_tips.append({
                    "tip": tip_text,
                    "source": _format_source(result.metadata),
                    "relevance_score": round(result.combined_score, 3)
                })

    # STEP 4: Extract common issues and prevention tips
    common_issues = []
    if defects_results and defects_results.results:
        for result in defects_results.results[:3]:
            content = result.content.lower()

            # Try to identify defect type from content
            defect_type = "unknown"
            for defect in ["warpage", "sink mark", "short shot", "flash", "burn mark", "weld line"]:
                if defect in content:
                    defect_type = defect.replace(" ", "_")
                    break

            # Extract prevention tip (first sentence mentioning "prevent", "avoid", or "ensure")
            sentences = result.content.split('.')
            prevention = ""
            for sent in sentences:
                sent_lower = sent.lower()
                if any(word in sent_lower for word in ["prevent", "avoid", "ensure", "check", "monitor"]):
                    prevention = sent.strip()
                    break

            if not prevention and sentences:
                prevention = sentences[0].strip()

            # Estimate probability based on material + thickness context
            probability = "medium"
            if defect_type == "short_shot" and wall_thickness_mm < 1.5:
                probability = "high"
            elif defect_type == "warpage" and wall_thickness_mm > 4.0:
                probability = "high"
            elif defect_type == "sink_mark" and wall_thickness_mm > 3.0:
                probability = "high"

            common_issues.append({
                "defect": defect_type,
                "probability": probability,
                "prevention": prevention[:200] if prevention else "Monitor process stability",
                "source": _format_source(result.metadata),
                "relevance_score": round(result.combined_score, 3)
            })

    # STEP 5: Material-specific notes (from base calculation)
    material_notes = []
    if base_result.get("metadata", {}).get("notes"):
        material_notes.extend(base_result["metadata"]["notes"])
    if base_result.get("metadata", {}).get("warnings"):
        material_notes.extend(base_result["metadata"]["warnings"])

    # STEP 6: Calculate confidence
    confidence = _calculate_confidence(
        base_calculation_valid=True,
        handbook_tips_count=len(handbook_tips),
        tips_avg_relevance=sum(t["relevance_score"] for t in handbook_tips) / max(len(handbook_tips), 1)
    )

    # STEP 7: Build enhanced response
    return {
        "status": "success",
        "calculated_params": base_result["result"],
        "handbook_tips": handbook_tips,
        "common_issues": common_issues,
        "material_notes": material_notes,
        "confidence": confidence,
        "handbook_available": len(handbook_tips) > 0,
        "metadata": {
            "material": material,
            "wall_thickness_mm": wall_thickness_mm,
            "part_type": part_type or "standard",
            "surface_requirement": surface_requirement or "standard",
            "calculation_source": "Material databases + Injection Molding Handbook"
        }
    }


def _format_source(metadata: Dict) -> str:
    """Format source citation from metadata."""
    book = metadata.get("book_title", "Knowledge Base")
    chapter = metadata.get("chapter_title", "")
    page = metadata.get("page_number", "")

    if chapter and page:
        return f"{book}, {chapter}, p.{page}"
    elif page:
        return f"{book}, p.{page}"
    return book


def _calculate_confidence(
    base_calculation_valid: bool,
    handbook_tips_count: int,
    tips_avg_relevance: float
) -> str:
    """Calculate overall confidence level for parameter suggestions."""
    if not base_calculation_valid:
        return "low"

    if handbook_tips_count >= 2 and tips_avg_relevance > 0.75:
        return "high"
    elif handbook_tips_count >= 1 and tips_avg_relevance > 0.60:
        return "medium"
    else:
        return "medium"  # Base calculation is reliable even without handbook
