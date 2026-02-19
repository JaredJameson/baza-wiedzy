"""
ARGUS Agent Graph.

Main LangGraph implementation combining all agents, RAG, and tools.
Integrated with RAG Orchestrator for intelligent pattern selection.
"""

import logging
from typing import Dict, Any, List, Literal, Optional, Callable, Awaitable
import json

from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_anthropic import ChatAnthropic
from langgraph.graph import StateGraph, END

from argus.agents.state import (
    AgentState, AgentType, QueryIntent, QueryComplexity,
    QueryAnalysis, RetrievedDocument, SelfRAGResult, SelfRAGVerdict,
    GuardRailResult, VisionAnalysis, MoldContext, create_initial_state
)
from argus.agents.definitions import (
    AGENT_REGISTRY, get_agent_definition, get_agents_for_intent
)
from argus.config import settings
from argus.agents.persona import (
    ArgusPersona,
    ArgusPrompts,
    ConversationContext,
    get_system_prompt_for_context,
    create_argus_response,
)

# RAG Orchestrator integration
try:
    from argus.rag.orchestrator import (
        RAGOrchestrator, 
        get_rag_orchestrator,
        OrchestratorConfig,
        RAGPattern,
        QualityLevel
    )
    RAG_ORCHESTRATOR_AVAILABLE = True
except ImportError:
    RAG_ORCHESTRATOR_AVAILABLE = False

logger = logging.getLogger(__name__)


# =============================================================================
# STATUS STREAMING HELPER
# =============================================================================

async def send_status(state: AgentState, message: str, node_name: str):
    """
    Helper to send status update if callback is available.

    Args:
        state: Current agent state
        message: Status message to send (in Polish for user)
        node_name: Name of the current node
    """
    if state.get("status_callback"):
        try:
            await state["status_callback"](message, node_name)
        except Exception as e:
            logger.warning(f"Status callback error in {node_name}: {e}")


# =============================================================================
# LLM INITIALIZATION
# =============================================================================

def get_llm(temperature: float = 0.3) -> ChatAnthropic:
    """Get Claude LLM instance."""
    return ChatAnthropic(
        model="claude-sonnet-4-5-20250929",
        anthropic_api_key=settings.anthropic_api_key,
        temperature=temperature,
        max_tokens=4096
    )


# =============================================================================
# NODE: Query Router
# =============================================================================

async def route_query_node(state: AgentState) -> AgentState:
    """
    Classify the user query and determine routing.

    Extracts:
    - Primary intent
    - Entities (material, defect, machine, etc.)
    - Complexity
    - Required agents
    """

    await send_status(state, "Analizuję zapytanie...", "route_query")
    logger.info(f"Routing query: {state['query'][:50]}...")
    
    llm = get_llm(temperature=0.1)
    
    router_def = get_agent_definition(AgentType.QUERY_ROUTER)

    prompt = f"""{router_def.system_prompt}

USER QUERY: {state['query']}

HAS IMAGE: {state.get('has_image', False)}

MOLD CONTEXT: {json.dumps(state.get('mold_context').__dict__ if state.get('mold_context') else None, default=str)}

STRUCTURED KNOWLEDGE DETECTION:
If the query asks for formulas, calculations, decision rules, guidelines, or comparisons, set:
- "use_structured_knowledge": true
- "structured_query_type": "formula" | "rule" | "table"

Detection keywords:
- Formula queries: "formula", "equation", "calculate", "how to compute", "cooling time", "pressure drop", "shrinkage rate"
- Rule queries: "should I", "recommended", "best practice", "guideline", "when to use", "which option"
- Table queries: "compare", "trade-off", "advantages", "disadvantages", "which type", "choose between"

Respond ONLY with JSON (include use_structured_knowledge and structured_query_type fields)."""

    response = await llm.ainvoke([HumanMessage(content=prompt)])
    
    try:
        # Parse JSON from response
        content = response.content
        json_start = content.find("{")
        json_end = content.rfind("}") + 1
        
        if json_start >= 0:
            data = json.loads(content[json_start:json_end])
        else:
            data = {}
    except json.JSONDecodeError:
        data = {"primary_intent": "general", "complexity": "simple"}
    
    # Build QueryAnalysis
    # Helper to safely convert agent names (LLM may return UPPERCASE, enum uses lowercase)
    def safe_agent_type(name: str) -> AgentType:
        try:
            return AgentType(name.lower())
        except ValueError:
            logger.warning(f"Unknown agent type: {name}, using KNOWLEDGE_AGENT")
            return AgentType.KNOWLEDGE_AGENT

    analysis = QueryAnalysis(
        primary_intent=QueryIntent(data.get("primary_intent", "general").lower()),
        secondary_intents=[QueryIntent(i.lower()) for i in data.get("secondary_intents", [])],
        entities=data.get("entities", {}),
        complexity=QueryComplexity(data.get("complexity", "simple").lower()),
        agents_required=[safe_agent_type(a) for a in data.get("agents_required", [])],
        has_image=state.get("has_image", False),
        confidence=data.get("confidence", 0.8),
        # Structured knowledge routing (Phase 2)
        use_structured_knowledge=data.get("use_structured_knowledge", False),
        structured_query_type=data.get("structured_query_type")
    )
    
    # If no agents specified, use defaults for intent
    if not analysis.agents_required:
        analysis.agents_required = get_agents_for_intent(analysis.primary_intent.value)
    
    state["query_analysis"] = analysis
    state["current_agent"] = AgentType.QUERY_ROUTER

    logger.info(f"Query classified: intent={analysis.primary_intent}, complexity={analysis.complexity}, "
                f"structured_knowledge={analysis.use_structured_knowledge}, type={analysis.structured_query_type}")

    return state


