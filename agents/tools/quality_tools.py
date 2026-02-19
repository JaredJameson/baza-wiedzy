"""
Quality Analysis Tools.

LangChain tools for quality and structural calculations in injection molding.
"""

import math
from typing import Optional, Dict, Any
from langchain_core.tools import tool


# =============================================================================
# TOOLS
# =============================================================================

@tool
def calculate_mold_deflection(
    plate_length: float,
    plate_width: float,
    plate_thickness: float,
    cavity_pressure: float = 800,
    support_type: str = "simply_supported"
) -> Dict[str, Any]:
    """
    Calculate mold plate deflection under cavity pressure.

    Use this tool to verify mold plate thickness
    and analyze structural integrity.

    Args:
        plate_length: Plate length (parallel to flow) in mm
        plate_width: Plate width in mm
        plate_thickness: Plate thickness in mm
        cavity_pressure: Cavity pressure in bar (default 800)
        support_type: Support condition - 'simply_supported' or 'fixed' (default 'simply_supported')

    Returns:
        Deflection analysis with safety recommendations.

    Example:
        calculate_mold_deflection(400, 300, 50, 1000, "fixed")
    """
    # Steel properties
    E = 200000  # Elastic modulus MPa
    poisson = 0.3
    yield_strength = 250  # MPa for standard steel

    # Convert pressure to MPa
    pressure_mpa = cavity_pressure / 10

    # Plate aspect ratio
    a = plate_length
    b = plate_width
    t = plate_thickness

    # Use larger dimension for calculation
    if a < b:
        a, b = b, a

    aspect_ratio = a / b

    # Coefficient based on support type and aspect ratio
    # Simplified Roark's formulas
    if support_type.lower() == "simply_supported":
        # Simply supported on all edges
        if aspect_ratio <= 1.0:
            alpha = 0.044
            beta = 0.287
        elif aspect_ratio <= 1.5:
            alpha = 0.068
            beta = 0.350
        else:
            alpha = 0.084
            beta = 0.400
    else:  # Fixed edges
        if aspect_ratio <= 1.0:
            alpha = 0.014
            beta = 0.140
        elif aspect_ratio <= 1.5:
            alpha = 0.023
            beta = 0.180
        else:
            alpha = 0.028
            beta = 0.200

    # Maximum deflection
    # δ = α × p × a⁴ / (E × t³)
    deflection = alpha * pressure_mpa * (a ** 4) / (E * (t ** 3))

    # Maximum stress
    # σ = β × p × (a/t)²
    max_stress = beta * pressure_mpa * ((a / t) ** 2)

    # Safety factor
    safety_factor = yield_strength / max_stress if max_stress > 0 else 999

    # Deflection ratio (L/deflection) - typically should be > 1000
    deflection_ratio = a / deflection if deflection > 0 else 9999

    # Recommended thickness if not adequate
    if safety_factor < 2:
        recommended_thickness = t * math.sqrt(2 / safety_factor)
    else:
        recommended_thickness = t

    # Support pillar spacing recommendation
    if deflection > 0.1 or safety_factor < 2:
        pillar_spacing = min(100, a / 3)  # Max 100mm or 1/3 of length
    else:
        pillar_spacing = a / 2

    warnings = []
    recommendations = []

    if deflection > 0.1:
        warnings.append("Nadmierne ugięcie płyty - wpływ na wymiary detalu")
    if deflection > 0.05:
        warnings.append("Ugięcie może powodować wypływki (flash)")
    if safety_factor < 2:
        warnings.append("Niski współczynnik bezpieczeństwa!")
        recommendations.append(f"Zwiększ grubość płyty do {round(recommended_thickness, 0)} mm")
    if safety_factor < 1.5:
        warnings.append("KRYTYCZNE: Ryzyko trwałego odkształcenia!")

    if deflection > 0.02:
        recommendations.append(f"Dodaj słupy podpierające co {round(pillar_spacing, 0)} mm")
    recommendations.append("Dla dużych form rozważ płyty z wstępnym napięciem")

    return {
        "status": "success",
        "max_deflection_mm": round(deflection, 4),
        "max_stress_MPa": round(max_stress, 1),
        "safety_factor": round(safety_factor, 2),
        "deflection_ratio": round(deflection_ratio, 0),
        "structural_assessment": {
            "deflection_ok": deflection < 0.1,
            "stress_ok": safety_factor >= 2,
            "overall": "OK" if (deflection < 0.1 and safety_factor >= 2) else "WYMAGA POPRAWY"
        },
        "recommended_thickness_mm": round(recommended_thickness, 0),
        "support_pillar_spacing_mm": round(pillar_spacing, 0),
        "inputs": {
            "plate_length_mm": plate_length,
            "plate_width_mm": plate_width,
            "plate_thickness_mm": plate_thickness,
            "cavity_pressure_bar": cavity_pressure,
            "support_type": support_type
        },
        "warnings": warnings,
        "recommendations": recommendations,
        "recommendation_pl": f"Ugięcie: {round(deflection * 1000, 1)} μm, "
                            f"SF: {round(safety_factor, 1)} - "
                            f"{'OK' if safety_factor >= 2 else 'zwiększ grubość!'}"
    }


