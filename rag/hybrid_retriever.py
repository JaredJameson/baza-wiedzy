"""
Hybrid Retriever.

Combines BM25 sparse search with dense vector search using Reciprocal Rank Fusion.
"""

import logging
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum
import asyncio

from rank_bm25 import BM25Okapi
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from argus.db.models import Embedding, EmbeddingType
from argus.rag.embeddings import embed_query
from argus.config import settings

logger = logging.getLogger(__name__)


# =============================================================================
# ADAPTIVE RAG PARAMETERS
# =============================================================================

class QueryComplexity(Enum):
    """Query complexity levels for adaptive retrieval."""
    SIMPLE = "simple"
    MODERATE = "moderate"
    COMPLEX = "complex"


def get_adaptive_params(complexity: QueryComplexity) -> Dict[str, Any]:
    """
    Get adaptive retrieval parameters based on query complexity.
    
    Simple queries: Fast lookup, fewer documents
    Complex queries: Comprehensive search, more documents, reranking
    """
    
    if complexity == QueryComplexity.SIMPLE:
        return {
            "top_k": 3,
            "candidates_multiplier": 2,
            "strategy": SearchStrategy.DENSE_ONLY,  # Faster
            "rerank": False,
            "multi_hop": False
        }
    elif complexity == QueryComplexity.MODERATE:
        return {
            "top_k": 7,
            "candidates_multiplier": 3,
            "strategy": SearchStrategy.HYBRID,
            "rerank": True,
            "multi_hop": False
        }
    else:  # COMPLEX
        return {
            "top_k": 15,
            "candidates_multiplier": 4,
            "strategy": SearchStrategy.HYBRID,
            "rerank": True,
            "multi_hop": True,
            "max_hops": 2
        }


class SearchStrategy(Enum):
    """Search strategy options."""
    DENSE_ONLY = "dense_only"
    SPARSE_ONLY = "sparse_only"
    HYBRID = "hybrid"


@dataclass
class RetrievalResult:
    """Single retrieval result."""
    document_id: str
    content: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    dense_score: float = 0.0
    sparse_score: float = 0.0
    combined_score: float = 0.0
    dense_rank: int = 0
    sparse_rank: int = 0


@dataclass
class RetrievalResponse:
    """Complete retrieval response."""
    results: List[RetrievalResult]
    query: str
    strategy: SearchStrategy
    total_candidates: int


