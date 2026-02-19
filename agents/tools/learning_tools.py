"""
Learning System Tools.

LangChain tools for accessing historical data, finding similar projects,
and getting AI-powered parameter suggestions based on past successes.
"""

from typing import Optional, Dict, Any, List
from langchain_core.tools import tool

from argus.services.learning_tools import LearningToolsService
from argus.db.session import get_sync_session
from argus.config import settings
from argus.services.data_anonymizer import get_anonymizer


# =============================================================================
# HELPER - Get sync database session for tools
# =============================================================================

def _get_learning_service() -> LearningToolsService:
    """Get LearningToolsService with sync session."""
    # For sync tool execution, we use sync session wrapper
    from argus.db.session import sync_session_maker
    session = sync_session_maker()
    return LearningToolsService(session), session


# =============================================================================
# TOOLS
# =============================================================================

@tool
def learning_find_similar_projects(
    material: str,
    wall_thickness_mm: Optional[float] = None,
    defects: Optional[str] = None
) -> Dict[str, Any]:
    """
    Find similar historical projects that can provide insights.

    Use this tool when you need to find projects with similar characteristics
    to get insights about what parameters worked well.

    Args:
        material: Material code (e.g., "PA66_GF30", "ABS", "PP")
        wall_thickness_mm: Wall thickness in mm (optional, for more precise matching)
        defects: Comma-separated list of defects to match (e.g., "sink_marks,flash")

    Returns:
        List of similar projects with their parameters and outcomes.

    Example:
        learning_find_similar_projects("PA66_GF30", 2.5, "sink_marks")
    """
    import asyncio
    from argus.db.session import get_async_session
    from argus.services.learning_tools import LearningToolsService

    async def _find():
        db = await get_async_session()
        try:
            service = LearningToolsService(db)

            # Parse defects if provided
            defect_list = None
            if defects:
                defect_list = [d.strip() for d in defects.split(",")]

            # Build thickness range if provided
            thickness_range = None
            if wall_thickness_mm:
                thickness_range = (wall_thickness_mm - 0.5, wall_thickness_mm + 0.5)

            projects = await service.find_similar_projects(
                material=material,
                wall_thickness_range=thickness_range,
                defects=defect_list,
                limit=5
            )

            if not projects:
                return {
                    "status": "no_data",
                    "message": f"Brak historycznych projektów dla materiału {material}",
                    "suggestion": "To może być pierwszy projekt z tym materiałem - zalecam użycie standardowych parametrów startowych"
                }

            # Include anonymization mappings for frontend de-anonymization
            result = {
                "status": "success",
                "found_projects": len(projects),
                "projects": projects,
                "insight": _generate_project_insight(projects, defect_list)
            }

            # Add mappings if anonymization is enabled
            if settings.enable_data_anonymization:
                anonymizer = get_anonymizer()
                result["_mappings"] = anonymizer.get_all_mappings()
                result["_anonymization_enabled"] = True

            return result
        finally:
            await db.close()

    try:
        # Run async function
        loop = asyncio.get_event_loop()
        if loop.is_running():
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(asyncio.run, _find())
                return future.result()
        else:
            return loop.run_until_complete(_find())
    except Exception as e:
        return {
            "status": "error",
            "message": f"Błąd podczas wyszukiwania projektów: {str(e)}"
        }


