# Baseline error analysis

**The main recall bottleneck is classification, not the posting limit.** Of 324 missed labeled pairs, **72 (22.2%) were never retrieved** and **252 (77.8%) were retrieved but rejected**. The 150-posting limit accounts for 27 retrieval misses, but only **five** of those would be accepted by the unchanged classifier if retrieved.

## Method and baseline

Regenerated the predictions with the current `run.sh` and confirmed the output was byte-for-byte identical to the existing `matches.csv`. Replayed all **307,395 candidate pairs for the 2,500 labeled A IDs** and verified that the accepted pair set matched the submission on those IDs. For the retrieval counterfactuals, tested which exact index keys the labeled pairs share and counted posting lengths. For the classifier counterfactuals, checked one additional acceptance rule at a time over all 307,395 candidates without modifying the runtime code. Outcomes are relative to the inspected sample key, not independent company identities or estimates for unseen data.

| Baseline measure | Result |
|---|---:|
| Labeled positive pairs | 1,649 |
| Accepted labeled positives | 1,325 |
| Predictions not listed for labeled A IDs | 5 |
| Missed labeled positives | 324 |
| Pair precision / recall / F1 | 99.62% / 80.35% / 88.96% |
| Candidate recall | 1,577 / 1,649 = 95.63% |
| Full-register candidate pairs | 6,069,685 |
| Candidates per A row (median / p95 / max) | 121 / 145 / 412 |
| Posting entries visited, before deduplication | 11,024,081 |
| Index build / lookups, union and metrics | 0.69 s / 1.74 s, CPython 3.12 on one core |
| Full `run.sh` including output | 42.30 s, local CPython 3.13.15 + RapidFuzz 3.14.7, one CPU and networking disabled |
| Pinned offline submission runtime | 52.62 s in the [PR 6 clean-container run](09-validation.md), CPython 3.12 + RapidFuzz 3.14.6, one CPU and networking disabled |

The lookup phase excludes loading, normalization, feature extraction, classification, and output. The two end-to-end timings are from different environments, not evidence of a code speedup.

## Candidate search: which indexes found the links?

Counts overlap: a single pair can be found by several paths. The last column is the number lost if that path alone is removed under the current configuration.

| Index | Retrieved labeled positives | Of those, accepted | Of those, rejected | Unique to path |
|---|---:|---:|---:|---:|
| Exact normalized name | 1,263 | 1,221 | 42 | 0 |
| Distinctive token | 1,527 | 1,306 | 221 | 109 |
| Character trigram | 650 | 567 | 83 | 8 |
| Metadata | 534 | 469 | 65 | 39 |
| Union | 1,577 | 1,325 | 252 | — |

Exact name added no unique labeled candidates here. It does not follow that it is redundant on unseen input, and this analysis does not propose removing it.

### Effect of the 150-posting limit

The limit applies to individual token and trigram postings, not to the number of candidates per A record. Of the 72 retrieval misses:

- **27** share at least one token or trigram key, but every shared posting is above the limit: 13 have only shared trigram keys, and 14 have both shared token and trigram keys. With unrestricted lookup, the current classifier would accept **5** and still reject **22**.
- **45** have no shared key even without a limit. Seven lack a core name on one side. Of these 45, 36 share a populated jurisdiction, 12 share both jurisdiction and city, and 10 share both jurisdiction and incorporation year. These groups overlap. None would pass the current classifier if simply injected as candidates. Looser metadata keys could make some of them visible, but retrieval alone does not solve them.

| Fragment posting limit | Candidate recall | Classified true positives if the current classifier is unchanged | Full-register postings visited |
|---|---:|---:|---:|
| 150 | 1,577 (95.63%) | 1,325 | 11,024,081 |
| 250 | 1,577 (95.63%) | 1,325 | 15,605,327 |
| 500 | 1,581 (95.88%) | 1,327 | 25,739,699 |
| Unrestricted | 1,604 (97.27%) | 1,330 | 1,916,918,491 |

At **500**, the retrieval-only replay measured **14,769,981 candidates** (median 246, p95 600, max 1,473) and **3.58 s** for lookups, union and metrics, excluding scoring. That is **2.43×** the pairs to score for only two additional labeled predictions under the current classifier. The unrestricted row was calculated from shared keys, not an end-to-end run. False positives under these alternate limits were not measured.

Example: `A005932`–`B042339` (`Dhanor` vs `Dhanorn Adhesives`) agree on Jaipur and the exact incorporation date. The shared token `adhesives` has **1,117** B postings and their shortest shared posting is trigram `ano` with **365**, so 150 loses the pair. The existing classifier accepts it if retrieved.

## Classification: why 252 retrieved positives were rejected

The rows below are mutually exclusive. The label describes the first blocking rule, or the name-score band when no acceptance rule fired. The name score is the maximum of normalized core Levenshtein and token-sort similarities; a full normalized name is used separately for the exact-name fallback.

| Reason | Pairs | What happened |
|---|---:|---|
| Name below 0.82 or unavailable after other checks | 100 | Name was too weak for either fuzzy branch; the address/date branch did not help. |
| Name 0.82 to below 0.92, no exact address | 71 | The lower threshold requires an exact address; the city/date branch requires 0.92. |
| Exact full name, fallback blocked by city conflict | 42 | All 42 had a city conflict and an unknown address comparison; none was blocked by an address conflict in this group. |
| Name at least 0.92 without city/date corroboration | 23 | The high name score was not enough on its own; there was no earlier accepting rule. |
| Legal form veto | 16 | Thirteen compare `private limited` with `limited`; three compare `pte ltd` with `limited`. Removing only this veto would recover eight of the sixteen under the other rules. |
| Jurisdiction or date veto | 0 | Neither hard veto explains a retrieved labeled miss. |
| **Total** | **252** | |

