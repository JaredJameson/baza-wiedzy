"""
Corrective RAG (CRAG) Implementation.

Pełna implementacja Corrective RAG wg. paper "Corrective Retrieval Augmented Generation":
https://arxiv.org/abs/2401.15884

Główne komponenty:
1. Retrieval Evaluator - ocena relevantności pobranych dokumentów
2. Knowledge Refinement - filtrowanie i ekstrakcja istotnych fragmentów
3. Web Search Augmentation - fallback do zewnętrznej wiedzy
4. Query Transformation - przepisywanie zapytań (EXPAND, NARROW, REPHRASE, DECOMPOSE)

Workflow CRAG:
1. Retrieve documents
2. Evaluate relevance (CORRECT / INCORRECT / AMBIGUOUS)
3. If CORRECT: Refine and use
4. If INCORRECT: Transform query and retry OR use external knowledge
5. If AMBIGUOUS: Combine internal + external knowledge
"""

import logging
import asyncio
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime

logger = logging.getLogger(__name__)


# =============================================================================
# ENUMERATIONS
# =============================================================================

class RetrievalEvaluation(str, Enum):
    """Wynik ewaluacji pobranych dokumentów."""
    CORRECT = "correct"         # Dokumenty są relevantne
    INCORRECT = "incorrect"     # Dokumenty nie są relevantne
    AMBIGUOUS = "ambiguous"     # Częściowo relevantne


class QueryTransformationType(str, Enum):
    """Typ transformacji zapytania."""
    EXPAND = "expand"           # Rozszerz o synonimy/kontekst
    NARROW = "narrow"           # Zawęź do konkretnego aspektu
    REPHRASE = "rephrase"       # Przeformułuj
    DECOMPOSE = "decompose"     # Rozbij na pod-pytania


class KnowledgeSource(str, Enum):
    """Źródło wiedzy."""
    INTERNAL = "internal"       # Baza wiedzy ARGUS
    EXTERNAL = "external"       # Web search / zewnętrzne
    COMBINED = "combined"       # Połączone


# =============================================================================
# DATA CLASSES
# =============================================================================

@dataclass
class RetrievedDocument:
    """Pojedynczy pobrany dokument."""
    id: str
    content: str
    source: str
    score: float
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    # Wyniki ewaluacji
    relevance_score: float = 0.0
    is_relevant: bool = False
    key_sentences: List[str] = field(default_factory=list)


@dataclass
class CRAGResult:
    """Wynik przetwarzania CRAG."""
    query: str
    original_documents: List[RetrievedDocument]
    evaluation: RetrievalEvaluation
    
    # Po przetworzeniu
    refined_documents: List[RetrievedDocument] = field(default_factory=list)
    refined_content: str = ""
    
    # Transformacje
    query_transformations: List[Dict[str, str]] = field(default_factory=list)
    
    # Źródła
    knowledge_source: KnowledgeSource = KnowledgeSource.INTERNAL
    external_content: str = ""
    
    # Metryki
    processing_time_ms: int = 0
    iterations: int = 1
    confidence: float = 0.0


# =============================================================================
# RELEVANCE KEYWORDS (Domain-specific)
# =============================================================================

DOMAIN_KEYWORDS = {
    # Materiały
    "materials": [
        "PA", "PA6", "PA66", "PC", "ABS", "PP", "PE", "POM", "PBT", "PMMA", "PET",
        "poliamid", "poliwęglan", "polipropylen", "polietylen", "acetale",
        "GF", "włókno szklane", "glass fiber", "glass filled",
        "tworzywo", "granulat", "polimer", "polymer",
    ],
    
    # Wady
    "defects": [
        "niedolew", "short shot", "wypływka", "flash", "zapadnięcie", "sink mark",
        "smugi", "silver streak", "splay", "przypalenie", "burn", "diesel",
        "linia łączenia", "weld line", "pęcherze", "bubble", "void",
        "odkształcenie", "warpage", "skurcz", "shrinkage",
    ],
    
    # Parametry
    "parameters": [
        "temperatura", "temperature", "ciśnienie", "pressure", "prędkość", "speed",
        "czas", "time", "docisk", "holding", "wtrysk", "injection",
        "chłodzenie", "cooling", "cylinder", "barrel", "forma", "mold",
        "dawka", "shot", "poduszka", "cushion",
    ],
    
    # Procesy
    "process": [
        "wtrysk", "injection", "uplastycznianie", "plasticizing", "dozowanie", "metering",
        "suszenie", "drying", "przełączenie", "switchover", "wypychanie", "ejection",
    ],
    
    # Maszyny
    "machines": [
        "wtryskarka", "injection molding machine", "ENGEL", "ARBURG", "KRAUSS", "HAITIAN",
        "siła zwarcia", "clamping force", "objętość wtrysku", "shot volume",
        "ślimak", "screw", "dysza", "nozzle",
    ],
}

