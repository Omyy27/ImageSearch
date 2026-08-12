# ImageSearch backend — imagen para Hugging Face Spaces (puerto 7860) / Render
# El modelo ONNX y el índice FAISS se generan durante el build,
# por lo que el arranque en producción es inmediato.
#
# Variantes del modelo (MODEL_FILE):
#   onnx/vision_model.onnx        fp32, ~340 MB (máxima calidad)
#   onnx/vision_model_int8.onnx   int8, ~110 MB (para hosts con 512 MB RAM)

FROM python:3.12-slim

ARG MODEL_FILE=onnx/vision_model.onnx

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HF_HOME=/root/.cache/huggingface \
    MODEL_FILE=${MODEL_FILE}

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uv/bin/uv

# libgomp necesaria para onnxruntime y faiss-cpu
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Código y dataset
COPY backend/pyproject.toml ./
COPY backend/app ./app
COPY backend/scripts ./scripts
COPY vacation-image-search-engine/dataset ./dataset

# Dependencias + instalación del paquete
RUN uv pip install --system .

# Descarga del modelo + generación del índice FAISS en build time
ENV DATA_DIR=/app/data
RUN python scripts/reindex.py --dataset /app/dataset \
    && rm -rf /app/data/uploads

EXPOSE 7860

# Render inyecta PORT (ej. 10000); HF Spaces usa 7860
CMD ["sh", "-c", "python -m uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-7860}"]
