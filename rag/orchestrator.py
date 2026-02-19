"""
RAG Orchestrator.

Ujednolicony orchestrator łączący wszystkie wzorce RAG:
- Adaptive RAG - dynamiczny dobór strategii
- Corrective RAG (CRAG) - weryfikacja i korekcja wyników
- Agentic RAG - iteracyjny retrieve-reason-retrieve
- Self-RAG - weryfikacja odpowiedzi

Orchestrator automatycznie wybiera najlepszy wzorzec na podstawie:
1. Typu i złożoności zapytania
2. Dostępnych zasobów
3. Wymagań jakościowych
4. Ograniczeń czasowych

Flow:
1. Analyze query (Adaptive RAG Query Analyzer)
2. Select RAG pattern
3. Execute selected pattern
4. Apply Self-RAG verification
5. Return final response
"""

import logging
import asyncio
from typing import Dict, Any, Optional, List, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

logger = logging.getLogger(__name__)


# =============================================================================
# IMPORTS
# =============================================================================

try:
    from argus.rag.adaptive_rag import (
        AdaptiveRAGPipeline, QueryAnalyzer, QueryType, 
        QueryComplexity, RetrievalStrategy
    )
    ADAPTIVE_AVAILABLE = True
except ImportError:
    ADAPTIVE_AVAILABLE = False
    logger.warning("Adaptive RAG not available")

try:
    from argus.rag.crag import CRAGPipeline
    CRAG_AVAILABLE = True
except ImportError:
    CRAG_AVAILABLE = False
    logger.warning("CRAG not available")

try:
    from argus.rag.agentic_rag import AgenticRAGPipeline, ConfidenceLevel
    AGENTIC_AVAILABLE = True
except ImportError:
    AGENTIC_AVAILABLE = False
    logger.warning("Agentic RAG not available")

try:
    from argus.rag.hybrid_retriever import HybridRetriever
    RETRIEVER_AVAILABLE = True
except ImportError:
    RETRIEVER_AVAILABLE = False
    logger.warning("Hybrid Retriever not available")


# =============================================================================
# ENUMERATIONS
# =============================================================================

class RAGPattern(str, Enum):
    """Wzorzec RAG."""
    SIMPLE = "simple"           # Prosty retrieve + generate
    ADAPTIVE = "adaptive"       # Adaptive RAG
    CORRECTIVE = "corrective"   # CRAG
    AGENTIC = "agentic"         # Agentic RAG
    HYBRID = "hybrid"           # Kombinacja wzorców


class QualityLevel(str, Enum):
    """Wymagany poziom jakości."""
    FAST = "fast"           # Szybka odpowiedź, niższa jakość
    BALANCED = "balanced"   # Zbalansowane
    HIGH = "high"           # Wysoka jakość, dłużej


# =============================================================================
# DATA CLASSES
# =============================================================================

@dataclass
class OrchestratorConfig:
    """Konfiguracja orchestratora."""
    default_pattern: RAGPattern = RAGPattern.ADAPTIVE
    quality_level: QualityLevel = QualityLevel.BALANCED
    
    # Timeouty
    max_total_time_ms: int = 10000
    max_retrieval_time_ms: int = 3000
    
    # Progi
    min_confidence_threshold: float = 0.5
    use_crag_verification: bool = True
    
    # Feature flags
    enable_agentic: bool = True
    enable_crag: bool = True
    enable_self_rag: bool = True


@dataclass
class OrchestratorResult:
    """Wynik orchestratora."""
    query: str
    answer: str

    # Pattern użyty
    pattern_used: RAGPattern
    pattern_reason: str

    # Kontekst
    context: str = ""
    sources: List[Dict[str, Any]] = field(default_factory=list)

    # Jakość
    confidence_score: float = 0.0
    verified: bool = False
    verification_notes: str = ""

    # Metryki
    total_time_ms: int = 0
    retrieval_time_ms: int = 0
    generation_time_ms: int = 0

    # Debugging
    steps: List[Dict[str, Any]] = field(default_factory=list)

    @property
    def confidence(self) -> float:
        """Alias for confidence_score for compatibility."""
        return self.confidence_score


# =============================================================================
# PATTERN SELECTOR
# =============================================================================

