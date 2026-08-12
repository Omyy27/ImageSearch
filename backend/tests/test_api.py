import numpy as np
import pytest

from app import config
from app.state import get_store


def test_health_empty(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok", "indexed": 0}


def test_upload_rejects_non_image(client):
    resp = client.post("/api/images", files={"file": ("fake.txt", b"not an image", "text/plain")})
    assert resp.status_code == 400


def test_upload_and_dedupe(client, sample_image):
    files = {"file": ("a.png", sample_image, "image/png")}
    first = client.post("/api/images", files=files)
    second = client.post("/api/images", files=files)
    assert first.status_code == 201
    assert second.status_code == 201
    assert first.json()["id"] == second.json()["id"]
    assert client.get("/api/health").json()["indexed"] == 1


def test_search_returns_query_as_top_result(client, sample_image):
    client.post("/api/images", files={"file": ("a.png", sample_image, "image/png")})
    resp = client.post("/api/search", files={"file": ("q.png", sample_image, "image/png")})
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["results"]) == 1
    assert body["results"][0]["score"] == pytest.approx(1.0, abs=1e-4)


def test_search_by_id(client, sample_image):
    up = client.post("/api/images", files={"file": ("a.png", sample_image, "image/png")}).json()
    resp = client.post(f"/api/search/by-id?image_id={up['id']}&k=5")
    assert resp.status_code == 200
    assert resp.json()["results"][0]["id"] == up["id"]


def test_search_by_id_not_found(client):
    resp = client.post("/api/search/by-id?image_id=999")
    assert resp.status_code == 404


def test_list_images(client, sample_image):
    client.post("/api/images", files={"file": ("a.png", sample_image, "image/png")})
    body = client.get("/api/images").json()
    assert body["total"] == 1
    assert body["images"][0]["filename"] == "a.png"


def test_index_dataset_background(client, dataset_dir):
    resp = client.post("/api/index")
    assert resp.status_code == 202
    assert client.get("/api/health").json()["indexed"] == 3
