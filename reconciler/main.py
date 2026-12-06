"""Command-line entry point for register reconciliation."""

import argparse
import csv
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile

from reconciler.indexing import CandidateIndex
from reconciler.loader import load_register
from reconciler.matcher import is_match
from reconciler.normalization import normalize_record
from reconciler.similarity import compare_records


def reconcile(path_a: Path, path_b: Path, output: Path) -> None:
    if output.resolve() in (path_a.resolve(), path_b.resolve()):
        raise ValueError("output must not be an input file")

    records_a = load_register(path_a, "A")
    records_b = {
        raw.record_id: normalize_record(raw) for raw in load_register(path_b, "B")
    }
    index = CandidateIndex(records_b.values())

    # Publish the output only after the entire run succeeds.
    with NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="", dir=output.parent, delete=False
    ) as file:
        temporary = Path(file.name)
        try:
            writer = csv.writer(file, lineterminator="\n")
            for raw in records_a:
                a = normalize_record(raw)
                accepted = [
                    b_id for b_id in index.search(a).ids
                    if is_match(compare_records(a, records_b[b_id]))
                ]
                writer.writerows((raw.record_id, b_id) for b_id in sorted(accepted))
            file.close()
            temporary.replace(output)
        finally:
            temporary.unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("register_a", type=Path)
    parser.add_argument("register_b", type=Path)
    parser.add_argument("matches_csv", type=Path)
    args = parser.parse_args()
    try:
        reconcile(args.register_a, args.register_b, args.matches_csv)
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
