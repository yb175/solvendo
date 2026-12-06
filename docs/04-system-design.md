# SYSTEM DESIGN
![img](img/system-design.png)
## Data Ingestion 
Responsibility : read both CSV files 
### **Design decisions**

- Load both registers into memory.
- Validate required columns and record IDs.
- Preserve original values.
- Allow missing and malformed optional fields.
- Fail explicitly on structural CSV errors rather than silently dropping records.
## Data Normalization 

- Responsibility : The main objective of normalization is to reduce the representation differences without loosing any meaning full information 
Raw 
```
name: MAHENUST & Sons Pvt. Ltd.
jurisdiction: IN
city: New Delhi
incorporated: 08/06/1986
address: ""
```

Normalized 
```
full_name: mahenust and sons private limited
core_name: mahenust and sons
legal_form: private limited
tokens: [mahenust, and, sons]
jurisdiction: IN
city: new delhi
year: 1986
possible_dates:
  - 1986-06-08
  - 1986-08-06
address: None
```

## **Field-specific strategy**

| Field          | Normalisation                                                           |
| -------------- | ----------------------------------------------------------------------- |
| `record_id`    | Preserve unchanged                                                      |
| `name`         | Unicode, casing, whitespace, punctuation, abbreviations, legal suffixes |
| `jurisdiction` | Uppercase and validate format                                           |
| `city`         | Casing, whitespace, known abbreviation handling                         |
| `address_line` | Text normalisation and tokenisation                                     |
| `incorporated` | Parse valid dates, ambiguous dates and year-only values                 |
| `registry_ref` | Preserve raw value but exclude from initial matching                    |
### **Important design decisions**

**Names:** Preserve both full normalised name and core name without legal suffixes. Removing suffixes permanently could discard information distinguishing different entities.

**Dates:** Don't force ambiguous dates into a single format. Store possible interpretations and compare compatibility.

**Missing values:** Represent unavailable information explicitly, such as `None`. Missing information is not contradictory information.

**Locations:** Consider suspected city/address swaps while preserving the original fields.

All normalisation should happen once per record, rather than repeatedly for every candidate comparison.

## Candidate Search 

```
50000*50000 = 2.5B pairs 
```
### **Register B indexes**

**Index 1 — Normalised names**

```
reliance industries → [B001, B008]
tata motors         → [B002]
```

**Index 2 — Distinctive tokens**

```
reliance → [B001, B008, B012]
tata     → [B002, B015]
```

**Index 3 — Character trigrams**

```
rel → [B001, B008, B012, ...]
eli → [B001, B008, B012, ...]
lia → [B001, B008, ...]
```

**Index 4 — Supporting metadata**

```
(country, city, year) → [B003, B007]
normalized_address   → [B009]
```

### **Why multiple indexes?**

Our EDA identified genuine matches with missing names and even completely different names. A name-only index would potentially miss those records.

Metadata-based candidate generation provides an additional recovery path.

### **Candidate generation constraints**

- Prioritise distinctive tokens over common words like `limited` or `industries`.
- Avoid unbounded candidate lists from common trigrams.
- Never index empty strings as meaningful values.
- Avoid strict jurisdiction filtering initially.
- Measure candidate recall before imposing aggressive candidate limits.
## Feature Extraction 
We got the candidate 
For every candidate pair, calculate individual comparison features.

| Feature              | Comparison technique             |
| -------------------- | -------------------------------- |
| Core name similarity | RapidFuzz Levenshtein            |
| Full name similarity | RapidFuzz                        |
| Token similarity     | RapidFuzz token-sort ratio       |
| Jurisdiction         | Exact agreement                  |
| Legal form           | Normalised comparison            |
| City                 | Exact or fuzzy comparison        |
| Address              | Token-based similarity           |
| Incorporation date   | Date compatibility               |
| Missing information  | Explicit availability indicators |
RapidFuzz should handle mathematical string similarity. Our code should handle the meaning of each field.

For structured fields, I would represent comparisons using four states:

|State|Meaning|
|---|---|
|`AGREEMENT`|Both values agree|
|`COMPATIBLE`|Values could represent the same information|
|`CONFLICT`|Both available values disagree|
|`UNKNOWN`|Insufficient information|

For example, an incorporation date of `2004` and `12-Jan-2004` would be compatible rather than an exact agreement.

```
FOR each candidate pair:

    Extract comparison features

    Evaluate strong conflicting evidence

    Evaluate strength of positive evidence

    Calculate combined similarity score

    IF sufficient evidence exists
       AND score satisfies threshold:
        Accept pair
    ELSE:
        Reject pair
```

### **Why not just weighted average?**

Consider this example.

|Field|Similarity|
|---|---|
|Name|100%|
|Jurisdiction|0%|
|Incorporation date|0%|

If name has a very high weight, a weighted average may incorrectly accept this pair.

We need to treat contradictions differently from minor spelling differences.

However, exact weights, thresholds and hard rejection rules should be determined through evaluation. We shouldn't invent them during architecture design.

## Code Organization 
```
problem-a/
├── AGENTS.md
├── reconciler/
│   ├── __init__.py
│   ├── main.py
│   ├── models.py
│   ├── loader.py
│   ├── normalization.py
│   ├── indexing.py
│   ├── similarity.py
│   ├── matcher.py
│   ├── evaluation.py
│   └── config.py
│
├── tests/
│   ├── test_loader.py
│   ├── test_normalization.py
│   ├── test_indexing.py
│   ├── test_similarity.py
│   ├── test_matcher.py
│   ├── test_evaluation.py
│   └── test_integration.py
│
├── scripts/
│   ├── explore.py
│   ├── evaluate.py
│   └── benchmark.py
│
├── docs/
│   ├── EDA.md
│   ├── ALGORITHMS.md
│   ├── DESIGN.md
│   ├── EXPERIMENTS.md
│   └── PROMPT_HISTORY.md
│
├── dataset/
├── pyproject.toml
├── uv.lock
├── run.sh
├── SETUP.md
├── matches.csv
└── claims.json
```

### **Module responsibilities**

|Module|Responsibility|
|---|---|
|`main.py`|Orchestrate the matching pipeline|
|`models.py`|Shared record and comparison data structures|
|`loader.py`|Read, validate and write CSV|
|`normalization.py`|Field-specific transformations|
|`indexing.py`|Build indexes and retrieve candidates|
|`similarity.py`|Calculate comparison features|
|`matcher.py`|Decide whether pairs match|
|`evaluation.py`|Calculate evaluation metrics independently|
|`config.py`|Weights, thresholds and matching configuration|

Simple functions should be sufficient for most components. We don't need elaborate class hierarchies or abstract interfaces.

## Pseudo code 
```
FUNCTION reconcile(file_a, file_b, output_file):

    records_a = load_csv(file_a)
    records_b = load_csv(file_b)

    normalized_a = normalize(records_a)
    normalized_b = normalize(records_b)

    indexes = build_indexes(normalized_b)

    matches = empty collection

    FOR each record_a IN normalized_a:

        candidates = retrieve_candidates(
            record_a, indexes
        )

        FOR each record_b IN candidates:

            features = compare(
                record_a, record_b
            )

            IF is_match(features):

                matches.add(
                    record_a.id,
                    record_b.id
                )

    write_csv(matches, output_file)
```