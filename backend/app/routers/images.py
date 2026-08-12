"""Endpoints de gestión de imágenes: subida y listado."""

from __future__ import annotations

import logging
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel

from app.config import settings
from app.rate_limit import rate_limit_check
from app.services.embedder import get_embedder
from app.services.indexer import sha256_file
from app.services.vector_store import ImageMeta
from app.state import get_store

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/images", tags=["images"])

MAX_UPLOAD_BYTES = settings.max_upload_mb * 1024 * 1024


class ImageOut(BaseModel):
    id: int
    filename: str
    path: str
    sha256: str | None = None


class ImagesOut(BaseModel):
    total: int
    images: list[ImageOut]


def validate_image(content: bytes) -> None:
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"Imagen demasiado grande (máx {settings.max_upload_mb} MB)",
        )
    try:
        from io import BytesIO

        from PIL import Image

        with Image.open(BytesIO(content)) as im:
            width, height = im.size
            if width * height > settings.max_pixels:
                raise HTTPException(
                    status_code=400,
                    detail=f"Imagen demasiado grande en píxeles "
                    f"(máx {settings.max_pixels // 1_000_000} MP)",
                )
            im.verify()
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=400, detail="El archivo no es una imagen válida") from exc


def read_upload_limited(file: UploadFile) -> bytes:
    content = file.file.read(MAX_UPLOAD_BYTES + 1)
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"Imagen demasiado grande (máx {settings.max_upload_mb} MB)",
        )
    return content


def persist_upload(content: bytes, filename: str) -> Path:
    settings.ensure_dirs()
    ext = Path(filename).suffix.lower() or ".png"
    safe = f"{uuid.uuid4().hex}{ext}"
    path = settings.upload_dir / safe
    path.write_bytes(content)
    return path


@router.post("", response_model=ImageOut, status_code=201, dependencies=[Depends(rate_limit_check)])
def upload_image(file: UploadFile = File(...)) -> ImageOut:
    content = read_upload_limited(file)
    validate_image(content)
    digest = sha256_file_from_bytes(content)

    store = get_store()
    for meta in store.metadata:
        if meta.sha256 == digest:
            return ImageOut(id=meta.id, filename=meta.filename, path=meta.path, sha256=digest)

    path = persist_upload(content, file.filename or "imagen.png")
    embedder = get_embedder(settings.use_onnx)
    meta = ImageMeta(id=store.count, filename=file.filename or path.name, path=str(path), sha256=digest)
    vectors = embedder.encode_paths([path])
    store.add(vectors, [meta])
    store.save()
    logger.info("Imagen subida e indexada: %s (id=%d)", path, meta.id)
    return ImageOut(id=meta.id, filename=meta.filename, path=meta.path, sha256=digest)


@router.get("", response_model=ImagesOut)
def list_images() -> ImagesOut:
    store = get_store()
    return ImagesOut(
        total=store.count,
        images=[ImageOut(id=m.id, filename=m.filename, path=m.path, sha256=m.sha256) for m in store.metadata],
    )


def sha256_file_from_bytes(content: bytes) -> str:
    import hashlib

    return hashlib.sha256(content).hexdigest()
