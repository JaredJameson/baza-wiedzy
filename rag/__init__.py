"""
ARGUS RAG Module.

Complete RAG (Retrieval-Augmented Generation) implementation with advanced patterns:

Patterns:
- Adaptive RAG: Dynamic strategy selection based on query complexity
- Corrective RAG (CRAG): Verification and correction of retrieved documents
- Agentic RAG: Iterative retrieve-reason-retrieve with tools
- Self-RAG: Answer verification and hallucination detection

Components:
- HybridRetriever: BM25 + Dense vector search with RRF fusion
- ContextualChunker: Semantic chunking with context preservation
- Indexer: Document indexing with metadata
- Embeddings: OpenAI/local embedding generation
- Orchestrator: Unified orchestrator for all patterns
"""

from argus.rag.hybrid_retriever import HybridRetriever, SearchStrategy
from argus.rag.embeddings import embed_query, embed_texts as embed_documents
from argus.rag.indexer import KnowledgeIndexer as DocumentIndexer

# Advanced patterns
try:
    from argus.rag.adaptive_rag import AdaptiveRAGPipeline, get_adaptive_rag_pipeline
except ImportError:
    AdaptiveRAGPipeline = None
    get_adaptive_rag_pipeline = None

try:
    from argus.rag.crag import CRAGPipeline
except ImportError:
    CRAGPipeline = None

try:
    from argus.rag.agentic_rag import AgenticRAGPipeline, get_agentic_rag_pipeline
except ImportError:
    AgenticRAGPipeline = None
    get_agentic_rag_pipeline = None

try:
    from argus.rag.orchestrator import RAGOrchestrator, get_rag_orchestrator, OrchestratorConfig
except ImportError:
    RAGOrchestrator = None
    get_rag_orchestrator = None
    OrchestratorConfig = None


__all__ = [
    # Core
    "HybridRetriever",
    "SearchStrategy",
    "embed_query",
    "embed_documents",
    "DocumentIndexer",
    
    # Advanced patterns
    "AdaptiveRAGPipeline",
    "get_adaptive_rag_pipeline",
    "CRAGPipeline",
    "AgenticRAGPipeline",
    "get_agentic_rag_pipeline",
    
    # Orchestrator
    "RAGOrchestrator",
    "get_rag_orchestrator",
    "OrchestratorConfig",
]
