"""
Validation Tools using Parameter Limits.

Real-time parameter validation tools using parameter_limits.json.
Provides single and batch validation, cross-parameter checks, and limit lookups.
"""

from typing import Dict, Any, List, Optional
from langchain_core.tools import tool
from argus.knowledge.cache import KnowledgeCache
from argus.knowledge.validation import (
    validate_single_parameter,
    validate_cross_parameters,
    ValidationStatus
)


@tool
def validate_parameter(
    material: str,
    parameter: str,
    value: float
) -> Dict[str, Any]:
    """
    Waliduj pojedynczy parametr procesu względem limitów dla materiału.

    Args:
        material: ID materiału (np. 'PA66', 'PC', 'ABS')
        parameter: Nazwa parametru (np. 'zone_1_feed', 'mold_temperature')
        value: Wartość do walidacji

    Returns:
        Status walidacji (ok/warning/error), limity, komunikat

    Example:
        validate_parameter('PA66', 'zone_1_feed', 250)
        → {"status": "warning", "message": "Value approaching minimum limit"}
    """
    result = validate_single_parameter(material, parameter, value)

    return {
        "artifact_type": "parameter_validation",
        "parameter": result.parameter,
        "value": result.value,
        "status": result.status.value,
        "message": result.message,
        "limits": result.limits,
        "material": material,
        "metadata": {
            "category": "validation",
            "severity": result.status.value,
            "source": "parameter_limits.json"
        }
    }


@tool
def validate_parameters_batch(
    material: str,
    parameters: Dict[str, float]
) -> Dict[str, Any]:
    """
    Waliduj wiele parametrów jednocześnie.

    Args:
        material: ID materiału
        parameters: Słownik {nazwa_parametru: wartość}

    Returns:
        Lista wyników walidacji dla wszystkich parametrów

    Example:
        validate_parameters_batch('PA66', {'zone_1_feed': 250, 'zone_2': 280, 'nozzle': 290})
        → Returns validation results for all 3 parameters
    """
    results = []
    errors_count = 0
    warnings_count = 0

    for param_name, param_value in parameters.items():
        result = validate_single_parameter(material, param_name, param_value)

        results.append({
            "parameter": result.parameter,
            "value": result.value,
            "status": result.status.value,
            "message": result.message,
            "limits": result.limits
        })

        if result.status == ValidationStatus.ERROR:
            errors_count += 1
        elif result.status == ValidationStatus.WARNING:
            warnings_count += 1

    # Determine overall status
    if errors_count > 0:
        overall_status = "error"
    elif warnings_count > 0:
        overall_status = "warning"
    else:
        overall_status = "ok"

    return {
        "artifact_type": "batch_validation",
        "material": material,
        "overall_status": overall_status,
        "total_parameters": len(parameters),
        "errors_count": errors_count,
        "warnings_count": warnings_count,
        "results": results,
        "metadata": {
            "category": "validation",
            "severity": overall_status,
            "source": "parameter_limits.json"
        }
    }


@tool
def check_cross_parameter_rules(
    parameters: Dict[str, float],
    material: Optional[str] = None
) -> Dict[str, Any]:
    """
    Sprawdź reguły cross-parameter (relacje między parametrami).

    Args:
        parameters: Słownik parametrów procesu
        material: Opcjonalny ID materiału (dla niektórych reguł)

    Returns:
        Lista naruszeń reguł cross-parameter z priorytetami

    Example:
        check_cross_parameter_rules({'vp_position': 5, 'cushion': 8, 'shot_size': 50})
        → Critical alert: "VP position < cushion - impossible setting!"
    """
    violations = validate_cross_parameters(material or "", parameters)

    critical_count = sum(1 for v in violations if v.get("severity") == "critical")
    warning_count = sum(1 for v in violations if v.get("severity") == "warning")

    # Determine overall status
    if critical_count > 0:
        overall_status = "critical"
    elif warning_count > 0:
        overall_status = "warning"
    else:
        overall_status = "ok"

    return {
        "artifact_type": "cross_parameter_validation",
        "overall_status": overall_status,
        "total_violations": len(violations),
        "critical_count": critical_count,
        "warning_count": warning_count,
        "violations": violations,
        "metadata": {
            "category": "validation",
            "severity": overall_status,
            "source": "parameter_limits.json"
        }
    }


@tool
def get_parameter_limits(
    material: str,
    parameter: str
) -> Dict[str, Any]:
    """
    Pobierz limity dla konkretnego parametru i materiału.

    Args:
        material: ID materiału
        parameter: Nazwa parametru

    Returns:
        Min, optimal, max, tolerance dla parametru

    Example:
        get_parameter_limits('PA66', 'zone_1_feed')
        → {"min": 240, "optimal": 260, "max": 280, "tolerance": 5, "unit": "°C"}
    """
    limits = KnowledgeCache.get_parameter_limits(material, parameter)

    if not limits:
        return {
            "error": f"Brak limitów dla parametru {parameter} i materiału {material}",
            "parameter": parameter,
            "material": material
        }

    return {
        "artifact_type": "parameter_limits",
        "material": material,
        "parameter": parameter,
        "limits": limits,
        "metadata": {
            "category": "reference",
            "source": "parameter_limits.json"
        }
    }


