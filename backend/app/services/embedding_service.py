"""Embedding service (OpenAI or compatible) for RAG."""
from app.config import Settings


def get_embedding(text: str) -> list[float]:
    """Sync embedding for ingestion script. Returns vector of dimension embedding_dim."""
    s = Settings()
    if not s.openai_api_key:
        return _dummy_embedding(text, s.embedding_dim)
    try:
        from openai import OpenAI
        client = OpenAI(api_key=s.openai_api_key)
        r = client.embeddings.create(
            model=s.embedding_model,
            input=text[:8000],
        )
        return r.data[0].embedding
    except Exception:
        return _dummy_embedding(text, s.embedding_dim)


async def get_embedding_async(text: str) -> list[float]:
    """Async embedding for RAG at request time."""
    s = Settings()
    if not s.openai_api_key:
        return _dummy_embedding(text, s.embedding_dim)
    try:
        from openai import AsyncOpenAI
        client = AsyncOpenAI(api_key=s.openai_api_key)
        r = await client.embeddings.create(
            model=s.embedding_model,
            input=text[:8000],
        )
        return r.data[0].embedding
    except Exception:
        return _dummy_embedding(text, s.embedding_dim)


def _dummy_embedding(text: str, dim: int) -> list[float]:
    """Deterministic placeholder when no API key: hash-based so same text => same vector."""
    h = hash(text) % (2**31)
    return [((h + i) % 1000) / 1000.0 for i in range(dim)]
