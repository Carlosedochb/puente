from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    rol: Mapped[str] = mapped_column(String(30), default="usuario")
    fecha_inicio_sobriedad: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    activo: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    testimonios: Mapped[list["Testimonio"]] = relationship(back_populates="usuario")
    preguntas_enviadas: Mapped[list["PreguntaPadrino"]] = relationship(
        back_populates="usuario",
        foreign_keys="PreguntaPadrino.usuario_id",
    )
    preguntas_recibidas: Mapped[list["PreguntaPadrino"]] = relationship(
        back_populates="padrino",
        foreign_keys="PreguntaPadrino.padrino_id",
    )
    contactos: Mapped[list["Contacto"]] = relationship(back_populates="usuario")
    motivaciones: Mapped[list["Motivacion"]] = relationship(back_populates="usuario", cascade="all, delete-orphan")
    talleres_iniciados: Mapped[list["UsuarioTaller"]] = relationship(back_populates="usuario", cascade="all, delete-orphan")


class Frase(Base):
    __tablename__ = "frases"

    id: Mapped[int] = mapped_column(primary_key=True)
    texto: Mapped[str] = mapped_column(Text)
    autor: Mapped[str | None] = mapped_column(String(120))
    activa: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PuntoMapa(Base):
    __tablename__ = "puntos_mapa"

    id: Mapped[int] = mapped_column(primary_key=True)
    titulo: Mapped[str] = mapped_column(String(150))
    tipo: Mapped[str] = mapped_column(String(50))
    descripcion: Mapped[str | None] = mapped_column(Text)
    latitud: Mapped[float] = mapped_column(Float)
    longitud: Mapped[float] = mapped_column(Float)
    direccion: Mapped[str | None] = mapped_column(String(255))
    telefono: Mapped[str | None] = mapped_column(String(30))
    activo: Mapped[bool] = mapped_column(Boolean, default=True)


class Testimonio(Base):
    __tablename__ = "testimonios"

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    nombre_publico: Mapped[str] = mapped_column(String(120))
    edad: Mapped[int | None] = mapped_column(Integer)
    texto: Mapped[str] = mapped_column(Text)
    aprobado: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    usuario: Mapped[User | None] = relationship(back_populates="testimonios")


class PreguntaPadrino(Base):
    __tablename__ = "preguntas_padrino"

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    padrino_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    pregunta: Mapped[str] = mapped_column(Text)
    respuesta: Mapped[str | None] = mapped_column(Text)
    estado: Mapped[str] = mapped_column(String(30), default="pendiente")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    respondida_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    usuario: Mapped[User] = relationship(
        back_populates="preguntas_enviadas",
        foreign_keys=[usuario_id],
    )
    padrino: Mapped[User | None] = relationship(
        back_populates="preguntas_recibidas",
        foreign_keys=[padrino_id],
    )


class Ejercicio(Base):
    __tablename__ = "ejercicios"

    id: Mapped[int] = mapped_column(primary_key=True)
    titulo: Mapped[str] = mapped_column(String(150))
    categoria: Mapped[str] = mapped_column(String(80))
    descripcion: Mapped[str | None] = mapped_column(Text)
    instrucciones: Mapped[str] = mapped_column(Text)
    duracion_minutos: Mapped[int | None] = mapped_column(Integer)
    activo: Mapped[bool] = mapped_column(Boolean, default=True)


class Contacto(Base):
    __tablename__ = "contactos"

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    nombre: Mapped[str] = mapped_column(String(120))
    relacion: Mapped[str | None] = mapped_column(String(80))
    telefono: Mapped[str | None] = mapped_column(String(30))
    email: Mapped[str | None] = mapped_column(String(255))
    es_emergencia: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    usuario: Mapped[User] = relationship(back_populates="contactos")


class Taller(Base):
    __tablename__ = "talleres"

    id: Mapped[int] = mapped_column(primary_key=True)
    titulo: Mapped[str] = mapped_column(String(150))
    descripcion: Mapped[str | None] = mapped_column(Text)
    fecha_inicio: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    fecha_fin: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ubicacion: Mapped[str | None] = mapped_column(String(255))
    capacidad: Mapped[int | None] = mapped_column(Integer)
    imagen_url: Mapped[str | None] = mapped_column(String(500))
    activo: Mapped[bool] = mapped_column(Boolean, default=True)

    pasos: Mapped[list["PasoTaller"]] = relationship(back_populates="taller", cascade="all, delete-orphan", order_by="PasoTaller.paso")
    usuarios: Mapped[list["UsuarioTaller"]] = relationship(back_populates="taller", cascade="all, delete-orphan")


class PasoTaller(Base):
    __tablename__ = "pasos_talleres"

    id: Mapped[int] = mapped_column(primary_key=True)
    tallerid: Mapped[int] = mapped_column(ForeignKey("talleres.id"))
    paso: Mapped[int] = mapped_column(Integer)
    descripcion: Mapped[str] = mapped_column(Text)

    taller: Mapped[Taller] = relationship(back_populates="pasos")


class UsuarioTaller(Base):
    __tablename__ = "usuarios_talleres"

    id: Mapped[int] = mapped_column(primary_key=True)
    tallerid: Mapped[int] = mapped_column(ForeignKey("talleres.id"))
    userid: Mapped[int] = mapped_column(ForeignKey("users.id"))
    ultimopaso: Mapped[int] = mapped_column(Integer, default=1)
    terminado: Mapped[bool] = mapped_column(Boolean, default=False)

    taller: Mapped[Taller] = relationship(back_populates="usuarios")
    usuario: Mapped[User] = relationship(back_populates="talleres_iniciados")


class Motivacion(Base):
    __tablename__ = "motivaciones"

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    motivacion: Mapped[str] = mapped_column(String(255))
    principal: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    usuario: Mapped[User] = relationship(back_populates="motivaciones")
