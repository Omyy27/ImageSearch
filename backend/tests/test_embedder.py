import pytest


def test_pytorch_fallback_requires_torch():
    from app.services.embedder import PyTorchClipEmbedder

    with pytest.raises(RuntimeError, match="torch"):
        PyTorchClipEmbedder("Xenova/clip-vit-base-patch32")


def test_onnx_embedder_normalizes(monkeypatch):
    import numpy as np
    from PIL import Image

    from app.services import embedder as module

    monkeypatch.setattr(module, "MODEL_DIR", module.MODEL_DIR)

    from app.services.embedder import ONNXClipEmbedder

    if not any(
        module.MODEL_DIR.joinpath("Xenova--clip-vit-base-patch32").joinpath(f).exists()
        for f in ("onnx/vision_model.onnx", "vision_model.onnx")
    ):
        pytest.skip("Modelo ONNX no descargado")
    e = ONNXClipEmbedder("Xenova/clip-vit-base-patch32", 512)
    imgs = [Image.new("RGB", (64, 64), (10, 200, 60)) for _ in range(2)]
    emb = e.encode(imgs)
    assert emb.shape == (2, 512)
    norms = np.linalg.norm(emb, axis=1)
    assert np.allclose(norms, 1.0, atol=1e-4)
