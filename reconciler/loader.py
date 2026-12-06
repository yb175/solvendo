"""Read company registers without normalizing their field values."""

import csv
import re
from dataclasses import dataclass, fields
from pathlib import Path
from typing import Literal


@dataclass(frozen=True)
class RawRecord:
    record_id: str
    name: str
    jurisdiction: str
    city: str
    address_line: str
    incorporated: str
    registry_ref: str


_COLUMNS = {field.name for field in fields(RawRecord)}
_RECORD_ID = re.compile(r"[AB][0-9]{6}")


def load_register(path: Path, register: Literal["A", "B"]) -> list[RawRecord]:
    """Load a UTF-8 register, raising ValueError for malformed CSV or IDs."""
    records: list[RawRecord] = []
    seen_ids: set[str] = set()
    with path.open(encoding="utf-8", newline="") as file:
        reader = csv.reader(file, strict=True)
        try:
            header = next(reader, [])
            if len(header) != len(_COLUMNS) or set(header) != _COLUMNS:
                raise ValueError(
                    f"{path}: line 1: expected header with {sorted(_COLUMNS)}"
                )

            for row in reader:
                location = f"{path}: line {reader.line_num}"
                if len(row) != len(header):
                    raise ValueError(
                        f"{location}: expected {len(header)} fields, got {len(row)}"
                    )
                values = dict(zip(header, row))
                record_id = values["record_id"]
                if not (
                    _RECORD_ID.fullmatch(record_id) and record_id.startswith(register)
                ):
                    raise ValueError(f"{location}: invalid record_id {record_id!r}")
                if record_id in seen_ids:
                    raise ValueError(f"{location}: duplicate record_id {record_id!r}")
                seen_ids.add(record_id)
                records.append(RawRecord(**values))
        except csv.Error as error:
            raise ValueError(
                f"{path}: line {reader.line_num}: malformed CSV: {error}"
            ) from error
    return records
