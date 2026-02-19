"""
Agent State Definition.

Defines the state structure for LangGraph agents.
"""

from typing import TypedDict, List, Dict, Any, Optional, Annotated, Callable, Awaitable
from enum import Enum
from dataclasses import dataclass, field
from operator import add

from langchain_core.messages import BaseMessage


class AgentType(str, Enum):
    """Types of specialized agents."""
    SUPERVISOR = "supervisor"
    QUERY_ROUTER = "query_router"
    SELF_RAG_VERIFIER = "self_rag_verifier"
    GUARD_RAILS = "guard_rails"
    SETUP_AGENT = "setup_agent"
    TROUBLESHOOT_AGENT = "troubleshoot_agent"
    MATERIAL_AGENT = "material_agent"
    MACHINE_AGENT = "machine_agent"
    CALCULATION_AGENT = "calculation_agent"
    VISION_AGENT = "vision_agent"
    KNOWLEDGE_AGENT = "knowledge_agent"
    LEARNING_AGENT = "learning_agent"  # Historical data & learning
    COST_AGENT = "cost_agent"  # Economic analysis & cost calculations
    GEOMETRY_AGENT = "geometry_agent"  # CAD/geometry analysis
    PROJECT_ONBOARDING = "project_onboarding"  # New project onboarding with knowledge repository


class QueryIntent(str, Enum):
    """Classified query intents."""
    SETUP = "setup"
    TROUBLESHOOT = "troubleshoot"
    MATERIAL = "material"
    MACHINE = "machine"
    CALCULATE = "calculate"
    VISION = "vision"
    KNOWLEDGE = "knowledge"
    LEARNING = "learning"  # Historical data queries
    COMPARE = "compare"    # Compare parameters/projects
    OPTIMIZE = "optimize"  # Optimization requests
    COST = "cost"          # Cost analysis, ROI, economics
    GEOMETRY = "geometry"  # CAD analysis, dimensions, features
    ONBOARDING = "onboarding"  # New project onboarding, parameter recommendations
    GENERAL = "general"


class QueryComplexity(str, Enum):
    """Query complexity levels."""
    SIMPLE = "simple"
    MODERATE = "moderate"
    COMPLEX = "complex"
    EXPERT = "expert"  # For advanced queries requiring all tools


class SelfRAGVerdict(str, Enum):
    """Self-RAG verification verdicts."""
    ACCEPT = "accept"
    REFINE = "refine"
    REJECT = "reject"
    FALLBACK = "fallback"


class GuardRailSeverity(str, Enum):
    """Guard rail issue severity."""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


@dataclass
class QueryAnalysis:
    """Result of query analysis."""
    primary_intent: QueryIntent
    secondary_intents: List[QueryIntent] = field(default_factory=list)
    entities: Dict[str, Any] = field(default_factory=dict)
    complexity: QueryComplexity = QueryComplexity.SIMPLE
    agents_required: List[AgentType] = field(default_factory=list)
    has_image: bool = False
    confidence: float = 0.0
    # Structured knowledge routing (Phase 2)
    use_structured_knowledge: bool = False
    structured_query_type: Optional[str] = None  # "formula", "rule", "table"


@dataclass
class RetrievedDocument:
    """A document retrieved by RAG."""
    id: str
    content: str
    score: float
    source: str
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class SelfRAGResult:
    """Self-RAG verification result."""
    retrieve_needed: bool = True
    is_relevant: str = "unknown"  # relevant, partially, irrelevant
    is_supported: str = "unknown"  # fully_supported, partially_supported, no_support
    utility_score: int = 3  # 1-5
    verdict: SelfRAGVerdict = SelfRAGVerdict.ACCEPT
    reasoning: str = ""


@dataclass
class GuardRailIssue:
    """A guard rail validation issue."""
    parameter: str
    value: Any
    limit: str
    severity: GuardRailSeverity
    message: str
    action: str


@dataclass
class GuardRailResult:
    """Guard rail validation result."""
    passed: bool = True
    issues: List[GuardRailIssue] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    blocked: bool = False
    approved_parameters: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ImageData:
    """Image data for vision analysis."""
    base64: str
    mime_type: str
    filename: Optional[str] = None


@dataclass
class VisionAnalysis:
    """Result of vision analysis."""
    image_type: str
    machine_brand: Optional[str] = None
    parameters_detected: Dict[str, Any] = field(default_factory=dict)
    parameter_issues: List[Dict[str, Any]] = field(default_factory=list)
    defect_detected: Optional[Dict[str, Any]] = None
    recommendations: List[str] = field(default_factory=list)
    confidence: float = 0.0


