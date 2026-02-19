"""
Adaptive RAG Implementation.

Adaptacyjny RAG dostosowujący strategię do złożoności zapytania:

1. Query Complexity Classifier - klasyfikacja zapytania (SIMPLE/MODERATE/COMPLEX)
2. Strategy Router - wybór strategii (DIRECT/RAG/MULTI_HOP)
3. Dynamic Parameter Tuning - dostosowanie parametrów retrieval
4. Cost/Latency Optimization - balansowanie jakości vs. wydajności

Inspirowane: "Adaptive-RAG: Learning to Adapt Retrieval-Augmented Large Language Models"
https://arxiv.org/abs/2403.14403
"""

import logging
import re
from typing import Dict, Any, Optional, List, Tuple, Callable
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime

logger = logging.getLogger(__name__)


# =============================================================================
# ENUMERATIONS
# =============================================================================

class QueryComplexity(str, Enum):
    """Złożoność zapytania."""
    SIMPLE = "simple"       # Proste pytanie, jedna odpowiedź
    MODERATE = "moderate"   # Wymaga kontekstu, kilka aspektów
    COMPLEX = "complex"     # Wieloaspektowe, wymaga rozumowania


class RetrievalStrategy(str, Enum):
    """Strategia retrieval."""
    NO_RETRIEVAL = "no_retrieval"   # Odpowiedz z wiedzy modelu
    SINGLE_HOP = "single_hop"       # Jeden retrieval
    MULTI_HOP = "multi_hop"         # Iteracyjny retrieval
    PARALLEL = "parallel"           # Równoległe zapytania


class ResponseMode(str, Enum):
    """Tryb generowania odpowiedzi."""
    DIRECT = "direct"               # Bezpośrednia odpowiedź
    SUMMARIZE = "summarize"         # Podsumuj dokumenty
    SYNTHESIZE = "synthesize"       # Syntezuj z wielu źródeł
    STEP_BY_STEP = "step_by_step"   # Krok po kroku z uzasadnieniem


# =============================================================================
# DATA CLASSES
# =============================================================================

@dataclass
class ClassificationResult:
    """Wynik klasyfikacji zapytania."""
    query: str
    complexity: QueryComplexity
    confidence: float
    features: Dict[str, Any] = field(default_factory=dict)
    reasoning: str = ""


@dataclass
class StrategyConfig:
    """Konfiguracja strategii dla danej złożoności."""
    retrieval_strategy: RetrievalStrategy
    response_mode: ResponseMode
    top_k: int
    rerank: bool
    use_crag: bool
    max_iterations: int
    chunk_overlap: int
    include_sources: bool


@dataclass
class AdaptiveRAGResult:
    """Wynik przetwarzania Adaptive RAG."""
    query: str
    classification: ClassificationResult
    strategy: StrategyConfig
    
    # Retrieval results
    documents: List[Dict[str, Any]] = field(default_factory=list)
    
    # Response
    response: str = ""
    sources: List[str] = field(default_factory=list)
    
    # Metrics
    retrieval_time_ms: int = 0
    total_time_ms: int = 0
    iterations_used: int = 1


# =============================================================================
# CLASSIFICATION FEATURES
# =============================================================================

# Wzorce prostych pytań
SIMPLE_PATTERNS = [
    r"^co to jest\s",
    r"^what is\s",
    r"^jaka jest\s",
    r"^what's the\s",
    r"^ile\s",
    r"^how much\s",
    r"^czy\s+\w+\s+jest",
    r"^is\s+\w+\s",
    r"^define\s",
    r"^definicja\s",
    r"^podaj\s",
    r"^give me\s",
]

# Wzorce złożonych pytań
COMPLEX_PATTERNS = [
    r"porównaj\s.*\s(z|i|oraz)\s",
    r"compare\s.*\s(with|and|to)\s",
    r"wyjaśnij\s.*\s(dlaczego|jak|kiedy)",
    r"explain\s.*\s(why|how|when)",
    r"jakie są\s.*\s(różnice|zależności|relacje)",
    r"what are\s.*\s(differences|relationships|impacts)",
    r"jak\s.*\s(wpływa|oddziałuje|zależy)",
    r"how\s.*\s(affects|impacts|depends)",
    r"przeanalizuj\s",
    r"analyze\s",
    r"opisz proces\s",
    r"describe the process\s",
    r"krok po kroku\s",
    r"step by step\s",
]

