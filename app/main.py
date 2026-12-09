from fastapi import FastAPI

from . import models
from .database import engine
from .routers import transactions, users

# Create tables automatically on application startup
models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Expense Tracker API",
    description="Personal Expense Tracker API - register, log in, and manage "
    "your own income and expense records. JWT protected.",
    version="1.0.0",
)

app.include_router(users.router)
app.include_router(transactions.router)


@app.get("/", tags=["Root"])
def root():
    return {"message": "Expense Tracker API is running. See /docs for documentation."}
