"""
Structured Knowledge Tools for ARGUS Agent.

Tools that query structured JSON knowledge containing:
- Formulas (171 items): Mathematical equations with LaTeX, variables, typical values
- Decision Rules (54 items): Rules with confidence scores, constraints, reasoning
- Selection Tables (17 items): Selection matrices with decision criteria, trade-offs

TOTAL: 242 structured knowledge items from Injection Mold Design Engineering

Data sources:
- Backend (Ch2-11): src/argus/data/reference/chapters/
- Quotewise (Ch1,12-14,Appendix): knowledge_base/extracted/quotewise_knowledge/
"""

import logging
import json
from pathlib import Path
from typing import List, Dict, Any, Optional
from langchain_core.tools import tool
from difflib import SequenceMatcher

logger = logging.getLogger(__name__)

# =============================================================================
# DATA LOADING & CACHING
# =============================================================================

# Cache for loaded JSON files
_FORMULAS_CACHE: Optional[List[Dict]] = None
_RULES_CACHE: Optional[List[Dict]] = None
_TABLES_CACHE: Optional[List[Dict]] = None
_PROFILE_CORRELATIONS_CACHE: Optional[Dict] = None

# Data directory paths
# Note: Using __file__ with resolve() to get absolute path first
_MODULE_DIR = Path(__file__).resolve().parent  # .../backend/src/argus/agents/tools/
_BACKEND_DIR = _MODULE_DIR.parent.parent.parent.parent  # .../backend/ (tools->agents->argus->src->backend)
_ARGUS_ROOT = _BACKEND_DIR.parent  # .../ARGUS/

DATA_DIR = _BACKEND_DIR / "src" / "argus" / "data" / "reference" / "chapters"
QUOTEWISE_DIR = _ARGUS_ROOT / "knowledge_base" / "extracted" / "quotewise_knowledge"
PROFILE_CORRELATION_FILE = _ARGUS_ROOT / "knowledge_base" / "process_profiles" / "profile_defect_correlation.json"


def _normalize_formula(formula: Dict, source: str = "backend") -> Dict:
    """
    Normalize formula fields to consistent format.

    Handles differences between backend and quotewise JSON structures:
    - backend: formula_plain_text, usage_notes, source_reference, related_formulas
    - quotewise: formula_plain, assumptions, extraction_notes, related
    """
    normalized = formula.copy()

    if source == "quotewise":
        # Map quotewise field names to backend convention
        if "formula_plain" in normalized and "formula_plain_text" not in normalized:
            normalized["formula_plain_text"] = normalized.pop("formula_plain")

        if "related" in normalized and "related_formulas" not in normalized:
            normalized["related_formulas"] = normalized.pop("related")

        # Merge assumptions into usage_notes if present
        if "assumptions" in normalized:
            assumptions = normalized.pop("assumptions")
            if assumptions:
                existing_notes = normalized.get("usage_notes", "")
                if existing_notes:
                    normalized["usage_notes"] = f"{existing_notes}. Assumptions: {assumptions}"
                else:
                    normalized["usage_notes"] = f"Assumptions: {assumptions}"

        # Use extraction_notes as source_reference if missing
        if "extraction_notes" in normalized and "source_reference" not in normalized:
            normalized["source_reference"] = normalized.pop("extraction_notes")

    return normalized


def _normalize_rule(rule: Dict, source: str = "backend") -> Dict:
    """Normalize decision rule fields to consistent format."""
    normalized = rule.copy()

    if source == "quotewise":
        # Map quotewise field names to backend convention if needed
        if "related" in normalized and "related_rules" not in normalized:
            normalized["related_rules"] = normalized.pop("related")

    return normalized


def _normalize_table(table: Dict, source: str = "backend") -> Dict:
    """Normalize selection table fields to consistent format."""
    normalized = table.copy()

    if source == "quotewise":
        # Map quotewise field names to backend convention if needed
        pass  # Tables have consistent structure

    return normalized


