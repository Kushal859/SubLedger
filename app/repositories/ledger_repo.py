from typing import Optional, List
from decimal import Decimal
from sqlalchemy.orm import Session

from app.models.ledger_entry import LedgerEntry


class LedgerRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, customer_id: int, event_type: str,
               invoice_id: Optional[int] = None,
               amount: Optional[Decimal] = None,
               currency: Optional[str] = None,
               reference_id: Optional[str] = None,
               description: Optional[str] = None) -> LedgerEntry:
        entry = LedgerEntry(
            customer_id=customer_id,
            invoice_id=invoice_id,
            event_type=event_type,
            amount=amount,
            currency=currency,
            reference_id=reference_id,
            description=description,
        )
        self.db.add(entry)
        self.db.commit()
        self.db.refresh(entry)
        return entry

    def get_by_customer(self, customer_id: int, skip: int = 0, limit: int = 100) -> List[LedgerEntry]:
        return (
            self.db.query(LedgerEntry)
            .filter(LedgerEntry.customer_id == customer_id)
            .order_by(LedgerEntry.created_at.asc())
            .offset(skip)
            .limit(limit)
            .all()
        )

    def get_by_reference_id(self, reference_id: str) -> List[LedgerEntry]:
        return self.db.query(LedgerEntry).filter(LedgerEntry.reference_id == reference_id).all()

    def get_all(self, skip: int = 0, limit: int = 100) -> List[LedgerEntry]:
        return (
            self.db.query(LedgerEntry)
            .order_by(LedgerEntry.created_at.asc())
            .offset(skip)
            .limit(limit)
            .all()
        )
