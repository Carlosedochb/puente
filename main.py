from pathlib import Path
from datetime import datetime, timezone

from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from backend.data import (
    HELP_NUMBER,
    PROFILE,
    RESOURCES,
    TESTIMONIALS,
    SPONSOR_QA,
    COMMUNITY_PINS,
    MOTIVATIONAL_QUOTES,
)

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(
    title="Puente",
    description="Plataforma de apoyo para personas en recuperación de alcohol y otras drogas.",
    version="1.0.0",
)

app.mount("/static", StaticFiles(directory=BASE_DIR / "frontend" / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "frontend" / "templates")


def common_context():
    return {
        "help_number": HELP_NUMBER,
        "year": datetime.now().year,
    }


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    context = common_context()
    context.update({
        "request": request,
        "page": "habilidades",
        "resources": RESOURCES,
    })
    return templates.TemplateResponse("habilidades.html", context)


@app.get("/habilidades", response_class=HTMLResponse)
async def habilidades(request: Request):
    context = common_context()
    context.update({
        "request": request,
        "page": "habilidades",
        "resources": RESOURCES,
    })
    return templates.TemplateResponse("habilidades.html", context)


@app.get("/comunidad", response_class=HTMLResponse)
async def comunidad(request: Request):
    context = common_context()
    context.update({
        "request": request,
        "page": "comunidad",
        "testimonials": TESTIMONIALS,
        "sponsor_qa": SPONSOR_QA,
        "pins": COMMUNITY_PINS,
        "quote": MOTIVATIONAL_QUOTES[0],
    })
    return templates.TemplateResponse("comunidad.html", context)


@app.get("/personal", response_class=HTMLResponse)
async def personal(request: Request):
    context = common_context()
    context.update({
        "request": request,
        "page": "personal",
        "profile": PROFILE,
        "quote": MOTIVATIONAL_QUOTES[1],
    })
    return templates.TemplateResponse("personal.html", context)


# ---------------------------
# API JSON
# ---------------------------

@app.get("/api/resources")
async def api_resources():
    return RESOURCES


@app.get("/api/community/pins")
async def api_community_pins():
    return COMMUNITY_PINS


@app.get("/api/testimonials")
async def api_testimonials():
    return TESTIMONIALS


@app.get("/api/sponsor-qa")
async def api_sponsor_qa():
    return SPONSOR_QA


@app.get("/api/profile")
async def api_profile():
    return PROFILE


@app.get("/api/help")
async def api_help():
    return {"number": HELP_NUMBER}


@app.post("/api/questions")
async def create_question(question: str = Form(...)):
    # En producción: guardar en una base de datos y asociar la pregunta
    # al usuario autenticado/padrino correspondiente.
    clean_question = question.strip()

    if not clean_question:
        return {"ok": False, "message": "Escribe una pregunta antes de enviarla."}

    return {
        "ok": True,
        "message": "Tu pregunta fue enviada.",
        "question": clean_question,
        "status": "pending",
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