# =============================================================================
# NODE: Vision Analysis
# =============================================================================

async def vision_node(state: AgentState) -> AgentState:
    """
    Analyze image using Claude Vision.
    """

    if not state.get("has_image") or not state.get("image_data"):
        return state

    await send_status(state, "Analizuję obraz...", "vision")
    logger.info("Analyzing image with Vision AI...")

    from argus.services.vision import get_vision_service

    vision_service = get_vision_service()

    image_data = state["image_data"]

    # Build context from mold if available
    context = None
    if state.get("mold_context"):
        mc = state["mold_context"]
        context = {
            "material": mc.material,
            "wall_thickness": mc.wall_thickness,
            "num_cavities": mc.num_cavities,
            "part_weight": mc.part_weight
        }

    # Analyze
    import base64
    image_bytes = base64.b64decode(image_data.base64)

    result = await vision_service.analyze_image(
        image_data=image_bytes,
        mime_type=image_data.mime_type,
        context=context
    )

    # Store result
    state["vision_analysis"] = VisionAnalysis(
        image_type=result.image_type.value,
        machine_brand=result.machine_brand,
        parameters_detected=result.parameters_detected,
        parameter_issues=result.parameter_issues,
        defect_detected=result.defect_detected,
        recommendations=result.recommendations,
        confidence=result.confidence
    )

    state["current_agent"] = AgentType.VISION_AGENT

    logger.info(f"Vision analysis complete: type={result.image_type}, confidence={result.confidence}")

    return state


# =============================================================================
# NODE: Conversational Troubleshooting (Phase 7c)
# =============================================================================

async def troubleshooting_node(state: AgentState) -> AgentState:
    """
    Conversational troubleshooting with decision tree navigation.

    Handles:
    - Defect identification from photo
    - Multi-turn conversation with decision trees
    - Solution artifact building
    - Safety validation
    """
    from argus.agents.nodes.troubleshooting import troubleshooting_node as ts_node
    return await ts_node(state)


# =============================================================================
# NODE: Autonomous Parameter Synthesis
# =============================================================================

async def parameter_synthesis_node(state: AgentState) -> AgentState:
    """
    Autonomous parameter synthesis - NO user questions.

    Workflow:
    1. Extract geometry fingerprint (if available)
    2. Search similar projects automatically
    3. Extract historical parameters from matches
    4. Query RAG for material-specific knowledge
    5. Run calculation modules
    6. Synthesize final parameters using weighted fusion
    
    Returns ONE optimal parameter set with reasoning and confidence.
    """
    logger.info("🚀 Executing autonomous parameter synthesis")

    from argus.agents.nodes.parameter_synthesis import autonomous_parameter_synthesis_node
    result = await autonomous_parameter_synthesis_node(state)

    logger.info(f"✅ Parameter synthesis complete - confidence: {result.get('confidence_score', 0):.0%}")

    return result


# =============================================================================
# NODE: RAG Retrieval (with Orchestrator)
# =============================================================================

