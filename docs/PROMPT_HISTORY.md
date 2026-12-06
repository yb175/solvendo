## User

read the @docs/01-problem-statement.md 

outof scope : matching solution, propose a system architecture, select matching algorithms or finalise any libraries yet.
I want to understand:

The dataset structure, size, and purpose of each column.

Missing values, unique values, and duplicate records.

Variations in company names, abbreviations, and legal suffixes.

Different date formats and inconsistencies in cities and addresses.

Examples of matching records and how their fields differ.

Examples of similar-looking companies that are actually different.

How often individual fields agree or disagree between matching records.

How many records have one match, multiple matches, or no match.

Any unusual patterns or potential data leakage risks.
Support your findings with actual statistics and examples from the dataset. Clearly mention what is confirmed and what is still uncertain.

Save the findings in docs/EDA.md.

You can write temporary scripts for data analysis, but do not design or implement the matching solution yet. The goal is to understand the problem and the dataset first.

## Assistant

Saved the analysis in [docs/EDA.md](docs/EDA.md). It covers both 50,000-row registers and separates full-dataset statistics from findings based on the sample key.

- Of the 2,500 labeled A records, 1,514 have one match, 66 have multiple matches, and 920 are labeled unmatched. The other 47,500 A records have unknown match counts.
- Only 16.47% of labeled pairs with both names present agree exactly. Eight cross-register pairs have identical names despite the A record being labeled unmatched.
- Both registers mix day-first and month-first dates. All 142 labeled matches with references on both sides share the same reference digits, but whether that pattern holds on unseen data is unknown.

I checked that the date and field-agreement tables reconcile to their totals. No matching solution was designed or implemented.

## User

I have proposed the system design I would be using python and fuzzy search 
- would it be able to give the desired result ? 
- is there something we can do better ?

## Assistant

**Yes, Python and RapidFuzz are a reasonable starting point. Fuzzy name search alone is not enough.** Your [system design](docs/04-system-design.md) already makes the right distinction: indexes find plausible candidates, then names and other fields provide evidence for accepting or rejecting each pair. Comparing all 2.5 billion pairs is not a viable plan for the 90-second, single-core limit. Whether the indexed version is fast and accurate enough is still unverified.

I’d improve the plan in three places:

1. **Build fewer indexes first.** Start with exact normalized names, postings for rare name tokens, and exact full addresses as a recovery path. Add trigrams or more metadata keys only if they recover enough missed pairs to justify the extra work. In particular, `(country, city, year)` is too fragile as the only fallback: fields can be missing, and cities can be abbreviated or misplaced. Measure candidate recall (how many labeled links make it to scoring), candidate counts per row, and which links each index uniquely recovers.
2. **Score evidence, not just similarity.** Keep your distinction between unknown and conflicting values. The key includes identical-name nonmatches and a positive pair with radically different names but the same full address. Neither name nor address should decide a pair on its own. Keep the option to return zero or several matches rather than forcing a best match. I’d also keep reference digits out of the baseline while their provenance is unclear.
3. **Measure quality and runtime separately.** Use the supplied key for development diagnostics: pair precision and recall on labeled A rows, plus false positives on the 920 labeled no-match rows. Use independent labels for a final accuracy claim; the key already informed this design. Benchmark the entire `run.sh` on one core with networking disabled, and verify dependency installation separately: a lockfile pins RapidFuzz but does not make it available offline.

I’d keep Python and test that smaller baseline before expanding the design or switching languages. No implementation or benchmarks were run in this review.

## User

I don't agree on reducing index give me the detailed reasoning

## Assistant

**I’d keep all four indexes in the design.** My earlier recommendation was about the order in which to validate them, not an argument that fewer indexes will give better results. I don’t have measurements that justify removing any of them.

### Why all four are defensible

