# Implementation plan: six reviewable PRs

This plan follows the [problem statement](01-problem-statement.md), [dataset findings](02-EDA.md), and [system design](04-system-design.md). Each PR builds on the previous one, includes pytest unit and integration tests for the package or behavior it introduces, and leaves the existing suite passing. Use small, independent fixtures for test expectations. The supplied sample key is for development diagnostics only; it is not a runtime input or independent evidence of final accuracy.

## PR 1 — Data ingestion

- Add a CSV reader for both registers and a raw record representation for the seven input fields. Use the Python standard library; preserve source strings, including empty values, punctuation, and whitespace.
- Validate required headers, row width, and nonblank, correctly formed, unique IDs within the expected register. Fail with file and row context on malformed input instead of silently dropping records. Do not reject a structurally valid row because an optional field contains a bad date or an unusual value.
- **Unit tests:** quoted addresses with commas, empty fields, missing headers, malformed rows, wrong-register IDs, and duplicate IDs.
- **Integration tests:** read two temporary CSV files through the ingestion entry point and assert the exact raw records; verify a structurally invalid file fails clearly.
- **Review boundary:** no normalization, candidate search, or matching dependency.

## PR 2 — Data normalization

- Normalize each record once while preserving its raw fields. Produce full and core name views, legal form, and name tokens; normalize jurisdiction and location text without discarding the original city/address placement.
- Represent blanks and unusable values explicitly. Keep year-only precision and both valid interpretations of ambiguous slash dates; do not guess which date is correct. Preserve the raw registry reference without turning it into a matching signal.
- **Unit tests:** punctuation, whitespace and abbreviations, legal suffix preservation, city aliases, suspected city/address swaps, year-only dates, ambiguous dates, and invalid dates.
- **Integration tests:** load raw CSV fixtures using PR 1 and assert normalized records alongside unchanged raw values.
- **Review boundary:** transformations only; no candidate lookups or similarity scores.

## PR 3 — Candidate search

- Build all four retrieval paths on register B: exact normalized names, distinctive name tokens, character trigrams, and supporting metadata. The metadata path includes separate address lookup and a composite jurisdiction/city/year lookup when usable.
- Union and deduplicate B IDs per A row. Do not skip other paths after an exact hit, treat blanks as matching keys, or force one candidate per A row. Track the cost of common postings before introducing limits that could drop true links.
- **Unit tests:** retrieval through each path, overlap deduplication, blank keys, empty results, and preservation of multiple candidates.
- **Integration tests:** run ingestion → normalization → retrieval on paired CSV fixtures, including a metadata-only candidate and a case where an exact-name candidate coexists with another candidate found by a different path.
- **Review evidence:** on the complete inputs, report index build and lookup time, postings visited, and candidate counts per row (median, 95th percentile, maximum). On the sample key, report candidate recall with all paths and with each path omitted in turn. These are retrieval metrics, not final matching metrics.

## PR 4 — Feature extraction

- Compute full-name, core-name, and token similarity for candidate pairs using the proposed RapidFuzz dependency. Pin the version and verify it can be installed from local artifacts without network access when introducing it; a lockfile alone does not satisfy this requirement.
- Compare legal form, jurisdiction, city, address, and incorporation date. Keep availability explicit and distinguish agreement, compatibility, conflict, and unknown for structured fields. Do not use registry references or sample labels as features.
- **Unit tests:** typo and token-order variations, missing evidence versus conflict, city aliases, year-only compatibility, and ambiguous or incompatible dates.
- **Integration tests:** retrieve candidates from CSV fixtures through PR 3, then assert their feature values or comparison states, including a superficially similar nonmatch.
- **Review boundary:** report evidence per pair; no acceptance thresholds or match output.

## PR 5 — Match classification and submission entry point

- Use the comparison features to accept or reject each pair. Separate strong conflicts from small spelling differences, and avoid treating missing data as a conflict. Establish a baseline decision rule and document the evidence for any threshold or hard rejection rule. Allow zero, one, or multiple accepted pairs per A row.
- Wire the runtime pipeline to `./run.sh register_a.csv register_b.csv matches.csv`. Write unique A/B ID pairs with no header; keep evaluation code and labels out of the runtime path.
- **Unit tests:** accepted and rejected pairs, weak or contradictory evidence, and no-match and multi-match behavior.
- **Integration tests:** run the command on paired CSV fixtures and assert the exact set of output pairs, no header, and no duplicates. Check that invalid input produces a clear failure rather than a successful-looking partial result.
- **Review evidence:** report sample-key development precision and recall, and inspect false positives and false negatives before changing rules. Do not present these measurements as unseen accuracy.

## PR 6 — Hardening and validation

- Add regression tests for failure modes discovered in earlier PRs and system-level cases not covered by package tests. Keep earlier tests in place; this is not the first testing PR.
- Document reproducible offline setup in `SETUP.md`, including Python and dependency requirements. Verify setup and execution on clean Linux with networking disabled. Run the full command on both complete registers with one CPU core; report measured wall-clock time and whether it meets the 90-second limit.
- **Unit tests:** add focused regressions for any production fixes made during hardening.
- **Integration tests:** verify the offline install-and-run path, CLI failure behavior, full-input completion, and output format. The format checker verifies shape, not match correctness.
- **Review evidence:** report environment, commands, results, and remaining limitations. Report independent accuracy only if untouched labels are available; otherwise state that unseen accuracy has not been verified.