@dataclass
class ConversationMessage:
    """Message in conversational troubleshooting."""
    role: str  # "user" | "assistant" | "system"
    content: str
    timestamp: Optional[str] = None
    message_type: Optional[str] = None  # "question" | "answer" | "analysis" | "recommendation"


@dataclass
class SolutionArtifact:
    """Solution artifact for defect troubleshooting."""
    defect_id: Optional[str] = None
    defect_name: Optional[str] = None
    current_parameters: Dict[str, Any] = field(default_factory=dict)
    recommended_changes: List[Dict[str, Any]] = field(default_factory=list)
    decision_path: List[str] = field(default_factory=list)
    safety_validations: List[Dict[str, Any]] = field(default_factory=list)
    confidence: float = 0.0
    status: str = "in_progress"  # "in_progress" | "completed" | "requires_panel_photo"


@dataclass
class MoldContext:
    """Context about the current mold."""
    mold_id: Optional[str] = None
    name: Optional[str] = None
    material: Optional[str] = None
    num_cavities: int = 1
    wall_thickness: Optional[float] = None
    shot_weight: Optional[float] = None
    part_weight: Optional[float] = None
    projected_area: Optional[float] = None
    runner_type: Optional[str] = None
    gate_type: Optional[str] = None


@dataclass
class ToolCall:
    """Record of a tool call."""
    tool_name: str
    arguments: Dict[str, Any]
    result: Any = None
    error: Optional[str] = None


class AgentState(TypedDict, total=False):
    """
    Complete state for ARGUS agent graph.
    
    This state flows through all nodes in the LangGraph.
    """
    
    # =========================================================================
    # CONVERSATION
    # =========================================================================
    messages: Annotated[List[BaseMessage], add]
    """Conversation messages (accumulates)."""
    
    user_id: str
    """Current user ID."""
    
    company_id: str
    """Current company ID."""
    
    session_id: Optional[str]
    """Chat session ID."""
    
    # =========================================================================
    # QUERY ANALYSIS
    # =========================================================================
    query: str
    """Current user query."""
    
    query_analysis: Optional[QueryAnalysis]
    """Query classification and analysis."""
    
    # =========================================================================
    # CONTEXT
    # =========================================================================
    mold_context: Optional[MoldContext]
    """Current mold context if available."""
    
    project_context: Optional[Dict[str, Any]]
    """Current project context if available."""
    
    # =========================================================================
    # VISION
    # =========================================================================
    image_data: Optional[ImageData]
    """Uploaded image data."""
    
    vision_analysis: Optional[VisionAnalysis]
    """Vision AI analysis result."""
    
    has_image: bool
    """Whether request includes an image."""
    
    # =========================================================================
    # RAG
    # =========================================================================
    retrieved_documents: List[RetrievedDocument]
    """Documents retrieved by RAG."""
    
    retrieval_query: Optional[str]
    """Query used for retrieval (may differ from user query)."""
    
    should_retrieve: bool
    """Whether retrieval should be performed."""

    rag_pattern_used: Optional[str]
    """RAG pattern used (adaptive, fallback, etc.)."""

    rag_confidence: float
    """Confidence score for RAG retrieval."""

    orchestrator_answer: Optional[str]
    """Answer from RAG orchestrator."""

    # =========================================================================
    # SELF-RAG
    # =========================================================================
    self_rag_result: Optional[SelfRAGResult]
    """Self-RAG verification result."""
    
    should_regenerate: bool
    """Whether response should be regenerated."""
    
    regeneration_count: int
    """Number of regeneration attempts."""
    
    # =========================================================================
    # CORRECTIVE RAG
    # =========================================================================
    document_grades: List[Dict[str, Any]]
    """Document grading results."""
    
    corrective_action: Optional[str]
    """Corrective action: proceed, rewrite, fallback."""
    
    rewritten_query: Optional[str]
    """Rewritten query if needed."""
    
    # =========================================================================
    # GUARD RAILS
    # =========================================================================
    guard_rail_result: Optional[GuardRailResult]
    """Guard rail validation result."""
    
    parameters_to_validate: Optional[Dict[str, Any]]
    """Parameters to validate."""
    
    has_parameters: bool
    """Whether response contains parameters to validate."""
    
    # =========================================================================
    # TOOL USE
    # =========================================================================
    tool_calls: List[ToolCall]
    """Tool calls made during execution."""
    
    pending_tool_calls: List[Dict[str, Any]]
    """Pending tool calls to execute."""
    
    # =========================================================================
    # AGENTS
    # =========================================================================
    current_agent: Optional[AgentType]
    """Currently executing agent."""
    
    agents_executed: List[AgentType]
    """Agents that have executed."""
    
    agent_outputs: Dict[str, Any]
    """Outputs from each agent."""
    
    # =========================================================================
    # CONVERSATIONAL TROUBLESHOOTING (Phase 7c)
    # =========================================================================
    diagnostic_session: Optional[Any]
    """Active DiagnosticSession for decision tree navigation."""

    conversation_history: List[ConversationMessage]
    """Conversation history for multi-turn troubleshooting."""

    solution_artifact: Optional[SolutionArtifact]
    """Solution artifact being built iteratively."""

    clarifying_questions: List[str]
    """Questions to ask user for context."""

    safety_warnings: List[str]
    """Safety warnings for parameter changes."""

    machine_panel_requested: bool
    """Whether machine panel photo was requested."""

    machine_panel_analysis: Optional[VisionAnalysis]
    """Analysis of machine panel photo."""

    awaiting_user_input: bool
    """Whether agent is waiting for user response."""

    conversation_mode: str
    """Conversation mode: single_shot | multi_turn."""

    # =========================================================================
    # RESPONSE
    # =========================================================================
    response: Optional[str]
    """Final response to user."""

    response_draft: Optional[str]
    """Draft response before verification."""

    sources: List[str]
    """Sources cited in response."""

    # =========================================================================
    # AUTONOMOUS PARAMETER SYNTHESIS (Week 2)
    # =========================================================================
    parameter_recommendation: Optional[Dict[str, float]]
    """Synthesized startup parameters (injection_pressure_bar, cooling_time_s, etc.)."""

    confidence_score: Optional[float]
    """Confidence score for synthesized parameters (0.0-1.0)."""

    synthesis_reasoning: Optional[Dict[str, Any]]
    """Reasoning behind parameter synthesis (historical, calculated, rag contributions)."""

    synthesis_metadata: Optional[Dict[str, Any]]
    """Metadata about synthesis process (n_similar_projects, data sources, etc.)."""

    # =========================================================================
    # CONTROL FLOW
    # =========================================================================
    next_node: Optional[str]
    """Next node to execute."""

    error: Optional[str]
    """Error message if any."""

    done: bool
    """Whether processing is complete."""

    # =========================================================================
    # STATUS STREAMING
    # =========================================================================
    status_callback: Optional[Callable[[str, str], Awaitable[None]]]
    """Callback for sending status updates to client. Args: (status_message, node_name)"""


