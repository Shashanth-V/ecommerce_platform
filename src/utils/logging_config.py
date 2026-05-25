import os
import logging
from logging.handlers import RotatingFileHandler
from src.config.config import app_settings, yaml_settings

def setup_logging(name: str = "ecommerce_platform") -> logging.Logger:
    """Configures centralized logging for the application."""
    log_level_str = app_settings.LOG_LEVEL.upper()
    log_level = getattr(logging, log_level_str, logging.INFO)

    logger = logging.getLogger(name)
    logger.setLevel(log_level)

    # Prevent adding handlers multiple times in case of multiple imports
    if logger.handlers:
        return logger

    # Log format
    log_config = yaml_settings.get("logging", {})
    log_format = log_config.get("format", "%(asctime)s - %(name)s - %(levelname)s - %(message)s")
    file_path = log_config.get("file_path", "logs/etl_platform.log")

    formatter = logging.Formatter(log_format)

    # Ensure log directory exists
    log_dir = os.path.dirname(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), file_path))
    os.makedirs(log_dir, exist_ok=True)

    # Console Handler
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    console_handler.setLevel(log_level)
    logger.addHandler(console_handler)

    # Rotating File Handler
    full_file_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), file_path)
    try:
        file_handler = RotatingFileHandler(full_file_path, maxBytes=10*1024*1024, backupCount=5)
        file_handler.setFormatter(formatter)
        file_handler.setLevel(log_level)
        logger.addHandler(file_handler)
    except Exception as e:
        # Fallback if file writing fails
        print(f"Warning: Failed to set up file logging: {e}")

    return logger

# Pre-initialized logger
logger = setup_logging()