async def retrieve_node(state: AgentState) -> AgentState:
    """
    Retrieve relevant documents using RAG Orchestrator.

    Intelligently selects RAG pattern based on query analysis:
    - Simple queries → Single-shot retrieval
    - Complex queries → Agentic RAG with tools
    - Troubleshooting → Adaptive RAG with CRAG
    """

    await send_status(state, "Przeszukuję bazę wiedzy...", "retrieve")
    logger.info("Retrieving documents via RAG Orchestrator...")
    
    from argus.db.session import get_async_session
    from argus.db.models import EmbeddingType
    
    # Determine retrieval query
    query = state.get("rewritten_query") or state["query"]
    
    # Expand query with entities
    if state.get("query_analysis"):
        entities = state["query_analysis"].entities
        if entities.get("material"):
            query = f"{entities['material']} {query}"
        if entities.get("defect"):
            query = f"{entities['defect']} {query}"
    
    state["retrieval_query"] = query
    
    # Get DB session
    db = await get_async_session()
    
    try:
        # Use RAG Orchestrator if available
        if RAG_ORCHESTRATOR_AVAILABLE:
            orchestrator = await get_rag_orchestrator(db)
            
            # Determine quality level based on complexity
            quality = QualityLevel.BALANCED
            if state.get("query_analysis"):
                complexity = state["query_analysis"].complexity
                if complexity == QueryComplexity.SIMPLE:
                    quality = QualityLevel.FAST
                elif complexity == QueryComplexity.EXPERT:
                    quality = QualityLevel.HIGH
            
            # Determine pattern override based on intent
            pattern_override = None
            if state.get("query_analysis"):
                intent = state["query_analysis"].primary_intent
                if intent == QueryIntent.TROUBLESHOOT:
                    pattern_override = RAGPattern.CORRECTIVE
                elif intent in [QueryIntent.OPTIMIZE, QueryIntent.COMPARE]:
                    pattern_override = RAGPattern.AGENTIC
            
            # Execute orchestrator
            result = await orchestrator.execute(
                query=query,
                company_id=state.get("company_id"),
                quality_level=quality,
                pattern_override=pattern_override
            )
            
            # Convert to RetrievedDocument format
            docs = []
            for source in result.sources:
                docs.append(RetrievedDocument(
                    id=source.get("id", "unknown"),
                    content=source.get("content", ""),
                    score=source.get("score", 0.0),
                    source=source.get("source", "unknown"),
                    metadata=source
                ))
            
            state["retrieved_documents"] = docs
            state["rag_pattern_used"] = result.pattern_used.value if result.pattern_used else "unknown"
            state["rag_confidence"] = result.confidence
            
            # If orchestrator generated an answer, use it as draft
            if result.answer and result.confidence > 0.7:
                state["orchestrator_answer"] = result.answer
            
            logger.info(f"RAG Orchestrator: pattern={state['rag_pattern_used']}, confidence={result.confidence:.2f}")
            
        else:
            # Fallback to direct HybridRetriever
            from argus.rag.hybrid_retriever import HybridRetriever, SearchStrategy
            
            retriever = HybridRetriever(db)
            
            # Determine embedding types based on intent
            types = None
            if state.get("query_analysis"):
                intent = state["query_analysis"].primary_intent
                if intent == QueryIntent.TROUBLESHOOT:
                    types = [EmbeddingType.FLOWCHART, EmbeddingType.CORE_KB]
                elif intent == QueryIntent.MATERIAL:
                    types = [EmbeddingType.CORE_KB]
                elif intent == QueryIntent.SETUP:
                    types = [EmbeddingType.SETUP, EmbeddingType.CORE_KB]
            
            result = await retriever.retrieve(
                query=query,
                top_k=10,
                embedding_types=types,
                company_id=state.get("company_id"),
                strategy=SearchStrategy.HYBRID
            )
            
            # Convert to RetrievedDocument
            docs = []
            for r in result.results:
                docs.append(RetrievedDocument(
                    id=r.document_id,
                    content=r.content,
                    score=r.combined_score,
                    source=r.metadata.get("source", "unknown"),
                    metadata=r.metadata
                ))
            
            state["retrieved_documents"] = docs
            state["rag_pattern_used"] = "hybrid_fallback"
        
    finally:
        await db.close()

    logger.info(f"Retrieved {len(state['retrieved_documents'])} documents")
    await send_status(state, "Analizuję dokumenty...", "retrieve")

    return state


# =============================================================================
# NODE: Agent Execution
# =============================================================================