# Słowa kluczowe wskazujące na złożoność
COMPLEXITY_INDICATORS = {
    "simple": [
        "temperatura", "temperature", "ciśnienie", "pressure",
        "wartość", "value", "czas", "time", "jaki", "what",
        "ile", "how much", "czy", "is", "definicja", "definition",
    ],
    "moderate": [
        "jak ustawić", "how to set", "dlaczego", "why",
        "przyczyna", "cause", "rozwiązanie", "solution",
        "problem", "issue", "wada", "defect", "błąd", "error",
    ],
    "complex": [
        "porównaj", "compare", "optymalizuj", "optimize",
        "przeanalizuj", "analyze", "strategia", "strategy",
        "kompleksowy", "comprehensive", "wieloaspektowy", "multi",
        "zależności", "dependencies", "wpływ", "impact",
    ],
}

# Pytania wymagające wiedzy domenowej (bez retrieval)
NO_RETRIEVAL_PATTERNS = [
    r"^przywitaj\s",
    r"^hello\s",
    r"^cześć\s",
    r"^hi\s",
    r"^podsumuj\s*$",  # Podsumuj (bez kontekstu)
    r"^dzięki\s*$",
    r"^thanks\s*$",
]


# =============================================================================
# STRATEGY CONFIGURATIONS
# =============================================================================

STRATEGY_CONFIGS: Dict[QueryComplexity, StrategyConfig] = {
    
    QueryComplexity.SIMPLE: StrategyConfig(
        retrieval_strategy=RetrievalStrategy.SINGLE_HOP,
        response_mode=ResponseMode.DIRECT,
        top_k=3,
        rerank=False,
        use_crag=False,
        max_iterations=1,
        chunk_overlap=50,
        include_sources=False,
    ),
    
    QueryComplexity.MODERATE: StrategyConfig(
        retrieval_strategy=RetrievalStrategy.SINGLE_HOP,
        response_mode=ResponseMode.SUMMARIZE,
        top_k=7,
        rerank=True,
        use_crag=True,
        max_iterations=2,
        chunk_overlap=100,
        include_sources=True,
    ),
    
    QueryComplexity.COMPLEX: StrategyConfig(
        retrieval_strategy=RetrievalStrategy.MULTI_HOP,
        response_mode=ResponseMode.SYNTHESIZE,
        top_k=15,
        rerank=True,
        use_crag=True,
        max_iterations=3,
        chunk_overlap=150,
        include_sources=True,
    ),
}


# =============================================================================
# QUERY COMPLEXITY CLASSIFIER
# =============================================================================

