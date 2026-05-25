# 📊 E-Commerce ETL & Analytics Platform

A modular, test-driven data engineering and backend platform that automates the ingestion, transformation, and analysis of multi-format e-commerce transactions. 

The system extracts raw customer and order data from CSVs and product data from JSON, normalizes currencies using a live exchange rate API, validates schemas via Pydantic, transactionally loads records into a relational database using SQLAlchemy, and exposes cleaned datasets through a FastAPI REST gateway and an interactive Streamlit dashboard.

---

## 🚀 Key Features

* **Schema Validation & Integrity**: Pydantic schemas enforce type safety and reject malformed records before they touch the database.
* **Resilient Ingestion**: Parses multiple CSV and JSON files, handling missing fields, parsing errors, and structural anomalies gracefully.
* **Currency Normalization**: Fetches live exchange rates (from an external API) with an exponential backoff retry client to standardize all financial metrics to USD.
* **Atomic DB Transactions**: Implements the Repository Pattern with SQLAlchemy. Writes are wrapped in database transaction scopes, ensuring a full rollback if any record violates referential constraints.
* **Asynchronous REST Gateway**: FastAPI provides paginated and filterable endpoints for customers, products, and sales logs with auto-generated OpenAPI/Swagger documentation.
* **Visual Cockpit**: A premium Streamlit dashboard visualizing daily order trends, regional market shares, best-selling product lists, and customer retention metrics.
* **Test-Driven Design**: A robust Pytest suite containing 16 unit and integration tests verifying clean transformations and transactional integrity.

---

## 📐 System Architecture Workflow

```
[ Ingestion Sources ] ──> [ ETL Engine (Extract/Transform) ] ──> [ Database Layer ]
     Customers (CSV)           Schema Validation (Pydantic)           SQLAlchemy ORM
     Orders (CSV)              Currency Normalization (Live API)      PostgreSQL/SQLite
     Products (JSON)           Deduplication & Data Cleansing         Transaction Rollback
                                                                               │
                                                                               ▼
[ Streamlit Dashboard ] <────── (HTTP REST API / Direct DB) ──────> [ FastAPI REST Gateway ]
  Visual KPIs & Charts                                                OpenAPI/Swagger Docs
```

---

## 💻 Tech Stack

| Component | Technology | Role |
| :--- | :--- | :--- |
| **Core Language** | Python 3.11+ | Core programming and data pipelines |
| **Data processing** | Pandas | Vectorized transformations, cleansing, and parsing |
| **Database ORM** | SQLAlchemy 2.0 | Declarative relational modeling and transaction scopes |
| **Storage Engine** | PostgreSQL / SQLite | Normalized storage, cascading FKs, indices, and checks |
| **API Framework** | FastAPI | High-performance asynchronous REST routes |
| **Visual Dashboard**| Streamlit | Visual BI analytics cockpit and search utilities |
| **Validation Layer**| Pydantic v2 | Schema assertion and request/response serialization |
| **Quality Assurance**| Pytest | Comprehensive unit and integration test suite |
| **Deployment** | Docker & Docker Compose | Virtualization and multi-container orchestration |

---

## ⚙️ ETL Workflow Explanation

```
1. EXTRACT ──────────────────> 2. TRANSFORM ──────────────────> 3. LOAD
- Read customers.csv           - ISO standard dates            - Create DB connection
- Read products.json          - Remove duplicate rows         - Initialize DB tables
- Read orders.csv             - Convert currencies to USD     - Transactional load
- Fetch API exchange rates    - Validate Pydantic schemas     - Rollback on failure
```

1. **Extract**: Parses local raw datasets (`CSV` and `JSON`) using schemas defined in `config/settings.yaml`. The extraction client concurrently queries live exchange rates via a dedicated, retry-resilient HTTP client.
2. **Transform**: Cleans the dataframes using vectorized Pandas functions:
   * Deduplicates customer profiles on unique identifiers and orders on UUIDs.
   * Standardizes `order_date` fields to unified datetime formats.
   * Standardizes original values (EUR, GBP, CAD) to unified USD totals using exchange rate division.
   * Filters out bad rows (e.g. negative pricing or invalid nested product carts) and logs anomalies to `logs/etl_platform.log`.
3. **Load**: Performs transactional loading into the target database. To ensure transactional safety, dependency records (`Customers` and `Products`) are loaded first, followed by orders and order items, ensuring database-level constraints are met.

---

## 💾 Database Design Overview

A normalized **3rd Normal Form (3NF)** relational database layout designed to ensure low redundancy, fast indexed lookups, and strong referential constraints.

