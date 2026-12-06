"""Normalize company-register fields without changing the source record."""

import re
import unicodedata
from dataclasses import dataclass
from datetime import date

from reconciler.loader import RawRecord


@dataclass(frozen=True)
class NormalizedRecord:
    raw: RawRecord
    full_name: str | None
    core_name: str | None
    legal_form: str | None
    tokens: tuple[str, ...]
    jurisdiction: str | None
    city: str | None
    address: str | None
    year: int | None
    possible_dates: tuple[date, ...]


_NAME_WORDS = {"bros": "brothers", "intl": "international"}
_LEGAL_FORMS = {
    "private limited": ("private ltd", "pvt limited", "pvt ltd"),
    "pte ltd": ("pte limited",),
    "co ltd": ("co limited",),
    "limited": ("ltd",),
    "incorporated": ("inc",),
    "corporation": ("corp",),
    "kk": ("k k", "kabushiki kaisha"),
    "gmbh": ("g m b h",),
    "ag": ("a g",),
    "sarl": ("s a r l",),
    "sa": ("s a",),
    "bv": ("b v",),
    "nv": ("n v",),
    "plc": ("p l c",),
    "llc": ("l l c",),
    "fze": ("f z e",),
    "ltda": (),
}
_SUFFIXES = {
    alias: form for form, aliases in _LEGAL_FORMS.items() for alias in (form, *aliases)
}
_MAX_SUFFIX_WORDS = max(len(suffix.split()) for suffix in _SUFFIXES)
_LOCAL_SUFFIXES = {
    ("IN", "p ltd"): "private limited",
    ("SG", "pet ltd"): "pte ltd",
}

# shortcut: expand only reviewed three-letter aliases; add new cities with evidence.
_ALIAS_CITIES = {
    "AE": ("abu dhabi", "dubai", "sharjah"),
    "BR": ("belo horizonte", "curitiba", "rio de janeiro", "sao paulo"),
    "DE": ("berlin", "dusseldorf", "frankfurt", "hamburg", "koln", "munchen", "stuttgart"),
    "FR": ("lille", "lyon", "marseille", "nantes", "paris", "toulouse"),
    "GB": ("birmingham", "bristol", "edinburgh", "glasgow", "leeds", "london",
           "manchester", "sheffield"),
    "IN": ("ahmedabad", "bengaluru", "chennai", "delhi", "hyderabad", "indore", "jaipur",
           "kolkata", "mumbai", "pune", "surat"),
    "JP": ("fukuoka", "nagoya", "osaka", "tokyo", "yokohama"),
    "NL": ("amsterdam", "eindhoven", "rotterdam", "utrecht"),
    "SG": ("singapore",),
    "US": ("atlanta", "boston", "chicago", "dallas", "denver", "houston", "new york",
           "phoenix", "seattle"),
}
_CITY_ALIASES = {
    (country, city[:3]): city for country, cities in _ALIAS_CITIES.items() for city in cities
}
_MONTHS = {
    month: number
    for number, month in enumerate(
        ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"), 1
    )
}


def expand_city_alias(city: str | None, jurisdiction: str | None) -> str | None:
    """Expand a normalized city code only within a known jurisdiction."""
    if city is not None and jurisdiction is not None and len(city) == 3:
        return _CITY_ALIASES.get((jurisdiction, city), city)
    return city


def _text(value: str) -> str | None:
    value = unicodedata.normalize("NFKC", value).casefold()
    return " ".join(re.sub(r"[\W_]+", " ", value).split()) or None


def _name(value: str, jurisdiction: str | None) -> tuple[tuple[str, ...], str | None]:
    text = _text(unicodedata.normalize("NFKC", value).replace("&", " and "))
    tokens = tuple(_NAME_WORDS.get(word, word) for word in (text or "").split())
    for size in range(min(len(tokens), _MAX_SUFFIX_WORDS), 0, -1):
        suffix = " ".join(tokens[-size:])
        legal_form = _LOCAL_SUFFIXES.get((jurisdiction, suffix)) or _SUFFIXES.get(suffix)
        if legal_form:
            return tokens[:-size], legal_form
    return tokens, None


def _valid_dates(year: int, *month_days: tuple[int, int]) -> tuple[date, ...]:
    dates = set()
    for month, day in month_days:
        try:
            dates.add(date(year, month, day))
        except ValueError:
            continue
    return tuple(sorted(dates))


def _incorporation(value: str) -> tuple[int | None, tuple[date, ...]]:
    value = value.strip().casefold()
    if re.fullmatch(r"[0-9]{4}", value):
        return int(value) or None, ()
    if re.fullmatch(r"[0-9]{1,2}/[0-9]{1,2}/[0-9]{4}", value):
        first, second, year = map(int, value.split("/"))
        dates = _valid_dates(year, (first, second), (second, first))
    elif re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        year, month, day = map(int, value.split("-"))
        dates = _valid_dates(year, (month, day))
    elif re.fullmatch(r"[0-9]{1,2}\s+[a-z]{3}\s+[0-9]{4}", value):
        day_text, month_text, year_text = value.split()
        dates = _valid_dates(int(year_text), (_MONTHS.get(month_text, 0), int(day_text)))
    else:
        dates = ()
    return (dates[0].year if dates else None), dates


def normalize_record(raw: RawRecord) -> NormalizedRecord:
    """Return comparison-ready fields alongside the unchanged source record."""
    country = raw.jurisdiction.strip()
    jurisdiction = country.upper() if re.fullmatch(r"[A-Za-z]{2}", country) else None
    tokens, legal_form = _name(raw.name, jurisdiction)
    core = " ".join(tokens) or None
    full = " ".join(part for part in (core, legal_form) if part) or None
    city, address = _text(raw.city), _text(raw.address_line)
    street, separator, locality = raw.city.rpartition(",")
    if separator and re.match(r"\s*[0-9]+\s+\S", street):
        locality_city = _text(locality)
        if locality_city and (
            address == locality_city
            or (address is None and locality_city in _ALIAS_CITIES.get(jurisdiction or "", ()))
        ):
            city, address = locality_city, city
    city = expand_city_alias(city, jurisdiction)

    year, dates = _incorporation(raw.incorporated)
    return NormalizedRecord(
        raw, full, core, legal_form, tokens, jurisdiction, city, address, year, dates
    )
