from decimal import Decimal
from typing import Optional
from fastapi import HTTPException, status

from app.repositories.invoice_repo import InvoiceRepository
from app.repositories.payment_attempt_repo import PaymentAttemptRepository
from app.services.ledger_service import LedgerService
from app.schemas.payment_attempt import PaymentAttemptCreate, PaymentResponse, PaymentAttemptResponse


class PaymentService:
    def __init__(self, invoice_repo: InvoiceRepository,
                 payment_attempt_repo: PaymentAttemptRepository,
                 ledger_service: LedgerService):
        self.invoice_repo = invoice_repo
        self.payment_attempt_repo = payment_attempt_repo
        self.ledger_service = ledger_service

    def record_payment(self, data: PaymentAttemptCreate) -> PaymentResponse:
        # Step 1: Fetch invoice
        invoice = self.invoice_repo.get_by_id(data.invoice_id)
        if not invoice:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Invoice with id {data.invoice_id} not found.",
            )

        # Guard: do not accept payments on already-paid invoices
        if invoice.status == "paid":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invoice is already fully paid.",
            )

        # Guard: void invoices cannot receive payments
        if invoice.status == "void":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot record payment on a void invoice.",
            )

        amount = Decimal(str(data.amount))

        # Step 2: Business rule — successful payment cannot exceed remaining unpaid amount
        if data.status == "success":
            remaining = Decimal(str(invoice.amount_due)) - Decimal(str(invoice.amount_paid))
            if amount > remaining:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=(
                        f"Payment amount {amount} exceeds remaining unpaid balance {remaining}. "
                        f"A successful payment cannot exceed the remaining unpaid amount."
                    ),
                )

        # Step 3: Create payment attempt record (always, regardless of success/failure)
        attempt = self.payment_attempt_repo.create(
            invoice_id=invoice.id,
            amount=amount,
            currency=data.currency,
            status=data.status,
            provider_reference=data.provider_reference,
            failure_reason=data.failure_reason if data.status == "failed" else None,
        )

        # Step 4: Update invoice only on success
        if data.status == "success":
            new_amount_paid = Decimal(str(invoice.amount_paid)) + amount
            amount_due = Decimal(str(invoice.amount_due))

            # Determine new invoice status
            if new_amount_paid >= amount_due:
                new_status = "paid"
            else:
                new_status = "partially_paid"

            invoice = self.invoice_repo.update_payment(invoice, new_amount_paid, new_status)

            # Step 5: Append ledger entry — payment_success
            self.ledger_service.record_payment_success(
                customer_id=invoice.customer_id,
                invoice_id=invoice.id,
                amount=amount,
                currency=data.currency,
                provider_reference=data.provider_reference,
            )
        else:
            # Step 5: Append ledger entry — payment_failure (amount_paid unchanged)
            self.ledger_service.record_payment_failure(
                customer_id=invoice.customer_id,
                invoice_id=invoice.id,
                amount=amount,
                currency=data.currency,
                provider_reference=data.provider_reference,
                failure_reason=data.failure_reason,
            )

        return PaymentResponse(
            payment_attempt=PaymentAttemptResponse.model_validate(attempt),
            invoice_status=invoice.status,
            invoice_amount_paid=Decimal(str(invoice.amount_paid)),
            invoice_amount_due=Decimal(str(invoice.amount_due)),
        )

    def list_by_invoice(self, invoice_id: int):
        invoice = self.invoice_repo.get_by_id(invoice_id)
        if not invoice:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Invoice with id {invoice_id} not found.",
            )
        return self.payment_attempt_repo.get_all_by_invoice(invoice_id)