| Index | What it can recover | What to watch |
|---|---|---|
| Exact normalized name | Case, punctuation, and legal-form variations handled by normalization. It’s a cheap lookup and a useful baseline. | An exact hit isn’t necessarily the right company. The key contains exact-name nonmatches, and finding one candidate doesn’t mean there aren’t others. |
| Distinctive tokens | Names where a distinctive word survives even though another word is abbreviated, reworded, or added. | A typo in the distinctive word can lose the lookup. Common tokens can pull in many unrelated rows. |
| Character trigrams | Names where spelling or spacing changes break a token lookup but leave useful character fragments. | This is the path I’d measure most closely: common fragments can return long lists, and the same candidate can be retrieved by many trigrams. |
| Supporting metadata | Records with blank or radically different names. `A000930`–`B034658` is a labeled example with very different names and the same full address. | A `(country, city, year)` key needs all three fields to be usable. That example has no A city or year and no B jurisdiction, so the composite key would miss it; the separate address lookup can retrieve it. |

### What I was trying to avoid

The expensive part isn’t necessarily **having** four indexes. It’s **scanning postings and scoring the resulting pairs**. If two indexes each return the same 20 B IDs, you only need to score 20 pairs after deduplication. If a broad trigram lookup adds 1,000 new IDs for an A row, those are up to 1,000 additional pairs to score. And even an index that adds few new IDs can cost time if it repeatedly scans long postings. Those are illustrative counts, not benchmark results.

There’s also a reason **not** to stop after the first good-looking hit: the key has 66 A records with multiple labeled matches. An exact name hit can coexist with a second match reachable only through another index. So I’d union and deduplicate candidates across paths rather than treat trigrams or metadata as a fallback used only when exact lookup returns nothing.

### How I’d decide whether to narrow an index

Start with all four. On the full 50,000-row inputs, measure build time, lookup time, postings scanned, and unique pairs sent to scoring. Report median, 95th percentile, and maximum candidates per A row; the average can hide expensive cases. On the labeled sample, measure candidate recall for the union, then disable one index at a time and see which labeled pairs disappear and how much runtime changes. Also inspect recall for blank names and for A rows with multiple matches, where a small overall change can hide an important failure.

If the four-index version stays under 90 seconds end to end on one core and the extra paths recover useful matches, keep them. If it misses the budget, narrow the specific lookup causing the cost before removing an entire retrieval path. The sample key can show what each path recovers **on inspected labels**, not prove its value on unseen data. No benchmarks or implementation changes were made.

## User

and now can we code ?

## Assistant

Yes. The design is ready to implement in stages, **keeping all four indexes**.

I’d start with candidate retrieval: load and normalize both registers, build the exact-name, distinctive-token, trigram, and metadata indexes, then union and deduplicate their results. Add tests for missing fields and for a record with multiple candidates. Run it on both full registers to measure candidate volume and single-core runtime, and use the sample key separately to see which labeled links each index recovers.

That gives us evidence before we set scoring thresholds. No implementation yet—shall I start with that first slice?

## User

instead of shipping everything at once I wanted to split this in small reviewable PRs 
1. Data Ingestion 
2. Data normalization 
3. Candidate Search 
4. feature extraction 
5. Match classification 
6. Tests hardning and validation 

one thing to note the unit and integration tests should be included for each package while implementing the PR

## Assistant

Agreed. Let’s use six sequential PRs. **Each PR ships its own unit and integration tests**; PR 6 checks the completed system rather than filling in missing tests.

| PR | Scope | What its tests should prove |
|---|---|---|
| 1. Data ingestion | Read and validate both CSVs, preserving raw values. | Quoted commas and blanks load correctly; malformed rows, missing columns, and invalid or duplicate IDs fail clearly. Integration: load two fixture files through the ingestion entry point. |
| 2. Data normalization | Normalize fields while retaining raw values. | Name variants, ambiguous dates, and missing values are handled correctly. Integration: load raw CSV fixtures and verify their normalized records. |
| 3. Candidate search | Keep all four retrieval paths; union and deduplicate candidates. | Each path can retrieve a candidate, overlapping hits are deduplicated, and one A row can retain multiple B candidates. Integration: retrieve candidates from normalized CSV fixtures. |
| 4. Feature extraction | Compare candidate pairs without deciding matches. | Agreement, compatibility, conflict, and missing evidence stay distinct. Integration: extract features from actual candidates produced by PR 3. |
| 5. Match classification | Decide which pairs to accept and wire up `run.sh` and headerless output. | Accept and reject cases, zero or multiple matches, and no duplicate pairs. Integration: run the CLI on fixtures and assert the exact output. |
| 6. Hardening and validation | Verify the complete submission under assessment constraints. | Run end to end on a clean offline Linux environment, measure full-input runtime on one core, and report accuracy separately from runtime. Treat the inspected sample key as a development diagnostic. |

