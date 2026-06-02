from datetime import datetime

from pydantic import BaseModel, Field, field_validator


class BudgetTargetCreate(BaseModel):
    user_id: int | None = Field(default=None, description="Target owner. Defaults to current user.")
    category_id: int
    year: int = Field(..., ge=2000, le=2100)
    month: int = Field(..., ge=1, le=12)
    amount_cents: int = Field(..., ge=0)


class BudgetTargetRead(BaseModel):
    id: int
    user_id: int
    category_id: int
    year: int
    month: int
    amount_cents: int
    created_at: datetime
    updated_at: datetime | None

    model_config = {"from_attributes": True}
