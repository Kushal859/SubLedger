from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.repositories.invoice_repo import InvoiceRepository
from app.repositories.payment_attempt_repo import PaymentAttemptRepository
from app.repositories.ledger_repo import LedgerRepository
from app.services.payment_service import PaymentService
from app.services.ledger_service import LedgerService
from app.schemas.payment_attempt import PaymentAttemptCreate, PaymentResponse, PaymentAttemptResponse

router = APIRouter(prefix="/payments", tags=["Payments"])


def get_service(db: Session = Depends(get_db)) -> PaymentService:
    ledger_service = LedgerService(LedgerRepository(db))
    return PaymentService(
        InvoiceRepository(db),
        PaymentAttemptRepository(db),
        ledger_service,
    )


@router.post("/", response_model=PaymentResponse, status_code=201)
def record_payment(data: PaymentAttemptCreate, service: PaymentService = Depends(get_service)):
    """
    Record a payment attempt against an invoice.
    - status must be 'success' or 'failed'.
    - A successful payment cannot exceed the remaining unpaid balance.
    - A failed payment does not change amount_paid.
    - A ledger entry is always created (payment_success or payment_failure).
    """
    return service.record_payment(data)


@router.get("/invoice/{invoice_id}", response_model=List[PaymentAttemptResponse])
def list_payments_for_invoice(invoice_id: int, service: PaymentService = Depends(get_service)):
    """List all payment attempts for a given invoice."""
    return service.list_by_invoice(invoice_id)
