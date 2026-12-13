"""Paths and settings shared by the whole tracker."""

import tomllib
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
CONFIG_FILE = ROOT / "companies.toml"
LISTINGS_FILE = ROOT / "listings.json"
ARCHIVE_FILE = ROOT / "archive.json"
README_FILE = ROOT / "README.md"

TIMEZONE = ZoneInfo("America/Toronto")

SUPPORTED_ATS = {"greenhouse", "lever", "ashby"}


@dataclass
class Board:
    name: str
    ats: str
    slug: str

    @property
    def key(self):
        return f"{self.ats}:{self.slug}"


@dataclass
class Settings:
    term_start: tuple = (2027, 5)
    term_end: tuple = (2029, 2)
    archive_after_days: int = 30
    max_close_ratio: float = 0.5
    simplify_urls: list = field(default_factory=list)
    boards: list = field(default_factory=list)


def _year_month(text):
    year, month = text.split("-")
    return int(year), int(month)


def load_settings(path=CONFIG_FILE):
    with open(path, "rb") as f:
        raw = tomllib.load(f)

    s = raw.get("settings", {})
    boards = []
    for b in raw.get("boards", []):
        if b["ats"] not in SUPPORTED_ATS:
            raise ValueError(f"Unknown ats '{b['ats']}' for {b['name']}")
        boards.append(Board(name=b["name"], ats=b["ats"], slug=b["slug"]))

    return Settings(
        term_start=_year_month(s.get("term_start", "2027-05")),
        term_end=_year_month(s.get("term_end", "2029-02")),
        archive_after_days=s.get("archive_after_days", 30),
        max_close_ratio=s.get("max_close_ratio", 0.5),
        simplify_urls=s.get("simplify_urls", []),
        boards=boards,
    )


def today():
    """Today's date in Toronto time."""
    return datetime.now(TIMEZONE).date()


def to_date(value):
    """Turn a timestamp (seconds or ms) or an ISO string into 'YYYY-MM-DD'."""
    if value in (None, ""):
        return None
    if isinstance(value, (int, float)):
        if value > 10**11:  # milliseconds
            value = value / 1000
        return datetime.fromtimestamp(value, TIMEZONE).date().isoformat()
    text = str(value)
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00")).astimezone(TIMEZONE).date().isoformat()
    except ValueError:
        try:
            return date.fromisoformat(text[:10]).isoformat()
        except ValueError:
            return None
