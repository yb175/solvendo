from pathlib import Path

import pytest

from reconciler.indexing import CandidateIndex
from reconciler.loader import RawRecord, load_register
from reconciler.normalization import NormalizedRecord, normalize_record


def record(record_id: str, name: str = "", country: str = "", city: str = "",
           address: str = "", incorporated: str = "") -> NormalizedRecord:
    return normalize_record(RawRecord(record_id, name, country, city, address, incorporated, ""))


@pytest.mark.parametrize(
    ("path", "a", "b"),
    [
        ("name", record("A000001", "Acme Ltd."), record("B000001", "ACME LIMITED")),
        ("token", record("A000001", "Acme Warehousing"), record("B000001", "Acme Transit")),
        ("trigram", record("A000001", "Acmewave"), record("B000001", "Acmewvae")),
        ("metadata", record("A000001", address="9 Wharf"), record("B000001", address="9 Wharf")),
        ("metadata", record("A000001", "", "JP", "Osaka", "", "2001"),
         record("B000001", "", "JP", "Osaka", "", "2001-12-01")),
    ],
)
def test_retrieval_paths(path: str, a: NormalizedRecord, b: NormalizedRecord) -> None:
    result = CandidateIndex([b]).search(a)

    assert result.by_path[path] == {"B000001"}
    assert result.ids == {"B000001"}
    assert result.postings_visited >= 1


def test_no_lookup_for_blanks_or_incomplete_metadata() -> None:
    index = CandidateIndex([record("B000001", country="JP", city="Osaka")])

    for a in (record("A000001"), record("A000002", country="JP", city="Osaka")):
        result = index.search(a)
        assert result.ids == set()
        assert result.postings_visited == 0


def test_common_fragments_do_not_suppress_exact_name_hits() -> None:
    index = CandidateIndex(record(f"B{i:06}", "Acme Limited") for i in range(151))

    result = index.search(record("A000001", "Acme Ltd."))

    assert len(result.by_path["name"]) == 151
    assert result.by_path["token"] == result.by_path["trigram"] == set()
    assert result.ids == result.by_path["name"]


def test_load_normalize_and_union_distinct_candidates(tmp_path: Path) -> None:
    a, b = tmp_path / "a.csv", tmp_path / "b.csv"
    header = "record_id,name,jurisdiction,city,address_line,incorporated,registry_ref\n"
    a.write_text(header + "A000001,Acme Ltd,JP,Osaka,9 Wharf,,\n", encoding="utf-8")
    b.write_text(
        header + "B000001,Acme Limited,JP,Osaka,,,\nB000002,Zephyr,JP,Osaka,9 Wharf,,\n",
        encoding="utf-8",
    )
    index = CandidateIndex(normalize_record(raw) for raw in load_register(b, "B"))
    raw_a, = load_register(a, "A")
    result = index.search(normalize_record(raw_a))

    assert result.by_path == {
        "name": {"B000001"}, "token": {"B000001"}, "trigram": {"B000001"},
        "metadata": {"B000002"},
    }
    assert result.ids == {"B000001", "B000002"}
