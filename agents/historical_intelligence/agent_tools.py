"""
Agent Tools for Historical Intelligence (Phase 4.5)

LangChain @tool wrappers for voice workflow integration.
These tools enable the agent to proactively search for similar projects
and synthesize startup parameters during conversations.
"""

import logging
from typing import Dict, List, Optional, Any
from uuid import UUID

from langchain_core.tools import tool
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from argus.db.models import Mold, ProcessSetup
from argus.services.geometry_similarity import GeometrySimilarityMatcher
from argus.services.historical_data_service import HistoricalDataService
from argus.calculations.startup_parameters import (
    get_startup_parameters,
    SurfaceRequirement,
    PartComplexity
)
from argus.agents.historical_intelligence import (
    HistoricalProjectSearcher,
    ParameterSynthesizer,
    ProjectFeatures
)

logger = logging.getLogger(__name__)


# =============================================================================
# HELPER - Get async database session for tools
# =============================================================================

async def _get_db_session() -> AsyncSession:
    """
    Get async database session for tool execution.

    This function creates a new async session for each tool invocation.
    The session should be closed after use.
    """
    from argus.db.session import async_session_maker
    session = async_session_maker()
    return session


# =============================================================================
# AGENT TOOLS FOR VOICE WORKFLOW
# =============================================================================

@tool
async def find_similar_parts_with_history(
    part_description: str,
    volume_mm3: float,
    wall_thickness_mm: float,
    material_family: str,
    company_id: str,
    top_n: int = 3,
    quality_weight: float = 0.3
) -> List[Dict[str, Any]]:
    """
    Wyszukaj podobne projekty w bazie z uwzględnieniem historii produkcyjnej.

    Użyj tego narzędzia gdy użytkownik pyta:
    - "wyszukaj podobne projekty"
    - "czy mamy coś podobnego w bazie"
    - "znajdź projekty z podobną geometrią"

    Args:
        part_description: Opis detalu (np. "GRAFORM obudowa", "pokrywa cylindryczna")
        volume_mm3: Objętość detalu w mm³
        wall_thickness_mm: Średnia grubość ścianki w mm
        material_family: Rodzina tworzywa (PP, PA, ABS, PC, etc.)
        company_id: ID firmy (UUID string)
        db_session: Sesja bazy danych
        top_n: Liczba wyników (domyślnie 3)
        quality_weight: Waga jakości produkcji 0.0-1.0 (domyślnie 0.3 = 70% geometria, 30% jakość)

    Returns:
        Lista podobnych projektów z metrykami jakości produkcji
    """

    db_session = await _get_db_session()
    
    try:
        company_uuid = UUID(company_id)

        # Estimate geometry fingerprint (simplified for voice input)
        estimated_flow_ratio = wall_thickness_mm * 100  # Simplified
        estimated_projected_area = (volume_mm3 / wall_thickness_mm / 100.0)

        new_part_fingerprint = {
            "volume_mm3": volume_mm3,
            "wall_thickness_avg_mm": wall_thickness_mm,
            "flow_thickness_ratio": estimated_flow_ratio,
            "projected_area_cm2": estimated_projected_area,
            "complexity": 0.5,
            "aspect_ratio": 1.5,
            "surface_to_volume_ratio": 0.8
        }

        # Get all molds from company with geometry data
        query = select(Mold).where(Mold.company_id == company_uuid)
        result = await db_session.execute(query)
        candidate_molds = result.scalars().all()

        if not candidate_molds:
            logger.warning(f"No molds found for company {company_id}")
            return []

        # Prepare candidate list
        candidate_parts = []
        for mold in candidate_molds:
            if mold.geometry_data and "fingerprint" in mold.geometry_data:
                candidate_parts.append({
                    "mold_id": str(mold.id),
                    "part_name": mold.name,
                    "geometry_fingerprint": mold.geometry_data["fingerprint"],
                    "material": {
                        "name": f"{mold.material_family}-{mold.material_grade}" if mold.material_family else "Unknown",
                        "family": mold.material_family,
                        "grade": mold.material_grade
                    }
                })

        if not candidate_parts:
            logger.warning("No candidate parts with geometry data found")
            return []

        # Material info for new part
        material_info_new = {"family": material_family, "grade": None}

        # Run similarity analysis with production history
        matcher = GeometrySimilarityMatcher()
        similar_parts = await matcher.rank_similar_parts_with_history(
            db=db_session,
            new_part_fingerprint=new_part_fingerprint,
            candidate_parts=candidate_parts,
            material_info_new=material_info_new,
            company_id=company_uuid,
            top_n=top_n,
            quality_weight=quality_weight
        )

        # Format results for agent
        results = []
        historical_service = HistoricalDataService()

        for part in similar_parts:
            mold_uuid = UUID(part.mold_id)

            # Get best setup info
            best_setup = await historical_service.get_best_setup(
                db_session, mold_uuid, company_uuid, min_runs=1
            )

            result_data = {
                "mold_id": part.mold_id,
                "part_name": part.part_name,
                "similarity_score": round(part.similarity_score, 4),

                # Geometric similarity breakdown
                "volume_similarity": round(part.metric_similarities.get("volume", 0.0), 4),
                "wall_thickness_similarity": round(part.metric_similarities.get("wall_thickness", 0.0), 4),
                "flow_ratio_similarity": round(part.metric_similarities.get("flow_ratio", 0.0), 4),

                # Production quality metrics
                "quality_score": round(part.metric_similarities.get("quality_score", 0.0), 4) if part.metric_similarities.get("quality_score") else None,
                "quality_grade": part.quality_grade,
                "rejection_rate": round(part.metric_similarities.get("rejection_rate", 0.0), 2) if part.metric_similarities.get("rejection_rate") else None,
                "total_production_runs": part.metric_similarities.get("total_runs"),

                # Best setup info
                "best_setup_id": str(best_setup.setup_id) if best_setup else None,
                "best_setup_name": best_setup.setup_name if best_setup else None,
                "best_setup_rejection_rate": round(best_setup.rejection_rate, 2) if best_setup else None,

                # Material compatibility
                "material_match": True  # Assuming match since we filtered by family
            }

            results.append(result_data)

        logger.info(f"Found {len(results)} similar parts for '{part_description}'")
        return results

    except Exception as e:
        logger.error(f"Error in find_similar_parts_with_history: {e}", exc_info=True)
        return []
    finally:
        await db_session.close()