def _load_formulas() -> List[Dict]:
    """Load all formulas from JSON files (with caching)."""
    global _FORMULAS_CACHE

    if _FORMULAS_CACHE is not None:
        return _FORMULAS_CACHE

    formulas = []

    # Load from backend (Ch2-11)
    for chapter_num in range(2, 12):
        file_path = DATA_DIR / f"chapter_{chapter_num:02d}_formulas.json"
        if file_path.exists():
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    chapter_formulas = data.get("formulas", [])
                    # Add chapter metadata and normalize
                    for formula in chapter_formulas:
                        formula["_chapter_num"] = chapter_num
                        formula["_chapter_title"] = data.get("chapter_title", "")
                        formula["_source"] = "backend"
                        normalized = _normalize_formula(formula, source="backend")
                        formulas.append(normalized)
            except Exception as e:
                logger.error(f"Failed to load {file_path}: {e}")

    # Load from quotewise (Ch1, Ch12-14, Appendix)
    quotewise_chapters = [
        ("chapter_01_introduction", 1),
        ("chapter_12_structural_system", 12),
        ("chapter_13_technologies", 13),
        ("chapter_14_commissioning", 14),
        ("appendix_materials", 99),  # Use 99 for appendix
    ]

    for chapter_dir, chapter_num in quotewise_chapters:
        file_path = QUOTEWISE_DIR / chapter_dir / "formulas.json"
        if file_path.exists():
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    chapter_formulas = data.get("formulas", [])
                    chapter_info = data.get("chapter_info", {})

                    # Add chapter metadata and normalize
                    for formula in chapter_formulas:
                        formula["_chapter_num"] = chapter_num
                        formula["_chapter_title"] = chapter_info.get("chapter_title", "")
                        formula["_source"] = "quotewise"
                        normalized = _normalize_formula(formula, source="quotewise")
                        formulas.append(normalized)
            except Exception as e:
                logger.error(f"Failed to load {file_path}: {e}")

    _FORMULAS_CACHE = formulas
    logger.info(f"Loaded {len(formulas)} formulas (backend Ch2-11 + quotewise Ch1,12-14,Appendix)")
    return formulas


def _load_decision_rules() -> List[Dict]:
    """Load all decision rules from JSON files (with caching)."""
    global _RULES_CACHE

    if _RULES_CACHE is not None:
        return _RULES_CACHE

    rules = []

    # Load from backend (Ch2-11)
    for chapter_num in range(2, 12):
        file_path = DATA_DIR / f"chapter_{chapter_num:02d}_decision_rules.json"
        if file_path.exists():
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    chapter_rules = data.get("decision_rules", [])
                    # Add chapter metadata and normalize
                    for rule in chapter_rules:
                        rule["_chapter_num"] = chapter_num
                        rule["_chapter_title"] = data.get("chapter_title", "")
                        rule["_source"] = "backend"
                        normalized = _normalize_rule(rule, source="backend")
                        rules.append(normalized)
            except Exception as e:
                logger.error(f"Failed to load {file_path}: {e}")

    # Load from quotewise (Ch1, Ch12-14, Appendix)
    quotewise_chapters = [
        ("chapter_01_introduction", 1),
        ("chapter_12_structural_system", 12),
        ("chapter_13_technologies", 13),
        ("chapter_14_commissioning", 14),
        ("appendix_materials", 99),
    ]

    for chapter_dir, chapter_num in quotewise_chapters:
        file_path = QUOTEWISE_DIR / chapter_dir / "decision_rules.json"
        if file_path.exists():
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    chapter_rules = data.get("decision_rules", [])
                    chapter_info = data.get("chapter_info", {})

                    # Add chapter metadata and normalize
                    for rule in chapter_rules:
                        rule["_chapter_num"] = chapter_num
                        rule["_chapter_title"] = chapter_info.get("chapter_title", "")
                        rule["_source"] = "quotewise"
                        normalized = _normalize_rule(rule, source="quotewise")
                        rules.append(normalized)
            except Exception as e:
                logger.error(f"Failed to load {file_path}: {e}")

    _RULES_CACHE = rules
    logger.info(f"Loaded {len(rules)} decision rules (backend Ch2-11 + quotewise Ch1,12-14,Appendix)")
    return rules


