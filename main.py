import logging
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Request, Form, Depends, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from backend.config import init_db, get_db
from backend.auth import (
    hash_password, verify_password, create_session_token, set_session_cookie,
    clear_session_cookie, get_current_user, require_user, require_user_redirect, require_admin
)
from backend.services import (
    user_service, frase_service, punto_mapa_service, testimonio_service,
    pregunta_padrino_service, ejercicio_service, contacto_service, taller_service,
    motivacion_service, paso_taller_service, usuario_taller_service
)
from backend.models import User, Frase, PuntoMapa, Testimonio, PreguntaPadrino, Ejercicio, Contacto, Taller, PasoTaller, UsuarioTaller, Motivacion

BASE_DIR = Path(__file__).resolve().parent
logger = logging.getLogger(__name__)

HELP_NUMBER = "800 911 2000"


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        init_db()
    except Exception as e:
        logger.warning("No se pudo conectar a la base de datos en startup: %s", e)
    yield


app = FastAPI(
    title="Puente",
    description="Plataforma de apoyo para personas en recuperación de alcohol y otras drogas.",
    version="1.0.0",
    lifespan=lifespan,
)

app.mount("/static", StaticFiles(directory=BASE_DIR / "frontend" / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "frontend" / "templates")


@app.middleware("http")
async def log_request_queries(request: Request, call_next):
    if not request.url.path.startswith("/static"):
        print(f"\n==================== [PÁGINA: {request.method} {request.url.path}] ====================")
    response = await call_next(request)
    return response


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    if exc.status_code == 302 and "Location" in exc.headers:
        return RedirectResponse(url=exc.headers["Location"], status_code=302)
    # For other exceptions, return JSON for API routes, HTML for web routes
    if request.url.path.startswith("/api/"):
        return Response(content=exc.detail, status_code=exc.status_code)
    # For web routes, could render an error page
    raise exc


def common_context(request: Request, user: Optional[User] = None):
    return {
        "request": request,
        "help_number": HELP_NUMBER,
        "year": datetime.now().year,
        "current_user": user,
    }


# ---------------------------
# Auth Routes
# ---------------------------

@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request, user: User = Depends(get_current_user)):
    if user:
        return RedirectResponse(url="/personal", status_code=302)
    return templates.TemplateResponse(request=request, name="login.html", context=common_context(request))


