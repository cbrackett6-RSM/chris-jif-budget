from datetime import datetime

from pydantic import BaseModel, Field, field_validator


VALID_CATEGORY_TYPES = {"income", "expense", "transfer"}


class CategoryCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    category_type: str = Field(default="expense")
    is_editable: bool = True
    sort_order: int = 0

    @field_validator("category_type")
    @classmethod
    def category_type_must_be_valid(cls, v: str) -> str:
        if v not in VALID_CATEGORY_TYPES:
            raise ValueError(f"category_type must be one of {sorted(VALID_CATEGORY_TYPES)}")
        return v


class CategoryRead(BaseModel):
    id: int
    name: str
    category_type: str
    is_editable: bool
    sort_order: int
    created_at: datetime

    model_config = {"from_attributes": True}
