"""Rate limiting and request utilities for ethical scraping."""

import time
import random
import logging
from functools import wraps

import requests
from fake_useragent import UserAgent
from tenacity import retry, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)

# Be respectful: default delays between requests
DEFAULT_MIN_DELAY = 1.0
DEFAULT_MAX_DELAY = 3.0


class RateLimitedSession:
    """HTTP session with built-in rate limiting and rotating user agents."""

    def __init__(
        self,
        min_delay: float = DEFAULT_MIN_DELAY,
        max_delay: float = DEFAULT_MAX_DELAY,
        max_retries: int = 3,
    ):
        self.min_delay = min_delay
        self.max_delay = max_delay
        self.max_retries = max_retries
        self.session = requests.Session()
        self._last_request_time = 0.0

        try:
            self._ua = UserAgent()
        except Exception:
            self._ua = None

        self.session.headers.update({
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
            "Accept-Encoding": "gzip, deflate",
            "Connection": "keep-alive",
        })

    def _rotate_user_agent(self) -> None:
        if self._ua:
            try:
                self.session.headers["User-Agent"] = self._ua.random
            except Exception:
                self.session.headers["User-Agent"] = (
                    "Mozilla/5.0 (compatible; PEScraper/1.0; research tool)"
                )
        else:
            self.session.headers["User-Agent"] = (
                "Mozilla/5.0 (compatible; PEScraper/1.0; research tool)"
            )

    def _wait(self) -> None:
        elapsed = time.time() - self._last_request_time
        delay = random.uniform(self.min_delay, self.max_delay)
        if elapsed < delay:
            time.sleep(delay - elapsed)

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, max=30))
    def get(self, url: str, **kwargs) -> requests.Response:
        self._wait()
        self._rotate_user_agent()
        logger.debug(f"GET {url}")
        self._last_request_time = time.time()
        response = self.session.get(url, timeout=30, **kwargs)
        response.raise_for_status()
        return response

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, max=30))
    def post(self, url: str, **kwargs) -> requests.Response:
        self._wait()
        self._rotate_user_agent()
        logger.debug(f"POST {url}")
        self._last_request_time = time.time()
        response = self.session.post(url, timeout=30, **kwargs)
        response.raise_for_status()
        return response

    def get_json(self, url: str, **kwargs) -> dict:
        response = self.get(url, **kwargs)
        return response.json()

    def close(self) -> None:
        self.session.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
