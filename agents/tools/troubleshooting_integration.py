"""
Troubleshooting Integration Layer.

Connects Decision Trees (21 defects, FC01-FC22) with Optimization Rules (14 defects).
Provides unified API for intelligent troubleshooting workflow.
"""

from typing import Dict, Any, Optional, List
from dataclasses import dataclass
from enum import Enum

from argus.knowledge.cache import KnowledgeCache


# =============================================================================
# MAPOWANIE DECISION TREES → OPTIMIZATION RULES
# =============================================================================

# Mapowanie Defect ID (D001-D021) → optimization_rules.json keys
OPTIMIZATION_MAPPING: Dict[str, str] = {
    "D001": "sink_marks",        # FC01 - Zapadnięcia
    "D002": "burn_marks",         # FC02 - Przypalenia
    "D003": "silver_streaks",     # FC03 - Smugi srebrne
    "D008": "weld_lines",         # FC09 - Linie łączenia
    "D009": "jetting",            # FC10 - Strumień swobodny
    "D011": "flow_marks",         # FC12 - Efekt płyty gramofonowej
    "D013": "short_shot",         # FC14 - Niedolew
    "D014": "flash",              # FC15 - Wypływki
    "D016": "warpage",            # FC17 - Deformacje
    "D019": "voids",              # FC20 - Pęcherze powietrza
}

# Reverse mapping (optimization_rules → defect_id)
OPTIMIZATION_TO_DEFECT: Dict[str, str] = {v: k for k, v in OPTIMIZATION_MAPPING.items()}

# Flowchart ID mapping
DEFECT_TO_FLOWCHART: Dict[str, str] = {
    "D001": "FC01", "D002": "FC02", "D003": "FC03", "D004": "FC04",
    "D005": "FC05", "D006": "FC06", "D007": "FC07", "D008": "FC09",
    "D009": "FC10", "D010": "FC11", "D011": "FC12", "D012": "FC13",
    "D013": "FC14", "D014": "FC15", "D015": "FC16", "D016": "FC17",
    "D017": "FC18", "D018": "FC19", "D019": "FC20", "D020": "FC21",
    "D021": "FC22",
}


# =============================================================================
# STRATEGY ENUM
# =============================================================================

class TroubleshootingStrategy(str, Enum):
    """Strategy for troubleshooting workflow."""
    OPTIMIZATION_RULES = "optimization_rules"  # Use rule-based optimization (fast)
    FLOWCHART = "flowchart"                    # Use decision tree navigation (systematic)
    COMBINED = "combined"                      # Both approaches
    RAG_ONLY = "rag_only"                      # Fallback to RAG search


@dataclass
class TroubleshootingPlan:
    """Plan for troubleshooting a defect."""
    defect_id: str
    defect_name_pl: str
    defect_name_en: str
    confidence: float
    strategy: TroubleshootingStrategy
    has_optimization_rules: bool
    has_flowchart: bool
    flowchart_id: Optional[str]
    optimization_key: Optional[str]
    recommendation: str


# =============================================================================
# INTEGRATION FUNCTIONS
# =============================================================================

def has_optimization_rules(defect_id: str) -> bool:
    """
    Check if optimization rules exist for defect.

    Args:
        defect_id: Defect ID (D001-D021)

    Returns:
        True if optimization rules available
    """
    return defect_id in OPTIMIZATION_MAPPING


def get_optimization_key(defect_id: str) -> Optional[str]:
    """
    Get optimization_rules.json key for defect_id.

    Args:
        defect_id: Defect ID (D001-D021)

    Returns:
        Key for optimization_rules.json or None
    """
    return OPTIMIZATION_MAPPING.get(defect_id)


def get_defect_from_optimization_key(opt_key: str) -> Optional[str]:
    """
    Reverse lookup: optimization key → defect_id.

    Args:
        opt_key: Key from optimization_rules.json (e.g., 'short_shot')

    Returns:
        Defect ID (D001-D021) or None
    """
    return OPTIMIZATION_TO_DEFECT.get(opt_key)


def get_flowchart_id(defect_id: str) -> Optional[str]:
    """
    Get flowchart ID for defect.

    Args:
        defect_id: Defect ID (D001-D021)

    Returns:
        Flowchart ID (FC01-FC22) or None
    """
    return DEFECT_TO_FLOWCHART.get(defect_id)


