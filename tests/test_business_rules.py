"""
Tests covering the 9 required business rules.

BR1  - Plan price must be greater than 0.
BR2  - Customer email must be unique.
BR3  - A subscription cannot be created for an inactive plan.
BR4  - A customer cannot have two active subscriptions to the same plan.
BR5  - Invoice amount_due comes from the plan price at generation time.
BR6  - A successful payment cannot exceed the remaining unpaid amount.
BR7  - Fully paid invoice → paid; partial payment → partially_paid.
BR8  - A failed payment must not increase amount_paid.
BR9  - Ledger entries are append-only and traceable through reference_id.
"""

import pytest
from fastapi.testclient import TestClient


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def create_customer(client, name="Alice", email="alice@example.com"):
    r = client.post("/customers/", json={"name": name, "email": email})
    assert r.status_code == 201, r.text
    return r.json()


def create_plan(client, name="Starter", price=500.0, currency="INR",
                billing_interval="monthly"):
    r = client.post("/plans/", json={
        "name": name, "price": price, "currency": currency,
        "billing_interval": billing_interval,
    })
    assert r.status_code == 201, r.text
    return r.json()


def create_subscription(client, customer_id, plan_id):
    r = client.post("/subscriptions/", json={
        "customer_id": customer_id, "plan_id": plan_id
    })
    return r


def generate_invoice(client, subscription_id):
    r = client.post("/invoices/", json={"subscription_id": subscription_id})
    return r


def record_payment(client, invoice_id, amount, status="success",
                   provider_reference=None, failure_reason=None):
    payload = {
        "invoice_id": invoice_id,
        "amount": amount,
        "currency": "INR",
        "status": status,
    }
    if provider_reference:
        payload["provider_reference"] = provider_reference
    if failure_reason:
        payload["failure_reason"] = failure_reason
    return client.post("/payments/", json=payload)


# ---------------------------------------------------------------------------
# BR1 — Plan price must be greater than 0
# ---------------------------------------------------------------------------

def test_br1_plan_price_must_be_positive(client):
    r = client.post("/plans/", json={
        "name": "Free", "price": 0, "currency": "INR", "billing_interval": "monthly"
    })
    assert r.status_code == 422, "Expected 422 for zero price"


def test_br1_plan_price_negative_rejected(client):
    r = client.post("/plans/", json={
        "name": "Negative", "price": -100, "currency": "INR", "billing_interval": "monthly"
    })
    assert r.status_code == 422, "Expected 422 for negative price"


def test_br1_plan_price_positive_accepted(client):
    plan = create_plan(client, price=1.0)
    assert plan["price"] == "1.00"


# ---------------------------------------------------------------------------
# BR2 — Customer email must be unique
# ---------------------------------------------------------------------------

def test_br2_duplicate_email_rejected(client):
    create_customer(client, email="dup@example.com")
    r = client.post("/customers/", json={"name": "Bob", "email": "dup@example.com"})
    assert r.status_code == 409, "Expected 409 for duplicate email"


def test_br2_unique_emails_accepted(client):
    c1 = create_customer(client, name="Alice", email="alice@example.com")
    c2 = create_customer(client, name="Bob", email="bob@example.com")
    assert c1["id"] != c2["id"]


# ---------------------------------------------------------------------------
# BR3 — Subscription cannot be created for an inactive plan
# ---------------------------------------------------------------------------

def test_br3_inactive_plan_blocks_subscription(client):
    customer = create_customer(client)
    plan = create_plan(client)
    # Deactivate the plan
    client.patch(f"/plans/{plan['id']}", json={"is_active": False})

    r = create_subscription(client, customer["id"], plan["id"])
    assert r.status_code == 400, "Expected 400 for inactive plan"
    assert "inactive" in r.json()["detail"].lower()


def test_br3_active_plan_allows_subscription(client):
    customer = create_customer(client)
    plan = create_plan(client)
    r = create_subscription(client, customer["id"], plan["id"])
    assert r.status_code == 201


# ---------------------------------------------------------------------------
# BR4 — Customer cannot have two active subscriptions to the same plan
# ---------------------------------------------------------------------------

def test_br4_duplicate_active_subscription_rejected(client):
    customer = create_customer(client)
    plan = create_plan(client)
    r1 = create_subscription(client, customer["id"], plan["id"])
    assert r1.status_code == 201

    r2 = create_subscription(client, customer["id"], plan["id"])
    assert r2.status_code == 409, "Expected 409 for duplicate active subscription"


def test_br4_different_plans_allowed(client):
    customer = create_customer(client)
    plan1 = create_plan(client, name="Plan A", price=100)
    plan2 = create_plan(client, name="Plan B", price=200)

    r1 = create_subscription(client, customer["id"], plan1["id"])
    r2 = create_subscription(client, customer["id"], plan2["id"])
    assert r1.status_code == 201
    assert r2.status_code == 201


# ---------------------------------------------------------------------------
# BR5 — Invoice amount_due comes from plan price at generation time
# ---------------------------------------------------------------------------

def test_br5_invoice_amount_from_plan_price(client):
    customer = create_customer(client)
    plan = create_plan(client, price=999.0)
    sub = create_subscription(client, customer["id"], plan["id"]).json()

    r = generate_invoice(client, sub["id"])
    assert r.status_code == 201
    invoice = r.json()
    assert float(invoice["amount_due"]) == 999.0