Common patterns:

- **Location normalization:** **41 of the 42** exact-name blockers are a three-letter prefix versus the matching spelled-out city, such as `TOU`/`Toulouse`, `AMS`/`Amsterdam`, or `DUS`/`Dusseldorf`. Thirty have jurisdiction agreement. The remaining pair, `A048014`–`B042782`, compares `Bengaluru` with `217 Trade Centre, Bengaluru` misplaced in B's city field; B has a blank address, so today's swap rule does not fire.
- **Missing corroboration:** Of the 252, 236 lack two usable addresses, 179 lack comparable incorporation values, and 72 lack both comparable city and incorporation values. `A002220`–`B044685` (`Systems` vs `Sysstems`) has name score **0.968** and agrees on jurisdiction and legal form, but each record supplies a different kind of supporting field: A has a date, B has a city.
- **Abbreviation and suffix gaps:** `A000926`–`B017069` (`Pharmaceuticals` vs `PHARMA`) has a **0.830** name score and compatible incorporation, but no exact address. `A005122`–`B028004` (`Pte Ltd` vs `Pet. Ltd.`) has **0.929** name similarity and agreeing city and date, but the suffix typo is normalized as `limited` versus `pte ltd` and triggers the veto.
- **Substantially different names:** Across all 252, 25 have populated name scores below **0.50** and one lacks a usable name. `A000930`–`B034658` shares the exact address `266 Works, Manchester`, but has a **0.377** name score and no comparable dates. The label alone does not establish whether the name discrepancy reflects an alias, source error, or labeling artifact.

## All five false positives

All five were retrieved through **exact name and token** and accepted by the **exact full-name fallback**. All scored 1.0 on the three name comparisons and had unknown city, address, and incorporation comparisons. Three had jurisdiction agreement; two had no comparable jurisdiction. They provide no support for lowering fuzzy thresholds as a way to *remove* existing false positives.

| Predicted pair | Why the fallback accepted it | What the key says |
|---|---|---|
| `A001905`–`B048498` | `Hirayx Steel LTD` / `HIRAYX STEEL LIMITED`; B has no jurisdiction, city, address, or date. | A labeled unmatched. |
| `A023716`–`B032610` | `Praszon Group Alloys SA` with spacing and suffix-punctuation differences; BR agrees. | `B012500` is listed and was also accepted. It has the **same comparison features** against A, so a pair rule on those features cannot distinguish them. |
| `A025265`–`B004876` | Exact `Oriel Imports Fasteners Pte Ltd`; A has no jurisdiction or city and B has no date. | `B010734` is listed and was also accepted. Its **comparison features are identical** to the extra prediction's. |
| `A032522`–`B026145` | `Joross International Bearings Limited` / `Joross Intl. Bearings Ltd.`; GB agrees, B's city is blank. | `B009216` is listed but was rejected: `Manchester` vs `MAN` is a city conflict. A missing city was effectively less harmful than an unrecognized alias. |
| `A038658`–`B010385` | `Pelell Intl. Fasteners INC` / `Pelell International Fasteners Inc`; SG agrees, but neither city nor address nor date can be corroborated. | A labeled unmatched. |

Requiring city, address, or date corroboration on the exact-name fallback would remove all five observed extra predictions but also remove **269** current true positives. Requiring jurisdiction agreement on that fallback instead would remove **2** extras and **47** true positives. Neither is a good blanket restriction on this evidence. Do not force a single B per A to resolve ties: the sample key contains A records with several genuine B links.

## Recommended experiments, in order

1. **Fix city evidence before loosening the matcher.** Start with a reviewed alias list scoped by jurisdiction (use the other record's known jurisdiction only when unambiguous), and test address-shaped city values when the address field is blank. The 41 alias-like exact-name blocks are a more targeted opportunity than ignoring city conflicts. As a diagnostic comparison rather than a proposed rule, ignoring city conflicts for an exact name with agreeing jurisdiction and no address conflict recovers **30** labeled pairs and adds **2** extras on current candidates. Retest against different-city lookalikes.
2. **Test narrow name and suffix changes separately.** Normalize supported variants and distinguish a probable suffix typo from a genuine legal-form conflict. With the current candidates, a trial rule allowing name score ≥0.95 with agreeing jurisdiction and legal form and no city/address conflict would add **14 labeled links and 0 observed extras**. Lowering the existing city/date-supported cutoff to 0.90 adds **7 and 2**, and lowering it to 0.88 adds **14 and 3**. These trials are separate and may overlap; zero observed extras is not a guarantee.
3. **Keep the global posting limit for now.** If retrieval work is needed, test a bounded secondary lookup using strong metadata to narrow common-token/trigram results, rather than scoring 2.43× as many pairs at limit 500. Track both candidate recall and accepted-link recall. Loosening classification to exact address alone is also poor here: **16** recovered positives versus **134** additional predictions not listed in the key. Consider address specificity and independent corroboration instead.
4. **Inspect tied exact-name candidates rather than globally suppressing them.** The two identical-feature examples need new discriminating evidence or an explicit uncertainty policy, not a different threshold on the same features. Check the trade-offs on untouched labels before adopting a rule.
