"""
Knowledge Base Tools for ARGUS Agent.

Tools that query the RAG knowledge base containing:
- Scientific Molding Pocket Guide (process optimization, troubleshooting)
- Injection Molds for Beginners (mold design basics)
- Understanding Injection Molds (mold components, systems)
"""

import logging
from typing import List, Dict, Any, Optional
from langchain_core.tools import tool

from argus.db.session import get_async_session
from argus.db.models import EmbeddingType
from argus.rag.hybrid_retriever import HybridRetriever, SearchStrategy

logger = logging.getLogger(__name__)


# =============================================================================
# KNOWLEDGE RETRIEVAL TOOLS
# =============================================================================

@tool
async def search_knowledge_base(
    query: str,
    category: Optional[str] = None,
    top_k: int = 5,
    prioritize_handbook: bool = True,
    include_sources: bool = True
) -> Dict[str, Any]:
    """
    Search the ARGUS knowledge base with handbook prioritization (Phase B enhancement).

    **ENHANCED VERSION**: Now includes:
    1. Injection Molding Handbook (1500+ pages, industry standard reference)
    2. Scientific Molding Pocket Guide (process optimization, scientific molding)
    3. Injection Molds for Beginners (mold design fundamentals)
    4. Understanding Injection Molds (advanced mold components)

    **Handbook Prioritization**: Results from Injection Molding Handbook receive +0.1 score boost
    for better ranking of authoritative content.

    Args:
        query: Search query in natural language (Polish or English)
        category: Optional filter - 'scientific_molding', 'mold_design', or None for all
        top_k: Number of results to return (default 5)
        prioritize_handbook: If True, boost handbook results by +0.1 score (default True)
        include_sources: If True, include detailed source citations (default True)

    Returns:
        {
            "query": "...",
            "results": [
                {
                    "content": "...",
                    "score": 0.89,
                    "relevance": "high",
                    "source": "Injection Molding Handbook, Ch. 5, p.420",
                    "book": "Injection Molding Handbook",
                    "chapter": "Chapter 5: Process Control"
                }
            ],
            "total": 5,
            "handbook_count": 3,
            "category_filter": "..."
        }
    """
    try:
        db = await get_async_session()

        async with db:
            retriever = HybridRetriever(db)

            # Build metadata filter if category specified
            metadata_filter = None
            if category:
                metadata_filter = {"category": category}

            # Retrieve more results if prioritizing handbook (for re-ranking)
            retrieve_count = top_k * 2 if prioritize_handbook else top_k

            result = await retriever.retrieve(
                query=query,
                top_k=retrieve_count,
                embedding_types=[EmbeddingType.CORE_KB],
                strategy=SearchStrategy.HYBRID,
                metadata_filter=metadata_filter
            )

        # Apply handbook prioritization boost
        results_with_scores = []
        if result and result.results:
            for doc in result.results:
                score = doc.combined_score

                # Boost handbook results
                if prioritize_handbook:
                    book_title = doc.metadata.get("book_title", "")
                    if book_title == "Injection Molding Handbook":
                        score += 0.1  # Authoritative source boost

                results_with_scores.append((doc, score))

            # Re-sort by boosted scores and limit to top_k
            results_with_scores.sort(key=lambda x: x[1], reverse=True)
            results_with_scores = results_with_scores[:top_k]

        # Format results
        results = []
        handbook_count = 0

        for doc, score in results_with_scores:
            # Calculate relevance level
            if score > 0.8:
                relevance = "high"
            elif score > 0.6:
                relevance = "medium"
            else:
                relevance = "low"

            result_entry = {
                "content": doc.content,
                "score": round(score, 3),
                "relevance": relevance
            }

            # Add source information if requested
            if include_sources:
                book_title = doc.metadata.get("book_title", doc.metadata.get("source_name", "Unknown"))
                chapter_title = doc.metadata.get("chapter_title", "")
                page_number = doc.metadata.get("page_number", "")

                # Format source citation
                if chapter_title and page_number:
                    source = f"{book_title}, {chapter_title}, p.{page_number}"
                elif page_number:
                    source = f"{book_title}, p.{page_number}"
                else:
                    source = book_title

                result_entry["source"] = source
                result_entry["book"] = book_title
                result_entry["chapter"] = chapter_title
                result_entry["section"] = doc.metadata.get("section", "")
                result_entry["topics"] = doc.metadata.get("topics", [])

                # Count handbook results
                if book_title == "Injection Molding Handbook":
                    handbook_count += 1

            results.append(result_entry)

        return {
            "query": query,
            "results": results,
            "total": len(results),
            "handbook_count": handbook_count,
            "category_filter": category,
            "prioritization_enabled": prioritize_handbook
        }

    except Exception as e:
        logger.error(f"Knowledge search failed: {e}")
        return {
            "error": str(e),
            "query": query,
            "results": [],
            "total": 0,
            "handbook_count": 0
        }