I’d keep PR 1 strictly to the CSV reader and its tests—no normalization or matching dependencies. No implementation started yet.

## User

generate the implementation plan in the 05-pr-plan.md and explain what would be implemented in each PR

## Assistant

Created [docs/05-pr-plan.md](docs/05-pr-plan.md). It defines what each PR delivers and the unit and integration tests it must include:

1. **Data ingestion:** Read and validate both CSVs without changing raw values.
2. **Data normalization:** Standardize names, locations, and dates while preserving originals and date ambiguity.
3. **Candidate search:** Build all four retrieval paths, deduplicate candidates, and measure what each path recovers and costs.
4. **Feature extraction:** Compare candidate pairs without deciding matches.
5. **Match classification:** Accept or reject pairs, support multiple matches, and deliver `run.sh` with headerless output.
6. **Hardening and validation:** Add regression coverage and verify offline execution and the 90-second single-core limit.

PR 6 validates the complete system; it does not defer testing from earlier PRs. No application code was changed or benchmarks run.

## User

less go with the PR1

## Assistant

I’ll implement PR 1 only: a standard-library CSV loader that preserves raw field values, plus pytest unit and integration tests. I’ll also verify that it loads all 50,000 rows from each supplied register.

## Assistant

Implemented PR 1 locally. [`reconciler/loader.py`](reconciler/loader.py) reads both CSV registers without changing field values. It validates headers, row widths, and register-specific IDs, and rejects duplicate IDs with file and line context.

**Verified:** All 12 pytest tests passed, including the two-file integration test. The loader also read all 50,000 rows from each supplied register.

No runtime dependencies were added. No PR was opened; normalization and matching remain out of scope.

## User

lets move to next PR

## Assistant

I’ll implement PR 2 only: normalize names, locations, and incorporation dates without changing the raw records. The tests will cover ambiguous dates, legal suffixes, and suspected city/address swaps, including records loaded from CSV.

## Verification correction

The first full-register check used incorrect expected full-date totals. I corrected them to the sums of the valid date-format counts in `docs/02-EDA.md` and reran the check successfully.

## Assistant

Implemented PR 2 locally in [`reconciler/normalization.py`](reconciler/normalization.py). It standardizes names and legal suffixes, handles known city abbreviations and likely city/address swaps, and preserves both valid interpretations of ambiguous dates. Raw values, including registry references, remain unchanged.

**Verified:** All 33 tests passed, including the CSV-to-normalization integration test. All 100,000 source records normalized successfully, and the date counts matched the EDA totals.

City aliases are intentionally limited. Candidate search remains for PR 3; no PR was opened.

## User

give the dry run with the test case of normalization

## Assistant

Here’s a dry run of `test_normalizes_a_record_loaded_from_csv` in [`tests/test_normalization.py`](tests/test_normalization.py).

**Input CSV row** (the address is quoted so its comma stays inside the `city` field):

```csv
A000001,Ravan Metals Co Ltd,JP,"34 Compound, Osaka",Osaka,08/06/1986,A56720342
```

| Step | What happens | Result |
|---|---|---|
| 1. Load the CSV | The loader reads the fields exactly as written. | Raw city is `34 Compound, Osaka`; raw address is `Osaka`. |
| 2. Normalize the name | Lowercase the name and recognize `Co Ltd` as a trailing legal form. | Full: `ravan metals co ltd`; core: `ravan metals`; legal form: `co ltd`; tokens: `("ravan", "metals")`. |
| 3. Normalize the location | The city looks like a numbered address, and its final segment, `Osaka`, equals the address field. Swap the **normalized** fields only. | Jurisdiction: `JP`; city: `osaka`; address: `34 compound osaka`. |
| 4. Parse the date | `08/06/1986` is valid both month-first and day-first, so keep both interpretations. | Year: `1986`; possible dates: `1986-06-08` and `1986-08-06`. |

