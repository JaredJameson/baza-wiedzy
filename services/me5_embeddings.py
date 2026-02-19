"""
Multilingual E5 Large Embeddings Service
Model: intfloat/multilingual-e5-large (560M params, 1024 dims)
"""

import logging
from typing import List
from sentence_transformers import SentenceTransformer
import asyncio
from functools import lru_cache

logger = logging.getLogger(__name__)

# Model configuration
MODEL_NAME = "intfloat/multilingual-e5-large"
EMBEDDING_DIMENSIONS = 1024
MAX_SEQ_LENGTH = 512

# Thread-safe model singleton
_model_instance = None
_model_lock = asyncio.Lock()

@lru_cache(maxsize=1)
def _load_model_sync() -> SentenceTransformer:
    """Load model synchronously (cached)."""
    logger.info(f"Loading {MODEL_NAME}...")
    model = SentenceTransformer(MODEL_NAME)
    model.max_seq_length = MAX_SEQ_LENGTH
    logger.info(f"✅ Model loaded: {MODEL_NAME}")
    return model

async def get_model() -> SentenceTransformer:
    """Get model instance (async-safe singleton)."""
    global _model_instance

    if _model_instance is None:
        async with _model_lock:
            if _model_instance is None:
                loop = asyncio.get_event_loop()
                _model_instance = await loop.run_in_executor(None, _load_model_sync)

    return _model_instance

async def embed_text(text: str, prefix: str = "passage") -> List[float]:
    """
    Generate embedding for single text using multilingual-e5-large.

    Args:
        text: Input text to embed
        prefix: "query" or "passage" (mE5 requires prefix)

    Returns:
        1024-dimensional embedding vector
    """
    if not text or not text.strip():
        return [0.0] * EMBEDDING_DIMENSIONS

    # Add prefix for mE5
    prefixed_text = f"{prefix}: {text.strip()}"

    model = await get_model()
    loop = asyncio.get_event_loop()

    # Run in executor to avoid blocking
    embedding = await loop.run_in_executor(
        None,
        lambda: model.encode([prefixed_text], convert_to_numpy=True)[0].tolist()
    )

    return embedding

async def embed_texts(
    texts: List[str],
    prefix: str = "passage",
    batch_size: int = 32,
    show_progress: bool = False
) -> List[List[float]]:
    """
    Generate embeddings for multiple texts using multilingual-e5-large.

    Args:
        texts: List of texts to embed
        prefix: "query" or "passage"
        batch_size: Batch size for encoding
        show_progress: Show progress bar

    Returns:
        List of 1024-dimensional embedding vectors
    """
    if not texts:
        return []

    # Add prefix to all texts
    prefixed_texts = [f"{prefix}: {text.strip()}" for text in texts if text and text.strip()]

    if not prefixed_texts:
        return [[0.0] * EMBEDDING_DIMENSIONS] * len(texts)

    model = await get_model()
    loop = asyncio.get_event_loop()

    # Run in executor
    embeddings = await loop.run_in_executor(
        None,
        lambda: model.encode(
            prefixed_texts,
            batch_size=batch_size,
            show_progress_bar=show_progress,
            convert_to_numpy=True
        ).tolist()
    )

    return embeddings

def get_embedding_dimensions() -> int:
    """Return embedding dimensions (1024)."""
    return EMBEDDING_DIMENSIONS
