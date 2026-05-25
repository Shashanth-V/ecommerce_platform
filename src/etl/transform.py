import json
import re
import pandas as pd
from typing import Dict, Any, List, Tuple
from src.utils.logging_config import logger
from src.utils.validation import CustomerRawSchema, ProductRawSchema, OrderRawSchema, OrderItemRawSchema

class DataTransformer:
    """ETL Transform Phase: Cleans, deduplicates, normalizes currency/dates, and validates business rules."""

    def __init__(self):
        pass

    def transform_customers(self, df: pd.DataFrame) -> pd.DataFrame:
        """Cleans and validates customer records."""
        logger.info("Transforming customers...")
        if df.empty:
            logger.warning("Empty customers dataframe passed to transform")
            return df

        valid_rows = []
        rejected_count = 0

        # Remove duplicate rows entirely
        df = df.drop_duplicates(subset=["customer_uuid"])

        for idx, row in df.iterrows():
            try:
                # Row validation via Pydantic
                cust = CustomerRawSchema(
                    customer_uuid=str(row["customer_uuid"]).strip(),
                    name=str(row["name"]).strip(),
                    email=str(row["email"]).strip().lower(),
                    region=str(row["region"]).strip()
                )
                valid_rows.append(cust.dict())
            except Exception as e:
                logger.warning(f"Rejecting customer record due to validation error: {e}. Row data: {row.to_dict()}")
                rejected_count += 1

        transformed_df = pd.DataFrame(valid_rows)
        
        # Additional validation: deduplicate emails
        if not transformed_df.empty:
            before_len = len(transformed_df)
            transformed_df = transformed_df.drop_duplicates(subset=["email"])
            rejected_count += (before_len - len(transformed_df))

        logger.info(f"Customer transformation finished. Valid: {len(transformed_df)}, Rejected: {rejected_count}")
        return transformed_df

    def transform_products(self, df: pd.DataFrame) -> pd.DataFrame:
        """Cleans and validates product records."""
        logger.info("Transforming products...")
        if df.empty:
            logger.warning("Empty products dataframe passed to transform")
            return df

        valid_rows = []
        rejected_count = 0

        # Deduplicate on SKU
        df = df.drop_duplicates(subset=["sku"])

        for idx, row in df.iterrows():
            try:
                # Row validation via Pydantic
                prod = ProductRawSchema(
                    sku=str(row["sku"]).strip().upper(),
                    name=str(row["name"]).strip(),
                    category=str(row["category"]).strip(),
                    price=float(row["price"]),
                    stock_quantity=int(row["stock_quantity"])
                )
                valid_rows.append(prod.dict())
            except Exception as e:
                logger.warning(f"Rejecting product record due to validation error: {e}. Row data: {row.to_dict()}")
                rejected_count += 1

        transformed_df = pd.DataFrame(valid_rows)
        logger.info(f"Product transformation finished. Valid: {len(transformed_df)}, Rejected: {rejected_count}")
        return transformed_df

    def transform_orders(
        self, orders_df: pd.DataFrame, customers_df: pd.DataFrame, products_df: pd.DataFrame, exchange_rates: Dict[str, float]
    ) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """
        Cleans and validates orders and order items.
        Standardizes currencies using exchange rates and associates foreign keys.
        
        Returns:
            Tuple[orders_clean_df, order_items_clean_df]
        """
        logger.info("Transforming orders and decomposing order items...")
        if orders_df.empty:
            logger.warning("Empty orders dataframe passed to transform")
            return pd.DataFrame(), pd.DataFrame()

        valid_orders = []
        valid_items = []
        rejected_count = 0

        # Create lookup sets for validation
        valid_customer_uuids = set(customers_df["customer_uuid"]) if not customers_df.empty else set()
        valid_product_skus = set(products_df["sku"]) if not products_df.empty else set()

        # Deduplicate orders on UUID
        orders_df = orders_df.drop_duplicates(subset=["order_uuid"])

        for idx, row in orders_df.iterrows():
            try:
                # Validate customer exists
                cust_uuid = str(row["customer_uuid"]).strip()
                if cust_uuid not in valid_customer_uuids:
                    raise ValueError(f"Referenced Customer UUID '{cust_uuid}' does not exist in transformed customers")

                # Validate date format and parse
                date_str = str(row["order_date"]).strip()
                try:
                    order_datetime = pd.to_datetime(date_str)
                    formatted_date = order_datetime.strftime("%Y-%m-%d %H:%M:%S")
                except Exception:
                    raise ValueError(f"Invalid date format: {date_str}")

                # Validate exchange rate
                currency = str(row["currency"]).strip().upper()
                exchange_rate = exchange_rates.get(currency)
                if exchange_rate is None:
                    raise ValueError(f"Unsupported/unknown currency: {currency}")

                # Parse items JSON and validate each item
                items_str = row["items"]
                try:
                    items_list = json.loads(items_str) if isinstance(items_str, str) else items_str
                    if not isinstance(items_list, list):
                        raise ValueError("Items must be a JSON array of items")
                except Exception:
                    raise ValueError(f"Malformed items JSON format: {items_str}")

                validated_items = []
                order_total_original = 0.0

                for item in items_list:
                    sku = str(item.get("sku", "")).strip().upper()
                    if sku not in valid_product_skus:
                        raise ValueError(f"Referenced Product SKU '{sku}' does not exist in transformed products")

                    qty = int(item.get("quantity", 0))
                    price = float(item.get("unit_price", 0.0))

                    # Row validation via Pydantic
                    validated_item = OrderItemRawSchema(sku=sku, quantity=qty, unit_price=price)
                    validated_items.append(validated_item)
                    order_total_original += qty * price

                # Re-calculate and standardize total amounts in USD
                # Rate represents how many currency units per 1 USD (e.g. 0.92 EUR/USD)
                # So to convert EUR to USD: amount_in_usd = amount_in_eur / rate
                exchange_rate_to_usd = float(exchange_rate)
                total_amount_usd = order_total_original / exchange_rate_to_usd

                # Main order schema validation
                order_schema = OrderRawSchema(
                    order_uuid=str(row["order_uuid"]).strip(),
                    customer_uuid=cust_uuid,
                    order_date=formatted_date,
                    items=[it.dict() for it in validated_items],
                    currency=currency,
                    status=str(row["status"]).strip().upper(),
                    payment_method=str(row["payment_method"]).strip().upper()
                )

                # Append validated order
                valid_orders.append({
                    "order_uuid": order_schema.order_uuid,
                    "customer_uuid": order_schema.customer_uuid,
                    "order_date": order_schema.order_date,
                    "total_amount": round(total_amount_usd, 2),
                    "currency": order_schema.currency,
                    "exchange_rate_to_usd": round(exchange_rate_to_usd, 6),
                    "status": order_schema.status,
                    "payment_method": order_schema.payment_method
                })

                # Append items with parent association
                for it in validated_items:
                    valid_items.append({
                        "order_uuid": order_schema.order_uuid,
                        "product_sku": it.sku,
                        "quantity": it.quantity,
                        "unit_price": round(it.unit_price / exchange_rate_to_usd, 2),
                        "total_price": round((it.quantity * it.unit_price) / exchange_rate_to_usd, 2)
                    })

            except Exception as e:
                logger.warning(f"Rejecting order record due to validation error: {e}. Row: {row.get('order_uuid', idx)}")
                rejected_count += 1

        orders_clean_df = pd.DataFrame(valid_orders)
        order_items_clean_df = pd.DataFrame(valid_items)

        logger.info(f"Orders transformation completed. Valid: {len(orders_clean_df)}, Rejected: {rejected_count}")
        return orders_clean_df, order_items_clean_df