The test checks that the entire raw record, including `A56720342`, is unchanged and that the normalized name, location, and dates match the expected values.

**Verified:** All 21 normalization tests passed. This checks normalization only; it does not decide whether any two records match.

## User

lets move to next PR

## Assistant

I’ll implement PR 3 with all four retrieval paths and test that overlapping hits are deduplicated without losing additional candidates. Then I’ll measure candidate volume on the full registers and recall on the sample key.

## Assistant

Implemented PR 3 locally in [`reconciler/indexing.py`](reconciler/indexing.py). All four retrieval paths remain enabled: exact names, distinctive tokens, character trigrams, and metadata. Their results are deduplicated without stopping after an exact hit.

**Verified:** All 41 tests passed. The unrestricted run timed out, so the baseline skips token and trigram postings longer than 150 B records. On one CPU core, index construction took 0.88 seconds and retrieval took 1.95 seconds. It returned 6.07 million candidate pairs and recovered 1,577 of 1,649 labeled links (95.63%), 27 fewer than unrestricted retrieval would recover.

The [PR 3 results](docs/06-candidate-search-results.md) show what each path contributes. Scoring those candidates and meeting the 90-second end-to-end limit remain unverified. No PR was opened.

## User

lets move to the next PR

## Assistant

I’ll implement PR 4: extract comparison features for candidate pairs without accepting or rejecting any matches. I’ll add unit and pipeline integration tests and verify that the pinned RapidFuzz dependency installs from a local wheel.

## Assistant

Implemented PR 4 locally in [`reconciler/similarity.py`](reconciler/similarity.py). It extracts name and address similarity scores and distinguishes agreement, compatibility, conflict, and missing evidence. It does not decide which pairs match.

**Verified:** All 53 tests passed. The pinned RapidFuzz wheel installed with networking disabled on CPython 3.12, x86-64 Linux. On one core, the pipeline through feature extraction processed all 6.07 million candidate pairs in **41.94 seconds**.

See [PR 4 results and offline setup](docs/07-feature-extraction.md). That timing excludes classification and output, so the final 90-second limit is still unverified. No PR was opened.

## User

explain with dry run how we are scoring on the basis of simmilarity

## Assistant

**PR 4 scores individual fields, not the match itself.** Once candidate search retrieves a B record, [`compare_records`](reconciler/similarity.py) compares the normalized A and B records. Similarity scores range from 0 to 1; missing input gives `None`, not `0`.

### Dry run: `Acme Metals Ltd` vs. `Metals Acme Ltd`

The normalized full names are `acme metals limited` and `metals acme limited`. Their core names drop the legal suffix: `acme metals` and `metals acme`.

| Feature | Actual result | Why |
|---|---:|---|
| Full-name similarity | **0.737** | RapidFuzz compares the full strings in order. The shared `limited` suffix helps, but the reordered words reduce the score. |
| Core-name similarity | **0.091** | Levenshtein measures character edits, not word moves. Reordering these words takes 10 edits across strings of length 11, so the score is `1 − 10/11`. |
| Token similarity | **1.000** | Sorting the core-name words turns both strings into `acme metals`. |
| Jurisdiction, city, legal form | `AGREEMENT` | Both say `GB`, `London`, and `limited` after normalization. |
| Address | `AGREEMENT`, score **1.000** | Both say `9 Wharf`. |
| Incorporation | `COMPATIBLE` | `2001` and `2001-12-31` agree on the year, but only one specifies the day. |

The low core-name score and perfect token score aren't contradictory: one is sensitive to word order, and the other intentionally ignores it.

**Now flip the example:** `Acme Ltd` and `Acme Limited` score **1.000 on all three name features**. But if one is in London, GB, incorporated in 2001, and the other is in Berlin, DE, incorporated in 2012, the city, jurisdiction, and incorporation features all report `CONFLICT`.

I ran both examples against the current code. There’s no weighted average, threshold, or match decision yet; combining this evidence is PR 5.

## User

let's implement next PR

## Assistant

