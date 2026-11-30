import os
from urllib.parse import quote_plus
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.orm import sessionmaker

from .models import Base

BASE_DIR = Path(__file__).resolve().parent.parent
env_path = BASE_DIR / ".env"
load_dotenv(env_path)


class Settings:
    DB_DRIVER: str = os.getenv("DB_DRIVER", "mssql+pyodbc")
    DB_SERVER: str = os.getenv("DB_SERVER", r"CarlosROG\SQLEXPRESS")
    DB_DATABASE: str = os.getenv("DB_DATABASE", "puente")
    DB_USERNAME: str = os.getenv("DB_USERNAME", "pruebas")
    DB_PASSWORD: str = os.getenv("DB_PASSWORD", "1234567890")
    DB_TRUST_SERVER_CERTIFICATE: str = os.getenv("DB_TRUST_SERVER_CERTIFICATE", "yes")
    DB_ENCRYPT: str = os.getenv("DB_ENCRYPT", "yes")
    DB_DRIVER_NAME: str = os.getenv("DB_DRIVER_NAME", "ODBC Driver 17 for SQL Server")
    DB_ECHO: str = os.getenv("DB_ECHO", "false").lower()
    DB_POOL_SIZE: int = int(os.getenv("DB_POOL_SIZE", "5"))
    DB_MAX_OVERFLOW: int = int(os.getenv("DB_MAX_OVERFLOW", "10"))
    DB_POOL_TIMEOUT: int = int(os.getenv("DB_POOL_TIMEOUT", "30"))

    @property
    def database_url(self) -> str:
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


settings = Settings()

engine = create_engine(
    settings.database_url,
    echo=settings.DB_ECHO == "true",
    pool_size=settings.DB_POOL_SIZE,
    max_overflow=settings.DB_MAX_OVERFLOW,
    pool_timeout=settings.DB_POOL_TIMEOUT,
    future=True,
)


@event.listens_for(engine, "before_cursor_execute")
def before_cursor_execute(conn, cursor, statement, parameters, context, executemany):
    clean_statement = " ".join(statement.split())
    print(f"\n[SQL QUERY] {clean_statement}")
    if parameters:
        print(f"      [PARAMS] {parameters}")


SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


@event.listens_for(SessionLocal, "do_orm_execute")
def log_orm_results(orm_execute_state):
    result = orm_execute_state.invoke_statement()
    try:
        if orm_execute_state.is_select:
            frozen = result.freeze()
            items = list(frozen())
            print(f"      [RESULTADOS] Total de registros: {len(items)}")
            for item in items[:5]:
                val = item[0] if (isinstance(item, (tuple, list)) or hasattr(item, "__getitem__")) and len(item) == 1 else item
                if hasattr(val, "__table__"):
                    row_dict = {col.name: getattr(val, col.name) for col in val.__table__.columns}
                    print(f"        -> {type(val).__name__}: {row_dict}")
                else:
                    print(f"        -> {val}")
            if len(items) > 5:
                print(f"        ... ({len(items) - 5} registros más ocultos)")
            return frozen()
        elif orm_execute_state.is_insert or orm_execute_state.is_update or orm_execute_state.is_delete:
            rowcount = getattr(result, "rowcount", None)
            if rowcount is not None and rowcount >= 0:
                print(f"      [RESULTADO] Filas afectadas: {rowcount}")
    except Exception as e:
        print(f"      [RESULTADO LOG ERROR] {e}")
    return result


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    Base.metadata.create_all(bind=engine)
    if "imagen_url" not in {column["name"] for column in inspect(engine).get_columns("talleres")}:
        with engine.begin() as connection:
            connection.execute(text("ALTER TABLE talleres ADD imagen_url VARCHAR(500) NULL"))

    with engine.begin() as connection:
        connection.execute(text("""
            UPDATE talleres
            SET imagen_url = CASE
                WHEN titulo LIKE '%medit%' OR titulo LIKE '%respir%' OR titulo LIKE '%bienestar%'
                    THEN 'https://images.unsplash.com/photo-1778694276944-66df489166e6?auto=format&fit=crop&w=900&q=85'
                WHEN titulo LIKE '%arte%' OR titulo LIKE '%creativ%' OR titulo LIKE '%pint%'
                    THEN 'https://images.unsplash.com/photo-1770739879041-22f0dfc37301?auto=format&fit=crop&w=900&q=85'
                WHEN titulo LIKE '%grupo%' OR titulo LIKE '%comunidad%'
                    THEN 'https://images.unsplash.com/photo-1766932901295-d4185660341b?auto=format&fit=crop&w=900&q=85'
                WHEN titulo LIKE '%habilidad%' OR titulo LIKE '%aprendiz%'
                    THEN 'https://images.unsplash.com/photo-1787725067126-52dc138367dc?auto=format&fit=crop&w=900&q=85'
                ELSE CASE (id % 4)
                    WHEN 0 THEN 'https://images.unsplash.com/photo-1766932901295-d4185660341b?auto=format&fit=crop&w=900&q=85'
                    WHEN 1 THEN 'https://images.unsplash.com/photo-1770739879041-22f0dfc37301?auto=format&fit=crop&w=900&q=85'
                    WHEN 2 THEN 'https://images.unsplash.com/photo-1778694276944-66df489166e6?auto=format&fit=crop&w=900&q=85'
                    ELSE 'https://images.unsplash.com/photo-1787725067126-52dc138367dc?auto=format&fit=crop&w=900&q=85'
                END
            END
            WHERE imagen_url IS NULL OR LTRIM(RTRIM(imagen_url)) = ''
        """))
