"""FINRA BrokerCheck scraper.

Uses the publicly available FINRA BrokerCheck API to look up
broker-dealer firms and their registered representatives.
"""

import logging
from typing import Optional

from pe_scraper.models.contact import (
    Address, ContactPerson, DataSource, Firm, FirmSize,
    VerificationStatus,
)
from pe_scraper.scrapers.base import BaseScraper
from pe_scraper.utils.rate_limiter import RateLimitedSession
from pe_scraper.utils.verification import estimate_firm_size

logger = logging.getLogger(__name__)

BROKERCHECK_SEARCH = "https://api.brokercheck.finra.org/search/firms"
BROKERCHECK_FIRM = "https://api.brokercheck.finra.org/firm/{crd}"


class FINRAScraper(BaseScraper):
    """Scrape FINRA BrokerCheck for broker-dealer firm data."""

    name = "finra"

    def __init__(self, session: Optional[RateLimitedSession] = None):
        super().__init__(session)
        self.session.session.headers.update({
            "Accept": "application/json",
            "Referer": "https://brokercheck.finra.org/",
        })

    def search(self, query: str, **kwargs) -> list[Firm]:
        """Search FINRA BrokerCheck for firms."""
        firms = []

        try:
            params = {
                "query": query,
                "hl": "true",
                "nrows": kwargs.get("max_results", 25),
                "start": 0,
                "r": 25,
                "sort": "score+desc",
                "wt": "json",
            }
            response = self.session.get(BROKERCHECK_SEARCH, params=params)
            data = response.json()

            hits = data.get("hits", {}).get("hits", [])
            for hit in hits:
                firm = self._parse_search_result(hit)
                if firm:
                    firms.append(firm)

        except Exception as e:
            self.logger.warning(f"FINRA search failed for '{query}': {e}")

        return firms

    def _parse_search_result(self, hit: dict) -> Optional[Firm]:
        """Parse a FINRA BrokerCheck search result."""
        try:
            source = hit.get("_source", {})
            name = source.get("bc_firm_name", source.get("firm_name", ""))
            if not name:
                return None

            crd = str(source.get("firm_source_id", source.get("bc_source_id", "")))

            # Address
            city = source.get("bc_firm_city", source.get("firm_ia_city", ""))
            state = source.get("bc_firm_state", source.get("firm_ia_state", ""))

            address = Address(city=city, state=state)

            # Branch count can indicate firm size
            branch_count = source.get("bc_firm_branch_cnt", 0)

            firm = Firm(
                name=name,
                crd_number=crd,
                address=address,
                sources=[DataSource.FINRA],
                verification_status=VerificationStatus.VERIFIED,
                raw_data={"branch_count": branch_count},
            )
            return firm

        except Exception as e:
            self.logger.debug(f"Failed to parse FINRA result: {e}")
            return None

    def get_firm_details(self, identifier: str) -> Optional[Firm]:
        """Get detailed firm info from FINRA by CRD number."""
        try:
            url = BROKERCHECK_FIRM.format(crd=identifier)
            response = self.session.get(url)
            data = response.json()

            hits = data.get("hits", {}).get("hits", [])
            if not hits:
                return None

            source = hits[0].get("_source", {})
            name = source.get("bc_firm_name", "")
            if not name:
                return None

            # Parse detailed address
            address = Address(
                street=source.get("bc_firm_street1", ""),
                city=source.get("bc_firm_city", ""),
                state=source.get("bc_firm_state", ""),
                zip_code=source.get("bc_firm_zip", ""),
            )

            phone = source.get("bc_firm_phone", "")
            website = source.get("bc_firm_website", "")

            # SEC registration info
            sec_number = source.get("bc_firm_sec_number", "")

            # Registered reps - these are potential contacts
            contacts = []
            current_reps = source.get("bc_current_employed_reps", [])
            if isinstance(current_reps, list):
                for rep in current_reps[:20]:
                    if isinstance(rep, dict):
                        contact = ContactPerson(
                            first_name=rep.get("ind_firstname", ""),
                            last_name=rep.get("ind_lastname", ""),
                            title=rep.get("ind_title", "Registered Representative"),
                            source=DataSource.FINRA.value,
                            verified=True,
                        )
                        if contact.full_name.strip():
                            contacts.append(contact)

            # Disclosure events
            disclosures = source.get("bc_firm_disclosure_cnt", 0)

            firm = Firm(
                name=name,
                crd_number=identifier,
                sec_file_number=sec_number,
                address=address,
                phone=phone,
                website=website,
                contacts=contacts,
                sources=[DataSource.FINRA],
                verification_status=VerificationStatus.VERIFIED,
                raw_data={
                    "disclosure_count": disclosures,
                    "branch_count": source.get("bc_firm_branch_cnt", 0),
                },
            )
            return firm

        except Exception as e:
            self.logger.warning(f"Failed to get FINRA details for CRD {identifier}: {e}")
            return None

    def search_investment_advisers(self, query: str = "private equity", **kwargs) -> list[Firm]:
        """Search specifically for investment adviser firms."""
        return self.search(query, **kwargs)
