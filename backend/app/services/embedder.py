"""Extracción de embeddings de imágenes.

Interfaz `Embedder` con dos implementaciones:
- `ONNXClipEmbedder` (por defecto): CLIP ViT-B/32 convertido a ONNX,
  ejecutado con onnxruntime (~2x más rápido en CPU, menos RAM).
- `PyTorchClipEmbedder`: mismo modelo con transformers+torch (fallback).
"""

from __future__ import annotations

import logging
import os
from abc import ABC, abstractmethod
from functools import lru_cache
from pathlib import Path
from typing import TYPE_CHECKING

import numpy as np

if TYPE_CHECKING:
    from PIL import Image

logger = logging.getLogger(__name__)

MODEL_DIR = Path(os.environ.get("MODEL_CACHE_DIR", str(Path.home() / ".cache" / "imagesearch" / "clip-onnx")))


class Embedder(ABC):
    dim: int

    @abstractmethod
    def encode(self, images: list["Image.Image"]) -> np.ndarray:
        """Devuelve embeddings L2-normalizados, shape (n, dim)."""

    def encode_paths(self, paths: list[Path | str]) -> np.ndarray:
        from PIL import Image

        images = []
        for path in paths:
            with Image.open(path) as im:
                images.append(im.convert("RGB"))
        return self.encode(images)


class ONNXClipEmbedder(Embedder):
    def __init__(self, model_id: str, dim: int = 512, model_file: str | None = None) -> None:
        import onnxruntime as ort
        import os

        self.dim = dim
        self.model_file = model_file
        model_dir = self._ensure_model(model_id, model_file)
        self.processor = self._load_processor(model_id)
        session_options = ort.SessionOptions()
        session_options.intra_op_num_threads = max(1, os.cpu_count() or 1)
        self.session = ort.InferenceSession(
            str(self._find_vision_model(model_dir, model_file)),
            sess_options=session_options,
            providers=["CPUExecutionProvider"],
        )
        logger.info("ONNX CLIP cargado desde %s", model_dir)

    @staticmethod
    def _ensure_model(model_id: str, model_file: str | None) -> Path:
        from huggingface_hub import snapshot_download

        model_dir = MODEL_DIR / model_id.replace("/", "--")
        if ONNXClipEmbedder._find_vision_model(model_dir, model_file, strict=False).exists():
            return model_dir
        logger.info("Descargando modelo ONNX %s (%s)...", model_id, model_file or "default")
        snapshot_download(
            repo_id=model_id,
            local_dir=model_dir,
            allow_patterns=[
                model_file or "onnx/vision_model.onnx",
                "preprocessor_config.json",
                "config.json",
                "*.json",
            ],
        )
        return model_dir

    @staticmethod
    def _find_vision_model(model_dir: Path, model_file: str | None, strict: bool = True) -> Path:
        if model_file:
            candidate = model_dir / model_file
            if candidate.exists():
                return candidate
            if strict:
                raise FileNotFoundError(
                    f"Modelo ONNX configurado no encontrado: {candidate}. "
                    "Elimina el directorio del modelo y vuelve a descargarlo."
                )
            return candidate
        for candidate in (
            model_dir / "vision_model.onnx",
            model_dir / "onnx" / "vision_model.onnx",
            model_dir / "onnx" / "model.onnx",
            model_dir / "model.onnx",
        ):
            if candidate.exists():
                return candidate
        if strict:
            raise FileNotFoundError(
                f"No se encontró el modelo ONNX de visión en {model_dir}. "
                "Elimina el directorio y vuelve a intentarlo."
            )
        return model_dir / "nonexistent.onnx"

    @staticmethod
    def _load_processor(model_id: str):
        from transformers import CLIPImageProcessor

        local = MODEL_DIR / model_id.replace("/", "--") / "processor_config.json"
        if local.exists():
            return CLIPImageProcessor.from_pretrained(str(local.parent))
        return CLIPImageProcessor.from_pretrained(model_id)

    def encode(self, images: list["Image.Image"]) -> np.ndarray:
        import onnxruntime as ort

        inputs = self.processor(images=images, return_tensors="np")
        pixel_values = inputs["pixel_values"].astype(np.float32)
        if ort.get_device() == "GPU":
            pixel_values = pixel_values.astype(np.float16)
        out = self.session.run(None, {"pixel_values": pixel_values})[0]
        if out.dtype == np.float16:
            out = out.astype(np.float32)
        out = out.reshape(len(images), -1)
        return out / np.linalg.norm(out, axis=1, keepdims=True)


class PyTorchClipEmbedder(Embedder):
    def __init__(self, model_id: str, dim: int = 512) -> None:
        try:
            import torch
            from transformers import CLIPModel, CLIPProcessor
        except ImportError as exc:
            raise RuntimeError(
                "PyTorch fallback requiere 'torch': instala con "
                "'uv pip install -e '.[pytorch]''"
            ) from exc
        self.dim = dim
        self.model = CLIPModel.from_pretrained(model_id)
        self.processor = CLIPProcessor.from_pretrained(model_id)
        self.model.eval()

    def encode(self, images: list["Image.Image"]) -> np.ndarray:
        import torch

        inputs = self.processor(images=images, return_tensors="pt")
        with torch.inference_mode():
            emb = self.model.get_image_features(**inputs)
        emb = emb.detach().numpy()
        return emb / np.linalg.norm(emb, axis=1, keepdims=True)


@lru_cache(maxsize=1)
def get_embedder(use_onnx: bool = True, model_id: str | None = None) -> Embedder:
    from app.config import settings

    model_id = model_id or settings.model_id
    if use_onnx:
        try:
            return ONNXClipEmbedder(model_id, settings.embedding_dim, settings.model_file)
        except ImportError:
            logger.warning("onnxruntime no disponible, usando PyTorch fallback")
    return PyTorchClipEmbedder(model_id, settings.embedding_dim)