class HybridRetriever:
    """
    Hybrid retrieval combining BM25 and dense vectors.
    
    Uses Reciprocal Rank Fusion (RRF) for combining rankings.
    
    Features:
    - BM25 sparse retrieval
    - pgvector dense retrieval
    - RRF fusion with k=60
    - Filtering by embedding type and company
    - Metadata filtering
    """
    
    def __init__(
        self,
        db: AsyncSession,
        rrf_k: int = 60,
        dense_weight: float = 0.5,
        sparse_weight: float = 0.5
    ):
        """
        Initialize retriever.
        
        Args:
            db: Database session
            rrf_k: RRF constant (default 60)
            dense_weight: Weight for dense scores
            sparse_weight: Weight for sparse scores
        """
        self.db = db
        self.rrf_k = rrf_k
        self.dense_weight = dense_weight
        self.sparse_weight = sparse_weight
        
        # BM25 index (built on first query)
        self._bm25_index: Optional[BM25Okapi] = None
        self._bm25_docs: List[Dict] = []
        self._bm25_company_id: Optional[str] = None
        self._bm25_types: Optional[List[EmbeddingType]] = None
    
    async def retrieve(
        self,
        query: str,
        top_k: int = 10,
        embedding_types: Optional[List[EmbeddingType]] = None,
        company_id: Optional[str] = None,
        strategy: SearchStrategy = SearchStrategy.HYBRID,
        metadata_filter: Optional[Dict] = None
    ) -> RetrievalResponse:
        """
        Retrieve relevant documents for query.
        
        Args:
            query: Search query
            top_k: Number of results to return
            embedding_types: Filter by embedding type
            company_id: Filter by company
            strategy: Search strategy (hybrid, dense_only, sparse_only)
            metadata_filter: Additional metadata filters
        
        Returns:
            RetrievalResponse with ranked results
        """
        
        logger.info(f"Retrieving for: '{query[:50]}...', strategy={strategy.value}")
        
        # Get more candidates than top_k for fusion
        candidates_k = top_k * 3
        
        if strategy == SearchStrategy.DENSE_ONLY:
            dense_results = await self._dense_search(
                query, candidates_k, embedding_types, company_id, metadata_filter
            )
            # Set combined_score to dense_score
            for r in dense_results:
                r.combined_score = r.dense_score
            results = dense_results[:top_k]

        elif strategy == SearchStrategy.SPARSE_ONLY:
            sparse_results = await self._sparse_search(
                query, candidates_k, embedding_types, company_id
            )
            # Set combined_score to sparse_score
            for r in sparse_results:
                r.combined_score = r.sparse_score
            results = sparse_results[:top_k]
            
        else:  # HYBRID
            # Run both searches in parallel
            dense_task = self._dense_search(
                query, candidates_k, embedding_types, company_id, metadata_filter
            )
            sparse_task = self._sparse_search(
                query, candidates_k, embedding_types, company_id
            )
            
            dense_results, sparse_results = await asyncio.gather(
                dense_task, sparse_task
            )
            
            # Fuse results with RRF
            results = self._reciprocal_rank_fusion(
                dense_results, sparse_results, top_k
            )
        
        return RetrievalResponse(
            results=results,
            query=query,
            strategy=strategy,
            total_candidates=len(results)
        )
    
    async def _dense_search(
        self,
        query: str,
        top_k: int,
        embedding_types: Optional[List[EmbeddingType]],
        company_id: Optional[str],
        metadata_filter: Optional[Dict] = None
    ) -> List[RetrievalResult]:
        """
        Dense vector search using pgvector.

        Uses cosine similarity with HNSW index.
        """

        # Get query embedding
        query_embedding = await embed_query(query)

        # Build query - use f-strings since asyncpg doesn't support named params
        vector_str = f"[{','.join(str(x) for x in query_embedding)}]"

        # Base query with cosine distance
        sql = f"""
            SELECT
                id::text,
                content,
                meta_data,
                embedding_type,
                1 - (embedding <=> '{vector_str}'::vector) as similarity
            FROM embeddings
            WHERE 1=1
        """

        # Add filters (inline values since asyncpg doesn't support named params)
        # Use t.name (CORE_KB) not t.value (core_kb) - PostgreSQL enum stores names
        if embedding_types:
            type_values = "', '".join(t.name for t in embedding_types)
            sql += f" AND embedding_type IN ('{type_values}')"

        if company_id:
            sql += f" AND (company_id = '{company_id}' OR company_id IS NULL)"

        if metadata_filter:
            for key, value in metadata_filter.items():
                escaped_value = str(value).replace("'", "''")
                sql += f" AND meta_data->>'{key}' = '{escaped_value}'"

        sql += f" ORDER BY embedding <=> '{vector_str}'::vector LIMIT {top_k}"

        result = await self.db.execute(text(sql))
        rows = result.fetchall()
        
        results = []
        for rank, row in enumerate(rows, 1):
            results.append(RetrievalResult(
                document_id=row[0],
                content=row[1],
                metadata=row[2] or {},
                dense_score=float(row[4]),
                dense_rank=rank
            ))
        
        logger.debug(f"Dense search returned {len(results)} results")
        return results
    
    async def _sparse_search(
        self,
        query: str,
        top_k: int,
        embedding_types: Optional[List[EmbeddingType]],
        company_id: Optional[str]
    ) -> List[RetrievalResult]:
        """
        Sparse BM25 search.
        
        Builds index from database on first call, then reuses.
        """
        
        # Check if we need to rebuild BM25 index
        need_rebuild = (
            self._bm25_index is None or
            self._bm25_company_id != company_id or
            self._bm25_types != embedding_types
        )
        
        if need_rebuild:
            await self._build_bm25_index(embedding_types, company_id)
        
        if not self._bm25_index or not self._bm25_docs:
            return []
        
        # Tokenize query
        query_tokens = self._tokenize(query)
        
        # Get BM25 scores
        scores = self._bm25_index.get_scores(query_tokens)
        
        # Get top results
        top_indices = sorted(
            range(len(scores)),
            key=lambda i: scores[i],
            reverse=True
        )[:top_k]
        
        results = []
        for rank, idx in enumerate(top_indices, 1):
            if scores[idx] > 0:
                doc = self._bm25_docs[idx]
                results.append(RetrievalResult(
                    document_id=doc["id"],
                    content=doc["content"],
                    metadata=doc.get("metadata", {}),
                    sparse_score=float(scores[idx]),
                    sparse_rank=rank
                ))
        
        logger.debug(f"Sparse search returned {len(results)} results")
        return results
    
    async def _build_bm25_index(
        self,
        embedding_types: Optional[List[EmbeddingType]],
        company_id: Optional[str]
    ):
        """Build BM25 index from database."""
        
        logger.info("Building BM25 index...")
        
        # Fetch documents
        query = select(Embedding.id, Embedding.content, Embedding.meta_data)
        
        if embedding_types:
            query = query.where(Embedding.embedding_type.in_(embedding_types))
        
        if company_id:
            query = query.where(
                (Embedding.company_id == company_id) | 
                (Embedding.company_id.is_(None))
            )
        
        result = await self.db.execute(query)
        rows = result.fetchall()
        
        # Build docs list
        self._bm25_docs = []
        corpus = []
        
        for row in rows:
            doc = {
                "id": str(row[0]),
                "content": row[1],
                "metadata": row[2] or {}
            }
            self._bm25_docs.append(doc)
            corpus.append(self._tokenize(row[1]))
        
        # Build BM25 index
        if corpus:
            self._bm25_index = BM25Okapi(corpus)
        else:
            self._bm25_index = None
        
        self._bm25_company_id = company_id
        self._bm25_types = embedding_types
        
        logger.info(f"BM25 index built with {len(self._bm25_docs)} documents")
    
    def _tokenize(self, text: str) -> List[str]:
        """
        Tokenize text for BM25.
        
        Simple whitespace tokenization with lowercasing.
        """
        if not text:
            return []
        
        # Lowercase and split
        tokens = text.lower().split()
        
        # Remove very short tokens
        tokens = [t for t in tokens if len(t) > 2]
        
        return tokens
    
    def _reciprocal_rank_fusion(
        self,
        dense_results: List[RetrievalResult],
        sparse_results: List[RetrievalResult],
        top_k: int
    ) -> List[RetrievalResult]:
        """
        Combine rankings using Reciprocal Rank Fusion.
        
        RRF score = sum(1 / (k + rank)) for each ranking
        """
        
        # Build score map
        scores: Dict[str, RetrievalResult] = {}
        
        # Add dense results
        for result in dense_results:
            doc_id = result.document_id
            rrf_score = self.dense_weight / (self.rrf_k + result.dense_rank)
            
            if doc_id in scores:
                scores[doc_id].combined_score += rrf_score
                scores[doc_id].dense_score = result.dense_score
                scores[doc_id].dense_rank = result.dense_rank
            else:
                result.combined_score = rrf_score
                scores[doc_id] = result
        
        # Add sparse results
        for result in sparse_results:
            doc_id = result.document_id
            rrf_score = self.sparse_weight / (self.rrf_k + result.sparse_rank)
            
            if doc_id in scores:
                scores[doc_id].combined_score += rrf_score
                scores[doc_id].sparse_score = result.sparse_score
                scores[doc_id].sparse_rank = result.sparse_rank
            else:
                result.combined_score = rrf_score
                scores[doc_id] = result
        
        # Sort by combined score
        sorted_results = sorted(
            scores.values(),
            key=lambda x: x.combined_score,
            reverse=True
        )
        
        logger.debug(
            f"RRF fusion: {len(dense_results)} dense + {len(sparse_results)} sparse "
            f"-> {len(sorted_results)} combined"
        )
        
        return sorted_results[:top_k]
    
    def invalidate_cache(self):
        """Invalidate BM25 cache to force rebuild."""
        self._bm25_index = None
        self._bm25_docs = []
        logger.info("BM25 cache invalidated")


async def create_retriever(db: AsyncSession) -> HybridRetriever:
    """Factory function to create retriever."""
    return HybridRetriever(db)
