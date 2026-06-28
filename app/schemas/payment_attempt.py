from pydantic import BaseModel, field_validator
from typing import Optional
from decimal import Decimal
from datetime import datetime


class PaymentAttemptCreate(BaseModel):
    invoice_id: int
    amount: Decimal
    currency: str = "INR"
    status: str
    provider_reference: Optional[str] = None
    failure_reason: Optional[str] = None

    @field_validator("status")
    @classmethod
    def status_must_be_valid(cls, v):
        if v not in ("success", "failed"):
            raise ValueError("Payment status must be 'success' or 'failed'")
        return v

    @field_validator("amount")
    @classmethod
    def amount_must_be_positive(cls, v):
        if v <= 0:
            raise ValueError("Payment amount must be greater than 0")
        return v


class PaymentAttemptResponse(BaseModel):
    id: int
    invoice_id: int
    amount: Decimal
    currency: str
    status: str
    provider_reference: Optional[str]
    failure_reason: Optional[str]
    attempted_at: datetime

    class Config:
        from_attributes = True


class PaymentResponse(BaseModel):
    payment_attempt: PaymentAttemptResponse
    invoice_status: str
    invoice_amount_paid: Decimal
    invoice_amount_due: Decimal
