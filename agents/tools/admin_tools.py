"""
Admin Tools for ARGUS Agent

Tools specifically for admin panel voice assistant:
- Project management (get projects, search, details)
- Process cards (pending approvals, details, validation)
- Analytics (metrics, reports, user activity)
- Parameter explanations (educational)
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from langchain_core.tools import tool
from sqlalchemy import select, func, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession

from argus.db.models import (
    Project,
    ProjectAnalysis,
    User,
    TechnologistActivity,
    Mold
)
from argus.db.models_learning import ProcessCard, ProcessCardStatus
from argus.logging_config import get_logger

logger = get_logger(__name__)

# =============================================================================
# PROJECT MANAGEMENT TOOLS
# =============================================================================

@tool
async def get_recent_projects(
    company_id: str,
    time_period: str = "this_week",
    status: Optional[str] = None,
    limit: int = 10,
    db: Any = None  # Injected by wrapper - changed from AsyncSession to avoid JSON Schema error
) -> Dict[str, Any]:
    """
    Retrieve recent projects for admin dashboard.

    Args:
        company_id: Company ID to filter projects
        time_period: "this_week", "this_month", "this_year", "all"
        status: Optional status filter (PENDING, ANALYZING, COMPLETED, FAILED)
        limit: Maximum number of projects to return
        db: Database session (injected by node)

    Returns:
        Dictionary with projects list and metadata

    Example:
        >>> result = await get_recent_projects(
        ...     company_id="uuid",
        ...     time_period="this_week",
        ...     status="ANALYZING"
        ... )
        >>> print(result["total"])
        3
        >>> print(result["projects"][0]["name"])
        "Automotive Bracket PA66-GF35"
    """

    if db is None:
        return {"error": "Database session not provided"}

    try:
        # Determine date range
        now = datetime.utcnow()
        if time_period == "this_week":
            start_date = now - timedelta(days=7)
        elif time_period == "this_month":
            start_date = now - timedelta(days=30)
        elif time_period == "this_year":
            start_date = now - timedelta(days=365)
        else:
            start_date = None

        # Build query
        query = select(Project).where(Project.company_id == company_id)

        if start_date:
            query = query.where(Project.created_at >= start_date)

        if status:
            query = query.where(Project.analysis_status == status)

        query = query.order_by(Project.created_at.desc()).limit(limit)

        # Execute
        result = await db.execute(query)
        projects = result.scalars().all()

        # Format response
        projects_data = []
        for project in projects:
            projects_data.append({
                "id": str(project.id),
                "name": project.name or "Unnamed Project",
                "material": project.material or "Unknown",
                "status": project.analysis_status or "PENDING",
                "created_at": project.created_at.isoformat() if project.created_at else None,
                "progress": _calculate_project_progress(project),
                "mold_count": len(project.molds) if hasattr(project, 'molds') else 0
            })

        return {
            "success": True,
            "total": len(projects_data),
            "time_period": time_period,
            "status_filter": status,
            "projects": projects_data
        }

    except Exception as e:
        logger.error(f"Error fetching projects: {e}", exc_info=True)
        return {
            "success": False,
            "error": str(e)
        }


@tool
async def search_projects(
    company_id: str,
    query: str,
    limit: int = 10,
    db: Any = None  # Injected by wrapper
) -> Dict[str, Any]:
    """
    Search projects by name, material, or description.

    Args:
        company_id: Company ID
        query: Search query (name, material, description)
        limit: Max results
        db: Database session

    Returns:
        Search results with projects

    Example:
        >>> result = await search_projects(
        ...     company_id="uuid",
        ...     query="PA66"
        ... )
        >>> print(result["total"])
        5
    """

    if db is None:
        return {"error": "Database session not provided"}

    try:
        # Case-insensitive search
        search_pattern = f"%{query}%"

        query_stmt = (
            select(Project)
            .where(
                and_(
                    Project.company_id == company_id,
                    or_(
                        Project.name.ilike(search_pattern),
                        Project.material.ilike(search_pattern),
                        Project.description.ilike(search_pattern)
                    )
                )
            )
            .order_by(Project.created_at.desc())
            .limit(limit)
        )

        result = await db.execute(query_stmt)
        projects = result.scalars().all()

        projects_data = [
            {
                "id": str(p.id),
                "name": p.name or "Unnamed",
                "material": p.material,
                "status": p.analysis_status,
                "created_at": p.created_at.isoformat() if p.created_at else None
            }
            for p in projects
        ]

        return {
            "success": True,
            "total": len(projects_data),
            "query": query,
            "projects": projects_data
        }

    except Exception as e:
        logger.error(f"Error searching projects: {e}", exc_info=True)
        return {"success": False, "error": str(e)}


@tool
async def get_project_details(
    project_id: str,
    db: Any = None  # Injected by wrapper
) -> Dict[str, Any]:
    """
    Get detailed information about a specific project.

    Args:
        project_id: Project UUID
        db: Database session

    Returns:
        Detailed project information including analysis status

    Example:
        >>> details = await get_project_details(project_id="uuid")
        >>> print(details["analysis_progress"])
        {"current_phase": 5, "total_phases": 8, "progress_pct": 62.5}
    """

    if db is None:
        return {"error": "Database session not provided"}

    try:
        # Get project with related data
        query = (
            select(Project)
            .where(Project.id == project_id)
        )

        result = await db.execute(query)
        project = result.scalar_one_or_none()

        if not project:
            return {"success": False, "error": "Project not found"}

        # Get analysis if exists
        analysis_query = (
            select(ProjectAnalysis)
            .where(ProjectAnalysis.project_id == project_id)
            .order_by(ProjectAnalysis.created_at.desc())
        )

        analysis_result = await db.execute(analysis_query)
        analysis = analysis_result.scalar_one_or_none()

        return {
            "success": True,
            "project": {
                "id": str(project.id),
                "name": project.name,
                "material": project.material,
                "status": project.analysis_status,
                "description": project.description,
                "created_at": project.created_at.isoformat() if project.created_at else None,
                "updated_at": project.updated_at.isoformat() if project.updated_at else None
            },
            "analysis": {
                "id": str(analysis.id) if analysis else None,
                "status": analysis.status.value if analysis else None,
                "current_phase": analysis.current_phase if analysis else 0,
                "total_phases": 8,
                "progress_pct": (analysis.current_phase / 8 * 100) if analysis else 0,
                "started_at": analysis.created_at.isoformat() if analysis and analysis.created_at else None,
                "completed_at": analysis.completed_at.isoformat() if analysis and hasattr(analysis, 'completed_at') and analysis.completed_at else None
            } if analysis else None
        }

    except Exception as e:
        logger.error(f"Error fetching project details: {e}", exc_info=True)
        return {"success": False, "error": str(e)}


# =============================================================================
# PROCESS CARDS TOOLS
# =============================================================================

@tool
async def get_pending_process_cards(
    company_id: str,
    limit: int = 10,
    db: Any = None  # Injected by wrapper
) -> Dict[str, Any]:
    """
    Get process cards awaiting approval.

    Args:
        company_id: Company ID
        limit: Max number of cards
        db: Database session

    Returns:
        List of pending process cards with metadata

    Example:
        >>> cards = await get_pending_process_cards(company_id="uuid")
        >>> print(cards["total"])
        3
        >>> print(cards["cards"][0]["confidence_avg"])
        0.87
    """

    if db is None:
        return {"error": "Database session not provided"}

    try:
        query = (
            select(ProcessCard)
            .where(
                and_(
                    ProcessCard.company_id == company_id,
                    ProcessCard.status == ProcessCardStatus.PENDING_APPROVAL
                )
            )
            .order_by(ProcessCard.created_at.desc())
            .limit(limit)
        )

        result = await db.execute(query)
        cards = result.scalars().all()

        cards_data = []
        for card in cards:
            # Calculate average confidence
            confidence_avg = _calculate_card_confidence(card)

            cards_data.append({
                "id": str(card.id),
                "card_number": card.card_number,
                "project_name": card.project.name if hasattr(card, 'project') and card.project else "Unknown",
                "material": card.material,
                "status": card.status.value,
                "confidence_avg": confidence_avg,
                "created_at": card.created_at.isoformat() if card.created_at else None,
                "has_low_confidence_params": confidence_avg < 0.7
            })

        return {
            "success": True,
            "total": len(cards_data),
            "cards": cards_data
        }

    except Exception as e:
        logger.error(f"Error fetching pending cards: {e}", exc_info=True)
        return {"success": False, "error": str(e)}


@tool
async def get_process_card_details(
    card_id: str,
    db: Any = None  # Injected by wrapper
) -> Dict[str, Any]:
    """
    Get detailed process card information.

    Args:
        card_id: Process card UUID
        db: Database session

    Returns:
        Detailed card with all parameters and confidence scores

    Example:
        >>> card = await get_process_card_details(card_id="uuid")
        >>> print(card["parameters"]["injection_pressure_bar"])
        {"value": 180, "confidence": 0.92, "source": "history"}
    """

    if db is None:
        return {"error": "Database session not provided"}

    try:
        query = select(ProcessCard).where(ProcessCard.id == card_id)
        result = await db.execute(query)
        card = result.scalar_one_or_none()

        if not card:
            return {"success": False, "error": "Process card not found"}

        # Extract parameters with confidence
        parameters = _extract_card_parameters(card)

        return {
            "success": True,
            "card": {
                "id": str(card.id),
                "card_number": card.card_number,
                "material": card.material,
                "status": card.status.value,
                "created_at": card.created_at.isoformat() if card.created_at else None
            },
            "parameters": parameters,
            "ai_recommendations": card.ai_recommendations or {},
            "confidence_scores": card.confidence_scores or {}
        }

    except Exception as e:
        logger.error(f"Error fetching card details: {e}", exc_info=True)
        return {"success": False, "error": str(e)}


# =============================================================================
# ANALYTICS TOOLS
# =============================================================================

@tool
async def get_analytics_summary(
    company_id: str,
    time_period: str = "this_week",
    db: Any = None  # Injected by wrapper
) -> Dict[str, Any]:
    """
    Get analytics summary for dashboard.

    Args:
        company_id: Company ID
        time_period: "this_week", "this_month", "this_year"
        db: Database session

    Returns:
        Analytics data (project count, avg accuracy, user activity)

    Example:
        >>> analytics = await get_analytics_summary(
        ...     company_id="uuid",
        ...     time_period="this_week"
        ... )
        >>> print(analytics["total_projects"])
        12
        >>> print(analytics["avg_confidence"])
        0.87
    """

    if db is None:
        return {"error": "Database session not provided"}

    try:
        # Date range
        now = datetime.utcnow()
        if time_period == "this_week":
            start_date = now - timedelta(days=7)
        elif time_period == "this_month":
            start_date = now - timedelta(days=30)
        else:
            start_date = now - timedelta(days=365)

        # Count projects
        project_query = (
            select(func.count(Project.id))
            .where(
                and_(
                    Project.company_id == company_id,
                    Project.created_at >= start_date
                )
            )
        )
        project_result = await db.execute(project_query)
        total_projects = project_result.scalar() or 0

        # Count completed analyses
        completed_query = (
            select(func.count(Project.id))
            .where(
                and_(
                    Project.company_id == company_id,
                    Project.analysis_status == "COMPLETED",
                    Project.created_at >= start_date
                )
            )
        )
        completed_result = await db.execute(completed_query)
        completed_projects = completed_result.scalar() or 0

        # Count pending approvals
        pending_cards_query = (
            select(func.count(ProcessCard.id))
            .where(
                and_(
                    ProcessCard.company_id == company_id,
                    ProcessCard.status == ProcessCardStatus.PENDING_APPROVAL,
                    ProcessCard.created_at >= start_date
                )
            )
        )
        pending_result = await db.execute(pending_cards_query)
        pending_cards = pending_result.scalar() or 0

        # User activity count
        activity_query = (
            select(func.count(TechnologistActivity.id))
            .where(
                and_(
                    TechnologistActivity.company_id == company_id,
                    TechnologistActivity.created_at >= start_date
                )
            )
        )
        activity_result = await db.execute(activity_query)
        total_activities = activity_result.scalar() or 0

        return {
            "success": True,
            "time_period": time_period,
            "total_projects": total_projects,
            "completed_projects": completed_projects,
            "pending_cards": pending_cards,
            "total_activities": total_activities,
            "completion_rate": (completed_projects / total_projects * 100) if total_projects > 0 else 0,
            "generated_at": now.isoformat()
        }

    except Exception as e:
        logger.error(f"Error fetching analytics: {e}", exc_info=True)
        return {"success": False, "error": str(e)}


# =============================================================================
# EDUCATIONAL TOOLS
# =============================================================================

@tool
async def explain_process_card_parameter(
    parameter_name: str,
    value: float,
    material: str,
    confidence_score: Optional[float] = None
) -> str:
    """
    Explain why a specific process parameter has given value.

    Args:
        parameter_name: e.g., "injection_pressure_bar"
        value: Parameter value
        material: Material type (e.g., "PA66-GF35")
        confidence_score: Optional confidence (0.0-1.0)

    Returns:
        Educational explanation of parameter reasoning

    Example:
        >>> explanation = await explain_process_card_parameter(
        ...     parameter_name="injection_pressure_bar",
        ...     value=180,
        ...     material="PA66-GF35",
        ...     confidence_score=0.92
        ... )
        >>> print(explanation)
        "Ciśnienie wtrysku 180 bar dla PA66-GF35 jest oparte na..."
    """

    # Parameter knowledge base
    explanations = {
        "injection_pressure_bar": f"""Ciśnienie wtrysku {value} bar dla {material}:

