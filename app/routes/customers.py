from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.repositories.customer_repo import CustomerRepository
from app.services.customer_service import CustomerService
from app.schemas.customer import CustomerCreate, CustomerUpdate, CustomerResponse

router = APIRouter(prefix="/customers", tags=["Customers"])


def get_service(db: Session = Depends(get_db)) -> CustomerService:
    return CustomerService(CustomerRepository(db))


@router.post("/", response_model=CustomerResponse, status_code=201)
def create_customer(data: CustomerCreate, service: CustomerService = Depends(get_service)):
    """Create a new customer. Email must be unique."""
    return service.create_customer(data)


@router.get("/", response_model=List[CustomerResponse])
def list_customers(skip: int = 0, limit: int = 100, service: CustomerService = Depends(get_service)):
    """List all customers."""
    return service.list_customers(skip=skip, limit=limit)


@router.get("/{customer_id}", response_model=CustomerResponse)
def get_customer(customer_id: int, service: CustomerService = Depends(get_service)):
    """Get a single customer by ID."""
    return service.get_customer(customer_id)


@router.patch("/{customer_id}", response_model=CustomerResponse)
def update_customer(customer_id: int, data: CustomerUpdate,
                    service: CustomerService = Depends(get_service)):
    """Update customer name, phone, or active status."""
    return service.update_customer(customer_id, data)


@router.delete("/{customer_id}", status_code=200)
def delete_customer(customer_id: int, service: CustomerService = Depends(get_service)):
    """Delete a customer by ID."""
    return service.delete_customer(customer_id)
