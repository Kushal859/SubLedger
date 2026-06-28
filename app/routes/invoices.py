from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.repositories.subscription_repo import SubscriptionRepository
from app.repositories.plan_repo import PlanRepository
from app.repositories.invoice_repo import InvoiceRepository
from app.repositories.ledger_repo import LedgerRepository
from app.services.invoice_service import InvoiceService
from app.services.ledger_service import LedgerService
from app.schemas.invoice import InvoiceCreate, InvoiceResponse

router = APIRouter(prefix="/invoices", tags=["Invoices"])


def get_service(db: Session = Depends(get_db)) -> InvoiceService:
    ledger_service = LedgerService(LedgerRepository(db))
    return InvoiceService(
        SubscriptionRepository(db),
        PlanRepository(db),
        InvoiceRepository(db),
        ledger_service,
    )


@router.post("/", response_model=InvoiceResponse, status_code=201)
def generate_invoice(data: InvoiceCreate, service: InvoiceService = Depends(get_service)):
    """
    Generate an invoice for a subscription.
    - Subscription must be active.
    - amount_due is taken from the plan price at the time of generation.
    - A ledger entry (invoice_created) is created automatically.
    """
    return service.generate_invoice(data)


@router.get("/", response_model=List[InvoiceResponse])
def list_invoices(skip: int = 0, limit: int = 100, service: InvoiceService = Depends(get_service)):
    """List all invoices."""
    return service.list_invoices(skip=skip, limit=limit)


@router.get("/{invoice_id}", response_model=InvoiceResponse)
def get_invoice(invoice_id: int, service: InvoiceService = Depends(get_service)):
    """Get a single invoice by ID."""
    return service.get_invoice(invoice_id)


@router.get("/subscription/{subscription_id}", response_model=List[InvoiceResponse])
def list_by_subscription(subscription_id: int, service: InvoiceService = Depends(get_service)):
    """List all invoices for a given subscription."""
    return service.list_by_subscription(subscription_id)
