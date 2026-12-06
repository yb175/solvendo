# PR 3: Candidate search results

The runtime index retrieves possible B IDs through exact normalized full/core names, core name tokens, trigrams within core name tokens, and metadata (exact normalized address or the complete jurisdiction/city/year tuple). It unions the four results without stopping on an exact hit. The index never reads the sample key; the measurement script uses it only to count labeled links retrieved.

## Why fragment lookups are limited

An unrestricted full-input retrieval run did not finish within the 85-second command timeout. Counting posting lengths without materializing candidate sets gave 219,645,200 token hits and 1,697,042,629 trigram hits, before deduplication. Direct comparison of indexed keys for the labeled pairs showed that unrestricted retrieval would find 1,604 of 1,649 (97.27%).

The baseline skips individual token and trigram postings longer than 150 B IDs. It does not cap exact-name or metadata results, or cap the final union. On this sample, that trades 27 labeled links for much lower lookup volume. The cutoff is provisional; its effect on unseen data is unverified.

## Bounded full-input run

On the supplied 50,000-by-50,000 registers, pinned to one CPU with `taskset -c <allowed-cpu> python3 -m scripts.measure_candidates`:

- Index build: 0.88 s. Retrieval, deduplication, and metric collection: 1.95 s. These phase times exclude loading and normalization and do not measure future scoring or classification.
- 11,024,081 postings visited; 6,069,685 distinct candidate pairs. Candidates per A row: median 121, p95 145, maximum 412.

| Paths enabled | Labeled links retrieved | Candidate recall |
|---|---:|---:|
| All four | 1,577 / 1,649 | 95.63% |
| Without exact name | 1,577 / 1,649 | 95.63% |
| Without token | 1,468 / 1,649 | 89.02% |
| Without trigram | 1,569 / 1,649 | 95.15% |
| Without metadata | 1,538 / 1,649 | 93.27% |

These are candidate-recall results on inspected labels, not end-to-end accuracy. Exact name contributed no unique labeled links in this run but remains enabled. The 72 missed links cannot be recovered by scoring. Conversely, 6.07 million candidate pairs may still be expensive to score; the 90-second end-to-end requirement is not yet verified.
