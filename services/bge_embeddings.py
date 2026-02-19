"""
BGE-M3 Embedding Service.

Local embedding generation using BAAI/bge-m3 model.
Multilingual model with 1024 dimensions.
"""

import logging
from typing import List, Optional
from functools import lru_cache

import torch
from sentence_transformers import SentenceTransformer

logger = logging.getLogger(__name__)

# Singleton model instance
_model: Optional[SentenceTransformer] = None
_device: Optional[str] = None

# BGE-M3 config
MODEL_NAME = "BAAI/bge-m3"
EMBEDDING_DIMENSIONS = 1024
MAX_SEQ_LENGTH = 8192


def get_device() -> str:
    """Determine best available device."""
    global _device
    if _device is None:
        if torch.cuda.is_available():
            _device = "cuda"
        elif hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
            _device = "mps"
        else:
            _device = "cpu"
        logger.info(f"BGE-M3 using device: {_device}")
    return _device


def get_model() -> SentenceTransformer:
    """Get or initialize BGE-M3 model (singleton)."""
    global _model

    if _model is None:
        logger.info(f"Loading BGE-M3 model: {MODEL_NAME}")
        device = get_device()

        _model = SentenceTransformer(
            MODEL_NAME,
            device=device,
            trust_remote_code=True
        )
        _model.max_seq_length = MAX_SEQ_LENGTH

        logger.info(f"BGE-M3 model loaded successfully on {device}")

    return _model


def embed_texts_sync(texts: List[str], normalize: bool = True) -> List[List[float]]:
    """
    Generate embeddings for texts synchronously.

    Args:
        texts: List of texts to embed
        normalize: Whether to normalize embeddings (recommended for cosine similarity)

    Returns:
        List of embedding vectors (1024 dimensions each)
    """
    if not texts:
        return []

    model = get_model()

    # Clean texts
    cleaned_texts = [t.strip() if t else "" for t in texts]

    # Generate embeddings
    embeddings = model.encode(
        cleaned_texts,
        normalize_embeddings=normalize,
        show_progress_bar=len(texts) > 10,
        batch_size=32
    )

    return embeddings.tolist()


def embed_text_sync(text: str, normalize: bool = True) -> List[float]:
    """
    Generate embedding for single text.

    Args:
        text: Text to embed
        normalize: Whether to normalize

    Returns:
        Embedding vector (1024 dimensions)
    """
    if not text or not text.strip():
        return [0.0] * EMBEDDING_DIMENSIONS

    result = embed_texts_sync([text], normalize=normalize)
    return result[0] if result else [0.0] * EMBEDDING_DIMENSIONS


async def embed_texts(texts: List[str], normalize: bool = True) -> List[List[float]]:
    """
    Async wrapper for embedding generation.

    Note: The actual computation is synchronous but wrapped for API compatibility.
    """
    import asyncio
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, embed_texts_sync, texts, normalize)


async def embed_text(text: str, normalize: bool = True) -> List[float]:
    """Async wrapper for single text embedding."""
    import asyncio
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, embed_text_sync, text, normalize)


def get_embedding_dimensions() -> int:
    """Return embedding dimensions for BGE-M3."""
    return EMBEDDING_DIMENSIONS


def warmup():
    """Pre-load model to avoid first-request latency."""
    logger.info("Warming up BGE-M3 model...")
    _ = get_model()
    # Run a test embedding
    _ = embed_text_sync("test warmup")
    logger.info("BGE-M3 warmup complete")


if __name__ == "__main__":
    # Test the service
    import asyncio

    async def test():
        logger.info("Testing BGE-M3 embeddings...")

        # Single text
        text = "Jak rozwiązać problem z jettingiem przy wtryskarce?"
        emb = await embed_text(text)
        logger.info(f"Single text embedding: {len(emb)} dimensions")
        logger.info(f"First 5 values: {emb[:5]}")

        # Batch
        texts = [
            "Parametry wtrysku dla PA66+GF30",
            "Temperatura formy dla ABS",
            "Ciśnienie docisku a zapadnięcia"
        ]
        embs = await embed_texts(texts)
        logger.info(f"\nBatch embeddings: {len(embs)} texts, {len(embs[0])} dims each")

        # Similarity test
        from numpy import dot
        from numpy.linalg import norm

        def cosine_sim(a, b):
            return dot(a, b) / (norm(a) * norm(b))

        q = await embed_text("Jak ustawić profil prędkości wtrysku?")

        doc1 = await embed_text("Profil wielopunktowy prędkości wtrysku pozwala kontrolować przepływ materiału")
        doc2 = await embed_text("Temperatura cylindra wpływa na lepkość stopu")

        logger.info(f"\nSimilarity test:")
        logger.info(f"Query vs doc1 (relevant): {cosine_sim(q, doc1):.3f}")
        logger.info(f"Query vs doc2 (less relevant): {cosine_sim(q, doc2):.3f}")

    asyncio.run(test())