async def execute_agent_node(state: AgentState) -> AgentState:
    """
    Execute the appropriate specialized agent(s).

    If RAG Orchestrator already generated a high-confidence answer,
    uses it as base and enriches with agent-specific knowledge.
    """

    if not state.get("query_analysis"):
        return state

    agents_to_run = state["query_analysis"].agents_required

    if not agents_to_run:
        agents_to_run = [AgentType.KNOWLEDGE_AGENT]

    # Send appropriate status based on agent type
    if AgentType.CALCULATION_AGENT in agents_to_run:
        await send_status(state, "Wykonuję obliczenia...", "execute")
    else:
        await send_status(state, "Przetwarzam informacje...", "execute")

    logger.info(f"Executing agents: {[a.value for a in agents_to_run]}")
    
    llm = get_llm()
    
    # Build context from retrieved docs and vision
    context_parts = []
    
    # Check if orchestrator already provided answer
    orchestrator_answer = state.get("orchestrator_answer")
    if orchestrator_answer:
        context_parts.append(f"RAG ORCHESTRATOR ANSWER (confidence: {state.get('rag_confidence', 0):.2f}):\n{orchestrator_answer}")
    
    if state.get("retrieved_documents"):
        docs_text = "\n\n".join([
            f"[DOC {i+1}] {doc.content[:500]}..."
            for i, doc in enumerate(state["retrieved_documents"][:5])
        ])
        context_parts.append(f"RETRIEVED KNOWLEDGE:\n{docs_text}")
    
    if state.get("vision_analysis"):
        va = state["vision_analysis"]
        context_parts.append(f"""VISION ANALYSIS:
- Image Type: {va.image_type}
- Machine: {va.machine_brand or 'unknown'}
- Parameters Detected: {json.dumps(va.parameters_detected)}
- Issues: {json.dumps(va.parameter_issues)}
- Recommendations: {va.recommendations}""")
    
    if state.get("mold_context"):
        mc = state["mold_context"]
        context_parts.append(f"""MOLD CONTEXT:
- Material: {mc.material or 'unknown'}
- Cavities: {mc.num_cavities}
- Wall Thickness: {mc.wall_thickness or 'unknown'} mm""")
    
    context = "\n\n---\n\n".join(context_parts) if context_parts else "No additional context."
    
    # Run primary agent
    primary_agent = agents_to_run[0]
    agent_def = get_agent_definition(primary_agent)

    # Build conversation context for ARGUS Persona
    mold_ctx = state.get("mold_context")
    vision = state.get("vision_analysis")
    conv_context = ConversationContext(
        mold_id=mold_ctx.mold_id if mold_ctx else None,
        material=mold_ctx.material if mold_ctx else None,
        part_weight=mold_ctx.part_weight if mold_ctx else None,
        wall_thickness=mold_ctx.wall_thickness if mold_ctx else None,
        active_defect=vision.defect_detected if vision else None,
    )

    # Get ARGUS Persona system prompt based on context
    argus_system_prompt = get_system_prompt_for_context(conv_context)

    # If orchestrator answer exists with high confidence, use refinement prompt
    if orchestrator_answer and state.get("rag_confidence", 0) > 0.7:
        prompt = f"""{argus_system_prompt}

SPECIALIZED AGENT INSTRUCTIONS:
{agent_def.system_prompt}

An initial answer has been generated by the RAG system. Your task is to:
1. Verify its accuracy based on your expertise
2. Add any missing details or practical recommendations
3. Correct any errors if found
4. Format the response clearly in your ARGUS communication style

CONTEXT:
{context}

USER QUERY: {state['query']}

Provide a refined, comprehensive response in Polish using ARGUS voice style."""
    else:
        prompt = f"""{argus_system_prompt}

SPECIALIZED AGENT INSTRUCTIONS:
{agent_def.system_prompt}

CONTEXT:
{context}

USER QUERY: {state['query']}

Provide a detailed, helpful response in Polish using ARGUS voice style."""

    # Check if agent has tools and bind them to LLM
    tool_calls_data = []

    if agent_def.tools:
        logger.info(f"Agent has tools: {agent_def.tools}")

        # Import all available tools
        from argus.agents.tools import ALL_TOOLS

        # Filter to get only the tools this agent needs
        tool_objects = [t for t in ALL_TOOLS if t.name in agent_def.tools]

        if tool_objects:
            logger.info(f"Binding {len(tool_objects)} tools to LLM")

            # Bind tools to LLM
            llm_with_tools = llm.bind_tools(tool_objects)

            # Call LLM with tools
            response = await llm_with_tools.ainvoke([HumanMessage(content=prompt)])

            # Check if LLM decided to call tools
            if hasattr(response, 'tool_calls') and response.tool_calls:
                logger.info(f"LLM generated {len(response.tool_calls)} tool calls")

                # Execute each tool call
                for tool_call in response.tool_calls:
                    try:
                        # Find the tool object
                        tool = next((t for t in tool_objects if t.name == tool_call['name']), None)

                        if tool:
                            logger.info(f"Executing tool: {tool_call['name']} with args: {tool_call['args']}")

                            # Execute the tool
                            result = await tool.ainvoke(tool_call['args'])

                            # Store tool call with result
                            tool_calls_data.append({
                                "tool_name": tool_call['name'],
                                "arguments": tool_call['args'],
                                "result": result,
                                "error": None
                            })

                            logger.info(f"Tool {tool_call['name']} executed successfully")
                        else:
                            logger.warning(f"Tool {tool_call['name']} not found in tool_objects")
                            tool_calls_data.append({
                                "tool_name": tool_call['name'],
                                "arguments": tool_call['args'],
                                "result": None,
                                "error": f"Tool {tool_call['name']} not found"
                            })

                    except Exception as e:
                        logger.error(f"Error executing tool {tool_call.get('name', 'unknown')}: {e}")
                        tool_calls_data.append({
                            "tool_name": tool_call.get('name', 'unknown'),
                            "arguments": tool_call.get('args', {}),
                            "result": None,
                            "error": str(e)
                        })

                # Generate final response using tool results
                tool_results_text = "\n\n".join([
                    f"Tool: {tc['tool_name']}\nResult: {json.dumps(tc['result'], indent=2, ensure_ascii=False)}"
                    for tc in tool_calls_data if tc['result']
                ])

                synthesis_prompt = f"""You called tools and got these results:

{tool_results_text}

Now synthesize a natural, helpful response in Polish for the user based on these tool results.
Include the key findings and practical recommendations."""

                final_response = await llm.ainvoke([HumanMessage(content=synthesis_prompt)])
                state["response_draft"] = final_response.content
            else:
                # LLM didn't call tools - use direct response
                logger.info("LLM did not generate tool calls")
                state["response_draft"] = response.content
        else:
            # No matching tools found - fallback to direct LLM call
            logger.warning(f"No matching tool objects found for {agent_def.tools}")
            response = await llm.ainvoke([HumanMessage(content=prompt)])
            state["response_draft"] = response.content
    else:
        # Agent has no tools - use direct LLM call
        response = await llm.ainvoke([HumanMessage(content=prompt)])
        state["response_draft"] = response.content

    # Store tool calls in state
    state["tool_calls"] = tool_calls_data
    state["current_agent"] = primary_agent
    state["agents_executed"] = [primary_agent]

    logger.info(f"Agent {primary_agent.value} generated response with {len(tool_calls_data)} tool calls")

    return state