class QueryComplexityClassifier:
    """
    Klasyfikator złożoności zapytań.
    
    Używa kombinacji:
    - Pattern matching (regex)
    - Keyword analysis
    - Structural features (długość, znaki zapytania)
    - Domain-specific heuristics
    """
    
    def __init__(self):
        self.simple_patterns = [re.compile(p, re.IGNORECASE) for p in SIMPLE_PATTERNS]
        self.complex_patterns = [re.compile(p, re.IGNORECASE) for p in COMPLEX_PATTERNS]
        self.no_retrieval_patterns = [re.compile(p, re.IGNORECASE) for p in NO_RETRIEVAL_PATTERNS]
    
    def classify(self, query: str) -> ClassificationResult:
        """
        Sklasyfikuj zapytanie.
        
        Returns:
            ClassificationResult z complexity i confidence
        """
        
        features = self._extract_features(query)
        
        # Check for no-retrieval patterns first
        if features["is_greeting"]:
            return ClassificationResult(
                query=query,
                complexity=QueryComplexity.SIMPLE,
                confidence=0.95,
                features=features,
                reasoning="Greeting or simple acknowledgment - no retrieval needed"
            )
        
        # Calculate complexity scores
        simple_score = self._calculate_simple_score(features)
        moderate_score = self._calculate_moderate_score(features)
        complex_score = self._calculate_complex_score(features)
        
        # Normalize scores
        total = simple_score + moderate_score + complex_score
        if total == 0:
            total = 1
        
        simple_prob = simple_score / total
        moderate_prob = moderate_score / total
        complex_prob = complex_score / total
        
        # Determine complexity
        if simple_prob >= max(moderate_prob, complex_prob):
            complexity = QueryComplexity.SIMPLE
            confidence = simple_prob
            reasoning = f"Simple query: short ({features['word_count']} words), direct question pattern"
        elif complex_prob >= moderate_prob:
            complexity = QueryComplexity.COMPLEX
            confidence = complex_prob
            reasoning = f"Complex query: multi-aspect ({features['question_marks']} questions), analytical keywords"
        else:
            complexity = QueryComplexity.MODERATE
            confidence = moderate_prob
            reasoning = f"Moderate query: requires context, problem-solving pattern"
        
        return ClassificationResult(
            query=query,
            complexity=complexity,
            confidence=confidence,
            features=features,
            reasoning=reasoning
        )
    
    def _extract_features(self, query: str) -> Dict[str, Any]:
        """Wyciągnij cechy z zapytania."""
        
        query_lower = query.lower()
        words = query_lower.split()
        
        return {
            "word_count": len(words),
            "char_count": len(query),
            "question_marks": query.count("?"),
            "commas": query.count(","),
            "conjunctions": sum(1 for w in words if w in ["i", "oraz", "lub", "and", "or", "but"]),
            "is_greeting": any(p.search(query) for p in self.no_retrieval_patterns),
            "matches_simple_pattern": any(p.search(query) for p in self.simple_patterns),
            "matches_complex_pattern": any(p.search(query) for p in self.complex_patterns),
            "simple_keywords": sum(1 for w in words if w in COMPLEXITY_INDICATORS["simple"]),
            "moderate_keywords": sum(1 for w in words if w in COMPLEXITY_INDICATORS["moderate"]),
            "complex_keywords": sum(1 for w in words if w in COMPLEXITY_INDICATORS["complex"]),
            "has_numbers": bool(re.search(r'\d', query)),
            "starts_with_how": query_lower.startswith(("jak ", "how ")),
            "starts_with_why": query_lower.startswith(("dlaczego ", "why ")),
            "starts_with_what": query_lower.startswith(("co ", "what ", "jaki ", "jaka ")),
        }
    
    def _calculate_simple_score(self, features: Dict[str, Any]) -> float:
        """Oblicz score dla SIMPLE."""
        
        score = 0.0
        
        # Short queries are simple
        if features["word_count"] <= 5:
            score += 3.0
        elif features["word_count"] <= 10:
            score += 1.5
        
        # Simple patterns
        if features["matches_simple_pattern"]:
            score += 2.0
        
        # Simple keywords
        score += features["simple_keywords"] * 0.5
        
        # Single question mark or none
        if features["question_marks"] <= 1:
            score += 1.0
        
        # Starts with what/is/define
        if features["starts_with_what"]:
            score += 1.0
        
        # Has numbers (often simple lookups)
        if features["has_numbers"]:
            score += 0.5
        
        return score
    
    def _calculate_moderate_score(self, features: Dict[str, Any]) -> float:
        """Oblicz score dla MODERATE."""
        
        score = 0.0
        
        # Medium length
        if 6 <= features["word_count"] <= 15:
            score += 2.0
        
        # Moderate keywords
        score += features["moderate_keywords"] * 1.0
        
        # Starts with how/why (problem-solving)
        if features["starts_with_how"]:
            score += 1.5
        if features["starts_with_why"]:
            score += 1.5
        
        # Some structure (commas)
        if features["commas"] == 1:
            score += 0.5
        
        return score
    
    def _calculate_complex_score(self, features: Dict[str, Any]) -> float:
        """Oblicz score dla COMPLEX."""
        
        score = 0.0
        
        # Long queries
        if features["word_count"] > 15:
            score += 2.0
        elif features["word_count"] > 10:
            score += 1.0
        
        # Complex patterns
        if features["matches_complex_pattern"]:
            score += 3.0
        
        # Complex keywords
        score += features["complex_keywords"] * 1.5
        
        # Multiple question marks (multi-part question)
        if features["question_marks"] > 1:
            score += features["question_marks"] * 0.5
        
        # Conjunctions (combining topics)
        score += features["conjunctions"] * 0.5
        
        # Multiple commas (complex structure)
        if features["commas"] > 1:
            score += features["commas"] * 0.3
        
        return score


