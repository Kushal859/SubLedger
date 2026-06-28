from datetime import datetime, timedelta
from decimal import Decimal
from typing import Optional
from fastapi import HTTPException, status

from app.repositories.subscription_repo import SubscriptionRepository
from app.repositories.plan_repo import PlanRepository
from app.repositories.invoice_repo import InvoiceRepository
from app.services.ledger_service import LedgerService
from app.schemas.invoice import InvoiceCreate


class InvoiceService:
    def __init__(self, subscription_repo: SubscriptionRepository,
                 plan_repo: PlanRepository,
                 invoice_repo: InvoiceRepository,
                 ledger_service: LedgerService):
        self.subscription_repo = subscription_repo
        self.plan_repo = plan_repo
        self.invoice_repo = invoice_repo
        self.ledger_service = ledger_service

    def generate_invoice(self, data: InvoiceCreate):
        # Step 1: Fetch subscription
        subscription = self.subscription_repo.get_by_id(data.subscription_id)
        if not subscription:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Subscription with id {data.subscription_id} not found.",
            )

        # Step 2: Verify subscription is active
        if subscription.status != "active":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot generate invoice for a '{subscription.status}' subscription.",
            )

        # Step 3: Fetch plan (price snapshot at invoice time)
        plan = self.plan_repo.get_by_id(subscription.plan_id)
        if not plan:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Associated plan not found.",
            )

        # Step 4: Calculate billing period
        period_start = data.period_start or subscription.current_period_start or datetime.utcnow()
        if data.period_end:
            period_end = data.period_end
        elif subscription.current_period_end:
            period_end = subscription.current_period_end
        else:
            period_end = period_start + timedelta(days=30)

        due_date = period_end + timedelta(days=7)  # 7-day grace period after period ends

        # Step 5: amount_due comes from plan price at generation time
        amount_due = Decimal(str(plan.price))

        # Step 6: Create invoice
        invoice = self.invoice_repo.create(
            subscription_id=subscription.id,
            customer_id=subscription.customer_id,
            amount_due=amount_due,
            currency=plan.currency,
            period_start=period_start,
            period_end=period_end,
            due_date=due_date,
            status="issued",
        )

        # Step 7: Append ledger entry (invoice_created)
        self.ledger_service.record_invoice_created(
            customer_id=subscription.customer_id,
            invoice_id=invoice.id,
            amount=amount_due,
            currency=plan.currency,
        )

        return invoice

    def get_invoice(self, invoice_id: int):
        invoice = self.invoice_repo.get_by_id(invoice_id)
        if not invoice:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Invoice with id {invoice_id} not found.",
            )
        return invoice

    def list_invoices(self, skip: int = 0, limit: int = 100):
        return self.invoice_repo.get_all(skip=skip, limit=limit)

    def list_by_subscription(self, subscription_id: int):
        return self.invoice_repo.get_all_by_subscription(subscription_id)
