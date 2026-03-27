# Customer Data Pipeline

A three-service data pipeline using Flask, FastAPI, and PostgreSQL with Docker Compose.

```
Flask (5000) → FastAPI (8000) → PostgreSQL (5432)
```

---

## Prerequisites

* Docker Desktop (running)
* docker-compose v2+
* Python 3.11 
* Git
---

## Project Structure

```
project-root/
├── docker-compose.yml
├── README.md
├── mock-server/
│   ├── app.py
│   ├── data/customers.json
│   ├── Dockerfile
│   └── requirements.txt
└── pipeline-service/
    ├── main.py
    ├── database.py
    ├── models/customer.py
    ├── services/ingestion.py
    ├── Dockerfile
    └── requirements.txt
```

---

## Run

```bash
docker-compose up -d --build
```

---

## Test

### Flask

```bash
curl http://localhost:5000/api/customers?page=1&limit=5
```

### Ingest

```bash
curl -X POST http://localhost:8000/api/ingest
```

### FastAPI

```bash
curl http://localhost:8000/api/customers?page=1&limit=5
curl http://localhost:8000/api/customers/CUST-001
```

Docs:

```
http://localhost:8000/docs
```

---

## API Summary

### Flask (5000)

* GET /api/health
* GET /api/customers?page=&limit=
* GET /api/customers/{id}

### FastAPI (8000)

* GET /api/health
* POST /api/ingest
* GET /api/customers?page=&limit=
* GET /api/customers/{id}

---

## Response Format

```json
{
  "data": [...],
  "total": 20,
  "page": 1,
  "limit": 10
}
```

---

## Notes

* Ingestion uses PostgreSQL upsert 
* Pagination handled automatically
* Flask loads data from JSON file
* Services run via Docker Compose

---

## Stop

```bash
docker-compose down
```
