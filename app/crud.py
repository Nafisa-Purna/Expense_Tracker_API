from datetime import datetime
from typing import Optional

from sqlalchemy.orm import Session

from . import models, schemas
from .auth import hash_password, verify_password


# ---------- Users ----------
def get_user_by_username(db: Session, username: str):
    return db.query(models.User).filter(models.User.username == username).first()


def get_user_by_email(db: Session, email: str):
    return db.query(models.User).filter(models.User.email == email).first()


def create_user(db: Session, data: schemas.UserCreate):
    user = models.User(
        username=data.username,
        email=data.email,
        hashed_password=hash_password(data.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate_user(db: Session, username: str, password: str):
    user = get_user_by_username(db, username)
    if not user or not verify_password(password, user.hashed_password):
        return None
    return user


# ---------- Transactions ----------
def create_transaction(db: Session, data: schemas.TransactionCreate, user_id: int):
    txn = models.Transaction(**data.model_dump(), user_id=user_id)
    db.add(txn)
    db.commit()
    db.refresh(txn)
    return txn


def get_transaction(db: Session, txn_id: int):
    return db.query(models.Transaction).filter(models.Transaction.id == txn_id).first()


def get_transactions(
    db: Session,
    user_id: int,
    type: Optional[str] = None,
    category: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    limit: int = 10,
    skip: int = 0,
):
    q = db.query(models.Transaction).filter(models.Transaction.user_id == user_id)
    if type:
        q = q.filter(models.Transaction.type == type)
    if category:
        q = q.filter(models.Transaction.category == category)
    if start_date:
        q = q.filter(models.Transaction.date >= start_date)
    if end_date:
        q = q.filter(models.Transaction.date <= end_date)
    return q.order_by(models.Transaction.date.desc()).offset(skip).limit(limit).all()


def update_transaction(db: Session, txn: models.Transaction, data: schemas.TransactionUpdate):
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(txn, field, value)
    db.commit()
    db.refresh(txn)
    return txn


def delete_transaction(db: Session, txn: models.Transaction):
    db.delete(txn)
    db.commit()


def get_summary(
    db: Session,
    user_id: int,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
):
    q = db.query(models.Transaction).filter(models.Transaction.user_id == user_id)
    if start_date:
        q = q.filter(models.Transaction.date >= start_date)
    if end_date:
        q = q.filter(models.Transaction.date <= end_date)

    total_income = 0.0
    total_expense = 0.0
    breakdown = {}
    for txn in q.all():
        if txn.type == "income":
            total_income += txn.amount
        else:
            total_expense += txn.amount
        breakdown[txn.category] = breakdown.get(txn.category, 0.0) + txn.amount

    return {
        "total_income": round(total_income, 2),
        "total_expense": round(total_expense, 2),
        "balance": round(total_income - total_expense, 2),
        "breakdown_by_category": breakdown,
    }