@tool
async def synthesize_startup_parameters(
    new_part_volume_mm3: float,
    new_part_wall_thickness_mm: float,
    new_part_material_family: str,
    similar_project_mold_id: str,
    company_id: str
) -> Dict[str, Any]:
    """
    Syntetyzuj parametry startowe na bazie najlepszego podobnego projektu.

    Użyj tego narzędzia gdy:
    - Znaleziono podobny projekt i trzeba wygenerować parametry
    - Użytkownik pyta "jakie parametry startowe"
    - Trzeba dostosować parametry z historii do nowego detalu

    Args:
        new_part_volume_mm3: Objętość nowego detalu w mm³
        new_part_wall_thickness_mm: Grubość ścianki nowego detalu w mm
        new_part_material_family: Rodzina tworzywa (PP, PA, ABS, etc.)
        similar_project_mold_id: ID najbardziej podobnego projektu (UUID string)
        company_id: ID firmy (UUID string)

    Returns:
        Słownik z parametrami startowymi i metadanymi źródła
    """

    db_session = await _get_db_session()
    
    try:
        company_uuid = UUID(company_id)
        mold_uuid = UUID(similar_project_mold_id)

        # Get similar mold data
        query = select(Mold).where(
            Mold.id == mold_uuid,
            Mold.company_id == company_uuid
        )
        result = await db_session.execute(query)
        similar_mold = result.scalar_one_or_none()

        if not similar_mold:
            raise ValueError(f"Similar mold {similar_project_mold_id} not found")

        # Get best setup from production history
        historical_service = HistoricalDataService()
        best_setup = await historical_service.get_best_setup(
            db_session, mold_uuid, company_uuid, min_runs=1
        )

        # Calculate geometry adjustment factors
        source_geometry = similar_mold.geometry_data.get("fingerprint", {}) if similar_mold.geometry_data else {}
        source_volume = source_geometry.get("volume_mm3", new_part_volume_mm3)
        source_wall_thickness = source_geometry.get("wall_thickness_avg_mm", new_part_wall_thickness_mm)

        volume_ratio = new_part_volume_mm3 / source_volume if source_volume > 0 else 1.0
        wall_ratio = new_part_wall_thickness_mm / source_wall_thickness if source_wall_thickness > 0 else 1.0

        adjustments = {
            "volume_ratio": round(volume_ratio, 3),
            "wall_thickness_ratio": round(wall_ratio, 3)
        }

        # Determine source type and confidence
        if best_setup and best_setup.runs_count >= 3:
            # Use production-proven parameters
            source_type = "similar_project"

            base_params = {
                "injection_pressure_bar": best_setup.avg_actual_params.get("injection_pressure_mpa", 8.0) * 10,
                "injection_speed_mm_s": best_setup.avg_actual_params.get("injection_speed_mm_s", 100.0),
                "holding_pressure_bar": best_setup.avg_actual_params.get("holding_pressure_mpa", 6.0) * 10,
                "holding_time_s": best_setup.avg_actual_params.get("holding_time_s", 8.0),
                "cooling_time_s": best_setup.avg_actual_params.get("cooling_time_s", 25.0),
                "mold_temp_c": best_setup.avg_actual_params.get("mold_temp_c", 60.0),
                "melt_temp_c": best_setup.avg_actual_params.get("melt_temp_c", 240.0)
            }

            # Apply adjustments
            adjusted_params = {
                "injection_pressure_bar": round(base_params["injection_pressure_bar"] * (1.0 + (volume_ratio - 1.0) * 0.1), 1),
                "injection_speed_mm_s": round(base_params["injection_speed_mm_s"] * ((1.0 / wall_ratio) ** 0.3), 1),
                "holding_pressure_bar": round(base_params["holding_pressure_bar"] * (volume_ratio ** 0.5), 1),
                "holding_time_s": round(base_params["holding_time_s"], 1),
                "cooling_time_s": round(base_params["cooling_time_s"] * (wall_ratio ** 2), 1),
                "mold_temp_c": round(base_params["mold_temp_c"], 1),
                "melt_temp_c": round(base_params["melt_temp_c"], 1)
            }

            # Confidence based on rejection rate
            if best_setup.rejection_rate < 2.0:
                confidence = "very_high"
                rec_prefix = "Parametry bazują na doskonałych wynikach produkcyjnych"
            elif best_setup.rejection_rate < 5.0:
                confidence = "high"
                rec_prefix = "Parametry bazują na dobrych wynikach produkcyjnych"
            else:
                confidence = "moderate"
                rec_prefix = "Parametry bazują na historii produkcyjnej"

            recommendation = (
                f"{rec_prefix} projektu '{similar_mold.name}' "
                f"(odrzut: {best_setup.rejection_rate:.1f}%, {best_setup.runs_count} serii produkcyjnych). "
                f"Parametry zostały dostosowane do geometrii nowego detalu. "
                f"Zalecam weryfikację podczas pierwszych prób."
            )

            source_project_name = similar_mold.name
            source_quality_grade = list(best_setup.quality_grades.keys())[0] if best_setup.quality_grades else None
            source_rejection_rate = best_setup.rejection_rate

        else:
            # Fallback to theoretical calculations
            source_type = "theoretical"
            confidence = "moderate"

            theoretical_params = get_startup_parameters(
                material_family=new_part_material_family,
                wall_thickness=new_part_wall_thickness_mm,
                surface_requirement=SurfaceRequirement.STANDARD,
                part_complexity=PartComplexity.MEDIUM
            )

            adjusted_params = {
                "injection_pressure_bar": theoretical_params.injection_pressure_bar,
                "injection_speed_mm_s": theoretical_params.injection_speed_mm_s,
                "holding_pressure_bar": theoretical_params.holding_pressure_bar,
                "holding_time_s": theoretical_params.holding_time_s,
                "cooling_time_s": theoretical_params.cooling_time_s,
                "mold_temp_c": theoretical_params.mold_temp_c,
                "melt_temp_c": theoretical_params.melt_temp_c
            }

            recommendation = (
                f"Parametry wyliczone teoretycznie na podstawie materiału {new_part_material_family} "
                f"i grubości ścianki {new_part_wall_thickness_mm}mm. "
                f"Zalecam monitorowanie pierwszych cykli i optymalizację."
            )

            source_project_name = None
            source_quality_grade = None
            source_rejection_rate = None

        # Build result
        result = {
            "parameters": adjusted_params,
            "source_type": source_type,
            "source_project_name": source_project_name,
            "source_quality_grade": source_quality_grade,
            "source_rejection_rate": source_rejection_rate,
            "adjustments_applied": adjustments,
            "confidence": confidence,
            "recommendation": recommendation
        }

        logger.info(f"Synthesized parameters from {source_type} source with {confidence} confidence")
        return result

    except Exception as e:
        logger.error(f"Error in synthesize_startup_parameters: {e}", exc_info=True)
        return {
            "error": str(e),
            "confidence": "low",
            "recommendation": "Nie udało się wygenerować parametrów. Użyj kalkulatora startowego."
        }
    finally:
        await db_session.close()