# Flatten for quick lookup
ALL_DOMAIN_KEYWORDS = set()
for keywords in DOMAIN_KEYWORDS.values():
    ALL_DOMAIN_KEYWORDS.update(k.lower() for k in keywords)


# =============================================================================
# CRAG SERVICE
# =============================================================================

class CRAGService:
    """
    Corrective RAG Service.
    
    Implementuje pełny workflow CRAG:
    1. Evaluate retrieved documents
    2. Refine knowledge (filter irrelevant)
    3. Transform query if needed
    4. Augment with external knowledge if needed
    """
    
    def __init__(
        self,
        relevance_threshold: float = 0.5,
        min_relevant_docs: int = 2,
        max_iterations: int = 3,
        use_external_search: bool = False,  # Czy używać web search
    ):
        self.relevance_threshold = relevance_threshold
        self.min_relevant_docs = min_relevant_docs
        self.max_iterations = max_iterations
        self.use_external_search = use_external_search
    
    async def process(
        self,
        query: str,
        documents: List[Dict[str, Any]],
        context: Optional[Dict[str, Any]] = None
    ) -> CRAGResult:
        """
        Główny proces CRAG.
        
        Args:
            query: Zapytanie użytkownika
            documents: Pobrane dokumenty (z retrievera)
            context: Opcjonalny kontekst (np. materiał, projekt)
        
        Returns:
            CRAGResult z przetworzonymi dokumentami
        """
        
        start_time = datetime.now()
        
        # Konwertuj dokumenty
        docs = [
            RetrievedDocument(
                id=doc.get("id", str(i)),
                content=doc.get("content", ""),
                source=doc.get("source", "unknown"),
                score=doc.get("score", 0.0),
                metadata=doc.get("metadata", {}),
            )
            for i, doc in enumerate(documents)
        ]
        
        # 1. Evaluate relevance
        evaluation, evaluated_docs = await self._evaluate_relevance(query, docs, context)
        
        result = CRAGResult(
            query=query,
            original_documents=docs,
            evaluation=evaluation,
        )
        
        # 2. Process based on evaluation
        if evaluation == RetrievalEvaluation.CORRECT:
            # Dokumenty są OK - refine and use
            result.refined_documents = [d for d in evaluated_docs if d.is_relevant]
            result.refined_content = self._extract_refined_content(result.refined_documents)
            result.knowledge_source = KnowledgeSource.INTERNAL
            result.confidence = self._calculate_confidence(result.refined_documents)
            
        elif evaluation == RetrievalEvaluation.INCORRECT:
            # Dokumenty nie pasują - transform query and/or use external
            transformed_query, transformation = self._transform_query(query, context)
            result.query_transformations.append({
                "type": transformation.value,
                "original": query,
                "transformed": transformed_query,
            })
            
            if self.use_external_search:
                # Use external knowledge
                result.external_content = await self._search_external(transformed_query)
                result.knowledge_source = KnowledgeSource.EXTERNAL
                result.confidence = 0.6  # Lower confidence for external
            else:
                # Return empty with transformed query suggestion
                result.refined_content = ""
                result.knowledge_source = KnowledgeSource.INTERNAL
                result.confidence = 0.2
            
        else:  # AMBIGUOUS
            # Częściowo relevantne - combine
            relevant_docs = [d for d in evaluated_docs if d.is_relevant]
            result.refined_documents = relevant_docs
            result.refined_content = self._extract_refined_content(relevant_docs)
            
            if self.use_external_search and len(relevant_docs) < self.min_relevant_docs:
                result.external_content = await self._search_external(query)
                result.knowledge_source = KnowledgeSource.COMBINED
            else:
                result.knowledge_source = KnowledgeSource.INTERNAL
            
            result.confidence = self._calculate_confidence(relevant_docs) * 0.8
        
        # Calculate processing time
        result.processing_time_ms = int((datetime.now() - start_time).total_seconds() * 1000)
        
        return result
    
    async def _evaluate_relevance(
        self,
        query: str,
        documents: List[RetrievedDocument],
        context: Optional[Dict[str, Any]] = None
    ) -> Tuple[RetrievalEvaluation, List[RetrievedDocument]]:
        """
        Ewaluacja relevantności dokumentów.
        
        Używa kombinacji:
        - Keyword matching (domain-specific)
        - Semantic similarity (score from retriever)
        - Context matching (jeśli podany)
        """
        
        query_lower = query.lower()
        query_keywords = set(query_lower.split())
        
        # Extract domain keywords from query
        query_domain_keywords = query_keywords.intersection(ALL_DOMAIN_KEYWORDS)
        
        relevant_count = 0
        
        for doc in documents:
            doc_lower = doc.content.lower()
            
            # 1. Retriever score (normalized to 0-1)
            retriever_score = min(doc.score, 1.0)
            
            # 2. Keyword overlap
            doc_keywords = set(doc_lower.split())
            keyword_overlap = len(query_keywords.intersection(doc_keywords)) / max(len(query_keywords), 1)
            
            # 3. Domain keyword matching
            doc_domain_keywords = doc_keywords.intersection(ALL_DOMAIN_KEYWORDS)
            domain_overlap = len(query_domain_keywords.intersection(doc_domain_keywords)) / max(len(query_domain_keywords), 1) if query_domain_keywords else 0.5
            
            # 4. Context matching (if provided)
            context_score = 0.5
            if context:
                if context.get("material_id"):
                    mat = context["material_id"].lower()
                    if mat in doc_lower:
                        context_score = 1.0
                if context.get("defect_type"):
                    defect = context["defect_type"].lower()
                    if defect in doc_lower:
                        context_score = 1.0
            
            # Combined relevance score
            doc.relevance_score = (
                retriever_score * 0.3 +
                keyword_overlap * 0.2 +
                domain_overlap * 0.3 +
                context_score * 0.2
            )
            
            doc.is_relevant = doc.relevance_score >= self.relevance_threshold
            
            if doc.is_relevant:
                relevant_count += 1
                # Extract key sentences
                doc.key_sentences = self._extract_key_sentences(doc.content, query)
        
        # Determine overall evaluation
        total_docs = len(documents)
        if total_docs == 0:
            return RetrievalEvaluation.INCORRECT, documents
        
        relevant_ratio = relevant_count / total_docs
        
        if relevant_ratio >= 0.6 and relevant_count >= self.min_relevant_docs:
            return RetrievalEvaluation.CORRECT, documents
        elif relevant_ratio <= 0.2 or relevant_count == 0:
            return RetrievalEvaluation.INCORRECT, documents
        else:
            return RetrievalEvaluation.AMBIGUOUS, documents
    
    def _extract_key_sentences(self, content: str, query: str) -> List[str]:
        """Wyciągnij kluczowe zdania z dokumentu."""
        
        query_words = set(query.lower().split())
        sentences = content.replace('\n', ' ').split('.')
        
        scored_sentences = []
        for sent in sentences:
            sent = sent.strip()
            if len(sent) < 20:
                continue
            
            sent_words = set(sent.lower().split())
            overlap = len(query_words.intersection(sent_words))
            domain_match = len(sent_words.intersection(ALL_DOMAIN_KEYWORDS))
            
            score = overlap * 2 + domain_match
            if score > 0:
                scored_sentences.append((score, sent))
        
        # Top 3 sentences
        scored_sentences.sort(key=lambda x: x[0], reverse=True)
        return [s[1] for s in scored_sentences[:3]]
    
    def _extract_refined_content(self, documents: List[RetrievedDocument]) -> str:
        """
        Wyciągnij i połącz refined content z dokumentów.
        
        Preferuje key_sentences jeśli dostępne, w przeciwnym razie cały content.
        """
        
        parts = []
        seen = set()
        
        for doc in documents:
            if doc.key_sentences:
                for sent in doc.key_sentences:
                    if sent not in seen:
                        parts.append(sent)
                        seen.add(sent)
            else:
                # Weź pierwsze 500 znaków
                snippet = doc.content[:500]
                if snippet not in seen:
                    parts.append(snippet)
                    seen.add(snippet)
        
        return "\n\n".join(parts)
    
    def _transform_query(
        self,
        query: str,
        context: Optional[Dict[str, Any]] = None
    ) -> Tuple[str, QueryTransformationType]:
        """
        Transformuj zapytanie gdy retrieval zawiódł.
        
        Strategie:
        - EXPAND: Dodaj synonimy i kontekst
        - NARROW: Skup na konkretnym aspekcie
        - REPHRASE: Użyj innych słów
        - DECOMPOSE: Rozbij na prostsze pytania
        """
        
        query_lower = query.lower()
        query_words = query_lower.split()
        
        # Detect query type and choose strategy
        
        # If query is too short -> EXPAND
        if len(query_words) < 3:
            expanded = self._expand_query(query, context)
            return expanded, QueryTransformationType.EXPAND
        
        # If query is complex (many words) -> NARROW or DECOMPOSE
        if len(query_words) > 10:
            # Try to extract main topic
            narrowed = self._narrow_query(query)
            return narrowed, QueryTransformationType.NARROW
        
        # If query contains domain terms but no results -> REPHRASE
        has_domain = any(w in ALL_DOMAIN_KEYWORDS for w in query_words)
        if has_domain:
            rephrased = self._rephrase_query(query)
            return rephrased, QueryTransformationType.REPHRASE
        
        # Default: EXPAND
        expanded = self._expand_query(query, context)
        return expanded, QueryTransformationType.EXPAND
    
    def _expand_query(self, query: str, context: Optional[Dict[str, Any]] = None) -> str:
        """Rozszerz zapytanie o kontekst i synonimy."""
        
        expansions = [query]
        
        # Add context
        if context:
            if context.get("material_id"):
                expansions.append(context["material_id"])
            if context.get("defect_type"):
                expansions.append(context["defect_type"])
        
        # Add Polish/English synonyms for common terms
        synonyms = {
            "niedolew": "short shot wypełnienie filling",
            "short shot": "niedolew wypełnienie incomplete filling",
            "wypływka": "flash nadlewka overclamping",
            "flash": "wypływka nadlewka",
            "temperatura": "temperature temp",
            "ciśnienie": "pressure bar",
            "srebrne smugi": "silver streaks splay moisture",
        }
        
        query_lower = query.lower()
        for term, syn in synonyms.items():
            if term in query_lower:
                expansions.append(syn)
                break
        
        return " ".join(expansions)
    
    def _narrow_query(self, query: str) -> str:
        """Zawęź zapytanie do głównego tematu."""
        
        # Extract nouns and domain keywords
        words = query.split()
        important_words = []
        
        for word in words:
            word_lower = word.lower().strip(".,?!")
            if word_lower in ALL_DOMAIN_KEYWORDS:
                important_words.append(word)
            elif len(word_lower) > 5 and word_lower[0].isupper():
                # Proper nouns
                important_words.append(word)
        
        if important_words:
            return " ".join(important_words[:5])
        
        # Fallback: first 5 words
        return " ".join(words[:5])
    
    def _rephrase_query(self, query: str) -> str:
        """Przeformułuj zapytanie."""
        
        # Simple rephrasing rules
        replacements = {
            "jak": "w jaki sposób",
            "dlaczego": "jaka jest przyczyna",
            "co to jest": "definicja",
            "ile": "jaka wartość",
            "how": "what is the method",
            "why": "what causes",
            "what is": "definition of",
        }
        
        rephrased = query.lower()
        for old, new in replacements.items():
            if rephrased.startswith(old):
                rephrased = new + rephrased[len(old):]
                break
        
        return rephrased
    
    async def _search_external(self, query: str) -> str:
        """
        Wyszukaj w zewnętrznych źródłach.
        
        W produkcji to by było web search API.
        Na razie zwraca placeholder.
        """
        
        # TODO: Integrate with web search API
        logger.info(f"External search requested for: {query}")
        
        return f"[External search results for: {query}]"
    
    def _calculate_confidence(self, documents: List[RetrievedDocument]) -> float:
        """Oblicz confidence score na podstawie dokumentów."""
        
        if not documents:
            return 0.0
        
        avg_relevance = sum(d.relevance_score for d in documents) / len(documents)
        doc_count_factor = min(len(documents) / self.min_relevant_docs, 1.0)
        
        return avg_relevance * 0.7 + doc_count_factor * 0.3


# =============================================================================
# FACTORY
# =============================================================================

_service: Optional[CRAGService] = None


def get_crag_service() -> CRAGService:
    """Get singleton CRAG service."""
    global _service
    if _service is None:
        _service = CRAGService()
    return _service


# =============================================================================
# UTILITY FUNCTIONS
# =============================================================================

async def apply_crag(
    query: str,
    documents: List[Dict[str, Any]],
    context: Optional[Dict[str, Any]] = None
) -> CRAGResult:
    """
    Convenience function to apply CRAG processing.
    
    Usage:
        result = await apply_crag(
            query="Jak wyeliminować srebrne smugi na PA66?",
            documents=retrieval_results,
            context={"material_id": "PA66", "defect_type": "silver_streaks"}
        )
    """
    
    service = get_crag_service()
    return await service.process(query, documents, context)