@tool
def get_all_limits_for_material(
    material: str
) -> Dict[str, Any]:
    """
    Pobierz wszystkie limity parametrów dla danego materiału.

    Args:
        material: ID materiału (np. 'PA66', 'PC')

    Returns:
        Kompletny zestaw limitów dla wszystkich parametrów materiału

    Example:
        get_all_limits_for_material('PA66')
        → Returns all temperature zones, pressures, speeds, etc. for PA66
    """
    from argus.knowledge import load_parameter_limits

    config = load_parameter_limits()
    parameters = config.get("parameters", {})

    material_limits = {}
    parameter_count = 0

    # Iterate through all parameter categories
    for category, category_data in parameters.items():
        if isinstance(category_data, dict):
            # Check if it has 'by_material' structure
            if "by_material" in category_data:
                material_data = category_data["by_material"].get(material)
                if material_data:
                    material_limits[category] = {
                        "name": category_data.get("name", category),
                        "unit": category_data.get("unit", ""),
                        "parameters": material_data
                    }
                    parameter_count += len(material_data)
            # Or direct parameter structure
            else:
                for param_name, param_data in category_data.items():
                    if isinstance(param_data, dict) and "by_material" in param_data:
                        material_data = param_data["by_material"].get(material)
                        if material_data:
                            if category not in material_limits:
                                material_limits[category] = {}
                            material_limits[category][param_name] = {
                                "name": param_data.get("name", param_name),
                                "unit": param_data.get("unit", ""),
                                "limits": material_data
                            }
                            parameter_count += 1

    if not material_limits:
        return {
            "error": f"Brak limitów dla materiału: {material}",
            "material": material
        }

    return {
        "artifact_type": "material_limits",
        "material": material,
        "categories": material_limits,
        "total_parameters": parameter_count,
        "metadata": {
            "category": "reference",
            "source": "parameter_limits.json"
        }
    }


@tool
def compare_to_optimal(
    material: str,
    parameters: Dict[str, float]
) -> Dict[str, Any]:
    """
    Porównaj aktualne parametry z optymalnymi wartościami.

    Args:
        material: ID materiału
        parameters: Słownik parametrów do porównania

    Returns:
        Odchylenia od optymalnych wartości z sugestiami korekt

    Example:
        compare_to_optimal('PA66', {'zone_1_feed': 250, 'zone_2': 270})
        → Shows deviations: zone_1_feed: 250 vs optimal 260 (-10°C)
    """
    comparisons = []
    total_deviation = 0.0

    for param_name, param_value in parameters.items():
        limits = KnowledgeCache.get_parameter_limits(material, param_name)

        if not limits:
            comparisons.append({
                "parameter": param_name,
                "status": "unknown",
                "message": f"Brak danych dla parametru {param_name}"
            })
            continue

        optimal = limits.get("optimal")
        min_val = limits.get("min")
        max_val = limits.get("max")
        tolerance = limits.get("tolerance", 0)

        if optimal is None:
            comparisons.append({
                "parameter": param_name,
                "current_value": param_value,
                "status": "no_optimal",
                "message": "Brak zdefiniowanej wartości optymalnej"
            })
            continue

        deviation = param_value - optimal
        deviation_percent = (deviation / optimal * 100) if optimal != 0 else 0

        # Determine status
        if min_val <= param_value <= max_val:
            if abs(deviation) <= tolerance:
                status = "optimal"
                suggestion = "Wartość w zakresie optymalnym"
            else:
                status = "acceptable"
                if deviation > 0:
                    suggestion = f"Rozważ zmniejszenie o {abs(deviation):.1f}"
                else:
                    suggestion = f"Rozważ zwiększenie o {abs(deviation):.1f}"
        else:
            status = "out_of_range"
            if param_value < min_val:
                suggestion = f"KRYTYCZNE: Zwiększ o {min_val - param_value:.1f} (poniżej minimum)"
            else:
                suggestion = f"KRYTYCZNE: Zmniejsz o {param_value - max_val:.1f} (powyżej maksimum)"

        comparisons.append({
            "parameter": param_name,
            "current_value": param_value,
            "optimal_value": optimal,
            "deviation_absolute": deviation,
            "deviation_percent": deviation_percent,
            "status": status,
            "suggestion": suggestion,
            "limits": limits
        })

        total_deviation += abs(deviation_percent)

    # Calculate overall optimization score (0-100, higher is better)
    avg_deviation = total_deviation / len(comparisons) if comparisons else 0
    optimization_score = max(0, 100 - avg_deviation)

    return {
        "artifact_type": "optimization_comparison",
        "material": material,
        "total_parameters": len(comparisons),
        "optimization_score": round(optimization_score, 1),
        "comparisons": comparisons,
        "metadata": {
            "category": "optimization",
            "source": "parameter_limits.json"
        }
    }


# Export tools list
VALIDATION_TOOLS = [
    validate_parameter,
    validate_parameters_batch,
    check_cross_parameter_rules,
    get_parameter_limits,
    get_all_limits_for_material,
    compare_to_optimal
]
