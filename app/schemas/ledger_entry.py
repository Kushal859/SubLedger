from pydantic import BaseModel
from typing import Optional
from decimal import Decimal
from datetime import datetime


class LedgerEntryResponse(BaseModel):
    id: int
    customer_id: int
    invoice_id: Optional[int]
    event_type: str
    amount: Optional[Decimal]
    currency: Optional[str]
    reference_id: Optional[str]
    description: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True