@tool
async def get_scientific_molding_info(topic: str) -> Dict[str, Any]:
    """
    Get scientific molding knowledge on a specific topic.

    Searches the Scientific Molding Pocket Guide for:
    - Process parameters and optimization
    - Scientific troubleshooting methods
    - Material processing guidelines
    - Viscosity and flow analysis

    Args:
        topic: Topic to search for (e.g., 'viscosity', 'pack pressure', 'melt temperature')

    Returns:
        Dict with scientific molding information
    """
    return await search_knowledge_base.ainvoke({
        "query": f"scientific molding {topic}",
        "category": "scientific_molding",
        "top_k": 5
    })


@tool
async def get_mold_design_basics(topic: str) -> Dict[str, Any]:
    """
    Get mold design fundamentals and basics.

    Searches beginner-friendly mold design knowledge for:
    - Gate design and types
    - Runner systems
    - Cooling channel design
    - Ejection systems
    - Mold components

    Args:
        topic: Topic to search for (e.g., 'gate design', 'cooling', 'ejector pins')

    Returns:
        Dict with mold design information
    """
    return await search_knowledge_base.ainvoke({
        "query": f"mold design {topic}",
        "category": "mold_design",
        "top_k": 5
    })


@tool
async def get_process_optimization_tips(
    problem: str,
    material: Optional[str] = None
) -> Dict[str, Any]:
    """
    Get process optimization recommendations for specific problems.

    Provides expert guidance on:
    - Cycle time optimization
    - Quality improvement
    - Defect prevention
    - Parameter adjustment

    Args:
        problem: Problem description (e.g., 'high cycle time', 'sink marks')
        material: Optional material type for context (e.g., 'PA66', 'ABS')

    Returns:
        Dict with optimization recommendations
    """
    query = f"process optimization {problem}"
    if material:
        query += f" {material}"

    return await search_knowledge_base.ainvoke({
        "query": query,
        "category": "scientific_molding",
        "top_k": 7
    })


@tool
async def explain_molding_concept(concept: str) -> Dict[str, Any]:
    """
    Get detailed explanation of an injection molding concept.

    Explains concepts like:
    - Viscosity and MFI
    - Pack and hold phases
    - Crystallinity and shrinkage
    - Gate seal and cooling time

    Args:
        concept: Concept to explain (e.g., 'viscosity', 'gate seal', 'crystalline polymers')

    Returns:
        Dict with concept explanation from knowledge base
    """
    return await search_knowledge_base.ainvoke({
        "query": f"explain {concept} injection molding",
        "category": None,  # Search all sources
        "top_k": 5
    })


@tool
async def get_troubleshooting_guidance(
    defect: str,
    suspected_cause: Optional[str] = None
) -> Dict[str, Any]:
    """
    Get troubleshooting guidance from the knowledge base.

    Provides scientific troubleshooting methodology for:
    - Part defects (sink marks, warpage, flash, short shots, etc.)
    - Process issues (cycling problems, inconsistency)
    - Material issues (moisture, degradation)

    Args:
        defect: Defect or problem to troubleshoot
        suspected_cause: Optional suspected cause for focused search

    Returns:
        Dict with troubleshooting guidance
    """
    query = f"troubleshoot {defect}"
    if suspected_cause:
        query += f" caused by {suspected_cause}"

    return await search_knowledge_base.ainvoke({
        "query": query,
        "category": "scientific_molding",
        "top_k": 7
    })


@tool
async def get_material_processing_info(material: str, aspect: str) -> Dict[str, Any]:
    """
    Get material-specific processing information from knowledge base.

    Provides information on:
    - Temperature settings (melt, mold)
    - Drying requirements
    - Processing characteristics
    - Common issues and solutions

    Args:
        material: Material type (e.g., 'ABS', 'PA66', 'PC')
        aspect: What aspect to search (e.g., 'temperatures', 'drying', 'processing window')

    Returns:
        Dict with material processing information
    """
    return await search_knowledge_base.ainvoke({
        "query": f"{material} {aspect} processing injection molding",
        "category": None,
        "top_k": 5
    })


# =============================================================================
# TOOL LISTS
# =============================================================================

KNOWLEDGE_TOOLS = [
    search_knowledge_base,
    get_scientific_molding_info,
    get_mold_design_basics,
    get_process_optimization_tips,
    explain_molding_concept,
    get_troubleshooting_guidance,
    get_material_processing_info,
]

__all__ = [
    "search_knowledge_base",
    "get_scientific_molding_info",
    "get_mold_design_basics",
    "get_process_optimization_tips",
    "explain_molding_concept",
    "get_troubleshooting_guidance",
    "get_material_processing_info",
    "KNOWLEDGE_TOOLS",
]
