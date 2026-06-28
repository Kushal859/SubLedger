from typing import Optional, List
from sqlalchemy.orm import Session

from app.models.plan import Plan


class PlanRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, name: str, price, currency: str, billing_interval: str,
               description: Optional[str] = None) -> Plan:
        plan = Plan(
            name=name,
            price=price,
            currency=currency,
            billing_interval=billing_interval,
            description=description,
        )
        self.db.add(plan)
        self.db.commit()
        self.db.refresh(plan)
        return plan

    def get_by_id(self, plan_id: int) -> Optional[Plan]:
        return self.db.query(Plan).filter(Plan.id == plan_id).first()

    def get_all(self, skip: int = 0, limit: int = 100) -> List[Plan]:
        return self.db.query(Plan).offset(skip).limit(limit).all()

    def update(self, plan: Plan, **kwargs) -> Plan:
        for key, value in kwargs.items():
            if value is not None:
                setattr(plan, key, value)
        self.db.commit()
        self.db.refresh(plan)
        return plan
