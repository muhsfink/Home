"""Contact verification utilities."""

import re
import logging
from typing import Optional

logger = logging.getLogger(__name__)


def validate_email(email: str) -> bool:
    """Basic email format validation."""
    if not email:
        return False
    try:
        from email_validator import validate_email as ev, EmailNotValidError
        ev(email, check_deliverability=False)
        return True
    except (ImportError, Exception):
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return bool(re.match(pattern, email))


def validate_phone(phone: str) -> Optional[str]:
    """Validate and normalize a US phone number. Returns formatted number or None."""
    if not phone:
        return None
    try:
        import phonenumbers
        parsed = phonenumbers.parse(phone, "US")
        if phonenumbers.is_valid_number(parsed):
            return phonenumbers.format_number(
                parsed, phonenumbers.PhoneNumberFormat.E164
            )
    except Exception:
        pass

    digits = re.sub(r'\D', '', phone)
    if len(digits) == 10:
        return f"+1{digits}"
    elif len(digits) == 11 and digits.startswith("1"):
        return f"+{digits}"
    return None


def normalize_company_name(name: str) -> str:
    """Normalize a company name for deduplication matching."""
    if not name:
        return ""
    name = name.lower().strip()
    # Remove common suffixes
    for suffix in [
        ", llc", " llc", ", lp", " lp", ", inc", " inc",
        ", corp", " corp", ", ltd", " ltd", " l.l.c.", " l.p.",
        " incorporated", " corporation", " limited",
        " partners", " partner", " capital", " group",
        " management", " advisors", " advisory",
    ]:
        if name.endswith(suffix):
            name = name[: -len(suffix)]
    # Remove punctuation and extra whitespace
    name = re.sub(r'[^\w\s]', '', name)
    name = re.sub(r'\s+', ' ', name).strip()
    return name


def estimate_firm_size(aum: Optional[float]) -> str:
    """Estimate firm size category from AUM (in dollars)."""
    if aum is None:
        return "unknown"
    if aum < 500_000_000:
        return "small"
    elif aum < 5_000_000_000:
        return "mid"
    else:
        return "large"


def is_real_estate_focus(keywords: list[str]) -> bool:
    """Check if investment focus keywords suggest real estate."""
    re_terms = {
        "real estate", "realty", "property", "properties",
        "reit", "multifamily", "commercial real estate",
        "residential", "industrial real estate", "hospitality",
        "mixed-use", "development", "land",
    }
    for kw in keywords:
        if any(term in kw.lower() for term in re_terms):
            return True
    return False


def is_pe_focus(keywords: list[str]) -> bool:
    """Check if investment focus keywords suggest private equity."""
    pe_terms = {
        "private equity", "buyout", "leveraged", "growth equity",
        "venture", "mezzanine", "distressed", "turnaround",
        "fund of funds", "secondary", "co-investment",
    }
    for kw in keywords:
        if any(term in kw.lower() for term in pe_terms):
            return True
    return False
