"""
Advanced Process Tools.

Tools for detecting and working with advanced molding processes:
- 2K (two-component molding)
- GIT (gas-assisted injection)
- INSERT (overmolding/insert molding)
- IMD (in-mold decoration)
- MuCell (microcellular molding)
"""

from typing import Dict, Any, List, Optional
from langchain_core.tools import tool
from argus.knowledge.cache import KnowledgeCache


@tool
def detect_advanced_process(
    materials: List[str],
    part_description: str = ""
) -> Dict[str, Any]:
    """
    Wykryj możliwe zaawansowane procesy wtrysku na podstawie materiałów i opisu.

    Args:
        materials: Lista materiałów (1-2 materiały)
        part_description: Opis części (opcjonalny)

    Returns:
        Lista możliwych zaawansowanych procesów z kompatybilnością

    Example:
        detect_advanced_process(['PC', 'TPU'], 'hard-soft combination')
        → Suggests 2K molding with compatibility info
    """
    suggestions = []

    # Check for 2K (two materials)
    if len(materials) == 2:
        mat1, mat2 = materials[0].upper(), materials[1].upper()

        # Check 2K compatibility
        compatibility = KnowledgeCache.check_material_compatibility("2K", mat1, mat2)

        if compatibility:
            process_config = KnowledgeCache.get_process_config("2K")

            suggestions.append({
                "process_id": "2K",
                "process_name": "Wtrysk dwukomponentowy (2K)",
                "compatibility": compatibility,
                "confidence": "high" if compatibility in ["excellent", "good"] else "medium",
                "materials": [mat1, mat2],
                "description": process_config.get("description") if process_config else "Proces łączenia dwóch tworzyw w jednej operacji",
                "typical_applications": process_config.get("typical_applications", []) if process_config else []
            })

    # Check for INSERT (keywords in description)
    insert_keywords = ["insert", "wkładka", "metal", "threaded", "gwint"]
    if any(keyword in part_description.lower() for keyword in insert_keywords):
        process_config = KnowledgeCache.get_process_config("INSERT")

        suggestions.append({
            "process_id": "INSERT",
            "process_name": "Insert molding / Overmolding",
            "confidence": "high",
            "description": "Wtrysk z wkładką metalową lub innego materiału",
            "requirements": process_config.get("requirements", []) if process_config else []
        })

    # Check for GIT (gas-assisted - keywords)
    git_keywords = ["thick wall", "gruba ścianka", "hollow", "pustka", "gas"]
    if any(keyword in part_description.lower() for keyword in git_keywords):
        process_config = KnowledgeCache.get_process_config("GIT")

        suggestions.append({
            "process_id": "GIT",
            "process_name": "Gas-assisted injection (GIT)",
            "confidence": "medium",
            "description": "Wtrysk wspomagany gazem - redukuje zużycie materiału i poprawia chłodzenie",
            "advantages": process_config.get("advantages", []) if process_config else []
        })

    # Check for IMD (decoration keywords)
    imd_keywords = ["decoration", "print", "label", "graphics", "etykieta"]
    if any(keyword in part_description.lower() for keyword in imd_keywords):
        process_config = KnowledgeCache.get_process_config("IMD")

        suggestions.append({
            "process_id": "IMD",
            "process_name": "In-Mold Decoration (IMD)",
            "confidence": "medium",
            "description": "Dekoracja wewnątrz formy podczas wtrysku",
            "benefits": process_config.get("benefits", []) if process_config else []
        })

    if not suggestions:
        return {
            "artifact_type": "process_detection",
            "detected_processes": [],
            "message": "Brak wskazań dla zaawansowanych procesów - standardowy wtrysk wystarczy",
            "materials": materials,
            "metadata": {
                "category": "process_planning",
                "confidence": "low"
            }
        }

    return {
        "artifact_type": "process_detection",
        "detected_processes": suggestions,
        "count": len(suggestions),
        "materials": materials,
        "metadata": {
            "category": "process_planning",
            "source": "advanced_processes.json"
        }
    }