@tool
def learning_get_successful_solutions(
    defect_type: str,
    material: Optional[str] = None
) -> Dict[str, Any]:
    """
    Get solutions that successfully fixed a specific defect.

    Use this tool to find what parameter changes have worked in the past
    to fix specific defects.

    Args:
        defect_type: Type of defect (sink_marks, flash, short_shot, warpage,
                    burn_marks, silver_streaks, weld_lines, jetting, etc.)
        material: Optional material filter for more relevant results

    Returns:
        List of successful solutions with parameter changes that worked.

    Example:
        learning_get_successful_solutions("sink_marks", "PA66_GF30")
    """
    import asyncio
    from argus.db.session import get_async_session
    from argus.services.learning_tools import LearningToolsService

    async def _find():
        db = await get_async_session()
        try:
            service = LearningToolsService(db)

            solutions = await service.get_successful_solutions(
                defect_type=defect_type,
                material=material,
                min_success_rate=0.7
            )

            if not solutions:
                return {
                    "status": "no_data",
                    "message": f"Brak zapisanych rozwiązań dla wady '{defect_type}'",
                    "suggestion": "Użyj standardowych procedur troubleshooting - po rozwiązaniu zapisz wynik do bazy"
                }

            result = {
                "status": "success",
                "defect_type": defect_type,
                "material_filter": material,
                "solutions_found": len(solutions),
                "solutions": solutions[:5],  # Top 5
                "summary": _summarize_solutions(solutions)
            }

            # Add mappings if anonymization is enabled
            if settings.enable_data_anonymization:
                anonymizer = get_anonymizer()
                result["_mappings"] = anonymizer.get_all_mappings()
                result["_anonymization_enabled"] = True

            return result
        finally:
            await db.close()

    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(asyncio.run, _find())
                return future.result()
        else:
            return loop.run_until_complete(_find())
    except Exception as e:
        return {
            "status": "error",
            "message": f"Błąd podczas wyszukiwania rozwiązań: {str(e)}"
        }


@tool
def learning_suggest_parameters(
    material: str,
    wall_thickness_mm: float,
    current_defects: Optional[str] = None
) -> Dict[str, Any]:
    """
    Get AI-suggested parameters based on historical success data.

    Use this tool to get parameter recommendations based on what worked
    well in similar historical projects.

    Args:
        material: Material code (e.g., "PA66_GF30", "ABS", "PP")
        wall_thickness_mm: Wall thickness in mm
        current_defects: Optional comma-separated list of current defects to address

    Returns:
        Suggested parameters with confidence levels and ranges.

    Example:
        learning_suggest_parameters("PA66_GF30", 2.5, "sink_marks,voids")
    """
    import asyncio
    from argus.db.session import get_async_session
    from argus.services.learning_tools import LearningToolsService

    async def _suggest():
        db = await get_async_session()
        try:
            service = LearningToolsService(db)

            # Parse defects if provided
            defect_list = None
            if current_defects:
                defect_list = [d.strip() for d in current_defects.split(",")]

            result = await service.suggest_parameters(
                material=material,
                wall_thickness_mm=wall_thickness_mm,
                current_defects=defect_list
            )

            return result
        finally:
            await db.close()

    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(asyncio.run, _suggest())
                return future.result()
        else:
            return loop.run_until_complete(_suggest())
    except Exception as e:
        return {
            "status": "error",
            "message": f"Błąd podczas generowania sugestii: {str(e)}"
        }


@tool
def learning_compare_parameters(
    material: str,
    melt_temp: Optional[float] = None,
    mold_temp: Optional[float] = None,
    injection_speed: Optional[float] = None,
    holding_pressure: Optional[float] = None,
    cooling_time: Optional[float] = None
) -> Dict[str, Any]:
    """
    Compare current parameters with historical successful values.

    Use this tool to check if current parameters are within ranges
    that have worked well in similar projects.

    Args:
        material: Material code
        melt_temp: Current melt temperature (°C)
        mold_temp: Current mold temperature (°C)
        injection_speed: Current injection speed (mm/s)
        holding_pressure: Current holding pressure (bar)
        cooling_time: Current cooling time (s)

    Returns:
        Comparison showing if parameters are within successful ranges.

    Example:
        learning_compare_parameters("PA66_GF30", melt_temp=285, holding_pressure=800)
    """
    import asyncio
    from argus.db.session import get_async_session
    from argus.services.learning_tools import LearningToolsService

    async def _compare():
        db = await get_async_session()
        try:
            service = LearningToolsService(db)

            # Build current params dict
            current_params = {}
            if melt_temp is not None:
                current_params["melt_temp"] = melt_temp
            if mold_temp is not None:
                current_params["mold_temp"] = mold_temp
            if injection_speed is not None:
                current_params["injection_speed"] = injection_speed
            if holding_pressure is not None:
                current_params["holding_pressure"] = holding_pressure
            if cooling_time is not None:
                current_params["cooling_time"] = cooling_time

            if not current_params:
                return {
                    "status": "error",
                    "message": "Podaj przynajmniej jeden parametr do porównania"
                }

            result = await service.compare_with_successful(
                material=material,
                current_params=current_params
            )

            return result
        finally:
            await db.close()

    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(asyncio.run, _compare())
                return future.result()
        else:
            return loop.run_until_complete(_compare())
    except Exception as e:
        return {
            "status": "error",
            "message": f"Błąd podczas porównywania parametrów: {str(e)}"
        }


