import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Cookie, Depends, Form, HTTPException, Response, status
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from app.auth.dependencies import SESSION_COOKIE_NAME, get_current_user
from app.config import settings
from app.database import get_db
from app.models import Session as UserSession
from app.models import User


router = APIRouter(prefix="/api/auth", tags=["auth"])

pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")

_login_attempts: dict[str, list[datetime]] = {}


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return pwd_context.verify(password, password_hash)


def check_rate_limit(username: str) -> None:
    now = datetime.now(timezone.utc)
    window_start = now - timedelta(minutes=1)

    attempts = [
        attempt
        for attempt in _login_attempts.get(username, [])
        if attempt > window_start
    ]

    if len(attempts) >= 5:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many login attempts. Try again later.",
        )

    attempts.append(now)
    _login_attempts[username] = attempts


@router.post("/login")
def login(
    response: Response,
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    check_rate_limit(username)

    user = db.query(User).filter(User.name == username).first()

    if user is None or not verify_password(password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )

    token = secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(
        hours=settings.session_expiry_hours
    )

    session = UserSession(
        user_id=user.id,
        session_token=token,
        expires_at=expires_at,
    )

    db.add(session)
    db.commit()

    secure_cookie = settings.env == "production"

    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        secure=secure_cookie,
        samesite="lax",
        max_age=settings.session_expiry_hours * 3600,
    )

    return {"ok": True, "user": {"id": user.id, "name": user.name}}


@router.post("/logout")
def logout(
    response: Response,
    budget_session: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
    db: Session = Depends(get_db),
):
    if budget_session:
        session = (
            db.query(UserSession)
            .filter(UserSession.session_token == budget_session)
            .first()
        )

        if session is not None:
            db.delete(session)
            db.commit()

    response.delete_cookie(SESSION_COOKIE_NAME)
    return {"ok": True}


@router.get("/me")
def me(current_user: User = Depends(get_current_user)):
    return {
        "id": current_user.id,
        "name": current_user.name,
        "is_admin": current_user.is_admin,
    }