I’ll implement PR 5 with a baseline match rule, the `run.sh` entry point, and unit and end-to-end tests. I’ll evaluate the baseline against the sample key separately; the runtime command won’t read labels.

## Assistant

Implemented PR 5 locally. [`run.sh`](run.sh) now reads both registers and writes unique, headerless match pairs. The baseline classifier supports zero, one, or multiple matches per A record and does not read the sample key.

- **Tests:** All 63 passed, including the CLI integration test.
- **Full run:** 52.78 seconds on one CPU core with networking disabled. The format checker accepted all 25,731 output pairs.
- **Sample-key results:** 99.62% precision and 80.35% recall. Of 324 missed labeled links, 72 were never retrieved and 252 were rejected by the classifier.

The [PR 5 write-up](docs/08-match-classification.md) documents the decision rules and examples of errors. These are development results, not unseen accuracy. Clean-machine verification remains for PR 6; no PR was opened.

## User

we have not implemented verifier script right ?

## Assistant

Right. We haven’t implemented a standalone verifier that compares `matches.csv` against `sample_key.csv` and reports precision, recall, and false positives/negatives. The PR 5 metrics came from a one-off command.

The supplied [`dataset/check_format.py`](dataset/check_format.py) only checks output format. [`scripts/measure_candidates.py`](scripts/measure_candidates.py) measures candidate retrieval, not the final predictions. A reusable verifier fits PR 6 and should stay separate from `run.sh`.

## User

lets move to next PR

## Assistant

I’ll implement PR 6 with a standalone sample-key verifier and tests, then run the submission in a fresh Linux container with networking disabled and one CPU available. The verifier will stay separate from `run.sh`.

## Verification correction

Ruff initially flagged import ordering in the two new Python files. I corrected the imports and reran Ruff and pytest successfully.

## Assistant

Implemented PR 6 locally. The [standalone verifier](scripts/verify_matches.py) reports precision, recall, and examples of false positives and missed matches. It excludes predictions for unlabeled A records and stays separate from `run.sh`.

```sh
python3 scripts/verify_matches.py matches.csv dataset/sample_key.csv
```

**Verified:** All 71 tests passed. In a fresh Linux container with networking disabled and one CPU available, the submission installed from the bundled wheel and processed both full registers in **52.62 seconds**, below the 90-second limit. The runtime container had no sample key.

The separate verifier reproduced **99.62% precision** and **80.35% recall** on the supplied sample. See [offline setup](SETUP.md) and [validation results](docs/09-validation.md). Matching rules were unchanged; unseen accuracy remains unverified. No PR was opened.

## User

Our current baseline has 99.62% precision, 80.35% recall, and 88.96% F1.

Before modifying the matching logic, I want to understand why we missed 324 genuine matches.

Analyse the false negatives and determine:

- How many were never retrieved during candidate search?
- How many were retrieved but rejected during classification?
- Which indexes successfully retrieved the genuine matches?
- Whether the posting limit of 150 is causing missed candidates.
- Which comparison features, rules, or thresholds caused genuine candidates to be rejected.
- Common patterns among the missed matches.

Also analyse all five false positives.

Provide actual statistics and representative examples. Include candidate recall, candidate counts, and execution time.

Do not modify the matching logic yet. First explain the findings and recommend improvements based on evidence.

## Assistant

I’ll trace the 324 missed pairs through the current indexes and classifier, then inspect all five false positives. I’ll keep the production logic unchanged and measure proposed changes as counterfactuals only.

## Analysis correction

The first temporary diagnostic printed its counts but then failed because it had a stray trailing `PY` line. I removed that line and reran the diagnostic successfully. A separate replay confirmed that its decisions matched the submission exactly on the labeled A rows.

## Assistant

**Classification accounts for most of the recall loss.** Of the 324 missed labeled matches, **72 were never retrieved** and **252 were retrieved but rejected**. The full breakdown, representative pairs, and all five false-positive traces are in [docs/10-baseline-error-analysis.md](docs/10-baseline-error-analysis.md).

### Where the matches were lost

Candidate recall was **95.63%** (1,577 of 1,649). The indexes overlap: distinctive tokens retrieved 1,527 labeled pairs, exact name 1,263, trigrams 650, and metadata 534. Tokens uniquely retrieved 109, metadata 39, and trigrams 8. Exact name had no unique hits on this sample.