@tool
def learning_get_success_patterns(
    defect_type: Optional[str] = None,
    material: Optional[str] = None
) -> Dict[str, Any]:
    """
    Get proven success patterns from historical data.

    Use this tool to find patterns of parameter changes that have
    repeatedly solved specific problems.

    Args:
        defect_type: Optional defect type to filter patterns
        material: Optional material to filter patterns

    Returns:
        List of success patterns with confidence levels.

    Example:
        learning_get_success_patterns("sink_marks", "PA66_GF30")
    """
    import asyncio
    from argus.db.session import get_async_session
    from argus.services.learning_tools import LearningToolsService

    async def _get_patterns():
        db = await get_async_session()
        try:
            service = LearningToolsService(db)

            patterns = await service.get_success_patterns(
                material=material,
                defect_type=defect_type,
                min_occurrences=2
            )

            if not patterns:
                return {
                    "status": "no_data",
                    "message": "Brak zapisanych wzorców sukcesu",
                    "suggestion": "System uczy się z każdego rozwiązanego problemu - im więcej danych, tym lepsze rekomendacje"
                }

            return {
                "status": "success",
                "patterns_found": len(patterns),
                "patterns": patterns,
                "insight": _generate_pattern_insight(patterns)
            }
        finally:
            await db.close()

    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(asyncio.run, _get_patterns())
                return future.result()
        else:
            return loop.run_until_complete(_get_patterns())
    except Exception as e:
        return {
            "status": "error",
            "message": f"Błąd podczas pobierania wzorców: {str(e)}"
        }


@tool
def learning_get_mold_history(
    mold_id: str,
    parameter: Optional[str] = None
) -> Dict[str, Any]:
    """
    Get parameter adjustment history for a specific mold.

    Use this tool to see how parameters have been adjusted over time
    for a specific mold, including what changes were made and why.

    Args:
        mold_id: Mold identifier
        parameter: Optional specific parameter to focus on
                  (melt_temp, mold_temp, injection_speed, holding_pressure, cooling_time)

    Returns:
        History of parameter changes with reasons and outcomes.

    Example:
        learning_get_mold_history("MOLD-001", "injection_speed")
    """
    import asyncio
    from argus.db.session import get_async_session
    from argus.services.learning_tools import LearningToolsService

    async def _get_history():
        db = await get_async_session()
        try:
            service = LearningToolsService(db)

            result = await service.get_parameter_history(
                mold_id=mold_id,
                parameter_name=parameter,
                days_back=90
            )

            if result.get("total_changes", 0) == 0:
                return {
                    "status": "no_data",
                    "mold_id": mold_id,
                    "message": "Brak historii zmian parametrów dla tej formy"
                }

            return {
                "status": "success",
                **result
            }
        finally:
            await db.close()

    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(asyncio.run, _get_history())
                return future.result()
        else:
            return loop.run_until_complete(_get_history())
    except Exception as e:
        return {
            "status": "error",
            "message": f"Błąd podczas pobierania historii: {str(e)}"
        }


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def _generate_project_insight(projects: List[Dict], defects: Optional[List[str]]) -> str:
    """Generate insight from found projects."""
    if not projects:
        return "Brak danych do analizy"

    # Count quality scores
    high_quality = sum(1 for p in projects if p.get("quality_score", 0) >= 80)

    insights = []

    if high_quality > 0:
        insights.append(f"Znaleziono {high_quality} projektów z wysoką jakością (>80%)")

    if defects:
        solved_count = sum(
            len(set(defects) & set(p.get("defects_solved", [])))
            for p in projects
        )
        if solved_count > 0:
            insights.append(f"Podobne wady zostały rozwiązane w {solved_count} przypadkach")

    # Get common parameter patterns
    melt_temps = [p.get("key_parameters", {}).get("melt_temp") for p in projects if p.get("key_parameters", {}).get("melt_temp")]
    if melt_temps:
        avg_melt = sum(melt_temps) / len(melt_temps)
        insights.append(f"Średnia temperatura stopu w udanych projektach: {avg_melt:.0f}°C")

    return " | ".join(insights) if insights else "Analiza wymaga więcej danych"


