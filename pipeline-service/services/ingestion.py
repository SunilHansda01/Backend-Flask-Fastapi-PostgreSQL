import os
import logging
from datetime import datetime, date
from decimal import Decimal

import httpx
from sqlalchemy.orm import Session
from sqlalchemy.dialects.postgresql import insert

from models.customer import Customer

logger = logging.getLogger(__name__)

MOCK_SERVER_URL = os.getenv("MOCK_SERVER_URL", "http://mock-server:5000")
FETCH_PAGE_SIZE = 10


def _parse_customer(raw: dict) -> dict:
    """Parse and coerce raw customer dict into DB-ready dict."""
    dob = raw.get("date_of_birth")
    created_at = raw.get("created_at")

    return {
        "customer_id": raw["customer_id"],
        "first_name": raw["first_name"],
        "last_name": raw["last_name"],
        "email": raw["email"],
        "phone": raw.get("phone"),
        "address": raw.get("address"),
        "date_of_birth": date.fromisoformat(dob) if dob else None,
        "account_balance": Decimal(str(raw["account_balance"])) if raw.get("account_balance") is not None else None,
        "created_at": datetime.fromisoformat(created_at.replace("Z", "+00:00")) if created_at else None,
    }


def fetch_all_customers() -> list[dict]:
    """Fetch all customers from the Flask mock server, handling pagination automatically."""
    all_customers = []
    page = 1

    with httpx.Client(timeout=30.0) as client:
        while True:
            url = f"{MOCK_SERVER_URL}/api/customers"
            params = {"page": page, "limit": FETCH_PAGE_SIZE}
            logger.info(f"Fetching page {page} from {url}")

            response = client.get(url, params=params)
            response.raise_for_status()
            payload = response.json()

            batch = payload.get("data", [])
            all_customers.extend(batch)

            total = payload.get("total", 0)
            total_pages = payload.get("page", 1)

            logger.info(f"Fetched {len(batch)} records (page {page}/{total_pages})")

            if page >= total_pages or not batch:
                break
            page += 1
            
            
    logger.info(f"Total customers fetched: {len(all_customers)}")
    return all_customers


def upsert_customers(db: Session, customers: list[dict]) -> int:
    """Upsert customer records into PostgreSQL. Returns the count of processed records."""
    if not customers:
        return 0

    parsed = [_parse_customer(c) for c in customers]

    # Inserting in the PostgreSQL 
    stmt = insert(Customer).values(parsed)
    stmt = stmt.on_conflict_do_update(
        index_elements=["customer_id"],
        set_={
            "first_name": stmt.excluded.first_name,
            "last_name": stmt.excluded.last_name,
            "email": stmt.excluded.email,
            "phone": stmt.excluded.phone,
            "address": stmt.excluded.address,
            "date_of_birth": stmt.excluded.date_of_birth,
            "account_balance": stmt.excluded.account_balance,
            "created_at": stmt.excluded.created_at,
        },
    )

    db.execute(stmt)
    db.commit()
    return len(parsed)


def run_ingestion(db: Session) -> dict:
    """
    Full ingestion pipeline:
    1. Fetch all data from Flask mock server (auto-paginated)
    2. Upsert into PostgreSQL
    3. Return summary
    """
    customers = fetch_all_customers()
    records_processed = upsert_customers(db, customers)

    return {
        "status": "success",
        "records_processed": records_processed,
    }
