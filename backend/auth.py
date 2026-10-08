import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional
from passlib.context import CryptContext
from itsdangerous import URLSafeTimedSerializer, SignatureExpired, BadSignature
from fastapi import Request, Response, HTTPException, Depends
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from .config import get_db, settings
from .models import User
from .services import user_service

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

SECRET_KEY = getattr(settings, "SECRET_KEY", None) or "dev-secret-change-in-production"
TOKEN_EXPIRE_HOURS = 24 * 30

serializer = URLSafeTimedSerializer(SECRET_KEY)


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def create_session_token(user_id: int, rol: str) -> str:
    exp_timestamp = int((datetime.now(timezone.utc) + timedelta(hours=TOKEN_EXPIRE_HOURS)).timestamp())
    data = {"user_id": user_id, "rol": rol, "exp": exp_timestamp}
    return serializer.dumps(data)


def decode_session_token(token: str) -> Optional[dict]:
    try:
        data = serializer.loads(token, max_age=TOKEN_EXPIRE_HOURS * 3600)
        # Check expiration manually since we're using timestamp
        import time
        if data.get("exp", 0) < time.time():
            return None
        return data
    except (SignatureExpired, BadSignature):
        return None


def get_current_user(request: Request, db: Session = Depends(get_db)) -> Optional[User]:
    session_token = request.cookies.get("session")
    if not session_token:
        return None
    data = decode_session_token(session_token)
    if not data:
        return None
    user = user_service.get(db, data["user_id"])
    if not user or not user.activo:
        return None
    return user


def require_user(request: Request, db: Session = Depends(get_db)) -> User:
    user = get_current_user(request, db)
    if not user:
        raise HTTPException(status_code=401, detail="No autenticado")
    return user


def require_user_redirect(request: Request, db: Session = Depends(get_db)) -> User:
    """Redirect to login page instead of raising 401 - for SSR pages."""
    user = get_current_user(request, db)
    if not user:
        raise HTTPException(status_code=302, detail="Redirect to login", headers={"Location": "/login"})
    return user


def require_admin(request: Request, db: Session = Depends(get_db)) -> User:
    user = require_user(request, db)
    if user.rol != "admin":
        raise HTTPException(status_code=403, detail="Solo administradores")
    return user


def set_session_cookie(response: Response, token: str):
    response.set_cookie(
        key="session",
        value=token,
        httponly=True,
        secure=False,
        samesite="lax",
        max_age=TOKEN_EXPIRE_HOURS * 3600,
        path="/",
    )


def clear_session_cookie(response: Response):
    response.delete_cookie(key="session", path="/")