@tool
def calculate_tolerance_limits(
    nominal_dimension: float,
    tolerance_grade: str = "IT7",
    material: str = "PP",
    dimension_type: str = "general"
) -> Dict[str, Any]:
    """
    Calculate tolerance limits according to ISO standards.

    Use this tool to determine achievable tolerances
    for injection molded parts.

    Args:
        nominal_dimension: Nominal dimension in mm
        tolerance_grade: ISO tolerance grade (IT5-IT14, default IT7)
        material: Material type for shrinkage consideration
        dimension_type: 'general', 'precision', 'functional' (default 'general')

    Returns:
        Tolerance limits with DIN 16901 recommendations.

    Example:
        calculate_tolerance_limits(50, "IT8", "PA66_GF30", "precision")
    """
    # ISO tolerance values (microns) for different grades at ~50mm nominal
    # Formula: IT = 10^(0.2×(ITn-1)) × (0.45×D^(1/3) + 0.001×D)
    IT_factors = {
        "IT5": 7, "IT6": 10, "IT7": 16, "IT8": 25,
        "IT9": 40, "IT10": 64, "IT11": 100, "IT12": 160,
        "IT13": 250, "IT14": 400
    }

    # Get base tolerance
    grade = tolerance_grade.upper()
    base_factor = IT_factors.get(grade, IT_factors["IT7"])

    # Size factor (approximate for nominal dimension)
    d = nominal_dimension
    size_factor = 0.45 * (d ** (1/3)) + 0.001 * d

    # Calculate tolerance in mm
    tolerance_um = base_factor * size_factor
    tolerance_mm = tolerance_um / 1000

    # Material shrinkage variation factor
    shrinkage_factors = {
        "PA66_GF30": 0.4,  # Low variation (filled)
        "PA66": 1.0,
        "PA6": 0.9,
        "PP": 1.2,  # High variation
        "PE": 1.3,
        "ABS": 0.5,  # Low variation
        "PC": 0.6,
        "POM": 1.1,
        "PBT": 0.8,
    }

    mat_key = material.upper().replace("-", "_").replace(" ", "_")
    material_factor = shrinkage_factors.get(mat_key, 1.0)

    # Adjust tolerance for material
    adjusted_tolerance = tolerance_mm * material_factor

    # DIN 16901 tolerance groups
    if adjusted_tolerance < 0.1:
        din_group = "Precyzyjne (Gruppe 1)"
        achievability = "Trudne - wymaga kontroli procesu"
    elif adjusted_tolerance < 0.2:
        din_group = "Dokładne (Gruppe 2)"
        achievability = "Możliwe przy stabilnym procesie"
    elif adjusted_tolerance < 0.4:
        din_group = "Średnie (Gruppe 3)"
        achievability = "Standardowe"
    else:
        din_group = "Ogólne (Gruppe 4)"
        achievability = "Łatwe do osiągnięcia"

    # Dimension type adjustments
    type_factors = {
        "general": 1.0,
        "precision": 0.7,
        "functional": 0.5
    }
    type_factor = type_factors.get(dimension_type.lower(), 1.0)

    final_tolerance = adjusted_tolerance * type_factor

    # Calculate limits
    upper_limit = nominal_dimension + final_tolerance / 2
    lower_limit = nominal_dimension - final_tolerance / 2

    # Mold compensation (assuming average shrinkage ~1.5%)
    shrinkage_pct = 1.5
    mold_nominal = nominal_dimension * (1 + shrinkage_pct / 100)
    mold_upper = upper_limit * (1 + shrinkage_pct / 100)
    mold_lower = lower_limit * (1 + shrinkage_pct / 100)

    warnings = []
    recommendations = []

    if final_tolerance < 0.05:
        warnings.append("Bardzo ciasna tolerancja - trudna do osiągnięcia")
        recommendations.append("Rozważ obróbkę wykończeniową")
    if material_factor > 1.0:
        recommendations.append("Materiał o wysokiej zmienności skurczu - kontroluj parametry")
    if dimension_type == "functional":
        recommendations.append("Dla wymiarów funkcjonalnych przeprowadź badanie zdolności procesu")

    return {
        "status": "success",
        "tolerance_mm": round(final_tolerance, 4),
        "tolerance_um": round(final_tolerance * 1000, 1),
        "limits": {
            "upper_limit_mm": round(upper_limit, 4),
            "lower_limit_mm": round(lower_limit, 4),
            "range_mm": round(final_tolerance, 4)
        },
        "mold_dimensions": {
            "nominal_mm": round(mold_nominal, 3),
            "upper_mm": round(mold_upper, 3),
            "lower_mm": round(mold_lower, 3)
        },
        "din_16901": {
            "group": din_group,
            "achievability": achievability
        },
        "factors": {
            "base_tolerance_um": tolerance_um,
            "material_factor": material_factor,
            "type_factor": type_factor
        },
        "inputs": {
            "nominal_dimension_mm": nominal_dimension,
            "tolerance_grade": tolerance_grade,
            "material": material,
            "dimension_type": dimension_type
        },
        "warnings": warnings,
        "recommendations": recommendations,
        "recommendation_pl": f"Tolerancja: ±{round(final_tolerance/2, 3)} mm "
                            f"(całk. {round(final_tolerance, 3)} mm) - {din_group}"
    }


