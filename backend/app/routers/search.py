"""Endpoint de búsqueda por similitud."""

from __future__ import annotations

import logging
import os
import tempfile
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from pydantic import BaseModel

from app.config import settings
from app.rate_limit import rate_limit_check
from app.routers.images import read_upload_limited, validate_image
from app.services.embedder import get_embedder
from app.state import get_store

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/search", tags=["search"])

MAX_K = 100


class SearchResult(BaseModel):
    id: int
    filename: str
    path: str
    score: float


class SearchOut(BaseModel):
    query: str
    results: list[SearchResult]


def _clamp_k(k: int) -> int:
    return max(1, min(k, MAX_K))


@router.post("", response_model=SearchOut, dependencies=[Depends(rate_limit_check)])
def search(file: UploadFile = File(...), k: int = Form(settings.top_k)) -> SearchOut:
    content = read_upload_limited(file)
    validate_image(content)
    k = _clamp_k(k)

    fd, tmp_name = tempfile.mkstemp(suffix=".png", dir=str(settings.upload_dir))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(content)
        embedder = get_embedder(settings.use_onnx)
        store = get_store()
        vector = embedder.encode_paths([tmp_path])
        hits = store.search(vector[0], k)
        return SearchOut(
            query=tmp_path.name,
            results=[
                SearchResult(id=meta.id, filename=meta.filename, path=meta.path, score=round(score, 4))
                for score, meta in hits
            ],
        )
    finally:
        tmp_path.unlink(missing_ok=True)


@router.post("/by-id", response_model=SearchOut, dependencies=[Depends(rate_limit_check)])
def search_by_id(image_id: int, k: int = Query(settings.top_k)) -> SearchOut:
    store = get_store()
    meta = next((m for m in store.metadata if m.id == image_id), None)
    if meta is None:
        raise HTTPException(status_code=404, detail="Imagen no encontrada")

    k = _clamp_k(k)
    embedder = get_embedder(settings.use_onnx)
    vector = embedder.encode_paths([Path(meta.path)])
    hits = store.search(vector[0], k)
    return SearchOut(
        query=meta.filename,
        results=[
            SearchResult(id=m.id, filename=m.filename, path=m.path, score=round(s, 4))
            for s, m in hits
        ],
    )