def determine_troubleshooting_strategy(
    defect_id: str,
    confidence: float,
    user_prefers_flowchart: bool = False,
    has_process_params: bool = False
) -> TroubleshootingStrategy:
    """
    Determine optimal troubleshooting strategy.

    Args:
        defect_id: Diagnosed defect ID
        confidence: Diagnosis confidence (0-1)
        user_prefers_flowchart: User explicitly asked for flowchart
        has_process_params: Current process parameters available

    Returns:
        Recommended strategy
    """
    has_opt_rules = has_optimization_rules(defect_id)

    # User explicitly wants flowchart
    if user_prefers_flowchart:
        return TroubleshootingStrategy.FLOWCHART

    # Low confidence - better to use systematic flowchart
    if confidence < 0.7:
        return TroubleshootingStrategy.FLOWCHART

    # Has optimization rules + high confidence
    if has_opt_rules and confidence >= 0.7:
        # If we have current params, optimization is very valuable
        if has_process_params:
            return TroubleshootingStrategy.COMBINED  # Show both
        return TroubleshootingStrategy.OPTIMIZATION_RULES

    # No optimization rules available
    return TroubleshootingStrategy.FLOWCHART


def create_troubleshooting_plan(
    defect_id: str,
    defect_name_pl: str,
    defect_name_en: str,
    confidence: float,
    user_prefers_flowchart: bool = False,
    has_process_params: bool = False
) -> TroubleshootingPlan:
    """
    Create comprehensive troubleshooting plan.

    Args:
        defect_id: Diagnosed defect ID
        defect_name_pl: Polish name
        defect_name_en: English name
        confidence: Diagnosis confidence
        user_prefers_flowchart: User preference
        has_process_params: Parameter availability

    Returns:
        Complete troubleshooting plan
    """
    has_opt_rules = has_optimization_rules(defect_id)
    flowchart_id = get_flowchart_id(defect_id)
    opt_key = get_optimization_key(defect_id)

    strategy = determine_troubleshooting_strategy(
        defect_id, confidence, user_prefers_flowchart, has_process_params
    )

    # Generate recommendation text
    if strategy == TroubleshootingStrategy.OPTIMIZATION_RULES:
        recommendation = (
            f"Użyj automatycznych sugestii optymalizacji. "
            f"Dostępne {len(get_optimization_rule_count(opt_key))} reguły dla tej wady."
        )
    elif strategy == TroubleshootingStrategy.FLOWCHART:
        recommendation = (
            f"Przejdź przez flowchart {flowchart_id} krok po kroku. "
            f"Systematyczne podejście dla pewnej diagnozy."
        )
    elif strategy == TroubleshootingStrategy.COMBINED:
        recommendation = (
            f"Zalecam automatyczne sugestie optymalizacji (szybsze). "
            f"Możesz też przejść przez flowchart {flowchart_id} jeśli potrzebujesz szczegółów."
        )
    else:
        recommendation = "Użyj wyszukiwania RAG w bazie wiedzy."

    return TroubleshootingPlan(
        defect_id=defect_id,
        defect_name_pl=defect_name_pl,
        defect_name_en=defect_name_en,
        confidence=confidence,
        strategy=strategy,
        has_optimization_rules=has_opt_rules,
        has_flowchart=bool(flowchart_id),
        flowchart_id=flowchart_id,
        optimization_key=opt_key,
        recommendation=recommendation
    )


def get_optimization_rule_count(opt_key: Optional[str]) -> int:
    """
    Get number of optimization rules for defect.

    Args:
        opt_key: Optimization key

    Returns:
        Number of rules
    """
    if not opt_key:
        return 0

    rules = KnowledgeCache.get_optimization_rules(opt_key)
    if not rules:
        return 0

    return len(rules.get("rules", []))