# =============================================================================
# ADAPTIVE RAG SERVICE
# =============================================================================

class AdaptiveRAGService:
    """
    Serwis Adaptive RAG.
    
    Automatycznie dostosowuje strategię retrieval do złożoności zapytania.
    """
    
    def __init__(
        self,
        retriever: Optional[Any] = None,
        classifier: Optional[QueryComplexityClassifier] = None,
    ):
        self.classifier = classifier or QueryComplexityClassifier()
        self.retriever = retriever
        self.strategy_configs = STRATEGY_CONFIGS.copy()
    
    def classify_query(self, query: str) -> ClassificationResult:
        """Sklasyfikuj zapytanie."""
        return self.classifier.classify(query)
    
    def get_strategy(self, complexity: QueryComplexity) -> StrategyConfig:
        """Pobierz konfigurację strategii dla złożoności."""
        return self.strategy_configs[complexity]
    
    def get_retrieval_params(self, query: str) -> Dict[str, Any]:
        """
        Pobierz parametry retrieval na podstawie zapytania.
        
        Returns:
            Dict z parametrami dla retrievera
        """
        
        classification = self.classify_query(query)
        strategy = self.get_strategy(classification.complexity)
        
        return {
            "query": query,
            "top_k": strategy.top_k,
            "rerank": strategy.rerank,
            "use_crag": strategy.use_crag,
            "classification": {
                "complexity": classification.complexity.value,
                "confidence": classification.confidence,
                "reasoning": classification.reasoning,
            },
            "strategy": {
                "retrieval": strategy.retrieval_strategy.value,
                "response_mode": strategy.response_mode.value,
                "max_iterations": strategy.max_iterations,
            }
        }
    
    async def process(
        self,
        query: str,
        context: Optional[Dict[str, Any]] = None
    ) -> AdaptiveRAGResult:
        """
        Przetwórz zapytanie z Adaptive RAG.
        
        Args:
            query: Zapytanie użytkownika
            context: Opcjonalny kontekst
        
        Returns:
            AdaptiveRAGResult
        """
        
        start_time = datetime.now()
        
        # 1. Classify query
        classification = self.classify_query(query)
        strategy = self.get_strategy(classification.complexity)
        
        result = AdaptiveRAGResult(
            query=query,
            classification=classification,
            strategy=strategy,
        )
        
        # 2. Check if retrieval is needed
        if strategy.retrieval_strategy == RetrievalStrategy.NO_RETRIEVAL:
            result.response = "[Direct response - no retrieval needed]"
            result.total_time_ms = int((datetime.now() - start_time).total_seconds() * 1000)
            return result
        
        # 3. Perform retrieval
        if self.retriever:
            retrieval_start = datetime.now()
            
            try:
                if strategy.retrieval_strategy == RetrievalStrategy.MULTI_HOP:
                    documents = await self._multi_hop_retrieval(
                        query, strategy.top_k, strategy.max_iterations
                    )
                    result.iterations_used = strategy.max_iterations
                else:
                    documents = await self._single_retrieval(query, strategy.top_k)
                    result.iterations_used = 1
                
                result.documents = documents
                result.retrieval_time_ms = int(
                    (datetime.now() - retrieval_start).total_seconds() * 1000
                )
                
            except Exception as e:
                logger.error(f"Retrieval error: {e}")
                result.documents = []
        
        result.total_time_ms = int((datetime.now() - start_time).total_seconds() * 1000)
        return result
    
    async def _single_retrieval(self, query: str, top_k: int) -> List[Dict[str, Any]]:
        """Pojedynczy retrieval."""
        
        if not self.retriever:
            return []
        
        try:
            response = await self.retriever.retrieve(query, top_k=top_k)
            return [
                {
                    "content": r.content,
                    "score": r.combined_score,
                    "source": r.metadata.get("source", "unknown"),
                }
                for r in response.results
            ]
        except Exception as e:
            logger.error(f"Single retrieval error: {e}")
            return []
    
    async def _multi_hop_retrieval(
        self,
        query: str,
        top_k: int,
        max_iterations: int
    ) -> List[Dict[str, Any]]:
        """
        Multi-hop retrieval - iteracyjne wyszukiwanie.
        
        W każdej iteracji:
        1. Retrieve documents
        2. Extract follow-up questions/topics
        3. Retrieve more context
        """
        
        all_documents = []
        seen_ids = set()
        current_query = query
        
        for iteration in range(max_iterations):
            # Retrieve
            docs = await self._single_retrieval(current_query, top_k // max_iterations)
            
            # Add unique documents
            for doc in docs:
                doc_id = hash(doc.get("content", "")[:100])
                if doc_id not in seen_ids:
                    all_documents.append(doc)
                    seen_ids.add(doc_id)
            
            # Extract follow-up topics from retrieved content (simplified)
            if iteration < max_iterations - 1 and docs:
                # Use first doc to expand query
                first_content = docs[0].get("content", "")
                # Extract domain keywords for follow-up
                words = first_content.lower().split()
                follow_up_terms = [
                    w for w in words 
                    if w in COMPLEXITY_INDICATORS["moderate"] or w in COMPLEXITY_INDICATORS["complex"]
                ][:3]
                
                if follow_up_terms:
                    current_query = f"{query} {' '.join(follow_up_terms)}"
        
        return all_documents
    
    def update_strategy(
        self,
        complexity: QueryComplexity,
        config_updates: Dict[str, Any]
    ):
        """
        Zaktualizuj konfigurację strategii.
        
        Pozwala na runtime tuning.
        """
        
        current = self.strategy_configs[complexity]
        
        for key, value in config_updates.items():
            if hasattr(current, key):
                setattr(current, key, value)
        
        logger.info(f"Updated strategy for {complexity.value}: {config_updates}")


# =============================================================================
# FACTORY
# =============================================================================

_service: Optional[AdaptiveRAGService] = None


def get_adaptive_rag_service(retriever: Optional[Any] = None) -> AdaptiveRAGService:
    """Get singleton Adaptive RAG service."""
    global _service
    if _service is None:
        _service = AdaptiveRAGService(retriever=retriever)
    return _service


# =============================================================================
# UTILITY FUNCTIONS
# =============================================================================

def classify_query(query: str) -> Dict[str, Any]:
    """
    Quick classification of query complexity.
    
    Usage:
        result = classify_query("Jak wyeliminować srebrne smugi?")
        logger.info(result["complexity"])  # "moderate"
    """
    
    classifier = QueryComplexityClassifier()
    result = classifier.classify(query)
    
    return {
        "query": query,
        "complexity": result.complexity.value,
        "confidence": result.confidence,
        "reasoning": result.reasoning,
        "strategy": {
            "top_k": STRATEGY_CONFIGS[result.complexity].top_k,
            "rerank": STRATEGY_CONFIGS[result.complexity].rerank,
            "use_crag": STRATEGY_CONFIGS[result.complexity].use_crag,
        }
    }


def get_adaptive_params(query: str) -> Dict[str, Any]:
    """
    Get adaptive retrieval parameters for query.
    
    Usage:
        params = get_adaptive_params("Compare PA66 with PC for high-temp applications")
        retriever.retrieve(query, top_k=params["top_k"], ...)
    """
    
    service = get_adaptive_rag_service()
    return service.get_retrieval_params(query)
