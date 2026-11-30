# Puente — Project Map for AI

> FastAPI + HTML/CSS/JS platform supporting people in recovery from alcohol and drug addiction.

## Quick Start

```bash
cd puente_app
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

Open `http://127.0.0.1:8000` — routes: `/`, `/habilidades`, `/comunidad`, `/personal`, `/docs`.

---

## Tech Stack

| Layer        | Technology            |
|-------------|-----------------------|
| Backend      | FastAPI, SQLAlchemy 2.x, Uvicorn |
| SQL Server   | pyodbc (ODBC Driver 17) |
| Frontend     | Jinja2 templates, vanilla HTML/CSS/JS |
| Env config   | python-dotenv, `.env` file |

---

## Project Structure

```
puente_app/
├── main.py                    # FastAPI app — routes, templates, static, API endpoints
├── requirements.txt           # Python dependencies
├── README.md                  # User-facing README
├── .env                       # Environment variables (DO NOT commit)
├── PROJECT_MAP.md             # This file — AI guide
├── backend/
│   ├── __init__.py            # Empty (package marker)
│   ├── models.py              # SQLAlchemy ORM models (DeclarativeBase)
│   ├── config.py              # DB engine, session, get_db dependency, init_db
│   └── data.py                # Temporary hardcoded data (resources, profiles, etc.)
└── frontend/
    ├── templates/
    │   ├── base.html          # Base layout — nav, footer, common blocks
    │   ├── habilidades.html   # Skills/resources page
    │   ├── comunidad.html     # Community map, testimonials, Q&A
    │   └── personal.html      # User profile page
    └── static/
        ├── css/styles.css
        └── js/
            ├── app.js
            └── map.js
```

---

## Key Files

### `main.py` — Application Entry Point
- Defines the FastAPI app with `lifespan` context manager
- On startup: calls `init_db()` (wrapped in try/except so the app starts even if DB is unavailable)
- Mounts static files at `/static`
- Uses Jinja2 templates from `frontend/templates/`
- Defines `common_context()` helper returning `help_number` and `year`
- **HTML routes (auth):**
  - `GET /`, `GET /habilidades` → renders `habilidades.html` — **public** (optional user)
  - `GET /comunidad` → renders `comunidad.html` — **public** (optional user)
  - `GET /personal` → renders `personal.html` — **requires login** (redirect to `/login`)
- **API routes:**
  - `GET /api/community/pins` → active map pins from DB
  - `GET /api/testimonials` → approved testimonials from DB
  - `GET /api/sponsor-qa` → answered Q&A from DB
  - `GET /api/profile` → authenticated user profile
  - `GET /api/help` → `{"number": HELP_NUMBER}`
  - `POST /api/questions` → submits question to `preguntas_padrino` table (requires login)
  - `GET /api/talleres/{id}/pasos` → taller steps + user progress (public)
  - `POST /api/talleres/{id}/iniciar` → get/create user progress record (requires login)
  - `POST /api/talleres/{id}/avanzar` → advance ultimopaso or mark terminado (requires login)

### `backend/models.py` — Database Models
Uses SQLAlchemy 2.x style with `Mapped`/`mapped_column`. All models inherit from `Base(DeclarativeBase)`.

| Model             | Table                | Key Fields |
|-------------------|----------------------|------------|
| `User`            | `users`              | id, nombre, email, password_hash, rol, fecha_inicio_sobriedad, activo, created_at |
| `Frase`           | `frases`             | id, texto, autor, activa, created_at |
| `PuntoMapa`       | `puntos_mapa`        | id, titulo, tipo, latitud, longitud, direccion, telefono, activo |
| `Testimonio`      | `testimonios`        | id, usuario_id, nombre_publico, edad, texto, aprobado, created_at |
| `PreguntaPadrino` | `preguntas_padrino`  | id, usuario_id, padrino_id, pregunta, respuesta, estado, created_at |
| `Ejercicio`       | `ejercicios`         | id, titulo, categoria, descripcion, instrucciones, duracion_minutos, activo |
| `Contacto`        | `contactos`          | id, usuario_id, nombre, relacion, telefono, email, es_emergencia, created_at |
| `Taller`          | `talleres`           | id, titulo, descripcion, fecha_inicio, fecha_fin, ubicacion, capacidad, activo |
| `PasoTaller`      | `pasos_talleres`     | id, tallerid (FK talleres), paso (int), descripcion (text) |
| `UsuarioTaller`   | `usuarios_talleres`  | id, tallerid (FK talleres), userid (FK users), ultimopaso (int), terminado (bool) |
| `Motivacion`      | `motivaciones`       | id, usuario_id, motivacion, principal, created_at |

