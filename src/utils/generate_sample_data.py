import os
import json
import random
import csv
from datetime import datetime, timedelta

def generate_data(target_dir: str):
    """Generates realistic sample CSV/JSON datasets for the ETL platform."""
    os.makedirs(target_dir, exist_ok=True)
    
    # 1. Customers
    customers = [
        {"customer_uuid": f"CUST-00{i}", "name": f"Customer {i}", "email": f"customer{i}@example.com", "region": random.choice(["North America", "Europe", "Asia", "South America"])}
        for i in range(1, 11)
    ]
    
    # Add a duplicate customer for transform deduplication testing
    customers.append(customers[0].copy())
    # Add a customer with duplicate email but different name
    customers.append({"customer_uuid": "CUST-011", "name": "Duplicate Email", "email": "customer2@example.com", "region": "Europe"})
    
    customers_file = os.path.join(target_dir, "customers.csv")
    with open(customers_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["customer_uuid", "name", "email", "region"])
        writer.writeheader()
        writer.writerows(customers)
    print(f"Generated {len(customers)} customers in {customers_file}")

    # 2. Products
    products = [
        {"sku": "PROD-LAP", "name": "Premium Laptop", "category": "Electronics", "price": 1200.00, "stock_quantity": 45},
        {"sku": "PROD-PHN", "name": "Smartphone X", "category": "Electronics", "price": 799.99, "stock_quantity": 120},
        {"sku": "PROD-SHR", "name": "Classic Cotton Shirt", "category": "Apparel", "price": 45.50, "stock_quantity": 300},
        {"sku": "PROD-JNS", "name": "Slim Fit Jeans", "category": "Apparel", "price": 60.00, "stock_quantity": 150},
        {"sku": "PROD-BLN", "name": "Woolen Blanket", "category": "Home", "price": 89.99, "stock_quantity": 80},
        {"sku": "PROD-CFM", "name": "Espresso Coffee Maker", "category": "Home", "price": 150.00, "stock_quantity": 25},
        {"sku": "PROD-BKB", "name": "Data Engineering Cookbook", "category": "Books", "price": 39.99, "stock_quantity": 200},
        {"sku": "PROD-BKS", "name": "System Design Handbook", "category": "Books", "price": 49.99, "stock_quantity": 180},
    ]
    products_file = os.path.join(target_dir, "products.json")
    with open(products_file, "w", encoding="utf-8") as f:
        json.dump(products, f, indent=4)
    print(f"Generated {len(products)} products in {products_file}")

    # 3. Orders
    orders = []
    base_date = datetime.now() - timedelta(days=60)
    
    # Generate 50 realistic orders
    payment_methods = ["CREDIT_CARD", "PAYPAL", "STRIPE", "BANK_TRANSFER"]
    statuses = ["COMPLETED", "COMPLETED", "COMPLETED", "PENDING", "CANCELLED"] # mostly completed
    currencies = ["USD", "EUR", "GBP", "CAD"]
    
    for i in range(1, 51):
        cust = random.choice(customers[:-2]) # avoid duplicate email ones for simplicity of links
        o_date = base_date + timedelta(days=random.randint(0, 58), hours=random.randint(0, 23))
        
        # Pick 1-3 items
        order_items = []
        num_items = random.randint(1, 3)
        chosen_prods = random.sample(products, num_items)
        for p in chosen_prods:
            qty = random.randint(1, 4)
            order_items.append({
                "sku": p["sku"],
                "quantity": qty,
                "unit_price": p["price"]
            })
            
        orders.append({
            "order_uuid": f"ORD-{1000 + i}",
            "customer_uuid": cust["customer_uuid"],
            "order_date": o_date.strftime("%Y-%m-%d %H:%M:%S"),
            "items": json.dumps(order_items),
            "currency": random.choice(currencies),
            "status": random.choice(statuses),
            "payment_method": random.choice(payment_methods)
        })

    # Add duplicate order to test transform deduplication
    orders.append(orders[0].copy())
    
    orders_file = os.path.join(target_dir, "orders.csv")
    with open(orders_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["order_uuid", "customer_uuid", "order_date", "items", "currency", "status", "payment_method"])
        writer.writeheader()
        writer.writerows(orders)
    print(f"Generated {len(orders)} orders in {orders_file}")

    # 4. Corrupted/Malformed Orders File for edge case testing
    corrupted_orders = [
        # Malformed row (missing column data / too few elements)
        {"order_uuid": "ORD-ERR1", "customer_uuid": "CUST-001", "order_date": "2026-05-15 12:00:00", "items": "malformed_json_string", "currency": "USD", "status": "COMPLETED", "payment_method": "PAYPAL"},
        # Business rule violation (negative price item)
        {"order_uuid": "ORD-ERR2", "customer_uuid": "CUST-002", "order_date": "2026-05-16 12:00:00", "items": json.dumps([{"sku": "PROD-LAP", "quantity": 1, "unit_price": -50.0}]), "currency": "USD", "status": "COMPLETED", "payment_method": "CREDIT_CARD"},
        # Inexistent customer reference
        {"order_uuid": "ORD-ERR3", "customer_uuid": "CUST-NONE", "order_date": "2026-05-17 12:00:00", "items": json.dumps([{"sku": "PROD-LAP", "quantity": 1, "unit_price": 1200.0}]), "currency": "USD", "status": "COMPLETED", "payment_method": "CREDIT_CARD"},
    ]
    corrupted_file = os.path.join(target_dir, "corrupted_orders.csv")
    with open(corrupted_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["order_uuid", "customer_uuid", "order_date", "items", "currency", "status", "payment_method"])
        writer.writeheader()
        writer.writerows(corrupted_orders)
    print(f"Generated corrupted orders file in {corrupted_file}")

if __name__ == "__main__":
    target = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "data", "raw")
    generate_data(target)