# =============================================================================
# NODE: Guard Rails Validation
# =============================================================================

async def guard_rails_node(state: AgentState) -> AgentState:
    """
    Validate any parameters in the response.
    """

    if not state.get("parameters_to_validate"):
        # Check if response contains parameters
        response = state.get("response_draft", "")

        # Simple heuristic: look for temperature values
        has_params = any(kw in response.lower() for kw in [
            "temperatura", "°c", "ciśnienie", "bar", "czas chłodzenia"
        ])

        if not has_params:
            state["guard_rail_result"] = GuardRailResult(passed=True)
            return state

    await send_status(state, "Walidacja parametrów...", "guard_rails")
    logger.info("Running guard rails validation...")
    
    from argus.guard_rails import validate_parameters
    
    params = state.get("parameters_to_validate", {})
    material = None
    
    if state.get("mold_context"):
        material = state["mold_context"].material
    elif state.get("query_analysis"):
        material = state["query_analysis"].entities.get("material")
    
    result = validate_parameters(params, material)
    
    state["guard_rail_result"] = GuardRailResult(
        passed=result.passed,
        issues=[],  # Convert from dataclass
        warnings=result.warnings,
        blocked=result.blocked,
        approved_parameters=result.approved_parameters
    )
    
    if result.blocked:
        logger.warning("Guard rails BLOCKED response due to critical issues")
    
    return state


# =============================================================================
# NODE: Self-RAG Verification
# =============================================================================

async def verify_node(state: AgentState) -> AgentState:
    """
    Verify response quality using Self-RAG reflection.
    """

    if not state.get("response_draft"):
        return state

    await send_status(state, "Weryfikacja odpowiedzi...", "verify")
    logger.info("Running Self-RAG verification...")
    
    llm = get_llm(temperature=0.1)
    
    prompt = f"""Oceń jakość odpowiedzi używając tokenów refleksji.

ZAPYTANIE: {state['query']}

ODPOWIEDŹ: {state['response_draft'][:2000]}

DOKUMENTY ŹRÓDŁOWE:
{chr(10).join([f"- {d.content[:200]}..." for d in state.get('retrieved_documents', [])[:3]])}

Oceń:
1. [RETRIEVE]: Czy retrieval był potrzebny? (yes/no)
2. [ISREL]: Czy dokumenty są relevantne? (relevant/partially/irrelevant)
3. [ISSUP]: Czy odpowiedź jest wsparta dokumentami? (fully_supported/partially_supported/no_support)
4. [ISUSE]: Użyteczność odpowiedzi (1-5)

WERDYKT: accept/refine/reject/fallback

Odpowiedz w formacie JSON."""

    response = await llm.ainvoke([HumanMessage(content=prompt)])
    
    try:
        content = response.content
        json_start = content.find("{")
        json_end = content.rfind("}") + 1
        
        if json_start >= 0:
            data = json.loads(content[json_start:json_end])
        else:
            data = {"verdict": "accept"}
    except (json.JSONDecodeError, AttributeError, ValueError) as e:
        logger.warning(f"Failed to parse self-RAG verdict: {e}, defaulting to accept")
        data = {"verdict": "accept"}
    
    # Safely extract verdict (LLM may return dict or string)
    verdict_raw = data.get("verdict", "accept")
    if isinstance(verdict_raw, dict):
        verdict_str = str(verdict_raw.get("value", verdict_raw.get("verdict", "accept"))).lower()
    else:
        verdict_str = str(verdict_raw).lower()

    verdict = SelfRAGVerdict.ACCEPT
    if verdict_str == "refine":
        verdict = SelfRAGVerdict.REFINE
    elif verdict_str == "reject":
        verdict = SelfRAGVerdict.REJECT
    elif verdict_str == "fallback":
        verdict = SelfRAGVerdict.FALLBACK
    
    state["self_rag_result"] = SelfRAGResult(
        retrieve_needed=data.get("retrieve", "yes") == "yes",
        is_relevant=data.get("isrel", "relevant"),
        is_supported=data.get("issup", "fully_supported"),
        utility_score=data.get("isuse", 4),
        verdict=verdict,
        reasoning=data.get("reasoning", "")
    )
    
    # Check if regeneration needed
    state["should_regenerate"] = verdict in [SelfRAGVerdict.REFINE, SelfRAGVerdict.REJECT]
    
    if state["should_regenerate"]:
        state["regeneration_count"] = state.get("regeneration_count", 0) + 1
        if state["regeneration_count"] >= 2:
            state["should_regenerate"] = False  # Max 2 retries
    
    logger.info(f"Self-RAG verdict: {verdict.value}")
    
    return state