def _load_selection_tables() -> List[Dict]:
    """Load all selection tables from JSON files (with caching)."""
    global _TABLES_CACHE

    if _TABLES_CACHE is not None:
        return _TABLES_CACHE

    tables = []

    # Load from backend (Ch2-11)
    for chapter_num in range(2, 12):
        file_path = DATA_DIR / f"chapter_{chapter_num:02d}_selection_tables.json"
        if file_path.exists():
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    chapter_tables = data.get("selection_tables", [])
                    # Add chapter metadata and normalize
                    for table in chapter_tables:
                        table["_chapter_num"] = chapter_num
                        table["_chapter_title"] = data.get("chapter_title", "")
                        table["_source"] = "backend"
                        normalized = _normalize_table(table, source="backend")
                        tables.append(normalized)
            except Exception as e:
                logger.error(f"Failed to load {file_path}: {e}")

    # Load from quotewise (Ch1, Ch12-14, Appendix)
    quotewise_chapters = [
        ("chapter_01_introduction", 1),
        ("chapter_12_structural_system", 12),
        ("chapter_13_technologies", 13),
        ("chapter_14_commissioning", 14),
        ("appendix_materials", 99),
    ]

    for chapter_dir, chapter_num in quotewise_chapters:
        file_path = QUOTEWISE_DIR / chapter_dir / "selection_tables.json"
        if file_path.exists():
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    chapter_tables = data.get("selection_tables", [])
                    chapter_info = data.get("chapter_info", {})

                    # Add chapter metadata and normalize
                    for table in chapter_tables:
                        table["_chapter_num"] = chapter_num
                        table["_chapter_title"] = chapter_info.get("chapter_title", "")
                        table["_source"] = "quotewise"
                        normalized = _normalize_table(table, source="quotewise")
                        tables.append(normalized)
            except Exception as e:
                logger.error(f"Failed to load {file_path}: {e}")

    _TABLES_CACHE = tables
    logger.info(f"Loaded {len(tables)} selection tables (backend Ch2-11 + quotewise Ch1,12-14,Appendix)")
    return tables


def _fuzzy_match(query: str, text: str) -> float:
    """Calculate fuzzy match score between query and text (0.0-1.0)."""
    query_lower = query.lower()
    text_lower = text.lower()

    # Exact substring match
    if query_lower in text_lower:
        return 1.0

    # Fuzzy matching using SequenceMatcher
    return SequenceMatcher(None, query_lower, text_lower).ratio()


def _search_items(
    items: List[Dict],
    query: str,
    search_fields: List[str],
    category: Optional[str] = None,
    chapter: Optional[int] = None,
    top_n: int = 5
) -> List[Dict]:
    """
    Generic search function for structured items.

    Args:
        items: List of items to search (formulas, rules, or tables)
        query: Search query
        search_fields: Fields to search in each item
        category: Optional category filter
        chapter: Optional chapter number filter (2-11)
        top_n: Number of top results to return

    Returns:
        List of matching items sorted by relevance score
    """
    # Filter by chapter if specified
    if chapter is not None:
        items = [item for item in items if item.get("_chapter_num") == chapter]

    # Filter by category if specified
    if category is not None:
        items = [item for item in items if item.get("category") == category]

    # Calculate relevance scores
    scored_items = []
    for item in items:
        max_score = 0.0

        # Search in specified fields
        for field in search_fields:
            value = item.get(field, "")
            if isinstance(value, str):
                score = _fuzzy_match(query, value)
                max_score = max(max_score, score)

        # Include item if it has some relevance
        if max_score > 0.1:  # Threshold for relevance
            scored_items.append((item, max_score))

    # Sort by score (descending) and limit to top_n
    scored_items.sort(key=lambda x: x[1], reverse=True)
    return [item for item, score in scored_items[:top_n]]


