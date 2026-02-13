"""Company website scraper for contact information.

Scrapes company websites for team pages, contact pages, and about pages
to extract executive contact details, phone numbers, and email addresses.
"""

import re
import logging
from typing import Optional
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from pe_scraper.models.contact import (
    ContactPerson, DataSource, Firm, VerificationStatus,
)
from pe_scraper.scrapers.base import BaseScraper
from pe_scraper.utils.rate_limiter import RateLimitedSession
from pe_scraper.utils.verification import validate_email, validate_phone

logger = logging.getLogger(__name__)

# Patterns for finding contact-related pages
CONTACT_PAGE_PATTERNS = [
    r'/contact', r'/team', r'/about', r'/people', r'/leadership',
    r'/our-team', r'/about-us', r'/management', r'/professionals',
    r'/principals', r'/partners', r'/staff', r'/who-we-are',
]

# Email regex
EMAIL_PATTERN = re.compile(
    r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}',
)

# Phone regex (US numbers)
PHONE_PATTERN = re.compile(
    r'(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}',
)

# Common executive title patterns
TITLE_PATTERNS = [
    r'(?:chief|managing|senior|executive|general)\s+(?:executive|operating|financial|investment|managing)\s+(?:officer|partner|director)',
    r'(?:ceo|coo|cfo|cio|cto|president|chairman|vice\s+president|vp|svp|evp)',
    r'(?:managing\s+)?(?:partner|director|principal|member)',
    r'(?:head|director)\s+of\s+\w+',
    r'founder(?:\s+&\s+\w+)?',
    r'co-?founder',
]