# ---------------------------------------------------------------------------
# BR6 — Successful payment cannot exceed remaining unpaid amount
# ---------------------------------------------------------------------------

def test_br6_overpayment_rejected(client):
    customer = create_customer(client)
    plan = create_plan(client, price=500.0)
    sub = create_subscription(client, customer["id"], plan["id"]).json()
    invoice = generate_invoice(client, sub["id"]).json()

    # Try to pay 600 on a 500-rupee invoice
    r = record_payment(client, invoice["id"], amount=600.0)
    assert r.status_code == 400, "Expected 400 for overpayment"
    assert "exceed" in r.json()["detail"].lower()


def test_br6_exact_payment_accepted(client):
    customer = create_customer(client)
    plan = create_plan(client, price=500.0)
    sub = create_subscription(client, customer["id"], plan["id"]).json()
    invoice = generate_invoice(client, sub["id"]).json()

    r = record_payment(client, invoice["id"], amount=500.0)
    assert r.status_code == 201
    assert r.json()["invoice_status"] == "paid"


# ---------------------------------------------------------------------------
# BR7 — Fully paid → paid; partial payment → partially_paid
# ---------------------------------------------------------------------------

def test_br7_partial_payment_status(client):
    customer = create_customer(client)
    plan = create_plan(client, price=1000.0)
    sub = create_subscription(client, customer["id"], plan["id"]).json()
    invoice = generate_invoice(client, sub["id"]).json()

    r = record_payment(client, invoice["id"], amount=400.0)
    assert r.status_code == 201
    data = r.json()
    assert data["invoice_status"] == "partially_paid"
    assert float(data["invoice_amount_paid"]) == 400.0


def test_br7_full_payment_moves_to_paid(client):
    customer = create_customer(client)
    plan = create_plan(client, price=1000.0)
    sub = create_subscription(client, customer["id"], plan["id"]).json()
    invoice = generate_invoice(client, sub["id"]).json()

    # Pay in two instalments
    record_payment(client, invoice["id"], amount=600.0)
    r = record_payment(client, invoice["id"], amount=400.0)
    assert r.status_code == 201
    assert r.json()["invoice_status"] == "paid"


# ---------------------------------------------------------------------------
# BR8 — Failed payment must NOT increase amount_paid
# ---------------------------------------------------------------------------

def test_br8_failed_payment_does_not_change_amount_paid(client):
    customer = create_customer(client)
    plan = create_plan(client, price=500.0)
    sub = create_subscription(client, customer["id"], plan["id"]).json()
    invoice = generate_invoice(client, sub["id"]).json()

    r = record_payment(client, invoice["id"], amount=500.0, status="failed",
                       failure_reason="Insufficient funds")
    assert r.status_code == 201
    data = r.json()
    assert float(data["invoice_amount_paid"]) == 0.0
    assert data["invoice_status"] == "issued"


def test_br8_failed_payment_ledger_entry_created(client):
    customer = create_customer(client)
    plan = create_plan(client, price=500.0)
    sub = create_subscription(client, customer["id"], plan["id"]).json()
    invoice = generate_invoice(client, sub["id"]).json()

    record_payment(client, invoice["id"], amount=500.0, status="failed",
                   failure_reason="Card declined")

    ledger = client.get(f"/ledger/customer/{customer['id']}").json()
    event_types = [e["event_type"] for e in ledger]
    assert "payment_failure" in event_types


# ---------------------------------------------------------------------------
# BR9 — Ledger entries are append-only and traceable through reference_id
# ---------------------------------------------------------------------------

def test_br9_ledger_entry_created_on_invoice(client):
    customer = create_customer(client)
    plan = create_plan(client, price=200.0)
    sub = create_subscription(client, customer["id"], plan["id"]).json()
    invoice = generate_invoice(client, sub["id"]).json()

    ledger = client.get(f"/ledger/customer/{customer['id']}").json()
    assert len(ledger) == 1
    assert ledger[0]["event_type"] == "invoice_created"
    assert ledger[0]["reference_id"] == f"invoice_{invoice['id']}"


def test_br9_ledger_entries_grow_only(client):
    customer = create_customer(client)
    plan = create_plan(client, price=300.0)
    sub = create_subscription(client, customer["id"], plan["id"]).json()
    invoice = generate_invoice(client, sub["id"]).json()

    before = client.get(f"/ledger/customer/{customer['id']}").json()
    assert len(before) == 1  # invoice_created

    record_payment(client, invoice["id"], amount=100.0, status="success",
                   provider_reference="PAY_001")
    record_payment(client, invoice["id"], amount=50.0, status="failed",
                   failure_reason="Timeout")

    after = client.get(f"/ledger/customer/{customer['id']}").json()
    assert len(after) == 3  # invoice_created + payment_success + payment_failure

    event_types = [e["event_type"] for e in after]
    assert event_types == ["invoice_created", "payment_success", "payment_failure"]


def test_br9_reference_id_traceability(client):
    customer = create_customer(client)
    plan = create_plan(client, price=500.0)
    sub = create_subscription(client, customer["id"], plan["id"]).json()
    invoice = generate_invoice(client, sub["id"]).json()

    record_payment(client, invoice["id"], amount=500.0, status="success",
                   provider_reference="EXT_TXN_XYZ")

    ledger = client.get(f"/ledger/customer/{customer['id']}").json()
    payment_entry = next(e for e in ledger if e["event_type"] == "payment_success")
    assert payment_entry["reference_id"] == "EXT_TXN_XYZ"
