"""
Agentic RAG Module.

Implementacja wzorca Agentic RAG - najbardziej zaawansowany wzorzec z:
1. Iteracyjnym retrieve-reason-retrieve loop
2. Dynamicznym wyborem narzędzi
3. Self-reflection i weryfikacją
4. Multi-step reasoning

Kluczowe cechy:
- Agent decyduje kiedy i co wyszukać
- Agent może używać narzędzi (kalkulatory, bazy danych)
- Agent weryfikuje czy ma wystarczająco informacji
- Agent może zadawać doprecyzowujące pytania

Workflow:
1. Plan - zaplanuj kroki do odpowiedzi
2. Act - wykonaj krok (retrieve, calculate, query db)
3. Observe - przeanalizuj wyniki
4. Reflect - czy mam wystarczająco info?
5. Repeat lub Answer - kontynuuj lub odpowiedz
"""

import logging
import asyncio
from typing import List, Dict, Any, Optional, Callable, Tuple, Union
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)


# =============================================================================
# ENUMERATIONS
# =============================================================================

class AgentAction(str, Enum):
    """Akcje agenta."""
    RETRIEVE = "retrieve"           # Wyszukaj w bazie wiedzy
    CALCULATE = "calculate"         # Wykonaj obliczenie
    QUERY_DB = "query_db"           # Zapytaj bazę danych
    QUERY_MATERIAL = "query_material"  # Pobierz dane materiału
    QUERY_MACHINE = "query_machine"    # Pobierz dane maszyny
    TROUBLESHOOT = "troubleshoot"   # Uruchom troubleshooting
    ASK_USER = "ask_user"           # Zapytaj użytkownika
    ANSWER = "answer"               # Wygeneruj odpowiedź
    REFLECT = "reflect"             # Refleksja nad postępem


class AgentState(str, Enum):
    """Stan agenta."""
    PLANNING = "planning"
    ACTING = "acting"
    OBSERVING = "observing"
    REFLECTING = "reflecting"
    ANSWERING = "answering"
    WAITING_USER = "waiting_user"
    COMPLETE = "complete"
    ERROR = "error"


class ConfidenceLevel(str, Enum):
    """Poziom pewności."""
    HIGH = "high"           # >0.8 - pewna odpowiedź
    MEDIUM = "medium"       # 0.5-0.8 - prawdopodobna odpowiedź
    LOW = "low"             # 0.3-0.5 - niepewna
    INSUFFICIENT = "insufficient"  # <0.3 - potrzeba więcej info


# =============================================================================
# DATA CLASSES
# =============================================================================

@dataclass
class AgentStep:
    """Pojedynczy krok agenta."""
    step_number: int
    action: AgentAction
    action_input: Dict[str, Any]
    action_output: Optional[Any] = None
    observation: str = ""
    reflection: str = ""
    confidence: float = 0.0
    timestamp: datetime = field(default_factory=datetime.utcnow)
    duration_ms: int = 0


@dataclass
class AgentPlan:
    """Plan agenta."""
    goal: str
    steps: List[str]
    estimated_actions: int
    requires_tools: List[str]
    complexity_assessment: str


@dataclass
class RetrieveInput:
    """Input dla akcji RETRIEVE."""
    query: str
    top_k: int = 5
    sources: List[str] = field(default_factory=list)
    filters: Dict[str, Any] = field(default_factory=dict)


@dataclass
class CalculateInput:
    """Input dla akcji CALCULATE."""
    calculation_type: str  # cooling_time, clamping_force, etc.
    parameters: Dict[str, float]