```mermaid
erDiagram
    CUSTOMERS {
        INT id PK
        VARCHAR customer_uuid UK "Indexed"
        VARCHAR name
        VARCHAR email UK "Indexed"
        VARCHAR region
        TIMESTAMP created_at
    }

    PRODUCTS {
        INT id PK
        VARCHAR sku UK "Indexed"
        VARCHAR name
        VARCHAR category "Indexed"
        DECIMAL price "Constraint >= 0.0"
        INT stock_quantity "Constraint >= 0"
    }

    ORDERS {
        INT id PK
        VARCHAR order_uuid UK "Indexed"
        INT customer_id FK "RESTRICT"
        TIMESTAMP order_date "Indexed"
        DECIMAL total_amount "USD"
        VARCHAR currency
        DECIMAL exchange_rate_to_usd
        VARCHAR status "COMPLETED, PENDING, CANCELLED"
        VARCHAR payment_method
    }

    ORDER_ITEMS {
        INT id PK
        INT order_id FK "CASCADE"
        INT product_id FK "RESTRICT"
        INT quantity "Constraint > 0"
        DECIMAL unit_price "USD"
        DECIMAL total_price "USD"
    }

    CUSTOMERS ||--o{ ORDERS : places
    ORDERS ||--|{ ORDER_ITEMS : contains
    PRODUCTS ||--o{ ORDER_ITEMS : ordered_in
```

---

## ⚡ API Layer Overview

Exposes operational data and business analytics using an asynchronous **FastAPI** web server.

* **Swagger/OpenAPI Integration**: Autogenerated interactive documentation is exposed at `/docs` for fast route exploration.
* **Pagination & Filtering**: Core endpoints support pagination parameters (`limit`, `offset`) and URL query parameters (e.g. filter orders by customer UUID or transaction status).
* **Middlewares**: Monitors and records request processing latency and status codes.
* **Exception Handlers**: Centralized responders map database (`SQLAlchemyError`) and validation errors (`ValueError`) into clean client-friendly JSON error packets.

---

## 📊 Analytics Dashboard Overview

The **Streamlit** dashboard provides a premium UI built with glassmorphism CSS components, Outfit typography, andPlotly graphs.

* **Double-Gated Pipeline Fallback**: Automatically attempts to fetch statistics from the FastAPI REST server. If the API is offline, the dashboard seamlessly connects directly to the SQLite storage engine, computing analytics locally.
* **KPI Metrics**: Displays live cards for Total Revenue, Active Customers count, Total Orders count, and Average Order Value (AOV).
* **Overview & Trends**: Shows interactive Plotly charts tracking daily revenue/order patterns, regional sales distributions, and monthly revenue growth.
* **Product Analytics**: Displays a performance matrix indicating top products by units sold and total revenue.
* **Customer Retention**: Computes cohort analysis calculating repeat buyer rates.
* **Transaction Explorer**: Searchable and filterable transaction table.

---

## 🔬 Testing & Validation

The test harness uses **Pytest** with an in-memory SQLite database, verifying features across all modules:

* **Unit Testing**:
  * `test_extract.py`: Verifies file-reading edge cases, schema mismatches, and API errors.
  * `test_transform.py`: Asserts correct date parsing, currency standardization maths, and bad pricing filtering.
* **Integration Testing**:
  * `test_load.py`: Asserts database insertions and verifies **transactional integrity rollback** under simulated FK constraints by enabling `PRAGMA foreign_keys = ON;`.
  * `test_api.py`: Validates FastAPI routing responses, CRUD controllers, and aggregation payloads.

Run the test suite using:
```bash
python -m pytest
```

---

## 📂 Project Folder Structure

