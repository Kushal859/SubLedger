from typing import Optional, List
from datetime import datetime
from sqlalchemy.orm import Session

from app.models.subscription import Subscription


class SubscriptionRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, customer_id: int, plan_id: int, started_at: datetime,
               current_period_start: Optional[datetime] = None,
               current_period_end: Optional[datetime] = None) -> Subscription:
        subscription = Subscription(
            customer_id=customer_id,
            plan_id=plan_id,
            status="active",
            started_at=started_at,
            current_period_start=current_period_start,
            current_period_end=current_period_end,
        )
        self.db.add(subscription)
        self.db.commit()
        self.db.refresh(subscription)
        return subscription

    def get_by_id(self, subscription_id: int) -> Optional[Subscription]:
        return self.db.query(Subscription).filter(Subscription.id == subscription_id).first()

    def get_active_by_customer_and_plan(self, customer_id: int, plan_id: int) -> Optional[Subscription]:
        return (
            self.db.query(Subscription)
            .filter(
                Subscription.customer_id == customer_id,
                Subscription.plan_id == plan_id,
                Subscription.status == "active",
            )
            .first()
        )

    def get_all_by_customer(self, customer_id: int) -> List[Subscription]:
        return self.db.query(Subscription).filter(Subscription.customer_id == customer_id).all()

    def get_all(self, skip: int = 0, limit: int = 100) -> List[Subscription]:
        return self.db.query(Subscription).offset(skip).limit(limit).all()

    def update(self, subscription: Subscription, **kwargs) -> Subscription:
        for key, value in kwargs.items():
            setattr(subscription, key, value)
        self.db.commit()
        self.db.refresh(subscription)
        return subscription

    def cancel(self, subscription: Subscription) -> Subscription:
        subscription.status = "cancelled"
        subscription.cancelled_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(subscription)
        return subscription