def _summarize_solutions(solutions: List[Dict]) -> Dict[str, Any]:
    """Summarize solutions for quick reference."""
    if not solutions:
        return {}

    # Group by parameter changed
    by_parameter: Dict[str, List] = {}
    for sol in solutions:
        param = sol.get("parameter_changed", "unknown")
        if param not in by_parameter:
            by_parameter[param] = []
        by_parameter[param].append(sol)

    summary = {
        "most_common_fixes": [],
        "average_resolution_hours": None
    }

    # Find most common parameters changed
    for param, sols in sorted(by_parameter.items(), key=lambda x: -len(x[1])):
        changes = [s.get("change_percentage") for s in sols if s.get("change_percentage")]
        avg_change = sum(changes) / len(changes) if changes else None

        summary["most_common_fixes"].append({
            "parameter": param,
            "times_used": len(sols),
            "average_change_percent": round(avg_change, 1) if avg_change else None
        })

    # Calculate average resolution time
    resolution_times = [s.get("resolution_time_hours") for s in solutions if s.get("resolution_time_hours")]
    if resolution_times:
        summary["average_resolution_hours"] = round(sum(resolution_times) / len(resolution_times), 1)

    return summary


def _generate_pattern_insight(patterns: List[Dict]) -> str:
    """Generate insight from success patterns."""
    if not patterns:
        return "Brak wzorców do analizy"

    high_confidence = [p for p in patterns if p.get("confidence") == "high"]

    insights = []

    if high_confidence:
        insights.append(f"{len(high_confidence)} wzorców z wysoką pewnością")

        # Most reliable pattern
        best = max(high_confidence, key=lambda x: x.get("success_rate", 0))
        insights.append(
            f"Najskuteczniejszy: zmiana {best.get('parameter_changed')} "
            f"({best.get('success_rate', 0)*100:.0f}% skuteczności)"
        )

    return " | ".join(insights) if insights else "Potrzeba więcej danych dla dokładnych wzorców"