**Relationships:**
- `User` ↔ `Testimonio` (one-to-many)
- `User` → `PreguntaPadrino` (sent, foreign_key=usuario_id)
- `User` → `PreguntaPadrino` (received, foreign_key=padrino_id)
- `User` ↔ `Contacto` (one-to-many)
- `User` ↔ `Motivacion` (one-to-many, cascade delete)
- `User` ↔ `UsuarioTaller` (one-to-many, cascade delete) — tracks taller progress
- `Taller` ↔ `PasoTaller` (one-to-many, cascade delete, ordered by `paso`)
- `Taller` ↔ `UsuarioTaller` (one-to-many, cascade delete)

### `backend/config.py` — Database Configuration
- Loads `.env` via `python-dotenv` (path: `puente_app/.env`)
- `settings` object holds all DB config from environment variables
- `database_url` property builds the URL with proper URL-encoding for server name (backslash-safe) and credentials
- `engine` — SQLAlchemy engine for SQL Server (`mssql+pyodbc`)
- `SessionLocal` — session factory
- `get_db()` — FastAPI dependency yielding a DB session
- `init_db()` — calls `Base.metadata.create_all(bind=engine)` to create all tables

### `backend/data.py` — Temporary Data
Module-level constants used as mock data (replaces DB queries for now):
- `HELP_NUMBER` — emergency helpline placeholder
- `RESOURCES` — list of resource objects (id, category, title, description, type, image)
- `TESTIMONIALS` — list of testimonial dicts
- `SPONSOR_QA` — FAQ list for sponsor questions
- `COMMUNITY_PINS` — map pin locations with lat/lng
- `PROFILE` — user profile dict
- `MOTIVATIONAL_QUOTES` — list of quote strings

### `requirements.txt`
```
python-dotenv>=1.0,<2
pyodbc>=5.0,<6
fastapi>=0.115,<1
uvicorn[standard]>=0.30,<1
jinja2>=3.1,<4
python-multipart>=0.0.9,<1
sqlalchemy>=2.0,<3
```

---

## Database Connection

Configured via `.env` file in `puente_app/`. Loaded by `backend/config.py`.

### `.env` Variables

| Variable                   | Default                          | Description |
|---------------------------|----------------------------------|-------------|
| `DB_DRIVER`               | `mssql+pyodbc`                   | SQLAlchemy driver scheme |
| `DB_SERVER`               | `(localdb)\MSSQLLocalDB`         | SQL Server instance (Windows Auth local) |
| `DB_DATABASE`             | `puente_app`                     | Target database name |
| `DB_USERNAME`             | *(empty)*                        | SQL auth username (leave empty for Windows Auth) |
| `DB_PASSWORD`             | *(empty)*                        | SQL auth password |
| `DB_TRUST_SERVER_CERTIFICATE` | `yes`                         | Trust server certificate |
| `DB_ENCRYPT`              | `yes`                            | Encrypt connection |
| `DB_DRIVER_NAME`          | `ODBC Driver 17 for SQL Server`  | ODBC driver name |
| `DB_ECHO`                 | `false`                          | Log SQL queries |
| `DB_POOL_SIZE`            | `5`                              | Connection pool size |
| `DB_MAX_OVERFLOW`         | `10`                             | Max overflow connections |
| `DB_POOL_TIMEOUT`         | `30`                             | Pool timeout (seconds) |

### How to use the DB in routes
```python
from backend.config import get_db, init_db

# In a route:
@app.get("/api/users/{user_id}")
async def get_user(user_id: int, db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    return user

# On startup (or manually):
init_db()
```

---

## Conventions & Patterns

1. **Templates extend `base.html`** — all pages inherit from it via `{% extends "base.html" %}`.
2. **`common_context()`** adds `year` (int) and `help_number` (str) to every template context.
3. **Services pattern** — each model has a `CRUDBase` subclass in `backend/services.py`; service instances are imported in `main.py`.
4. **API endpoints return plain Python lists/dicts** — FastAPI auto-serializes to JSON.
5. **Models use SQLAlchemy 2.x `Mapped` style** — no `Column()`, use `mapped_column()`.
6. **Auth:** `get_current_user` (optional), `require_user`/`require_user_redirect` (mandatory), `require_admin`. `/habilidades` and `/comunidad` are public; `/personal` requires login.
7. **Spanish-language UI** — strings, field names, and content are in Spanish.
8. **Taller flow:** `PasoTaller` stores steps per taller (4 seeded per taller). `UsuarioTaller` tracks per-user progress (`ultimopaso`, `terminado`). Modal in `habilidades.html` calls `/api/talleres/{id}/pasos` and `/api/talleres/{id}/avanzar`.
9. **Admin panel** at `/admin` — covers all tables including `pasos_talleres`.