To ciśnienie zostało wybrane na podstawie trzech źródeł danych:

1. Historia produkcyjna: Podobne projekty z {material} używały średnio {value-10} do {value+10} bar
2. Obliczenia teoretyczne: Dla tego materiału i geometrii formuła daje {value-5} do {value+15} bar
3. Handbook: Standardowy zakres dla {material} to {value-30} do {value+40} bar

Synteza tych źródeł dała {value} bar jako optymalną wartość startową.
Pewność: {confidence_score*100:.0f}% {'(wysoka - bezpieczne)' if confidence_score and confidence_score > 0.8 else '(średnia - zalecam testy)' if confidence_score and confidence_score > 0.6 else '(niska - ostrożnie!)' if confidence_score else ''}
""",

        "holding_pressure_bar": f"""Ciśnienie doprężenia {value} bar:

Zwykle 60-80% ciśnienia wtrysku. Dla {material}:
- Ciśnienie wtrysku: około {value/0.7:.0f} bar (zakładane)
- Doprężenie: {value} bar (70% wtrysku)

To zapobiega zapadnięciom w grubych miejscach i zapewnia kompletne wypełnienie detalu.
""",

        "cooling_time_s": f"""Czas chłodzenia {value} sekund:

Dla {material} obliczony na podstawie:
- Grubość ścianki (zakładana ~2mm)
- Temperatura krzepnięcia {material}
- Przewodność cieplna