The **150-posting limit** accounts for 27 of the 72 retrieval misses, but only **five** would pass the current classifier if retrieved. Raising the limit to 500 increased the candidate count from **6.07 million to 14.77 million** for only **two** additional labeled matches under the unchanged classifier. I would not raise it globally.

| Why the classifier rejected a retrieved match | Pairs |
|---|---:|
| Name score below 0.82 or unavailable; no other rule accepted | 100 |
| Name score 0.82–<0.92 without an exact address | 71 |
| Exact name blocked by a city conflict | 42 |
| Name score ≥0.92 without the required city or date support | 23 |
| Legal-form veto | 16 |
| Jurisdiction or date veto | 0 |

### False positives and what to try first

**All five false positives came from the exact-name fallback**, not from fuzzy thresholds. Two extras had identical comparison features to the correctly labeled alternative. In another case, the fallback accepted a candidate with a blank city but rejected the labeled candidate because `Manchester` and `MAN` were treated as conflicting. Requiring city, address, or date agreement across the board would remove all five extras **but also lose 269 correct predictions**.

**Start with city normalization.** In **41 of the 42** exact-name city conflicts, one side had a three-letter prefix of the other city, such as `TOU`/`Toulouse`. Test reviewed aliases rather than ignoring city conflicts. Next, test narrow name and suffix changes: a trial rule requiring name similarity ≥0.95, jurisdiction and legal-form agreement, and no city or address conflict recovered **14 labeled pairs with no additional false positives observed** on the existing candidates. That result needs validation on untouched labels.

The baseline had **121 median / 145 p95 / 412 maximum** candidates per A row. Index build took **0.69 s** and retrieval plus metric collection **1.74 s** on one core. A fresh local run took **42.30 s** end to end and reproduced `matches.csv` byte for byte; the prior pinned offline container run took **52.62 s**. No matching logic was changed.

## User

Based on the baseline error analysis, improve the matching logic to recover more genuine matches without introducing too many false positives.

Focus on city abbreviations, legal-form normalization, overly strict classification rules, and missing supporting fields. Keep all four indexes and avoid increasing the posting limit globally.

Make changes incrementally, compare the results against the baseline, and retain changes that improve F1. Ensure the solution runs within 90 seconds on a single CPU core.

Add regression tests and document the improvements, failed experiments, and final metrics. Explain important changes using simple pseudocode.

## Assistant

I’ll test city normalization, legal-form normalization, and classification changes separately against the labeled sample. I’ll keep all four indexes and the 150-posting limit, then benchmark the retained changes on one core with networking disabled.

## Verification corrections

The first temporary baseline replay printed the expected metrics but exited on a stray trailing `PY` line. I removed it before measuring changes. Ruff later flagged import sorting, a month-table literal, and an implicit subprocess check in the touched files; I fixed those and reran Ruff and pytest successfully.

## Assistant

**F1 rose from 88.96% to 91.84% on the labeled sample.** The updated matcher recovered **81 more labeled matches** without losing any baseline true positives, at the cost of **two additional false positives**.

| Sample-key metric | Baseline | Updated |
|---|---:|---:|
| Precision | 99.62% | 99.50% |
| Recall | 80.35% | 85.26% |
| F1 | 88.96% | 91.84% |
| Missed labeled matches | 324 | 243 |

The biggest gain came from normalizing reviewed city aliases such as `MAN` → `Manchester`. I also repaired a narrow class of misplaced addresses and normalized country-specific legal suffixes. The new classification rule requires agreeing jurisdiction and legal form and no city or address conflict: it accepts a name score of **0.86 with city or date support**, but requires **0.95 without it**. All four indexes and the **150-posting limit** are unchanged.

**Verified:** All 84 tests passed. The full offline run finished in **38.38 seconds on one CPU core** and produced [matches.csv](matches.csv) with 27,440 unique pairs. [The experiment report](docs/11-matching-improvements.md) includes pseudocode, stage-by-stage metrics, and rejected alternatives—including a lower threshold that raised sample F1 but more than doubled false positives relative to the final rule.