class WebsiteScraper(BaseScraper):
    """Scrape company websites for contact information."""

    name = "website"

    def search(self, query: str, **kwargs) -> list[Firm]:
        """Not applicable for website scraper - use enrich_firm instead."""
        return []

    def get_firm_details(self, identifier: str) -> Optional[Firm]:
        """Scrape a website URL for contact details."""
        return self.scrape_website(identifier)

    def enrich_firm(self, firm: Firm) -> Firm:
        """Enrich a Firm record by scraping its website for contacts."""
        if not firm.website:
            return firm

        website_data = self.scrape_website(firm.website)
        if website_data:
            firm.merge(website_data)
            if DataSource.COMPANY_WEBSITE not in firm.sources:
                firm.sources.append(DataSource.COMPANY_WEBSITE)

        return firm

    def scrape_website(self, url: str) -> Optional[Firm]:
        """Scrape a company website for contact information."""
        if not url:
            return None

        # Normalize URL
        if not url.startswith("http"):
            url = f"https://{url}"

        try:
            # First get the homepage
            response = self.session.get(url)
            soup = BeautifulSoup(response.text, "lxml")

            firm = Firm(
                name=self._extract_company_name(soup, url),
                website=url,
                sources=[DataSource.COMPANY_WEBSITE],
            )

            # Extract info from homepage
            self._extract_contact_info(soup, firm)

            # Find and scrape contact/team pages
            contact_urls = self._find_contact_pages(soup, url)
            for page_url in contact_urls[:5]:  # Limit to 5 subpages
                try:
                    page_response = self.session.get(page_url)
                    page_soup = BeautifulSoup(page_response.text, "lxml")
                    self._extract_contact_info(page_soup, firm)
                    self._extract_team_members(page_soup, firm)
                except Exception as e:
                    self.logger.debug(f"Failed to scrape {page_url}: {e}")

            if firm.contacts or firm.phone:
                firm.verification_status = VerificationStatus.PARTIAL
            return firm

        except Exception as e:
            self.logger.warning(f"Failed to scrape {url}: {e}")
            return None

    def _extract_company_name(self, soup: BeautifulSoup, url: str) -> str:
        """Extract the company name from a webpage."""
        # Try og:site_name
        og_name = soup.find("meta", property="og:site_name")
        if og_name and og_name.get("content"):
            return og_name["content"].strip()

        # Try title tag
        title = soup.find("title")
        if title and title.text:
            # Usually "Company Name - Tagline" or "Company Name | Something"
            name = title.text.split("|")[0].split("-")[0].split("–")[0].strip()
            if name and len(name) < 100:
                return name

        # Fallback to domain name
        domain = urlparse(url).hostname or ""
        return domain.replace("www.", "").split(".")[0].title()

    def _find_contact_pages(self, soup: BeautifulSoup, base_url: str) -> list[str]:
        """Find links to contact, team, and about pages."""
        urls = []
        seen = set()

        for link in soup.find_all("a", href=True):
            href = link["href"].lower()
            full_url = urljoin(base_url, link["href"])

            # Only follow links on the same domain
            if urlparse(full_url).hostname != urlparse(base_url).hostname:
                continue

            for pattern in CONTACT_PAGE_PATTERNS:
                if re.search(pattern, href) and full_url not in seen:
                    urls.append(full_url)
                    seen.add(full_url)
                    break

        return urls

    def _extract_contact_info(self, soup: BeautifulSoup, firm: Firm) -> None:
        """Extract emails and phone numbers from a page."""
        text = soup.get_text(" ", strip=True)

        # Extract emails
        emails = EMAIL_PATTERN.findall(text)
        # Also check mailto: links
        for link in soup.find_all("a", href=True):
            if link["href"].startswith("mailto:"):
                email = link["href"].replace("mailto:", "").split("?")[0].strip()
                if email:
                    emails.append(email)

        # Filter out common non-personal emails
        skip_patterns = {"noreply", "no-reply", "info@", "admin@", "support@", "contact@", "sales@"}
        for email in set(emails):
            if validate_email(email) and not any(p in email.lower() for p in skip_patterns):
                # Check if we already have a contact with this email
                existing = {c.email for c in firm.contacts}
                if email not in existing:
                    firm.contacts.append(ContactPerson(
                        email=email,
                        source=DataSource.COMPANY_WEBSITE.value,
                    ))

        # Extract phone numbers
        phones = PHONE_PATTERN.findall(text)
        if phones and not firm.phone:
            validated = validate_phone(phones[0])
            if validated:
                firm.phone = validated

        # Also check tel: links
        for link in soup.find_all("a", href=True):
            if link["href"].startswith("tel:") and not firm.phone:
                phone = link["href"].replace("tel:", "").strip()
                validated = validate_phone(phone)
                if validated:
                    firm.phone = validated

    def _extract_team_members(self, soup: BeautifulSoup, firm: Firm) -> None:
        """Extract team member names and titles from a page."""
        existing_names = {c.full_name for c in firm.contacts if c.full_name.strip()}

        # Look for structured team sections
        # Common patterns: cards, list items with name + title
        team_containers = []

        # Try common CSS class/id patterns
        for selector in [
            "[class*='team']", "[class*='member']", "[class*='person']",
            "[class*='staff']", "[class*='leader']", "[class*='professional']",
            "[id*='team']", "[id*='people']",
        ]:
            team_containers.extend(soup.select(selector))

        if not team_containers:
            # Fallback: look for heading patterns
            for heading in soup.find_all(["h2", "h3", "h4"]):
                text = heading.get_text(strip=True).lower()
                if any(kw in text for kw in ["team", "leadership", "people", "management"]):
                    # Get the parent section
                    parent = heading.find_parent(["section", "div"])
                    if parent:
                        team_containers.append(parent)

        for container in team_containers:
            # Look for name elements (h3, h4, strong, etc.)
            name_elements = container.find_all(["h3", "h4", "h5", "strong", "b"])

            for name_elem in name_elements:
                name_text = name_elem.get_text(strip=True)

                # Skip if it looks like a section heading
                if len(name_text) > 60 or len(name_text) < 3:
                    continue
                if any(kw in name_text.lower() for kw in ["our team", "leadership", "about"]):
                    continue

                # Check if it looks like a name (2-4 words, capitalized)
                words = name_text.split()
                if 2 <= len(words) <= 4 and all(w[0].isupper() for w in words if w):
                    if name_text in existing_names:
                        continue

                    # Try to find a title nearby
                    title = ""
                    sibling = name_elem.find_next_sibling()
                    if sibling:
                        sibling_text = sibling.get_text(strip=True)
                        for pattern in TITLE_PATTERNS:
                            if re.search(pattern, sibling_text, re.IGNORECASE):
                                title = sibling_text
                                break

                    # Also check parent for title info
                    if not title:
                        parent_text = name_elem.parent.get_text(" ", strip=True) if name_elem.parent else ""
                        for pattern in TITLE_PATTERNS:
                            match = re.search(pattern, parent_text, re.IGNORECASE)
                            if match:
                                title = match.group(0).title()
                                break

                    parts = name_text.split(None, 1)
                    contact = ContactPerson(
                        first_name=parts[0] if parts else "",
                        last_name=parts[1] if len(parts) > 1 else "",
                        title=title,
                        source=DataSource.COMPANY_WEBSITE.value,
                    )

                    if contact.full_name not in existing_names:
                        firm.contacts.append(contact)
                        existing_names.add(contact.full_name)
