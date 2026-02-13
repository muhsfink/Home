"""SEC EDGAR scraper for investment adviser registrations (Form ADV) and company filings.

Uses the public EDGAR full-text search API and IAPD (Investment Adviser Public Disclosure)
to find private equity and real estate fund managers registered with the SEC.
"""

import re
import logging
from typing import Optional

from bs4 import BeautifulSoup

from pe_scraper.models.contact import (
    Address, ContactPerson, DataSource, Firm, FirmSize, FirmType,
    VerificationStatus,
)
from pe_scraper.scrapers.base import BaseScraper
from pe_scraper.utils.rate_limiter import RateLimitedSession
from pe_scraper.utils.verification import estimate_firm_size

logger = logging.getLogger(__name__)

# SEC EDGAR public APIs
EDGAR_COMPANY_SEARCH = "https://efts.sec.gov/LATEST/search-index?q={query}&dateRange=custom&startdt=2020-01-01&forms=ADV"
EDGAR_FULL_TEXT_SEARCH = "https://efts.sec.gov/LATEST/search-index?q={query}&forms=D"
EDGAR_COMPANY_TICKERS = "https://www.sec.gov/files/company_tickers.json"
EDGAR_SUBMISSIONS = "https://data.sec.gov/submissions/CIK{cik}.json"

# IAPD / Investment Adviser Search
IAPD_SEARCH_URL = "https://api.advfn.com/iapd/search"
SEC_IAPD_FIRM_URL = "https://adviserinfo.sec.gov/firm/summary/{crd}"
SEC_IAPD_SEARCH = "https://api.adviserinfo.sec.gov/IAPD/Content/Search/api/Firm"