The sample guided these changes, so the gains are not an independent estimate of unseen accuracy.

## User

explain approach in detail

## Assistant

The approach separates **finding plausible candidates** from **deciding which pairs match**. That distinction matters: the baseline missed 72 labeled pairs before scoring and rejected another 252 after retrieval. The latest changes focus on the larger problem—how we interpret and use the evidence—without broadening the search indiscriminately.

### 1. Normalize the records without changing the source data

[`normalization.py`](reconciler/normalization.py) keeps the raw record and creates comparison-ready fields:

- **Name:** `Aster Marine P Ltd` in India becomes full name `aster marine private limited`, core name `aster marine`, and legal form `private limited`. Keeping all three lets us compare the company name without throwing away the suffix. `P Ltd` is not expanded this way everywhere; the alias is scoped to India.
- **City and address:** Expand reviewed, country-specific codes such as `EDI` → `Edinburgh`. If only one record has a country, we can use it to interpret the other record’s city code during comparison, but we **do not** fill in the missing country. A numbered address in the city field can also be recovered when the address is blank and the trailing locality is known for that country.
- **Dates:** Keep year-only values at year precision and retain both valid interpretations of ambiguous slash dates. `2001` and `2001-12-31` are compatible; they are not two identical full dates.

### 2. Use four indexes to decide which pairs to score

[`indexing.py`](reconciler/indexing.py) builds indexes over register B for **exact full/core names**, **core-name tokens**, **character trigrams**, and **metadata** (exact address or the complete country/city/year tuple). For each A row, it unions and deduplicates all four results. An exact-name hit does not stop the search: a second genuine match might come from a different path.

The 150 limit applies to an **individual token or trigram posting list**, not to the total candidates per A row. Exact-name and metadata lookups are not capped this way. On the full inputs this produced about **6.09 million pairs to score**, rather than **2.5 billion** all-to-all comparisons.

### 3. Score the evidence, then apply rules in order

[`similarity.py`](reconciler/similarity.py) computes a full-name ratio, core-name Levenshtein similarity, and a token-sort score. The token-sort score is less sensitive to word order. These are **similarity measures, not probabilities**. Structured fields separately report agreement, compatibility, conflict, or unknown. An unknown field is neither corroboration nor a contradiction.

[`matcher.py`](reconciler/matcher.py) uses the better of the core-name and token-sort scores as `name_score`. It does **not** calculate a weighted average:

```text
If jurisdiction or incorporation conflicts: reject.
If address agrees and (date supports or name_score ≥ 0.82): accept.
If legal form conflicts: reject.
If name_score ≥ 0.92 and (city agrees or date supports): accept.
If city or address conflicts: reject the remaining pair.
If the normalized full name is exact: accept.

Otherwise, require agreement on both jurisdiction and legal form:
    With city or date support: accept if name_score ≥ 0.86.
    Without either:          accept if name_score ≥ 0.95.
Reject if none of these rules applies.
```

Order matters. For example, a city conflict blocks the exact-name fallback and the new guarded branch, but it does not undo an earlier acceptance based on exact address and compatible date. The matcher decides each pair independently, so an A record can have zero, one, or several matches.

### Worked example: why the new rules recover a link

`A001559` records **Yashwan & Co Industries Plc** in `Edinburgh`; `B036039` records **Yashwan & Co Inds. plc** in `EDI`. They agree on `GB` and `plc`, but do not have comparable dates or two populated addresses. The measured name score is **0.864**.

- **Before:** The cities appeared to conflict, the names were not exact, and 0.864 was below the 0.92 city/date threshold. The pair was rejected.
- **Now:** `EDI` normalizes to `Edinburgh`. With country and legal form agreeing, city support present, and no address conflict, **0.864 clears the guarded 0.86 threshold**. Without the city agreement, the pair would still need 0.95.

That is the central trade-off: **allow a weaker name match only when other fields support it; require a stronger name when those fields are missing.** On the inspected sample, the changes recovered 81 labeled matches with two additional false positives. The [experiment report](docs/11-matching-improvements.md) shows why we rejected broader rules, including accepting an address alone. These gains are measured on the sample used to guide the changes, not on unseen labels.

