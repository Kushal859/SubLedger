from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.repositories.subscription_repo import SubscriptionRepository
from app.repositories.customer_repo import CustomerRepository
from app.repositories.plan_repo import PlanRepository
from app.services.subscription_service import SubscriptionService
from app.schemas.subscription import SubscriptionCreate, SubscriptionResponse

router = APIRouter(prefix="/subscriptions", tags=["Subscriptions"])


def get_service(db: Session = Depends(get_db)) -> SubscriptionService:
    return SubscriptionService(
        SubscriptionRepository(db),
        CustomerRepository(db),
        PlanRepository(db),
    )


@router.post("/", response_model=SubscriptionResponse, status_code=201)
def create_subscription(data: SubscriptionCreate, service: SubscriptionService = Depends(get_service)):
    """
    Subscribe a customer to a plan.
    - Plan must be active.
    - Customer cannot have two active subscriptions to the same plan.
    """
    return service.create_subscription(data)


@router.get("/", response_model=List[SubscriptionResponse])
def list_subscriptions(skip: int = 0, limit: int = 100,
                       service: SubscriptionService = Depends(get_service)):
    """List all subscriptions."""
    return service.list_subscriptions(skip=skip, limit=limit)


@router.get("/{subscription_id}", response_model=SubscriptionResponse)
def get_subscription(subscription_id: int, service: SubscriptionService = Depends(get_service)):
    """Get a single subscription by ID."""
    return service.get_subscription(subscription_id)


@router.post("/{subscription_id}/cancel", response_model=SubscriptionResponse)
def cancel_subscription(subscription_id: int, service: SubscriptionService = Depends(get_service)):
    """Cancel an active subscription."""
    return service.cancel_subscription(subscription_id)
