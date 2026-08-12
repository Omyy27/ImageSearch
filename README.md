# ImageSearch

_Motor de búsqueda de imágenes por contenido (CBIR) con CLIP + FAISS_

Sistema completo de búsqueda de imágenes por similitud semántica:

- **Backend**: FastAPI (Python 3.12) con embeddings CLIP ViT-B/32 ejecutados con **ONNX Runtime** (rápido en CPU) y búsqueda vectorial con **FAISS**.
- **Frontend**: React 19 + Vite + TypeScript + Tailwind CSS v4.
- **Tests**: pytest (backend) y Vitest + Testing Library (frontend).

## Requisitos 📋

- Python 3.12 (gestionado por `uv` automáticamente)
- Node.js 20+
- [uv](https://docs.astral.sh/uv/) (gestor de paquetes Python)

## Instalación 🔧

### Backend

```bash
cd backend
cp .env.example .env        # primera vez
uv sync --extra dev         # instala dependencias + dev
uv run uvicorn app.main:app --port 8000
```

El primer arranque descarga el modelo ONNX de CLIP (~340 MB) a `~/.cache/imagesearch/`.

### Frontend

```bash
cd frontend
npm install
npm run dev                 # http://localhost:5173 (proxy a la API en :8000)
```

## Indexar el dataset 📸

Coloca imágenes en `data/dataset/` (hay un enlace simbólico al dataset original en
`vacation-image-search-engine/dataset`) y ejecuta:

```bash
cd backend
uv run python scripts/reindex.py --dataset ../data/dataset --rebuild
```

O vía API: `POST /api/index` (reindexación en segundo plano).

## API 🛠️

| Método | Ruta | Descripción |
|--------|------|-------------|
| `GET` | `/api/health` | Estado y nº de imágenes indexadas |
| `POST` | `/api/images` | Sube e indexa una imagen (multipart `file`) |
| `GET` | `/api/images` | Lista imágenes indexadas |
| `POST` | `/api/search` | Busca similares subiendo una imagen (multipart `file`) |
| `POST` | `/api/search/by-id?image_id=N` | Busca similares de una imagen indexada |
| `GET` | `/api/images/{id}/file` | Sirve la imagen por id |
| `POST` | `/api/index` | Reindexa el dataset en segundo plano |

Ejemplo:

```bash
curl -X POST http://localhost:8000/api/search \
  -F "file=@vacation-image-search-engine/queries/103100.png" -F "k=10"
```

## Tests ⚙️

```bash
cd backend && uv run pytest        # 14 tests
cd frontend && npm run test        # 6 tests
```

## Despliegue 🚀

### Backend: Render (gratis, recomendado)

> **Nota:** Hugging Face Spaces movió los Spaces con SDK Docker (y Gradio en
> cpu-basic) al plan PRO, así que ya no sirven para un backend gratuito.

El `Dockerfile` de la raíz construye el backend listo para [Render](https://render.com)
(plan free: 512 MB RAM, sin tarjeta): descarga el modelo ONNX y genera el índice
FAISS durante el build, por lo que el arranque es inmediato.

1. **Opción 1-click**: usa el blueprint incluido — en Render, *New → Blueprint* y pega
   la URL del repositorio (usará `render.yaml` automáticamente).
2. **Opción manual**: *New → Web Service* → conecta el repo → runtime **Docker**,
   build path `/`, instance **Free**.
3. Añade la variable de entorno `CORS_ORIGINS=https://<tu-proyecto>.netlify.app`.
   (El blueprint ya configura `MODEL_FILE=onnx/vision_model_int8.onnx` para caber en
   512 MB RAM; el índice se construye con el mismo modelo, así que no hay desajuste.)

> Límites del free: duerme a los 15 min sin tráfico (primera petición tarda
> ~30-60 s, carga del modelo incluida) y el almacenamiento es efímero (las
> subidas se pierden al reiniciar; el índice base vuelve solo).

**Variantes del modelo** (`MODEL_FILE`): `onnx/vision_model.onnx` (fp32, ~340 MB,
máxima calidad) o `onnx/vision_model_int8.onnx` (int8, ~110 MB). La calidad de
búsqueda es casi idéntica (mismo ranking, scores ~1% menores).

### Alternativas gratuitas

- **Cloudflare Tunnel**: si tu máquina ya corre la API, `cloudflared tunnel --url http://localhost:8000`
  te da una URL pública `*.trycloudflare.com` sin registro ni gasto (la máquina debe estar encendida).
- **Oracle Cloud Always Free**: 24 GB RAM ARM gratis para siempre (pide tarjeta en el
  registro y ~30 min de setup); se ejecuta el mismo `uv run uvicorn` sin Docker.

### Frontend: Netlify (gratis)

1. Sube `frontend/` como nuevo proyecto en Netlify.
2. Configura: build command `npm ci && npm run build`, publish directory `dist`.
3. Añade la variable de entorno `VITE_API_URL` con la URL de la API
   (`https://imagesearch-api.onrender.com`, o la URL de tu backend) para que la app
   llame al backend. En local no hace falta: el proxy de Vite usa `/api` por defecto.

## Arquitectura 🏗️

```
backend/
├── app/
│   ├── main.py              # FastAPI + CORS + static
│   ├── config.py            # Ajustes vía pydantic-settings (.env)
│   ├── routers/             # images, search, index
│   └── services/
│       ├── embedder.py      # Interfaz Embedder: ONNX (por defecto) + fallback PyTorch
│       ├── vector_store.py  # FAISS IndexFlatIP + metadatos (pickle)
│       └── indexer.py       # Indexado por lotes con dedupe por sha256
├── scripts/reindex.py       # Migración de un directorio de imágenes
└── tests/                   # pytest
frontend/
└── src/
    ├── App.tsx              # Búsqueda automática al elegir imagen
    ├── api.ts               # Cliente de la API
    └── components/          # UploadBox (drag&drop), ResultGrid
```

## Construido con 🛠️

- [FastAPI](https://fastapi.tiangolo.com/) — API web
- [CLIP](https://openai.com/research/clip) — embeddings de imagen (ViT-B/32)
- [ONNX Runtime](https://onnxruntime.ai/) — inferencia optimizada en CPU
- [FAISS](https://github.com/facebookresearch/faiss) — búsqueda de similitud vectorial
- [React](https://react.dev/) + [Vite](https://vite.dev/) + [Tailwind CSS](https://tailwindcss.com/)
- [uv](https://docs.astral.sh/uv/) — gestión de dependencias Python
