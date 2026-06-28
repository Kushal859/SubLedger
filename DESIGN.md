# SubLedger — Low-Level Design (LLD)

---

## 1. Architecture Overview

```
HTTP Request
    │
    ▼
┌─────────────────────────────────────────────────────────┐
│  Routes  (app/routes/)                                  │
│  • FastAPI routers — one file per domain                │
│  • Only handle HTTP: parse input, call service,         │
│    return response. No business logic here.             │
└─────────────────────────┬───────────────────────────────┘
                          │  calls
                          ▼
┌─────────────────────────────────────────────────────────┐
│  Services  (app/services/)                              │
│  • All business rules live here.                        │
│  • Orchestrate one or more repositories.                │
│  • Raise HTTPException on rule violations.              │
└──────────┬────────────────────────┬─────────────────────┘
           │ reads/writes           │ reads/writes
           ▼                        ▼
┌─────────────────────┐   ┌─────────────────────────────┐
│  Repositories       │   │  LedgerService              │
│  (app/repositories/)│   │  (append-only, never        │
│  • Pure DB access.  │   │   updates existing entries) │
│  • No business      │   └─────────────────────────────┘
│    logic.           │
└──────────┬──────────┘
           │ SQLAlchemy ORM
           ▼
┌─────────────────────────────────────────────────────────┐
│  Models  (app/models/)     SQLAlchemy ORM classes       │
└─────────────────────────────────────────────────────────┘
           │
           ▼
┌─────────────────────────────────────────────────────────┐
│  Database  (PostgreSQL in prod / SQLite in dev)         │
└─────────────────────────────────────────────────────────┘
```

### Design Pattern

**Repository Pattern + Service Layer (layered architecture)**

| Layer | Responsibility | May call |
|-------|---------------|----------|
| Route | HTTP I/O only | Service |
| Service | Business rules, orchestration | Repository, other Services |
| Repository | DB read/write only | ORM Model |
| Model | Schema / relationships | — |
| Schema | Validation / serialisation | — |

---

## 2. Entity-Relationship Diagram (ERD)

```
customers
  id PK
  name
  email (UNIQUE)
  phone
  is_active
  created_at
  updated_at
     │
     │1
     │──────────────────────────────────────────┐
     │                                          │
     │∞                                         │∞
subscriptions                            ledger_entries
  id PK                                    id PK
  customer_id FK → customers               customer_id FK → customers
  plan_id     FK → plans                   invoice_id  FK → invoices (nullable)
  status                                   event_type
  started_at                               amount
  cancelled_at                             currency
  current_period_start                     reference_id (indexed)
  current_period_end                       description
  created_at                               created_at (append-only)
  updated_at
     │
     │1
     │
     │∞
  invoices
    id PK
    subscription_id FK → subscriptions
    customer_id     FK → customers
    amount_due
    amount_paid
    currency
    status
    period_start
    period_end
    due_date
    created_at
    updated_at
       │
       │1
       │
       │∞
  payment_attempts
    id PK
    invoice_id FK → invoices
    amount
    currency
    status (success | failed)
    provider_reference
    failure_reason
    attempted_at

plans
  id PK
  name
  description
  price (> 0)
  currency
  billing_interval (monthly | weekly | yearly)
  is_active
  created_at
  updated_at
     │
     │1
     │
     │∞
subscriptions (plan_id FK)
```

---

## 3. Service Table

| Service | Owns | Key methods |
|---------|------|-------------|
| `CustomerService` | Customer CRUD + email-uniqueness rule | `create_customer`, `get_customer`, `list_customers`, `update_customer`, `delete_customer` |
| `PlanService` | Plan CRUD + price-positive rule | `create_plan`, `get_plan`, `list_plans`, `update_plan` |
| `SubscriptionService` | Subscription lifecycle + inactive-plan and duplicate-subscription rules | `create_subscription`, `get_subscription`, `list_subscriptions`, `cancel_subscription` |
| `InvoiceService` | Invoice generation flow — validates active subscription, snapshots plan price, computes period | `generate_invoice`, `get_invoice`, `list_invoices`, `list_by_subscription` |
| `PaymentService` | Payment recording flow — validates amounts, updates invoice status, never modifies on failure | `record_payment`, `list_by_invoice` |
| `LedgerService` | Append-only ledger writes; never updates existing entries | `record_invoice_created`, `record_payment_success`, `record_payment_failure`, `get_customer_ledger` |

---

## 4. Repository Table

