"""Estado global compartido por la app (store vectorial)."""

from __future__ import annotations

from functools import lru_cache

from app.config import settings
from app.services.vector_store import VectorStore


@lru_cache(maxsize=1)
def get_store() -> VectorStore:
    settings.ensure_dirs()
    return VectorStore.load(
        dim=settings.embedding_dim,
        index_path=settings.faiss_path,
        metadata_path=settings.metadata_path,
    )
