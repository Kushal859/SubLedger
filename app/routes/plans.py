from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.repositories.plan_repo import PlanRepository
from app.services.plan_service import PlanService
from app.schemas.plan import PlanCreate, PlanUpdate, PlanResponse

router = APIRouter(prefix="/plans", tags=["Plans"])


def get_service(db: Session = Depends(get_db)) -> PlanService:
    return PlanService(PlanRepository(db))


@router.post("/", response_model=PlanResponse, status_code=201)
def create_plan(data: PlanCreate, service: PlanService = Depends(get_service)):
    """Create a new billing plan. Price must be > 0."""
    return service.create_plan(data)


@router.get("/", response_model=List[PlanResponse])
def list_plans(skip: int = 0, limit: int = 100, service: PlanService = Depends(get_service)):
    """List all plans."""
    return service.list_plans(skip=skip, limit=limit)


@router.get("/{plan_id}", response_model=PlanResponse)
def get_plan(plan_id: int, service: PlanService = Depends(get_service)):
    """Get a single plan by ID."""
    return service.get_plan(plan_id)


@router.patch("/{plan_id}", response_model=PlanResponse)
def update_plan(plan_id: int, data: PlanUpdate, service: PlanService = Depends(get_service)):
    """Update plan fields. Setting is_active=false deactivates the plan."""
    return service.update_plan(plan_id, data)
