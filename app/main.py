from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.db import engine, Base
from app.routes import customers, plans, subscriptions, invoices, payments, ledger

# Import all models so SQLAlchemy can register them before create_all
import app.models  # noqa: F401

# Create all tables on startup (for SQLite dev; in prod use Alembic migrations)
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="SubLedger API",
    description=(
        "A simplified billing backend for managing plans, customers, "
        "subscriptions, invoices, payments, and ledger events."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register all routers
app.include_router(customers.router)
app.include_router(plans.router)
app.include_router(subscriptions.router)
app.include_router(invoices.router)
app.include_router(payments.router)
app.include_router(ledger.router)


@app.get("/", tags=["Health"])
def health_check():
    return {"status": "ok", "service": "SubLedger API", "version": "1.0.0"}
