"""
Optimization Tools using Rule-Based Engine.

Tools for automatic defect optimization based on optimization_rules.json.
Provides intelligent parameter suggestions based on defect conditions.
"""

from typing import Dict, Any, List, Optional
from langchain_core.tools import tool
from argus.knowledge.cache import KnowledgeCache


@tool
def auto_optimize_defect(
    defect_type: str,
    condition: str = "",
    current_params: Optional[Dict[str, float]] = None
) -> Dict[str, Any]:
    """
    Automatyczna optymalizacja wady - dopasowanie reguł i sugestie zmian.

    Args:
        defect_type: Typ wady (np. 'short_shot', 'flash', 'sink_marks')
        condition: Opcjonalny opis warunku (np. 'przy żebrach', 'na końcu drogi przepływu')
        current_params: Aktualne parametry procesu (opcjonalne)

    Returns:
        Sugestie optymalizacji z priorytetami, akcjami i sprawdzeniami

    Example:
        auto_optimize_defect('short_shot', 'na końcu drogi przepływu')
        → Suggests increasing injection pressure by 10%, injection speed by 15%
    """
    rules = KnowledgeCache.get_optimization_rules(defect_type)

    if not rules:
        return {
            "error": f"Nie znaleziono reguł dla wady: {defect_type}",
            "available_defects": _get_available_defects()
        }

    defect_info = rules.get("info", {})
    rule_list = rules.get("rules", [])

    # Find best matching rule
    best_rule = None
    best_score = 0

    for rule in rule_list:
        score = 0
        rule_condition = rule.get("condition", "").lower()

        # Exact match
        if condition and condition.lower() in rule_condition:
            score = rule.get("confidence", 0.5) + 0.3  # Bonus for match
        else:
            score = rule.get("confidence", 0.5)

        if score > best_score:
            best_score = score
            best_rule = rule

    if not best_rule:
        best_rule = rule_list[0] if rule_list else {}

    # Build optimization suggestions
    suggestions = []
    for action in best_rule.get("actions", []):
        param = action.get("parameter")
        action_type = action.get("action")
        amount = action.get("amount", {})

        suggestion = {
            "parameter": param,
            "action": action_type,
            "amount_value": amount.get("value"),
            "amount_unit": amount.get("unit"),
            "description": action.get("description"),
            "max_iterations": action.get("max_iterations", 1)
        }

        # Calculate new value if current_params provided
        if current_params and param in current_params:
            current_value = current_params[param]
            amount_value = amount.get("value", 0)
            amount_unit = amount.get("unit", "")

            if action_type == "increase":
                if amount_unit == "%":
                    new_value = current_value * (1 + amount_value / 100)
                else:
                    new_value = current_value + amount_value
            elif action_type == "decrease":
                if amount_unit == "%":
                    new_value = current_value * (1 - amount_value / 100)
                else:
                    new_value = current_value - amount_value
            else:
                new_value = current_value

            suggestion["current_value"] = current_value
            suggestion["new_value"] = new_value
            suggestion["delta"] = new_value - current_value

        suggestions.append(suggestion)

    return {
        "artifact_type": "optimization_suggestion",
        "defect": {
            "type": defect_type,
            "name": defect_info.get("name", defect_type),
            "name_en": defect_info.get("name_en", ""),
            "description": defect_info.get("description", "")
        },
        "matched_rule": {
            "id": best_rule.get("id"),
            "condition": best_rule.get("condition"),
            "priority": best_rule.get("priority"),
            "confidence": best_rule.get("confidence")
        },
        "suggestions": suggestions,
        "if_not_resolved": best_rule.get("if_not_resolved", []),
        "root_cause_check": best_rule.get("root_cause_check", []),
        "metadata": {
            "category": "optimization",
            "priority": best_rule.get("priority", "3_medium"),
            "confidence": best_rule.get("confidence", 0.5),
            "source": "optimization_rules.json"
        }
    }


@tool
def get_optimization_rules(
    defect_type: str
) -> Dict[str, Any]:
    """
    Pobierz wszystkie reguły optymalizacji dla danej wady.

    Args:
        defect_type: Typ wady (np. 'short_shot', 'flash', 'sink_marks')

    Returns:
        Lista wszystkich reguł z warunkami, akcjami i priorytetami

    Example:
        get_optimization_rules('short_shot')
        → Returns all rules for short shot defect (SS001, SS002, SS003)
    """
    rules = KnowledgeCache.get_optimization_rules(defect_type)

    if not rules:
        return {
            "error": f"Nie znaleziono reguł dla wady: {defect_type}",
            "available_defects": _get_available_defects()
        }

    defect_info = rules.get("info", {})
    rule_list = rules.get("rules", [])

    formatted_rules = []
    for rule in rule_list:
        formatted_rules.append({
            "id": rule.get("id"),
            "condition": rule.get("condition"),
            "priority": rule.get("priority"),
            "confidence": rule.get("confidence"),
            "actions_count": len(rule.get("actions", [])),
            "actions": rule.get("actions", []),
            "if_not_resolved": rule.get("if_not_resolved", []),
            "root_cause_check": rule.get("root_cause_check", [])
        })

    return {
        "artifact_type": "optimization_rules",
        "defect": {
            "type": defect_type,
            "name": defect_info.get("name", defect_type),
            "name_en": defect_info.get("name_en", ""),
            "description": defect_info.get("description", ""),
            "detection": defect_info.get("detection", {})
        },
        "rules": formatted_rules,
        "total_rules": len(formatted_rules),
        "metadata": {
            "category": "reference",
            "source": "optimization_rules.json"
        }
    }