@tool
def learning_find_similar_geometry(
    volume_mm3: Optional[float] = None,
    wall_thickness_mm: Optional[float] = None,
    flow_length_mm: Optional[float] = None,
    part_weight_g: Optional[float] = None,
    material: Optional[str] = None,
    limit: int = 5
) -> Dict[str, Any]:
    """
    Find projects with similar geometry characteristics.

    Use this tool to find historical projects that have similar geometric
    properties (size, wall thickness, flow length) for parameter recommendations.

    Args:
        volume_mm3: Part volume in cubic mm
        wall_thickness_mm: Average wall thickness in mm
        flow_length_mm: Flow path length in mm
        part_weight_g: Part weight in grams
        material: Material code for filtering (e.g., "PA66_GF30")
        limit: Maximum number of results

    Returns:
        List of similar projects with geometry comparison.

    Example:
        learning_find_similar_geometry(wall_thickness_mm=2.5, flow_length_mm=150, material="PA66")
    """
    import asyncio
    from argus.db.session import get_async_session
    from argus.services.ai_learning.similarity_engine import (
        SimilarityEngine,
        GeometryQuery,
        get_similarity_engine
    )

    async def _find():
        db = await get_async_session()
        try:
            engine = get_similarity_engine()

            # Build geometry query
            material_family = material.split("_")[0] if material else "PP"
            filler_type = None
            filler_pct = None

            if material and "_GF" in material.upper():
                filler_type = "GF"
                try:
                    filler_pct = float(material.upper().split("GF")[1].split("_")[0])
                except ValueError:
                    filler_pct = 30.0

            query = GeometryQuery(
                material_family=material_family,
                wall_thickness_mm=wall_thickness_mm,
                flow_length_mm=flow_length_mm,
                part_weight_g=part_weight_g,
                filler_type=filler_type,
                filler_percent=filler_pct
            )

            similar = await engine.find_similar_projects(
                query=query,
                db=db,
                limit=limit
            )

            if not similar:
                return {
                    "status": "no_data",
                    "message": "Brak projektów o podobnej geometrii",
                    "suggestion": "System wymaga więcej danych historycznych do porównań geometrii"
                }

            # Format results
            results = []
            for sp in similar:
                results.append({
                    "project_id": str(sp.project_id),
                    "part_number": sp.part_number,
                    "part_name": sp.part_name,
                    "material": sp.material,
                    "similarity": {
                        "geometry": round(sp.geometry_similarity * 100, 1),
                        "material": round(sp.material_similarity * 100, 1),
                        "process": round(sp.process_similarity * 100, 1),
                        "combined": round(sp.combined_similarity * 100, 1)
                    },
                    "outcome": sp.outcome,
                    "cpk": sp.cpk_achieved,
                    "differences": sp.differences
                })

            return {
                "status": "success",
                "query_params": {
                    "wall_thickness_mm": wall_thickness_mm,
                    "flow_length_mm": flow_length_mm,
                    "part_weight_g": part_weight_g,
                    "material": material
                },
                "similar_projects": results,
                "best_match_similarity": results[0]["similarity"]["combined"] if results else 0
            }

        finally:
            await db.close()

    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(asyncio.run, _find())
                return future.result()
        else:
            return loop.run_until_complete(_find())
    except Exception as e:
        return {
            "status": "error",
            "message": f"Błąd podczas wyszukiwania geometrii: {str(e)}"
        }


