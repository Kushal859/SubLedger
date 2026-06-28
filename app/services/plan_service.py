from fastapi import HTTPException, status

from app.repositories.plan_repo import PlanRepository
from app.schemas.plan import PlanCreate, PlanUpdate


class PlanService:
    def __init__(self, plan_repo: PlanRepository):
        self.plan_repo = plan_repo

    def create_plan(self, data: PlanCreate):
        # Business rule: Plan price must be > 0 (also enforced in schema validator)
        if data.price <= 0:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Plan price must be greater than 0.",
            )
        return self.plan_repo.create(
            name=data.name,
            price=data.price,
            currency=data.currency,
            billing_interval=data.billing_interval,
            description=data.description,
        )

    def get_plan(self, plan_id: int):
        plan = self.plan_repo.get_by_id(plan_id)
        if not plan:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Plan with id {plan_id} not found.",
            )
        return plan

    def list_plans(self, skip: int = 0, limit: int = 100):
        return self.plan_repo.get_all(skip=skip, limit=limit)

    def update_plan(self, plan_id: int, data: PlanUpdate):
        plan = self.get_plan(plan_id)
        updates = data.model_dump(exclude_unset=True)
        return self.plan_repo.update(plan, **updates)
