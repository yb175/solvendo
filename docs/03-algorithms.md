# Matching Algorithm Research

## 1. Overview

The Reconciler is an entity-resolution problem where the objective is to identify records representing the same company across two registers.

Each register contains 50,000 records, resulting in 2.5 billion possible pair comparisons.

The matching problem can be divided into three parts:

- **Candidate generation:** Identify potentially matching records efficiently.
- **Similarity calculation:** Measure similarities between individual fields.
- **Match classification:** Determine whether two records represent the same company.

## 2. String Similarity Algorithms

### 2.1 Exact Matching

Compares two strings for exact equality.

**Advantages:**
- Fast and simple.
- Useful after data normalisation.
- Suitable for establishing a baseline.

**Limitations:**
- Cannot handle spelling mistakes, abbreviations or different word orders without preprocessing.

### 2.2 Levenshtein Distance

Calculates the minimum number of insertions, deletions and substitutions required to transform one string into another.

**Example:**

`Industries` → `Industres`

Edit distance: 1

**Time complexity:** O(m × n), where m and n are the string lengths.

**Advantages:**
- Handles spelling mistakes and missing characters.
- Provides a measurable string similarity score.

**Limitations:**
- Computationally expensive for large numbers of comparisons.
- Sensitive to word ordering.
- Does not naturally understand abbreviations.

### 2.3 Damerau-Levenshtein Distance

Extends Levenshtein distance by supporting adjacent character transpositions.

**Example:**

`Brothers` → `Bor thers` (without the space)

An adjacent character transposition requires one operation.

**Advantages:**
- Handles common typing mistakes.
- More flexible than standard Levenshtein distance.

**Limitations:**
- Computationally expensive.
- Does not handle semantic differences.

### 2.4 Jaro-Winkler Similarity

Measures similarity using matching characters, character positions, transpositions and a bonus for common prefixes.

**Example:**

`Mahenust` → `Mahenusst`

**Advantages:**
- Effective for short names and minor spelling variations.
- Useful in record-linkage problems.

**Limitations:**
- May assign misleadingly high scores to different companies sharing common prefixes.
- Sensitive to word ordering.

### 2.5 Jaccard Similarity

Measures similarity between two sets by dividing the size of their intersection by the size of their union.

**Formula:**

`J(A, B) = |A ∩ B| / |A ∪ B|`

**Example:**

- A: `{reliance, industries, limited}`
- B: `{industries, reliance, limited}`

Similarity: 1.0

**Advantages:**
- Handles reordered words.
- Suitable for company names and addresses.
- Relatively inexpensive.

**Limitations:**
- Misspelled tokens are treated as different tokens.
- All tokens have equal importance unless weighting is introduced.

### 2.6 Character N-gram Similarity

Divides strings into overlapping sequences of N characters.

For trigrams, N = 3.

**Example:**

- `RAVIKA`: `RAV`, `AVI`, `VIK`, `IKA`
- `RAVICA`: `RAV`, `AVI`, `VIC`, `ICA`

Common trigrams: `RAV`, `AVI`

**Advantages:**
- Handles partial spelling variations.
- Useful for similarity calculation and candidate generation.
- Can be combined with inverted indexes.

**Limitations:**
- Less informative for very short strings.
- Common trigrams may produce irrelevant candidates.

### 2.7 Soundex

Converts words into phonetic codes based on their pronunciation.

**Advantages:**
- Handles some phonetic spelling variations.
- Computationally inexpensive.

**Limitations:**
- Primarily designed around English pronunciation.
- May perform poorly on international company names.
- Different words can produce identical codes.

## 3. String Similarity Comparison

| Algorithm | Handles Typos | Handles Word Reordering | Relative Cost |
|---|---|---|---|
| Exact Matching | No | No | Very Low |
| Levenshtein | Yes | Poorly | Medium–High |
| Damerau-Levenshtein | Yes | Poorly | Medium–High |
| Jaro-Winkler | Yes | Poorly | Medium |
| Token Jaccard | Poorly | Yes | Low |
| Character N-grams | Yes | Partially | Low–Medium |
| Soundex | Phonetic variations | No | Low |

## 4. Candidate Generation

Comparing every record in Register A against every record in Register B would require:

`50,000 × 50,000 = 2,500,000,000 comparisons`

Candidate generation reduces the number of pairs requiring expensive similarity calculations.

### 4.1 Exact Blocking

Groups records using shared field values, such as jurisdiction or normalised company names.

**Advantages:**
- Fast and easy to implement.
- Significantly reduces unnecessary comparisons.

**Limitations:**
- Missing or incorrect fields can cause valid matches to be excluded.
- Requires fallback strategies.

### 4.2 Token-Based Inverted Index

Maintains a mapping between individual tokens and the records containing them.

**Example:**

```text
reliance   → B001, B003
industries → B001
textile    → B003
```

**Advantages:**
- Efficient candidate retrieval.
- Supports partial name matching.
- Straightforward in-memory implementation.

**Limitations:**
- Common tokens may produce large candidate sets.
- Exact token lookup may miss misspelled words.

### 4.3 Trigram-Based Inverted Index

