"""Tests de seguridad: límites de subida, token de index, rate limit y headers."""

from pathlib import Path

import pytest
from fastapi import HTTPException

from app import config
from app.rate_limit import RateLimiter
from app.routers import images as images_router
from app.routers.search import _clamp_k


def test_upload_rejects_oversize_without_reading(client, monkeypatch):
    monkeypatch.setattr(images_router, "MAX_UPLOAD_BYTES", 20)
    resp = client.post(
        "/api/images", files={"file": ("big.png", b"x" * 100, "image/png")}
    )
    assert resp.status_code == 413


def test_upload_rejects_pixel_bomb(client, monkeypatch, sample_image):
    monkeypatch.setattr(config.settings, "max_pixels", 100)
    resp = client.post("/api/images", files={"file": ("big.png", sample_image, "image/png")})
    assert resp.status_code == 400


def test_upload_accepts_normal_pixel_size(client, monkeypatch, sample_image):
    monkeypatch.setattr(config.settings, "max_pixels", 25_000_000)
    resp = client.post("/api/images", files={"file": ("ok.png", sample_image, "image/png")})
    assert resp.status_code == 201


def test_search_cleans_temp_query_file(client, sample_image, tmp_path):
    client.post("/api/images", files={"file": ("a.png", sample_image, "image/png")})
    uploads_dir = config.settings.upload_dir
    before = len(list(uploads_dir.iterdir()))
    resp = client.post("/api/search", files={"file": ("q.png", sample_image, "image/png")})
    assert resp.status_code == 200
    after = len(list(uploads_dir.iterdir()))
    assert after == before, "el archivo temporal de la query no se eliminó"


def test_index_requires_token_when_configured(client, monkeypatch):
    monkeypatch.setattr(config.settings, "index_token", "secret123")
    assert client.post("/api/index").status_code == 401
    assert (
        client.post("/api/index", headers={"Authorization": "Bearer wrong"}).status_code
        == 401
    )
    resp = client.post("/api/index", headers={"Authorization": "Bearer secret123"})
    assert resp.status_code == 202


def test_index_open_without_token(client):
    assert client.post("/api/index").status_code == 202


def test_docs_disabled_in_production(client):
    assert client.get("/docs").status_code == 404
    assert client.get("/redoc").status_code == 404


def test_security_headers_present(client):
    resp = client.get("/api/health")
    assert resp.headers["X-Content-Type-Options"] == "nosniff"
    assert resp.headers["X-Frame-Options"] == "DENY"
    assert resp.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"
    assert "camera=()" in resp.headers["Permissions-Policy"]


def test_k_is_clamped():
    assert _clamp_k(10_000) == 100
    assert _clamp_k(-5) == 1
    assert _clamp_k(3) == 3


def test_rate_limiter_blocks_over_limit():
    limiter = RateLimiter(max_requests=2)
    req = type("R", (), {"headers": {"x-forwarded-for": "1.2.3.4"}, "client": None})()
    limiter.check(req)
    limiter.check(req)
    with pytest.raises(HTTPException) as exc:
        limiter.check(req)
    assert exc.value.status_code == 429
    limiter.reset()
    limiter.check(req)


def test_rate_limiter_disabled_with_zero():
    limiter = RateLimiter(max_requests=0)
    req = type("R", (), {"headers": {}, "client": None})()
    for _ in range(5):
        limiter.check(req)