@tool
def get_process_requirements(
    process_id: str
) -> Dict[str, Any]:
    """
    Pobierz wymagania dla zaawansowanego procesu.

    Args:
        process_id: ID procesu ('2K', 'GIT', 'INSERT', 'IMD', 'MuCell')

    Returns:
        Wymagania techniczne, dodatkowe parametry, kompatybilność

    Example:
        get_process_requirements('2K')
        → Machine requirements, additional parameters, material compatibility
    """
    process = KnowledgeCache.get_process_config(process_id)

    if not process:
        return {
            "error": f"Nie znaleziono procesu: {process_id}",
            "available_processes": ["2K", "GIT", "INSERT", "IMD", "MuCell"]
        }

    return {
        "artifact_type": "process_requirements",
        "process_id": process_id,
        "process_name": process.get("name", process_id),
        "description": process.get("description", ""),
        "machine_requirements": process.get("machine_requirements", {}),
        "additional_parameters": process.get("additional_parameters", {}),
        "material_compatibility": process.get("material_compatibility", {}),
        "typical_defects": process.get("typical_defects", []),
        "advantages": process.get("advantages", []),
        "disadvantages": process.get("disadvantages", []),
        "metadata": {
            "category": "process_planning",
            "complexity": "high",
            "source": "advanced_processes.json"
        }
    }


@tool
def check_machine_compatibility(
    process_id: str,
    machine_specs: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Sprawdź czy maszyna wspiera zaawansowany proces.

    Args:
        process_id: ID procesu
        machine_specs: Specyfikacja maszyny (clamping_force, shot_size, etc.)

    Returns:
        Kompatybilność i brakujące wymagania

    Example:
        check_machine_compatibility('2K', {'has_rotary_table': True, 'injection_units': 2})
        → Compatibility status and missing requirements
    """
    process = KnowledgeCache.get_process_config(process_id)

    if not process:
        return {
            "error": f"Nie znaleziono procesu: {process_id}"
        }

    requirements = process.get("machine_requirements", {})
    compatibility_issues = []
    satisfied_requirements = []

    # Check each requirement
    for req_key, req_value in requirements.items():
        machine_value = machine_specs.get(req_key)

        if machine_value is None:
            compatibility_issues.append({
                "requirement": req_key,
                "expected": req_value,
                "actual": None,
                "status": "unknown",
                "severity": "warning"
            })
        elif isinstance(req_value, bool):
            if machine_value != req_value:
                compatibility_issues.append({
                    "requirement": req_key,
                    "expected": req_value,
                    "actual": machine_value,
                    "status": "incompatible",
                    "severity": "critical"
                })
            else:
                satisfied_requirements.append(req_key)
        else:
            # Numeric comparison
            if isinstance(req_value, dict) and "min" in req_value:
                if machine_value >= req_value["min"]:
                    satisfied_requirements.append(req_key)
                else:
                    compatibility_issues.append({
                        "requirement": req_key,
                        "expected": f">= {req_value['min']}",
                        "actual": machine_value,
                        "status": "insufficient",
                        "severity": "high"
                    })

    is_compatible = len([i for i in compatibility_issues if i["severity"] == "critical"]) == 0

    return {
        "artifact_type": "machine_compatibility",
        "process_id": process_id,
        "is_compatible": is_compatible,
        "satisfied_requirements": satisfied_requirements,
        "compatibility_issues": compatibility_issues,
        "recommendation": "Maszyna wspiera proces" if is_compatible else "Maszyna nie wspiera procesu - wymagane modyfikacje lub inna maszyna",
        "metadata": {
            "category": "process_planning",
            "severity": "critical" if not is_compatible else "info"
        }
    }


# Export tools list
PROCESS_TOOLS = [
    detect_advanced_process,
    get_process_requirements,
    check_machine_compatibility
]