| Repository | Model | Key operations |
|------------|-------|----------------|
| `CustomerRepository` | `Customer` | `create`, `get_by_id`, `get_by_email`, `get_all`, `update`, `delete` |
| `PlanRepository` | `Plan` | `create`, `get_by_id`, `get_all`, `update` |
| `SubscriptionRepository` | `Subscription` | `create`, `get_by_id`, `get_active_by_customer_and_plan`, `get_all_by_customer`, `cancel` |
| `InvoiceRepository` | `Invoice` | `create`, `get_by_id`, `get_all_by_customer`, `get_all_by_subscription`, `update_payment` |
| `PaymentAttemptRepository` | `PaymentAttempt` | `create`, `get_by_id`, `get_all_by_invoice` |
| `LedgerRepository` | `LedgerEntry` | `create` (only), `get_by_customer`, `get_by_reference_id`, `get_all` |

> **Note:** `LedgerRepository` intentionally has **no `update` or `delete` method**.  
> Ledger entries are immutable by design.

---

## 5. Business-Rule Ownership

| # | Business Rule | Enforced in |
|---|--------------|-------------|
| BR1 | Plan price must be > 0 | `PlanCreate` schema validator + `PlanService.create_plan` |
| BR2 | Customer email must be unique | `CustomerService.create_customer` (checks `get_by_email`) |
| BR3 | Subscription cannot be created for an inactive plan | `SubscriptionService.create_subscription` |
| BR4 | Customer cannot have two active subscriptions to the same plan | `SubscriptionService.create_subscription` (checks `get_active_by_customer_and_plan`) |
| BR5 | Invoice `amount_due` comes from plan price at generation time | `InvoiceService.generate_invoice` (reads `plan.price` at call time) |
| BR6 | Successful payment cannot exceed remaining unpaid amount | `PaymentService.record_payment` (checks `amount_due − amount_paid`) |
| BR7 | Fully paid → `paid`; partial → `partially_paid` | `PaymentService.record_payment` (status derived after update) |
| BR8 | Failed payment must not increase `amount_paid` | `PaymentService.record_payment` (only calls `update_payment` on `success`) |
| BR9 | Ledger entries are append-only, traceable via `reference_id` | `LedgerRepository` (no `update`/`delete`); `reference_id` indexed on `ledger_entries` |

---

## 6. Invoice Generation Flow

```
POST /invoices/  { subscription_id }
        │
        ▼
InvoiceService.generate_invoice(data)
  │
  ├─ 1. subscription_repo.get_by_id(subscription_id)
  │      └─ 404 if not found
  │
  ├─ 2. Guard: subscription.status == "active"
  │      └─ 400 if cancelled / expired
  │
  ├─ 3. plan_repo.get_by_id(subscription.plan_id)
  │      └─ Snapshot plan.price → amount_due
  │
  ├─ 4. Compute period_start / period_end
  │      (from subscription.current_period_* or request overrides)
  │      due_date = period_end + 7 days
  │
  ├─ 5. invoice_repo.create(...)   ← status = "issued"
  │
  ├─ 6. ledger_service.record_invoice_created(
  │         customer_id, invoice_id, amount, currency)
  │      └─ ledger_repo.create(event_type="invoice_created",
  │                            reference_id="invoice_{id}")
  │
  └─ 7. Return InvoiceResponse
```

---

## 7. Payment Recording Flow

```
POST /payments/  { invoice_id, amount, currency, status, provider_reference }
        │
        ▼
PaymentService.record_payment(data)
  │
  ├─ 1. invoice_repo.get_by_id(invoice_id)
  │      └─ 404 if not found
  │
  ├─ 2. Guard: invoice.status not in ("paid", "void")
  │
  ├─ 3. If status == "success":
  │      remaining = amount_due − amount_paid
  │      Guard: data.amount <= remaining   ← BR6
  │
  ├─ 4. payment_attempt_repo.create(...)   ← always persisted
  │
  ├─ 5a. If status == "success":
  │       new_amount_paid = amount_paid + data.amount
  │       new_status = "paid" if fully paid else "partially_paid"  ← BR7
  │       invoice_repo.update_payment(invoice, new_amount_paid, new_status)
  │       ledger_service.record_payment_success(...)
  │
  ├─ 5b. If status == "failed":
  │       amount_paid UNCHANGED  ← BR8
  │       ledger_service.record_payment_failure(...)
  │
  └─ 6. Return PaymentResponse {
             payment_attempt, invoice_status,
             invoice_amount_paid, invoice_amount_due
         }
```

---

## 8. Why This Design?

| Decision | Rationale |
|----------|-----------|
| **Repository pattern** | Keeps DB queries out of services; easy to swap ORM or test with a fake repository |
| **Service layer owns business rules** | Single place to read, test, and modify rules — routes stay thin |
| **Pydantic schema validators as first-line defence** | Reject obviously wrong inputs (price ≤ 0, bad interval) before hitting the DB |
| **LedgerService is append-only** | Billing audits require an immutable log; removing `update`/`delete` from the repo enforces this at the code level |
| **Plan price snapshotted at invoice time** | Plan prices can change later; each invoice preserves the price that was in effect |
| **SQLite default / PostgreSQL for prod** | Allows zero-dependency local development while the same code runs on a real DB in Docker |
