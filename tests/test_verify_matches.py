import subprocess
import sys
from pathlib import Path

import pytest

from scripts.verify_matches import verify

HEADER = "a_record_id,b_record_id\n"


def test_scores_only_labeled_a_rows(tmp_path: Path) -> None:
    key, matches = tmp_path / "key.csv", tmp_path / "matches.csv"
    key.write_text(
        HEADER + "A000001,B000001\nA000001,B000002\nA000002,\n", encoding="utf-8"
    )
    matches.write_text(
        "A000001,B000001\nA000002,B000003\nA000003,B000004\n", encoding="utf-8"
    )
    report = verify(matches, key)

    assert report.correct == 1
    assert report.false_positives == {("A000002", "B000003")}
    assert report.false_negatives == {("A000001", "B000002")}
    assert report.ignored_predictions == 1
    assert report.no_match_rows_with_predictions == 1
    assert report.precision == report.recall == 0.5


@pytest.mark.parametrize(
    ("data", "message"),
    [
        (HEADER, "invalid record IDs"),
        ("A000001,\n", "invalid record IDs"),
        ("A000001,B000001,extra\n", "expected two fields"),
        ("A000001,B000001\nA000001,B000001\n", "duplicate row"),
    ],
)
def test_rejects_invalid_predictions(tmp_path: Path, data: str, message: str) -> None:
    key, matches = tmp_path / "key.csv", tmp_path / "matches.csv"
    key.write_text(HEADER + "A000001,B000001\n", encoding="utf-8")
    matches.write_text(data, encoding="utf-8")
    with pytest.raises(ValueError, match=message):
        verify(matches, key)


def test_rejects_contradictory_labels(tmp_path: Path) -> None:
    key, matches = tmp_path / "key.csv", tmp_path / "matches.csv"
    key.write_text(HEADER + "A000001,\nA000001,B000001\n", encoding="utf-8")
    matches.write_text("", encoding="utf-8")
    with pytest.raises(ValueError, match="both matched and unmatched"):
        verify(matches, key)


def test_empty_predictions_have_undefined_precision(tmp_path: Path) -> None:
    key, matches = tmp_path / "key.csv", tmp_path / "matches.csv"
    key.write_text(HEADER + "A000001,B000001\n", encoding="utf-8")
    matches.write_text("", encoding="utf-8")
    report = verify(matches, key)
    assert report.precision is None
    assert report.recall == 0.0


def test_cli_reports_metrics_and_examples(tmp_path: Path) -> None:
    script = Path(__file__).resolve().parents[1] / "scripts" / "verify_matches.py"
    key, matches = tmp_path / "key.csv", tmp_path / "matches.csv"
    key.write_text(HEADER + "A000001,B000001\n", encoding="utf-8")
    matches.write_text("A000001,B000002\n", encoding="utf-8")
    run = subprocess.run(
        [sys.executable, str(script), str(matches), str(key)],
        capture_output=True, text=True, check=True, cwd=tmp_path,
    )
    assert "Precision: 0.00%" in run.stdout
    assert "Recall: 0.00%" in run.stdout
    assert "False positive: A000001,B000002" in run.stdout
    assert "False negative: A000001,B000001" in run.stdout
