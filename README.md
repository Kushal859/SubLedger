# SubLedger — Simplified Billing Backend

A clean, extensible billing backend for managing **plans, customers, subscriptions, invoices, payments, and ledger events**.
Built with **FastAPI + SQLAlchemy + PostgreSQL** (SQLite for local dev).

---

## Quick Start — Local (SQLite, no Docker)

```bash
# 1. Create & activate virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Copy env file (SQLite default works out of the box)
cp .env.example .env

# 4. Run the server
uvicorn app.main:app --reload

# 5. Open interactive docs
# http://127.0.0.1:8000/docs
```

---

## Quick Start — Docker (PostgreSQL)

```bash
# Build and start all services
docker-compose up --build

# API:      http://localhost:8000
# Docs:     http://localhost:8000/docs
# Postgres: localhost:5432
```

---

## Running Tests

```bash
# Install test dependencies (already in requirements.txt)
pytest tests/ -v
```

All tests use an in-memory SQLite database — no external services needed.

---

## API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| **Customers** | | |
| POST | `/customers/` | Create a customer |
| GET | `/customers/` | List all customers |
| GET | `/customers/{id}` | Get customer by ID |
| PATCH | `/customers/{id}` | Update customer |
| DELETE | `/customers/{id}` | Delete customer |
| **Plans** | | |
| POST | `/plans/` | Create a billing plan |
| GET | `/plans/` | List all plans |
| GET | `/plans/{id}` | Get plan by ID |
| PATCH | `/plans/{id}` | Update plan (incl. deactivate) |
| **Subscriptions** | | |
| POST | `/subscriptions/` | Subscribe customer to plan |
| GET | `/subscriptions/` | List all subscriptions |
| GET | `/subscriptions/{id}` | Get subscription by ID |
| POST | `/subscriptions/{id}/cancel` | Cancel subscription |
| **Invoices** | | |
| POST | `/invoices/` | Generate invoice for subscription |
| GET | `/invoices/` | List all invoices |
| GET | `/invoices/{id}` | Get invoice by ID |
| GET | `/invoices/subscription/{id}` | Invoices for a subscription |
| **Payments** | | |
| POST | `/payments/` | Record a payment attempt |
| GET | `/payments/invoice/{id}` | Payment attempts for an invoice |
| **Ledger** | | |
| GET | `/ledger/` | All ledger entries |
| GET | `/ledger/customer/{id}` | Ledger entries for a customer |
| **Health** | | |
| GET | `/` | Health check |

---

## Assumptions

1. **SQLite for local dev, PostgreSQL for production.** `DATABASE_URL` in `.env` controls the engine.
2. **Tables are auto-created on startup** (`Base.metadata.create_all`). In production, use Alembic migrations.
3. **Billing period** defaults to the subscription's current period. Callers can override `period_start`/`period_end` on invoice generation.
4. **Currency** is stored per-invoice and per-payment, copied from the plan at invoice-generation time. Cross-currency payments are not validated (out of scope).
5. **Authentication/authorisation** is out of scope for this assignment. In production, add OAuth2 / API key middleware.
6. **Webhook delivery** (e.g. notifying Stripe-style events) is not implemented — the ledger serves as the event audit log.

## Limitations

- No Alembic migrations included (add them before deploying schema changes to production).
- No pagination cursor — offset/limit only.
- `datetime.utcnow()` used throughout; Python 3.12+ prefers `datetime.now(UTC)`.
- No idempotency keys on payment recording.
