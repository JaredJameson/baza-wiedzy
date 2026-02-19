"""
Redis Cache dla RAG embeddings i retrieval results.

Implementuje cache layer z Redis dla:
- Embeddings (TTL: 24h)
- Retrieval results (TTL: 15min)
"""

import hashlib
import json
import logging
from typing import Optional, List, Dict, Any
from redis.asyncio import Redis, ConnectionPool
from argus.config import settings

logger = logging.getLogger(__name__)


class RAGCache:
    """Redis-based cache for RAG operations."""

    def __init__(self):
        """Initialize Redis connection pool."""
        self._pool: Optional[ConnectionPool] = None
        self._redis: Optional[Redis] = None

    async def connect(self):
        """Establish Redis connection."""
        if self._redis is not None:
            return

        try:
            self._pool = ConnectionPool.from_url(
                settings.redis_url,
                encoding="utf-8",
                decode_responses=True,
                max_connections=10
            )
            self._redis = Redis(connection_pool=self._pool)
            await self._redis.ping()
            logger.info(f"✅ Redis connection established: {settings.redis_url}")
        except Exception as e:
            logger.error(f"❌ Redis connection failed: {e}")
            self._redis = None
            self._pool = None

    async def disconnect(self):
        """Close Redis connection."""
        if self._redis:
            await self._redis.aclose()
            self._redis = None
        if self._pool:
            await self._pool.disconnect()
            self._pool = None
        logger.info("Redis connection closed")

    def _embedding_key(self, text: str, model: str = "bge-m3") -> str:
        """
        Generate cache key for embedding.

        Args:
            text: Text to embed
            model: Embedding model name

        Returns:
            Redis key
        """
        content = f"{model}:{text}"
        hash_value = hashlib.sha256(content.encode()).hexdigest()
        return f"emb:{hash_value}"

    def _retrieval_key(self, query: str, top_k: int = 5) -> str:
        """
        Generate cache key for retrieval results.

        Args:
            query: Search query
            top_k: Number of results

        Returns:
            Redis key
        """
        content = f"{query}:k{top_k}"
        hash_value = hashlib.sha256(content.encode()).hexdigest()
        return f"ret:{hash_value}"

    async def get_embedding(self, text: str, model: str = "bge-m3") -> Optional[List[float]]:
        """
        Get cached embedding for text.

        Args:
            text: Text to get embedding for
            model: Embedding model name

        Returns:
            Cached embedding vector or None
        """
        if not self._redis:
            await self.connect()
            if not self._redis:
                return None

        try:
            key = self._embedding_key(text, model)
            cached = await self._redis.get(key)
            if cached:
                logger.debug(f"✅ Cache HIT: embedding for text (len={len(text)})")
                return json.loads(cached)
            logger.debug(f"❌ Cache MISS: embedding for text (len={len(text)})")
            return None
        except Exception as e:
            logger.warning(f"Redis get_embedding error: {e}")
            return None

    async def set_embedding(
        self,
        text: str,
        embedding: List[float],
        model: str = "bge-m3",
        ttl_seconds: int = 86400  # 24h
    ):
        """
        Cache embedding for text.

        Args:
            text: Text that was embedded
            embedding: Embedding vector
            model: Embedding model name
            ttl_seconds: Time to live in seconds (default: 24h)
        """
        if not self._redis:
            await self.connect()
            if not self._redis:
                return

        try:
            key = self._embedding_key(text, model)
            await self._redis.setex(key, ttl_seconds, json.dumps(embedding))
            logger.debug(f"✅ Cached embedding for text (len={len(text)}), TTL={ttl_seconds}s")
        except Exception as e:
            logger.warning(f"Redis set_embedding error: {e}")

    async def get_retrieval_results(
        self,
        query: str,
        top_k: int = 5
    ) -> Optional[List[Dict[str, Any]]]:
        """
        Get cached retrieval results for query.

        Args:
            query: Search query
            top_k: Number of results

        Returns:
            Cached retrieval results or None
        """
        if not self._redis:
            await self.connect()
            if not self._redis:
                return None

        try:
            key = self._retrieval_key(query, top_k)
            cached = await self._redis.get(key)
            if cached:
                logger.debug(f"✅ Cache HIT: retrieval for query '{query[:50]}...'")
                return json.loads(cached)
            logger.debug(f"❌ Cache MISS: retrieval for query '{query[:50]}...'")
            return None
        except Exception as e:
            logger.warning(f"Redis get_retrieval_results error: {e}")
            return None

    async def set_retrieval_results(
        self,
        query: str,
        results: List[Dict[str, Any]],
        top_k: int = 5,
        ttl_seconds: int = 900  # 15min
    ):
        """
        Cache retrieval results for query.

        Args:
            query: Search query
            results: Retrieval results
            top_k: Number of results
            ttl_seconds: Time to live in seconds (default: 15min)
        """
        if not self._redis:
            await self.connect()
            if not self._redis:
                return

        try:
            key = self._retrieval_key(query, top_k)
            await self._redis.setex(key, ttl_seconds, json.dumps(results))
            logger.debug(f"✅ Cached retrieval results for query '{query[:50]}...', TTL={ttl_seconds}s")
        except Exception as e:
            logger.warning(f"Redis set_retrieval_results error: {e}")

    async def clear_all(self):
        """Clear all RAG cache entries."""
        if not self._redis:
            await self.connect()
            if not self._redis:
                return

        try:
            # Delete all emb:* and ret:* keys
            cursor = 0
            deleted = 0
            while True:
                cursor, keys = await self._redis.scan(cursor, match="emb:*", count=100)
                if keys:
                    deleted += await self._redis.delete(*keys)
                if cursor == 0:
                    break

            cursor = 0
            while True:
                cursor, keys = await self._redis.scan(cursor, match="ret:*", count=100)
                if keys:
                    deleted += await self._redis.delete(*keys)
                if cursor == 0:
                    break

            logger.info(f"✅ Cleared {deleted} cache entries")
        except Exception as e:
            logger.warning(f"Redis clear_all error: {e}")

    async def get_stats(self) -> Dict[str, Any]:
        """
        Get cache statistics.

        Returns:
            Cache statistics
        """
        if not self._redis:
            await self.connect()
            if not self._redis:
                return {"connected": False}

        try:
            # Count emb:* and ret:* keys
            emb_count = 0
            ret_count = 0

            cursor = 0
            while True:
                cursor, keys = await self._redis.scan(cursor, match="emb:*", count=100)
                emb_count += len(keys)
                if cursor == 0:
                    break

            cursor = 0
            while True:
                cursor, keys = await self._redis.scan(cursor, match="ret:*", count=100)
                ret_count += len(keys)
                if cursor == 0:
                    break

            # Get Redis info
            info = await self._redis.info("memory")

            return {
                "connected": True,
                "embedding_cache_size": emb_count,
                "retrieval_cache_size": ret_count,
                "total_cache_size": emb_count + ret_count,
                "memory_used_mb": round(info.get("used_memory", 0) / (1024 * 1024), 2),
                "embedding_ttl_seconds": 86400,  # 24h
                "retrieval_ttl_seconds": 900,  # 15min
            }
        except Exception as e:
            logger.warning(f"Redis get_stats error: {e}")
            return {"connected": False, "error": str(e)}


# Global cache instance
_cache_instance: Optional[RAGCache] = None


async def get_cache() -> RAGCache:
    """Get or create global RAGCache instance."""
    global _cache_instance
    if _cache_instance is None:
        _cache_instance = RAGCache()
        await _cache_instance.connect()
    return _cache_instance
