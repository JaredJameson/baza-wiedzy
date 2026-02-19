"""
Embeddings Service.

Provides embedding generation using multilingual-e5-large model locally with Redis cache.
"""

import hashlib
import logging
from typing import List, Dict, Optional

from argus.services.me5_embeddings import (
    embed_text as me5_embed_text,
    embed_texts as me5_embed_texts,
    EMBEDDING_DIMENSIONS
)
from argus.rag.cache import get_cache

logger = logging.getLogger(__name__)

# In-memory cache for embeddings (fallback when Redis unavailable)
_embedding_cache: Dict[str, List[float]] = {}
MAX_CACHE_SIZE = 10000


def _cache_key(text: str) -> str:
    """Generate cache key for text."""
    return hashlib.md5(text.encode()).hexdigest()


async def embed_text(text: str, use_cache: bool = True, prefix: str = "passage") -> List[float]:
    """
    Get embedding for a single text using multilingual-e5-large with Redis cache.

    Cache hierarchy: Redis (24h TTL) → In-memory (fallback) → mE5-large

    Args:
        text: Text to embed
        use_cache: Whether to use cache
        prefix: "passage" (default) or "query" for mE5 model

    Returns:
        Embedding vector (1024 dimensions)
    """

    if not text or not text.strip():
        return [0.0] * EMBEDDING_DIMENSIONS

    text = text.strip()

    # Check cache (Redis → In-memory → Generate)
    if use_cache:
        # Try Redis cache first
        try:
            cache = await get_cache()
            cached_embedding = await cache.get_embedding(text)
            if cached_embedding:
                return cached_embedding
        except Exception as e:
            logger.debug(f"Redis cache unavailable, using in-memory: {e}")

        # Fallback to in-memory cache
        key = _cache_key(text)
        if key in _embedding_cache:
            logger.debug("In-memory cache HIT")
            return _embedding_cache[key]

    # Get embedding from mE5-large
    embedding = await me5_embed_text(text, prefix=prefix)

    # Cache result (Redis + In-memory)
    if use_cache:
        # Cache in Redis
        try:
            cache = await get_cache()
            await cache.set_embedding(text, embedding)
        except Exception as e:
            logger.debug(f"Redis cache write failed: {e}")

        # Cache in-memory as fallback
        if len(_embedding_cache) < MAX_CACHE_SIZE:
            _embedding_cache[_cache_key(text)] = embedding

    return embedding


async def embed_texts(texts: List[str], use_cache: bool = True, prefix: str = "passage") -> List[List[float]]:
    """
    Get embeddings for multiple texts using multilingual-e5-large with Redis cache.

    Efficiently batches requests and uses hierarchical cache (Redis → In-memory → mE5-large).

    Args:
        texts: List of texts to embed
        use_cache: Whether to use cache
        prefix: "passage" (default) or "query" for mE5 model

    Returns:
        List of embedding vectors (1024 dimensions each)
    """

    if not texts:
        return []

    results = [None] * len(texts)
    texts_to_embed = []
    indices_to_embed = []

    # Initialize cache connection
    cache = None
    if use_cache:
        try:
            cache = await get_cache()
        except Exception as e:
            logger.debug(f"Redis cache unavailable for batch: {e}")

    # Check cache first (Redis → In-memory)
    for i, text in enumerate(texts):
        if not text or not text.strip():
            results[i] = [0.0] * EMBEDDING_DIMENSIONS
            continue

        text = text.strip()

        if use_cache:
            # Try Redis cache
            if cache:
                try:
                    cached = await cache.get_embedding(text)
                    if cached:
                        results[i] = cached
                        continue
                except Exception:
                    pass  # Fall through to in-memory

            # Try in-memory cache
            key = _cache_key(text)
            if key in _embedding_cache:
                results[i] = _embedding_cache[key]
                continue

        texts_to_embed.append(text)
        indices_to_embed.append(i)

    # Batch embed remaining texts using mE5-large
    if texts_to_embed:
        embeddings = await me5_embed_texts(texts_to_embed, prefix=prefix)

        for idx, text, embedding in zip(indices_to_embed, texts_to_embed, embeddings):
            results[idx] = embedding

            # Cache result (Redis + In-memory)
            if use_cache:
                # Cache in Redis
                if cache:
                    try:
                        await cache.set_embedding(text, embedding)
                    except Exception:
                        pass  # Continue even if cache write fails

                # Cache in-memory
                if len(_embedding_cache) < MAX_CACHE_SIZE:
                    _embedding_cache[_cache_key(text)] = embedding

    return results


async def embed_document(
    content: str,
    title: Optional[str] = None,
    metadata: Optional[Dict] = None
) -> List[float]:
    """
    Embed a document with optional title prefix.

    For better retrieval, prepends title to content.

    Args:
        content: Document content
        title: Optional title
        metadata: Optional metadata (for context)

    Returns:
        Embedding vector
    """

    # Build text with title prefix
    if title:
        text = f"{title}\n\n{content}"
    else:
        text = content

    # Add key metadata to embedding
    if metadata:
        if metadata.get("material"):
            text = f"Materiał: {metadata['material']}\n{text}"
        if metadata.get("defect_type"):
            text = f"Wada: {metadata['defect_type']}\n{text}"

    return await embed_text(text)


async def embed_query(query: str) -> List[float]:
    """
    Embed a search query.

    Args:
        query: Search query

    Returns:
        Embedding vector
    """
    # For mE5-large, use "query" prefix
    return await embed_text(query, use_cache=False, prefix="query")


def clear_cache():
    """Clear embedding cache."""
    global _embedding_cache
    _embedding_cache = {}
    logger.info("Embedding cache cleared")


async def get_cache_stats() -> Dict:
    """
    Get cache statistics (in-memory + Redis).

    Returns:
        Cache statistics from both layers
    """
    in_memory_stats = {
        "in_memory_size": len(_embedding_cache),
        "in_memory_max_size": MAX_CACHE_SIZE,
        "in_memory_utilization": len(_embedding_cache) / MAX_CACHE_SIZE,
        "embedding_dimensions": EMBEDDING_DIMENSIONS,
        "model": "intfloat/multilingual-e5-large"
    }

    # Try to get Redis stats
    try:
        cache = await get_cache()
        redis_stats = await cache.get_stats()
        return {**in_memory_stats, **redis_stats}
    except Exception as e:
        logger.debug(f"Could not get Redis stats: {e}")
        return {**in_memory_stats, "redis_connected": False}
