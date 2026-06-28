from fastapi import HTTPException, status

from app.repositories.customer_repo import CustomerRepository
from app.schemas.customer import CustomerCreate, CustomerUpdate


class CustomerService:
    def __init__(self, customer_repo: CustomerRepository):
        self.customer_repo = customer_repo

    def create_customer(self, data: CustomerCreate):
        # Business rule: Customer email must be unique
        existing = self.customer_repo.get_by_email(data.email)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"A customer with email '{data.email}' already exists.",
            )
        return self.customer_repo.create(name=data.name, email=data.email, phone=data.phone)

    def get_customer(self, customer_id: int):
        customer = self.customer_repo.get_by_id(customer_id)
        if not customer:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Customer with id {customer_id} not found.",
            )
        return customer

    def list_customers(self, skip: int = 0, limit: int = 100):
        return self.customer_repo.get_all(skip=skip, limit=limit)

    def update_customer(self, customer_id: int, data: CustomerUpdate):
        customer = self.get_customer(customer_id)
        updates = data.model_dump(exclude_unset=True)
        return self.customer_repo.update(customer, **updates)

    def delete_customer(self, customer_id: int):
        customer = self.get_customer(customer_id)
        self.customer_repo.delete(customer)
        return {"detail": "Customer deleted successfully."}
