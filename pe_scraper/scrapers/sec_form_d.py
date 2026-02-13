"""SEC Form D filing scraper.

Form D filings are required for private fund offerings under Regulation D.
This is one of the best public sources for identifying PE and RE fund sponsors,
as it includes issuer details, offering amounts, and executive contacts.
"""

import re
import logging
from typing import Optional
from xml.etree import ElementTree

from pe_scraper.models.contact import (
    Address, ContactPerson, DataSource, Firm, FirmSize, FirmType,
    VerificationStatus,
)
from pe_scraper.scrapers.base import BaseScraper
from pe_scraper.utils.rate_limiter import RateLimitedSession
from pe_scraper.utils.verification import estimate_firm_size, is_real_estate_focus, is_pe_focus

logger = logging.getLogger(__name__)

EDGAR_FULL_TEXT_SEARCH = "https://efts.sec.gov/LATEST/search-index"
EDGAR_FILING_URL = "https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&type=D&dateb=&owner=include&count=40&search_text=&action=getcompany&CIK={cik}"


class SECFormDScraper(BaseScraper):
    """Scrape SEC EDGAR Form D filings for private fund offering data."""

    name = "sec_form_d"

    def __init__(self, session: Optional[RateLimitedSession] = None):
        super().__init__(session)
        self.session.session.headers.update({
            "User-Agent": "PEScraper/1.0 (research tool; contact: research@example.com)",
            "Accept": "application/json, text/html, application/xml",
        })

    def search(self, query: str, **kwargs) -> list[Firm]:
        """Search for Form D filings matching the query."""
        firms = []

        try:
            # Use EDGAR full-text search API
            params = {
                "q": f'"{query}"',
                "forms": "D,D/A",
                "dateRange": "custom",
                "startdt": kwargs.get("start_date", "2020-01-01"),
            }
            response = self.session.get(EDGAR_FULL_TEXT_SEARCH, params=params)
            data = response.json()

            hits = data.get("hits", {}).get("hits", [])
            for hit in hits:
                firm = self._parse_search_hit(hit)
                if firm:
                    firms.append(firm)

        except Exception as e:
            self.logger.warning(f"Form D search failed for '{query}': {e}")

        # Also search via EDGAR XBRL API for structured data
        try:
            xbrl_firms = self._search_xbrl(query, **kwargs)
            firms.extend(xbrl_firms)
        except Exception as e:
            self.logger.debug(f"XBRL search failed: {e}")

        return firms

    def _parse_search_hit(self, hit: dict) -> Optional[Firm]:
        """Parse a full-text search hit from EDGAR."""
        try:
            source = hit.get("_source", {})
            names = source.get("display_names", [])
            name = names[0] if names else ""
            if not name:
                return None

            cik = str(source.get("entity_id", ""))
            file_date = source.get("file_date", "")

            # Try to get the filing URL for detail parsing
            file_url = source.get("file_url", "")

            firm = Firm(
                name=name,
                cik=cik,
                sources=[DataSource.SEC_FORM_D],
                verification_status=VerificationStatus.VERIFIED,
                raw_data={"file_url": file_url, "file_date": file_date},
            )
            return firm

        except Exception as e:
            self.logger.debug(f"Failed to parse Form D hit: {e}")
            return None

    def _search_xbrl(self, query: str, **kwargs) -> list[Firm]:
        """Search EDGAR XBRL structured data for Form D filings."""
        firms = []
        try:
            url = "https://efts.sec.gov/LATEST/search-index"
            params = {
                "q": query,
                "forms": "D",
                "dateRange": "custom",
                "startdt": kwargs.get("start_date", "2020-01-01"),
            }
            response = self.session.get(url, params=params)
            data = response.json()

            for hit in data.get("hits", {}).get("hits", []):
                source = hit.get("_source", {})
                file_url = source.get("file_url", "")
                if file_url and file_url.endswith(".xml"):
                    firm = self._parse_form_d_xml(file_url)
                    if firm:
                        firms.append(firm)
        except Exception as e:
            self.logger.debug(f"XBRL search error: {e}")
        return firms

    def _parse_form_d_xml(self, xml_url: str) -> Optional[Firm]:
        """Parse a Form D XML filing for structured data."""
        try:
            if not xml_url.startswith("http"):
                xml_url = f"https://www.sec.gov/Archives/{xml_url}"

            response = self.session.get(xml_url)
            root = ElementTree.fromstring(response.content)

            # Define namespace
            ns = {"": root.tag.split("}")[0].strip("{") if "}" in root.tag else ""}
            nsprefix = f"{{{ns['']}}}" if ns.get("") else ""

            # Extract issuer info
            issuer = root.find(f".//{nsprefix}issuer") or root.find(".//issuer")
            if issuer is None:
                return None

            name_elem = issuer.find(f"{nsprefix}issuerName") or issuer.find("issuerName")
            name = name_elem.text if name_elem is not None else ""
            if not name:
                return None

            cik_elem = issuer.find(f"{nsprefix}cik") or issuer.find("cik")
            cik = cik_elem.text if cik_elem is not None else ""

            # Address
            addr_elem = issuer.find(f".//{nsprefix}issuerAddress") or issuer.find(".//issuerAddress")
            address = Address()
            if addr_elem is not None:
                for field_name, xml_name in [
                    ("street", "street1"), ("city", "city"),
                    ("state", "stateOrCountry"), ("zip_code", "zipCode"),
                ]:
                    elem = addr_elem.find(f"{nsprefix}{xml_name}") or addr_elem.find(xml_name)
                    if elem is not None and elem.text:
                        setattr(address, field_name, elem.text)

            phone_elem = issuer.find(f".//{nsprefix}issuerPhoneNumber") or issuer.find(".//issuerPhoneNumber")
            phone = phone_elem.text if phone_elem is not None else ""

            # Extract related persons (executives/directors)
            contacts = []
            for person in root.findall(f".//{nsprefix}relatedPersonInfo") or root.findall(".//relatedPersonInfo"):
                contact = self._parse_related_person(person, nsprefix)
                if contact:
                    contacts.append(contact)

            # Offering details
            offering = root.find(f".//{nsprefix}offeringData") or root.find(".//offeringData")
            investment_focus = []
            offering_amount = None

            if offering is not None:
                # Industry group
                industry = offering.find(f".//{nsprefix}industryGroup") or offering.find(".//industryGroup")
                if industry is not None:
                    inv_type = industry.find(f"{nsprefix}investmentFundType") or industry.find("investmentFundType")
                    if inv_type is not None and inv_type.text:
                        investment_focus.append(inv_type.text)

                # Offering amount
                amount = offering.find(f".//{nsprefix}totalOfferingAmount") or offering.find(".//totalOfferingAmount")
                if amount is not None and amount.text:
                    try:
                        offering_amount = float(amount.text.replace(",", ""))
                    except ValueError:
                        pass

            # Determine firm type
            firm_type = FirmType.PRIVATE_EQUITY
            if is_real_estate_focus(investment_focus + [name]):
                firm_type = FirmType.REAL_ESTATE
            elif is_pe_focus(investment_focus + [name]):
                firm_type = FirmType.PRIVATE_EQUITY

            firm = Firm(
                name=name,
                cik=cik,
                firm_type=firm_type,
                address=address,
                phone=phone,
                contacts=contacts,
                sources=[DataSource.SEC_FORM_D],
                verification_status=VerificationStatus.VERIFIED,
                investment_focus=investment_focus,
            )

            if offering_amount:
                firm.raw_data["offering_amount"] = offering_amount

            return firm

        except Exception as e:
            self.logger.debug(f"Failed to parse Form D XML {xml_url}: {e}")
            return None

    def _parse_related_person(self, person_elem, nsprefix: str) -> Optional[ContactPerson]:
        """Extract a contact from a relatedPersonInfo XML element."""
        try:
            name_elem = person_elem.find(f"{nsprefix}relatedPersonName") or person_elem.find("relatedPersonName")
            if name_elem is None:
                return None

            first = ""
            last = ""
            for tag, attr in [("firstName", "first_name"), ("lastName", "last_name")]:
                elem = name_elem.find(f"{nsprefix}{tag}") or name_elem.find(tag)
                if elem is not None and elem.text:
                    if attr == "first_name":
                        first = elem.text
                    else:
                        last = elem.text

            if not (first or last):
                return None

            # Relationship/title
            rel_elem = person_elem.find(f".//{nsprefix}relationshipList") or person_elem.find(".//relationshipList")
            titles = []
            if rel_elem is not None:
                for child in rel_elem:
                    tag_name = child.tag.split("}")[-1] if "}" in child.tag else child.tag
                    if child.text and child.text.strip().lower() in ("true", "yes", "1"):
                        titles.append(tag_name)

            return ContactPerson(
                first_name=first,
                last_name=last,
                title=", ".join(titles) if titles else "Related Person",
                source=DataSource.SEC_FORM_D.value,
                verified=True,
            )

        except Exception as e:
            self.logger.debug(f"Failed to parse related person: {e}")
            return None

    def get_firm_details(self, identifier: str) -> Optional[Firm]:
        """Get detailed Form D filings for a firm by CIK."""
        try:
            cik = identifier.zfill(10)
            url = f"https://data.sec.gov/submissions/CIK{cik}.json"
            data = self.session.get_json(url)

            name = data.get("name", "")
            if not name:
                return None

            # Find Form D filings
            recent = data.get("filings", {}).get("recent", {})
            forms = recent.get("form", [])
            accession_numbers = recent.get("accessionNumber", [])
            primary_docs = recent.get("primaryDocument", [])

            # Get the most recent Form D
            for i, form in enumerate(forms):
                if form in ("D", "D/A"):
                    accession = accession_numbers[i] if i < len(accession_numbers) else ""
                    doc = primary_docs[i] if i < len(primary_docs) else ""
                    if accession and doc:
                        filing_url = f"https://www.sec.gov/Archives/edgar/data/{identifier}/{accession.replace('-', '')}/{doc}"
                        firm = self._parse_form_d_xml(filing_url)
                        if firm:
                            firm.cik = identifier
                            return firm
                    break

            # Fallback: return basic info from submissions endpoint
            addresses = data.get("addresses", {})
            business = addresses.get("business", {})

            return Firm(
                name=name,
                cik=identifier,
                address=Address(
                    street=business.get("street1", ""),
                    city=business.get("city", ""),
                    state=business.get("stateOrCountry", ""),
                    zip_code=business.get("zipCode", ""),
                ),
                phone=data.get("phone", ""),
                sources=[DataSource.SEC_FORM_D],
                verification_status=VerificationStatus.VERIFIED,
            )

        except Exception as e:
            self.logger.warning(f"Failed to get Form D details for {identifier}: {e}")
            return None

    def search_recent_offerings(
        self,
        industry: str = "Pooled Investment Fund",
        min_amount: float = 0,
        max_amount: float = 5e9,
    ) -> list[Firm]:
        """Search for recent Form D offerings in a specific industry."""
        search_terms = []

        if "real estate" in industry.lower():
            search_terms = ["real estate fund", "real estate investment", "REIT"]
        elif "private equity" in industry.lower() or "pooled" in industry.lower():
            search_terms = ["private equity fund", "buyout fund", "growth equity"]
        else:
            search_terms = [industry]

        all_firms = []
        for term in search_terms:
            firms = self.search(term)
            all_firms.extend(firms)

        return all_firms
