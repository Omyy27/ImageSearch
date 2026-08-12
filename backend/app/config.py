from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    model_id: str = "Xenova/clip-vit-base-patch32"
    model_file: str = "onnx/vision_model.onnx"
    embedding_dim: int = 512
    data_dir: Path = Path(__file__).resolve().parents[2] / "data"
    max_upload_mb: int = 10
    max_pixels: int = 25_000_000
    batch_size: int = 32
    top_k: int = 10
    use_onnx: bool = True
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    debug: bool = False
    index_token: str = ""
    rate_limit_per_minute: int = 20

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def upload_dir(self) -> Path:
        return self.data_dir / "uploads"

    @property
    def dataset_dir(self) -> Path:
        return self.data_dir / "dataset"

    @property
    def faiss_path(self) -> Path:
        return self.data_dir / "index.faiss"

    @property
    def metadata_path(self) -> Path:
        return self.data_dir / "index.pkl"

    def ensure_dirs(self) -> None:
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        self.dataset_dir.mkdir(parents=True, exist_ok=True)


settings = Settings()
