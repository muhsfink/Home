"""Data models for PE/Real Estate sponsor contacts."""

from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict
from datetime import datetime
from enum import Enum
from typing import Optional


class FirmType(str, Enum):
    PRIVATE_EQUITY = "private_equity"
    REAL_ESTATE = "real_estate"
    BOTH = "both"


class FirmSize(str, Enum):
    SMALL = "small"        # < $500M AUM
    MID = "mid"            # $500M - $5B AUM
    LARGE = "large"        # > $5B AUM
    UNKNOWN = "unknown"


class VerificationStatus(str, Enum):
    VERIFIED = "verified"
    PARTIAL = "partial"
    UNVERIFIED = "unverified"


class DataSource(str, Enum):
    SEC_EDGAR = "sec_edgar"
    SEC_FORM_D = "sec_form_d"
    FINRA = "finra"
    STATE_REGISTRY = "state_registry"
    COMPANY_WEBSITE = "company_website"
    PRESS_RELEASE = "press_release"
    MANUAL = "manual"


@dataclass
class Address:
    street: str = ""
    city: str = ""
    state: str = ""
    zip_code: str = ""
    country: str = "US"

    def __str__(self) -> str:
        parts = [p for p in [self.street, self.city, self.state, self.zip_code] if p]
        return ", ".join(parts)


@dataclass
class ContactPerson:
    first_name: str = ""
    last_name: str = ""
    title: str = ""
    email: str = ""
    phone: str = ""
    linkedin_url: str = ""
    source: str = ""
    verified: bool = False

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()


@dataclass
class Firm:
    name: str
    crd_number: str = ""
    sec_file_number: str = ""
    cik: str = ""
    firm_type: FirmType = FirmType.PRIVATE_EQUITY
    firm_size: FirmSize = FirmSize.UNKNOWN
    aum: Optional[float] = None
    address: Address = field(default_factory=Address)
    phone: str = ""
    website: str = ""
    contacts: list[ContactPerson] = field(default_factory=list)
    sources: list[DataSource] = field(default_factory=list)
    verification_status: VerificationStatus = VerificationStatus.UNVERIFIED
    investment_focus: list[str] = field(default_factory=list)
    fund_count: int = 0
    date_founded: str = ""
    date_scraped: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    raw_data: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["firm_type"] = self.firm_type.value
        d["firm_size"] = self.firm_size.value
        d["verification_status"] = self.verification_status.value
        d["sources"] = [s.value for s in self.sources]
        return d

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2, default=str)

    def merge(self, other: Firm) -> None:
        """Merge data from another Firm record into this one."""
        if other.crd_number and not self.crd_number:
            self.crd_number = other.crd_number
        if other.sec_file_number and not self.sec_file_number:
            self.sec_file_number = other.sec_file_number
        if other.cik and not self.cik:
            self.cik = other.cik
        if other.aum and (not self.aum or other.aum > self.aum):
            self.aum = other.aum
        if other.phone and not self.phone:
            self.phone = other.phone
        if other.website and not self.website:
            self.website = other.website
        if other.address.street and not self.address.street:
            self.address = other.address
        if other.date_founded and not self.date_founded:
            self.date_founded = other.date_founded

        existing_names = {c.full_name for c in self.contacts}
        for contact in other.contacts:
            if contact.full_name not in existing_names:
                self.contacts.append(contact)
                existing_names.add(contact.full_name)

        self.sources = list(set(self.sources) | set(other.sources))
        self.investment_focus = list(set(self.investment_focus) | set(other.investment_focus))

        if other.fund_count > self.fund_count:
            self.fund_count = other.fund_count