@tool
def calculate_part_quality_risk(
    wall_thickness: float,
    flow_length: float,
    material: str = "PP",
    num_gates: int = 1,
    has_ribs: bool = False,
    has_bosses: bool = False
) -> Dict[str, Any]:
    """
    Assess quality risk factors for injection molded part.

    Use this tool to identify potential quality issues
    based on part geometry and design features.

    Args:
        wall_thickness: Nominal wall thickness in mm
        flow_length: Maximum flow path length in mm
        material: Material type
        num_gates: Number of injection gates (default 1)
        has_ribs: Whether part has ribs (default False)
        has_bosses: Whether part has bosses (default False)

    Returns:
        Quality risk assessment with recommendations.

    Example:
        calculate_part_quality_risk(2.5, 180, "PA66_GF30", 2, True, True)
    """
    # Initialize risk scores (0-10 scale)
    risks = {
        "sink_marks": 0,
        "warpage": 0,
        "short_shots": 0,
        "weld_lines": 0,
        "flow_marks": 0,
        "voids": 0
    }

    # Flow ratio risk
    flow_ratio = flow_length / wall_thickness

    if flow_ratio > 200:
        risks["short_shots"] += 4
        risks["flow_marks"] += 3
    elif flow_ratio > 150:
        risks["short_shots"] += 2
        risks["flow_marks"] += 2
    elif flow_ratio > 100:
        risks["short_shots"] += 1
        risks["flow_marks"] += 1

    # Wall thickness risk
    if wall_thickness > 4:
        risks["sink_marks"] += 4
        risks["voids"] += 3
    elif wall_thickness > 3:
        risks["sink_marks"] += 2
        risks["voids"] += 1
    elif wall_thickness < 1.5:
        risks["short_shots"] += 2
        risks["warpage"] += 2

    # Multiple gates risk
    if num_gates > 1:
        risks["weld_lines"] += min(num_gates * 2, 6)

    # Features risk
    if has_ribs:
        risks["sink_marks"] += 3
        risks["warpage"] += 2
    if has_bosses:
        risks["sink_marks"] += 2
        risks["voids"] += 1

    # Material-specific risks
    mat_key = material.upper().replace("-", "_").replace(" ", "_")
    if "GF" in mat_key:
        risks["warpage"] += 3  # Fiber orientation
        risks["flow_marks"] += 2
    if mat_key in ["PP", "PE"]:
        risks["sink_marks"] += 2  # High shrinkage
        risks["warpage"] += 2
    if mat_key in ["PC"]:
        risks["flow_marks"] += 2  # High viscosity

    # Cap all risks at 10
    risks = {k: min(v, 10) for k, v in risks.items()}

    # Overall risk score
    overall_risk = sum(risks.values()) / len(risks)

    # Risk level classification
    if overall_risk < 2:
        risk_level = "Niski"
        risk_color = "green"
    elif overall_risk < 4:
        risk_level = "Umiarkowany"
        risk_color = "yellow"
    elif overall_risk < 6:
        risk_level = "Podwyższony"
        risk_color = "orange"
    else:
        risk_level = "Wysoki"
        risk_color = "red"

    # Sort risks by severity
    sorted_risks = sorted(risks.items(), key=lambda x: x[1], reverse=True)
    top_risks = [r for r in sorted_risks if r[1] > 2]

    # Generate recommendations based on top risks
    recommendations = []
    warnings = []

    if risks["sink_marks"] > 4:
        warnings.append("Wysokie ryzyko zapadnięć")
        recommendations.append("Zmniejsz grubość ścianek, optymalizuj żebra")
    if risks["warpage"] > 4:
        warnings.append("Wysokie ryzyko odkształceń")
        recommendations.append("Zbalansuj chłodzenie, rozważ lokalizację wlewu")
    if risks["short_shots"] > 4:
        warnings.append("Ryzyko niedolewów")
        recommendations.append("Dodaj punkty wtrysku lub zwiększ grubość")
    if risks["weld_lines"] > 4:
        warnings.append("Widoczne linie łączenia")
        recommendations.append("Optymalizuj pozycje wlewów, zwiększ temp. stopu")
    if risks["voids"] > 4:
        warnings.append("Ryzyko pustek wewnętrznych")
        recommendations.append("Wydłuż docisk, zmniejsz grubość ścianek")
    if risks["flow_marks"] > 4:
        warnings.append("Możliwe ślady płynięcia")
        recommendations.append("Zwiększ prędkość wtrysku, podwyż temp. formy")

    if not recommendations:
        recommendations.append("Konstrukcja w normie - standardowe parametry procesu")

    return {
        "status": "success",
        "overall_risk_score": round(overall_risk, 1),
        "risk_level": risk_level,
        "individual_risks": risks,
        "top_concerns": [{"defect": r[0], "score": r[1]} for r in top_risks[:3]],
        "design_factors": {
            "flow_ratio": round(flow_ratio, 1),
            "wall_thickness_mm": wall_thickness,
            "num_gates": num_gates,
            "has_ribs": has_ribs,
            "has_bosses": has_bosses
        },
        "inputs": {
            "wall_thickness_mm": wall_thickness,
            "flow_length_mm": flow_length,
            "material": material,
            "num_gates": num_gates
        },
        "warnings": warnings,
        "recommendations": recommendations,
        "recommendation_pl": f"Ryzyko jakościowe: {risk_level} ({round(overall_risk, 1)}/10) - "
                            f"główne: {', '.join([r[0] for r in top_risks[:2]])}"
    }