@tool
def list_available_defects() -> Dict[str, Any]:
    """
    Wylistuj wszystkie dostępne wady z opisami.

    Returns:
        Lista wad z nazwami, opisami i liczbą reguł
    """
    from argus.knowledge import load_optimization_rules

    config = load_optimization_rules()
    defects_data = config.get("defect_based_rules", {})

    defects = []
    for defect_id, defect_data in defects_data.items():
        defects.append({
            "id": defect_id,
            "name": defect_data.get("name", defect_id),
            "name_en": defect_data.get("name_en", ""),
            "description": defect_data.get("description", ""),
            "detection": defect_data.get("detection", {}),
            "rules_count": len(defect_data.get("rules", []))
        })

    return {
        "artifact_type": "defect_list",
        "defects": defects,
        "total_count": len(defects),
        "metadata": {
            "category": "reference",
            "source": "optimization_rules.json"
        }
    }


@tool
def preview_optimization_impact(
    defect_type: str,
    rule_id: str,
    current_params: Dict[str, float]
) -> Dict[str, Any]:
    """
    Podgląd wpływu optymalizacji - oblicz nowe wartości parametrów.

    Args:
        defect_type: Typ wady
        rule_id: ID reguły do zastosowania (np. 'SS001')
        current_params: Aktualne parametry procesu

    Returns:
        Szczegółowy podgląd zmian parametrów

    Example:
        preview_optimization_impact('short_shot', 'SS001', {'injection_pressure': 80, 'injection_speed': 50})
        → Shows new values: injection_pressure: 80 → 88 (+10%), injection_speed: 50 → 57.5 (+15%)
    """
    rules = KnowledgeCache.get_optimization_rules(defect_type)

    if not rules:
        return {
            "error": f"Nie znaleziono reguł dla wady: {defect_type}"
        }

    # Find specific rule
    target_rule = None
    for rule in rules.get("rules", []):
        if rule.get("id") == rule_id:
            target_rule = rule
            break

    if not target_rule:
        return {
            "error": f"Nie znaleziono reguły: {rule_id}",
            "available_rules": [r.get("id") for r in rules.get("rules", [])]
        }

    # Calculate impact for each action
    parameter_changes = []
    for action in target_rule.get("actions", []):
        param = action.get("parameter")
        action_type = action.get("action")
        amount = action.get("amount", {})
        amount_value = amount.get("value", 0)
        amount_unit = amount.get("unit", "")

        if param not in current_params:
            parameter_changes.append({
                "parameter": param,
                "status": "missing",
                "message": f"Parameter {param} not provided in current_params"
            })
            continue

        current_value = current_params[param]

        # Calculate new value
        if action_type == "increase":
            if amount_unit == "%":
                new_value = current_value * (1 + amount_value / 100)
                delta_percent = amount_value
            else:
                new_value = current_value + amount_value
                delta_percent = (amount_value / current_value * 100) if current_value > 0 else 0
        elif action_type == "decrease":
            if amount_unit == "%":
                new_value = current_value * (1 - amount_value / 100)
                delta_percent = -amount_value
            else:
                new_value = current_value - amount_value
                delta_percent = (-amount_value / current_value * 100) if current_value > 0 else 0
        else:
            new_value = current_value
            delta_percent = 0

        delta_absolute = new_value - current_value

        parameter_changes.append({
            "parameter": param,
            "current_value": current_value,
            "new_value": new_value,
            "delta_absolute": delta_absolute,
            "delta_percent": delta_percent,
            "action": action_type,
            "description": action.get("description"),
            "max_iterations": action.get("max_iterations", 1),
            "status": "calculated"
        })

    return {
        "artifact_type": "optimization_preview",
        "defect_type": defect_type,
        "rule_id": rule_id,
        "rule_condition": target_rule.get("condition"),
        "priority": target_rule.get("priority"),
        "confidence": target_rule.get("confidence"),
        "parameter_changes": parameter_changes,
        "if_not_resolved": target_rule.get("if_not_resolved", []),
        "root_cause_check": target_rule.get("root_cause_check", []),
        "metadata": {
            "category": "optimization",
            "source": "optimization_rules.json"
        }
    }


