import time
import requests
from typing import Dict, Any, Optional
from src.utils.logging_config import logger

class APIClient:
    """Robust HTTP Client with built-in retries, exponential backoff, and rate-limiting awareness."""

    def __init__(self, base_url: str, retries: int = 3, backoff_factor: float = 1.5):
        self.base_url = base_url
        self.retries = retries
        self.backoff_factor = backoff_factor

    def get(self, endpoint: str = "", params: Optional[Dict[str, Any]] = None, timeout: int = 10) -> Dict[str, Any]:
        """Performs a GET request with retries and exponential backoff."""
        url = self.base_url + endpoint if endpoint else self.base_url
        attempt = 0
        delay = 1.0

        while attempt < self.retries:
            try:
                logger.debug(f"HTTP GET {url} - Attempt {attempt + 1}/{self.retries}")
                response = requests.get(url, params=params, timeout=timeout)

                # Rate Limit Handling (HTTP 429)
                if response.status_code == 429:
                    retry_after = int(response.headers.get("Retry-After", delay))
                    logger.warning(f"Rate limited (429) on {url}. Retrying after {retry_after}s.")
                    time.sleep(retry_after)
                    attempt += 1
                    continue

                # Standard HTTP error checking
                response.raise_for_status()
                return response.json()

            except requests.exceptions.RequestException as e:
                attempt += 1
                logger.warning(f"Request failed: {e}. Attempt {attempt}/{self.retries}.")
                if attempt == self.retries:
                    logger.error(f"Max retries reached for {url}.")
                    raise e
                
                # Exponential backoff delay
                time.sleep(delay)
                delay *= self.backoff_factor

        raise requests.exceptions.RequestException(f"Failed to fetch data from {url} after {self.retries} attempts.")
