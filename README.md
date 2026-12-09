# Expense Tracker API

A Personal Expense Tracker API built with **FastAPI**, **SQLAlchemy** and **PostgreSQL**.
Users register, log in with a JWT token, and manage only their own income and expense records.

## Features

- JWT authentication (`OAuth2PasswordBearer`, 30-minute expiry, `SECRET_KEY` from `.env`)
- Passwords hashed with **bcrypt** — never stored or returned in plain text
- Full transaction CRUD with ownership checks (403 for another user's data, 401 without a token)
- Filtering by type / category / date range, pagination (`limit` default 10, max 100)
- Summary endpoint: total income, total expense, balance, breakdown by category
- Pydantic validation (valid email, username ≥ 3 chars, password ≥ 6 chars, amount > 0)
- Interactive docs at `/docs` (Swagger UI) and `/redoc`
- Pytest test suite with a separate test database

## Project structure

```
expense-tracker-api/
├── app/
│   ├── main.py            # FastAPI app, creates tables on startup
│   ├── models.py          # User & Transaction SQLAlchemy models
│   ├── schemas.py         # Pydantic request/response schemas
│   ├── crud.py            # Database operations
│   ├── auth.py            # bcrypt hashing, JWT, get_current_user
│   ├── database.py        # Engine/session, DATABASE_URL from .env
│   └── routers/
│       ├── users.py       # /register, /login
│       └── transactions.py
├── tests/
│   └── test_main.py
├── requirements.txt
├── .env.example
└── README.md
```

## Setup

### 1. Create the PostgreSQL database

In pgAdmin (or psql), create a database named `expense_tracker`.
Tables are created automatically when the app starts — you do not write CREATE TABLE SQL.

### 2. Configure environment variables

Copy `.env.example` to `.env` and set your values:

```
DATABASE_URL=postgresql+psycopg://postgres:YOUR_PASSWORD@localhost:5432/expense_tracker
SECRET_KEY=change-this-to-a-long-random-secret
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

Never commit your real `.env` to GitHub — it is in `.gitignore`.

### 3. Install and run

```bash
python -m venv .venv
# Windows:  .venv\Scripts\activate
# Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs

## How to use the API

1. `POST /register` — create a user (201).
2. `POST /login` — send username + password as form data, copy the `access_token`.
   In `/docs`, click **Authorize** and paste the token.
3. Use the transaction endpoints with that token.

## API endpoints

| Method | Endpoint | Description | Auth |
|---|---|---|---|
| POST | /register | Register a new user | No |
| POST | /login | Login and get JWT token | No |
| GET | /transactions | My transactions (filters + pagination) | Yes |
| POST | /transactions | Create a transaction (201) | Yes |
| GET | /transactions/{id} | Get one transaction (404 / 403) | Yes |
| PUT | /transactions/{id} | Update a transaction | Yes |
| DELETE | /transactions/{id} | Delete a transaction (204) | Yes |
| GET | /transactions/summary | Totals, balance, by-category breakdown | Yes |

Query examples: `/transactions?type=expense&category=Food&start_date=2025-01-01&end_date=2025-12-31&limit=10&skip=0`

### Example request / response

Register:

```json
POST /register
{"username": "nafisa", "email": "nafisa@example.com", "password": "secret123"}

201 Created
{"id": 1, "username": "nafisa", "email": "nafisa@example.com", "created_at": "2025-01-01T10:00:00Z"}
```

Create transaction (with Bearer token):

```json
POST /transactions
{"type": "expense", "amount": 250.50, "category": "Food", "description": "Lunch"}

201 Created
{"id": 1, "user_id": 1, "type": "expense", "amount": 250.5, "category": "Food", "description": "Lunch", "date": "2025-01-01T12:00:00Z"}
```

Summary:

```json
GET /transactions/summary
{"total_income": 1000.0, "total_expense": 250.5, "balance": 749.5, "breakdown_by_category": {"Food": 250.5}}
```

## Running the tests

Tests use a separate in-memory SQLite test database, so they never touch your real data:

```bash
pytest
```

Covered: registration (success + duplicate email), login (success + wrong password),
create transaction (authenticated + unauthenticated), get / update / delete,
another user's transaction (403), and invalid data validation.
