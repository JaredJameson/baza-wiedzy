"""
Project Onboarding Tools.

LangChain tools for new project onboarding - analyzing documentation,
finding similar projects, and generating parameter recommendations.
"""

from typing import Optional, Dict, Any, List
from langchain_core.tools import tool


# =============================================================================
# TOOLS
# =============================================================================

@tool
def onboarding_analyze_project(
    project_name: str,
    part_number: str,
    material_id: Optional[str] = None,
    wall_thickness_mm: Optional[float] = None,
    flow_length_mm: Optional[float] = None,
    volume_mm3: Optional[float] = None,
    notes: Optional[str] = None
) -> Dict[str, Any]:
    """
    Perform comprehensive analysis for a new project.

    Use this tool when starting a new project to get full analysis including:
    - Similar project matching from historical database
    - Parameter recommendations based on material and geometry
    - Risk assessment and warnings
    - Suggested startup parameters

    Args:
        project_name: Name of the new project
        part_number: Part number identifier
        material_id: Material code (e.g., "PA66_GF30", "ABS", "PP")
        wall_thickness_mm: Average wall thickness in mm
        flow_length_mm: Flow path length in mm
        volume_mm3: Part volume in cubic mm
        notes: Additional notes about the project

    Returns:
        Comprehensive analysis with similar projects, recommendations, and warnings.

    Example:
        onboarding_analyze_project("Housing Project", "PN-001", "PA66_GF30", 2.5, 150)
    """
    import asyncio
    from argus.db.session import get_async_session
    from argus.services.ai_learning.knowledge_repository import (
        KnowledgeRepository,
        get_knowledge_repository
    )

    async def _analyze():
        db = await get_async_session()
        try:
            repository = get_knowledge_repository()

            result = await repository.analyze_new_project(
                project_name=project_name,
                part_number=part_number,
                material_id=material_id,
                wall_thickness_mm=wall_thickness_mm,
                flow_length_mm=flow_length_mm,
                volume_mm3=volume_mm3,
                notes=notes,
                db=db
            )

            return {
                "status": "success",
                "project_analysis": {
                    "project_name": project_name,
                    "part_number": part_number,
                    "material": material_id,
                    "geometry": {
                        "wall_thickness_mm": wall_thickness_mm,
                        "flow_length_mm": flow_length_mm,
                        "volume_mm3": volume_mm3
                    }
                },
                "similar_projects_found": len(result.similar_projects) if result.similar_projects else 0,
                "similar_projects": [
                    {
                        "part_number": sp.part_number,
                        "part_name": sp.part_name,
                        "material": sp.material,
                        "similarity": round(sp.combined_similarity * 100, 1),
                        "outcome": sp.outcome
                    }
                    for sp in (result.similar_projects or [])[:5]
                ],
                "recommendations": {
                    "confidence": result.recommendations.overall_confidence if result.recommendations else 0,
                    "barrel_temperatures": result.recommendations.barrel_temperatures if result.recommendations else None,
                    "mold_temperature": result.recommendations.mold_temperature if result.recommendations else None,
                    "parameters": {
                        "injection_pressure": result.recommendations.injection_pressure.recommended_value if result.recommendations and result.recommendations.injection_pressure else None,
                        "holding_pressure": result.recommendations.holding_pressure.recommended_value if result.recommendations and result.recommendations.holding_pressure else None,
                        "cooling_time": result.recommendations.cooling_time.recommended_value if result.recommendations and result.recommendations.cooling_time else None,
                    } if result.recommendations else None,
                    "warnings": result.recommendations.warnings if result.recommendations else []
                },
                "source": result.source,
                "confidence": result.confidence,
                "warnings": result.warnings
            }

        except Exception as e:
            return {
                "status": "error",
                "message": f"Błąd podczas analizy projektu: {str(e)}",
                "project_name": project_name,
                "part_number": part_number
            }
        finally:
            await db.close()

    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(asyncio.run, _analyze())
                return future.result()
        else:
            return loop.run_until_complete(_analyze())
    except Exception as e:
        return {
            "status": "error",
            "message": f"Błąd podczas analizy projektu: {str(e)}"
        }


