from typing import Optional, List
from decimal import Decimal
from sqlalchemy.orm import Session

from app.models.payment_attempt import PaymentAttempt


class PaymentAttemptRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, invoice_id: int, amount: Decimal, currency: str, status: str,
               provider_reference: Optional[str] = None,
               failure_reason: Optional[str] = None) -> PaymentAttempt:
        attempt = PaymentAttempt(
            invoice_id=invoice_id,
            amount=amount,
            currency=currency,
            status=status,
            provider_reference=provider_reference,
            failure_reason=failure_reason,
        )
        self.db.add(attempt)
        self.db.commit()
        self.db.refresh(attempt)
        return attempt

    def get_by_id(self, attempt_id: int) -> Optional[PaymentAttempt]:
        return self.db.query(PaymentAttempt).filter(PaymentAttempt.id == attempt_id).first()

    def get_all_by_invoice(self, invoice_id: int) -> List[PaymentAttempt]:
        return self.db.query(PaymentAttempt).filter(PaymentAttempt.invoice_id == invoice_id).all()
