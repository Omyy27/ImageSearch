import numpy as np
import pytest

from app.services.vector_store import ImageMeta, VectorStore


def make_vectors(n: int, dim: int, seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    v = rng.standard_normal((n, dim))
    return v / np.linalg.norm(v, axis=1, keepdims=True)


@pytest.fixture
def store(tmp_path) -> VectorStore:
    return VectorStore(dim=8, index_path=tmp_path / "index.faiss", metadata_path=tmp_path / "index.pkl")


def test_add_and_search_orders_by_similarity(store):
    vectors = make_vectors(10, 8)
    metas = [ImageMeta(id=i, filename=f"{i}.png", path=f"/img/{i}.png") for i in range(10)]
    store.add(vectors, metas)

    query = make_vectors(1, 8, seed=5).reshape(-1)
    hits = store.search(query, k=3)

    assert len(hits) == 3
    scores = [s for s, _ in hits]
    assert scores == sorted(scores, reverse=True)
    assert all(0 <= s <= 1 for s in scores)


def test_search_empty_store(store):
    assert store.search(np.zeros(8, dtype=np.float32), k=5) == []


def test_save_load_roundtrip(tmp_path):
    store = VectorStore(dim=8, index_path=tmp_path / "i.faiss", metadata_path=tmp_path / "i.pkl")
    vectors = make_vectors(4, 8, seed=1)
    metas = [ImageMeta(id=i, filename=f"{i}.png", path=f"/img/{i}.png") for i in range(4)]
    store.add(vectors, metas)
    store.save()

    loaded = VectorStore.load(dim=8, index_path=tmp_path / "i.faiss", metadata_path=tmp_path / "i.pkl")
    assert loaded.count == 4
    assert loaded.metadata[2].filename == "2.png"

    query = vectors[2]
    hits = loaded.search(query, k=1)
    assert hits[0][1].id == 2
    assert hits[0][0] == pytest.approx(1.0, abs=1e-4)


def test_k_bounded_by_index_size(store):
    vectors = make_vectors(3, 8)
    store.add(vectors, [ImageMeta(id=i, filename="f", path="p") for i in range(3)])
    hits = store.search(vectors[0], k=100)
    assert len(hits) == 3
