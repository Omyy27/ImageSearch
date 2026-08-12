"""Endpoint de búsqueda por similitud."""

from __future__ import annotations

from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile
from pydantic import BaseModel

from app.config import settings
from app.routers.images import persist_upload, validate_image
from app.services.embedder import get_embedder
from app.state import get_store

router = APIRouter(prefix="/api/search", tags=["search"])


class SearchResult(BaseModel):
    id: int
    filename: str
    path: str
    score: float


class SearchOut(BaseModel):
    query: str
    results: list[SearchResult]


@router.post("", response_model=SearchOut)
def search(file: UploadFile = File(...), k: int = Form(settings.top_k)) -> SearchOut:
    content = file.file.read()
    validate_image(content)
    path = persist_upload(content, file.filename or "query.png")

    embedder = get_embedder(settings.use_onnx)
    store = get_store()
    vector = embedder.encode_paths([path])
    hits = store.search(vector[0], k)
    return SearchOut(
        query=path.name,
        results=[
            SearchResult(id=meta.id, filename=meta.filename, path=meta.path, score=round(score, 4))
            for score, meta in hits
        ],
    )


@router.post("/by-id", response_model=SearchOut)
def search_by_id(image_id: int, k: int = Query(settings.top_k)) -> SearchOut:
    store = get_store()
    meta = next((m for m in store.metadata if m.id == image_id), None)
    if meta is None:
        raise HTTPException(status_code=404, detail="Imagen no encontrada")
    from pathlib import Path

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