@tool
def onboarding_find_similar_projects(
    material_id: Optional[str] = None,
    wall_thickness_mm: Optional[float] = None,
    flow_length_mm: Optional[float] = None,
    volume_mm3: Optional[float] = None,
    min_similarity: float = 0.5,
    limit: int = 5
) -> Dict[str, Any]:
    """
    Find similar projects in the knowledge repository.

    Use this tool to find historical projects with similar characteristics
    to get insights about successful parameters and common issues.

    Args:
        material_id: Material code (e.g., "PA66_GF30", "ABS", "PP")
        wall_thickness_mm: Average wall thickness in mm
        flow_length_mm: Flow path length in mm
        volume_mm3: Part volume in cubic mm
        min_similarity: Minimum similarity score (0.0-1.0, default 0.5)
        limit: Maximum number of results (default 5)

    Returns:
        List of similar projects with similarity scores and outcomes.

    Example:
        onboarding_find_similar_projects("PA66_GF30", 2.5, 150, min_similarity=0.6)
    """
    import asyncio
    from argus.db.session import get_async_session
    from argus.services.ai_learning.knowledge_repository import get_knowledge_repository
    from argus.services.ai_learning.similarity_engine import GeometryQuery

    async def _find():
        db = await get_async_session()
        try:
            repository = get_knowledge_repository()

            # Parse material info
            material_family = material_id.split("_")[0] if material_id else None
            filler_type = None
            filler_pct = None

            if material_id and "_GF" in material_id.upper():
                filler_type = "GF"
                try:
                    filler_pct = float(material_id.upper().split("GF")[1].split("_")[0])
                except ValueError:
                    filler_pct = 30.0

            # Build geometry query
            query = GeometryQuery(
                material_family=material_family or "PP",
                wall_thickness_mm=wall_thickness_mm,
                flow_length_mm=flow_length_mm,
                filler_type=filler_type,
                filler_percent=filler_pct
            )

            similar = await repository.find_similar_projects(
                query=query,
                db=db,
                min_similarity=min_similarity,
                limit=limit
            )

            if not similar:
                return {
                    "status": "no_data",
                    "message": "Brak podobnych projektów w bazie wiedzy",
                    "query": {
                        "material": material_id,
                        "wall_thickness_mm": wall_thickness_mm,
                        "flow_length_mm": flow_length_mm
                    },
                    "suggestion": "To może być pierwszy projekt z takimi parametrami. Zalecane użycie parametrów teoretycznych."
                }

            return {
                "status": "success",
                "found_projects": len(similar),
                "query": {
                    "material": material_id,
                    "wall_thickness_mm": wall_thickness_mm,
                    "flow_length_mm": flow_length_mm
                },
                "projects": [
                    {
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
                    }
                    for sp in similar
                ],
                "insights": _generate_similarity_insights(similar)
            }

        except Exception as e:
            return {
                "status": "error",
                "message": f"Błąd podczas wyszukiwania: {str(e)}"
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
            "message": f"Błąd podczas wyszukiwania: {str(e)}"
        }


