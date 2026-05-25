import os
import json
import pandas as pd
from typing import Dict, Any, Optional
from src.utils.logging_config import logger
from src.utils.api_client import APIClient
from src.config.config import app_settings, yaml_settings

class DataExtractor:
    """ETL Extract Phase: Reads files (CSV/JSON) and fetches external exchange rate API data."""

    def __init__(self, raw_data_dir: str):
        self.raw_data_dir = raw_data_dir
        self.api_client = APIClient(base_url=app_settings.EXCHANGE_RATE_API_URL)

    def extract_customers(self, filename: str = "customers.csv") -> pd.DataFrame:
        """Reads customers data from a CSV file."""
        file_path = os.path.join(self.raw_data_dir, filename)
        logger.info(f"Extracting customers from {file_path}")

        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Customers file not found at {file_path}")

        try:
            # Read CSV
            df = pd.read_csv(file_path)
            
            # Validate columns
            required_cols = yaml_settings.get("etl", {}).get("schemas", {}).get("customers", {}).get("required_columns", [])
            self._validate_dataframe_schema(df, required_cols, "Customers")
            
            logger.info(f"Successfully extracted {len(df)} customer records")
            return df
        except Exception as e:
            logger.error(f"Error extracting customers from {filename}: {e}")
            raise e

    def extract_products(self, filename: str = "products.json") -> pd.DataFrame:
        """Reads products data from a JSON file."""
        file_path = os.path.join(self.raw_data_dir, filename)
        logger.info(f"Extracting products from {file_path}")

        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Products file not found at {file_path}")

        try:
            # Read JSON
            with open(file_path, "r") as f:
                data = json.load(f)

            df = pd.DataFrame(data)
            
            # Validate columns
            required_cols = yaml_settings.get("etl", {}).get("schemas", {}).get("products", {}).get("required_columns", [])
            self._validate_dataframe_schema(df, required_cols, "Products")

            logger.info(f"Successfully extracted {len(df)} product records")
            return df
        except Exception as e:
            logger.error(f"Error extracting products from {filename}: {e}")
            raise e

    def extract_orders(self, filename: str = "orders.csv") -> pd.DataFrame:
        """Reads orders data from a CSV file."""
        file_path = os.path.join(self.raw_data_dir, filename)
        logger.info(f"Extracting orders from {file_path}")

        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Orders file not found at {file_path}")

        try:
            # Read CSV with a custom parser or handle nested elements
            df = pd.read_csv(file_path)
            
            # Validate columns
            required_cols = yaml_settings.get("etl", {}).get("schemas", {}).get("orders", {}).get("required_columns", [])
            self._validate_dataframe_schema(df, required_cols, "Orders")

            logger.info(f"Successfully extracted {len(df)} order records")
            return df
        except Exception as e:
            logger.error(f"Error extracting orders from {filename}: {e}")
            raise e

    def fetch_exchange_rates(self) -> Dict[str, float]:
        """Fetches exchange rates from a public API, with fallback static rates on failure."""
        logger.info("Fetching currency exchange rates...")
        fallback_rates = {"USD": 1.0, "EUR": 0.92, "GBP": 0.79, "CAD": 1.36, "AUD": 1.51}
        
        try:
            data = self.api_client.get()
            rates = data.get("rates", {})
            if "USD" not in rates:
                # API did not return USD relative rates
                rates["USD"] = 1.0
            
            logger.info("Successfully fetched live exchange rates")
            return rates
        except Exception as e:
            logger.warning(f"Failed to fetch live exchange rates: {e}. Falling back to static values.")
            return fallback_rates

    def _validate_dataframe_schema(self, df: pd.DataFrame, required_columns: list, dataset_name: str) -> None:
        """Helper to assert that a DataFrame contains the required schema."""
        missing = [col for col in required_columns if col not in df.columns]
        if missing:
            err_msg = f"Schema validation failed for {dataset_name}. Missing columns: {missing}"
            logger.error(err_msg)
            raise ValueError(err_msg)