class PatternSelector:
    """
    Wybiera optymalny wzorzec RAG.
    
    Logika wyboru:
    - SIMPLE: proste fakty, krótkie odpowiedzi
    - ADAPTIVE: standardowe zapytania
    - CORRECTIVE: gdy potrzeba weryfikacji
    - AGENTIC: złożone, wieloetapowe zapytania
    """
    
    def select_pattern(
        self,
        query_type: str,
        complexity: str,
        config: OrchestratorConfig
    ) -> Tuple[RAGPattern, str]:
        """
        Wybierz wzorzec na podstawie analizy zapytania.
        
        Returns:
            (pattern, reason)
        """
        
        # Quality level modyfikuje wybór
        if config.quality_level == QualityLevel.FAST:
            return RAGPattern.SIMPLE, "Fast mode - simple retrieval"
        
        # Conversational - bez RAG
        if query_type == "conversational":
            return RAGPattern.SIMPLE, "Conversational query - minimal retrieval"
        
        # Complex/Expert - Agentic
        if complexity in ["complex", "expert"] and config.enable_agentic:
            return RAGPattern.AGENTIC, "Complex query - using agentic reasoning"
        
        # Diagnostic - CRAG dla weryfikacji
        if query_type == "diagnostic" and config.enable_crag:
            return RAGPattern.CORRECTIVE, "Diagnostic query - using CRAG for verification"
        
        # Comparative - Agentic dla wielu źródeł
        if query_type == "comparative" and config.enable_agentic:
            return RAGPattern.AGENTIC, "Comparative query - using agentic multi-source"
        
        # Default - Adaptive
        return RAGPattern.ADAPTIVE, "Standard query - using adaptive RAG"


# =============================================================================
# SELF-RAG VERIFIER
# =============================================================================

class SelfRAGVerifier:
    """
    Weryfikator Self-RAG.
    
    Sprawdza:
    1. Czy odpowiedź jest spójna z kontekstem
    2. Czy odpowiedź jest kompletna
    3. Czy nie ma halucynacji
    """
    
    async def verify(
        self,
        query: str,
        answer: str,
        context: str,
        sources: List[Dict[str, Any]]
    ) -> Tuple[bool, float, str]:
        """
        Weryfikuj odpowiedź.
        
        Returns:
            (is_verified, confidence_adjustment, notes)
        """
        
        notes = []
        confidence_adjustment = 0.0
        
        # 1. Check answer length
        if len(answer) < 20:
            notes.append("Answer very short")
            confidence_adjustment -= 0.1
        
        # 2. Check if answer mentions concepts from query
        query_words = set(query.lower().split())
        answer_words = set(answer.lower().split())
        overlap = len(query_words & answer_words)
        
        if overlap < 2:
            notes.append("Low query-answer overlap")
            confidence_adjustment -= 0.1
        
        # 3. Check if context was used
        if context and len(context) > 100:
            # Check overlap between answer and context
            context_words = set(context.lower().split())
            context_overlap = len(answer_words & context_words)
            
            if context_overlap > 5:
                notes.append("Answer grounded in context")
                confidence_adjustment += 0.1
            else:
                notes.append("Answer may not be grounded in context")
                confidence_adjustment -= 0.1
        
        # 4. Check sources
        if sources and len(sources) >= 2:
            notes.append(f"Multiple sources used ({len(sources)})")
            confidence_adjustment += 0.05
        
        # Determine if verified
        is_verified = confidence_adjustment >= 0
        
        return is_verified, confidence_adjustment, "; ".join(notes)


# =============================================================================
# RAG ORCHESTRATOR
# =============================================================================