@dataclass
class AgentResult:
    """Wynik przetwarzania Agentic RAG."""
    query: str
    answer: str
    confidence: ConfidenceLevel
    confidence_score: float
    
    # Plan i kroki
    plan: Optional[AgentPlan] = None
    steps: List[AgentStep] = field(default_factory=list)
    
    # Context i źródła
    context_used: str = ""
    sources: List[Dict[str, Any]] = field(default_factory=list)
    calculations_performed: List[Dict[str, Any]] = field(default_factory=list)
    
    # Reasoning chain
    reasoning_chain: List[str] = field(default_factory=list)
    
    # Clarification (jeśli potrzeba)
    needs_clarification: bool = False
    clarification_question: Optional[str] = None
    
    # Metryki
    total_iterations: int = 0
    total_retrievals: int = 0
    total_calculations: int = 0
    total_time_ms: int = 0


# =============================================================================
# TOOL INTERFACE
# =============================================================================

class AgentTool(ABC):
    """Interfejs dla narzędzi agenta."""
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Nazwa narzędzia."""
        pass
    
    @property
    @abstractmethod
    def description(self) -> str:
        """Opis co robi narzędzie."""
        pass
    
    @abstractmethod
    async def execute(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Wykonaj narzędzie."""
        pass


class RetrieveTool(AgentTool):
    """Narzędzie do wyszukiwania w bazie wiedzy."""
    
    def __init__(self, retriever=None):
        self.retriever = retriever
    
    @property
    def name(self) -> str:
        return "retrieve"
    
    @property
    def description(self) -> str:
        return "Wyszukaj informacje w bazie wiedzy PLASTWISE"
    
    async def execute(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        query = input_data.get("query", "")
        top_k = input_data.get("top_k", 5)
        
        if self.retriever is None:
            return {"error": "Retriever not available", "results": []}
        
        try:
            results = await self.retriever.retrieve(query=query, top_k=top_k)
            return {
                "results": [
                    {"content": r.content, "score": r.combined_score}
                    for r in results.results
                ],
                "count": len(results.results)
            }
        except Exception as e:
            logger.error(f"Retrieve failed: {e}")
            return {"error": str(e), "results": []}


class MaterialTool(AgentTool):
    """Narzędzie do pobierania danych materiałów."""
    
    @property
    def name(self) -> str:
        return "query_material"
    
    @property
    def description(self) -> str:
        return "Pobierz parametry procesowe i właściwości materiału"
    
    async def execute(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        material_id = input_data.get("material_id", "")
        
        try:
            from argus.calculations.process_parameters import MATERIAL_PROCESS_PARAMS
            
            mat_id = material_id.upper().replace("-", "_")
            
            if mat_id in MATERIAL_PROCESS_PARAMS:
                params = MATERIAL_PROCESS_PARAMS[mat_id]
                return {
                    "found": True,
                    "material_id": mat_id,
                    "melt_temp_c": f"{params.get('melt_temp_min_c')}-{params.get('melt_temp_max_c')}",
                    "mold_temp_c": f"{params.get('mold_temp_min_c')}-{params.get('mold_temp_max_c')}",
                    "drying_required": params.get("drying_required", False),
                    "drying_temp_c": params.get("drying_temp_c"),
                    "drying_time_h": params.get("drying_time_hours"),
                    "notes": params.get("notes", []),
                }
            else:
                return {"found": False, "error": f"Material {material_id} not found"}
                
        except ImportError:
            return {"error": "Material database not available"}


class CoolingTimeTool(AgentTool):
    """Narzędzie do obliczania czasu chłodzenia."""
    
    @property
    def name(self) -> str:
        return "calculate_cooling"
    
    @property
    def description(self) -> str:
        return "Oblicz czas chłodzenia wg wzoru Ballman-Shusman"
    
    async def execute(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        import math
        
        wall_thickness = input_data.get("wall_thickness_mm", 2.0)
        melt_temp = input_data.get("melt_temp_c", 240)
        mold_temp = input_data.get("mold_temp_c", 50)
        ejection_temp = input_data.get("ejection_temp_c", 80)
        thermal_diffusivity = input_data.get("thermal_diffusivity", 0.09)
        
        if ejection_temp <= mold_temp:
            ejection_temp = mold_temp + 20
        
        try:
            ratio = (8 / (math.pi ** 2)) * ((melt_temp - mold_temp) / (ejection_temp - mold_temp))
            
            if ratio <= 0:
                return {"error": "Invalid temperature parameters"}
            
            cooling_time = (wall_thickness ** 2 / (math.pi ** 2 * thermal_diffusivity)) * math.log(ratio)
            cooling_time = max(5.0, round(cooling_time * 2) / 2)
            
            return {
                "cooling_time_s": cooling_time,
                "formula": "Ballman-Shusman",
                "inputs": {
                    "wall_thickness_mm": wall_thickness,
                    "melt_temp_c": melt_temp,
                    "mold_temp_c": mold_temp,
                    "ejection_temp_c": ejection_temp,
                }
            }
        except Exception as e:
            return {"error": str(e)}


class TroubleshootTool(AgentTool):
    """Narzędzie do troubleshootingu wad."""
    
    @property
    def name(self) -> str:
        return "troubleshoot"
    
    @property
    def description(self) -> str:
        return "Diagnozuj wadę wtryskową i zaproponuj rozwiązania"
    
    async def execute(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        defect_type = input_data.get("defect_type", "")
        material_id = input_data.get("material_id")
        
        try:
            from argus.services.troubleshooting_service import get_troubleshooting_service
            
            service = get_troubleshooting_service()
            result = service.run_diagnosis(
                defect_name=defect_type,
                material_id=material_id
            )
            
            return {
                "defect_id": result.defect_id,
                "defect_name": result.diagnosed_defect_names[0] if result.diagnosed_defect_names else defect_type,
                "causes": result.solutions[:3] if result.solutions else [],
                "material_notes": result.material_notes,
            }
        except Exception as e:
            return {"error": str(e)}


# =============================================================================
# AGENT REASONING
# =============================================================================

class AgentReasoner:
    """
    Silnik rozumowania agenta.
    
    Implementuje:
    - Planning (tworzenie planu)
    - Tool selection (wybór narzędzi)
    - Reflection (ocena postępu)
    - Confidence assessment (ocena pewności)
    """
    
    # Mapowanie intencji na narzędzia
    INTENT_TOOL_MAP = {
        "get_material_params": ["query_material", "retrieve"],
        "calculate_cooling": ["calculate_cooling", "query_material"],
        "diagnose_defect": ["troubleshoot", "retrieve"],
        "get_process_params": ["query_material", "retrieve"],
        "compare_materials": ["query_material", "query_material", "retrieve"],
    }
    
    def create_plan(self, query: str, intent: str) -> AgentPlan:
        """
        Utwórz plan dla zapytania.
        """
        
        # Określ wymagane narzędzia
        required_tools = self.INTENT_TOOL_MAP.get(intent, ["retrieve"])
        
        # Generuj kroki
        steps = []
        
        if "query_material" in required_tools:
            steps.append("Pobierz dane materiału z bazy")
        
        if "retrieve" in required_tools:
            steps.append("Wyszukaj w bazie wiedzy PLASTWISE")
        
        if "calculate" in required_tools or "calculate_cooling" in required_tools:
            steps.append("Wykonaj niezbędne obliczenia")
        
        if "troubleshoot" in required_tools:
            steps.append("Uruchom diagnozę wad")
        
        steps.append("Zsyntetyzuj odpowiedź")
        
        return AgentPlan(
            goal=f"Odpowiedz na pytanie: {query[:100]}...",
            steps=steps,
            estimated_actions=len(steps),
            requires_tools=required_tools,
            complexity_assessment="moderate" if len(required_tools) > 1 else "simple",
        )
    
    def select_next_action(
        self,
        plan: AgentPlan,
        completed_steps: List[AgentStep],
        context_gathered: str,
        confidence: float
    ) -> Tuple[AgentAction, Dict[str, Any]]:
        """
        Wybierz następną akcję.
        """
        
        completed_count = len(completed_steps)
        
        # Jeśli mamy wysoką pewność, odpowiedz
        if confidence >= 0.8 and completed_count > 0:
            return AgentAction.ANSWER, {}
        
        # Jeśli wykonaliśmy max kroków, odpowiedz
        if completed_count >= 5:
            return AgentAction.ANSWER, {}
        
        # Wybierz następne narzędzie z planu
        tools_used = [s.action.value for s in completed_steps]
        
        for tool in plan.requires_tools:
            if tool not in tools_used:
                action = AgentAction(tool) if tool in [a.value for a in AgentAction] else AgentAction.RETRIEVE
                return action, {"tool": tool}
        
        # Domyślnie - odpowiedz
        return AgentAction.ANSWER, {}
    
    def assess_confidence(
        self,
        query: str,
        context: str,
        steps: List[AgentStep]
    ) -> Tuple[ConfidenceLevel, float]:
        """
        Oceń pewność odpowiedzi.
        """
        
        # Bazowy score
        score = 0.0
        
        # +0.3 za każdy udany retrieve
        successful_retrieves = sum(
            1 for s in steps 
            if s.action == AgentAction.RETRIEVE and s.action_output
        )
        score += min(0.3 * successful_retrieves, 0.6)
        
        # +0.2 za dane materiału
        has_material_data = any(
            s.action == AgentAction.QUERY_MATERIAL and s.action_output and s.action_output.get("found")
            for s in steps
        )
        if has_material_data:
            score += 0.2
        
        # +0.1 za obliczenia
        has_calculations = any(
            s.action == AgentAction.CALCULATE for s in steps
        )
        if has_calculations:
            score += 0.1
        
        # Bonus za długi kontekst
        if len(context) > 500:
            score += 0.1
        
        # Cap at 1.0
        score = min(score, 1.0)
        
        # Określ level
        if score >= 0.8:
            level = ConfidenceLevel.HIGH
        elif score >= 0.5:
            level = ConfidenceLevel.MEDIUM
        elif score >= 0.3:
            level = ConfidenceLevel.LOW
        else:
            level = ConfidenceLevel.INSUFFICIENT
        
        return level, score
    
    def reflect(
        self,
        query: str,
        steps: List[AgentStep],
        context: str
    ) -> str:
        """
        Refleksja nad postępem.
        """
        
        observations = []
        
        for step in steps:
            if step.observation:
                observations.append(step.observation)
        
        if not observations:
            return "Brak wystarczających informacji do refleksji."
        
        # Prosta refleksja
        return f"Zebrano {len(observations)} obserwacji. Kontekst: {len(context)} znaków."


# =============================================================================
# AGENTIC RAG PIPELINE
# =============================================================================

class AgenticRAGPipeline:
    """
    Główny pipeline Agentic RAG.
    
    Implementuje pętlę Plan-Act-Observe-Reflect.
    """
    
    def __init__(self, retriever=None):
        self.reasoner = AgentReasoner()
        
        # Inicjalizuj narzędzia
        self.tools: Dict[str, AgentTool] = {
            "retrieve": RetrieveTool(retriever),
            "query_material": MaterialTool(),
            "calculate_cooling": CoolingTimeTool(),
            "troubleshoot": TroubleshootTool(),
        }
    
    async def process(
        self,
        query: str,
        intent: str = "general",
        max_iterations: int = 5,
        min_confidence: float = 0.6,
    ) -> AgentResult:
        """
        Przetwórz zapytanie przez Agentic RAG.
        """
        
        start_time = datetime.now()
        
        result = AgentResult(
            query=query,
            answer="",
            confidence=ConfidenceLevel.INSUFFICIENT,
            confidence_score=0.0,
        )
        
        # 1. PLANNING
        plan = self.reasoner.create_plan(query, intent)
        result.plan = plan
        
        # 2. MAIN LOOP
        steps: List[AgentStep] = []
        context_gathered = ""
        iteration = 0
        
        while iteration < max_iterations:
            iteration += 1
            
            # Assess current confidence
            confidence_level, confidence_score = self.reasoner.assess_confidence(
                query, context_gathered, steps
            )
            
            # Decide next action
            action, action_input = self.reasoner.select_next_action(
                plan, steps, context_gathered, confidence_score
            )
            
            # If ANSWER, break
            if action == AgentAction.ANSWER:
                break
            
            # 3. ACT
            step = AgentStep(
                step_number=iteration,
                action=action,
                action_input=action_input,
            )
            
            step_start = datetime.now()
            
            # Execute action
            if action.value in self.tools:
                tool = self.tools[action.value]
                
                # Prepare input
                tool_input = self._prepare_tool_input(action, query, action_input)
                
                # Execute
                tool_output = await tool.execute(tool_input)
                step.action_output = tool_output
                
                # 4. OBSERVE
                step.observation = self._create_observation(action, tool_output)
                
                # Update context
                if action == AgentAction.RETRIEVE and tool_output.get("results"):
                    for r in tool_output["results"]:
                        context_gathered += r["content"] + "\n\n"
                
                elif action == AgentAction.QUERY_MATERIAL and tool_output.get("found"):
                    context_gathered += f"Materiał {tool_output.get('material_id')}: "
                    context_gathered += f"temp. stopu {tool_output.get('melt_temp_c')}°C, "
                    context_gathered += f"temp. formy {tool_output.get('mold_temp_c')}°C\n"
                    if tool_output.get("drying_required"):
                        context_gathered += f"Suszenie: {tool_output.get('drying_temp_c')}°C / {tool_output.get('drying_time_h')}h\n"
            
            step.duration_ms = int((datetime.now() - step_start).total_seconds() * 1000)
            
            # 5. REFLECT
            step.reflection = self.reasoner.reflect(query, steps + [step], context_gathered)
            
            # Recalculate confidence
            confidence_level, confidence_score = self.reasoner.assess_confidence(
                query, context_gathered, steps + [step]
            )
            step.confidence = confidence_score
            
            steps.append(step)
            
            # Check if we have enough confidence
            if confidence_score >= min_confidence:
                break
        
        # 6. GENERATE ANSWER
        result.steps = steps
        result.context_used = context_gathered
        result.total_iterations = iteration
        result.total_retrievals = sum(1 for s in steps if s.action == AgentAction.RETRIEVE)
        result.total_calculations = sum(1 for s in steps if s.action == AgentAction.CALCULATE)
        
        # Final confidence
        final_level, final_score = self.reasoner.assess_confidence(query, context_gathered, steps)
        result.confidence = final_level
        result.confidence_score = final_score
        
        # Generate answer
        if final_score >= 0.5:
            result.answer = self._generate_answer(query, context_gathered, steps)
            result.reasoning_chain = [s.observation for s in steps if s.observation]
        else:
            result.needs_clarification = True
            result.clarification_question = self._generate_clarification(query, steps)
            result.answer = f"Potrzebuję więcej informacji. {result.clarification_question}"
        
        result.total_time_ms = int((datetime.now() - start_time).total_seconds() * 1000)
        
        # Extract sources
        for step in steps:
            if step.action == AgentAction.RETRIEVE and step.action_output:
                for r in step.action_output.get("results", []):
                    result.sources.append({
                        "content_preview": r.get("content", "")[:200],
                        "score": r.get("score", 0),
                    })
        
        logger.info(
            f"Agentic RAG: iterations={result.total_iterations}, "
            f"confidence={result.confidence_score:.2f}, "
            f"time={result.total_time_ms}ms"
        )
        
        return result
    
    def _prepare_tool_input(
        self,
        action: AgentAction,
        query: str,
        action_input: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Przygotuj input dla narzędzia."""
        
        if action == AgentAction.RETRIEVE:
            return {"query": query, "top_k": 5}
        
        elif action == AgentAction.QUERY_MATERIAL:
            # Wyciągnij materiał z query
            import re
            material_match = re.search(
                r'\b(PA\d*|PC|ABS|PP|PE|POM|PBT|PMMA)[-_]?(GF\d+)?\b',
                query.upper()
            )
            if material_match:
                return {"material_id": material_match.group(0)}
            return {"material_id": "PA66"}
        
        elif action == AgentAction.CALCULATE:
            return action_input.get("parameters", {})
        
        elif action == AgentAction.TROUBLESHOOT:
            return {"defect_type": query, "material_id": None}
        
        return {}
    
    def _create_observation(
        self,
        action: AgentAction,
        output: Dict[str, Any]
    ) -> str:
        """Utwórz obserwację z wyniku akcji."""
        
        if "error" in output:
            return f"Błąd: {output['error']}"
        
        if action == AgentAction.RETRIEVE:
            count = output.get("count", 0)
            return f"Znaleziono {count} dokumentów w bazie wiedzy."
        
        elif action == AgentAction.QUERY_MATERIAL:
            if output.get("found"):
                return f"Pobrano dane materiału {output.get('material_id')}"
            else:
                return "Materiał nie znaleziony w bazie."
        
        elif action == AgentAction.CALCULATE:
            if "cooling_time_s" in output:
                return f"Obliczono czas chłodzenia: {output['cooling_time_s']}s"
            return "Obliczenia wykonane."
        
        elif action == AgentAction.TROUBLESHOOT:
            return f"Diagnoza wady: {output.get('defect_name', 'unknown')}"
        
        return "Akcja wykonana."
    
    def _generate_answer(
        self,
        query: str,
        context: str,
        steps: List[AgentStep]
    ) -> str:
        """Generuj odpowiedź na podstawie zebranego kontekstu."""
        
        # W pełnej implementacji użyłoby LLM
        # Tu zwracamy prosty szablon
        
        if not context:
            return "Nie znalazłem wystarczających informacji w bazie wiedzy."
        
        # Wyciągnij najważniejsze informacje
        answer_parts = []
        
        for step in steps:
            if step.action == AgentAction.QUERY_MATERIAL and step.action_output:
                output = step.action_output
                if output.get("found"):
                    answer_parts.append(
                        f"Dla materiału {output.get('material_id')}: "
                        f"temperatura stopu {output.get('melt_temp_c')}°C, "
                        f"temperatura formy {output.get('mold_temp_c')}°C."
                    )
                    if output.get("drying_required"):
                        answer_parts.append(
                            f"Wymagane suszenie: {output.get('drying_temp_c')}°C przez {output.get('drying_time_h')}h."
                        )
        
        if answer_parts:
            return " ".join(answer_parts)
        
        # Fallback do kontekstu
        return f"Na podstawie bazy wiedzy: {context[:500]}..."
    
    def _generate_clarification(
        self,
        query: str,
        steps: List[AgentStep]
    ) -> str:
        """Generuj pytanie doprecyzowujące."""
        
        # Sprawdź czego brakuje
        has_material = any(
            s.action == AgentAction.QUERY_MATERIAL and s.action_output and s.action_output.get("found")
            for s in steps
        )
        
        if not has_material:
            return "Jaki materiał jest używany w procesie?"
        
        return "Czy możesz podać więcej szczegółów?"


# =============================================================================
# SINGLETON
# =============================================================================

_pipeline: Optional[AgenticRAGPipeline] = None


def get_agentic_rag_pipeline(retriever=None) -> AgenticRAGPipeline:
    """Get singleton Agentic RAG pipeline."""
    global _pipeline
    if _pipeline is None:
        _pipeline = AgenticRAGPipeline(retriever)
    return _pipeline
