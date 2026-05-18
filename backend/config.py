"""
backend/config.py – Configuración centralizada del servidor.
Lee variables de entorno o usa valores por defecto para desarrollo.
"""
import os
from functools import lru_cache
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # ── Base de datos MySQL ──────────────────────────────────────
    MYSQL_HOST:     str = "localhost"
    MYSQL_PORT:     int = int(os.getenv("MYSQL_PORT", "3306"))
    MYSQL_USER:     str = os.getenv("MYSQL_USER", "root")
    MYSQL_PASSWORD: str = os.getenv("MYSQL_PASSWORD", "root")
    MYSQL_DB:       str = os.getenv("MYSQL_DB", "inventario_db")

    # ── JWT ──────────────────────────────────────────────────────
    SECRET_KEY: str = os.getenv(
        "SECRET_KEY",
        "cambia_esta_clave_en_produccion_min_32_chars"
    )
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440  # 24 horas

    # ── App ──────────────────────────────────────────────────────
    APP_NAME: str = "SistemaInventario Pro API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = os.getenv("DEBUG", "true").lower() == "true"

    # ✅ URL ASINCRONA (la que usa FastAPI)
    @property
    def DATABASE_URL(self) -> str:
        return (
            f"mysql+aiomysql://{self.MYSQL_USER}:{self.MYSQL_PASSWORD}"
            f"@{self.MYSQL_HOST}:{self.MYSQL_PORT}/{self.MYSQL_DB}"
            f"?charset=utf8mb4"
        )

    # ✅ URL SINCRONA (opcional)
    @property
    def DATABASE_URL_SYNC(self) -> str:
        return (
            f"mysql+pymysql://{self.MYSQL_USER}:{self.MYSQL_PASSWORD}"
            f"@{self.MYSQL_HOST}:{self.MYSQL_PORT}/{self.MYSQL_DB}"
            f"?charset=utf8mb4"
        )

    class Config:
        env_file = ".env"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()