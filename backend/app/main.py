from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.routers import images, index, search
from app.state import get_store

app = FastAPI(title="ImageSearch API", version="0.1.0")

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
    from fastapi.responses import FileResponse

    store = get_store()
    meta = next((m for m in store.metadata if m.id == image_id), None)
    if meta is None:
        from fastapi import HTTPException

        raise HTTPException(status_code=404, detail="Imagen no encontrada")
    return FileResponse(meta.path)
