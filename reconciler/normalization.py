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

# shortcut: only observed, jurisdiction-qualified aliases; expand with reviewed examples.
_CITY_ALIASES = {
    ("AE", "abu"): "abu dhabi",
    ("AE", "dub"): "dubai",
    ("AE", "sha"): "sharjah",
    ("DE", "dus"): "dusseldorf",
    ("DE", "kol"): "koln",
    ("DE", "mun"): "munchen",
    ("GB", "bir"): "birmingham",
    ("GB", "gla"): "glasgow",
    ("SG", "sin"): "singapore",
    ("US", "chi"): "chicago",
    ("US", "dal"): "dallas",
}
_MONTHS = {
    month: number
    for number, month in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)
}


def _text(value: str) -> str | None:
    value = unicodedata.normalize("NFKC", value).casefold()
    return " ".join(re.sub(r"[\W_]+", " ", value).split()) or None


def _name(value: str) -> tuple[tuple[str, ...], str | None]:
    text = _text(unicodedata.normalize("NFKC", value).replace("&", " and "))
    tokens = tuple(_NAME_WORDS.get(word, word) for word in (text or "").split())
    for size in range(min(len(tokens), _MAX_SUFFIX_WORDS), 0, -1):
        legal_form = _SUFFIXES.get(" ".join(tokens[-size:]))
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
    tokens, legal_form = _name(raw.name)
    core = " ".join(tokens) or None
    full = " ".join(part for part in (core, legal_form) if part) or None

    country = raw.jurisdiction.strip()
    jurisdiction = country.upper() if re.fullmatch(r"[A-Za-z]{2}", country) else None
    city, address = _text(raw.city), _text(raw.address_line)
    street, separator, locality = raw.city.rpartition(",")
    if (
        separator and address and address == _text(locality)
        and re.match(r"\s*[0-9]+\s+\S", street)
    ):
        city, address = address, city
    if city and jurisdiction:
        city = _CITY_ALIASES.get((jurisdiction, city), city)

    year, dates = _incorporation(raw.incorporated)
    return NormalizedRecord(
        raw, full, core, legal_form, tokens, jurisdiction, city, address, year, dates
    )
