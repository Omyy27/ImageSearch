import hashlib
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app import config, rate_limit
from app.state import get_store


class FakeEmbedder:
    """Embedder determinista basado en el contenido de la imagen."""

    def __init__(self, dim: int = 512):
        self.dim = dim

    def encode(self, images):
        vectors = []
        for im in images:
            seed = int.from_bytes(hashlib.sha256(im.tobytes()).digest()[:16], "big")
            rng = np.random.default_rng(seed)
            v = rng.standard_normal(self.dim)
            vectors.append(v / np.linalg.norm(v))
        return np.asarray(vectors, dtype=np.float32)

    def encode_paths(self, paths):
        from PIL import Image

        images = []
        for path in paths:
            with Image.open(path) as im:
                images.append(im.convert("RGB"))
        return self.encode(images)


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(config.settings, "data_dir", tmp_path)
    config.settings.ensure_dirs()
    get_store.cache_clear()

    monkeypatch.setattr(rate_limit.limiter, "max_requests", 1000)
    rate_limit.limiter.reset()

    fake = FakeEmbedder(config.settings.embedding_dim)
    for module in ("app.services.embedder", "app.routers.images", "app.routers.search", "app.routers.index"):
        monkeypatch.setattr(module + ".get_embedder", lambda *a, **k: fake)

    from app.main import app

    with TestClient(app) as c:
        yield c
    get_store.cache_clear()


def make_image(color=(120, 80, 200), size=(16, 16)) -> bytes:
    from io import BytesIO

    from PIL import Image

    buf = BytesIO()
    Image.new("RGB", size, color).save(buf, format="PNG")
    return buf.getvalue()


@pytest.fixture
def sample_image() -> bytes:
    return make_image()


@pytest.fixture
def dataset_dir(tmp_path):
    d = tmp_path / "dataset"
    d.mkdir(exist_ok=True)
    for i, color in enumerate([(10, 20, 30), (200, 100, 50), (30, 200, 90)]):
        (d / f"img_{i}.png").write_bytes(make_image(color, size=(20, 20)))
    return d