def create_initial_state(
    query: str,
    user_id: str,
    company_id: str,
    mold_context: Optional[MoldContext] = None,
    image_data: Optional[ImageData] = None,
    session_id: Optional[str] = None,
    status_callback: Optional[Callable[[str, str], Awaitable[None]]] = None
) -> AgentState:
    """
    Create initial state for a new query.
    
    Args:
        query: User query
        user_id: User ID
        company_id: Company ID
        mold_context: Optional mold context
        image_data: Optional image data
        session_id: Optional session ID
    
    Returns:
        Initial AgentState
    """
    
    return AgentState(
        messages=[],
        user_id=user_id,
        company_id=company_id,
        session_id=session_id,
        query=query,
        query_analysis=None,
        mold_context=mold_context,
        project_context=None,
        image_data=image_data,
        vision_analysis=None,
        has_image=image_data is not None,
        retrieved_documents=[],
        retrieval_query=None,
        should_retrieve=True,
        rag_pattern_used=None,
        rag_confidence=0.0,
        orchestrator_answer=None,
        self_rag_result=None,
        should_regenerate=False,
        regeneration_count=0,
        document_grades=[],
        corrective_action=None,
        rewritten_query=None,
        guard_rail_result=None,
        parameters_to_validate=None,
        has_parameters=False,
        tool_calls=[],
        pending_tool_calls=[],
        current_agent=None,
        agents_executed=[],
        agent_outputs={},
        # Phase 7c: Conversational Troubleshooting
        diagnostic_session=None,
        conversation_history=[],
        solution_artifact=None,
        clarifying_questions=[],
        safety_warnings=[],
        machine_panel_requested=False,
        machine_panel_analysis=None,
        awaiting_user_input=False,
        conversation_mode="single_shot",
        # Response
        response=None,
        response_draft=None,
        sources=[],
        next_node=None,
        error=None,
        done=False,
        status_callback=status_callback
    )
