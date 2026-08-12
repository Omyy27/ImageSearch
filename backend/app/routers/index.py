"""Endpoint de reindexación del dataset (tarea en segundo plano)."""

from __future__ import annotations

import logging
import secrets

from fastapi import APIRouter, BackgroundTasks, Depends, Header, HTTPException
from pydantic import BaseModel

from app.config import settings
from app.services.embedder import get_embedder
from app.services.indexer import index_directory
from app.state import get_store

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/index", tags=["index"])


def require_index_token(authorization: str = Header(default="")) -> None:
    if settings.index_token and not secrets.compare_digest(
        authorization, f"Bearer {settings.index_token}"
    ):
        raise HTTPException(status_code=401, detail="No autorizado")


class IndexStatus(BaseModel):
    dataset_dir: str
    total_indexed: int
    status: str = "pending"


@router.post("", response_model=IndexStatus, status_code=202, dependencies=[Depends(require_index_token)])
def start_indexing(background: BackgroundTasks) -> IndexStatus:
    store = get_store()
    background.add_task(run_indexing)
    return IndexStatus(dataset_dir=str(settings.dataset_dir), total_indexed=store.count)


def run_indexing() -> None:
    store = get_store()
    embedder = get_embedder(settings.use_onnx)
    result = index_directory(
        settings.dataset_dir, embedder, store, batch_size=settings.batch_size
    )
    store.save()
    logger.info("Indexación completa: %s", result)
