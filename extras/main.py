import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from database import get_db, init_db
from models.customer import Customer
from services.ingestion import run_ingestion

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize the database tables on startup."""
    logger.info("Initializing database tables...")
    init_db()
    logger.info("Database ready.")
    yield


app = FastAPI(
    title="Customer Data Pipeline",
    description="FastAPI service that ingests customer data from the mock server into PostgreSQL.",
    version="1.0.0",
    lifespan=lifespan,
)


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------

@app.get("/api/health")
def health():
    return {"status": "healthy", "service": "pipeline-service"}


# ---------------------------------------------------------------------------
# Ingest
# ---------------------------------------------------------------------------

@app.post("/api/ingest")
def ingest(db: Session = Depends(get_db)):
    """
    Fetch all customers from the Flask mock server (handling pagination
    automatically) and upsert them into PostgreSQL.
    """
    try:
        result = run_ingestion(db)
        return result
    except Exception as exc:
        logger.exception("Ingestion failed")
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {str(exc)}")


# ---------------------------------------------------------------------------
# Customers list
# ---------------------------------------------------------------------------

@app.get("/api/customers")
def list_customers(
    page: int = Query(1, ge=1, description="Page number (1-indexed)"),
    limit: int = Query(10, ge=1, le=100, description="Records per page"),
    db: Session = Depends(get_db),
):
    """Return paginated customer records from the database."""
    total = db.query(Customer).count()
    offset = (page - 1) * limit
    customers = (
        db.query(Customer)
        .order_by(Customer.customer_id)
        .offset(offset)
        .limit(limit)
        .all()
    )

    return {
        "data": [c.to_dict() for c in customers],
        "total": total,
        "page": page,
        "limit": limit,
        "pages": (total + limit - 1) // limit if total else 0,
    }


# ---------------------------------------------------------------------------
# Single customer
# ---------------------------------------------------------------------------

@app.get("/api/customers/{customer_id}")
def get_customer(customer_id: str, db: Session = Depends(get_db)):
    """Return a single customer by ID, or 404 if not found."""
    customer = db.query(Customer).filter(Customer.customer_id == customer_id).first()
    if customer is None:
        raise HTTPException(status_code=404, detail="Customer not found")
    return {"data": customer.to_dict()}