# =============================================================================
# NODE: Corrective RAG (CRAG)
# =============================================================================

async def corrective_rag_node(state: AgentState) -> AgentState:
    """
    Corrective RAG - korekta retrieval przy słabych wynikach.
    
    Jeśli Self-RAG verdict = REFINE/REJECT:
    1. Analizuj dlaczego retrieval zawiódł
    2. Przepisz query (expand, narrow, rephrase)
    3. Oznacz do ponownego retrieval
    """
    
    # Only run if regeneration needed and we haven't done CRAG yet
    if not state.get("should_regenerate"):
        return state
    
    if state.get("crag_applied"):
        return state  # Already tried CRAG
    
    logger.info("Running Corrective RAG (CRAG)...")
    
    llm = get_llm(temperature=0.3)
    
    # Get failure context
    self_rag = state.get("self_rag_result")
    original_query = state["query"]
    retrieved_docs = state.get("retrieved_documents", [])
    
    prompt = f"""Retrieval nie zwrócił dobrych dokumentów. Przepisz zapytanie aby uzyskać lepsze wyniki.

ORYGINALNE ZAPYTANIE: {original_query}

WYNIKI RETRIEVAL (niskiej jakości):
{chr(10).join([f"- {d.content[:150]}..." for d in retrieved_docs[:3]])}

POWÓD ODRZUCENIA: {self_rag.reasoning if self_rag else "nieznany"}
RELEVANCJA: {self_rag.is_relevant if self_rag else "nieznana"}

STRATEGIE PRZEPISANIA:
1. EXPAND: Dodaj synonimy lub powiązane terminy
2. NARROW: Zawęź do konkretniejszego pytania
3. REPHRASE: Przeformułuj używając innych słów
4. DECOMPOSE: Rozbij na prostsze pytania

Odpowiedz w formacie JSON:
{{
    "strategy": "expand|narrow|rephrase|decompose",
    "rewritten_query": "...",
    "reasoning": "..."
}}"""

    try:
        response = await llm.ainvoke([HumanMessage(content=prompt)])
        content = response.content
        
        json_start = content.find("{")
        json_end = content.rfind("}") + 1
        
        if json_start >= 0:
            data = json.loads(content[json_start:json_end])
            
            new_query = data.get("rewritten_query", original_query)
            strategy = data.get("strategy", "unknown")
            
            logger.info(f"CRAG: Strategy={strategy}, New query: {new_query[:50]}...")
            
            state["rewritten_query"] = new_query
            state["crag_strategy"] = strategy
            state["crag_applied"] = True
            state["should_re_retrieve"] = True
            
    except Exception as e:
        logger.warning(f"CRAG failed: {e}")
        state["crag_applied"] = True  # Mark as applied to prevent loops
    
    return state


# =============================================================================
# NODE: Response Generation
# =============================================================================

async def respond_node(state: AgentState) -> AgentState:
    """
    Generate final response to user.
    """

    await send_status(state, "Generuję odpowiedź...", "respond")
    response = state.get("response_draft", "")
    
    # Add guard rail warnings if any
    if state.get("guard_rail_result"):
        gr = state["guard_rail_result"]
        
        if gr.blocked:
            response = """⚠️ **UWAGA: Parametry zablokowane ze względów bezpieczeństwa**

Wykryto krytyczne problemy z zaproponowanymi parametrami, które mogłyby uszkodzić maszynę lub formę.

""" + response
        
        elif gr.warnings:
            warnings_text = "\n".join([f"- {w}" for w in gr.warnings])
            response += f"\n\n⚠️ **Uwagi:**\n{warnings_text}"
    
    # Add sources if available
    if state.get("retrieved_documents"):
        sources = list(set([
            doc.source for doc in state["retrieved_documents"][:3]
            if doc.source != "unknown"
        ]))
        if sources:
            response += f"\n\n📚 *Źródła: {', '.join(sources)}*"
    
    state["response"] = response
    state["done"] = True

    logger.info("Response generated")

    return state


