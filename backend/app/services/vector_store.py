"""Almacenamiento vectorial con FAISS + metadatos en pickle.

Los embeddings se guardan L2-normalizados y el índice usa producto
interno (equivalente a similitud coseno).
"""

from __future__ import annotations

import logging
import pickle
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

logger = logging.getLogger(__name__)


@dataclass
class ImageMeta:
    id: int
    filename: str
    path: str
    sha256: str | None = None


@dataclass
class VectorStore:
    dim: int
    index_path: Path
    metadata_path: Path
    vectors: list[np.ndarray] = field(default_factory=list)
    metadata: list[ImageMeta] = field(default_factory=list)
    _index = None

    @classmethod
    def load(cls, dim: int, index_path: Path, metadata_path: Path) -> "VectorStore":
        store = cls(dim=dim, index_path=index_path, metadata_path=metadata_path)
        if index_path.exists() and metadata_path.exists():
            import faiss

            store._index = faiss.read_index(str(index_path))
            with open(metadata_path, "rb") as f:
                payload = pickle.load(f)
            store.metadata = payload["metadata"]
            store.vectors = [np.asarray(v, dtype=np.float32) for v in payload["vectors"]]
            if store._index.ntotal != len(store.metadata):
                logger.warning(
                    "Desajuste índice/metadatos (%d vs %d), reindexa si es necesario",
                    store._index.ntotal,
                    len(store.metadata),
                )
        return store

    def _ensure_index(self):
        if self._index is None:
            import faiss

            self._index = faiss.IndexFlatIP(self.dim)
        return self._index

    def add(self, vectors: np.ndarray, metadata: list[ImageMeta]) -> None:
        if not metadata:
            return
        index = self._ensure_index()
        index.add(np.ascontiguousarray(vectors, dtype=np.float32))
        self.vectors.extend(v for v in vectors)
        self.metadata.extend(metadata)

    def search(self, vector: np.ndarray, k: int) -> list[tuple[float, ImageMeta]]:
        if self._ensure_index().ntotal == 0:
            return []
        k = min(k, self._index.ntotal)
        scores, ids = self._index.search(
            np.ascontiguousarray(vector.reshape(1, -1), dtype=np.float32), k
        )
        return [
            (float(scores[0, i]), self.metadata[int(ids[0, i])])
            for i in range(k)
            if ids[0, i] != -1
        ]

    def save(self) -> None:
        import faiss

        self.index_path.parent.mkdir(parents=True, exist_ok=True)
        faiss.write_index(self._ensure_index(), str(self.index_path))
        payload = {"metadata": self.metadata, "vectors": self.vectors}
        with open(self.metadata_path, "wb") as f:
            pickle.dump(payload, f)
        logger.info("Índice guardado: %d vectores en %s", len(self.metadata), self.index_path)

    @property
    def count(self) -> int:
        return len(self.metadata)
