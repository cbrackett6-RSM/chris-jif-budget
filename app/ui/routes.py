from datetime import date, datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Cookie, Depends, Form, HTTPException, Request, Response, UploadFile, File
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.auth.dependencies import SESSION_COOKIE_NAME, get_current_user
from app.auth.routes import check_rate_limit, hash_password, verify_password
from app.config import settings
from app.database import get_db
from app.models import Account, BudgetTarget, Category, Session as UserSession, Transaction, User
from app.transactions.routes import _amount_to_cents


router = APIRouter(prefix="/ui", tags=["ui"])

TEMPLATES_DIR = Path(__file__).parent.parent / "templates"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


def _current_user_or_none(db: Session, token: str | None) -> User | None:
    if not token:
        return None
    sess = db.query(UserSession).filter(UserSession.session_token == token).first()
    if sess is None:
        return None
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    if sess.expires_at < now:
        return None
    return db.get(User, sess.user_id)


def _require_user(db: Session, token: str | None) -> User:
    user = _current_user_or_none(db, token)
    if user is None:
        raise HTTPException(status_code=303, detail="Redirect to login", headers={"Location": "/ui/login"})
    return user


@router.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request, "error": None})


@router.post("/login")
def login_submit(
    request: Request,
    response: Response,
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    import secrets
    from datetime import timedelta

    try:
        check_rate_limit(username)
    except HTTPException as exc:
        return templates.TemplateResponse(
            "login.html",
            {"request": request, "error": exc.detail},
            status_code=exc.status_code,
        )

    user = db.query(User).filter(User.name == username).first()
    if user is None or not verify_password(password, user.password_hash):
        return templates.TemplateResponse(
            "login.html",
            {"request": request, "error": "Invalid username or password."},
            status_code=401,
        )

    token = secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(
        hours=settings.session_expiry_hours
    )
    sess = UserSession(user_id=user.id, session_token=token, expires_at=expires_at)
    db.add(sess)
    db.commit()

    redirect = RedirectResponse(url="/ui/dashboard", status_code=303)
    redirect.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        secure=(settings.env == "production"),
        samesite="lax",
        max_age=settings.session_expiry_hours * 3600,
    )
    return redirect


@router.post("/logout")
def logout(
    budget_session: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
    db: Session = Depends(get_db),
):
    if budget_session:
        sess = db.query(UserSession).filter(UserSession.session_token == budget_session).first()
        if sess is not None:
            db.delete(sess)
            db.commit()
    resp = RedirectResponse(url="/ui/login", status_code=303)
    resp.delete_cookie(SESSION_COOKIE_NAME)
    return resp


@router.get("/transactions", response_class=HTMLResponse)
def transactions_page(
    request: Request,
    db: Session = Depends(get_db),
    budget_session: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
    combined: bool = False,
    start_date: date | None = None,
    end_date: date | None = None,
    category_id: int | None = None,
    account_id: int | None = None,
):
    user = _current_user_or_none(db, budget_session)
    if user is None:
        return RedirectResponse(url="/ui/login", status_code=303)

    q = db.query(Transaction)
    if not (user.is_admin or combined):
        q = q.filter(Transaction.user_id == user.id)
    if start_date is not None:
        q = q.filter(Transaction.date >= start_date)
    if end_date is not None:
        q = q.filter(Transaction.date <= end_date)
    if category_id is not None:
        q = q.filter(Transaction.category_id == category_id)
    if account_id is not None:
        q = q.filter(Transaction.account_id == account_id)
    txns = (
        q.order_by(Transaction.date.desc(), Transaction.created_at.desc(), Transaction.id.desc())
        .limit(500)
        .all()
    )

    categories = db.query(Category).order_by(Category.sort_order, Category.name).all()
    if user.is_admin or combined:
        accounts = db.query(Account).order_by(Account.user_id, Account.name).all()
    else:
        accounts = db.query(Account).filter(Account.user_id == user.id).order_by(Account.name).all()

    return templates.TemplateResponse(
        "transactions_list.html",
        {
            "request": request,
            "user": user,
            "transactions": txns,
            "categories": categories,
            "accounts": accounts,
            "combined": combined,
            "start_date": start_date.isoformat() if start_date else "",
            "end_date": end_date.isoformat() if end_date else "",
            "category_id": category_id,
            "account_id": account_id,
        },
    )


@router.get("/transactions/new", response_class=HTMLResponse)
def transaction_new_page(
    request: Request,
    db: Session = Depends(get_db),
    budget_session: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
):
    user = _current_user_or_none(db, budget_session)
    if user is None:
        return RedirectResponse(url="/ui/login", status_code=303)
    accounts = db.query(Account).filter(Account.user_id == user.id).order_by(Account.name).all()
    categories = db.query(Category).order_by(Category.sort_order, Category.name).all()
    return templates.TemplateResponse(
        "transaction_create.html",
        {
            "request": request,
            "user": user,
            "accounts": accounts,
            "categories": categories,
            "error": None,
            "today": date.today().isoformat(),
        },
    )


