from datetime import datetime
from typing import Dict, Literal, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


# ---------- Users ----------
class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50, examples=["nafisa"])
    email: EmailStr = Field(..., examples=["nafisa@example.com"])
    password: str = Field(..., min_length=6, examples=["secret123"])


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: EmailStr
    created_at: Optional[datetime] = None


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ---------- Transactions ----------
class TransactionBase(BaseModel):
    type: Literal["income", "expense"] = Field(..., examples=["expense"])
    amount: float = Field(..., gt=0, examples=[250.50])
    category: str = Field(..., min_length=1, max_length=50, examples=["Food"])
    description: Optional[str] = Field(None, max_length=200, examples=["Lunch"])
    date: Optional[datetime] = None


class TransactionCreate(TransactionBase):
    pass


class TransactionUpdate(BaseModel):
    type: Optional[Literal["income", "expense"]] = None
    amount: Optional[float] = Field(None, gt=0)
    category: Optional[str] = Field(None, min_length=1, max_length=50)
    description: Optional[str] = Field(None, max_length=200)
    date: Optional[datetime] = None


class TransactionOut(TransactionBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    date: Optional[datetime] = None


class SummaryOut(BaseModel):
    total_income: float = 0.0
    total_expense: float = 0.0
    balance: float = 0.0
    breakdown_by_category: Dict[str, float] = {}
