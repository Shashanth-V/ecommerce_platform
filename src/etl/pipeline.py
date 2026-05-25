import os
from typing import Dict, Any
from src.utils.logging_config import logger
from src.database.connection import db_manager
from src.etl.extract import DataExtractor
from src.etl.transform import DataTransformer
from src.etl.load import DataLoader

class ETLPipeline:
    """Orchestrator class that structures the E-T-L pipeline execution."""

    def __init__(self, raw_data_dir: str):
        self.raw_data_dir = raw_data_dir
        self.extractor = DataExtractor(self.raw_data_dir)
        self.transformer = DataTransformer()

    def run(self) -> Dict[str, Any]:
        """Executes the complete ETL lifecycle."""
        logger.info("=========================================")
        logger.info("Starting E-Commerce ETL Pipeline Run...")
        logger.info("=========================================")

        try:
            # 1. EXTRACT
            customers_raw = self.extractor.extract_customers("customers.csv")
            products_raw = self.extractor.extract_products("products.json")
            orders_raw = self.extractor.extract_orders("orders.csv")
            exchange_rates = self.extractor.fetch_exchange_rates()

            # 2. TRANSFORM
            customers_clean = self.transformer.transform_customers(customers_raw)
            products_clean = self.transformer.transform_products(products_raw)
            orders_clean, order_items_clean = self.transformer.transform_orders(
                orders_raw, customers_clean, products_clean, exchange_rates
            )

            # 3. SCHEMA INITIALIZATION
            db_manager.init_database()

            # 4. LOAD
            # Perform load within session scope (Auto-commits on success, rollback on exception)
            with db_manager.session_scope() as session:
                loader = DataLoader(session)
                
                # Load dependencies first
                loader.load_customers(customers_clean)
                loader.load_products(products_clean)
                
                # Load orders and order items
                loader.load_orders(orders_clean, order_items_clean)

            logger.info("=========================================")
            logger.info("ETL Pipeline Completed Successfully!")
            logger.info("=========================================")
            
            return {
                "status": "SUCCESS",
                "records_loaded": {
                    "customers": len(customers_clean),
                    "products": len(products_clean),
                    "orders": len(orders_clean),
                    "order_items": len(order_items_clean)
                }
            }

        except Exception as e:
            logger.error("=========================================")
            logger.critical(f"ETL Pipeline Failed: {e}", exc_info=True)
            logger.error("=========================================")
            return {
                "status": "FAILED",
                "error": str(e)
            }
