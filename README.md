# Puente — FastAPI + HTML/CSS/JS

Frontend y backend inicial para la plataforma **Puente**, orientada a acompañar a personas en recuperación de alcohol y otras drogas.

La interfaz está basada en el render proporcionado: navegación inferior, tres secciones principales, tarjetas, carruseles, mapa comunitario, testimonios, preguntas al padrino y perfil personal.

## 1. Estructura

```text
puente_app/
├── main.py
├── requirements.txt
├── README.md
├── backend/
│   ├── __init__.py
│   └── data.py
└── frontend/
    ├── templates/
    │   ├── base.html
    │   ├── habilidades.html
    │   ├── comunidad.html
    │   └── personal.html
    └── static/
        ├── css/
        │   └── styles.css
        └── js/
            ├── app.js
            └── map.js
```

## 2. Instalación

Python 3.10+ recomendado.

```bash
python -m venv .venv
```

Windows:

```powershell
.venv\Scripts\activate
```

macOS/Linux:

```bash
source .venv/bin/activate
```

Instala dependencias:

```bash
pip install -r requirements.txt
```

## 3. Ejecutar

```bash
uvicorn main:app --reload
```

Abre:

```text
http://127.0.0.1:8000
```

También:

- `/habilidades`
- `/comunidad`
- `/personal`
- `/docs` — documentación automática de FastAPI

## 4. Qué está conectado al backend

El archivo `main.py` expone:

- `GET /api/resources`
- `GET /api/community/pins`
- `GET /api/testimonials`
- `GET /api/sponsor-qa`
- `GET /api/profile`
- `GET /api/help`
- `POST /api/questions`

Por ahora `backend/data.py` funciona como una fuente de datos temporal.

## 5. Siguiente etapa recomendada

Para convertirlo en una aplicación real:

1. PostgreSQL para usuarios, sobriedad, recursos, testimonios, preguntas y ubicaciones.
2. Autenticación y autorización.
3. Separar perfiles de usuario y padrino.
4. Guardar las preguntas y respuestas en base de datos.
5. Moderación de testimonios y contenido.
6. No mostrar la ubicación exacta de personas vulnerables.
7. Integrar un servicio de mapas con una política de privacidad adecuada.
8. Configurar la línea de ayuda de acuerdo con el país/servicio real.
9. Agregar HTTPS y variables de entorno.
10. Implementar un sistema de notificaciones para respuestas del padrino.

## Nota de seguridad

Este prototipo no sustituye servicios de emergencia ni atención profesional. El número mostrado es un placeholder basado en el render proporcionado y debe reemplazarse por el número oficial antes de producción.
