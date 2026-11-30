from datetime import datetime, timezone
from typing import Optional, List, Any
from sqlalchemy.orm import Session
from sqlalchemy import func, or_

from .models import (
    User, Frase, PuntoMapa, Testimonio, PreguntaPadrino,
    Ejercicio, Contacto, Taller, PasoTaller, UsuarioTaller, Motivacion
)


class CRUDBase:
    def __init__(self, model):
        self.model = model

    def get(self, db: Session, id: int) -> Optional[Any]:
        return db.query(self.model).filter(self.model.id == id).first()

    def get_all(self, db: Session, skip: int = 0, limit: int = 100) -> List[Any]:
        return db.query(self.model).offset(skip).limit(limit).all()

    def create(self, db: Session, obj_in: dict) -> Any:
        db_obj = self.model(**obj_in)
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def update(self, db: Session, db_obj: Any, obj_in: dict) -> Any:
        for field, value in obj_in.items():
            if hasattr(db_obj, field) and value is not None:
                setattr(db_obj, field, value)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def delete(self, db: Session, id: int) -> bool:
        obj = db.query(self.model).filter(self.model.id == id).first()
        if obj:
            db.delete(obj)
            db.commit()
            return True
        return False


class UserService(CRUDBase):
    def __init__(self):
        super().__init__(User)

    def get_by_email(self, db: Session, email: str) -> Optional[User]:
        return db.query(User).filter(User.email == email).first()

    def get_by_rol(self, db: Session, rol: str) -> List[User]:
        return db.query(User).filter(User.rol == rol).all()

    def get_active(self, db: Session) -> List[User]:
        return db.query(User).filter(User.activo == True).all()


class FraseService(CRUDBase):
    def __init__(self):
        super().__init__(Frase)

    def get_active(self, db: Session) -> List[Frase]:
        return db.query(Frase).filter(Frase.activa == True).all()

    def get_random_active(self, db: Session) -> Optional[Frase]:
        return db.query(Frase).filter(Frase.activa == True).order_by(func.newid()).first()


class PuntoMapaService(CRUDBase):
    def __init__(self):
        super().__init__(PuntoMapa)

    def get_active(self, db: Session) -> List[PuntoMapa]:
        return db.query(PuntoMapa).filter(PuntoMapa.activo == True).all()

    def get_by_tipo(self, db: Session, tipo: str) -> List[PuntoMapa]:
        return db.query(PuntoMapa).filter(PuntoMapa.tipo == tipo, PuntoMapa.activo == True).all()


class TestimonioService(CRUDBase):
    def __init__(self):
        super().__init__(Testimonio)

    def get_approved(self, db: Session) -> List[Testimonio]:
        return db.query(Testimonio).filter(Testimonio.aprobado == True).order_by(Testimonio.created_at.desc()).all()

    def get_pending(self, db: Session) -> List[Testimonio]:
        return db.query(Testimonio).filter(Testimonio.aprobado == False).order_by(Testimonio.created_at.desc()).all()

    def get_by_usuario(self, db: Session, usuario_id: int) -> List[Testimonio]:
        return db.query(Testimonio).filter(Testimonio.usuario_id == usuario_id).order_by(Testimonio.created_at.desc()).all()

    def approve(self, db: Session, id: int) -> Optional[Testimonio]:
        testimonio = self.get(db, id)
        if testimonio:
            testimonio.aprobado = True
            db.commit()
            db.refresh(testimonio)
        return testimonio


class PreguntaPadrinoService(CRUDBase):
    def __init__(self):
        super().__init__(PreguntaPadrino)

    def get_pending(self, db: Session) -> List[PreguntaPadrino]:
        return db.query(PreguntaPadrino).filter(PreguntaPadrino.estado == "pendiente").order_by(PreguntaPadrino.created_at.desc()).all()

    def get_answered(self, db: Session) -> List[PreguntaPadrino]:
        return db.query(PreguntaPadrino).filter(PreguntaPadrino.estado == "respondida").order_by(PreguntaPadrino.respondida_at.desc()).all()

    def get_by_usuario(self, db: Session, usuario_id: int) -> List[PreguntaPadrino]:
        return db.query(PreguntaPadrino).filter(PreguntaPadrino.usuario_id == usuario_id).order_by(PreguntaPadrino.created_at.desc()).all()

    def get_by_padrino(self, db: Session, padrino_id: int) -> List[PreguntaPadrino]:
        return db.query(PreguntaPadrino).filter(PreguntaPadrino.padrino_id == padrino_id).order_by(PreguntaPadrino.created_at.desc()).all()

    def answer(self, db: Session, id: int, respuesta: str, padrino_id: int) -> Optional[PreguntaPadrino]:
        pregunta = self.get(db, id)
        if pregunta:
            pregunta.respuesta = respuesta
            pregunta.estado = "respondida"
            pregunta.padrino_id = padrino_id
            pregunta.respondida_at = datetime.now(timezone.utc)
            db.commit()
            db.refresh(pregunta)
        return pregunta


