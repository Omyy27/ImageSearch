from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.routers import images, index, search
from app.state import get_store

app = FastAPI(
    title="ImageSearch API",
    version="0.1.0",
    docs_url="/docs" if settings.debug else None,
    redoc_url="/redoc" if settings.debug else None,
    openapi_url="/api/openapi.json" if settings.debug else None,
)


@app.middleware("http")
async def security_headers(request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    return response


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_methods=["*"],
    allow_headers=["*"],
)

settings.ensure_dirs()
app.mount("/uploads", StaticFiles(directory=settings.upload_dir), name="uploads")

app.include_router(images.router)
app.include_router(search.router)
app.include_router(index.router)


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "indexed": get_store().count}


@app.get("/api/images/{image_id}/file")
def serve_dataset_image(image_id: int):
    from fastapi import HTTPException
    from fastapi.responses import FileResponse

    store = get_store()
    meta = next((m for m in store.metadata if m.id == image_id), None)
    if meta is None:
        raise HTTPException(status_code=404, detail="Imagen no encontrada")
    return FileResponse(meta.path)
