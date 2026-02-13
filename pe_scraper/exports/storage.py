"""Data storage and export module.

Stores scraped firm data in SQLite and supports export to CSV, JSON, and Excel.
"""

import csv
import json
import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Optional

from pe_scraper.models.contact import (
    Address, ContactPerson, DataSource, Firm, FirmSize, FirmType,
    VerificationStatus,
)

logger = logging.getLogger(__name__)

DEFAULT_DB_PATH = "pe_contacts.db"
DEFAULT_EXPORT_DIR = "exports"


class FirmStorage:
    """SQLite-backed storage for firm data with deduplication."""

    def __init__(self, db_path: str = DEFAULT_DB_PATH):
        self.db_path = db_path
        self._ensure_db()

    def _ensure_db(self) -> None:
        """Create the database and tables if they don't exist."""
        try:
            import sqlite_utils
            self.db = sqlite_utils.Database(self.db_path)
        except ImportError:
            import sqlite3
            self._conn = sqlite3.connect(self.db_path)
            self._conn.row_factory = sqlite3.Row
            self._create_tables_raw()
            self.db = None
            return

        # Create tables using sqlite-utils
        if "firms" not in self.db.table_names():
            self.db["firms"].create({
                "id": int,
                "name": str,
                "crd_number": str,
                "sec_file_number": str,
                "cik": str,
                "firm_type": str,
                "firm_size": str,
                "aum": float,
                "street": str,
                "city": str,
                "state": str,
                "zip_code": str,
                "country": str,
                "phone": str,
                "website": str,
                "sources": str,
                "verification_status": str,
                "investment_focus": str,
                "fund_count": int,
                "date_founded": str,
                "date_scraped": str,
            }, pk="id")
            self.db["firms"].create_index(["name"], if_not_exists=True)
            self.db["firms"].create_index(["crd_number"], if_not_exists=True)
            self.db["firms"].create_index(["cik"], if_not_exists=True)

        if "contacts" not in self.db.table_names():
            self.db["contacts"].create({
                "id": int,
                "firm_id": int,
                "first_name": str,
                "last_name": str,
                "title": str,
                "email": str,
                "phone": str,
                "linkedin_url": str,
                "source": str,
                "verified": int,
            }, pk="id", foreign_keys=[("firm_id", "firms")])
            self.db["contacts"].create_index(["firm_id"], if_not_exists=True)
            self.db["contacts"].create_index(["email"], if_not_exists=True)

    def _create_tables_raw(self) -> None:
        """Create tables using raw sqlite3 (fallback when sqlite-utils unavailable)."""
        cursor = self._conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS firms (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                crd_number TEXT,
                sec_file_number TEXT,
                cik TEXT,
                firm_type TEXT,
                firm_size TEXT,
                aum REAL,
                street TEXT,
                city TEXT,
                state TEXT,
                zip_code TEXT,
                country TEXT DEFAULT 'US',
                phone TEXT,
                website TEXT,
                sources TEXT,
                verification_status TEXT,
                investment_focus TEXT,
                fund_count INTEGER DEFAULT 0,
                date_founded TEXT,
                date_scraped TEXT
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS contacts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                firm_id INTEGER REFERENCES firms(id),
                first_name TEXT,
                last_name TEXT,
                title TEXT,
                email TEXT,
                phone TEXT,
                linkedin_url TEXT,
                source TEXT,
                verified INTEGER DEFAULT 0
            )
        """)
        self._conn.commit()

    def save_firm(self, firm: Firm) -> int:
        """Save a firm and its contacts. Returns the firm ID."""
        firm_data = {
            "name": firm.name,
            "crd_number": firm.crd_number,
            "sec_file_number": firm.sec_file_number,
            "cik": firm.cik,
            "firm_type": firm.firm_type.value,
            "firm_size": firm.firm_size.value,
            "aum": firm.aum,
            "street": firm.address.street,
            "city": firm.address.city,
            "state": firm.address.state,
            "zip_code": firm.address.zip_code,
            "country": firm.address.country,
            "phone": firm.phone,
            "website": firm.website,
            "sources": ",".join(s.value for s in firm.sources),
            "verification_status": firm.verification_status.value,
            "investment_focus": ",".join(firm.investment_focus),
            "fund_count": firm.fund_count,
            "date_founded": firm.date_founded,
            "date_scraped": firm.date_scraped,
        }

        if self.db:
            # Check for existing by CRD or CIK
            existing = self._find_existing(firm)
            if existing:
                firm_id = existing["id"]
                self.db["firms"].update(firm_id, firm_data)
            else:
                result = self.db["firms"].insert(firm_data)
                firm_id = result.last_pk
        else:
            existing = self._find_existing_raw(firm)
            cursor = self._conn.cursor()
            if existing:
                firm_id = existing["id"]
                set_clause = ", ".join(f"{k} = ?" for k in firm_data.keys())
                cursor.execute(
                    f"UPDATE firms SET {set_clause} WHERE id = ?",
                    list(firm_data.values()) + [firm_id],
                )
            else:
                cols = ", ".join(firm_data.keys())
                placeholders = ", ".join("?" * len(firm_data))
                cursor.execute(
                    f"INSERT INTO firms ({cols}) VALUES ({placeholders})",
                    list(firm_data.values()),
                )
                firm_id = cursor.lastrowid
            self._conn.commit()

        # Save contacts
        for contact in firm.contacts:
            self._save_contact(firm_id, contact)

        return firm_id

    def _find_existing(self, firm: Firm) -> Optional[dict]:
        """Find an existing firm record by CRD, CIK, or name."""
        if firm.crd_number:
            rows = list(self.db["firms"].rows_where("crd_number = ?", [firm.crd_number]))
            if rows:
                return rows[0]
        if firm.cik:
            rows = list(self.db["firms"].rows_where("cik = ?", [firm.cik]))
            if rows:
                return rows[0]
        rows = list(self.db["firms"].rows_where("name = ?", [firm.name]))
        if rows:
            return rows[0]
        return None

    def _find_existing_raw(self, firm: Firm) -> Optional[dict]:
        """Find existing firm using raw sqlite3."""
        cursor = self._conn.cursor()
        if firm.crd_number:
            cursor.execute("SELECT * FROM firms WHERE crd_number = ?", [firm.crd_number])
            row = cursor.fetchone()
            if row:
                return dict(row)
        if firm.cik:
            cursor.execute("SELECT * FROM firms WHERE cik = ?", [firm.cik])
            row = cursor.fetchone()
            if row:
                return dict(row)
        cursor.execute("SELECT * FROM firms WHERE name = ?", [firm.name])
        row = cursor.fetchone()
        return dict(row) if row else None

    def _save_contact(self, firm_id: int, contact: ContactPerson) -> None:
        """Save a contact, avoiding duplicates."""
        contact_data = {
            "firm_id": firm_id,
            "first_name": contact.first_name,
            "last_name": contact.last_name,
            "title": contact.title,
            "email": contact.email,
            "phone": contact.phone,
            "linkedin_url": contact.linkedin_url,
            "source": contact.source,
            "verified": 1 if contact.verified else 0,
        }

        if self.db:
            # Check for duplicate
            if contact.email:
                existing = list(self.db["contacts"].rows_where(
                    "firm_id = ? AND email = ?", [firm_id, contact.email]
                ))
                if existing:
                    return
            elif contact.first_name and contact.last_name:
                existing = list(self.db["contacts"].rows_where(
                    "firm_id = ? AND first_name = ? AND last_name = ?",
                    [firm_id, contact.first_name, contact.last_name],
                ))
                if existing:
                    return
            self.db["contacts"].insert(contact_data)
        else:
            cursor = self._conn.cursor()
            if contact.email:
                cursor.execute(
                    "SELECT id FROM contacts WHERE firm_id = ? AND email = ?",
                    [firm_id, contact.email],
                )
                if cursor.fetchone():
                    return
            elif contact.first_name and contact.last_name:
                cursor.execute(
                    "SELECT id FROM contacts WHERE firm_id = ? AND first_name = ? AND last_name = ?",
                    [firm_id, contact.first_name, contact.last_name],
                )
                if cursor.fetchone():
                    return
            cols = ", ".join(contact_data.keys())
            placeholders = ", ".join("?" * len(contact_data))
            cursor.execute(
                f"INSERT INTO contacts ({cols}) VALUES ({placeholders})",
                list(contact_data.values()),
            )
            self._conn.commit()

    def get_all_firms(self) -> list[dict]:
        """Get all firms with their contacts."""
        if self.db:
            firms = list(self.db["firms"].rows)
        else:
            cursor = self._conn.cursor()
            cursor.execute("SELECT * FROM firms")
            firms = [dict(row) for row in cursor.fetchall()]

        for firm in firms:
            if self.db:
                firm["contacts"] = list(self.db["contacts"].rows_where(
                    "firm_id = ?", [firm["id"]]
                ))
            else:
                cursor = self._conn.cursor()
                cursor.execute("SELECT * FROM contacts WHERE firm_id = ?", [firm["id"]])
                firm["contacts"] = [dict(row) for row in cursor.fetchall()]

        return firms

    def get_firm_count(self) -> int:
        """Get total number of firms in the database."""
        if self.db:
            return self.db["firms"].count
        cursor = self._conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM firms")
        return cursor.fetchone()[0]

    def search_firms(self, query: str) -> list[dict]:
        """Search for firms by name."""
        if self.db:
            return list(self.db["firms"].rows_where(
                "name LIKE ?", [f"%{query}%"]
            ))
        cursor = self._conn.cursor()
        cursor.execute("SELECT * FROM firms WHERE name LIKE ?", [f"%{query}%"])
        return [dict(row) for row in cursor.fetchall()]

    def close(self) -> None:
        if not self.db and hasattr(self, "_conn"):
            self._conn.close()


class Exporter:
    """Export firm data to various formats."""

    def __init__(self, storage: FirmStorage, export_dir: str = DEFAULT_EXPORT_DIR):
        self.storage = storage
        self.export_dir = export_dir
        os.makedirs(export_dir, exist_ok=True)

    def export_csv(self, filename: str = "pe_contacts.csv") -> str:
        """Export all firms and contacts to CSV."""
        filepath = os.path.join(self.export_dir, filename)
        firms = self.storage.get_all_firms()

        with open(filepath, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                "Firm Name", "CRD Number", "SEC File Number", "CIK",
                "Firm Type", "Firm Size", "AUM",
                "Street", "City", "State", "Zip", "Country",
                "Firm Phone", "Website",
                "Contact Name", "Contact Title", "Contact Email",
                "Contact Phone", "Contact LinkedIn",
                "Sources", "Verification Status", "Investment Focus",
                "Date Scraped",
            ])

            for firm in firms:
                contacts = firm.get("contacts", [])
                if contacts:
                    for contact in contacts:
                        writer.writerow([
                            firm["name"], firm.get("crd_number", ""),
                            firm.get("sec_file_number", ""), firm.get("cik", ""),
                            firm.get("firm_type", ""), firm.get("firm_size", ""),
                            firm.get("aum", ""),
                            firm.get("street", ""), firm.get("city", ""),
                            firm.get("state", ""), firm.get("zip_code", ""),
                            firm.get("country", ""),
                            firm.get("phone", ""), firm.get("website", ""),
                            f"{contact.get('first_name', '')} {contact.get('last_name', '')}".strip(),
                            contact.get("title", ""), contact.get("email", ""),
                            contact.get("phone", ""), contact.get("linkedin_url", ""),
                            firm.get("sources", ""), firm.get("verification_status", ""),
                            firm.get("investment_focus", ""),
                            firm.get("date_scraped", ""),
                        ])
                else:
                    writer.writerow([
                        firm["name"], firm.get("crd_number", ""),
                        firm.get("sec_file_number", ""), firm.get("cik", ""),
                        firm.get("firm_type", ""), firm.get("firm_size", ""),
                        firm.get("aum", ""),
                        firm.get("street", ""), firm.get("city", ""),
                        firm.get("state", ""), firm.get("zip_code", ""),
                        firm.get("country", ""),
                        firm.get("phone", ""), firm.get("website", ""),
                        "", "", "", "", "",
                        firm.get("sources", ""), firm.get("verification_status", ""),
                        firm.get("investment_focus", ""),
                        firm.get("date_scraped", ""),
                    ])

        logger.info(f"Exported {len(firms)} firms to {filepath}")
        return filepath

    def export_json(self, filename: str = "pe_contacts.json") -> str:
        """Export all firms and contacts to JSON."""
        filepath = os.path.join(self.export_dir, filename)
        firms = self.storage.get_all_firms()

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(firms, f, indent=2, default=str)

        logger.info(f"Exported {len(firms)} firms to {filepath}")
        return filepath

    def export_excel(self, filename: str = "pe_contacts.xlsx") -> str:
        """Export all firms and contacts to Excel."""
        try:
            import pandas as pd
        except ImportError:
            logger.error("pandas is required for Excel export. Install with: pip install pandas openpyxl")
            raise

        filepath = os.path.join(self.export_dir, filename)
        firms = self.storage.get_all_firms()

        # Flatten firms + contacts
        rows = []
        for firm in firms:
            base = {
                "Firm Name": firm["name"],
                "CRD Number": firm.get("crd_number", ""),
                "SEC File Number": firm.get("sec_file_number", ""),
                "CIK": firm.get("cik", ""),
                "Firm Type": firm.get("firm_type", ""),
                "Firm Size": firm.get("firm_size", ""),
                "AUM": firm.get("aum", ""),
                "Street": firm.get("street", ""),
                "City": firm.get("city", ""),
                "State": firm.get("state", ""),
                "Zip": firm.get("zip_code", ""),
                "Phone": firm.get("phone", ""),
                "Website": firm.get("website", ""),
                "Sources": firm.get("sources", ""),
                "Verification": firm.get("verification_status", ""),
                "Investment Focus": firm.get("investment_focus", ""),
            }
            contacts = firm.get("contacts", [])
            if contacts:
                for c in contacts:
                    row = {**base}
                    row["Contact Name"] = f"{c.get('first_name', '')} {c.get('last_name', '')}".strip()
                    row["Contact Title"] = c.get("title", "")
                    row["Contact Email"] = c.get("email", "")
                    row["Contact Phone"] = c.get("phone", "")
                    row["Contact LinkedIn"] = c.get("linkedin_url", "")
                    rows.append(row)
            else:
                rows.append(base)

        df = pd.DataFrame(rows)
        df.to_excel(filepath, index=False, engine="openpyxl")
        logger.info(f"Exported {len(firms)} firms to {filepath}")
        return filepath
