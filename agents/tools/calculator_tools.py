"""
Calculator Tools using Knowledge Base.

Advanced calculator tools that use formulas and coefficients from calculators_config.json.
"""

from typing import Dict, Any, Optional
from langchain_core.tools import tool
from argus.knowledge.cache import KnowledgeCache


@tool
def get_calculator_formula(
    calculator_name: str,
    variant: str = "basic"
) -> Dict[str, Any]:
    """
    Pobierz formułę kalkulatora z knowledge base.

    Args:
        calculator_name: Nazwa kalkulatora (np. 'clamping_force', 'cooling_time')
        variant: Wariant formuły (default: 'basic')

    Returns:
        Słownik z formułą, jednostkami i szczegółami

    Example:
        get_calculator_formula('clamping_force', 'basic')
        → {"formula": "F = A × P × SF", "formula_display": "F [kN] = A [cm²] × P [bar] × SF / 100", ...}
    """
    formula = KnowledgeCache.get_calculator_formula(calculator_name, variant)

    if not formula:
        return {
            "error": f"Nie znaleziono formuły: {calculator_name}/{variant}",
            "available_calculators": ["clamping_force", "cooling_time", "shot_size", "residence_time", "flow_length"]
        }

    return {
        "artifact_type": "formula",
        "calculator": calculator_name,
        "variant": variant,
        "formula": formula.get("formula"),
        "formula_display": formula.get("formula_display"),
        "inputs": formula.get("inputs", {}),
        "outputs": formula.get("outputs", {}),
        "description": formula.get("description", ""),
        "metadata": {
            "category": "calculation",
            "complexity": "moderate",
            "accuracy": "high",
            "source": "calculators_config.json"
        }
    }


@tool
def get_material_calculator_coefficients(
    material: str,
    calculator_name: str
) -> Dict[str, Any]:
    """
    Pobierz współczynniki materiałowe dla kalkulatora.

    Args:
        material: ID materiału (np. 'PA66', 'PC', 'ABS')
        calculator_name: Nazwa kalkulatora

    Returns:
        Słownik ze współczynnikami specyficznymi dla materiału

    Example:
        get_material_calculator_coefficients('PA66', 'clamping_force')
        → {"cavity_pressure": {"min": 400, "typical": 500, "max": 600}, ...}
    """
    # Try to get coefficients
    coeffs = KnowledgeCache.get_material_coefficients(material, calculator_name)

    if not coeffs:
        return {
            "error": f"Brak współczynników dla {material} w kalkulatorze {calculator_name}",
            "material": material,
            "calculator": calculator_name,
            "suggestion": "Spróbuj z bazowym materiałem (np. PA66 zamiast PA66_GF30)"
        }

    return {
        "artifact_type": "material_coefficients",
        "material": material,
        "calculator": calculator_name,
        "coefficients": coeffs,
        "metadata": {
            "category": "material_data",
            "source": "calculators_config.json",
            "accuracy": "high"
        }
    }


@tool
def list_available_calculators() -> Dict[str, Any]:
    """
    Wylistuj wszystkie dostępne kalkulatory w knowledge base.

    Returns:
        Lista kalkulatorów z opisami
    """
    from argus.knowledge import load_calculators_config

    config = load_calculators_config()
    calculators = config.get("calculators", {})

    calculator_list = []
    for calc_id, calc_data in calculators.items():
        calculator_list.append({
            "id": calc_id,
            "name": calc_data.get("name", calc_id),
            "description": calc_data.get("description", ""),
            "formulas": list(calc_data.get("formulas", {}).keys()),
            "has_material_coefficients": bool(calc_data.get("material_coefficients"))
        })

    return {
        "artifact_type": "calculator_list",
        "calculators": calculator_list,
        "total_count": len(calculator_list),
        "metadata": {
            "category": "reference",
            "source": "calculators_config.json"
        }
    }


# Export tools list
CALCULATOR_KB_TOOLS = [
    get_calculator_formula,
    get_material_calculator_coefficients,
    list_available_calculators
]
