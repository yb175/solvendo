import csv
from pathlib import Path

import pytest

from reconciler.loader import RawRecord, load_register


HEADER = (
    "record_id,name,jurisdiction,city,address_line,incorporated,registry_ref\n"
)


@pytest.mark.parametrize(
    ("data", "message"),
    [
        ("", "line 1: expected header"),
        (HEADER.replace(",city", ""), "line 1: expected header"),
        (HEADER.replace(",city", ",name"), "line 1: expected header"),
        (HEADER + "A000001,Company\n", "line 2: expected 7 fields"),
        (HEADER + "A000001,Company,,,,,,extra\n", "line 2: expected 7 fields"),
        (HEADER + 'A000001,"Company,,,,,\n', "line 2: malformed CSV"),
        (HEADER + ",Company,,,,,\n", "line 2: invalid record_id"),
        (HEADER + "A12345,Company,,,,,\n", "line 2: invalid record_id"),
        (HEADER + "B000001,Company,,,,,\n", "line 2: invalid record_id"),
        (
            HEADER + "A000001,Company,,,,,\nA000001,Other company,,,,,\n",
            "line 3: duplicate record_id",
        ),
    ],
)
def test_rejects_invalid_register(tmp_path: Path, data: str, message: str) -> None:
    path = tmp_path / "register_a.csv"
    path.write_text(data, encoding="utf-8")

    with pytest.raises(ValueError) as error:
        load_register(path, "A")

    assert str(error.value).startswith(f"{path}: {message}")


def test_reads_columns_by_header(tmp_path: Path) -> None:
    path = tmp_path / "reordered.csv"
    path.write_text(
        "name,record_id,jurisdiction,city,address_line,incorporated,registry_ref\n"
        "Café S.A.,B000002,FR,Paris,,N/A,\n",
        encoding="utf-8",
    )

    assert load_register(path, "B") == [
        RawRecord("B000002", "Café S.A.", "FR", "Paris", "", "N/A", "")
    ]


def test_loads_both_registers_without_changing_raw_values(tmp_path: Path) -> None:
    path_a = tmp_path / "a.csv"
    path_b = tmp_path / "b.csv"
    for path, row in (
        (path_a, ["A000001", '  A&B "Ltd." ', "GB", "", "1 House, London", "-", ""]),
        (path_b, ["B000001", "", "", "London", "", "31/02/1990", "B12345678"]),
    ):
        with path.open("w", encoding="utf-8", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(HEADER.strip().split(","))
            writer.writerow(row)

    assert load_register(path_a, "A") == [
        RawRecord("A000001", '  A&B "Ltd." ', "GB", "", "1 House, London", "-", "")
    ]
    assert load_register(path_b, "B") == [
        RawRecord("B000001", "", "", "London", "", "31/02/1990", "B12345678")
    ]

    path_b.write_text(HEADER + "B000001,Too few fields\n", encoding="utf-8")
    with pytest.raises(ValueError, match="b.csv: line 2: expected 7 fields"):
        load_register(path_b, "B")
