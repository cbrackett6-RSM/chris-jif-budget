from datetime import date, datetime

from pydantic import BaseModel, Field, field_validator


class TransactionCreate(BaseModel):
    user_id: int = Field(..., description="Transaction owner/person")
    account_id: int = Field(..., description="Seeded account ID")
    category_id: int | None = Field(default=None, description="Seeded category ID")
    date: date
    amount_cents: int = Field(..., description="Integer cents. Negative expense, positive income.")
    merchant_or_description: str | None = None
    notes: str | None = None

    @field_validator("amount_cents")
    @classmethod
    def amount_cents_must_be_nonzero(cls, value: int) -> int:
        if value == 0:
            raise ValueError("amount_cents must be nonzero")
        return value


class TransactionRead(BaseModel):
    id: int
    user_id: int
    account_id: int
    category_id: int | None
    date: date
    amount_cents: int
    merchant_or_description: str | None
    notes: str | None
    created_by_user_id: int | None
    created_at: datetime
    updated_at: datetime | None

    model_config = {"from_attributes": True}
