import os
from urllib.parse import quote_plus
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from .models import Base

BASE_DIR = Path(__file__).resolve().parent.parent
env_path = BASE_DIR / ".env"
load_dotenv(env_path)


class Settings:
    DB_DRIVER: str = os.getenv("DB_DRIVER", "sqlite")
    DB_SERVER: str = os.getenv("DB_SERVER", "(localdb)\\MSSQLLocalDB")
    DB_DATABASE: str = os.getenv("DB_DATABASE", "puente_app")
    DB_USERNAME: str = os.getenv("DB_USERNAME", "")
    DB_PASSWORD: str = os.getenv("DB_PASSWORD", "")
    DB_TRUST_SERVER_CERTIFICATE: str = os.getenv("DB_TRUST_SERVER_CERTIFICATE", "yes")
    DB_ENCRYPT: str = os.getenv("DB_ENCRYPT", "no")
    DB_DRIVER_NAME: str = os.getenv("DB_DRIVER_NAME", "ODBC Driver 17 for SQL Server")
    DB_ECHO: str = os.getenv("DB_ECHO", "false").lower()
    DB_POOL_SIZE: int = int(os.getenv("DB_POOL_SIZE", "5"))
    DB_MAX_OVERFLOW: int = int(os.getenv("DB_MAX_OVERFLOW", "10"))
    DB_POOL_TIMEOUT: int = int(os.getenv("DB_POOL_TIMEOUT", "30"))

    @property
    def database_url(self) -> str:
        if self.DB_DRIVER == "sqlite":
            db_path = BASE_DIR / "puente.db"
            return f"sqlite:///{db_path}"
        if self.DB_DRIVER == "mssql+pyodbc":
            driver = quote_plus(self.DB_DRIVER_NAME)
            server = self.DB_SERVER
            trust_cert = self.DB_TRUST_SERVER_CERTIFICATE
            encrypt = "yes" if self.DB_ENCRYPT == "yes" else "no"

            query_params = f"driver={driver}&TrustServerCertificate={trust_cert}&Encrypt={encrypt}"

            if self.DB_USERNAME and self.DB_PASSWORD:
                user = quote_plus(self.DB_USERNAME)
                pwd = quote_plus(self.DB_PASSWORD)
                return (
                    f"mssql+pyodbc://{user}:{pwd}@{server}/{self.DB_DATABASE}?{query_params}"
                )
            else:
                return (
                    f"mssql+pyodbc://@{server}/{self.DB_DATABASE}"
                    f"?trusted_connection=yes&{query_params}"
                )
        return os.getenv("DATABASE_URL", "")


settings = Settings()

engine = create_engine(
    settings.database_url,
    echo=settings.DB_ECHO == "true",
    pool_size=settings.DB_POOL_SIZE,
    max_overflow=settings.DB_MAX_OVERFLOW,
    pool_timeout=settings.DB_POOL_TIMEOUT,
    future=True,
    connect_args={"check_same_thread": False} if settings.DB_DRIVER == "sqlite" else {},
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    Base.metadata.create_all(bind=engine)
