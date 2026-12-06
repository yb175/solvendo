from datetime import date
from pathlib import Path

import pytest

from reconciler.loader import RawRecord, load_register
from reconciler.normalization import normalize_record


@pytest.mark.parametrize(
    ("name", "full", "core", "legal_form"),
    [
        ("MAHENUST  & Sons Pvt. Ltd.", "mahenust and sons private limited",
         "mahenust and sons", "private limited"),
        ("Jetty Bros. Intl. Trading K.K.", "jetty brothers international trading kk",
         "jetty brothers international trading", "kk"),
        ("Lororn Cables Pte. Limited", "lororn cables pte ltd", "lororn cables", "pte ltd"),
        ("Ｃａｆé G.m.b.H.", "café gmbh", "café", "gmbh"),
        ("Limited Edition", "limited edition", "limited edition", None),
        (" \t", None, None, None),
    ],
)
def test_name_views(name: str, full: str | None, core: str | None,
                    legal_form: str | None) -> None:
    raw = RawRecord("A000001", name, "", "", "", "", "")
    result = normalize_record(raw)

    assert result.raw == raw
    assert (result.full_name, result.core_name, result.legal_form) == (full, core, legal_form)
    assert result.tokens == (tuple(core.split()) if core else ())


@pytest.mark.parametrize(
    ("value", "year", "dates"),
    [
        ("08/06/1986", 1986, (date(1986, 6, 8), date(1986, 8, 6))),
        ("09/21/2023", 2023, (date(2023, 9, 21),)),
        ("21/09/2023", 2023, (date(2023, 9, 21),)),
        ("08/08/1986", 1986, (date(1986, 8, 8),)),
        ("2000-02-29", 2000, (date(2000, 2, 29),)),
        ("2 Nov 1973", 1973, (date(1973, 11, 2),)),
        ("1957", 1957, ()),
        ("31/02/1990", None, ()),
        ("0000-00-00", None, ()),
        ("N/A", None, ()),
        ("", None, ()),
    ],
)
def test_incorporation_precision(value: str, year: int | None, dates: tuple[date, ...]) -> None:
    raw = RawRecord("A000001", "", "", "", "", value, "")
    result = normalize_record(raw)

    assert (result.year, result.possible_dates) == (year, dates)


def test_city_alias_with_jurisdiction() -> None:
    raw = RawRecord("A000001", "", " sg ", "SIN", "", "", "")
    result = normalize_record(raw)
    assert (result.jurisdiction, result.city, result.address) == ("SG", "singapore", None)


def test_does_not_guess_city_alias_without_valid_jurisdiction() -> None:
    raw = RawRecord("A000001", "", "???", "KOL", "", "", "")
    result = normalize_record(raw)
    assert (result.jurisdiction, result.city) == (None, "kol")


@pytest.mark.parametrize(
    ("country", "city", "expected"),
    [("FR", "TOU", "toulouse"), ("NL", "AMS", "amsterdam"),
     ("GB", "MAN", "manchester"), ("US", "MAN", "man"), ("", "MAN", "man")],
)
def test_reviewed_city_aliases_are_country_scoped(country: str, city: str, expected: str) -> None:
    raw = RawRecord("A000001", "", country, city, "", "", "")
    assert normalize_record(raw).city == expected


@pytest.mark.parametrize(
    ("country", "name", "core", "form"),
    [("IN", "Aster P. Ltd", "aster", "private limited"),
     ("SG", "Aster Pet. Ltd.", "aster", "pte ltd"),
     ("GB", "Aster Pet Ltd", "aster pet", "limited"),
     ("", "Aster P Ltd", "aster p", "limited")],
)
def test_local_legal_suffixes_preserve_other_country_names(
    country: str, name: str, core: str, form: str
) -> None:
    raw = RawRecord("A000001", name, country, "", "", "", "")
    result = normalize_record(raw)
    assert (result.core_name, result.legal_form) == (core, form)
    assert result.raw.name == name


def test_recovers_address_inside_city_only_when_locality_is_known() -> None:
    known = RawRecord("A000001", "", "IN", "217 Trade Centre, Bengaluru", "", "", "")
    unknown = RawRecord("A000002", "", "IN", "217 Trade Centre, Other City", "", "", "")
    result = normalize_record(known)
    assert (result.city, result.address) == ("bengaluru", "217 trade centre bengaluru")
    assert result.raw.city == "217 Trade Centre, Bengaluru"
    assert normalize_record(unknown).address is None


def test_normalizes_a_record_loaded_from_csv(tmp_path: Path) -> None:
    source = tmp_path / "register_a.csv"
    source.write_text(
        "record_id,name,jurisdiction,city,address_line,incorporated,registry_ref\n"
        'A000001,Ravan Metals Co Ltd,JP,"34 Compound, Osaka",Osaka,08/06/1986,A56720342\n',
        encoding="utf-8",
    )
    raw, = load_register(source, "A")
    result = normalize_record(raw)

    assert result.raw == RawRecord(
        "A000001", "Ravan Metals Co Ltd", "JP", "34 Compound, Osaka", "Osaka",
        "08/06/1986", "A56720342",
    )
    assert (result.full_name, result.core_name) == ("ravan metals co ltd", "ravan metals")
    assert (result.city, result.address) == ("osaka", "34 compound osaka")
    assert result.possible_dates == (date(1986, 6, 8), date(1986, 8, 6))


def test_does_not_swap_city_when_address_does_not_repeat_it() -> None:
    raw = RawRecord("A000001", "", "JP", "34 Compound, Osaka", "Tokyo", "", "")
    result = normalize_record(raw)
    assert (result.city, result.address) == ("34 compound osaka", "tokyo")