class SECEdgarScraper(BaseScraper):
    """Scrape SEC EDGAR for PE and real estate fund adviser data."""

    name = "sec_edgar"

    def __init__(self, session: Optional[RateLimitedSession] = None):
        super().__init__(session)
        # SEC requires a User-Agent with contact info
        self.session.session.headers.update({
            "User-Agent": "PEScraper/1.0 (research tool; contact: research@example.com)",
            "Accept": "application/json",
        })

    def search(self, query: str, **kwargs) -> list[Firm]:
        """Search SEC EDGAR for firms matching the query.

        Searches both the IAPD adviser database and Form D filings.
        """
        firms = []

        # Search IAPD (Investment Adviser Public Disclosure)
        iapd_firms = self._search_iapd(query, **kwargs)
        firms.extend(iapd_firms)

        # Search Form D filings (private fund offerings)
        form_d_firms = self._search_form_d(query, **kwargs)
        firms.extend(form_d_firms)

        return firms

    def _search_iapd(self, query: str, **kwargs) -> list[Firm]:
        """Search the IAPD database for registered investment advisers."""
        firms = []
        try:
            url = SEC_IAPD_SEARCH
            params = {
                "query": query,
                "isFirm": "true",
                "hl": "true",
                "nrows": kwargs.get("max_results", 50),
                "start": 0,
            }
            response = self.session.get(url, params=params)
            data = response.json()

            hits = data.get("hits", {}).get("hits", [])
            if not hits:
                # Try alternative response format
                hits = data.get("Results", {}).get("Firms", [])

            for hit in hits:
                firm = self._parse_iapd_result(hit)
                if firm:
                    firms.append(firm)

        except Exception as e:
            self.logger.warning(f"IAPD search failed for '{query}': {e}")

        return firms

    def _parse_iapd_result(self, hit: dict) -> Optional[Firm]:
        """Parse a single IAPD search result into a Firm."""
        try:
            source = hit.get("_source", hit)
            names = source.get("names", [source.get("Name", "")])
            name = names[0] if isinstance(names, list) and names else str(names)

            if not name:
                return None

            crd = str(source.get("org_pk", source.get("CurrentEmployment", [{}])[0].get("orgCrdNum", "") if isinstance(source.get("CurrentEmployment"), list) else source.get("CrdNumber", "")))
            sec_number = source.get("sec_file_number", source.get("SecFileNumber", ""))

            # Address
            addr_data = source.get("main_office_address", {})
            if not addr_data and source.get("Address"):
                addr_data = source.get("Address", {})

            address = Address(
                street=addr_data.get("street1", addr_data.get("Street1", "")),
                city=addr_data.get("city", addr_data.get("City", "")),
                state=addr_data.get("state", addr_data.get("State", "")),
                zip_code=addr_data.get("zip", addr_data.get("ZipCode", "")),
            )

            # AUM
            aum_raw = source.get("aum", source.get("Assets", None))
            aum = None
            if aum_raw:
                try:
                    aum = float(str(aum_raw).replace(",", "").replace("$", ""))
                except (ValueError, TypeError):
                    pass

            firm_size = FirmSize(estimate_firm_size(aum))

            firm = Firm(
                name=name,
                crd_number=crd,
                sec_file_number=str(sec_number),
                firm_size=firm_size,
                aum=aum,
                address=address,
                sources=[DataSource.SEC_EDGAR],
                verification_status=VerificationStatus.VERIFIED,
            )
            return firm

        except Exception as e:
            self.logger.debug(f"Failed to parse IAPD result: {e}")
            return None

    def _search_form_d(self, query: str, **kwargs) -> list[Firm]:
        """Search SEC EDGAR for Form D filings (private fund offerings)."""
        firms = []
        try:
            url = "https://efts.sec.gov/LATEST/search-index"
            params = {
                "q": f'"{query}"',
                "forms": "D,D/A",
                "dateRange": "custom",
                "startdt": kwargs.get("start_date", "2020-01-01"),
                "enddt": kwargs.get("end_date", ""),
            }
            response = self.session.get(url, params=params)
            data = response.json()

            for filing in data.get("hits", {}).get("hits", []):
                firm = self._parse_form_d_filing(filing)
                if firm:
                    firms.append(firm)

        except Exception as e:
            self.logger.warning(f"Form D search failed for '{query}': {e}")

        return firms

    def _parse_form_d_filing(self, filing: dict) -> Optional[Firm]:
        """Parse a Form D filing result."""
        try:
            source = filing.get("_source", filing)
            name = source.get("display_names", [""])[0] if source.get("display_names") else source.get("entity_name", "")
            if not name:
                return None

            cik = str(source.get("entity_id", ""))

            firm = Firm(
                name=name,
                cik=cik,
                sources=[DataSource.SEC_FORM_D],
                verification_status=VerificationStatus.VERIFIED,
            )
            return firm

        except Exception as e:
            self.logger.debug(f"Failed to parse Form D filing: {e}")
            return None

    def get_firm_details(self, identifier: str) -> Optional[Firm]:
        """Get detailed firm info from EDGAR by CIK number."""
        try:
            cik = identifier.zfill(10)
            url = EDGAR_SUBMISSIONS.format(cik=cik)
            data = self.session.get_json(url)

            name = data.get("name", "")
            if not name:
                return None

            # Parse addresses
            addresses = data.get("addresses", {})
            mailing = addresses.get("mailing", {})
            business = addresses.get("business", {})
            addr_src = business if business.get("street1") else mailing

            address = Address(
                street=addr_src.get("street1", ""),
                city=addr_src.get("city", ""),
                state=addr_src.get("stateOrCountry", ""),
                zip_code=addr_src.get("zipCode", ""),
            )

            phone = data.get("phone", "")

            # Get recent filings to determine focus
            recent = data.get("filings", {}).get("recent", {})
            forms = recent.get("form", []) if recent else []

            # Determine firm type from filing types
            firm_type = FirmType.PRIVATE_EQUITY
            for form in forms[:50]:
                if "real estate" in str(form).lower():
                    firm_type = FirmType.REAL_ESTATE
                    break

            firm = Firm(
                name=name,
                cik=identifier,
                firm_type=firm_type,
                address=address,
                phone=phone,
                sources=[DataSource.SEC_EDGAR],
                verification_status=VerificationStatus.VERIFIED,
            )
            return firm

        except Exception as e:
            self.logger.warning(f"Failed to get details for CIK {identifier}: {e}")
            return None

    def get_firm_by_crd(self, crd_number: str) -> Optional[Firm]:
        """Fetch firm details from IAPD by CRD number."""
        try:
            url = f"https://api.adviserinfo.sec.gov/IAPD/Content/Search/api/Firm/{crd_number}"
            data = self.session.get_json(url)

            if not data:
                return None

            firm_data = data if isinstance(data, dict) else {}
            name = firm_data.get("Name", firm_data.get("LegalName", ""))

            if not name:
                return None

            # Extract contacts from brochure/Form ADV
            contacts = []
            officers = firm_data.get("Officers", firm_data.get("KeyPersonnel", []))
            if isinstance(officers, list):
                for officer in officers:
                    contact = ContactPerson(
                        first_name=officer.get("FirstName", ""),
                        last_name=officer.get("LastName", ""),
                        title=officer.get("Title", ""),
                        source=DataSource.SEC_EDGAR.value,
                        verified=True,
                    )
                    if contact.full_name:
                        contacts.append(contact)

            firm = Firm(
                name=name,
                crd_number=crd_number,
                contacts=contacts,
                sources=[DataSource.SEC_EDGAR],
                verification_status=VerificationStatus.VERIFIED,
            )
            return firm

        except Exception as e:
            self.logger.warning(f"Failed to get CRD {crd_number}: {e}")
            return None

    def search_private_funds(self, min_aum: float = 0, max_aum: float = 5e9) -> list[Firm]:
        """Search for private fund advisers within an AUM range.

        Targets small and mid-level PE/RE sponsors by default.
        """
        firms = []

        # Use EDGAR full-text search for private fund advisers
        search_terms = [
            "private equity fund",
            "real estate fund",
            "real estate private equity",
        ]

        for term in search_terms:
            results = self.search(term, max_results=100)
            for firm in results:
                if firm.aum is not None:
                    if min_aum <= firm.aum <= max_aum:
                        firms.append(firm)
                else:
                    # Include firms with unknown AUM for manual review
                    firms.append(firm)

        return firms