## User

retry

## Assistant

The approach separates **finding plausible candidates** from **deciding which pairs match**. That distinction matters: the baseline missed 72 labeled pairs before scoring and rejected another 252 after retrieval. The latest changes focus on the larger problem—how we interpret and use the evidence—without broadening the search indiscriminately.

### 1. Normalize the records without changing the source data

[`normalization.py`](reconciler/normalization.py) keeps the raw record and creates comparison-ready fields:

- **Name:** `Aster Marine P Ltd` in India becomes full name `aster marine private limited`, core name `aster marine`, and legal form `private limited`. Keeping all three lets us compare the company name without throwing away the suffix. `P Ltd` is not expanded this way everywhere; the alias is scoped to India.
- **City and address:** Expand reviewed, country-specific codes such as `EDI` → `Edinburgh`. If only one record has a country, we can use it to interpret the other record’s city code during comparison, but we **do not** fill in the missing country. A numbered address in the city field can also be recovered when the address is blank and the trailing locality is known for that country.
- **Dates:** Keep year-only values at year precision and retain both valid interpretations of ambiguous slash dates. `2001` and `2001-12-31` are compatible; they are not two identical full dates.

### 2. Use four indexes to decide which pairs to score

[`indexing.py`](reconciler/indexing.py) builds indexes over register B for **exact full/core names**, **core-name tokens**, **character trigrams**, and **metadata** (exact address or the complete country/city/year tuple). For each A row, it unions and deduplicates all four results. An exact-name hit does not stop the search: a second genuine match might come from a different path.

The 150 limit applies to an **individual token or trigram posting list**, not to the total candidates per A row. Exact-name and metadata lookups are not capped this way. On the full inputs this produced about **6.09 million pairs to score**, rather than **2.5 billion** all-to-all comparisons.

### 3. Score the evidence, then apply rules in order

[`similarity.py`](reconciler/similarity.py) computes a full-name ratio, core-name Levenshtein similarity, and a token-sort score. The token-sort score is less sensitive to word order. These are **similarity measures, not probabilities**. Structured fields separately report agreement, compatibility, conflict, or unknown. An unknown field is neither corroboration nor a contradiction.

[`matcher.py`](reconciler/matcher.py) uses the better of the core-name and token-sort scores as `name_score`. It does **not** calculate a weighted average:

```text
If jurisdiction or incorporation conflicts: reject.
If address agrees and (date supports or name_score ≥ 0.82): accept.
If legal form conflicts: reject.
If name_score ≥ 0.92 and (city agrees or date supports): accept.
If city or address conflicts: reject the remaining pair.
If the normalized full name is exact: accept.

Otherwise, require agreement on both jurisdiction and legal form:
    With city or date support: accept if name_score ≥ 0.86.
    Without either:          accept if name_score ≥ 0.95.
Reject if none of these rules applies.
```

Order matters. For example, a city conflict blocks the exact-name fallback and the new guarded branch, but it does not undo an earlier acceptance based on exact address and compatible date. The matcher decides each pair independently, so an A record can have zero, one, or several matches.

### Worked example: why the new rules recover a link

`A001559` records **Yashwan & Co Industries Plc** in `Edinburgh`; `B036039` records **Yashwan & Co Inds. plc** in `EDI`. They agree on `GB` and `plc`, but do not have comparable dates or two populated addresses. The measured name score is **0.864**.

- **Before:** The cities appeared to conflict, the names were not exact, and 0.864 was below the 0.92 city/date threshold. The pair was rejected.
- **Now:** `EDI` normalizes to `Edinburgh`. With country and legal form agreeing, city support present, and no address conflict, **0.864 clears the guarded 0.86 threshold**. Without the city agreement, the pair would still need 0.95.

That is the central trade-off: **allow a weaker name match only when other fields support it; require a stronger name when those fields are missing.** On the inspected sample, the changes recovered 81 labeled matches with two additional false positives. The [experiment report](docs/11-matching-improvements.md) shows why we rejected broader rules, including accepting an address alone. These gains are measured on the sample used to guide the changes, not on unseen labels.
