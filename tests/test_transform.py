import pytest
import pandas as pd
from src.etl.transform import DataTransformer

@pytest.fixture
def transformer():
    return DataTransformer()

def test_transform_customers_deduplication(transformer):
    raw_df = pd.DataFrame([
        {"customer_uuid": "CUST-001", "name": "Alice", "email": "alice@example.com", "region": "North America"},
        {"customer_uuid": "CUST-001", "name": "Alice Duplicate", "email": "alice@example.com", "region": "North America"}, # Duplicate UUID
        {"customer_uuid": "CUST-002", "name": "Bob", "email": "alice@example.com", "region": "Europe"}, # Duplicate Email
    ])
    
    clean_df = transformer.transform_customers(raw_df)
    # Deduplication should drop the duplicates, leaving only 1 record
    assert len(clean_df) == 1
    assert clean_df.iloc[0]["customer_uuid"] == "CUST-001"

def test_transform_products_validation(transformer):
    raw_df = pd.DataFrame([
        {"sku": "PROD-1", "name": "Item A", "category": "Electronics", "price": 10.0, "stock_quantity": 5},
        {"sku": "PROD-2", "name": "Item B", "category": "Electronics", "price": -5.0, "stock_quantity": 10}, # Negative price
        {"sku": "PROD-3", "name": "Item C", "category": "Electronics", "price": 12.0, "stock_quantity": -1}, # Negative stock
    ])
    
    clean_df = transformer.transform_products(raw_df)
    # The negative price and stock rows should be rejected, leaving only 1 row
    assert len(clean_df) == 1
    assert clean_df.iloc[0]["sku"] == "PROD-1"

def test_transform_orders_currency_and_items(transformer):
    customers_df = pd.DataFrame([{"customer_uuid": "CUST-001", "name": "Alice", "email": "alice@example.com", "region": "Europe"}])
    products_df = pd.DataFrame([{"sku": "PROD-LAP", "name": "Laptop", "category": "Tech", "price": 1000.0, "stock_quantity": 10}])
    
    orders_df = pd.DataFrame([
        {
            "order_uuid": "ORD-100",
            "customer_uuid": "CUST-001",
            "order_date": "2026-05-15 14:30:00",
            "items": '[{"sku": "PROD-LAP", "quantity": 2, "unit_price": 900.0}]',
            "currency": "EUR",
            "status": "COMPLETED",
            "payment_method": "CREDIT_CARD"
        }
    ])
    
    # 1 EUR = 0.90 USD relative scale (EUR: 0.90 relative exchange rate scale)
    # If 1 USD = 0.92 EUR, the rate is 0.92
    exchange_rates = {"EUR": 0.92, "USD": 1.0}
    
    orders_clean, items_clean = transformer.transform_orders(orders_df, customers_df, products_df, exchange_rates)
    
    assert len(orders_clean) == 1
    assert len(items_clean) == 1
    
    # Total amount original = 1800 EUR. Converted to USD = 1800 / 0.92 = 1956.52
    assert orders_clean.iloc[0]["total_amount"] == 1956.52
    assert orders_clean.iloc[0]["currency"] == "EUR"
    assert orders_clean.iloc[0]["exchange_rate_to_usd"] == 0.92
    
    # Check item calculations
    assert items_clean.iloc[0]["product_sku"] == "PROD-LAP"
    assert items_clean.iloc[0]["quantity"] == 2
    assert items_clean.iloc[0]["unit_price"] == 978.26 # 900 / 0.92