# =============================================================================
# CONDITIONAL EDGES
# =============================================================================



def should_synthesize_parameters(state: AgentState) -> Literal["parameter_synthesis", "vision", "retrieve"]:
    """
    Decide if autonomous parameter synthesis is needed.

    Triggers when:
    - Intent is SETUP or ONBOARDING
    - User asks for startup parameters
    - New project setup
    """
    query_analysis = state.get("query_analysis")

    if not query_analysis:
        logger.info("No query_analysis - routing to retrieve")
        return "retrieve"

    logger.info(f"Primary intent: {query_analysis.primary_intent}")

    # Check primary intent
    if query_analysis.primary_intent in [QueryIntent.SETUP, QueryIntent.ONBOARDING]:
        logger.info("🎯 Triggering autonomous parameter synthesis")
        return "parameter_synthesis"

    # Check if vision needed
    if state.get("has_image") and state.get("image_data"):
        logger.info("Has image - routing to vision")
        return "vision"

    # Default: standard RAG retrieval
    logger.info("Default routing to retrieve")
    return "retrieve"

def should_analyze_vision(state: AgentState) -> Literal["vision", "retrieve"]:
    """Decide if vision analysis needed."""
    if state.get("has_image") and state.get("image_data"):
        return "vision"
    return "retrieve"


def should_troubleshoot(state: AgentState) -> Literal["troubleshooting", "retrieve"]:
    """Decide if conversational troubleshooting needed after vision analysis."""
    vision = state.get("vision_analysis")

    # If defect detected and query intent is troubleshooting, use conversational mode
    if vision and vision.defect_detected:
        query_analysis = state.get("query_analysis")
        if query_analysis and query_analysis.primary_intent.value == "troubleshoot":
            return "troubleshooting"

    return "retrieve"


def should_run_guard_rails(state: AgentState) -> Literal["guard_rails", "verify"]:
    """Decide if guard rails validation needed."""
    if state.get("has_parameters") or state.get("parameters_to_validate"):
        return "guard_rails"
    return "verify"


def should_regenerate(state: AgentState) -> Literal["execute", "respond"]:
    """Decide if response should be regenerated."""
    if state.get("should_regenerate") and state.get("regeneration_count", 0) < 2:
        return "execute"
    return "respond"


# =============================================================================
# GRAPH BUILDER
# =============================================================================

def create_argus_graph() -> StateGraph:
    """
    Create the complete ARGUS agent graph.

    Flow:
    1. route_query -> Classify intent and entities
    2. vision (if image) -> Analyze image
    3. troubleshooting (if defect detected) -> Conversational troubleshooting
    4. retrieve -> Hybrid RAG retrieval
    5. execute -> Run specialized agents
    6. guard_rails (if params) -> Validate parameters
    7. verify -> Self-RAG verification
    8. corrective_rag (if needed) -> CRAG query rewriting
    9. respond -> Generate final response
    """

    # Create graph
    graph = StateGraph(AgentState)

    # Add nodes
    graph.add_node("route_query", route_query_node)
    graph.add_node("parameter_synthesis", parameter_synthesis_node)  # Phase 4D: Autonomous synthesis
    graph.add_node("vision", vision_node)
    graph.add_node("troubleshooting", troubleshooting_node)  # Phase 7c
    graph.add_node("retrieve", retrieve_node)
    graph.add_node("execute", execute_agent_node)
    graph.add_node("guard_rails", guard_rails_node)
    graph.add_node("verify", verify_node)
    graph.add_node("corrective_rag", corrective_rag_node)  # CRAG
    graph.add_node("respond", respond_node)

    # Set entry point
    graph.set_entry_point("route_query")

    # Add edges
    # Primary routing from query classification
    graph.add_conditional_edges(
        "route_query",
        should_synthesize_parameters,
        {
            "parameter_synthesis": "parameter_synthesis",
            "vision": "vision",
            "retrieve": "retrieve"
        }
    )

    # After vision, check if troubleshooting needed
    graph.add_conditional_edges(
        "vision",
        should_troubleshoot,
        {
            "troubleshooting": "troubleshooting",
            "retrieve": "retrieve"
        }
    )

    # Troubleshooting leads to respond (conversational mode)
    graph.add_edge("troubleshooting", "respond")
    
    # Parameter synthesis leads to respond (autonomous mode - no verification)
    graph.add_edge("parameter_synthesis", "respond")

    graph.add_edge("retrieve", "execute")
    
    graph.add_conditional_edges(
        "execute",
        should_run_guard_rails,
        {
            "guard_rails": "guard_rails",
            "verify": "verify"
        }
    )
    
    graph.add_edge("guard_rails", "verify")
    
    # verify -> corrective_rag (if regeneration needed)
    graph.add_conditional_edges(
        "verify",
        should_regenerate,
        {
            "execute": "corrective_rag",  # Go to CRAG first
            "respond": "respond"
        }
    )
    
    # corrective_rag -> retrieve (re-retrieve) or execute (skip re-retrieve)
    graph.add_conditional_edges(
        "corrective_rag",
        lambda s: "retrieve" if s.get("should_re_retrieve") else "execute",
        {
            "retrieve": "retrieve",
            "execute": "execute"
        }
    )
    
    graph.add_edge("respond", END)
    
    return graph


