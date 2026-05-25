import pytest
from fastapi.testclient import TestClient
from src.api.main import app
from src.database.connection import get_db
from src.database.models import Customer, Product, Order

@pytest.fixture
def client(db_session):
    """Provides a TestClient overriding the database dependency to use the SQLite test session."""
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()

def test_api_read_root(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "HEALTHY"

def test_api_create_customer(client):
    payload = {
        "customer_uuid": "CUST-API-1",
        "name": "Jane API",
        "email": "jane.api@example.com",
        "region": "South America"
    }
    
    response = client.post("/customers", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["customer_uuid"] == "CUST-API-1"
    assert "id" in data

def test_api_list_customers(client, db_session):
    # Seed data
    cust = Customer(customer_uuid="CUST-API-2", name="Seed Name", email="seed@seed.com", region="Europe")
    db_session.add(cust)
    db_session.flush()

    response = client.get("/customers")
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1
    assert any(c["customer_uuid"] == "CUST-API-2" for c in data)

def test_api_get_customer_not_found(client):
    response = client.get("/customers/CUST-NOT-EXIST")
    assert response.status_code == 404
    assert response.json()["detail"] == "Customer not found"

def test_api_create_product(client):
    payload = {
        "sku": "PROD-API-1",
        "name": "API Laptop",
        "category": "Electronics",
        "price": 1199.99,
        "stock_quantity": 30
    }
    response = client.post("/products", json=payload)
    assert response.status_code == 201
    assert response.json()["sku"] == "PROD-API-1"

def test_api_analytics_kpis(client, db_session):
    # Seed minimal DB data to allow KPI aggregation
    cust = Customer(customer_uuid="CUST-KPI", name="K", email="k@k.com", region="Asia")
    db_session.add(cust)
    db_session.flush()

    prod = Product(sku="PROD-KPI", name="P", category="Electronics", price=100.0, stock_quantity=10)
    db_session.add(prod)
    db_session.flush()

    order = Order(
        order_uuid="ORD-KPI",
        customer_id=cust.id,
        order_date=pytest.importorskip("pandas").to_datetime("2026-05-15 12:00:00"),
        total_amount=100.0,
        currency="USD",
        exchange_rate_to_usd=1.0,
        status="COMPLETED",
        payment_method="PAYPAL"
    )
    db_session.add(order)
    db_session.flush()

    response = client.get("/analytics/kpis")
    assert response.status_code == 200
    data = response.json()
    assert data["total_revenue_usd"] == 100.0
    assert data["total_orders"] == 1
    assert data["active_customers"] == 1
