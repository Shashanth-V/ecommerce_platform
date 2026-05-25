import pandas as pd
from sqlalchemy.orm import Session
from src.database.repository import CustomerRepository, ProductRepository, OrderRepository
from src.database.models import Order, OrderItem
from src.utils.logging_config import logger

class DataLoader:
    """ETL Load Phase: Persists and upserts clean records into the database with transactions."""

    def __init__(self, session: Session):
        self.session = session
        self.cust_repo = CustomerRepository(session)
        self.prod_repo = ProductRepository(session)
        self.order_repo = OrderRepository(session)

    def load_customers(self, df: pd.DataFrame) -> None:
        """Upserts customer records."""
        logger.info(f"Loading {len(df)} customers into database...")
        for _, row in df.iterrows():
            cust_dict = row.to_dict()
            self.cust_repo.upsert(cust_dict)
        logger.info("Customers successfully loaded")

    def load_products(self, df: pd.DataFrame) -> None:
        """Upserts product records."""
        logger.info(f"Loading {len(df)} products into database...")
        for _, row in df.iterrows():
            prod_dict = row.to_dict()
            self.prod_repo.upsert(prod_dict)
        logger.info("Products successfully loaded")

    def load_orders(self, orders_df: pd.DataFrame, items_df: pd.DataFrame) -> None:
        """
        Loads orders and order items into database.
        Includes automatic lookup of customer/product primary keys.
        """
        logger.info(f"Loading {len(orders_df)} orders into database...")

        for _, order_row in orders_df.iterrows():
            # Check if order already exists to ensure idempotency
            existing_order = self.order_repo.get_by_uuid(order_row["order_uuid"])
            if existing_order:
                # If order exists, we can delete existing order items and rebuild or skip
                # Since orders are immutable transactions, deleting and rebuilding items is extremely safe
                self.session.delete(existing_order)
                self.session.flush()

            # Find customer record
            cust_uuid = order_row["customer_uuid"]
            cust_record = self.cust_repo.get_by_uuid(cust_uuid)
            if not cust_record:
                logger.error(f"Cannot load order {order_row['order_uuid']}: Customer {cust_uuid} not found in DB")
                continue

            # Create Order object
            db_order = Order(
                order_uuid=order_row["order_uuid"],
                customer_id=cust_record.id,
                order_date=pd.to_datetime(order_row["order_date"]),
                total_amount=float(order_row["total_amount"]),
                currency=order_row["currency"],
                exchange_rate_to_usd=float(order_row["exchange_rate_to_usd"]),
                status=order_row["status"],
                payment_method=order_row["payment_method"]
            )
            self.session.add(db_order)
            self.session.flush() # populated DB primary key id

            # Filter and create items for this order
            order_items = items_df[items_df["order_uuid"] == order_row["order_uuid"]]
            for _, item_row in order_items.iterrows():
                sku = item_row["product_sku"]
                prod_record = self.prod_repo.get_by_sku(sku)
                if not prod_record:
                    logger.error(f"Cannot load order item for {order_row['order_uuid']}: SKU {sku} not found in DB")
                    continue

                db_item = OrderItem(
                    order_id=db_order.id,
                    product_id=prod_record.id,
                    quantity=int(item_row["quantity"]),
                    unit_price=float(item_row["unit_price"]),
                    total_price=float(item_row["total_price"])
                )
                self.session.add(db_item)

        logger.info("Orders and OrderItems successfully loaded")
