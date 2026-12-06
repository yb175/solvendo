### Candidate Search Strategy

The system will maintain four types of indexes over Register B:

- Exact normalized name index.
- Distinctive token index.
- Character trigram index.
- Supporting metadata index.

For every record in Register A, retrieve candidates from all four index types, combine their results, and remove duplicate candidate IDs before feature extraction.

Do not terminate candidate search after finding an exact name match, as a record may have multiple valid matches.

Each index should apply appropriate filtering to prevent common tokens, trigrams, or metadata values from producing unnecessarily large candidate sets.

### Index Evaluation

Evaluate each index individually and as part of the combined candidate search pipeline.

Measure:

- Index construction time.
- Candidate retrieval time.
- Number of postings scanned.
- Number of unique candidate pairs.
- Average, median, 95th percentile, and maximum candidate count per record.
- Candidate recall.
- Unique matching pairs recovered by each index.
- End-to-end runtime and F1 score.

Perform ablation experiments by disabling one index at a time to measure its contribution.

Retain all four index types initially. Any subsequent removal or restriction should be justified by measured accuracy and runtime trade-offs rather than assumptions.

The final matching pipeline must remain within the 90-second, single-core execution limit.