```
ecommerce_platform/
├── config/
│   ├── config.py                 # Configuration loader using Pydantic Settings
│   └── settings.yaml             # ETL schemas and logging parameters
├── data/
│   └── raw/                      # Raw customer, order, and product source data
├── src/
│   ├── api/                      # REST Web Service Layer
│   │   ├── routes/               # API endpoints (customers, products, orders, analytics)
│   │   ├── schemas/              # Pydantic serialization models
│   │   └── main.py               # FastAPI gateway entrypoint
│   ├── database/                 # Storage Access Engine
│   │   ├── connection.py         # DB connection pool, session scope, SQLite FK pragma
│   │   ├── models.py             # Declarative SQLAlchemy models (3NF)
│   │   └── repository.py         # Generic & entity repository pattern
│   ├── dashboard/                # Analytics UI
│   │   └── app.py                # Streamlit UI with Plotly charts and API fallback
│   ├── etl/                      # Data Processing Core
│   │   ├── extract.py            # Ingestion logic and retry API client
│   │   ├── transform.py          # Data cleansing and currency conversions
│   │   ├── load.py               # Database persister and conflict handling
│   │   └── pipeline.py           # ETL lifecycle orchestrator
│   ├── services/                 # Business Intelligence Layer
│   │   └── analytics_service.py  # KPI and cohort aggregation queries
│   └── utils/
│       ├── logging_config.py     # Centralized logging configuration
│       ├── validation.py         # Pydantic schemas for raw row validation
│       └── generate_sample_data.py # Mock raw dataset generator
├── tests/                        # Automated Pytest suite
│   ├── conftest.py               # SQLite in-memory DB and fixture setup
│   └── test_*.py                 # Unit & integration tests
├── Dockerfile                    # Image packaging configuration
├── docker-compose.yml            # Multi-container service definitions
├── requirements.txt              # Project library dependencies
└── run_pipeline.py               # CLI orchestrator runner
```

---

## ⚙️ Local Setup Instructions

### Prerequisites
* Python 3.11+
* Local PostgreSQL instance (or SQLite fallback)

### Step 1: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 2: Configure Environment
Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```
To run entirely local without PostgreSQL, edit `.env` and set `DB_URL` to SQLite:
```env
DB_URL=sqlite:///D:/ecommerce_platform/ecommerce.db
```

### Step 3: Seed Raw Data & Run ETL
Generate mock datasets and execute the ETL pipeline:
```bash
python src/utils/generate_sample_data.py
python run_pipeline.py
```

### Step 4: Boot API & Dashboard Services
Start the FastAPI server:
```bash
uvicorn src.api.main:app --port 8000
```
In a new terminal window, start the Streamlit UI cockpit:
```bash
streamlit run src/dashboard/app.py
```

---

## 🐳 Docker Setup

Launch all three services (PostgreSQL, FastAPI API, and Streamlit Dashboard) in a closed virtual network with one command:

```bash
docker-compose up --build
```
* **Streamlit dashboard**: `http://localhost:8501`
* **FastAPI Backend Swagger**: `http://localhost:8000/docs`

---

## 🛰️ Sample API Endpoints

### Customers CRUD
* `POST /customers` - Create customer record.
* `GET /customers` - Paginated customer lists (`/customers?limit=100&offset=0`).
* `GET /customers/{customer_uuid}` - Get specific customer.

### Products CRUD
* `POST /products` - Create product record.
* `GET /products` - Paginated product lists.
* `GET /products/{sku}` - Get specific product.

### Analytics Reports
* `GET /analytics/kpis` - Total revenue USD, orders, active customers, AOV.
* `GET /analytics/monthly-revenue` - Monthly revenue reports.
* `GET /analytics/regional-sales` - Sales percentages mapped by buyer region.
* `GET /analytics/top-products` - Top selling products list.
* `GET /analytics/customer-retention` - Cohort repeat customer rates.
* `GET /analytics/order-trends` - Daily sales trends logs.

---

## 🔮 Future Improvements (Scale Scope)

To scale the platform to process **Terabytes** of real-time transactions under enterprise conditions:

* **Ingestion Layer (Apache Kafka)**: Use Kafka as an event broker stream to buffer heavy concurrent user clickstreams and purchases.
* **Distributed Compute (Apache Spark)**: Replace Pandas with **PySpark** running on a distributed cluster to transform gigabytes of transactional data concurrently.
* **Pipeline Orchestration (Apache Airflow)**: Schedule the ETL orchestrator inside an Airflow DAG to handle automatic retries, task dependencies, SLAs, and pipeline backfills.
* **Cloud Storage (AWS S3 & Snowflake)**: Load clean Parquet files onto AWS S3 object storage and query them using an enterprise data warehouse like **Snowflake** or **Redshift** to keep operational databases dedicated to API workloads.

---

## 🧠 Key Engineering Concepts Demonstrated

1. **Transactional Safety (ACID)**: Using SQLAlchemy context sessions to ensure absolute transactional atomicity and rollback safety during data loads.
2. **Data Pipeline Architecture**: Standardizing ETL modules to decouple ingestion (extract), processing (transform), and ingestion loading.
3. **Repository Pattern Separation**: Using database repositories to separate the operational storage engine logic from higher-level services.
4. **Resilient Network Policies**: Integrating rate-limiting awareness and exponential backoff retry algorithms when querying public API gateways.
5. **Robust Quality Assurance**: Mocking dependency injection and implementing isolated in-memory testing targets.