@tool
def onboarding_get_project_details(
    project_id: str
) -> Dict[str, Any]:
    """
    Get detailed information about a specific project from the repository.

    Use this tool to get complete details about a historical project,
    including all parameters, outcomes, and lessons learned.

    Args:
        project_id: UUID of the project to retrieve

    Returns:
        Full project details including parameters and outcomes.

    Example:
        onboarding_get_project_details("123e4567-e89b-12d3-a456-426614174000")
    """
    import asyncio
    from uuid import UUID
    from argus.db.session import get_async_session
    from argus.services.ai_learning.knowledge_repository import get_knowledge_repository

    async def _get_details():
        db = await get_async_session()
        try:
            repository = get_knowledge_repository()

            project = await repository.get_project_details(
                project_id=UUID(project_id),
                db=db
            )

            if not project:
                return {
                    "status": "not_found",
                    "message": f"Projekt {project_id} nie został znaleziony",
                    "project_id": project_id
                }

            return {
                "status": "success",
                "project": {
                    "id": str(project.id),
                    "project_name": project.project_name,
                    "part_number": project.part_number,
                    "material_id": project.material_id,
                    "geometry": project.geometry_features,
                    "process_parameters": project.process_parameters,
                    "material_datasheet": project.material_datasheet,
                    "outcome": project.outcome,
                    "notes": project.notes,
                    "created_at": project.created_at.isoformat() if project.created_at else None
                }
            }

        except ValueError as e:
            return {
                "status": "error",
                "message": f"Nieprawidłowy format ID: {str(e)}",
                "project_id": project_id
            }
        except Exception as e:
            return {
                "status": "error",
                "message": f"Błąd podczas pobierania szczegółów: {str(e)}",
                "project_id": project_id
            }
        finally:
            await db.close()

    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(asyncio.run, _get_details())
                return future.result()
        else:
            return loop.run_until_complete(_get_details())
    except Exception as e:
        return {
            "status": "error",
            "message": f"Błąd podczas pobierania szczegółów: {str(e)}"
        }


