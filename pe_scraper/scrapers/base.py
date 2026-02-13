"""Base scraper class with shared functionality."""

import logging
from abc import ABC, abstractmethod
from typing import Optional

from pe_scraper.models.contact import Firm
from pe_scraper.utils.rate_limiter import RateLimitedSession

logger = logging.getLogger(__name__)


class BaseScraper(ABC):
    """Abstract base class for all scrapers."""

    name: str = "base"

    def __init__(self, session: Optional[RateLimitedSession] = None):
        self.session = session or RateLimitedSession()
        self.logger = logging.getLogger(f"{__name__}.{self.name}")

    @abstractmethod
    def search(self, query: str, **kwargs) -> list[Firm]:
        """Search for firms matching the query."""
        ...

    @abstractmethod
    def get_firm_details(self, identifier: str) -> Optional[Firm]:
        """Get detailed information for a specific firm."""
        ...

    def close(self) -> None:
        self.session.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