@tool
def calculate_draft_angle(
    wall_height: float,
    surface_finish: str = "standard",
    material: str = "PP"
) -> Dict[str, Any]:
    """
    Calculate recommended draft angle for part ejection.

    Use this tool to determine minimum draft angles
    based on depth, finish, and material.

    Args:
        wall_height: Wall/feature height (depth) in mm
        surface_finish: Surface finish - 'polished', 'standard', 'textured', 'heavy_texture'
        material: Material type

    Returns:
        Draft angle recommendations with ejection analysis.

    Example:
        calculate_draft_angle(30, "textured", "ABS")
    """
    # Base draft requirements by finish
    finish_draft = {
        "polished": 0.5,
        "standard": 1.0,
        "textured": 1.5,
        "heavy_texture": 3.0,
        "edm": 1.0
    }

    base_draft = finish_draft.get(surface_finish.lower(), 1.0)

    # Material shrinkage factor (high shrink = more grip = more draft needed)
    shrinkage_factors = {
        "PP": 1.3, "PE": 1.4, "PA66": 1.1, "PA66_GF30": 1.0,
        "ABS": 0.9, "PC": 1.0, "POM": 1.2, "PS": 0.9
    }

    mat_key = material.upper().replace("-", "_").replace(" ", "_")
    shrink_factor = shrinkage_factors.get(mat_key, 1.0)

    # Depth factor (deeper = more draft)
    if wall_height > 50:
        depth_factor = 1.3
    elif wall_height > 30:
        depth_factor = 1.15
    elif wall_height > 15:
        depth_factor = 1.0
    else:
        depth_factor = 0.9

    # Calculate recommended draft
    recommended_draft = base_draft * shrink_factor * depth_factor

    # Minimum absolute draft
    minimum_draft = max(0.5, base_draft * 0.7)

    # Maximum practical (for deep parts)
    maximum_draft = min(5.0, recommended_draft * 1.5)

    # Calculate dimensional impact
    # Taper = height × tan(draft)
    taper_recommended = wall_height * math.tan(math.radians(recommended_draft))
    taper_minimum = wall_height * math.tan(math.radians(minimum_draft))

    # Per side or per face
    taper_per_side = taper_recommended / 2

    warnings = []
    recommendations = []

    if surface_finish == "heavy_texture":
        warnings.append("Ciężka tekstura wymaga znacznego pochylenia")
        recommendations.append("Tekstura powinna zanikać przy linii podziału")
    if wall_height > 40 and recommended_draft < 1.5:
        warnings.append("Głęboka część - rozważ większe pochylenie")
    if shrink_factor > 1.2:
        recommendations.append("Materiał o wysokim skurczu - użyj górnego zakresu pochylenia")

    recommendations.append(f"Dla tekstury VDI 24-33: dodaj 1.5° na każde 0.025mm głębokości")

    return {
        "status": "success",
        "recommended_draft_deg": round(recommended_draft, 2),
        "minimum_draft_deg": round(minimum_draft, 2),
        "maximum_draft_deg": round(maximum_draft, 2),
        "dimensional_impact": {
            "total_taper_mm": round(taper_recommended, 3),
            "taper_per_side_mm": round(taper_per_side, 3),
            "at_minimum_mm": round(taper_minimum, 3)
        },
        "factors": {
            "base_for_finish": base_draft,
            "shrinkage_factor": shrink_factor,
            "depth_factor": round(depth_factor, 2)
        },
        "inputs": {
            "wall_height_mm": wall_height,
            "surface_finish": surface_finish,
            "material": material
        },
        "warnings": warnings,
        "recommendations": recommendations,
        "recommendation_pl": f"Pochylenie: {round(recommended_draft, 1)}° "
                            f"(min: {round(minimum_draft, 1)}°, zbieżność: {round(taper_per_side, 2)} mm/stronę)"
    }


# =============================================================================
# TOOL LIST EXPORT
# =============================================================================

QUALITY_TOOLS = [
    calculate_mold_deflection,
    calculate_tolerance_limits,
    calculate_part_quality_risk,
    calculate_draft_angle,
]