@tool
def onboarding_generate_recommendations(
    material_id: str,
    wall_thickness_mm: float,
    flow_length_mm: Optional[float] = None,
    volume_mm3: Optional[float] = None,
    target_defects: Optional[str] = None
) -> Dict[str, Any]:
    """
    Generate parameter recommendations for a new project.

    Use this tool to get AI-generated parameter recommendations based on
    historical data and material properties.

    Args:
        material_id: Material code (e.g., "PA66_GF30", "ABS", "PP")
        wall_thickness_mm: Average wall thickness in mm
        flow_length_mm: Flow path length in mm
        volume_mm3: Part volume in cubic mm
        target_defects: Comma-separated defects to avoid (e.g., "sink_marks,warpage")

    Returns:
        Parameter recommendations with confidence levels and ranges.

    Example:
        onboarding_generate_recommendations("PA66_GF30", 2.5, 150, target_defects="sink_marks")
    """
    import asyncio
    from argus.db.session import get_async_session
    from argus.services.ai_learning.knowledge_repository import get_knowledge_repository
    from argus.services.ai_learning.similarity_engine import GeometryQuery
    from argus.calculations.startup_parameters import get_startup_parameters

    async def _generate():
        db = await get_async_session()
        try:
            repository = get_knowledge_repository()

            # Parse defects
            defects = None
            if target_defects:
                defects = [d.strip() for d in target_defects.split(",")]

            # Parse material info
            material_family = material_id.split("_")[0] if material_id else "PP"
            filler_type = None
            filler_pct = None

            if material_id and "_GF" in material_id.upper():
                filler_type = "GF"
                try:
                    filler_pct = float(material_id.upper().split("GF")[1].split("_")[0])
                except ValueError:
                    filler_pct = 30.0

            # Build query
            query = GeometryQuery(
                material_family=material_family,
                wall_thickness_mm=wall_thickness_mm,
                flow_length_mm=flow_length_mm,
                filler_type=filler_type,
                filler_percent=filler_pct
            )

            # Try to get recommendations from repository
            recommendations = await repository.generate_recommendations(
                query=query,
                db=db,
                target_defects=defects
            )

            if recommendations and recommendations.overall_confidence >= 0.5:
                return {
                    "status": "success",
                    "source": "historical",
                    "confidence": recommendations.overall_confidence,
                    "material": material_id,
                    "recommendations": {
                        "barrel_temperatures": recommendations.barrel_temperatures,
                        "mold_temperature": recommendations.mold_temperature,
                        "injection_pressure": {
                            "value": recommendations.injection_pressure.recommended_value,
                            "unit": "bar",
                            "range": [recommendations.injection_pressure.min_value,
                                      recommendations.injection_pressure.max_value],
                            "confidence": recommendations.injection_pressure.confidence
                        } if recommendations.injection_pressure else None,
                        "holding_pressure": {
                            "value": recommendations.holding_pressure.recommended_value,
                            "unit": "bar",
                            "range": [recommendations.holding_pressure.min_value,
                                      recommendations.holding_pressure.max_value],
                            "confidence": recommendations.holding_pressure.confidence
                        } if recommendations.holding_pressure else None,
                        "cooling_time": {
                            "value": recommendations.cooling_time.recommended_value,
                            "unit": "s",
                            "range": [recommendations.cooling_time.min_value,
                                      recommendations.cooling_time.max_value],
                            "confidence": recommendations.cooling_time.confidence
                        } if recommendations.cooling_time else None,
                        "injection_speed": {
                            "value": recommendations.injection_speed.recommended_value,
                            "unit": "mm/s",
                            "range": [recommendations.injection_speed.min_value,
                                      recommendations.injection_speed.max_value],
                            "confidence": recommendations.injection_speed.confidence
                        } if recommendations.injection_speed else None,
                    },
                    "warnings": recommendations.warnings,
                    "based_on_projects": recommendations.based_on_count if hasattr(recommendations, 'based_on_count') else 0
                }
            else:
                # Fallback to theoretical parameters
                try:
                    theoretical = get_startup_parameters(material_id, wall_thickness_mm)

                    return {
                        "status": "success",
                        "source": "theoretical",
                        "confidence": 0.6,
                        "material": material_id,
                        "message": "Brak wystarczających danych historycznych - używam parametrów teoretycznych",
                        "recommendations": {
                            "barrel_temperatures": theoretical.get("temperatures", {}).get("barrel_zones", []),
                            "mold_temperature": theoretical.get("temperatures", {}).get("mold_c"),
                            "melt_temperature": theoretical.get("temperatures", {}).get("melt_c"),
                            "injection_speed_range": theoretical.get("injection", {}).get("speed_range"),
                            "holding_pressure": theoretical.get("holding", {}),
                            "cooling_time": theoretical.get("timing", {}).get("cooling_s"),
                            "cycle_time": theoretical.get("timing", {}).get("cycle_s"),
                        },
                        "warnings": [
                            "Parametry oparte na wiedzy teoretycznej - wymagają walidacji eksperymentalnej",
                            f"Materiał: {material_id}, grubość ścianki: {wall_thickness_mm}mm"
                        ]
                    }
                except Exception as e:
                    return {
                        "status": "partial",
                        "source": "theoretical",
                        "confidence": 0.4,
                        "message": f"Ograniczone dane dla materiału {material_id}",
                        "error": str(e)
                    }

        except Exception as e:
            return {
                "status": "error",
                "message": f"Błąd podczas generowania rekomendacji: {str(e)}"
            }
        finally:
            await db.close()

    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(asyncio.run, _generate())
                return future.result()
        else:
            return loop.run_until_complete(_generate())
    except Exception as e:
        return {
            "status": "error",
            "message": f"Błąd podczas generowania rekomendacji: {str(e)}"
        }


