from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.budget_targets.schemas import BudgetTargetCreate, BudgetTargetRead
from app.database import get_db
from app.models import BudgetTarget, Category, User


router = APIRouter(prefix="/api/budget-targets", tags=["budget-targets"])


@router.get("/", response_model=list[BudgetTargetRead])
@router.get("", response_model=list[BudgetTargetRead])
def list_budget_targets(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    year: int | None = Query(default=None),
    month: int | None = Query(default=None),
    user_id: int | None = Query(default=None),
    combined: bool = Query(default=False),
):
    q = db.query(BudgetTarget)
    if not (current_user.is_admin or combined):
        q = q.filter(BudgetTarget.user_id == current_user.id)
    if user_id is not None:
        q = q.filter(BudgetTarget.user_id == user_id)
    if year is not None:
        q = q.filter(BudgetTarget.year == year)
    if month is not None:
        q = q.filter(BudgetTarget.month == month)
    return q.order_by(BudgetTarget.year.desc(), BudgetTarget.month.desc(), BudgetTarget.category_id.asc()).all()


@router.post("/", response_model=BudgetTargetRead, status_code=status.HTTP_201_CREATED)
@router.post("", response_model=BudgetTargetRead, status_code=status.HTTP_201_CREATED)
def upsert_budget_target(
    payload: BudgetTargetCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    owner_id = payload.user_id if payload.user_id is not None else current_user.id
    if owner_id != current_user.id and not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Cannot set budget target for another user.")

    if db.get(Category, payload.category_id) is None:
        raise HTTPException(status_code=400, detail="Selected category does not exist.")

    existing = (
        db.query(BudgetTarget)
        .filter(
            BudgetTarget.user_id == owner_id,
            BudgetTarget.category_id == payload.category_id,
            BudgetTarget.year == payload.year,
            BudgetTarget.month == payload.month,
        )
        .first()
    )
    if existing is not None:
        existing.amount_cents = payload.amount_cents
        db.commit()
        db.refresh(existing)
        return existing

    target = BudgetTarget(
        user_id=owner_id,
        category_id=payload.category_id,
        year=payload.year,
        month=payload.month,
        amount_cents=payload.amount_cents,
    )
    db.add(target)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Budget target already exists.")
    db.refresh(target)
    return target
