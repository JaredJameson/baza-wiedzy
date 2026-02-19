"""
Flowchart Session Management with Redis Persistence.

Manages interactive flowchart navigation sessions for troubleshooting.
Now using Redis for persistence across restarts.
"""

import uuid
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field, asdict
from datetime import datetime
import logging

from argus.services.session_storage import get_session_manager, SessionManager

logger = logging.getLogger(__name__)


@dataclass
class FlowchartNode:
    """Single node in flowchart navigation."""
    node_id: str
    question: str
    options: List[Dict[str, str]]  # [{"value": "A", "label": "..."}]
    is_solution: bool = False
    solution_text: Optional[str] = None
    parent_node: Optional[str] = None
    children: Dict[str, str] = field(default_factory=dict)  # answer -> next_node_id


@dataclass
class FlowchartSession:
    """Active flowchart navigation session."""
    session_id: str
    defect_id: str
    flowchart_id: str
    user_id: str
    company_id: str

    # Navigation state
    current_node: str
    path_taken: List[Dict[str, Any]] = field(default_factory=list)

    # Metadata
    started_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    def add_answer(self, node_id: str, question: str, answer: str, next_node: str):
        """Record user answer and move to next node."""
        self.path_taken.append({
            "node_id": node_id,
            "question": question,
            "answer": answer,
            "next_node": next_node,
            "timestamp": datetime.utcnow().isoformat()
        })
        self.current_node = next_node
        self.updated_at = datetime.utcnow()

    def get_progress(self, total_nodes: int) -> str:
        """Get progress string like '3/8'."""
        return f"{len(self.path_taken)}/{total_nodes}"

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for storage."""
        data = asdict(self)
        # Convert datetime objects to ISO format strings
        data['started_at'] = self.started_at.isoformat()
        data['updated_at'] = self.updated_at.isoformat()
        return data

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FlowchartSession":
        """Create from dictionary (from storage)."""
        # Convert ISO format strings back to datetime
        if isinstance(data.get('started_at'), str):
            data['started_at'] = datetime.fromisoformat(data['started_at'])
        if isinstance(data.get('updated_at'), str):
            data['updated_at'] = datetime.fromisoformat(data['updated_at'])
        return cls(**data)


# =============================================================================
# SESSION MANAGEMENT FUNCTIONS
# =============================================================================

async def create_flowchart_session(
    defect_id: str,
    flowchart_id: str,
    user_id: str,
    company_id: str,
    initial_node: str = "Q1"
) -> FlowchartSession:
    """
    Create new flowchart navigation session.

    Args:
        defect_id: Defect ID (D001-D021)
        flowchart_id: Flowchart ID (FC01-FC22)
        user_id: User ID
        company_id: Company ID
        initial_node: Starting node (default: Q1)

    Returns:
        FlowchartSession with unique session_id
    """
    session_id = str(uuid.uuid4())

    session = FlowchartSession(
        session_id=session_id,
        defect_id=defect_id,
        flowchart_id=flowchart_id,
        user_id=user_id,
        company_id=company_id,
        current_node=initial_node
    )

    # Save to Redis
    session_manager = await get_session_manager()
    await session_manager.save_troubleshooting(
        session_id=session_id,
        data=session.to_dict(),
        ttl=7200  # 2 hours TTL for flowchart sessions
    )

    logger.info(f"Created flowchart session {session_id} for {defect_id}/{flowchart_id}")

    return session


async def get_flowchart_session(session_id: str) -> Optional[FlowchartSession]:
    """
    Get existing flowchart session by ID.

    Args:
        session_id: Session ID

    Returns:
        FlowchartSession if found, None otherwise
    """
    session_manager = await get_session_manager()
    data = await session_manager.get_troubleshooting(session_id)

    if data:
        try:
            return FlowchartSession.from_dict(data)
        except Exception as e:
            logger.error(f"Failed to deserialize flowchart session {session_id}: {e}")
            return None

    return None


async def update_flowchart_session(
    session_id: str,
    node_id: str,
    question: str,
    answer: str,
    next_node: str
) -> Optional[FlowchartSession]:
    """
    Update session with user answer.

    Args:
        session_id: Session ID
        node_id: Current node ID
        question: Question text
        answer: User's answer
        next_node: Next node to navigate to

    Returns:
        Updated FlowchartSession or None if not found
    """
    session = await get_flowchart_session(session_id)

    if not session:
        logger.warning(f"Flowchart session {session_id} not found")
        return None

    # Update session
    session.add_answer(node_id, question, answer, next_node)

    # Save back to Redis
    session_manager = await get_session_manager()
    await session_manager.save_troubleshooting(
        session_id=session_id,
        data=session.to_dict(),
        ttl=7200  # Refresh TTL on update
    )

    logger.info(f"Updated session {session_id}: {node_id} -> {next_node}")

    return session


async def delete_flowchart_session(session_id: str) -> bool:
    """
    Delete flowchart session (when completed or abandoned).

    Args:
        session_id: Session ID

    Returns:
        True if deleted, False if not found
    """
    session_manager = await get_session_manager()
    result = await session_manager.delete_session("troubleshoot", session_id)

    if result:
        logger.info(f"Deleted flowchart session {session_id}")

    return result


def get_session_tree_visualization(session: FlowchartSession, flowchart_structure: Dict) -> Dict[str, Any]:
    """
    Generate tree visualization for artifact.

    Args:
        session: FlowchartSession
        flowchart_structure: Full flowchart structure from decision trees

    Returns:
        Dict with tree visualization data for frontend
    """
    return {
        "current_node": session.current_node,
        "path_taken": session.path_taken,
        "progress": session.get_progress(total_nodes=8),  # TODO: Get from structure
        "nodes_visited": [step["node_id"] for step in session.path_taken],
        "flowchart_id": session.flowchart_id,
        "defect_id": session.defect_id
    }


async def cleanup_old_sessions(max_age_hours: int = 24) -> int:
    """
    Cleanup old flowchart sessions.

    Note: With Redis TTL, this is mostly for manual cleanup.
    Sessions will automatically expire after their TTL.

    Args:
        max_age_hours: Maximum age in hours before cleanup

    Returns:
        Number of sessions cleaned up
    """
    session_manager = await get_session_manager()

    # List all troubleshooting sessions
    session_keys = await session_manager.storage.list_keys("troubleshoot:*")

    deleted_count = 0
    cutoff = datetime.utcnow().timestamp() - (max_age_hours * 3600)

    for key in session_keys:
        # Extract session_id from key format "troubleshoot:session_id"
        session_id = key.replace("troubleshoot:", "")

        # Get session to check age
        session = await get_flowchart_session(session_id)
        if session and session.updated_at.timestamp() < cutoff:
            if await delete_flowchart_session(session_id):
                deleted_count += 1

    if deleted_count > 0:
        logger.info(f"Cleaned up {deleted_count} old flowchart sessions")

    return deleted_count


# =============================================================================
# BACKWARD COMPATIBILITY HELPERS
# =============================================================================

def _get_session_manager_sync() -> SessionManager:
    """
    Synchronous wrapper for getting session manager.

    WARNING: This is a temporary bridge for non-async code.
    Prefer async functions wherever possible.
    """
    import asyncio
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

    return loop.run_until_complete(get_session_manager())


__all__ = [
    "FlowchartNode",
    "FlowchartSession",
    "create_flowchart_session",
    "get_flowchart_session",
    "update_flowchart_session",
    "delete_flowchart_session",
    "get_session_tree_visualization",
    "cleanup_old_sessions"
]
