from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.categories.schemas import CategoryCreate, CategoryRead
from app.database import get_db
from app.models import Category, User


router = APIRouter(prefix="/api/categories", tags=["categories"])


@router.get("/", response_model=list[CategoryRead])
@router.get("", response_model=list[CategoryRead])
def list_categories(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return (
        db.query(Category)
        .order_by(Category.sort_order.asc(), Category.name.asc())
        .all()
    )


@router.post("/", response_model=CategoryRead, status_code=status.HTTP_201_CREATED)
@router.post("", response_model=CategoryRead, status_code=status.HTTP_201_CREATED)
def create_category(
    payload: CategoryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Only admin can create categories.")

    cat = Category(
        name=payload.name.strip(),
        category_type=payload.category_type,
        is_editable=payload.is_editable,
        sort_order=payload.sort_order,
    )
    db.add(cat)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Category name already exists.")
    db.refresh(cat)
    return cat