class EjercicioService(CRUDBase):
    def __init__(self):
        super().__init__(Ejercicio)

    def get_active(self, db: Session) -> List[Ejercicio]:
        return db.query(Ejercicio).filter(Ejercicio.activo == True).all()

    def get_by_categoria(self, db: Session, categoria: str) -> List[Ejercicio]:
        return db.query(Ejercicio).filter(Ejercicio.categoria == categoria, Ejercicio.activo == True).all()


class ContactoService(CRUDBase):
    def __init__(self):
        super().__init__(Contacto)

    def get_by_usuario(self, db: Session, usuario_id: int) -> List[Contacto]:
        return db.query(Contacto).filter(Contacto.usuario_id == usuario_id).order_by(Contacto.created_at.desc()).all()

    def get_emergency(self, db: Session, usuario_id: int) -> List[Contacto]:
        return db.query(Contacto).filter(Contacto.usuario_id == usuario_id, Contacto.es_emergencia == True).all()


class TallerService(CRUDBase):
    def __init__(self):
        super().__init__(Taller)

    def get_active(self, db: Session) -> List[Taller]:
        now = datetime.now(timezone.utc)
        return db.query(Taller).filter(
            Taller.activo == True,
            or_(Taller.fecha_fin == None, Taller.fecha_fin >= now)
        ).order_by(Taller.fecha_inicio).all()

    def get_upcoming(self, db: Session, limit: int = 5) -> List[Taller]:
        now = datetime.now(timezone.utc)
        return db.query(Taller).filter(
            Taller.activo == True,
            Taller.fecha_inicio >= now
        ).order_by(Taller.fecha_inicio).limit(limit).all()


user_service = UserService()
frase_service = FraseService()
punto_mapa_service = PuntoMapaService()
testimonio_service = TestimonioService()
pregunta_padrino_service = PreguntaPadrinoService()
ejercicio_service = EjercicioService()
contacto_service = ContactoService()
taller_service = TallerService()


class MotivacionService(CRUDBase):
    def __init__(self):
        super().__init__(Motivacion)

    def get_by_usuario(self, db: Session, usuario_id: int) -> List[Motivacion]:
        return db.query(Motivacion).filter(Motivacion.usuario_id == usuario_id).order_by(Motivacion.created_at.desc()).all()

    def get_principal(self, db: Session, usuario_id: int) -> Optional[Motivacion]:
        return db.query(Motivacion).filter(Motivacion.usuario_id == usuario_id, Motivacion.principal == True).first()

    def set_principal(self, db: Session, usuario_id: int, motivacion_id: int) -> Optional[Motivacion]:
        db.query(Motivacion).filter(Motivacion.usuario_id == usuario_id).update({"principal": False})
        m = self.get(db, motivacion_id)
        if m and m.usuario_id == usuario_id:
            m.principal = True
            db.commit()
            db.refresh(m)
            return m
        db.commit()
        return None


class PasoTallerService(CRUDBase):
    def __init__(self):
        super().__init__(PasoTaller)

    def get_by_taller(self, db: Session, taller_id: int) -> List[PasoTaller]:
        return db.query(PasoTaller).filter(PasoTaller.tallerid == taller_id).order_by(PasoTaller.paso).all()

    def get_paso(self, db: Session, taller_id: int, paso_num: int) -> Optional[PasoTaller]:
        return db.query(PasoTaller).filter(PasoTaller.tallerid == taller_id, PasoTaller.paso == paso_num).first()


class UsuarioTallerService(CRUDBase):
    def __init__(self):
        super().__init__(UsuarioTaller)

    def get_progreso(self, db: Session, user_id: int, taller_id: int) -> Optional[UsuarioTaller]:
        return db.query(UsuarioTaller).filter(
            UsuarioTaller.userid == user_id,
            UsuarioTaller.tallerid == taller_id
        ).first()

    def get_or_create(self, db: Session, user_id: int, taller_id: int) -> UsuarioTaller:
        progreso = self.get_progreso(db, user_id, taller_id)
        if not progreso:
            progreso = UsuarioTaller(
                userid=user_id,
                tallerid=taller_id,
                ultimopaso=1,
                terminado=False
            )
            db.add(progreso)
            db.commit()
            db.refresh(progreso)
        return progreso

    def get_iniciados_by_usuario(self, db: Session, user_id: int) -> List[UsuarioTaller]:
        return db.query(UsuarioTaller).filter(UsuarioTaller.userid == user_id).all()

    def retroceder_paso(self, db: Session, user_id: int, taller_id: int) -> Optional[UsuarioTaller]:
        progreso = self.get_progreso(db, user_id, taller_id)
        if not progreso or progreso.ultimopaso <= 1:
            return None
        progreso.ultimopaso -= 1
        progreso.terminado = False
        db.commit()
        db.refresh(progreso)
        return progreso


motivacion_service = MotivacionService()
paso_taller_service = PasoTallerService()
usuario_taller_service = UsuarioTallerService()