# Matching improvements after baseline error analysis

The goal was to recover more labeled links without a large increase in false positives. The [baseline error analysis](10-baseline-error-analysis.md) identified city aliases, legal suffixes, and missing corroboration as concrete recovery opportunities. All four retrieval paths and the **150-posting limit** are unchanged. The data used to choose the changes are the same inspected sample labels used to report the gains; the results are development metrics, not independent accuracy estimates.

## Retained stages

Each stage was evaluated over candidates for all 2,500 labeled A IDs. The final stage was also verified from the actual headerless output on the complete inputs. Pair metrics exclude predictions for unlabeled A IDs.

| Stage (cumulative) | TP | FP | FN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|
| Baseline (`8062b7d`) | 1,325 | 5 | 324 | 99.62% | 80.35% | 88.96% |
| Reviewed city aliases, including pair comparison with one country missing | 1,368 | 5 | 281 | 99.64% | 82.96% | 90.54% |
| Recover a misplaced numbered address when address is blank | 1,369 | 5 | 280 | 99.64% | 83.02% | 90.57% |
| Country-specific legal suffixes | 1,379 | 5 | 270 | 99.64% | 83.63% | 90.93% |
| Guarded name branch at 0.95 (measured separately in candidate replay) | 1,393 | 5 | 256 | 99.64% | 84.48% | 91.43% |
| Allow 0.86 only with city/date support and the same guards (**final**) | **1,406** | **7** | **243** | **99.50%** | **85.26%** | **91.84%** |

The final output adds 81 labeled positives without losing any baseline positives and adds two predictions not listed by the key. One of those, `A025603`–`B009925`, shares `Varara`, `Adhesives`, NL, Utrecht, and legal form but differs in `and Sons` vs `and Co`; the key lists a different B row. The other, `A041070`–`B013415`, shares `Rudhyx`, `Alloys`, BR, São Paulo, and legal form but differs in `National` vs `Intl.`; the key labels A unmatched. Both illustrate the risk of a moderate name score plus city agreement. The five original false positives are unchanged. This version leaves 69 misses in retrieval and 174 in classification.

## What changed (pseudocode)

**City and legal normalization:**

```text
Normalize the city code using the reviewed alias table for its country.
If one country is missing, use the other only to interpret a reviewed alias
  when comparing the cities; do not fill in the missing jurisdiction.
If the city contains a numbered address and the address field is blank,
  recover the address and locality only when the locality is reviewed for that country.
Normalize trailing P Ltd to private limited in IN, and Pet. Ltd to pte ltd in SG.
Keep the raw values. Do not merge Limited, Private Limited and Pte Ltd globally.
```

The table contains 58 observed country-qualified aliases. This fixes, for example, `MAN` versus `Manchester` without treating arbitrary matching prefixes as aliases. `P Ltd` and `Pet. Ltd` are scoped because the same tokens can be part of a company's name elsewhere.

**Additional classification rule:**

```text
Apply the existing jurisdiction/date vetoes and acceptance rules first.
If the pair is still undecided:
  Reject if city or address conflicts.
  Require both jurisdictions and both legal forms to agree.
  Use a name threshold of 0.86 if city agrees or the date is compatible;
  otherwise require 0.95.
  Accept if the better core-name or token-sort score reaches that threshold.
```

The missing-city/date case needs stronger name evidence, not a lower bar. The new branch does not override a jurisdiction, date, or legal-form conflict. The existing exact-name fallback is unchanged.

## Experiments not retained

These results come from replaying candidate features after the retained normalization changes. The two cutoff experiments involving 0.86 or 0.82 also include the guarded 0.95 branch for pairs without city/date support. These rows are alternatives, not additive gains.

| Trial | TP / FP | F1 | Decision |
|---|---:|---:|---|
| Accept exact address without corroboration | 1,396 / 140 | 87.66% | Address agreement alone admitted too many extra pairs. |
| Require city, address or date corroboration for the exact-name fallback | 1,109 / 0 | 80.42% | Removed the observed false positives at an unacceptable recall cost. |
| Add a legal-conflict override with strong name, agreeing country/city and compatible date, on top of the 0.95 branch | 1,393 / 5 | 91.43% | No gain over the guarded 0.95 branch after normalizing the local variants. |
| Lower the existing city/date-supported threshold to 0.88 without the new guards, alongside the 0.95 branch | 1,408 / 8 | 91.88% | Compared with the retained rule, gained two positives but added another false positive; preferred the guarded rule. |
| Lower the guarded city/date-supported threshold further to 0.82 | 1,429 / 18 | 92.31% | Higher sample F1, but more than doubled final false positives and lowered precision to 98.76%. Not selected for the precision-preserving goal. |

## Runtime and verification

- **84 pytest tests passed** in both the development and pinned-runtime environments. Regression tests exercise country-scoped aliases, comparison with one country missing, misplaced addresses, jurisdiction-specific suffixes, the two guarded thresholds and their conflicts, and the CSV-to-output integration path. Ruff passed on the changed Python files.
- **38.38 seconds** end to end in a fresh `python:3.12-slim` container, with networking disabled, one CPU in the affinity mask, the pinned RapidFuzz 3.14.6 wheel, and no sample key. The timer covers `run.sh`, not dependency installation. The baseline clean-container measurement was 52.62 seconds in an earlier run, so this is evidence of meeting the 90-second limit, not a controlled speedup claim.
- [`matches.csv`](../matches.csv) was regenerated from that run. The format checker accepted **27,440 unique pairs**. Candidate recall was **1,580/1,649 (95.82%)**, with **6,085,997** candidate pairs (median 121, p95 146, max 412 per A) and **11,041,595** postings visited before deduplication. Index build and retrieval/union/measurement took 0.43 s and 1.18 s respectively in a separate single-core diagnostic; those times exclude normalization and scoring.

Recheck the output with `python3 scripts/verify_matches.py matches.csv dataset/sample_key.csv` and use [SETUP.md](../SETUP.md) to rerun the submission offline. No untouched labels were available.
