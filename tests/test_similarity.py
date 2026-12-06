from pathlib import Path

import pytest

from reconciler.indexing import CandidateIndex
from reconciler.loader import RawRecord, load_register
from reconciler.normalization import NormalizedRecord, normalize_record
from reconciler.similarity import Comparison, compare_records


def record(
    name: str = "", country: str = "", city: str = "", address: str = "", date: str = ""
) -> NormalizedRecord:
    return normalize_record(RawRecord("A000001", name, country, city, address, date, ""))


def test_name_scores_capture_order_and_spelling() -> None:
    reordered = compare_records(record("Acme Metals Ltd"), record("Metals Acme Ltd"))
    assert reordered.token_similarity == 1.0
    assert 0.0 < reordered.core_name_similarity < 1.0
    assert 0.0 < reordered.full_name_similarity < 1.0

    typo = compare_records(record("Acme"), record("Acne"))
    assert typo.core_name_similarity == pytest.approx(0.75)


def test_missing_scores_are_not_zero_scores() -> None:
    missing = compare_records(record(), record("Acme", "GB", "London", "9 Wharf"))
    assert missing.full_name_similarity is None
    assert missing.core_name_similarity is None
    assert missing.token_similarity is None
    assert missing.address_similarity is None
    assert missing.jurisdiction == missing.city == missing.address == Comparison.UNKNOWN
    assert missing.legal_form == Comparison.UNKNOWN

    different = compare_records(record("abc"), record("xyz"))
    assert different.core_name_similarity == 0.0


@pytest.mark.parametrize(
    ("a", "b", "expected"),
    [
        ("2001", "2001", Comparison.AGREEMENT),
        ("2001", "2001-12-31", Comparison.COMPATIBLE),
        ("08/06/1986", "1986-08-06", Comparison.COMPATIBLE),
        ("08/06/1986", "08/06/1986", Comparison.COMPATIBLE),
        ("1986-08-06", "6 Aug 1986", Comparison.AGREEMENT),
        ("08/06/1986", "1986-07-06", Comparison.CONFLICT),
        ("1986", "1987", Comparison.CONFLICT),
        ("31/02/1990", "1990", Comparison.UNKNOWN),
    ],
)
def test_compares_dates_at_available_precision(a: str, b: str, expected: Comparison) -> None:
    assert compare_records(record(date=a), record(date=b)).incorporated == expected
    assert compare_records(record(date=b), record(date=a)).incorporated == expected


def test_location_alias_and_city_only_address() -> None:
    features = compare_records(
        record("Acme Ltd", "SG", "SIN", "Singapore"),
        record("Acme LLC", "SG", "Singapore", "9 Wharf, Singapore"),
    )
    assert features.jurisdiction == features.city == Comparison.AGREEMENT
    assert features.address == Comparison.COMPATIBLE
    assert 0.0 < features.address_similarity < 1.0
    assert features.legal_form == Comparison.CONFLICT


def test_city_alias_uses_other_jurisdiction_only_when_one_is_missing() -> None:
    abbreviated = record("Acme", "", "DUS")
    spelled_out = record("Acme", "DE", "Dusseldorf")
    assert compare_records(abbreviated, spelled_out).city is Comparison.AGREEMENT
    assert compare_records(spelled_out, abbreviated).jurisdiction is Comparison.UNKNOWN
    assert compare_records(record("Acme", "NL", "DUS"), spelled_out).city is Comparison.CONFLICT
    assert compare_records(abbreviated, record("Acme", "", "Dusseldorf")).city is Comparison.CONFLICT


def test_features_preserve_conflicts_for_same_name_csv_candidate(tmp_path: Path) -> None:
    a, b = tmp_path / "a.csv", tmp_path / "b.csv"
    header = "record_id,name,jurisdiction,city,address_line,incorporated,registry_ref\n"
    a.write_text(header + "A000001,Acme Ltd,GB,London,9 Wharf,2001,A12345678\n", encoding="utf-8")
    b.write_text(header + "B000001,Acme Limited,DE,Berlin,82 Tower,2012,B12345678\n",
                 encoding="utf-8")
    left, = (normalize_record(raw) for raw in load_register(a, "A"))
    right = {raw.record_id: normalize_record(raw) for raw in load_register(b, "B")}
    candidate_id, = CandidateIndex(right.values()).search(left).ids
    features = compare_records(left, right[candidate_id])

    assert candidate_id == "B000001"
    assert features.full_name_similarity == features.core_name_similarity == 1.0
    assert features.legal_form == Comparison.AGREEMENT
    assert features.jurisdiction == features.city == Comparison.CONFLICT
    assert features.address == features.incorporated == Comparison.CONFLICT