def _get_available_defects() -> List[str]:
    """Helper function to get list of available defect types."""
    from argus.knowledge import load_optimization_rules

    config = load_optimization_rules()
    return list(config.get("defect_based_rules", {}).keys())


# Export tools list

@tool
def explain_optimization_rule(
    rule_id: str,
    defect_type: str,
    user_question: Optional[str] = None
) -> Dict[str, Any]:
    """
    Wyjaśnij dlaczego reguła optymalizacji działa - uzasadnienie teoretyczne.

    Używa RAG do pobrania szczegółowego wyjaśnienia z bazy wiedzy.
    Przydatne podczas rozmowy, gdy użytkownik pyta "dlaczego?" lub "jak to działa?".

    Args:
        rule_id: ID reguły do wyjaśnienia (np. 'SS001', 'FL001')
        defect_type: Typ wady
        user_question: Opcjonalne pytanie użytkownika dla kontekstu

    Returns:
        Teoretyczne wyjaśnienie reguły z RAG

    Example:
        explain_optimization_rule('SS001', 'short_shot', 'Dlaczego mam zwiększyć ciśnienie?')
        → Returns theoretical explanation of why injection pressure increase helps with short shots
    """
    from argus.rag.hybrid_retriever import HybridRetriever
    from argus.rag.embeddings import EmbeddingService
    from argus.db.session import get_session

    rules = KnowledgeCache.get_optimization_rules(defect_type)

    if not rules:
        return {
            "error": f"Nie znaleziono reguł dla wady: {defect_type}"
        }

    # Find specific rule
    target_rule = None
    for rule in rules.get("rules", []):
        if rule.get("id") == rule_id:
            target_rule = rule
            break

    if not target_rule:
        return {
            "error": f"Nie znaleziono reguły: {rule_id}",
            "available_rules": [r.get("id") for r in rules.get("rules", [])]
        }

    # Build RAG query for theoretical explanation
    defect_info = rules.get("info", {})
    defect_name = defect_info.get("name", defect_type)
    rule_condition = target_rule.get("condition", "")
    
    # Collect parameters being adjusted
    parameters_adjusted = []
    for action in target_rule.get("actions", []):
        param = action.get("parameter")
        action_type = action.get("action")
        parameters_adjusted.append(f"{param} ({action_type})")
    
    # Build comprehensive query for RAG
    if user_question:
        rag_query = (
            f"{user_question} "
            f"Kontekst: wada {defect_name}, warunek: {rule_condition}, "
            f"parametry: {', '.join(parameters_adjusted)}"
        )
    else:
        rag_query = (
            f"Wyjaśnij teoretyczne podstawy optymalizacji parametrów dla wady {defect_name}. "
            f"Warunek: {rule_condition}. "
            f"Parametry do zmiany: {', '.join(parameters_adjusted)}. "
            f"Dlaczego ta zmiana parametrów rozwiązuje problem?"
        )

    # Query RAG system (mock for now - TODO: integrate with real RAG)
    # In production, this would use HybridRetriever to fetch relevant docs
    try:
        # TODO: Uncomment when RAG is integrated
        # embedding_service = EmbeddingService()
        # session = get_session()
        # retriever = HybridRetriever(session, embedding_service)
        # rag_results = retriever.search(rag_query, top_k=3)
        
        # For now, return structured explanation from rule data
        rag_explanation = {
            "theory": f"Zmiana parametrów {', '.join(parameters_adjusted)} wpływa na {defect_name}.",
            "mechanism": "Teoretyczne podstawy tej optymalizacji bazują na fizyce procesu wtrysku.",
            "why_it_works": target_rule.get("root_cause_check", []),
            "sources": ["optimization_rules.json"]
        }
    except Exception as e:
        rag_explanation = {
            "error": f"RAG query failed: {str(e)}",
            "fallback": "Wyjaśnienie dostępne w dokumentacji."
        }

    return {
        "artifact_type": "optimization_explanation",
        "rule": {
            "id": rule_id,
            "condition": rule_condition,
            "priority": target_rule.get("priority"),
            "confidence": target_rule.get("confidence")
        },
        "defect": {
            "type": defect_type,
            "name": defect_name,
            "description": defect_info.get("description", "")
        },
        "actions": target_rule.get("actions", []),
        "explanation": rag_explanation,
        "root_cause_check": target_rule.get("root_cause_check", []),
        "if_not_resolved": target_rule.get("if_not_resolved", []),
        "user_question": user_question,
        "metadata": {
            "category": "explanation",
            "source": "optimization_rules.json + RAG",
            "query_type": "why_explanation"
        }
    }


OPTIMIZATION_TOOLS = [
    auto_optimize_defect,
    get_optimization_rules,
    list_available_defects,
    preview_optimization_impact,
    explain_optimization_rule
]
