from decimal import Decimal
from typing import Optional

from app.repositories.ledger_repo import LedgerRepository


class LedgerService:
    """
    Responsible for appending immutable ledger entries.
    Ledger entries are never updated or deleted — only created.
    """

    def __init__(self, ledger_repo: LedgerRepository):
        self.ledger_repo = ledger_repo

    def record_invoice_created(self, customer_id: int, invoice_id: int,
                                amount: Decimal, currency: str) -> None:
        self.ledger_repo.create(
            customer_id=customer_id,
            invoice_id=invoice_id,
            event_type="invoice_created",
            amount=amount,
            currency=currency,
            reference_id=f"invoice_{invoice_id}",
            description=f"Invoice #{invoice_id} created for amount {amount} {currency}",
        )

    def record_payment_success(self, customer_id: int, invoice_id: int,
                                amount: Decimal, currency: str,
                                provider_reference: Optional[str] = None) -> None:
        self.ledger_repo.create(
            customer_id=customer_id,
            invoice_id=invoice_id,
            event_type="payment_success",
            amount=amount,
            currency=currency,
            reference_id=provider_reference or f"invoice_{invoice_id}_payment",
            description=f"Payment of {amount} {currency} received for invoice #{invoice_id}",
        )

    def record_payment_failure(self, customer_id: int, invoice_id: int,
                                amount: Decimal, currency: str,
                                provider_reference: Optional[str] = None,
                                failure_reason: Optional[str] = None) -> None:
        self.ledger_repo.create(
            customer_id=customer_id,
            invoice_id=invoice_id,
            event_type="payment_failure",
            amount=amount,
            currency=currency,
            reference_id=provider_reference or f"invoice_{invoice_id}_failed",
            description=f"Payment of {amount} {currency} failed for invoice #{invoice_id}. Reason: {failure_reason}",
        )

    def get_customer_ledger(self, customer_id: int, skip: int = 0, limit: int = 100):
        return self.ledger_repo.get_by_customer(customer_id, skip=skip, limit=limit)

    def get_all_entries(self, skip: int = 0, limit: int = 100):
        return self.ledger_repo.get_all(skip=skip, limit=limit)
