"""Migra un directorio de imágenes al índice FAISS.

Uso:
    uv run python scripts/reindex.py --dataset ../vacation-image-search-engine/dataset

Con `--rebuild` se descarta el índice existente y se reindexa todo.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import settings  # noqa: E402
from app.services.embedder import get_embedder  # noqa: E402
from app.services.indexer import index_directory  # noqa: E402
from app.services.vector_store import VectorStore  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Indexa un directorio de imágenes a FAISS")
    parser.add_argument("--dataset", type=Path, default=settings.dataset_dir)
    parser.add_argument("--rebuild", action="store_true", help="Descarta el índice actual")
    args = parser.parse_args()

    if not args.dataset.exists():
        parser.error(f"Directorio no existe: {args.dataset}")

    settings.ensure_dirs()
    store = VectorStore.load(
        dim=settings.embedding_dim,
        index_path=settings.faiss_path,
        metadata_path=settings.metadata_path,
    )
    if args.rebuild:
        store = VectorStore(dim=settings.embedding_dim, index_path=settings.faiss_path, metadata_path=settings.metadata_path)

    embedder = get_embedder(settings.use_onnx)
    result = index_directory(args.dataset, embedder, store, batch_size=settings.batch_size)
    store.save()
    print(f"Indexación completada: {result}")
    print(f"Total en índice: {store.count}")


if __name__ == "__main__":
    main()