@router.post("/transactions/new")
def transaction_new_submit(
    request: Request,
    db: Session = Depends(get_db),
    budget_session: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
    account_id: int = Form(...),
    category_id: int | None = Form(default=None),
    txn_date: str = Form(..., alias="date"),
    amount: str = Form(...),
    merchant_or_description: str = Form(default=""),
    notes: str = Form(default=""),
    status_field: str = Form(default="cleared", alias="status"),
):
    user = _current_user_or_none(db, budget_session)
    if user is None:
        return RedirectResponse(url="/ui/login", status_code=303)

    def _render_err(msg: str, code: int = 400):
        accounts = db.query(Account).filter(Account.user_id == user.id).order_by(Account.name).all()
        categories = db.query(Category).order_by(Category.sort_order, Category.name).all()
        return templates.TemplateResponse(
            "transaction_create.html",
            {
                "request": request,
                "user": user,
                "accounts": accounts,
                "categories": categories,
                "error": msg,
                "today": date.today().isoformat(),
            },
            status_code=code,
        )

    try:
        cents = _amount_to_cents(amount)
        from datetime import datetime as _dt
        d = _dt.strptime(txn_date, "%Y-%m-%d").date()
    except ValueError as e:
        return _render_err(str(e))

    if status_field not in ("cleared", "pending", "reconciled"):
        return _render_err(f"Invalid status: {status_field!r}")

    account = db.get(Account, account_id)
    if account is None or (account.user_id != user.id and not user.is_admin):
        return _render_err("Selected account does not belong to you.")
    if category_id is not None and db.get(Category, category_id) is None:
        return _render_err("Selected category does not exist.")

    txn = Transaction(
        user_id=user.id,
        account_id=account_id,
        category_id=category_id,
        date=d,
        amount_cents=cents,
        merchant_or_description=merchant_or_description.strip() or None,
        notes=notes.strip() or None,
        status=status_field,
        created_by_user_id=user.id,
    )
    db.add(txn)
    db.commit()
    return RedirectResponse(url="/ui/transactions", status_code=303)


@router.get("/transactions/import", response_class=HTMLResponse)
def transaction_import_page(
    request: Request,
    db: Session = Depends(get_db),
    budget_session: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
):
    user = _current_user_or_none(db, budget_session)
    if user is None:
        return RedirectResponse(url="/ui/login", status_code=303)
    return templates.TemplateResponse(
        "transaction_import.html",
        {"request": request, "user": user, "result": None, "error": None},
    )


@router.post("/transactions/import", response_class=HTMLResponse)
async def transaction_import_submit(
    request: Request,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    budget_session: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
):
    user = _current_user_or_none(db, budget_session)
    if user is None:
        return RedirectResponse(url="/ui/login", status_code=303)

    from app.transactions.routes import import_csv

    try:
        summary = import_csv(file=file, db=db, current_user=user)
    except HTTPException as exc:
        return templates.TemplateResponse(
            "transaction_import.html",
            {"request": request, "user": user, "result": None, "error": exc.detail},
            status_code=exc.status_code,
        )

    return templates.TemplateResponse(
        "transaction_import.html",
        {"request": request, "user": user, "result": summary, "error": None},
    )


@router.get("/dashboard", response_class=HTMLResponse)
def dashboard_page(
    request: Request,
    db: Session = Depends(get_db),
    budget_session: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
    combined: bool = False,
    year: int | None = None,
    month: int | None = None,
):
    user = _current_user_or_none(db, budget_session)
    if user is None:
        return RedirectResponse(url="/ui/login", status_code=303)

    today = date.today()
    y = year or today.year
    m = month or today.month

    txn_q = db.query(
        Transaction.category_id.label("category_id"),
        func.coalesce(func.sum(Transaction.amount_cents), 0).label("total_cents"),
    ).filter(
        func.strftime("%Y", Transaction.date) == f"{y:04d}",
        func.strftime("%m", Transaction.date) == f"{m:02d}",
    )
    if not (user.is_admin or combined):
        txn_q = txn_q.filter(Transaction.user_id == user.id)
    spent_by_cat: dict[int | None, int] = {row.category_id: row.total_cents for row in txn_q.group_by(Transaction.category_id).all()}

    tgt_q = db.query(BudgetTarget).filter(BudgetTarget.year == y, BudgetTarget.month == m)
    if not (user.is_admin or combined):
        tgt_q = tgt_q.filter(BudgetTarget.user_id == user.id)
    target_by_cat: dict[int, int] = {}
    for t in tgt_q.all():
        target_by_cat[t.category_id] = target_by_cat.get(t.category_id, 0) + t.amount_cents

    categories = db.query(Category).order_by(Category.sort_order, Category.name).all()
    rows = []
    for cat in categories:
        spent_cents = spent_by_cat.get(cat.id, 0)
        target_cents = target_by_cat.get(cat.id, 0)
        rows.append({
            "category": cat,
            "spent_cents": spent_cents,
            "spent_dollars": f"{spent_cents / 100:.2f}",
            "target_cents": target_cents,
            "target_dollars": f"{target_cents / 100:.2f}",
            "delta_dollars": f"{(target_cents - abs(spent_cents)) / 100:.2f}" if target_cents else "",
        })

    total_spent_cents = sum(spent_by_cat.values())
    total_target_cents = sum(target_by_cat.values())

    return templates.TemplateResponse(
        "dashboard.html",
        {
            "request": request,
            "user": user,
            "year": y,
            "month": m,
            "rows": rows,
            "combined": combined,
            "total_spent_dollars": f"{total_spent_cents / 100:.2f}",
            "total_target_dollars": f"{total_target_cents / 100:.2f}",
        },
    )
