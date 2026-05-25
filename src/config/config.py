import os
import yaml
from pathlib import Path
from pydantic_settings import BaseSettings
from typing import Dict, Any, List, Optional

# Standard path configurations
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

class DatabaseSettings(BaseSettings):
    DB_HOST: str = "localhost"
    DB_PORT: int = 5432
    DB_NAME: str = "ecommerce_db"
    DB_USER: str = "postgres"
    DB_PASSWORD: str = "postgres"
    DB_URL: Optional[str] = None

    @property
    def connection_url(self) -> str:
        if self.DB_URL:
            return self.DB_URL
        return f"postgresql://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"

    @property
    def sqlite_test_url(self) -> str:
        return "sqlite:///:memory:"

    class Config:
        env_file = os.path.join(PROJECT_ROOT, ".env")
        env_file_encoding = "utf-8"
        extra = "ignore"

class AppSettings(BaseSettings):
    EXCHANGE_RATE_API_URL: str = "https://open.er-api.com/v6/latest/USD"
    LOG_LEVEL: str = "INFO"
    API_PORT: int = 8000
    API_HOST: str = "0.0.0.0"
    DASHBOARD_PORT: int = 8501

    class Config:
        env_file = os.path.join(PROJECT_ROOT, ".env")
        env_file_encoding = "utf-8"
        extra = "ignore"

def load_yaml_settings() -> Dict[str, Any]:
    """Loads configuration settings from the settings.yaml file."""
    yaml_path = os.path.join(PROJECT_ROOT, "config", "settings.yaml")
    if not os.path.exists(yaml_path):
        return {}
    with open(yaml_path, "r") as f:
        return yaml.safe_load(f) or {}

db_settings = DatabaseSettings()
app_settings = AppSettings()
yaml_settings = load_yaml_settings()