# =============================================================================
# STRUCTURED KNOWLEDGE TOOLS
# =============================================================================

@tool
async def get_formula_by_id(formula_id: str) -> Dict[str, Any]:
    """
    Retrieve a specific formula by its ID.

    Use this when you know the exact formula ID (e.g., FORMULA_CH09_001).
    Returns complete formula information including LaTeX notation, variables,
    typical values, and source reference.

    Args:
        formula_id: Formula identifier (e.g., "FORMULA_CH09_001")

    Returns:
        {
            "formula_id": "FORMULA_CH09_001",
            "name": "Heat Conduction Rate (Steady State)",
            "formula_latex": "Q_{conduction} = -k \\cdot A \\cdot \\frac{dT}{dz}",
            "formula_plain_text": "Q_conduction = -k * A * (dT/dz)",
            "variables": [
                {"symbol": "Q_conduction", "description": "...", "unit": "W"},
                ...
            ],
            "typical_values": {...},
            "source_reference": "Section 9.1.1, Equation 9.1",
            "category": "heat_transfer",
            "chapter": 9,
            "chapter_title": "Cooling System Design"
        }
    """
    try:
        formulas = _load_formulas()

        # Find formula by ID
        for formula in formulas:
            if formula.get("formula_id") == formula_id:
                return {
                    "found": True,
                    "formula_id": formula.get("formula_id"),
                    "name": formula.get("name"),
                    "description": formula.get("description"),
                    "category": formula.get("category"),
                    "formula_latex": formula.get("formula_latex"),
                    "formula_plain_text": formula.get("formula_plain_text"),
                    "variables": formula.get("variables", []),
                    "typical_values": formula.get("typical_values", {}),
                    "source_reference": formula.get("source_reference"),
                    "related_rules": formula.get("related_rules", []),
                    "usage_notes": formula.get("usage_notes", ""),
                    "chapter": formula.get("_chapter_num"),
                    "chapter_title": formula.get("_chapter_title")
                }

        return {
            "found": False,
            "error": f"Formula {formula_id} not found",
            "available_ids": [f.get("formula_id") for f in formulas[:10]]
        }

    except Exception as e:
        logger.error(f"Failed to retrieve formula {formula_id}: {e}")
        return {"found": False, "error": str(e)}


@tool
async def search_formulas(
    query: str,
    category: Optional[str] = None,
    chapter: Optional[int] = None,
    top_n: int = 5
) -> Dict[str, Any]:
    """
    Search for formulas by query, category, or chapter.

    Use this when you need to find formulas related to a topic like:
    - "cooling time" → finds cooling time calculation formulas
    - "pressure drop" → finds pressure drop equations
    - "shrinkage" → finds shrinkage calculation formulas

    Args:
        query: Search query (e.g., "cooling time", "pressure", "shrinkage")
        category: Optional category filter:
            - "heat_transfer", "material_properties", "flow_analysis",
            - "structural_analysis", "cost_estimation", etc.
        chapter: Optional chapter number (2-11) to search within
        top_n: Number of results to return (default 5)

    Returns:
        {
            "query": "cooling time",
            "total_found": 3,
            "results": [
                {
                    "formula_id": "FORMULA_CH09_007",
                    "name": "Cooling Time Calculation",
                    "formula_plain_text": "t_cool = ...",
                    "category": "heat_transfer",
                    "chapter": 9,
                    "source_reference": "Section 9.3.2, Equation 9.7"
                },
                ...
            ]
        }
    """
    try:
        formulas = _load_formulas()

        # Search in multiple fields
        search_fields = ["name", "description", "formula_plain_text", "category", "usage_notes"]
        results = _search_items(formulas, query, search_fields, category, chapter, top_n)

        # Format results (brief version for search results)
        formatted_results = []
        for formula in results:
            formatted_results.append({
                "formula_id": formula.get("formula_id"),
                "name": formula.get("name"),
                "description": formula.get("description"),
                "formula_plain_text": formula.get("formula_plain_text"),
                "category": formula.get("category"),
                "chapter": formula.get("_chapter_num"),
                "chapter_title": formula.get("_chapter_title"),
                "source_reference": formula.get("source_reference"),
                "source": formula.get("_source"),  # Track whether from backend or quotewise
                "usage_hint": formula.get("usage_notes", "")[:100]  # First 100 chars
            })

        return {
            "query": query,
            "category_filter": category,
            "chapter_filter": chapter,
            "total_found": len(results),
            "results": formatted_results,
            "note": "Use get_formula_by_id() to get complete formula details including LaTeX, variables, and typical values"
        }

    except Exception as e:
        logger.error(f"Failed to search formulas: {e}")
        return {"error": str(e), "query": query, "results": []}


