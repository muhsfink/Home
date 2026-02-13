"""Orchestrator that coordinates multiple scrapers and deduplicates results."""

import logging
from typing import Optional

from pe_scraper.models.contact import (
    DataSource, Firm, FirmType, VerificationStatus,
)
from pe_scraper.scrapers.sec_edgar import SECEdgarScraper
from pe_scraper.scrapers.sec_form_d import SECFormDScraper
from pe_scraper.scrapers.finra import FINRAScraper
from pe_scraper.scrapers.website_scraper import WebsiteScraper
from pe_scraper.exports.storage import FirmStorage, Exporter
from pe_scraper.utils.rate_limiter import RateLimitedSession
from pe_scraper.utils.verification import normalize_company_name

logger = logging.getLogger(__name__)


class ScraperOrchestrator:
    """Coordinates scraping across multiple sources and merges results."""

    def __init__(
        self,
        db_path: str = "pe_contacts.db",
        export_dir: str = "exports",
        min_delay: float = 1.5,
        max_delay: float = 3.5,
    ):
        self.session = RateLimitedSession(min_delay=min_delay, max_delay=max_delay)
        self.storage = FirmStorage(db_path)
        self.exporter = Exporter(self.storage, export_dir)

        # Initialize scrapers
        self.sec_edgar = SECEdgarScraper(
            RateLimitedSession(min_delay=1.0, max_delay=2.0)
        )
        self.sec_form_d = SECFormDScraper(
            RateLimitedSession(min_delay=1.0, max_delay=2.0)
        )
        self.finra = FINRAScraper(
            RateLimitedSession(min_delay=1.5, max_delay=3.0)
        )
        self.website_scraper = WebsiteScraper(
            RateLimitedSession(min_delay=2.0, max_delay=4.0)
        )

        # Dedup index: normalized name -> Firm
        self._firms: dict[str, Firm] = {}

    def search_all(
        self,
        query: str,
        sources: Optional[list[str]] = None,
        enrich_websites: bool = True,
        max_results: int = 100,
    ) -> list[Firm]:
        """Run a search across all configured sources.

        Args:
            query: Search term (e.g., "real estate private equity")
            sources: List of source names to use. Default: all sources.
            enrich_websites: Whether to scrape firm websites for extra contacts.
            max_results: Max results per source.

        Returns:
            Deduplicated list of Firm objects.
        """
        active_sources = sources or ["sec_edgar", "sec_form_d", "finra"]

        # Phase 1: Search all sources
        if "sec_edgar" in active_sources:
            logger.info(f"Searching SEC EDGAR for '{query}'...")
            try:
                edgar_firms = self.sec_edgar.search(query, max_results=max_results)
                logger.info(f"  Found {len(edgar_firms)} results from SEC EDGAR")
                for firm in edgar_firms:
                    self._merge_firm(firm)
            except Exception as e:
                logger.error(f"SEC EDGAR search failed: {e}")

        if "sec_form_d" in active_sources:
            logger.info(f"Searching SEC Form D filings for '{query}'...")
            try:
                form_d_firms = self.sec_form_d.search(query, max_results=max_results)
                logger.info(f"  Found {len(form_d_firms)} results from Form D")
                for firm in form_d_firms:
                    self._merge_firm(firm)
            except Exception as e:
                logger.error(f"Form D search failed: {e}")

        if "finra" in active_sources:
            logger.info(f"Searching FINRA BrokerCheck for '{query}'...")
            try:
                finra_firms = self.finra.search(query, max_results=max_results)
                logger.info(f"  Found {len(finra_firms)} results from FINRA")
                for firm in finra_firms:
                    self._merge_firm(firm)
            except Exception as e:
                logger.error(f"FINRA search failed: {e}")

        # Phase 2: Enrich with details where we have identifiers
        logger.info("Enriching firm details...")
        for key, firm in list(self._firms.items()):
            # Get additional details by CRD
            if firm.crd_number:
                try:
                    detail = self.sec_edgar.get_firm_by_crd(firm.crd_number)
                    if detail:
                        firm.merge(detail)
                except Exception as e:
                    logger.debug(f"CRD enrichment failed for {firm.name}: {e}")

                try:
                    detail = self.finra.get_firm_details(firm.crd_number)
                    if detail:
                        firm.merge(detail)
                except Exception as e:
                    logger.debug(f"FINRA enrichment failed for {firm.name}: {e}")

            # Get additional details by CIK
            if firm.cik:
                try:
                    detail = self.sec_form_d.get_firm_details(firm.cik)
                    if detail:
                        firm.merge(detail)
                except Exception as e:
                    logger.debug(f"CIK enrichment failed for {firm.name}: {e}")

        # Phase 3: Website enrichment
        if enrich_websites:
            logger.info("Enriching from company websites...")
            for key, firm in list(self._firms.items()):
                if firm.website:
                    try:
                        self.website_scraper.enrich_firm(firm)
                    except Exception as e:
                        logger.debug(f"Website enrichment failed for {firm.name}: {e}")

        # Phase 4: Save all to storage
        results = list(self._firms.values())
        logger.info(f"Saving {len(results)} firms to database...")
        for firm in results:
            self.storage.save_firm(firm)

        return results

    def search_pe_sponsors(
        self,
        max_aum: float = 5e9,
        enrich: bool = True,
    ) -> list[Firm]:
        """Search specifically for small/mid PE sponsors."""
        search_terms = [
            "private equity fund",
            "private equity real estate",
            "buyout fund",
            "growth equity fund",
        ]
        for term in search_terms:
            self.search_all(term, enrich_websites=enrich)

        # Filter by AUM if known
        results = []
        for firm in self._firms.values():
            if firm.aum is None or firm.aum <= max_aum:
                results.append(firm)

        return results

    def search_re_sponsors(
        self,
        max_aum: float = 5e9,
        enrich: bool = True,
    ) -> list[Firm]:
        """Search specifically for small/mid real estate sponsors."""
        search_terms = [
            "real estate fund",
            "real estate investment",
            "real estate private equity",
            "multifamily fund",
            "commercial real estate fund",
        ]
        for term in search_terms:
            self.search_all(term, enrich_websites=enrich)

        results = []
        for firm in self._firms.values():
            if firm.aum is None or firm.aum <= max_aum:
                firm.firm_type = FirmType.REAL_ESTATE
                results.append(firm)

        return results

    def enrich_from_website(self, url: str) -> Optional[Firm]:
        """Scrape a specific website for contact info."""
        return self.website_scraper.scrape_website(url)

    def _merge_firm(self, firm: Firm) -> None:
        """Merge a firm into the dedup index."""
        key = normalize_company_name(firm.name)
        if not key:
            return

        if key in self._firms:
            self._firms[key].merge(firm)
        else:
            self._firms[key] = firm

    def export_csv(self, filename: str = "pe_contacts.csv") -> str:
        return self.exporter.export_csv(filename)

    def export_json(self, filename: str = "pe_contacts.json") -> str:
        return self.exporter.export_json(filename)

    def export_excel(self, filename: str = "pe_contacts.xlsx") -> str:
        return self.exporter.export_excel(filename)

    def get_stats(self) -> dict:
        """Get statistics about the collected data."""
        firms = self.storage.get_all_firms()
        total_contacts = sum(len(f.get("contacts", [])) for f in firms)
        verified = sum(1 for f in firms if f.get("verification_status") == "verified")
        with_email = sum(
            1 for f in firms
            for c in f.get("contacts", [])
            if c.get("email")
        )
        with_phone = sum(1 for f in firms if f.get("phone"))

        return {
            "total_firms": len(firms),
            "total_contacts": total_contacts,
            "verified_firms": verified,
            "contacts_with_email": with_email,
            "firms_with_phone": with_phone,
        }

    def close(self) -> None:
        self.sec_edgar.close()
        self.sec_form_d.close()
        self.finra.close()
        self.website_scraper.close()
        self.storage.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