@app.post("/login")
async def login(
    request: Request,
    response: Response,
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    user = user_service.get_by_email(db, email)
    if not user or not verify_password(password, user.password_hash):
        context = common_context(request)
        context.update({"error": "Email o contraseña incorrectos", "email": email})
        return templates.TemplateResponse(request=request, name="login.html", context=context, status_code=400)
    if not user.activo:
        context = common_context(request)
        context.update({"error": "Usuario inactivo", "email": email})
        return templates.TemplateResponse(request=request, name="login.html", context=context, status_code=403)
    token = create_session_token(user.id, user.rol)
    redirect_response = RedirectResponse(url="/personal", status_code=302)
    set_session_cookie(redirect_response, token)
    return redirect_response


@app.get("/register", response_class=HTMLResponse)
async def register_page(request: Request):
    user = get_current_user(request, next(get_db()))
    if user:
        return RedirectResponse(url="/personal", status_code=302)
    return templates.TemplateResponse(request=request, name="register.html", context=common_context(request))


@app.post("/register")
async def register(
    request: Request,
    response: Response,
    nombre: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    if user_service.get_by_email(db, email):
        context = common_context(request)
        context.update({"error": "El email ya está registrado", "nombre": nombre, "email": email})
        return templates.TemplateResponse(request=request, name="register.html", context=context, status_code=400)
    user = user_service.create(db, {
        "nombre": nombre,
        "email": email,
        "password_hash": hash_password(password),
        "rol": "usuario",
        "activo": True,
    })
    token = create_session_token(user.id, user.rol)
    redirect_response = RedirectResponse(url="/personal", status_code=302)
    set_session_cookie(redirect_response, token)
    return redirect_response


@app.post("/logout")
async def logout(response: Response):
    clear_session_cookie(response)
    return RedirectResponse(url="/login", status_code=302)


# ---------------------------
# Main Pages (DB-backed)
# ---------------------------

@app.get("/", response_class=HTMLResponse)
async def home(request: Request, user: Optional[User] = Depends(get_current_user), db: Session = Depends(get_db)):
    context = common_context(request, user)
    talleres = taller_service.get_active(db)
    iniciados = {ut.tallerid for ut in usuario_taller_service.get_iniciados_by_usuario(db, user.id)} if user else set()
    context.update({
        "page": "habilidades",
        "frases": frase_service.get_active(db),
        "talleres": talleres,
        "talleres_iniciados_ids": iniciados,
    })
    return templates.TemplateResponse(request=request, name="habilidades.html", context=context)


@app.get("/habilidades", response_class=HTMLResponse)
async def habilidades(request: Request, user: Optional[User] = Depends(get_current_user), db: Session = Depends(get_db)):
    context = common_context(request, user)
    talleres = taller_service.get_active(db)
    iniciados = {ut.tallerid for ut in usuario_taller_service.get_iniciados_by_usuario(db, user.id)} if user else set()
    context.update({
        "page": "habilidades",
        "frases": frase_service.get_active(db),
        "talleres": talleres,
        "talleres_iniciados_ids": iniciados,
    })
    return templates.TemplateResponse(request=request, name="habilidades.html", context=context)


@app.get("/comunidad", response_class=HTMLResponse)
async def comunidad(request: Request, user: Optional[User] = Depends(get_current_user), db: Session = Depends(get_db)):
    context = common_context(request, user)
    frase = frase_service.get_random_active(db)
    pins = punto_mapa_service.get_active(db)
    pins_data = [
        {"id": p.id, "lat": p.latitud, "lng": p.longitud, "type": p.tipo, "label": p.titulo, "titulo": p.titulo, "descripcion": p.descripcion, "direccion": p.direccion, "telefono": p.telefono}
        for p in pins
    ]
    context.update({
        "page": "comunidad",
        "testimonials": testimonio_service.get_approved(db),
        "sponsor_qa": pregunta_padrino_service.get_answered(db),
        "pins": pins_data,
        "quote": frase.texto if frase else "El cambio es posible, y no tienes que hacerlo solo.",
    })
    return templates.TemplateResponse(request=request, name="comunidad.html", context=context)


@app.get("/personal", response_class=HTMLResponse)
async def personal(request: Request, user: User = Depends(require_user_redirect), db: Session = Depends(get_db)):
    context = common_context(request, user)
    frase = frase_service.get_random_active(db)
    motivaciones = motivacion_service.get_by_usuario(db, user.id)
    principal_motivacion = motivacion_service.get_principal(db, user.id)
    
    profile = {
        "id": user.id,
        "name": user.nombre,
        "email": user.email,
        "sobriety_start": user.fecha_inicio_sobriedad.strftime("%Y-%m-%d") if user.fecha_inicio_sobriedad else "",
        "sobriety_start_iso": user.fecha_inicio_sobriedad.isoformat() if user.fecha_inicio_sobriedad else "",
        "sobriety_label": "Calculando..." if user.fecha_inicio_sobriedad else "Fecha de sobriedad no configurada",
        "badges": ["🏆"] * 5,
        "main_motivation": principal_motivacion.motivacion if principal_motivacion else "Ser la mejor versión de mí, por la vida que quiero construir.",
        "motivations": [m.motivacion for m in motivaciones],
        "avatar": f"https://api.dicebear.com/9.x/adventurer/svg?seed={user.nombre}",
    }

    # Talleres iniciados con datos completos
    ut_list = db.query(UsuarioTaller).filter(
        UsuarioTaller.userid == user.id,
        UsuarioTaller.ultimopaso > 0
    ).all()
    talleres_iniciados = []
    for ut in ut_list:
        taller = taller_service.get(db, ut.tallerid)
        if taller:
            total_pasos = len(paso_taller_service.get_by_taller(db, ut.tallerid))
            talleres_iniciados.append({
                "taller": taller,
                "ultimopaso": ut.ultimopaso,
                "terminado": ut.terminado,
                "total_pasos": total_pasos,
            })

    context.update({
        "page": "personal",
        "profile": profile,
        "motivaciones_db": motivaciones,
        "testimonios": testimonio_service.get_by_usuario(db, user.id),
        "contactos": contacto_service.get_by_usuario(db, user.id),
        "talleres_iniciados": talleres_iniciados,
        "quote": frase.texto if frase else "Lo que hoy te cuesta, mañana será tu fuerza.",
    })
    return templates.TemplateResponse(request=request, name="personal.html", context=context)


@app.post("/personal/sobriedad")
async def update_sobriedad(
    request: Request,
    fecha_sobriedad: str = Form(""),
    user: User = Depends(require_user_redirect),
    db: Session = Depends(get_db)
):
    fecha_str = fecha_sobriedad.strip()
    if fecha_str:
        try:
            dt = datetime.strptime(fecha_str, "%Y-%m-%d").replace(tzinfo=timezone.utc)
            if dt.date() > datetime.now(timezone.utc).date():
                raise HTTPException(status_code=400, detail="La fecha de sobriedad no puede ser futura")
            user.fecha_inicio_sobriedad = dt
        except ValueError:
            raise HTTPException(status_code=400, detail="Formato de fecha invalido")
    else:
        user.fecha_inicio_sobriedad = None
    db.commit()
    db.refresh(user)
    return RedirectResponse(url="/personal", status_code=303)


@app.post("/personal/motivaciones")
async def add_motivacion(
    request: Request,
    motivacion: str = Form(...),
    principal: bool = Form(False),
    user: User = Depends(require_user_redirect),
    db: Session = Depends(get_db)
):
    clean = motivacion.strip()
    if clean:
        if principal:
            db.query(Motivacion).filter(Motivacion.usuario_id == user.id).update({"principal": False})
        # Si es la primera motivacion del usuario, la marcamos como principal por defecto
        existing_count = db.query(Motivacion).filter(Motivacion.usuario_id == user.id).count()
        is_main = principal or (existing_count == 0)
        m = Motivacion(
            usuario_id=user.id,
            motivacion=clean,
            principal=is_main,
        )
        db.add(m)
        db.commit()
    return RedirectResponse(url="/personal", status_code=303)


@app.post("/personal/motivaciones/{motivacion_id}/principal")
async def set_principal_motivacion_route(
    motivacion_id: int,
    user: User = Depends(require_user_redirect),
    db: Session = Depends(get_db)
):
    motivacion_service.set_principal(db, user.id, motivacion_id)
    return RedirectResponse(url="/personal", status_code=303)


@app.post("/personal/motivaciones/{motivacion_id}/eliminar")
async def delete_motivacion_route(
    motivacion_id: int,
    user: User = Depends(require_user_redirect),
    db: Session = Depends(get_db)
):
    m = motivacion_service.get(db, motivacion_id)
    if m and m.usuario_id == user.id:
        was_principal = m.principal
        db.delete(m)
        db.commit()
        if was_principal:
            remaining = motivacion_service.get_by_usuario(db, user.id)
            if remaining:
                remaining[0].principal = True
                db.commit()
    return RedirectResponse(url="/personal", status_code=303)


# ---------------------------
# API JSON (DB-backed)
# ---------------------------

@app.get("/api/frases")
async def api_frases(db: Session = Depends(get_db)):
    return [{"id": f.id, "texto": f.texto, "autor": f.autor} for f in frase_service.get_active(db)]


@app.get("/api/ejercicios")
async def api_ejercicios(db: Session = Depends(get_db)):
    return [{"id": e.id, "titulo": e.titulo, "categoria": e.categoria, "descripcion": e.descripcion, "instrucciones": e.instrucciones, "duracion_minutos": e.duracion_minutos} for e in ejercicio_service.get_active(db)]


@app.get("/api/community/pins")
async def api_community_pins(db: Session = Depends(get_db)):
    return [{"id": p.id, "lat": p.latitud, "lng": p.longitud, "type": p.tipo, "label": p.titulo, "titulo": p.titulo, "descripcion": p.descripcion, "direccion": p.direccion, "telefono": p.telefono} for p in punto_mapa_service.get_active(db)]


@app.get("/api/testimonials")
async def api_testimonials(db: Session = Depends(get_db)):
    return [{"id": t.id, "name": t.nombre_publico, "age": t.edad, "text": t.texto} for t in testimonio_service.get_approved(db)]


@app.get("/api/sponsor-qa")
async def api_sponsor_qa(db: Session = Depends(get_db)):
    return [{"id": q.id, "question": q.pregunta, "answer": q.respuesta} for q in pregunta_padrino_service.get_answered(db)]


@app.get("/api/profile")
async def api_profile(user: User = Depends(require_user), db: Session = Depends(get_db)):
    motivaciones = motivacion_service.get_by_usuario(db, user.id)
    principal_motivacion = motivacion_service.get_principal(db, user.id)
    return {
        "id": user.id,
        "name": user.nombre,
        "sobriety_start": user.fecha_inicio_sobriedad.isoformat() if user.fecha_inicio_sobriedad else None,
        "sobriety_label": "Calculando..." if user.fecha_inicio_sobriedad else "Sin fecha",
        "badges": ["🏆"] * 5,
        "main_motivation": principal_motivacion.motivacion if principal_motivacion else "Ser la mejor versión de mí, por la vida que quiero construir.",
        "motivations": [m.motivacion for m in motivaciones],
        "avatar": f"https://api.dicebear.com/9.x/adventurer/svg?seed={user.nombre}",
    }


@app.get("/api/help")
async def api_help():
    return {"number": HELP_NUMBER}


@app.post("/api/questions")
async def create_question(
    question: str = Form(...),
    user: User = Depends(require_user),
    db: Session = Depends(get_db)
):
    clean_question = question.strip()
    if not clean_question:
        return {"ok": False, "message": "Escribe una pregunta antes de enviarla."}
    pregunta = pregunta_padrino_service.create(db, {
        "usuario_id": user.id,
        "pregunta": clean_question,
        "estado": "pendiente",
    })
    return {
        "ok": True,
        "message": "Tu pregunta fue enviada.",
        "question": clean_question,
        "status": "pending",
        "id": pregunta.id,
    }


# ---------------------------
# Taller Progreso Routes
# ---------------------------

@app.get("/api/talleres/{taller_id}/pasos")
async def get_taller_pasos(
    taller_id: int,
    user: Optional[User] = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    taller = taller_service.get(db, taller_id)
    if not taller or not taller.activo:
        raise HTTPException(status_code=404, detail="Taller no encontrado")
    pasos = paso_taller_service.get_by_taller(db, taller_id)
    progreso = usuario_taller_service.get_progreso(db, user.id, taller_id) if user else None
    return {
        "taller": {"id": taller.id, "titulo": taller.titulo, "descripcion": taller.descripcion},
        "pasos": [{"id": p.id, "paso": p.paso, "descripcion": p.descripcion} for p in pasos],
        "ultimopaso": progreso.ultimopaso if progreso else 1,
        "terminado": progreso.terminado if progreso else False,
        "total": len(pasos),
    }


@app.post("/api/talleres/{taller_id}/avanzar")
async def avanzar_paso(
    taller_id: int,
    user: User = Depends(require_user),
    db: Session = Depends(get_db)
):
    taller = taller_service.get(db, taller_id)
    if not taller:
        raise HTTPException(status_code=404, detail="Taller no encontrado")
    progreso = usuario_taller_service.get_or_create(db, user.id, taller_id)
    total_pasos = len(paso_taller_service.get_by_taller(db, taller_id))
    if progreso.terminado:
        return {"ok": True, "terminado": True, "ultimopaso": progreso.ultimopaso, "total": total_pasos}
    if progreso.ultimopaso < total_pasos:
        progreso.ultimopaso += 1
    else:
        progreso.terminado = True
    db.commit()
    db.refresh(progreso)
    return {"ok": True, "terminado": progreso.terminado, "ultimopaso": progreso.ultimopaso, "total": total_pasos}


@app.post("/api/talleres/{taller_id}/retroceder")
async def retroceder_paso(
    taller_id: int,
    user: User = Depends(require_user),
    db: Session = Depends(get_db)
):
    taller = taller_service.get(db, taller_id)
    if not taller:
        raise HTTPException(status_code=404, detail="Taller no encontrado")
    progreso = usuario_taller_service.retroceder_paso(db, user.id, taller_id)
    if not progreso:
        return {"ok": False, "message": "Ya estás en el primer paso"}
    total_pasos = len(paso_taller_service.get_by_taller(db, taller_id))
    paso_actual = paso_taller_service.get_paso(db, taller_id, progreso.ultimopaso)
    return {
        "ok": True,
        "terminado": False,
        "ultimopaso": progreso.ultimopaso,
        "total": total_pasos,
        "descripcion_paso": paso_actual.descripcion if paso_actual else "",
    }


@app.post("/api/talleres/{taller_id}/iniciar")
async def iniciar_taller(
    taller_id: int,
    user: User = Depends(require_user),
    db: Session = Depends(get_db)
):
    taller = taller_service.get(db, taller_id)
    if not taller:
        raise HTTPException(status_code=404, detail="Taller no encontrado")
    progreso = usuario_taller_service.get_or_create(db, user.id, taller_id)
    total_pasos = len(paso_taller_service.get_by_taller(db, taller_id))
    paso_actual = paso_taller_service.get_paso(db, taller_id, progreso.ultimopaso)
    return {
        "ok": True,
        "taller": {"id": taller.id, "titulo": taller.titulo},
        "ultimopaso": progreso.ultimopaso,
        "terminado": progreso.terminado,
        "total": total_pasos,
        "descripcion_paso": paso_actual.descripcion if paso_actual else "",
    }


# ---------------------------
# Admin Routes
# ---------------------------

ADMIN_TABLES = {
    "users": {"model": User, "service": user_service, "label": "Usuarios"},
    "frases": {"model": Frase, "service": frase_service, "label": "Frases"},
    "puntos_mapa": {"model": PuntoMapa, "service": punto_mapa_service, "label": "Puntos del mapa"},
    "testimonios": {"model": Testimonio, "service": testimonio_service, "label": "Testimonios"},
    "preguntas_padrino": {"model": PreguntaPadrino, "service": pregunta_padrino_service, "label": "Preguntas a padrino"},
    "ejercicios": {"model": Ejercicio, "service": ejercicio_service, "label": "Ejercicios"},
    "contactos": {"model": Contacto, "service": contacto_service, "label": "Contactos"},
    "talleres": {"model": Taller, "service": taller_service, "label": "Talleres"},
    "pasos_talleres": {"model": PasoTaller, "service": paso_taller_service, "label": "Pasos de talleres"},
    "motivaciones": {"model": Motivacion, "service": motivacion_service, "label": "Motivaciones"},
}


def get_admin_context(request: Request, user: User, current_table: str = None, **extra):
    context = common_context(request, user)
    context.update({
        "page": "admin",
        "tables": ADMIN_TABLES,
        "current_table": current_table,
    })
    context.update(extra)
    return context


@app.get("/admin", response_class=HTMLResponse)
async def admin_dashboard(request: Request, user: User = Depends(require_admin), db: Session = Depends(get_db)):
    counts = {}
    for key, info in ADMIN_TABLES.items():
        counts[key] = db.query(info["model"]).count()
    context = get_admin_context(request, user, counts=counts)
    return templates.TemplateResponse(request=request, name="admin/dashboard.html", context=context)


@app.get("/admin/{table}", response_class=HTMLResponse)
async def admin_list(table: str, request: Request, user: User = Depends(require_admin), db: Session = Depends(get_db)):
    if table not in ADMIN_TABLES:
        raise HTTPException(status_code=404, detail="Tabla no encontrada")
    info = ADMIN_TABLES[table]
    items = info["service"].get_all(db)
    columns = [c.name for c in info["model"].__table__.columns]
    counts = {}
    for key, t_info in ADMIN_TABLES.items():
        counts[key] = db.query(t_info["model"]).count()
    context = get_admin_context(request, user, current_table=table, items=items, columns=columns, table_info=info, counts=counts)
    return templates.TemplateResponse(request=request, name="admin/list.html", context=context)


@app.get("/admin/{table}/new", response_class=HTMLResponse)
async def admin_new(table: str, request: Request, user: User = Depends(require_admin), db: Session = Depends(get_db)):
    if table not in ADMIN_TABLES:
        raise HTTPException(status_code=404, detail="Tabla no encontrada")
    info = ADMIN_TABLES[table]
    columns = []
    for c in info["model"].__table__.columns:
        if c.name == "id":
            continue
        col_info = {"name": c.name, "type": str(c.type), "nullable": c.nullable, "default": c.default}
        if c.foreign_keys:
            fk = list(c.foreign_keys)[0]
            col_info["fk_table"] = fk.column.table.name
            col_info["fk_column"] = fk.column.name
        columns.append(col_info)
    # Get FK options
    fk_options = {}
    for col in columns:
        if "fk_table" in col:
            fk_model = None
            for m in [User, Frase, PuntoMapa, Testimonio, PreguntaPadrino, Ejercicio, Contacto, Taller]:
                if m.__tablename__ == col["fk_table"]:
                    fk_model = m
                    break
            if fk_model:
                fk_options[col["name"]] = db.query(fk_model).all()
    counts = {}
    for key, t_info in ADMIN_TABLES.items():
        counts[key] = db.query(t_info["model"]).count()
    context = get_admin_context(request, user, current_table=table, columns=columns, table_info=info, fk_options=fk_options, is_new=True, counts=counts)
    return templates.TemplateResponse(request=request, name="admin/form.html", context=context)


@app.post("/admin/{table}/new")
async def admin_create(table: str, request: Request, user: User = Depends(require_admin), db: Session = Depends(get_db)):
    if table not in ADMIN_TABLES:
        raise HTTPException(status_code=404, detail="Tabla no encontrada")
    info = ADMIN_TABLES[table]
    form_data = await request.form()
    obj_data = {}
    for key, value in form_data.items():
        if value == "":
            continue
        # Type conversion for known types
        col = info["model"].__table__.columns.get(key)
        if col is not None:
            if "Integer" in str(col.type):
                value = int(value)
            elif "Float" in str(col.type):
                value = float(value)
            elif "Boolean" in str(col.type):
                value = value == "on" or value == "true"
        obj_data[key] = value
    # Hash password if creating user
    if table == "users" and "password" in obj_data:
        obj_data["password_hash"] = hash_password(obj_data.pop("password"))
    info["service"].create(db, obj_data)
    return RedirectResponse(url=f"/admin/{table}", status_code=302)


@app.get("/admin/{table}/{id}/edit", response_class=HTMLResponse)
async def admin_edit(table: str, id: int, request: Request, user: User = Depends(require_admin), db: Session = Depends(get_db)):
    if table not in ADMIN_TABLES:
        raise HTTPException(status_code=404, detail="Tabla no encontrada")
    info = ADMIN_TABLES[table]
    item = info["service"].get(db, id)
    if not item:
        raise HTTPException(status_code=404, detail="Registro no encontrado")
    columns = []
    for c in info["model"].__table__.columns:
        if c.name == "id":
            continue
        col_info = {"name": c.name, "type": str(c.type), "nullable": c.nullable, "default": c.default}
        if c.foreign_keys:
            fk = list(c.foreign_keys)[0]
            col_info["fk_table"] = fk.column.table.name
            col_info["fk_column"] = fk.column.name
        columns.append(col_info)
    fk_options = {}
    for col in columns:
        if "fk_table" in col:
            fk_model = None
            for m in [User, Frase, PuntoMapa, Testimonio, PreguntaPadrino, Ejercicio, Contacto, Taller]:
                if m.__tablename__ == col["fk_table"]:
                    fk_model = m
                    break
            if fk_model:
                fk_options[col["name"]] = db.query(fk_model).all()
    context = get_admin_context(request, user, current_table=table, item=item, columns=columns, table_info=info, fk_options=fk_options, is_new=False)
    return templates.TemplateResponse(request=request, name="admin/form.html", context=context)


@app.post("/admin/{table}/{id}/edit")
async def admin_update(table: str, id: int, request: Request, user: User = Depends(require_admin), db: Session = Depends(get_db)):
    if table not in ADMIN_TABLES:
        raise HTTPException(status_code=404, detail="Tabla no encontrada")
    info = ADMIN_TABLES[table]
    item = info["service"].get(db, id)
    if not item:
        raise HTTPException(status_code=404, detail="Registro no encontrado")
    form_data = await request.form()
    obj_data = {}
    for key, value in form_data.items():
        if value == "":
            continue
        col = info["model"].__table__.columns.get(key)
        if col is not None:
            if "Integer" in str(col.type):
                value = int(value)
            elif "Float" in str(col.type):
                value = float(value)
            elif "Boolean" in str(col.type):
                value = value == "on" or value == "true"
        obj_data[key] = value
    if table == "users" and "password" in obj_data and obj_data["password"]:
        obj_data["password_hash"] = hash_password(obj_data.pop("password"))
    elif table == "users" and "password" in obj_data:
        obj_data.pop("password")
    info["service"].update(db, item, obj_data)
    return RedirectResponse(url=f"/admin/{table}", status_code=302)


@app.post("/admin/{table}/{id}/delete")
async def admin_delete(table: str, id: int, request: Request, user: User = Depends(require_admin), db: Session = Depends(get_db)):
    if table not in ADMIN_TABLES:
        raise HTTPException(status_code=404, detail="Tabla no encontrada")
    info = ADMIN_TABLES[table]
    info["service"].delete(db, id)
    return RedirectResponse(url=f"/admin/{table}", status_code=302)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)