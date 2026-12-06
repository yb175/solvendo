# PR 4: Pair comparison features

`reconciler.similarity.compare_records(a, b)` compares two normalized records. It does not make a match decision or read labels, IDs, or reference values as features.

- Full name uses RapidFuzz ratio; core name uses normalized Levenshtein similarity and a token-sort ratio. Address text also has a token-sort score. All scores are on a 0–1 scale; missing inputs give `None`, not zero.
- Jurisdiction, legal form, city, address, and incorporation each have an explicit comparison state. A year-only value and a full date in that year are compatible. Two ambiguous dates are compatible if they share a possible date, not an exact agreement. A city-only address can be compatible with a longer address ending in the same known city. A text conflict means the available values differ, not that the pair must be rejected.

## Offline runtime dependency

From the repository root using CPython 3.12 on x86-64 Linux with glibc 2.27 or newer:

```sh
python3 -m venv .venv
.venv/bin/python -m pip --isolated install --no-index \
  --find-links vendor/wheels --require-hashes -r requirements.txt
```

The pinned RapidFuzz wheel and its license are included in the repository (the license is inside the wheel). Installation was verified in a fresh virtual environment with a separate network namespace (`unshare -Urn`). Other Python versions, architectures, and libc implementations are not covered by this wheel. `pytest` is a separate development dependency, not required at runtime.

## Verification

- All 53 pytest tests passed, including extraction through CSV ingestion, normalization, and candidate retrieval.
- With one CPU core on the supplied inputs, loading, normalization, and index construction took 3.88 seconds. Retrieving candidates and extracting features for all 6,069,685 pairs took 38.06 seconds, for 41.94 seconds total in that run. The measurement discarded each result immediately and did not include classification or file output. It does not verify the final 90-second limit.
