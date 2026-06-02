import csv
import io
from datetime import date as date_cls
from decimal import Decimal, InvalidOperation

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.database import get_db
from app.models import Account, Category, Transaction, User
from app.transactions.schemas import (
    TransactionCreate,
    TransactionImportSummary,
    TransactionRead,
    TransactionUpdate,
)


router = APIRouter(prefix="/api/transactions", tags=["transactions"])


def _amount_to_cents(raw: str) -> int:
    s = raw.strip().replace(",", "").replace("$", "")
    if not s:
        raise ValueError("amount is required")
    try:
        d = Decimal(s)
    except InvalidOperation as e:
        raise ValueError(f"invalid amount: {raw!r}") from e
    cents = int((d * 100).to_integral_value(rounding="ROUND_HALF_UP"))
    if cents == 0:
        raise ValueError("amount must be nonzero")
    return cents


def _parse_date(raw: str) -> date_cls:
    s = raw.strip()
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%m/%d/%y"):
        try:
            from datetime import datetime as _dt
            return _dt.strptime(s, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"invalid date: {raw!r}")


def _resolve_category(db: Session, name: str | None) -> int | None:
    if not name or not name.strip():
        name = "Uncategorized"
    cat = db.query(Category).filter(Category.name == name.strip()).first()
    if cat is None:
        cat = db.query(Category).filter(Category.name == "Uncategorized").first()
    return cat.id if cat else None


def _resolve_owner(db: Session, name: str | None, fallback: User) -> int:
    if not name or not name.strip():
        return fallback.id
    owner = db.query(User).filter(User.name == name.strip()).first()
    if owner is None:
        raise ValueError(f"unknown owner: {name!r}")
    return owner.id


def _filter_to_visible(query, user: User, combined: bool):
    if user.is_admin or combined:
        return query
    return query.filter(Transaction.user_id == user.id)


@router.get("/", response_model=list[TransactionRead])
@router.get("", response_model=list[TransactionRead])
def list_transactions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    start_date: date_cls | None = Query(default=None),
    end_date: date_cls | None = Query(default=None),
    category_id: int | None = Query(default=None),
    account_id: int | None = Query(default=None),
    user_id: int | None = Query(default=None, description="Filter to a specific owner. Requires admin or combined view."),
    combined: bool = Query(default=False, description="Show household-combined view."),
    limit: int = Query(default=500, ge=1, le=5000),
):
    q = db.query(Transaction)
    q = _filter_to_visible(q, current_user, combined)

    if user_id is not None:
        if not (current_user.is_admin or combined):
            if user_id != current_user.id:
                raise HTTPException(status_code=403, detail="Cannot filter by another user without combined view.")
        q = q.filter(Transaction.user_id == user_id)

    if start_date is not None:
        q = q.filter(Transaction.date >= start_date)
    if end_date is not None:
        q = q.filter(Transaction.date <= end_date)
    if category_id is not None:
        q = q.filter(Transaction.category_id == category_id)
    if account_id is not None:
        q = q.filter(Transaction.account_id == account_id)

    return (
        q.order_by(
            Transaction.date.desc(),
            Transaction.created_at.desc(),
            Transaction.id.desc(),
        )
        .limit(limit)
        .all()
    )