@tool
async def apply_decision_rule(
    rule_id: str,
    input_params: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Apply a decision rule to given input parameters.

    Use this when you need to make a decision based on structured rules like:
    - Material selection (based on requirements)
    - Process parameter recommendations (based on part characteristics)
    - Design choices (based on constraints)

    Args:
        rule_id: Rule identifier (e.g., "RULE_CH09_005")
        input_params: Input parameters as key-value pairs
            Example: {"wall_thickness": 2.5, "material": "PP", "production_volume": "high"}

    Returns:
        {
            "rule_id": "RULE_CH09_005",
            "decision": "Use conformal cooling",
            "confidence": 0.85,
            "reasoning": "Wall thickness >2mm requires efficient cooling...",
            "constraints_met": True,
            "alternatives": ["Conventional cooling with baffles"],
            "source_reference": "Section 9.4.2",
            "chapter": 9
        }
    """
    try:
        rules = _load_decision_rules()

        # Find rule by ID
        rule = None
        for r in rules:
            if r.get("rule_id") == rule_id:
                rule = r
                break

        if not rule:
            return {
                "success": False,
                "error": f"Rule {rule_id} not found",
                "available_ids": [r.get("rule_id") for r in rules[:10]]
            }

        # Check if rule conditions are met
        conditions = rule.get("conditions", [])
        conditions_met = []
        conditions_failed = []

        for condition in conditions:
            param_name = condition.get("parameter")
            operator = condition.get("operator")
            threshold = condition.get("value")

            if param_name in input_params:
                input_value = input_params[param_name]

                # Evaluate condition
                met = False
                if operator == ">" and isinstance(input_value, (int, float)):
                    met = input_value > threshold
                elif operator == "<" and isinstance(input_value, (int, float)):
                    met = input_value < threshold
                elif operator == "==" or operator == "equals":
                    met = str(input_value).lower() == str(threshold).lower()
                elif operator == "in":
                    met = input_value in threshold if isinstance(threshold, list) else False

                if met:
                    conditions_met.append(condition)
                else:
                    conditions_failed.append(condition)

        all_conditions_met = len(conditions_failed) == 0

        return {
            "success": True,
            "rule_id": rule.get("rule_id"),
            "rule_name": rule.get("name"),
            "decision": rule.get("recommendation"),
            "confidence": rule.get("confidence_score", 0.0),
            "reasoning": rule.get("reasoning", ""),
            "constraints_met": all_conditions_met,
            "conditions_evaluated": len(conditions),
            "conditions_met": len(conditions_met),
            "conditions_failed": len(conditions_failed),
            "alternatives": rule.get("alternatives", []),
            "trade_offs": rule.get("trade_offs", {}),
            "source_reference": rule.get("source_reference"),
            "chapter": rule.get("_chapter_num"),
            "chapter_title": rule.get("_chapter_title"),
            "input_params_used": input_params
        }

    except Exception as e:
        logger.error(f"Failed to apply rule {rule_id}: {e}")
        return {"success": False, "error": str(e)}


@tool
async def lookup_selection_table(
    table_id: str,
    criteria: Optional[Dict[str, str]] = None
) -> Dict[str, Any]:
    """
    Look up a selection table and optionally filter by criteria.

    Use this when you need to compare options or make selections like:
    - Gate type selection (based on part size, material, production volume)
    - Runner system selection (hot runner vs cold runner)
    - Material selection (based on requirements)
    - Cooling method selection (based on part complexity)

    Args:
        table_id: Table identifier (e.g., "TABLE_CH06_002")
        criteria: Optional criteria for filtering/ranking options
            Example: {"production_volume": "high", "part_complexity": "medium"}

    Returns:
        {
            "table_id": "TABLE_CH06_002",
            "table_name": "Runner System Selection",
            "options": [
                {
                    "option_name": "Hot runner system",
                    "score": 0.9,
                    "criteria_match": {"production_volume": "high"},
                    "advantages": [...],
                    "disadvantages": [...],
                    "cost_factor": "high"
                },
                ...
            ],
            "recommendation": "Hot runner system (90% match)",
            "decision_criteria": [...],
            "trade_offs": {...},
            "source_reference": "Table 6.2",
            "chapter": 6
        }
    """
    try:
        tables = _load_selection_tables()

        # Find table by ID
        table = None
        for t in tables:
            if t.get("table_id") == table_id:
                table = t
                break

        if not table:
            return {
                "success": False,
                "error": f"Table {table_id} not found",
                "available_ids": [t.get("table_id") for t in tables[:10]]
            }

        # Get options from table
        options = table.get("options", [])

        # If criteria provided, score and rank options
        if criteria:
            scored_options = []
            for option in options:
                match_score = 0.0
                criteria_matches = {}

                # Check each criterion
                for criterion_key, criterion_value in criteria.items():
                    option_value = option.get(criterion_key, "")
                    if str(option_value).lower() == str(criterion_value).lower():
                        match_score += 1.0
                        criteria_matches[criterion_key] = criterion_value

                # Normalize score
                if criteria:
                    match_score = match_score / len(criteria)

                scored_options.append({
                    "option": option,
                    "score": match_score,
                    "criteria_match": criteria_matches
                })

            # Sort by score
            scored_options.sort(key=lambda x: x["score"], reverse=True)

            # Format options
            formatted_options = []
            for item in scored_options:
                option = item["option"]
                formatted_options.append({
                    "option_name": option.get("name"),
                    "score": round(item["score"], 2),
                    "criteria_match": item["criteria_match"],
                    "advantages": option.get("advantages", []),
                    "disadvantages": option.get("disadvantages", []),
                    "cost_factor": option.get("cost_factor"),
                    "complexity": option.get("complexity"),
                    "typical_applications": option.get("typical_applications", [])
                })

            # Top recommendation
            if formatted_options:
                top_option = formatted_options[0]
                recommendation = f"{top_option['option_name']} ({int(top_option['score']*100)}% match)"
            else:
                recommendation = "No clear recommendation"
        else:
            # No criteria - return all options without scoring
            formatted_options = []
            for option in options:
                formatted_options.append({
                    "option_name": option.get("name"),
                    "advantages": option.get("advantages", []),
                    "disadvantages": option.get("disadvantages", []),
                    "cost_factor": option.get("cost_factor"),
                    "complexity": option.get("complexity"),
                    "typical_applications": option.get("typical_applications", [])
                })
            recommendation = "Review all options (no criteria provided)"

        return {
            "success": True,
            "table_id": table.get("table_id"),
            "table_name": table.get("name"),
            "description": table.get("description"),
            "options": formatted_options,
            "total_options": len(formatted_options),
            "recommendation": recommendation,
            "decision_criteria": table.get("decision_criteria", []),
            "trade_offs": table.get("trade_offs", {}),
            "source_reference": table.get("source_reference"),
            "chapter": table.get("_chapter_num"),
            "chapter_title": table.get("_chapter_title"),
            "criteria_used": criteria
        }

    except Exception as e:
        logger.error(f"Failed to lookup table {table_id}: {e}")
        return {"success": False, "error": str(e)}


# =============================================================================
# PROFILE DEFECT CORRELATION (Process Profiles)
# =============================================================================

def _load_profile_correlations() -> Dict:
    """
    Load profile-defect correlation data from JSON.

    Returns:
        Dict with profile_zones and defect_correlations
    """
    global _PROFILE_CORRELATIONS_CACHE

    if _PROFILE_CORRELATIONS_CACHE is None:
        if PROFILE_CORRELATION_FILE.exists():
            try:
                with open(PROFILE_CORRELATION_FILE, 'r', encoding='utf-8') as f:
                    _PROFILE_CORRELATIONS_CACHE = json.load(f)
                logger.info(f"Loaded profile correlations from {PROFILE_CORRELATION_FILE}")
            except Exception as e:
                logger.error(f"Failed to load profile correlations: {e}")
                _PROFILE_CORRELATIONS_CACHE = {
                    "profile_zones": {},
                    "defect_correlations": []
                }
        else:
            logger.warning(f"Profile correlation file not found: {PROFILE_CORRELATION_FILE}")
            _PROFILE_CORRELATIONS_CACHE = {
                "profile_zones": {},
                "defect_correlations": []
            }

    return _PROFILE_CORRELATIONS_CACHE


@tool
def search_profile_solutions(defect_id: str) -> Dict:
    """
    Search for injection profile solutions for a specific defect.

    Use this tool to find how to adjust injection velocity profile to fix defects like:
    - D009: Jetting
    - D010: Burn marks (end of fill)
    - D002: Burn marks (at gate)
    - SHORT: Short shot
    - FLASH: Flash
    - D008: Weld lines
    - D005: Air streaks
    - D006: Floating fiber
    - FLOW_MARKS: Flow marks
    - STRESS: Internal stress / warpage

    Args:
        defect_id: Defect ID (e.g., "D009", "SHORT", "FLASH", "D010")

    Returns:
        Profile fix recommendations including:
        - defect: Defect name in Polish
        - cause: Root cause related to profile
        - affected_zones: Which zones of the profile are affected
        - profile_fix: Specific fix action and pattern
        - additional_fixes: Other non-profile fixes to consider
        - diagnostic_test: Test to confirm the diagnosis
        - severity: Severity level

    Example:
        >>> search_profile_solutions("D009")
        {
            "defect": "Jetting",
            "cause": "Zbyt wysoka prędkość przez gate",
            "affected_zones": ["zone_3_gate_passage"],
            "profile_fix": {
                "action": "Zmniejsz prędkość przez gate do 10-20% max",
                "zone_3_target_speed": "10-20%",
                "pattern": "SLOW at gate, then accelerate"
            },
            "diagnostic_test": "Zmniejsz prędkość przez gate o 50% - jeśli jetting znika, problem potwierdzony",
            ...
        }
    """
    try:
        data = _load_profile_correlations()

        # Search for defect
        for correlation in data.get("defect_correlations", []):
            if correlation["defect_id"].upper() == defect_id.upper():
                return {
                    "success": True,
                    "defect": correlation["defect_name_pl"],
                    "defect_id": correlation["defect_id"],
                    "cause": correlation["profile_cause"],
                    "affected_zones": correlation["affected_zones"],
                    "profile_fix": correlation["profile_fix"],
                    "additional_fixes": correlation.get("additional_fixes", []),
                    "diagnostic_test": correlation.get("diagnostic_test", ""),
                    "severity": correlation.get("severity", "unknown"),
                    "keywords": correlation.get("keywords", [])
                }

        # Not found
        available_defects = [c["defect_id"] for c in data.get("defect_correlations", [])]
        return {
            "success": False,
            "error": f"No profile solution found for defect '{defect_id}'",
            "available_defects": available_defects,
            "hint": f"Try one of: {', '.join(available_defects[:5])}"
        }

    except Exception as e:
        logger.error(f"Failed to search profile solutions for {defect_id}: {e}")
        return {"success": False, "error": str(e)}


@tool
def get_profile_zones() -> Dict:
    """
    Get all injection profile zones with definitions and purpose.

    Returns information about 8 standard zones in injection velocity profile:
    - Zone 1: Runner fill (0-10%)
    - Zone 2: Pre-gate (10-20%)
    - Zone 3: Gate passage (15-25%) [CRITICAL]
    - Zone 4: Front expansion (25-40%)
    - Zone 5: Main fill (40-70%)
    - Zone 6: Sustained fill (70-85%)
    - Zone 7: End of fill (85-95%)
    - Zone 8: V/P transition (95-100%)

    Returns:
        Dict with:
        - zones: List of zone definitions with position, name, default speed, purpose
        - total_zones: Number of zones
        - critical_zones: List of critical zones requiring special attention

    Example:
        >>> get_profile_zones()
        {
            "zones": [
                {
                    "zone_id": "zone_3_gate_passage",
                    "position": "15-25%",
                    "name": "Przejście przez gate",
                    "default_speed": "10-20%",
                    "purpose": "KRYTYCZNE - zapobieganie jettingowi",
                    "critical": true
                },
                ...
            ],
            "total_zones": 8,
            "critical_zones": ["zone_3_gate_passage"]
        }
    """
    try:
        data = _load_profile_correlations()
        zones = []
        critical_zones = []

        for zone_id, zone_data in data.get("profile_zones", {}).items():
            zone_info = {
                "zone_id": zone_id,
                "position": zone_data["position_percent"] + "%",
                "name": zone_data["name_pl"],
                "name_en": zone_data.get("name_en", ""),
                "default_speed": zone_data["default_speed_percent"] + "%",
                "purpose": zone_data["purpose"],
                "critical": zone_data.get("critical", False)
            }

            # Add optional fields if present
            if "notes" in zone_data:
                zone_info["notes"] = zone_data["notes"]
            if "thin_wall_speed" in zone_data:
                zone_info["thin_wall_speed"] = zone_data["thin_wall_speed"] + "%"
            if "thick_wall_speed" in zone_data:
                zone_info["thick_wall_speed"] = zone_data["thick_wall_speed"] + "%"

            zones.append(zone_info)

            # Track critical zones
            if zone_data.get("critical"):
                critical_zones.append(zone_id)

        return {
            "success": True,
            "zones": zones,
            "total_zones": len(zones),
            "critical_zones": critical_zones,
            "note": "Default speeds are % of machine max velocity. Adjust based on part geometry and material."
        }

    except Exception as e:
        logger.error(f"Failed to get profile zones: {e}")
        return {"success": False, "error": str(e)}


# =============================================================================
# TOOL LISTS
# =============================================================================

STRUCTURED_KNOWLEDGE_TOOLS = [
    get_formula_by_id,
    search_formulas,
    apply_decision_rule,
    lookup_selection_table,
    search_profile_solutions,
    get_profile_zones,
]

__all__ = [
    "get_formula_by_id",
    "search_formulas",
    "apply_decision_rule",
    "lookup_selection_table",
    "search_profile_solutions",
    "get_profile_zones",
    "STRUCTURED_KNOWLEDGE_TOOLS",
]
