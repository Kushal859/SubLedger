from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.repositories.ledger_repo import LedgerRepository
from app.services.ledger_service import LedgerService
from app.schemas.ledger_entry import LedgerEntryResponse

router = APIRouter(prefix="/ledger", tags=["Ledger"])


def get_service(db: Session = Depends(get_db)) -> LedgerService:
    return LedgerService(LedgerRepository(db))


@router.get("/", response_model=List[LedgerEntryResponse])
def list_all_entries(skip: int = 0, limit: int = 100, service: LedgerService = Depends(get_service)):
    """List all ledger entries in chronological order."""
    return service.get_all_entries(skip=skip, limit=limit)


@router.get("/customer/{customer_id}", response_model=List[LedgerEntryResponse])
def list_customer_ledger(customer_id: int, skip: int = 0, limit: int = 100,
                         service: LedgerService = Depends(get_service)):
    """List all ledger entries for a specific customer (append-only audit trail)."""
    return service.get_customer_ledger(customer_id, skip=skip, limit=limit)
