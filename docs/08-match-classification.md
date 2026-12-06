# PR 5: Baseline match classification

[`reconciler/matcher.py`](../reconciler/matcher.py) makes an independent decision for each candidate pair. It can accept zero, one, or several B records for each A record. It never reads the sample key or uses registry references.

## Decision rules

In order:

1. Reject a jurisdiction or incorporation conflict. The EDA found no populated jurisdiction conflicts or incompatible parseable incorporation dates among labeled positives. This is a baseline assumption, not a guarantee for new data.
2. Accept exact address agreement with agreeing or compatible incorporation evidence. Also accept an exact address with a core-name or name-token score of at least `0.82`.
3. Otherwise, reject a legal-form conflict. Accept a core-name or name-token score of at least `0.92` with either city agreement or date support.
4. Otherwise, accept an exact normalized full name when neither city nor address conflicts. This allows links without other populated fields, but exact names alone can be misleading.

The numeric cutoffs are provisional, not optimized. The lower cutoff requires stronger corroboration (exact address); the higher cutoff can use city agreement or date support. Missing values neither block nor corroborate a pair. City/address disagreement is not a universal veto because the source fields can be noisy, incomplete, or swapped.

## Run the submission

After installing the pinned runtime dependency as described in [PR 4](07-feature-extraction.md):

```sh
./run.sh dataset/register_a.csv dataset/register_b.csv matches.csv
python3 dataset/check_format.py matches.csv
```

The command writes headerless, unique A/B pairs. It does not replace an existing output until the entire run succeeds. The format checker checks shape only.

## Verification on the supplied files

One run in the current environment, with a single CPU affinity and a separate network namespace, took **52.78 seconds** wall time and produced **25,731 unique pairs**. All **63 pytest tests** passed. The CLI integration test covers multiple accepted pairs, no match for a separate A row, and preservation of an existing output on malformed input. A clean-machine verification belongs to PR 6.

For the **2,500 A IDs represented in the sample key**, count exact predicted `(A ID, B ID)` pairs against the 1,649 listed positive pairs. Blank B entries are no-match labels; A IDs absent from the key are excluded:

| Measure | Result |
|---|---:|
| Correct predictions | 1,325 |
| Predictions not listed in key | 5 |
| Labeled links missed | 324 |
| Sample-key pair precision | 1,325 / 1,330 = 99.62% |
| Sample-key pair recall | 1,325 / 1,649 = 80.35% |
| Labeled no-match A IDs given a match | 2 / 920 |

Of the 324 missed links, **72 were not retrieved** and **252 were retrieved but rejected**. Examples inspected before considering any rule changes:

- **False positive by the key:** `A001905`–`B048498` share the exact normalized name `hirayx steel limited`, but B supplies no corroborating jurisdiction, city, address, or date. The exact-name fallback accepted the pair.
- **Classification miss:** `A000296`–`B030031` differ by `brothers` versus `bors.` and have no shared populated city, date, or address. Name similarity without that support did not meet an acceptance rule.
- **Classification miss:** `A000930`–`B034658` have an exact address but substantially different names and no comparable dates. The baseline deliberately does not accept an address alone or use the shared reference digits.
- **Retrieval miss:** `A002587`–`B008128` share jurisdiction and date, but B has no name and A has no city or address. Neither name retrieval nor the current metadata keys can retrieve this pair.

These are development diagnostics on already inspected labels. No claim is made about unseen accuracy, and no per-company exceptions were added.