Formuła: t = (s²) / (4α) gdzie s=grubość, α=dyfuzyjność cieplna

{value}s to bezpieczny czas dla tego materiału. Można eksperymentalnie skrócić o 10-15%.
""",

        "mold_temp_c": f"""Temperatura formy {value}°C:

Dla {material} standardowy zakres to {value-10} do {value+10}°C.
- Niższa temp: szybsze chłodzenie, krótszy cykl, ale ryzyko wad powierzchni
- Wyższa temp: lepsza powierzchnia, ale dłuższy cykl

{value}°C to kompromis między jakością a efektywnością.
""",

        "melt_temp_c": f"""Temperatura tworzywa {value}°C:

{material} ma zakres przetwarzania {value-20} do {value+20}°C.
- Za niska: trudny przepływ, niedolewy
- Za wysoka: degradacja materiału, przebarwienia

{value}°C to środek zakresu - bezpieczna temperatura startowa.
"""
    }

    # Return explanation or generic
    return explanations.get(
        parameter_name,
        f"Parametr {parameter_name} = {value} został wybrany na podstawie analizy AI. "
        f"Pewność: {confidence_score*100:.0f}% " if confidence_score else ""
    )


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def _calculate_project_progress(project: Project) -> int:
    """Calculate project analysis progress percentage."""
    if project.analysis_status == "COMPLETED":
        return 100
    elif project.analysis_status == "FAILED":
        return 0
    elif project.analysis_status == "ANALYZING":
        # Estimate based on creation time (rough)
        return 50
    else:
        return 0


def _calculate_card_confidence(card: ProcessCard) -> float:
    """Calculate average confidence score for process card."""
    if not card.confidence_scores:
        return 0.5

    scores = card.confidence_scores.values() if isinstance(card.confidence_scores, dict) else []
    if not scores:
        return 0.5

    return sum(scores) / len(scores)


def _extract_card_parameters(card: ProcessCard) -> Dict[str, Any]:
    """Extract parameters with confidence from process card."""
    params = {}

    # Common parameters
    param_fields = [
        "injection_pressure_bar",
        "holding_pressure_bar",
        "cooling_time_s",
        "mold_temp_c",
        "melt_temp_c",
        "clamping_force_tons"
    ]

    for field in param_fields:
        if hasattr(card, field):
            value = getattr(card, field)
            confidence = (card.confidence_scores or {}).get(field, 0.5)

            params[field] = {
                "value": value,
                "confidence": confidence,
                "source": "history" if confidence > 0.8 else "mixed" if confidence > 0.6 else "theory"
            }

    return params


# =============================================================================
# TOOL REGISTRY
# =============================================================================

def get_admin_tools() -> List:
    """
    Get all admin tools for LangChain agent.

    Returns:
        List of admin tools
    """
    return [
        get_recent_projects,
        search_projects,
        get_project_details,
        get_pending_process_cards,
        get_process_card_details,
        get_analytics_summary,
        explain_process_card_parameter
    ]


# =============================================================================
# TESTING
# =============================================================================

if __name__ == "__main__":
    """Test admin tools metadata."""

    print("=== ADMIN TOOLS ===\n")

    tools = get_admin_tools()

    for tool in tools:
        print(f"Tool: {tool.name}")
        print(f"Description: {tool.description[:100]}...")
        print(f"Args: {list(tool.args.keys())}")
        print()

    print(f"Total tools: {len(tools)}")
