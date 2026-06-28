from datetime import datetime, timedelta
from fastapi import HTTPException, status

from app.repositories.subscription_repo import SubscriptionRepository
from app.repositories.customer_repo import CustomerRepository
from app.repositories.plan_repo import PlanRepository
from app.schemas.subscription import SubscriptionCreate


def _compute_period(billing_interval: str, start: datetime):
    """Return (period_start, period_end) based on the plan's billing interval."""
    if billing_interval == "weekly":
        return start, start + timedelta(weeks=1)
    elif billing_interval == "yearly":
        return start, start.replace(year=start.year + 1)
    else:  # monthly (default)
        # Move to the same day next month
        month = start.month + 1 if start.month < 12 else 1
        year = start.year + 1 if start.month == 12 else start.year
        try:
            end = start.replace(year=year, month=month)
        except ValueError:
            # Handle edge case: e.g. Jan 31 → Feb 28
            import calendar
            last_day = calendar.monthrange(year, month)[1]
            end = start.replace(year=year, month=month, day=last_day)
        return start, end


class SubscriptionService:
    def __init__(self, subscription_repo: SubscriptionRepository,
                 customer_repo: CustomerRepository,
                 plan_repo: PlanRepository):
        self.subscription_repo = subscription_repo
        self.customer_repo = customer_repo
        self.plan_repo = plan_repo

    def create_subscription(self, data: SubscriptionCreate):
        # Validate customer exists
        customer = self.customer_repo.get_by_id(data.customer_id)
        if not customer:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Customer with id {data.customer_id} not found.",
            )

        # Validate plan exists
        plan = self.plan_repo.get_by_id(data.plan_id)
        if not plan:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Plan with id {data.plan_id} not found.",
            )

        # Business rule: Cannot subscribe to an inactive plan
        if not plan.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Plan '{plan.name}' is inactive. Cannot create a subscription.",
            )

        # Business rule: Customer cannot have two active subscriptions to the same plan
        existing = self.subscription_repo.get_active_by_customer_and_plan(
            customer_id=data.customer_id, plan_id=data.plan_id
        )
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Customer already has an active subscription to plan '{plan.name}'.",
            )

        now = datetime.utcnow()
        period_start, period_end = _compute_period(plan.billing_interval, now)

        return self.subscription_repo.create(
            customer_id=data.customer_id,
            plan_id=data.plan_id,
            started_at=now,
            current_period_start=period_start,
            current_period_end=period_end,
        )

    def get_subscription(self, subscription_id: int):
        sub = self.subscription_repo.get_by_id(subscription_id)
        if not sub:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Subscription with id {subscription_id} not found.",
            )
        return sub

    def list_subscriptions(self, skip: int = 0, limit: int = 100):
        return self.subscription_repo.get_all(skip=skip, limit=limit)

    def list_by_customer(self, customer_id: int):
        customer = self.customer_repo.get_by_id(customer_id)
        if not customer:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Customer with id {customer_id} not found.",
            )
        return self.subscription_repo.get_all_by_customer(customer_id)

    def cancel_subscription(self, subscription_id: int):
        sub = self.get_subscription(subscription_id)
        if sub.status == "cancelled":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Subscription is already cancelled.",
            )
        return self.subscription_repo.cancel(sub)
