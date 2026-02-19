"""
Wizard Tools.

LangChain tools for providing real-time hints and guidance in the process wizard.
"""

from typing import Optional, Dict, Any, List
from langchain_core.tools import tool


# =============================================================================
# HYBRID TOOLS - Phase B: Wizard Live Hints
# =============================================================================

@tool
async def get_wizard_hints(
    current_step: str,
    user_input: Dict[str, Any],
    context: Optional[Dict] = None
) -> List[Dict[str, str]]:
    """
    Get real-time context-aware hints for wizard steps from handbook.

    **HYBRID TOOL**: Combines:
    1. Step-specific query generation based on wizard context
    2. RAG retrieval from Injection Molding Handbook
    3. Intelligent hint extraction and formatting

    This tool provides LIVE GUIDANCE during wizard flow:
    - Material selection criteria
    - Wall thickness recommendations
    - Gate location best practices
    - Cooling design principles
    - Process parameter ranges

    Args:
        current_step: Wizard step ID
                     (material_selection, thickness_input, gate_location,
                      cooling_design, process_params, quality_requirements)
        user_input: User's current input values
                   e.g., {"material": "PP-H", "part_type": "thin_wall"}
        context: Optional workflow context
                e.g., {"previous_steps": {...}, "user_preferences": {...}}

    Returns:
        [
            {
                "tip": "For thin-wall PP parts, wall thickness should be...",
                "source": "Injection Molding Handbook, Ch. 3, p.245",
                "relevance": 0.89,
                "full_context": "..." (optional, if relevance > 0.8)
            }
        ]
    """
    from argus.db.session import get_async_session
    from argus.db.models import EmbeddingType
    from argus.rag.hybrid_retriever import HybridRetriever, SearchStrategy

    # STEP 1: Build context-aware query based on current step
    query = _build_query_for_step(current_step, user_input, context)

    # STEP 2: RAG retrieval from handbook
    db = await get_async_session()

    async with db:
        retriever = HybridRetriever(db)

        results = await retriever.retrieve(
            query=query,
            top_k=3,
            embedding_types=[EmbeddingType.CORE_KB],
            strategy=SearchStrategy.HYBRID,
            metadata_filter={"book_title": "Injection Molding Handbook"}
        )

    # STEP 3: Extract and format hints
    hints = []
    if results and results.results:
        for result in results.results:
            # Extract most relevant insight from content
            hint_text = _extract_key_insight(result.content, query)

            hint = {
                "tip": hint_text,
                "source": _format_source(result.metadata),
                "relevance": round(result.combined_score, 3)
            }

            # Include full context for highly relevant results
            if result.combined_score > 0.8:
                hint["full_context"] = result.content[:500]

            hints.append(hint)

    return hints


def _build_query_for_step(
    step: str,
    user_input: Dict[str, Any],
    context: Optional[Dict] = None
) -> str:
    """Build context-aware query based on wizard step and user input."""

    if step == "material_selection":
        part_type = user_input.get("part_type", "generic")
        industry = user_input.get("industry", "")

        query = f"Material selection criteria for {part_type} injection molding parts"
        if industry:
            query += f" in {industry} industry"

    elif step == "thickness_input":
        material = user_input.get("material", "")
        part_type = user_input.get("part_type", "standard")

        query = f"Wall thickness recommendations for {material}"
        if material:
            query += f" {part_type} parts"
        else:
            query += " injection molding parts"

    elif step == "gate_location":
        material = user_input.get("material", "")
        geometry = user_input.get("geometry_type", "")
        thickness = user_input.get("thickness", "")

        query = f"Gate location best practices for {material}"
        if geometry:
            query += f" {geometry} geometry"
        if thickness:
            query += f" at {thickness}mm thickness"

    elif step == "cooling_design":
        material = user_input.get("material", "")
        thickness = user_input.get("thickness", "")
        cycle_time_target = user_input.get("cycle_time_target", "")

        query = f"Cooling channel design for {material}"
        if thickness:
            query += f" at {thickness}mm wall thickness"
        if cycle_time_target:
            query += f" targeting {cycle_time_target}s cycle time"

    elif step == "process_params":
        material = user_input.get("material", "")
        thickness = user_input.get("thickness", "")

        query = f"Process parameter recommendations for {material}"
        if thickness:
            query += f" at {thickness}mm thickness"

    elif step == "quality_requirements":
        surface_req = user_input.get("surface_requirement", "")
        tolerance_class = user_input.get("tolerance_class", "")

        query = "Quality control and inspection for injection molded parts"
        if surface_req:
            query += f" with {surface_req} surface finish"
        if tolerance_class:
            query += f" {tolerance_class} tolerances"

    elif step == "mold_design":
        material = user_input.get("material", "")
        part_complexity = user_input.get("complexity", "")

        query = f"Mold design considerations for {material}"
        if part_complexity:
            query += f" {part_complexity} parts"

    else:
        # Generic query for unknown/custom steps
        query = f"Best practices for {step.replace('_', ' ')} in injection molding"

        # Add material context if available
        if "material" in user_input and user_input["material"]:
            query += f" with {user_input['material']}"

    return query


def _extract_key_insight(content: str, query: str) -> str:
    """
    Extract most relevant insight from content for given query.

    Uses keyword overlap scoring to find the most relevant sentence.
    """
    # Split into sentences
    sentences = content.split('. ')

    # Extract query keywords (remove common words)
    stop_words = {
        'for', 'with', 'the', 'a', 'an', 'in', 'on', 'at', 'to', 'of',
        'and', 'or', 'but', 'is', 'are', 'was', 'were', 'been', 'be',
        'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'should'
    }
    query_words = set(w.lower() for w in query.split() if w.lower() not in stop_words)

    # Score sentences by keyword overlap
    scored_sentences = []
    for sentence in sentences:
        sentence_words = set(w.lower() for w in sentence.split() if w.lower() not in stop_words)
        overlap = len(query_words & sentence_words)

        if overlap > 0 and len(sentence.strip()) > 20:  # Minimum sentence length
            scored_sentences.append((sentence.strip(), overlap))

    # Return highest scoring sentence
    if scored_sentences:
        scored_sentences.sort(key=lambda x: x[1], reverse=True)
        best_sentence = scored_sentences[0][0]

        # If sentence is too short, try to add next sentence for context
        if len(best_sentence) < 100 and len(scored_sentences) > 1:
            best_sentence += ". " + scored_sentences[1][0]

        return best_sentence

    # Fallback: return first substantial sentence
    for sentence in sentences:
        if len(sentence.strip()) > 50:
            return sentence.strip()

    return content[:300].strip()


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


# =============================================================================
# TOOL EXPORTS
# =============================================================================

WIZARD_TOOLS = [
    get_wizard_hints
]
