from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from .. import crud, models, schemas
from ..auth import get_current_user
from ..database import get_db

router = APIRouter(prefix="/transactions", tags=["Transactions"])


def _get_owned_or_raise(db: Session, txn_id: int, current_user: models.User):
    txn = crud.get_transaction(db, txn_id)
    if not txn:
        raise HTTPException(status_code=404, detail="Transaction not found")
    if txn.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not allowed to access this transaction")
    return txn


# NOTE: /summary must be declared BEFORE /{id}, otherwise FastAPI
# will try to parse "summary" as a transaction id.
@router.get("/summary", response_model=schemas.SummaryOut, summary="Income / expense summary")
def summary(
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    return crud.get_summary(db, current_user.id, start_date, end_date)


@router.get("", response_model=List[schemas.TransactionOut], summary="List my transactions")
def list_transactions(
    type: Optional[str] = Query(None, pattern="^(income|expense)$"),
    category: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    limit: int = Query(10, ge=1, le=100),
    skip: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    return crud.get_transactions(
        db, current_user.id, type, category, start_date, end_date, limit, skip
    )


@router.post(
    "",
    response_model=schemas.TransactionOut,
    status_code=status.HTTP_201_CREATED,
    summary="Create a transaction",
)
def create_transaction(
    data: schemas.TransactionCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    return crud.create_transaction(db, data, current_user.id)


@router.get("/{txn_id}", response_model=schemas.TransactionOut, summary="Get one transaction")
def get_transaction(
    txn_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    return _get_owned_or_raise(db, txn_id, current_user)


@router.put("/{txn_id}", response_model=schemas.TransactionOut, summary="Update a transaction")
def update_transaction(
    txn_id: int,
    data: schemas.TransactionUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    txn = _get_owned_or_raise(db, txn_id, current_user)
    return crud.update_transaction(db, txn, data)


@router.delete("/{txn_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete a transaction")
def delete_transaction(
    txn_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    txn = _get_owned_or_raise(db, txn_id, current_user)
    crud.delete_transaction(db, txn)
    return None