class RAGOrchestrator:
    """
    Główny orchestrator RAG.
    
    Łączy wszystkie wzorce i automatycznie wybiera najlepszy.
    """
    
    def __init__(
        self,
        config: Optional[OrchestratorConfig] = None,
        retriever = None
    ):
        self.config = config or OrchestratorConfig()
        self.retriever = retriever
        
        self.pattern_selector = PatternSelector()
        self.verifier = SelfRAGVerifier()
        
        # Inicjalizuj pipelines
        self._init_pipelines()
    
    def _init_pipelines(self):
        """Inicjalizuj dostępne pipelines."""
        
        self.adaptive_pipeline = None
        self.crag_pipeline = None
        self.agentic_pipeline = None
        
        if ADAPTIVE_AVAILABLE:
            try:
                self.adaptive_pipeline = AdaptiveRAGPipeline()
                self.query_analyzer = QueryAnalyzer()
            except Exception as e:
                logger.warning(f"Failed to init Adaptive RAG: {e}")
        
        if CRAG_AVAILABLE:
            try:
                from argus.rag.crag import CRAGPipeline
                self.crag_pipeline = CRAGPipeline()
            except Exception as e:
                logger.warning(f"Failed to init CRAG: {e}")
        
        if AGENTIC_AVAILABLE:
            try:
                self.agentic_pipeline = AgenticRAGPipeline(self.retriever)
            except Exception as e:
                logger.warning(f"Failed to init Agentic RAG: {e}")
    
    async def process(
        self,
        query: str,
        override_pattern: Optional[RAGPattern] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> OrchestratorResult:
        """
        Przetwórz zapytanie przez orchestrator.
        
        Args:
            query: Zapytanie użytkownika
            override_pattern: Opcjonalne wymuszenie wzorca
            metadata: Dodatkowe metadane (np. material_id, project_id)
        
        Returns:
            OrchestratorResult z odpowiedzią
        """
        
        start_time = datetime.now()
        
        result = OrchestratorResult(
            query=query,
            answer="",
            pattern_used=RAGPattern.SIMPLE,
            pattern_reason="",
        )
        
        steps = []
        
        # 1. ANALYZE QUERY
        query_type = "factual"
        complexity = "simple"
        
        if ADAPTIVE_AVAILABLE and self.query_analyzer:
            try:
                analysis = await self.query_analyzer.analyze(query)
                query_type = analysis.query_type.value
                complexity = analysis.complexity.value
                
                steps.append({
                    "step": "analyze",
                    "query_type": query_type,
                    "complexity": complexity,
                })
            except Exception as e:
                logger.warning(f"Query analysis failed: {e}")
        
        # 2. SELECT PATTERN
        if override_pattern:
            pattern = override_pattern
            reason = f"Pattern override: {override_pattern.value}"
        else:
            pattern, reason = self.pattern_selector.select_pattern(
                query_type, complexity, self.config
            )
        
        result.pattern_used = pattern
        result.pattern_reason = reason
        
        steps.append({
            "step": "select_pattern",
            "pattern": pattern.value,
            "reason": reason,
        })
        
        # 3. EXECUTE PATTERN
        retrieval_start = datetime.now()
        
        try:
            if pattern == RAGPattern.AGENTIC and self.agentic_pipeline:
                # Agentic RAG
                intent = self._determine_intent(query_type, metadata)
                agentic_result = await self.agentic_pipeline.process(
                    query=query,
                    intent=intent,
                    max_iterations=5,
                    min_confidence=self.config.min_confidence_threshold,
                )
                
                result.answer = agentic_result.answer
                result.context = agentic_result.context_used
                result.sources = agentic_result.sources
                result.confidence_score = agentic_result.confidence_score
                
                steps.append({
                    "step": "agentic_rag",
                    "iterations": agentic_result.total_iterations,
                    "confidence": agentic_result.confidence_score,
                })
                
            elif pattern == RAGPattern.CORRECTIVE and self.crag_pipeline:
                # CRAG
                # Najpierw retrieve
                documents = await self._retrieve(query)
                
                crag_result = await self.crag_pipeline.process(
                    query=query,
                    retrieved_docs=[
                        {"id": d.document_id, "content": d.content, "score": d.combined_score}
                        for d in documents
                    ] if documents else []
                )
                
                result.context = crag_result.refined_content
                result.confidence_score = crag_result.confidence
                result.answer = self._generate_answer(query, crag_result.refined_content)
                
                steps.append({
                    "step": "crag",
                    "evaluation": crag_result.evaluation.value if hasattr(crag_result, 'evaluation') else "unknown",
                    "confidence": crag_result.confidence,
                })
                
            elif pattern == RAGPattern.ADAPTIVE and self.adaptive_pipeline:
                # Adaptive RAG
                adaptive_result = await self.adaptive_pipeline.process(
                    query=query,
                    retriever=self.retriever,
                )
                
                result.context = adaptive_result.context
                result.sources = adaptive_result.sources
                result.confidence_score = adaptive_result.context_relevance_score
                result.answer = self._generate_answer(query, adaptive_result.context)
                
                steps.append({
                    "step": "adaptive_rag",
                    "strategy": adaptive_result.selected_strategy.strategy.value,
                    "relevance": adaptive_result.context_relevance_score,
                })
                
            else:
                # Simple RAG fallback
                documents = await self._retrieve(query)
                
                if documents:
                    result.context = "\n\n".join([d.content for d in documents[:3]])
                    result.sources = [
                        {"id": d.document_id, "score": d.combined_score}
                        for d in documents[:3]
                    ]
                    result.confidence_score = 0.6
                
                result.answer = self._generate_answer(query, result.context)
                
                steps.append({
                    "step": "simple_rag",
                    "documents": len(documents) if documents else 0,
                })
                
        except Exception as e:
            logger.exception(f"Pattern execution failed: {e}")
            result.answer = f"Przepraszam, wystąpił błąd podczas przetwarzania: {str(e)}"
            result.confidence_score = 0.0
            
            steps.append({
                "step": "error",
                "error": str(e),
            })
        
        result.retrieval_time_ms = int((datetime.now() - retrieval_start).total_seconds() * 1000)
        
        # 4. SELF-RAG VERIFICATION
        if self.config.enable_self_rag and result.answer:
            try:
                verified, conf_adj, notes = await self.verifier.verify(
                    query, result.answer, result.context, result.sources
                )
                
                result.verified = verified
                result.confidence_score = max(0, min(1, result.confidence_score + conf_adj))
                result.verification_notes = notes
                
                steps.append({
                    "step": "self_rag_verify",
                    "verified": verified,
                    "adjustment": conf_adj,
                    "notes": notes,
                })
                
            except Exception as e:
                logger.warning(f"Self-RAG verification failed: {e}")
        
        # 5. FINALIZE
        result.total_time_ms = int((datetime.now() - start_time).total_seconds() * 1000)
        result.steps = steps
        
        logger.info(
            f"Orchestrator: pattern={result.pattern_used.value}, "
            f"confidence={result.confidence_score:.2f}, "
            f"time={result.total_time_ms}ms"
        )
        
        return result

    async def execute(
        self,
        query: str,
        company_id: Optional[str] = None,
        quality_level: Optional[Any] = None,
        pattern_override: Optional[RAGPattern] = None
    ) -> OrchestratorResult:
        """
        Execute RAG orchestration (alias for process with extended params).

        Args:
            query: User query
            company_id: Optional company filter
            quality_level: Optional quality level (FAST, BALANCED, HIGH)
            pattern_override: Optional pattern to force

        Returns:
            OrchestratorResult with answer and sources
        """
        # Map quality_level to config adjustments if needed
        metadata = {}
        if company_id:
            metadata["company_id"] = company_id
        if quality_level:
            metadata["quality_level"] = str(quality_level)

        return await self.process(
            query=query,
            override_pattern=pattern_override,
            metadata=metadata if metadata else None
        )

    async def _retrieve(self, query: str, top_k: int = 5):
        """Wykonaj retrieve z dostępnego retrievera."""
        
        if self.retriever is None:
            return []
        
        try:
            results = await self.retriever.retrieve(query=query, top_k=top_k)
            return results.results
        except Exception as e:
            logger.error(f"Retrieval failed: {e}")
            return []
    
    def _determine_intent(
        self,
        query_type: str,
        metadata: Optional[Dict[str, Any]]
    ) -> str:
        """Określ intent dla agentic RAG."""
        
        intent_map = {
            "factual": "get_information",
            "procedural": "get_instructions",
            "diagnostic": "diagnose_problem",
            "comparative": "compare_options",
            "analytical": "analyze_data",
        }
        
        return intent_map.get(query_type, "general")
    
    def _generate_answer(self, query: str, context: str) -> str:
        """
        Generuj odpowiedź na podstawie kontekstu.
        
        W pełnej implementacji użyłoby LLM.
        Tu zwracamy szablon.
        """
        
        if not context:
            return "Nie znalazłem wystarczających informacji w bazie wiedzy."
        
        # Proste formatowanie
        answer = f"Na podstawie bazy wiedzy:\n\n{context[:1000]}"
        
        if len(context) > 1000:
            answer += "\n\n[...więcej informacji dostępnych w źródłach]"
        
        return answer
    
    def get_available_patterns(self) -> Dict[str, bool]:
        """Zwróć informacje o dostępnych wzorcach."""
        
        return {
            "simple": True,
            "adaptive": self.adaptive_pipeline is not None,
            "corrective": self.crag_pipeline is not None,
            "agentic": self.agentic_pipeline is not None,
            "hybrid_retriever": self.retriever is not None,
        }


# =============================================================================
# FACTORY
# =============================================================================

_orchestrator: Optional[RAGOrchestrator] = None


async def get_rag_orchestrator(
    db,
    config: Optional[OrchestratorConfig] = None
) -> RAGOrchestrator:
    """
    Get RAG orchestrator instance with database session.

    Args:
        db: AsyncSession database connection
        config: Optional orchestrator config

    Returns:
        Configured RAGOrchestrator
    """
    # Create retriever with db session
    if RETRIEVER_AVAILABLE:
        from argus.rag.hybrid_retriever import HybridRetriever
        retriever = HybridRetriever(db)
    else:
        retriever = None

    return RAGOrchestrator(config, retriever)


def create_rag_orchestrator(
    config: Optional[OrchestratorConfig] = None,
    retriever = None
) -> RAGOrchestrator:
    """Create new RAG orchestrator instance."""
    return RAGOrchestrator(config, retriever)
