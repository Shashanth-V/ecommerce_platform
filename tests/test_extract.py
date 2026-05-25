import os
import pytest
import pandas as pd
from src.etl.extract import DataExtractor

@pytest.fixture
def raw_data_path():
    return os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "raw")

def test_extract_customers_success(raw_data_path):
    extractor = DataExtractor(raw_data_path)
    df = extractor.extract_customers("customers.csv")
    assert not df.empty
    assert "customer_uuid" in df.columns
    assert "name" in df.columns

def test_extract_products_success(raw_data_path):
    extractor = DataExtractor(raw_data_path)
    df = extractor.extract_products("products.json")
    assert not df.empty
    assert "sku" in df.columns
    assert "price" in df.columns

def test_fetch_exchange_rates(raw_data_path):
    extractor = DataExtractor(raw_data_path)
    rates = extractor.fetch_exchange_rates()
    assert isinstance(rates, dict)
    assert "USD" in rates
    assert rates["USD"] == 1.0

def test_extract_missing_file_raises_error(raw_data_path):
    extractor = DataExtractor(raw_data_path)
    with pytest.raises(FileNotFoundError):
        extractor.extract_customers("non_existent_file.csv")

def test_extract_schema_validation_failure(raw_data_path, tmp_path):
    # Create a malformed CSV with missing required columns
    bad_file = tmp_path / "bad_customers.csv"
    bad_df = pd.DataFrame({"some_random_column": [1, 2, 3]})
    bad_df.to_csv(bad_file, index=False)
    
    extractor = DataExtractor(str(tmp_path))
    with pytest.raises(ValueError, match="Schema validation failed"):
        extractor.extract_customers(bad_file.name)