@router.post("/", response_model=TransactionRead, status_code=status.HTTP_201_CREATED)
@router.post("", response_model=TransactionRead, status_code=status.HTTP_201_CREATED)
def create_transaction(
    payload: TransactionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    owner_id = payload.user_id if payload.user_id is not None else current_user.id

    if owner_id != current_user.id and not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Cannot create transaction for another user.")

    owner = db.get(User, owner_id)
    if owner is None:
        raise HTTPException(status_code=400, detail="Selected transaction owner does not exist.")

    account = db.get(Account, payload.account_id)
    if account is None:
        raise HTTPException(status_code=400, detail="Selected account does not exist.")
    if account.user_id != owner_id and not current_user.is_admin:
        raise HTTPException(status_code=400, detail="Selected account does not belong to selected owner.")

    if payload.category_id is not None:
        if db.get(Category, payload.category_id) is None:
            raise HTTPException(status_code=400, detail="Selected category does not exist.")

    txn = Transaction(
        user_id=owner_id,
        account_id=payload.account_id,
        category_id=payload.category_id,
        date=payload.date,
        amount_cents=payload.amount_cents,
        merchant_or_description=payload.merchant_or_description,
        notes=payload.notes,
        status=payload.status,
        created_by_user_id=current_user.id,
    )
    db.add(txn)
    db.commit()
    db.refresh(txn)
    return txn


@router.post("/import", response_model=TransactionImportSummary)
def import_csv(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    raw = file.file.read()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("latin-1")
    reader = csv.DictReader(io.StringIO(text))

    if reader.fieldnames is None:
        raise HTTPException(status_code=400, detail="CSV has no header row.")
    headers = {h.strip().lower(): h for h in reader.fieldnames}

    if "date" not in headers or "amount" not in headers:
        raise HTTPException(status_code=400, detail="CSV must include 'date' and 'amount' columns.")

    imported = 0
    skipped = 0
    errors: list[str] = []

    for line_no, row in enumerate(reader, start=2):
        try:
            d = _parse_date(row[headers["date"]])
            amt = _amount_to_cents(row[headers["amount"]])

            merchant = (row.get(headers.get("merchant_or_description", ""), "") or "").strip() or None
            notes = (row.get(headers.get("notes", ""), "") or "").strip() or None
            status_raw = (row.get(headers.get("status", ""), "") or "").strip() or "cleared"
            if status_raw not in ("cleared", "pending", "reconciled"):
                raise ValueError(f"invalid status: {status_raw!r}")

            cat_id = _resolve_category(db, row.get(headers.get("category", ""), ""))
            owner_id = _resolve_owner(db, row.get(headers.get("owner", ""), ""), current_user)

            if owner_id != current_user.id and not current_user.is_admin:
                raise ValueError("cannot import transactions for another user")

            account_name = (row.get(headers.get("account", ""), "") or "").strip()
            if not account_name:
                raise ValueError("account is required")
            account = (
                db.query(Account)
                .filter(Account.user_id == owner_id, Account.name == account_name)
                .first()
            )
            if account is None:
                raise ValueError(f"account not found for owner: {account_name!r}")

            txn = Transaction(
                user_id=owner_id,
                account_id=account.id,
                category_id=cat_id,
                date=d,
                amount_cents=amt,
                merchant_or_description=merchant,
                notes=notes,
                status=status_raw,
                created_by_user_id=current_user.id,
            )
            db.add(txn)
            db.flush()
            imported += 1
        except Exception as e:
            db.rollback()
            skipped += 1
            errors.append(f"line {line_no}: {e}")

    db.commit()
    return TransactionImportSummary(imported=imported, skipped=skipped, errors=errors)


@router.get("/export")
def export_csv(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    combined: bool = Query(default=False),
    start_date: date_cls | None = Query(default=None),
    end_date: date_cls | None = Query(default=None),
):
    q = db.query(Transaction)
    q = _filter_to_visible(q, current_user, combined)
    if start_date is not None:
        q = q.filter(Transaction.date >= start_date)
    if end_date is not None:
        q = q.filter(Transaction.date <= end_date)
    q = q.order_by(Transaction.date.desc(), Transaction.id.desc())

    def _gen():
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow([
            "date", "amount", "merchant_or_description",
            "category", "account", "owner", "notes", "status",
        ])
        yield buf.getvalue()
        buf.seek(0)
        buf.truncate(0)

        for t in q.yield_per(200):
            amt_str = f"{t.amount_cents / 100:.2f}"
            category_name = t.category.name if t.category else ""
            account_name = t.account.name if t.account else ""
            owner_name = t.user.name if t.user else ""
            w.writerow([
                t.date.isoformat(),
                amt_str,
                t.merchant_or_description or "",
                category_name,
                account_name,
                owner_name,
                t.notes or "",
                t.status,
            ])
            yield buf.getvalue()
            buf.seek(0)
            buf.truncate(0)

    return StreamingResponse(
        _gen(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="transactions.csv"'},
    )


@router.get("/{transaction_id}", response_model=TransactionRead)
def get_transaction(
    transaction_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    txn = db.get(Transaction, transaction_id)
    if txn is None:
        raise HTTPException(status_code=404, detail="Transaction not found.")
    if txn.user_id != current_user.id and not current_user.is_admin:
        raise HTTPException(status_code=404, detail="Transaction not found.")
    return txn


@router.patch("/{transaction_id}", response_model=TransactionRead)
def update_transaction(
    transaction_id: int,
    payload: TransactionUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    txn = db.get(Transaction, transaction_id)
    if txn is None:
        raise HTTPException(status_code=404, detail="Transaction not found.")
    if txn.user_id != current_user.id and not current_user.is_admin:
        raise HTTPException(status_code=404, detail="Transaction not found.")

    data = payload.model_dump(exclude_unset=True)

    if "account_id" in data:
        account = db.get(Account, data["account_id"])
        if account is None:
            raise HTTPException(status_code=400, detail="Selected account does not exist.")
        if account.user_id != txn.user_id and not current_user.is_admin:
            raise HTTPException(status_code=400, detail="Account does not belong to transaction owner.")
    if "category_id" in data and data["category_id"] is not None:
        if db.get(Category, data["category_id"]) is None:
            raise HTTPException(status_code=400, detail="Selected category does not exist.")

    for key, value in data.items():
        setattr(txn, key, value)

    db.commit()
    db.refresh(txn)
    return txn


@router.delete("/{transaction_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_transaction(
    transaction_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    txn = db.get(Transaction, transaction_id)
    if txn is None:
        raise HTTPException(status_code=404, detail="Transaction not found.")
    if txn.user_id != current_user.id and not current_user.is_admin:
        raise HTTPException(status_code=404, detail="Transaction not found.")
    db.delete(txn)
    db.commit()
    return None
