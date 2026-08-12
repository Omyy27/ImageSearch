"""Indexado por lotes de imágenes desde un directorio."""

from __future__ import annotations

import hashlib
import logging
from pathlib import Path

from PIL import Image

from app.services.embedder import Embedder
from app.services.vector_store import ImageMeta, VectorStore

logger = logging.getLogger(__name__)

ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif"}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def list_images(directory: Path) -> list[Path]:
    return sorted(
        p for p in directory.iterdir() if p.suffix.lower() in ALLOWED_EXTENSIONS
    )


def index_directory(
    directory: Path,
    embedder: Embedder,
    store: VectorStore,
    batch_size: int = 32,
    existing: set[str] | None = None,
) -> dict[str, int]:
    existing = existing or {meta.sha256 for meta in store.metadata if meta.sha256}
    images = list_images(directory)
    added = skipped = failed = 0

    for i in range(0, len(images), batch_size):
        batch_paths = images[i : i + batch_size]
        metas: list[ImageMeta] = []
        images_to_encode: list[Image.Image] = []

        for path in batch_paths:
            try:
                digest = sha256_file(path)
                if digest in existing:
                    skipped += 1
                    continue
                with Image.open(path) as im:
                    images_to_encode.append(im.convert("RGB"))
                metas.append(
                    ImageMeta(
                        id=store.count + len(metas),
                        filename=path.name,
                        path=str(path),
                        sha256=digest,
                    )
                )
                existing.add(digest)
            except Exception:
                logger.exception("No se pudo leer %s", path)
                failed += 1

        if images_to_encode:
            vectors = embedder.encode(images_to_encode)
            store.add(vectors, metas)
            added += len(metas)
            logger.info("Lote indexado: %d imágenes (total %d)", added, store.count)

    return {"added": added, "skipped": skipped, "failed": failed}