@tool
def onboarding_save_project(
    project_name: str,
    part_number: str,
    material_id: Optional[str] = None,
    wall_thickness_mm: Optional[float] = None,
    flow_length_mm: Optional[float] = None,
    volume_mm3: Optional[float] = None,
    process_parameters: Optional[str] = None,
    notes: Optional[str] = None
) -> Dict[str, Any]:
    """
    Save a new project to the knowledge repository.

    Use this tool to save project data for future reference and similarity matching.
    The data will be used to improve recommendations for similar future projects.

    Args:
        project_name: Name of the project
        part_number: Part number identifier
        material_id: Material code (e.g., "PA66_GF30", "ABS", "PP")
        wall_thickness_mm: Average wall thickness in mm
        flow_length_mm: Flow path length in mm
        volume_mm3: Part volume in cubic mm
        process_parameters: JSON string with process parameters
        notes: Additional notes about the project

    Returns:
        Confirmation with project ID and status.

    Example:
        onboarding_save_project("Housing", "PN-001", "PA66_GF30", 2.5, 150)
    """
    import asyncio
    import json
    from argus.db.session import get_async_session
    from argus.services.ai_learning.knowledge_repository import get_knowledge_repository

    async def _save():
        db = await get_async_session()
        try:
            repository = get_knowledge_repository()

            # Parse process parameters if provided
            params = None
            if process_parameters:
                try:
                    params = json.loads(process_parameters)
                except json.JSONDecodeError:
                    return {
                        "status": "error",
                        "message": "Nieprawidłowy format parametrów procesu (wymagany JSON)"
                    }

            project = await repository.save_project(
                project_name=project_name,
                part_number=part_number,
                material_id=material_id,
                wall_thickness_mm=wall_thickness_mm,
                flow_length_mm=flow_length_mm,
                volume_mm3=volume_mm3,
                process_parameters=params,
                notes=notes,
                db=db
            )

            return {
                "status": "success",
                "message": f"Projekt '{project_name}' zapisany pomyślnie",
                "project_id": str(project.id),
                "part_number": part_number,
                "saved_data": {
                    "material": material_id,
                    "wall_thickness_mm": wall_thickness_mm,
                    "flow_length_mm": flow_length_mm,
                    "volume_mm3": volume_mm3,
                    "has_parameters": params is not None
                }
            }

        except Exception as e:
            return {
                "status": "error",
                "message": f"Błąd podczas zapisywania projektu: {str(e)}"
            }
        finally:
            await db.close()

    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(asyncio.run, _save())
                return future.result()
        else:
            return loop.run_until_complete(_save())
    except Exception as e:
        return {
            "status": "error",
            "message": f"Błąd podczas zapisywania projektu: {str(e)}"
        }


@tool
def onboarding_update_outcome(
    project_id: str,
    outcome: str,
    success_rate: Optional[float] = None,
    cycle_time_s: Optional[float] = None,
    defects_resolved: Optional[str] = None,
    notes: Optional[str] = None
) -> Dict[str, Any]:
    """
    Update the outcome of a project in the knowledge repository.

    Use this tool after completing a project to record the results.
    This data improves future recommendations.

    Args:
        project_id: UUID of the project to update
        outcome: Outcome status (SUCCESS, PARTIAL, FAILED, OPTIMIZED)
        success_rate: Final quality success rate (0.0-1.0)
        cycle_time_s: Achieved cycle time in seconds
        defects_resolved: Comma-separated list of defects that were resolved
        notes: Additional notes about the outcome

    Returns:
        Confirmation of the update.

    Example:
        onboarding_update_outcome("123...", "SUCCESS", 0.95, 28.5, "sink_marks,warpage")
    """
    import asyncio
    from uuid import UUID
    from argus.db.session import get_async_session
    from argus.services.ai_learning.knowledge_repository import (
        get_knowledge_repository,
        ProjectOutcome
    )

    async def _update():
        db = await get_async_session()
        try:
            repository = get_knowledge_repository()

            # Parse outcome
            try:
                outcome_enum = ProjectOutcome(outcome.upper())
            except ValueError:
                return {
                    "status": "error",
                    "message": f"Nieprawidłowy outcome: {outcome}. Dozwolone: SUCCESS, PARTIAL, FAILED, OPTIMIZED"
                }

            # Parse defects
            defects = None
            if defects_resolved:
                defects = [d.strip() for d in defects_resolved.split(",")]

            result = await repository.update_project_outcome(
                project_id=UUID(project_id),
                outcome=outcome_enum,
                success_rate=success_rate,
                cycle_time_s=cycle_time_s,
                defects_resolved=defects,
                notes=notes,
                db=db
            )

            return {
                "status": "success",
                "message": f"Wynik projektu zaktualizowany: {outcome}",
                "project_id": project_id,
                "outcome": outcome,
                "success_rate": success_rate,
                "cycle_time_s": cycle_time_s
            }

        except ValueError as e:
            return {
                "status": "error",
                "message": f"Nieprawidłowy format ID: {str(e)}"
            }
        except Exception as e:
            return {
                "status": "error",
                "message": f"Błąd podczas aktualizacji: {str(e)}"
            }
        finally:
            await db.close()

    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(asyncio.run, _update())
                return future.result()
        else:
            return loop.run_until_complete(_update())
    except Exception as e:
        return {
            "status": "error",
            "message": f"Błąd podczas aktualizacji: {str(e)}"
        }


