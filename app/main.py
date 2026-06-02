from pathlib import Path

from fastapi import Cookie, Depends, FastAPI, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.auth.dependencies import SESSION_COOKIE_NAME
from app.auth.routes import router as auth_router
from app.budget_targets.routes import router as budget_targets_router
from app.categories.routes import router as categories_router
from app.database import Base, engine, get_db
from app.models import Session as UserSession
from app.transactions.routes import router as transactions_router
from app.ui.routes import router as ui_router


app = FastAPI(title="Household Budget App")

TEMPLATES_DIR = Path(__file__).parent / "templates"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


@app.on_event("startup")
def on_startup():
    Base.metadata.create_all(bind=engine)


app.include_router(auth_router)
app.include_router(transactions_router)
app.include_router(categories_router)
app.include_router(budget_targets_router)
app.include_router(ui_router)


def _is_logged_in(db: Session, token: str | None) -> bool:
    if not token:
        return False
    from datetime import datetime, timezone
    sess = db.query(UserSession).filter(UserSession.session_token == token).first()
    if sess is None:
        return False
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    return sess.expires_at >= now


@app.get("/")
def root(
    budget_session: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
    db: Session = Depends(get_db),
):
    if _is_logged_in(db, budget_session):
        return RedirectResponse(url="/ui/dashboard")
    return RedirectResponse(url="/ui/login")
