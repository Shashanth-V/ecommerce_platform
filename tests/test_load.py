import pytest
import pandas as pd
from sqlalchemy.exc import IntegrityError
from src.database.models import Customer, Product, Order, OrderItem
from src.database.repository import CustomerRepository, ProductRepository
from src.etl.load import DataLoader

def test_load_customers_and_products(db_session):
    loader = DataLoader(db_session)
    
    customers_df = pd.DataFrame([
        {"customer_uuid": "CUST-T1", "name": "Test Cust", "email": "test@test.com", "region": "North America"}
    ])
    products_df = pd.DataFrame([
        {"sku": "PROD-T1", "name": "Test Prod", "category": "Test Cat", "price": 9.99, "stock_quantity": 10}
    ])
    
    loader.load_customers(customers_df)
    loader.load_products(products_df)
    db_session.flush()
    
    cust = db_session.query(Customer).filter_by(customer_uuid="CUST-T1").first()
    prod = db_session.query(Product).filter_by(sku="PROD-T1").first()
    
    assert cust is not None
    assert cust.name == "Test Cust"
    assert prod is not None
    assert prod.price == 9.99

def test_transactional_integrity_rollback(db_session, test_db_manager):
    """
    Verifies that a session-wide rollback is triggered when a database integrity constraint is violated.
    """
    # 1. Start operations inside a session scope
    try:
        with test_db_manager.session_scope() as session:
            # Add a valid customer
            cust = Customer(customer_uuid="CUST-ROLLBACK", name="Temp", email="temp@temp.com", region="Asia")
            session.add(cust)
            session.flush()
            
            # Intentionally cause a foreign key constraint violation:
            # Create an order with an invalid customer_id (e.g. id=999999 which does not exist)
            invalid_order = Order(
                order_uuid="ORD-FAIL",
                customer_id=999999, # FK violation!
                order_date=pd.to_datetime("2026-05-15 12:00:00"),
                total_amount=100.0,
                currency="USD",
                exchange_rate_to_usd=1.0,
                status="COMPLETED",
                payment_method="CREDIT_CARD"
            )
            session.add(invalid_order)
            # When session tries to commit, it will throw an IntegrityError due to FK constraint
    except Exception as e:
        # Expected exception
        pass

    # 2. Check that the valid customer was rolled back and is NOT present in the database
    # Open a fresh session to confirm database state
    with test_db_manager.session_scope() as check_session:
        cust_check = check_session.query(Customer).filter_by(customer_uuid="CUST-ROLLBACK").first()
        assert cust_check is None, "Customer should have been rolled back due to order FK violation"