Maintains a mapping between character trigrams and records containing those trigrams.

**Advantages:**
- Retrieves candidates despite spelling variations.
- Does not require complete name equality.

**Limitations:**
- Additional memory consumption.
- Common trigrams can produce excessive candidates.

### 4.4 Sorted Neighbourhood

Sorts records using a selected key and compares records within a moving window.

**Advantages:**
- Reduces the number of comparisons.
- Relatively simple and efficient.

**Limitations:**
- Sensitive to sorting keys and window size.
- Similar records may be positioned far apart.

### 4.5 MinHash and Locality-Sensitive Hashing (LSH)

Uses approximate similarity signatures to identify potentially similar records without comparing every possible pair.

**Advantages:**
- Suitable for large datasets.
- Efficient approximate candidate retrieval.

**Limitations:**
- More implementation complexity.
- May exclude genuine matches.
- Potentially unnecessary for the given dataset size.

## 5. Candidate Generation Comparison

| Approach | Relative Speed | Main Limitation |
|---|---|---|
| Brute Force | Very Low | Excessive comparisons |
| Exact Blocking | Very High | Missing and inconsistent fields |
| Token Inverted Index | High | Misspelled tokens |
| Trigram Inverted Index | High | Large candidate sets |
| Sorted Neighbourhood | High | Sensitivity to sorting keys |
| MinHash + LSH | High | Approximation and complexity |

Candidate generation should prioritise recall because a genuine match excluded at this stage cannot be recovered during subsequent classification.

## 6. Match Classification Approaches

### 6.1 Rule-Based Matching

Uses explicit conditions to accept or reject candidate pairs.

**Examples:**
- Highly similar names with compatible incorporation dates.
- Identical names with matching jurisdictions and addresses.
- Conflicting geographical information as negative evidence.

**Advantages:**
- Explainable.
- Easy to test.
- Computationally inexpensive.

**Limitations:**
- Complex rules can become difficult to maintain.
- Manually selected rules may overfit the development dataset.

### 6.2 Weighted Similarity Scoring

Combines individual field similarity scores using assigned weights.

**Formula:**

`Score = Σ(weight × field_similarity)`

A candidate is accepted when its score meets a selected threshold.

**Advantages:**
- Simple and flexible.
- Combines multiple sources of evidence.
- Thresholds can be calibrated using labelled data.

**Limitations:**
- Requires weight and threshold calibration.
- Missing fields require careful handling.
- Strong similarities may incorrectly compensate for contradictory evidence.

### 6.3 Fellegi-Sunter Model

A probabilistic record-linkage model that measures how informative field agreements and disagreements are.

**Formula:**

`w = log(m / u)`

Where:

- `m`: Probability of observing a comparison outcome among matching records.
- `u`: Probability of observing the same outcome among non-matching records.

**Advantages:**
- Established statistical approach to entity resolution.
- Differentiates common agreements from distinctive agreements.
- Provides interpretable evidence weights.

**Limitations:**
- Requires probability estimation.
- Conditional independence assumptions may not always hold.
- Requires additional statistical validation.

### 6.4 Supervised Classification

Uses labelled matching and non-matching pairs to train a classifier, such as logistic regression.

Possible input features include:

- Company name similarity.
- Token similarity.
- Jurisdiction agreement.
- City similarity.
- Address similarity.
- Incorporation date compatibility.
- Missing-value indicators.

**Advantages:**
- Learns feature weights from labelled examples.
- Can combine multiple matching signals.

**Limitations:**
- Requires representative training examples.
- Sensitive to negative sampling and class imbalance.
- May overfit the provided dataset.

## 7. Field-Level Comparison Options

| Field | Potential Comparison Techniques |
|---|---|
| `record_id` | Record identification only |
| `name` | Exact matching, Levenshtein, Jaro-Winkler, Jaccard, character N-grams |
| `jurisdiction` | Exact comparison with missing-value handling |
| `city` | Normalised comparison and abbreviation handling |
| `address_line` | Normalised comparison and token similarity |
| `incorporated` | Date compatibility and year comparison |
| `registry_ref` | Requires further investigation due to potential dataset artefacts |

## 8. Available Libraries


### Python 

| Library | Purpose |
|---|---|
| [RapidFuzz](https://github.com/rapidfuzz/RapidFuzz) | Efficient string similarity |
| [Splink](https://github.com/moj-analytical-services/splink) | Probabilistic record linkage |
| [Dedupe](https://github.com/dedupeio/dedupe) | Machine learning-based entity resolution |
| [Record Linkage Toolkit](https://recordlinkage.readthedocs.io/) | Candidate generation, comparison and classification |

## 9. Evaluation Considerations

Each approach should eventually be evaluated against:

- Precision.
- Recall.
- F1 score.
- Candidate recall.
- Number of candidate comparisons.
- Execution time on a single CPU core.
- Memory consumption.
- Generalisation to unseen records.
- Offline reproducibility.

## 10. Research Status

The algorithms and libraries documented above are potential approaches, not final implementation decisions.

No algorithm has been benchmarked against the provided dataset yet.

Final selection should be based on dataset characteristics, implementation complexity, measured accuracy, runtime constraints and generalisation performance.