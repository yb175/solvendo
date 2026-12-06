"""Evaluate headerless predictions against the labeled part of a sample key."""

import argparse
import csv
import re
import sys
from dataclasses import dataclass
from pathlib import Path

Pair = tuple[str, str]


@dataclass(frozen=True)
class Verification:
    labeled_a_count: int
    correct: int
    false_positives: set[Pair]
    false_negatives: set[Pair]
    ignored_predictions: int
    no_match_rows_with_predictions: int
    no_match_rows: int

    @property
    def precision(self) -> float | None:
        denominator = self.correct + len(self.false_positives)
        return self.correct / denominator if denominator else None

    @property
    def recall(self) -> float | None:
        denominator = self.correct + len(self.false_negatives)
        return self.correct / denominator if denominator else None


def _read_pairs(path: Path, *, key: bool) -> set[Pair]:
    pairs: set[Pair] = set()
    with path.open(encoding="utf-8", newline="") as file:
        reader = csv.reader(file, strict=True)
        try:
            if key and next(reader, []) != ["a_record_id", "b_record_id"]:
                raise ValueError(f"{path}: expected a_record_id,b_record_id header")
            for row in reader:
                location = f"{path}: line {reader.line_num}"
                if len(row) != 2:
                    raise ValueError(f"{location}: expected two fields")
                a_id, b_id = row
                if not re.fullmatch(r"A[0-9]{6}", a_id) or not (
                    re.fullmatch(r"B[0-9]{6}", b_id) or (key and b_id == "")
                ):
                    raise ValueError(f"{location}: invalid record IDs")
                pair = (a_id, b_id)
                if pair in pairs:
                    raise ValueError(f"{location}: duplicate row {pair}")
                pairs.add(pair)
        except csv.Error as error:
            raise ValueError(f"{path}: line {reader.line_num}: malformed CSV: {error}") from error
    return pairs


def verify(predictions_path: Path, key_path: Path) -> Verification:
    labels = _read_pairs(key_path, key=True)
    if not labels:
        raise ValueError(f"{key_path}: no labeled rows")
    positives = {(a, b) for a, b in labels if b}
    no_match = {a for a, b in labels if not b}
    positive_a = {a for a, _ in positives}
    if overlap := positive_a & no_match:
        raise ValueError(f"{key_path}: {min(overlap)} is labeled both matched and unmatched")

    labeled_a = positive_a | no_match
    predictions = _read_pairs(predictions_path, key=False)
    covered = {(a, b) for a, b in predictions if a in labeled_a}
    false_positives = covered - positives
    return Verification(
        labeled_a_count=len(labeled_a),
        correct=len(covered & positives),
        false_positives=false_positives,
        false_negatives=positives - covered,
        ignored_predictions=len(predictions) - len(covered),
        no_match_rows_with_predictions=len({a for a, _ in false_positives} & no_match),
        no_match_rows=len(no_match),
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("matches_csv", type=Path)
    parser.add_argument("sample_key_csv", type=Path)
    args = parser.parse_args()
    try:
        report = verify(args.matches_csv, args.sample_key_csv)
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1

    print(f"Labeled A rows: {report.labeled_a_count:,}")
    print(f"Predictions excluded (unlabeled A): {report.ignored_predictions:,}")
    print(f"True positives: {report.correct:,}")
    print(f"False positives: {len(report.false_positives):,}")
    print(f"False negatives: {len(report.false_negatives):,}")
    print(f"No-match A rows given predictions: {report.no_match_rows_with_predictions:,}"
          f" / {report.no_match_rows:,}")
    for name, score in (("Precision", report.precision), ("Recall", report.recall)):
        print(f"{name}: {score:.2%}" if score is not None else f"{name}: n/a (zero denominator)")
    for label, examples in (("False positive", report.false_positives),
                            ("False negative", report.false_negatives)):
        for a_id, b_id in sorted(examples)[:5]:
            print(f"{label}: {a_id},{b_id}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
