from datetime import date as date_type, datetime

from pydantic import BaseModel, Field, field_validator


VALID_STATUSES = {"cleared", "pending", "reconciled"}


class TransactionCreate(BaseModel):
    user_id: int | None = Field(default=None, description="Owner. Defaults to current user if omitted.")
    account_id: int = Field(..., description="Existing account ID")
    category_id: int | None = Field(default=None, description="Optional category ID")
    date: date_type
    amount_cents: int = Field(..., description="Integer cents. Negative expense, positive income.")
    merchant_or_description: str | None = None
    notes: str | None = None
    status: str = Field(default="cleared")

    @field_validator("amount_cents")
    @classmethod
    def amount_cents_must_be_nonzero(cls, value: int) -> int:
        if value == 0:
            raise ValueError("amount_cents must be nonzero")
        return value

    @field_validator("status")
    @classmethod
    def status_must_be_valid(cls, value: str) -> str:
        if value not in VALID_STATUSES:
            raise ValueError(f"status must be one of {sorted(VALID_STATUSES)}")
        return value


class TransactionUpdate(BaseModel):
    account_id: int | None = None
    category_id: int | None = None
    date: date_type | None = None
    amount_cents: int | None = None
    merchant_or_description: str | None = None
    notes: str | None = None
    status: str | None = None

    @field_validator("amount_cents")
    @classmethod
    def amount_cents_must_be_nonzero(cls, value: int | None) -> int | None:
        if value is not None and value == 0:
            raise ValueError("amount_cents must be nonzero")
        return value

    @field_validator("status")
    @classmethod
    def status_must_be_valid(cls, value: str | None) -> str | None:
        if value is not None and value not in VALID_STATUSES:
            raise ValueError(f"status must be one of {sorted(VALID_STATUSES)}")
        return value


class TransactionRead(BaseModel):
    id: int
    user_id: int
    account_id: int
    category_id: int | None
    date: date_type
    amount_cents: int
    merchant_or_description: str | None
    notes: str | None
    status: str
    external_transaction_id: str | None
    created_by_user_id: int | None
    created_at: datetime
    updated_at: datetime | None

    model_config = {"from_attributes": True}


class TransactionImportSummary(BaseModel):
    imported: int
    skipped: int
    errors: list[str]
