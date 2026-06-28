from pydantic import BaseModel, field_validator
from typing import Optional
from decimal import Decimal
from datetime import datetime


class PlanCreate(BaseModel):
    name: str
    description: Optional[str] = None
    price: Decimal
    currency: str = "INR"
    billing_interval: str = "monthly"

    @field_validator("price")
    @classmethod
    def price_must_be_positive(cls, v):
        if v <= 0:
            raise ValueError("Plan price must be greater than 0")
        return v

    @field_validator("billing_interval")
    @classmethod
    def interval_must_be_valid(cls, v):
        if v not in ("monthly", "yearly", "weekly"):
            raise ValueError("billing_interval must be monthly, yearly, or weekly")
        return v


class PlanUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    price: Optional[Decimal] = None
    is_active: Optional[bool] = None

    @field_validator("price")
    @classmethod
    def price_must_be_positive(cls, v):
        if v is not None and v <= 0:
            raise ValueError("Plan price must be greater than 0")
        return v


class PlanResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    price: Decimal
    currency: str
    billing_interval: str
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True