@tool
def learning_get_recommendations_with_fallback(
    material: str,
    wall_thickness_mm: float,
    flow_length_mm: Optional[float] = None,
    current_defects: Optional[str] = None
) -> Dict[str, Any]:
    """
    Get parameter recommendations from historical data with theoretical fallback.

    This is the main recommendation tool that:
    1. First searches for similar historical projects
    2. If found - generates recommendations from real data
    3. If not found - falls back to theoretical knowledge (books, standards)

    Args:
        material: Material code (e.g., "PA66_GF30", "ABS", "PP")
        wall_thickness_mm: Wall thickness in mm
        flow_length_mm: Optional flow length for better matching
        current_defects: Optional comma-separated list of current defects

    Returns:
        Parameter recommendations with source (historical vs theoretical).

    Example:
        learning_get_recommendations_with_fallback("PA66_GF30", 2.5, 150, "sink_marks")
    """
    import asyncio
    from argus.db.session import get_async_session
    from argus.services.ai_learning.similarity_engine import (
        SimilarityEngine,
        GeometryQuery,
        get_similarity_engine
    )
    from argus.calculations.startup_parameters import get_startup_parameters

    async def _get_recommendations():
        db = await get_async_session()
        try:
            engine = get_similarity_engine()

            # Parse material
            material_family = material.split("_")[0] if material else "PP"
            filler_type = None
            filler_pct = None

            if material and "_GF" in material.upper():
                filler_type = "GF"
                try:
                    filler_pct = float(material.upper().split("GF")[1].split("_")[0])
                except ValueError:
                    filler_pct = 30.0

            query = GeometryQuery(
                material_family=material_family,
                wall_thickness_mm=wall_thickness_mm,
                flow_length_mm=flow_length_mm,
                filler_type=filler_type,
                filler_percent=filler_pct
            )

            # Find similar projects
            similar = await engine.find_similar_projects(
                query=query,
                db=db,
                limit=5
            )

            if similar and similar[0].combined_similarity >= 0.5:
                # We have good matches - use historical data
                recommendations = await engine.generate_recommendations(
                    query=query,
                    similar_projects=similar,
                    db=db
                )

                return {
                    "status": "success",
                    "source": "historical",
                    "confidence": recommendations.overall_confidence,
                    "based_on_projects": len(similar),
                    "best_match_similarity": round(similar[0].combined_similarity * 100, 1),
                    "recommendations": {
                        "barrel_temperatures": recommendations.barrel_temperatures,
                        "mold_temperature": recommendations.mold_temperature,
                        "injection_pressure": {
                            "value": recommendations.injection_pressure.recommended_value,
                            "unit": "bar",
                            "range": [recommendations.injection_pressure.min_value,
                                       recommendations.injection_pressure.max_value]
                        } if recommendations.injection_pressure else None,
                        "holding_pressure": {
                            "value": recommendations.holding_pressure.recommended_value,
                            "unit": "bar",
                            "range": [recommendations.holding_pressure.min_value,
                                       recommendations.holding_pressure.max_value]
                        } if recommendations.holding_pressure else None,
                        "cooling_time": {
                            "value": recommendations.cooling_time.recommended_value,
                            "unit": "s",
                            "range": [recommendations.cooling_time.min_value,
                                       recommendations.cooling_time.max_value]
                        } if recommendations.cooling_time else None,
                    },
                    "warnings": recommendations.warnings,
                    "similar_projects": [
                        {
                            "part": s.part_name,
                            "material": s.material,
                            "similarity": round(s.combined_similarity * 100, 1),
                            "outcome": s.outcome
                        }
                        for s in similar[:3]
                    ]
                }
            else:
                # No good matches - fallback to theoretical knowledge
                try:
                    theoretical = get_startup_parameters(material, wall_thickness_mm)

                    return {
                        "status": "success",
                        "source": "theoretical",
                        "confidence": 0.6,  # Lower confidence for theoretical
                        "message": "Brak podobnych projektów historycznych - rekomendacje oparte na wiedzy teoretycznej",
                        "recommendations": {
                            "barrel_temperatures": theoretical.get("temperatures", {}).get("barrel_zones", []),
                            "mold_temperature": theoretical.get("temperatures", {}).get("mold_c"),
                            "injection_speed": theoretical.get("injection", {}).get("speed_range"),
                            "holding_pressure": theoretical.get("holding", {}),
                            "cooling_time": theoretical.get("timing", {}).get("cooling_s"),
                            "cycle_time": theoretical.get("timing", {}).get("cycle_s"),
                        },
                        "warnings": [
                            "Parametry oparte na wiedzy teoretycznej - wymagają walidacji",
                            f"Materiał: {material}, grubość ścianki: {wall_thickness_mm}mm"
                        ]
                    }
                except Exception as e:
                    return {
                        "status": "partial",
                        "source": "theoretical",
                        "confidence": 0.4,
                        "message": f"Ograniczone dane teoretyczne dla {material}",
                        "error": str(e)
                    }

        finally:
            await db.close()

    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(asyncio.run, _get_recommendations())
                return future.result()
        else:
            return loop.run_until_complete(_get_recommendations())
    except Exception as e:
        return {
            "status": "error",
            "message": f"Błąd podczas generowania rekomendacji: {str(e)}"
        }


# =============================================================================
# TOOL EXPORTS
# =============================================================================

LEARNING_TOOLS = [
    learning_find_similar_projects,
    learning_get_successful_solutions,
    learning_suggest_parameters,
    learning_compare_parameters,
    learning_get_success_patterns,
    learning_get_mold_history,
    learning_find_similar_geometry,
    learning_get_recommendations_with_fallback,
]