@tool
def onboarding_get_repository_stats() -> Dict[str, Any]:
    """
    Get statistics about the knowledge repository.

    Use this tool to understand the current state of the knowledge base,
    including number of projects, materials covered, and success rates.

    Returns:
        Repository statistics including project counts and success rates.

    Example:
        onboarding_get_repository_stats()
    """
    import asyncio
    from argus.db.session import get_async_session
    from argus.services.ai_learning.knowledge_repository import get_knowledge_repository

    async def _get_stats():
        db = await get_async_session()
        try:
            repository = get_knowledge_repository()

            stats = await repository.get_repository_stats(db=db)

            return {
                "status": "success",
                "statistics": stats
            }

        except Exception as e:
            return {
                "status": "error",
                "message": f"Błąd podczas pobierania statystyk: {str(e)}"
            }
        finally:
            await db.close()

    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(asyncio.run, _get_stats())
                return future.result()
        else:
            return loop.run_until_complete(_get_stats())
    except Exception as e:
        return {
            "status": "error",
            "message": f"Błąd podczas pobierania statystyk: {str(e)}"
        }


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def _generate_similarity_insights(similar_projects: list) -> Dict[str, Any]:
    """Generate insights from similar projects."""
    if not similar_projects:
        return {"message": "Brak danych do analizy"}

    insights = {
        "total_found": len(similar_projects),
        "high_similarity_count": 0,
        "success_rate": 0.0,
        "common_issues": [],
        "recommended_approach": ""
    }

    # Count high similarity matches
    high_sim = [p for p in similar_projects if p.combined_similarity >= 0.7]
    insights["high_similarity_count"] = len(high_sim)

    # Calculate success rate
    successful = [p for p in similar_projects if p.outcome in ["SUCCESS", "OPTIMIZED"]]
    if similar_projects:
        insights["success_rate"] = round(len(successful) / len(similar_projects) * 100, 1)

    # Generate recommendation
    if insights["high_similarity_count"] >= 2 and insights["success_rate"] >= 80:
        insights["recommended_approach"] = (
            "Wysoka zgodność z udanymi projektami. "
            "Zalecam wykorzystanie parametrów z najbardziej podobnego projektu jako punktu wyjścia."
        )
    elif insights["success_rate"] >= 50:
        insights["recommended_approach"] = (
            "Umiarkowana zgodność. "
            "Parametry mogą wymagać dostosowania - zalecam ostrożne podejście z walidacją."
        )
    else:
        insights["recommended_approach"] = (
            "Niska zgodność lub wysokie ryzyko. "
            "Zalecam użycie parametrów teoretycznych i przeprowadzenie pełnego procesu optymalizacji."
        )

    return insights


# =============================================================================
# TOOL EXPORTS
# =============================================================================

ONBOARDING_TOOLS = [
    onboarding_analyze_project,
    onboarding_find_similar_projects,
    onboarding_get_project_details,
    onboarding_generate_recommendations,
    onboarding_save_project,
    onboarding_update_outcome,
    onboarding_get_repository_stats,
]
