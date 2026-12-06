import csv
import os
import subprocess
import sys
from pathlib import Path

import pytest

from reconciler.loader import RawRecord
from reconciler.matcher import is_match
from reconciler.normalization import NormalizedRecord, normalize_record
from reconciler.similarity import compare_records


def record(
    name: str, country: str = "", city: str = "", address: str = "", date: str = ""
) -> NormalizedRecord:
    return normalize_record(RawRecord("A000001", name, country, city, address, date, ""))


@pytest.mark.parametrize(
    ("a", "b", "expected"),
    [
        (record("Acme Ltd"), record("ACME LIMITED"), True),
        (record("Acme Ltd", "GB"), record("Acme Limited", "DE"), False),
        (record("Acme Ltd", date="2001"), record("Acme Limited", date="2012"), False),
        (record("Acme Ltd", city="London"), record("Acme Limited", city="Leeds"), False),
        (record("Acme Metals", city="London"), record("Acme Metalls", city="London"), True),
        (record("Acme Metals"), record("Acme Metalls"), False),
        (record("", address="9 Wharf", date="2001"),
         record("Zephyr", address="9 Wharf", date="2001-12-31"), True),
        (record("", address="9 Wharf"), record("Zephyr", address="9 Wharf"), False),
    ],
)
def test_match_rule(a: NormalizedRecord, b: NormalizedRecord, expected: bool) -> None:
    assert is_match(compare_records(a, b)) is expected


def test_strong_typo_needs_country_and_legal_agreement_when_other_fields_are_missing() -> None:
    a = record("Aster International Metals Ltd", "GB")
    typo = "Aster Internatonal Metals Limited"
    assert is_match(compare_records(a, record(typo, "GB")))
    assert not is_match(compare_records(a, record(typo)))
    assert not is_match(compare_records(a, record(typo, "DE")))
    assert not is_match(compare_records(a, record("Aster Internatonal Metals LLC", "GB")))


def test_moderate_name_requires_location_or_date_and_no_location_conflict() -> None:
    a = record("Acme Fasteners Ltd", "GB", "London", date="1999")
    typo = "Acme Fastns Ltd"
    assert is_match(compare_records(a, record(typo, "GB", "London")))
    assert is_match(compare_records(a, record(typo, "GB", date="1999-06-01")))
    assert not is_match(compare_records(a, record(typo, "GB")))
    assert not is_match(compare_records(a, record(typo, "GB", "Leeds", date="1999")))
    assert not is_match(compare_records(a, record(typo, "GB", "London", date="2000")))
    assert not is_match(compare_records(a, record("Acme Diamant Ltd", "GB", "London")))


def test_submission_command(tmp_path: Path) -> None:
    run = Path(__file__).resolve().parents[1] / "run.sh"
    env = {**os.environ, "PATH": f"{Path(sys.executable).parent}{os.pathsep}{os.environ['PATH']}"}
    header = "record_id,name,jurisdiction,city,address_line,incorporated,registry_ref\n"
    a, b, out = (tmp_path / filename for filename in ("a.csv", "b.csv", "matches.csv"))
    a.write_text(
        header + "A000001,Acme Limited,GB,London,9 Wharf,2001,\n"
        "A000002,Zephyr,GB,London,,2001,\n"
        "A000003,Aster Marine P Ltd,IN,BEN,,,\n",
        encoding="utf-8",
    )
    b.write_text(
        header + "B000001,Acme Ltd,GB,London,9 Wharf,2001-12-31,\n"
        "B000002,ACME LIMITED,GB,London,,,\n"
        "B000003,Acme Ltd,DE,Berlin,,2012,\n"
        "B000004,Aster Marine Private Limited,IN,Bengaluru,,,\n",
        encoding="utf-8",
    )
    command = [str(run), a.name, b.name, out.name]
    subprocess.run(command, cwd=tmp_path, env=env, check=True)
    with out.open(encoding="utf-8", newline="") as file:
        assert list(csv.reader(file)) == [
            ["A000001", "B000001"], ["A000001", "B000002"], ["A000003", "B000004"]
        ]

    previous = out.read_bytes()
    b.write_text(header + "B000001,Malformed row\n", encoding="utf-8")
    failed = subprocess.run(command, cwd=tmp_path, env=env, capture_output=True, text=True, check=False)
    assert failed.returncode != 0
    assert "b.csv: line 2: expected 7 fields" in failed.stderr
    assert out.read_bytes() == previous


def test_submission_refuses_to_overwrite_an_input(tmp_path: Path) -> None:
    from reconciler.main import reconcile

    source = tmp_path / "register_a.csv"
    source.write_text("source data", encoding="utf-8")
    with pytest.raises(ValueError, match="output must not be an input file"):
        reconcile(source, tmp_path / "register_b.csv", source)
    assert source.read_text(encoding="utf-8") == "source data"