# =============================================================================
# COMPILED GRAPH
# =============================================================================

# Create and compile the graph
argus_graph = create_argus_graph().compile()


async def run_argus(
    query: str,
    user_id: str,
    company_id: str,
    mold_context: Optional[MoldContext] = None,
    image_data: Optional[Dict[str, Any]] = None,
    session_id: Optional[str] = None,
    status_callback: Optional[Callable[[str, str], Awaitable[None]]] = None
) -> Dict[str, Any]:
    """
    Run the ARGUS agent graph.
    
    Args:
        query: User query
        user_id: User ID
        company_id: Company ID
        mold_context: Optional mold context
        image_data: Optional image data dict with 'base64' and 'mime_type'
        session_id: Optional session ID
    
    Returns:
        Dict with response and metadata
    """
    
    from argus.agents.state import ImageData
    
    # Convert image_data dict to ImageData if provided
    img = None
    if image_data:
        img = ImageData(
            base64=image_data.get("base64", ""),
            mime_type=image_data.get("mime_type", "image/jpeg")
        )
    
    # Create initial state
    initial_state = create_initial_state(
        query=query,
        user_id=user_id,
        company_id=company_id,
        mold_context=mold_context,
        image_data=img,
        session_id=session_id,
        status_callback=status_callback
    )
    
    # Run graph
    result = await argus_graph.ainvoke(initial_state)

    # Extract tool calls with their results for frontend artifact detection
    tool_calls_data = []
    for tc in result.get("tool_calls", []):
        # Handle both dict and object formats
        if isinstance(tc, dict):
            tool_calls_data.append({
                "tool": tc.get("tool_name"),
                "arguments": tc.get("arguments", {}),
                "result": tc.get("result"),
                "error": tc.get("error")
            })
        else:
            tool_calls_data.append({
                "tool": tc.tool_name,
                "arguments": tc.arguments,
                "result": tc.result,
                "error": tc.error
            })

    # Convert solution artifact to dict if present
    solution_artifact_dict = None
    solution_artifact = result.get("solution_artifact")
    if solution_artifact:
        solution_artifact_dict = {
            "defect_id": solution_artifact.defect_id,
            "defect_name": solution_artifact.defect_name,
            "current_parameters": solution_artifact.current_parameters,
            "recommended_changes": solution_artifact.recommended_changes,
            "decision_path": solution_artifact.decision_path,
            "safety_validations": solution_artifact.safety_validations,
            "confidence": solution_artifact.confidence,
            "status": solution_artifact.status
        }

    # Convert conversation history to dicts
    conversation_history_dicts = []
    for msg in result.get("conversation_history", []):
        conversation_history_dicts.append({
            "role": msg.role,
            "content": msg.content,
            "timestamp": msg.timestamp,
            "message_type": msg.message_type
        })

    return {
        "response": result.get("response", ""),
        "query_analysis": result.get("query_analysis"),
        "vision_analysis": result.get("vision_analysis"),
        "guard_rail_result": result.get("guard_rail_result"),
        "self_rag_result": result.get("self_rag_result"),
        "sources": result.get("sources", []),
        "agents_executed": [a.value for a in result.get("agents_executed", [])],
        "tool_calls": tool_calls_data,
        # RAG Orchestrator info
        "rag_pattern_used": result.get("rag_pattern_used"),
        "rag_confidence": result.get("rag_confidence"),
        # Phase 7c: Conversational Troubleshooting
        "solution_artifact": solution_artifact_dict,
        "conversation_history": conversation_history_dicts,
        "clarifying_questions": result.get("clarifying_questions", []),
        "safety_warnings": result.get("safety_warnings", []),
        "machine_panel_requested": result.get("machine_panel_requested", False),
        "awaiting_user_input": result.get("awaiting_user_input", False),
        "conversation_mode": result.get("conversation_mode", "single_shot"),
        # Week 2: Autonomous Parameter Synthesis
        "parameter_recommendation": result.get("parameter_recommendation"),
        "confidence_score": result.get("confidence_score"),
        "synthesis_reasoning": result.get("synthesis_reasoning"),
        "synthesis_metadata": result.get("synthesis_metadata"),
    }
