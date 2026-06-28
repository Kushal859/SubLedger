from typing import Optional, List
from datetime import datetime
from decimal import Decimal
from sqlalchemy.orm import Session

from app.models.invoice import Invoice


class InvoiceRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, subscription_id: int, customer_id: int, amount_due: Decimal,
               currency: str, period_start: datetime, period_end: datetime,
               due_date: Optional[datetime] = None, status: str = "issued") -> Invoice:
        invoice = Invoice(
            subscription_id=subscription_id,
            customer_id=customer_id,
            amount_due=amount_due,
            amount_paid=Decimal("0.00"),
            currency=currency,
            status=status,
            period_start=period_start,
            period_end=period_end,
            due_date=due_date,
        )
        self.db.add(invoice)
        self.db.commit()
        self.db.refresh(invoice)
        return invoice

    def get_by_id(self, invoice_id: int) -> Optional[Invoice]:
        return self.db.query(Invoice).filter(Invoice.id == invoice_id).first()

    def get_all_by_customer(self, customer_id: int) -> List[Invoice]:
        return self.db.query(Invoice).filter(Invoice.customer_id == customer_id).all()

    def get_all_by_subscription(self, subscription_id: int) -> List[Invoice]:
        return self.db.query(Invoice).filter(Invoice.subscription_id == subscription_id).all()

    def get_all(self, skip: int = 0, limit: int = 100) -> List[Invoice]:
        return self.db.query(Invoice).offset(skip).limit(limit).all()

    def update_payment(self, invoice: Invoice, amount_paid: Decimal, status: str) -> Invoice:
        invoice.amount_paid = amount_paid
        invoice.status = status
        self.db.commit()
        self.db.refresh(invoice)
        return invoice
