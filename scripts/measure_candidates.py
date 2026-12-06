"""Measure retrieval cost and sample-key recall from the repository root.

Run with `python3 -m scripts.measure_candidates`. Labels are read only here.
"""

import csv
from collections import Counter, defaultdict
from math import ceil
from pathlib import Path
from statistics import median
from time import perf_counter

from reconciler.indexing import CandidateIndex, Path as RetrievalPath
from reconciler.loader import load_register
from reconciler.normalization import normalize_record


def main() -> None:
    dataset = Path("dataset")
    a = [normalize_record(raw) for raw in load_register(dataset / "register_a.csv", "A")]
    b = [normalize_record(raw) for raw in load_register(dataset / "register_b.csv", "B")]
    positives: dict[str, set[str]] = defaultdict(set)
    with (dataset / "sample_key.csv").open(encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            if row["b_record_id"]:
                positives[row["a_record_id"]].add(row["b_record_id"])

    start = perf_counter()
    index = CandidateIndex(b)
    print(f"Index build: {perf_counter() - start:.2f}s", flush=True)

    sizes: list[int] = []
    visited = found = 0
    unique: Counter[RetrievalPath] = Counter()
    start = perf_counter()
    for record in a:
        result = index.search(record)
        candidates = result.ids
        sizes.append(len(candidates))
        visited += result.postings_visited
        for target in positives.get(record.raw.record_id, ()):
            paths = [path for path, ids in result.by_path.items() if target in ids]
            if paths:
                found += 1
                if len(paths) == 1:
                    unique[paths[0]] += 1
    print(f"Lookups, union, and metric collection: {perf_counter() - start:.2f}s")

    sizes.sort()
    total = sum(map(len, positives.values()))
    print(f"Postings visited: {visited:,}; unique candidate pairs: {sum(sizes):,}")
    p95 = sizes[ceil(0.95 * len(sizes)) - 1]
    print(f"Candidates per A: median {median(sizes):g}, p95 {p95}, max {sizes[-1]}")
    print(f"Sample recall: {found:,}/{total:,} ({found / total:.2%})")
    for path in ("name", "token", "trigram", "metadata"):
        kept = found - unique[path]
        print(f"Without {path}: {kept:,}/{total:,} ({kept / total:.2%})")


if __name__ == "__main__":
    main()