def format_troubleshooting_response(
    plan: TroubleshootingPlan,
    optimization_result: Optional[Dict[str, Any]] = None,
    material_notes: Optional[List[Dict[str, str]]] = None,
    critical_warning: Optional[str] = None
) -> str:
    """
    Format unified troubleshooting response for chat.

    Args:
        plan: Troubleshooting plan
        optimization_result: Result from auto_optimize_defect (if applicable)
        material_notes: Material-specific notes
        critical_warning: Critical warning (if any)

    Returns:
        Formatted response string
    """
    response_parts = []

    # Critical warning first
    if critical_warning:
        response_parts.append(f"⚠️ {critical_warning}\n")

    # Diagnosis header
    response_parts.append(
        f"🎯 **Zdiagnozowano**: {plan.defect_name_pl} ({plan.defect_name_en})\n"
        f"📊 **Pewność**: {plan.confidence:.0%}\n"
    )

    # Strategy-specific content
    if plan.strategy == TroubleshootingStrategy.OPTIMIZATION_RULES:
        if optimization_result:
            suggestions = optimization_result.get("suggestions", [])
            response_parts.append(
                f"\n✅ **Automatyczne sugestie optymalizacji** (szczegóły po prawej):\n"
            )
            for idx, sug in enumerate(suggestions[:3], 1):
                action_symbol = "↗️" if sug["action"] == "increase" else "↘️"
                response_parts.append(
                    f"{idx}. {action_symbol} {sug['description']}\n"
                )

            if plan.has_flowchart:
                response_parts.append(
                    f"\n💡 **Chcesz przejść krok po kroku?** "
                    f"Mogę poprowadzić Cię przez flowchart {plan.flowchart_id}."
                )

    elif plan.strategy == TroubleshootingStrategy.FLOWCHART:
        response_parts.append(
            f"\n📋 **Flowchart**: {plan.flowchart_id}\n\n"
            f"🔍 Rozpoczynam nawigację po drzewie decyzyjnym...\n"
            f"Odpowiedz na pytania, a przeprowadzę Cię przez proces diagnostyczny."
        )

    elif plan.strategy == TroubleshootingStrategy.COMBINED:
        if optimization_result:
            suggestions = optimization_result.get("suggestions", [])
            response_parts.append(
                f"\n✅ **Automatyczne sugestie optymalizacji** (szczegóły po prawej):\n"
            )
            for idx, sug in enumerate(suggestions[:3], 1):
                action_symbol = "↗️" if sug["action"] == "increase" else "↘️"
                response_parts.append(
                    f"{idx}. {action_symbol} {sug['description']}\n"
                )

            response_parts.append(
                f"\n📋 **Alternatywnie**: Flowchart {plan.flowchart_id} "
                f"(systematyczne podejście krok po kroku)"
            )

    # Material notes
    if material_notes:
        response_parts.append("\n\n📌 **Uwagi dla materiału**:")
        for note in material_notes:
            response_parts.append(f"\n• {note['rule']}")

    # Recommendation
    response_parts.append(f"\n\n💡 {plan.recommendation}")

    return "".join(response_parts)


# =============================================================================
# UTILITY FUNCTIONS
# =============================================================================

def extract_defect_mentions(query: str) -> List[str]:
    """
    Extract defect names/IDs from user query.

    Args:
        query: User query text

    Returns:
        List of detected defect IDs
    """
    query_lower = query.lower()

    defect_keywords = {
        "D001": ["zapadnięci", "sink", "zagłębi"],
        "D002": ["przypal", "burn", "burnt"],
        "D003": ["srebrn", "silver", "wilgo", "moisture"],
        "D004": ["kolor", "colour"],
        "D008": ["łączen", "weld", "spoiny"],
        "D009": ["strumień", "jet"],
        "D011": ["płyt", "record", "groove"],
        "D013": ["niedolew", "niedol", "short"],
        "D014": ["wypływk", "flash", "zacie"],
        "D016": ["deformacj", "wypaczen", "warp"],
        "D019": ["pęcherz", "void", "pustk"],
    }

    detected = []
    for defect_id, keywords in defect_keywords.items():
        if any(kw in query_lower for kw in keywords):
            detected.append(defect_id)

    return detected


def is_flowchart_explicit_request(query: str) -> bool:
    """
    Check if user explicitly asks for flowchart navigation.

    Args:
        query: User query

    Returns:
        True if flowchart explicitly requested
    """
    flowchart_keywords = [
        "flowchart", "drzewo", "krok po kroku",
        "przeprowadź", "step by step", "systematycznie"
    ]

    query_lower = query.lower()
    return any(kw in query_lower for kw in flowchart_keywords)


# =============================================================================
# EXPORT
# =============================================================================

__all__ = [
    "OPTIMIZATION_MAPPING",
    "OPTIMIZATION_TO_DEFECT",
    "DEFECT_TO_FLOWCHART",
    "TroubleshootingStrategy",
    "TroubleshootingPlan",
    "has_optimization_rules",
    "get_optimization_key",
    "get_defect_from_optimization_key",
    "get_flowchart_id",
    "determine_troubleshooting_strategy",
    "create_troubleshooting_plan",
    "format_troubleshooting_response",
    "extract_defect_mentions",
    "is_flowchart_explicit_request",
]