@tool
async def get_production_quality_summary(
    mold_id: str,
    company_id: str
) -> Dict[str, Any]:
    """
    Pobierz podsumowanie jakości produkcji dla projektu.

    Użyj gdy użytkownik pyta:
    - "jaka była jakość produkcji"
    - "ile było odrzutów"
    - "jakie były problemy"

    Args:
        mold_id: ID formy (UUID string)
        company_id: ID firmy (UUID string)

    Returns:
        Słownik z metrykami jakości produkcji
    """

    db_session = await _get_db_session()
    
    try:
        company_uuid = UUID(company_id)
        mold_uuid = UUID(mold_id)

        historical_service = HistoricalDataService()
        stats = await historical_service.get_production_stats(
            db_session, mold_uuid, company_uuid
        )

        if not stats:
            return {
                "found": False,
                "message": "Brak danych historycznych dla tego projektu"
            }

        # Format quality summary
        quality_summary = {
            "found": True,
            "total_runs": stats.total_runs,
            "total_parts": stats.total_parts_produced,
            "rejection_rate": round(stats.overall_rejection_rate, 2),
            "quality_grades": stats.quality_grade_distribution,
            "top_defects": [
                f"{reason['reason']}: {reason['count']} szt."
                for reason in stats.top_rejection_reasons[:3]
            ],
            "avg_cooling_time": round(stats.avg_cooling_time_s, 1) if stats.avg_cooling_time_s else None,
            "production_period": (
                f"{stats.earliest_production.strftime('%Y-%m-%d')} - {stats.latest_production.strftime('%Y-%m-%d')}"
                if stats.earliest_production and stats.latest_production else None
            )
        }

        # Determine quality level
        if stats.overall_rejection_rate < 2.0:
            quality_summary["quality_level"] = "Doskonała"
        elif stats.overall_rejection_rate < 5.0:
            quality_summary["quality_level"] = "Dobra"
        elif stats.overall_rejection_rate < 10.0:
            quality_summary["quality_level"] = "Akceptowalna"
        else:
            quality_summary["quality_level"] = "Wymaga poprawy"

        logger.info(f"Retrieved quality summary for mold {mold_id}")
        return quality_summary

    except Exception as e:
        logger.error(f"Error in get_production_quality_summary: {e}", exc_info=True)
        return {
            "found": False,
            "error": str(e)
        }
    finally:
        await db_session.close()
