# Company-register exploratory data analysis

## Scope and evidence

[The problem statement](01-problem-statement.md) asks for cross-register company links, not necessarily one-to-one. This analysis profiles both supplied registers in full and uses `dataset/sample_key.csv` for labeled examples and agreement rates. It does not infer links for unlabeled rows. Counts are from UTF-8 CSV parsing, excluding headers; raw comparisons use exact strings, with only the empty string counted as blank. Date interpretation is reported separately. The key's sampling and labeling methods are not documented in the supplied files, and its labels are not independently verified company identities.

## 1. Structure, missingness, and uniqueness

Both files have the same seven columns and exactly **50,000 data rows** each. `register_a.csv` is 3,491,948 bytes and `register_b.csv` is 3,481,206 bytes. All rows have seven fields; addresses with commas are quoted CSV fields, not extra columns.

| Column | Purpose and observed contents | A blank (% of rows) | A distinct nonblank | B blank (% of rows) | B distinct nonblank |
|---|---|---:|---:|---:|---:|
| `record_id` | Row identifier local to a register | 0 | 50,000 | 0 | 50,000 |
| `name` | Recorded company name, including legal form where supplied | 313 (0.63%) | 49,096 | 327 (0.65%) | 49,230 |
| `jurisdiction` | Two-letter country code: AE, BR, DE, FR, GB, IN, JP, NL, SG, US | 4,143 (8.29%) | 10 | 4,076 (8.15%) | 10 |
| `city` | Locality; sometimes abbreviated or populated with an address | 11,114 (22.23%) | 257 | 11,114 (22.23%) | 240 |
| `address_line` | Address text; sometimes just a city | 27,388 (54.78%) | 20,582 | 27,511 (55.02%) | 20,471 |
| `incorporated` | Incorporation date or year; also contains placeholders and invalid dates | 18,900 (37.80%) | 21,056 | 18,819 (37.64%) | 21,192 |
| `registry_ref` | Reference stored with a register-specific prefix; sparse and not row-unique | 35,935 (71.87%) | 13,909 | 36,139 (72.28%) | 13,710 |

- **Exact duplicates:** Including `record_id`, zero in either file. Excluding it, A has 24 repeated six-field tuples covering 52 rows (28 extra copies); B has 22 covering 44 rows (22 extra copies). A has 21 groups of size two, two of size three, and one of size four; B has only groups of size two. E.g. `A000083` and `A036344` both record `Kalind National Rubber SARL`, `FR`, `Nantes`, and three blanks; `B000203` and `B032147` share even their reference `B61118057`. Identical field values alone do not establish entity identity.
- **Repeated names:** 584 distinct nonblank names repeat in A and 437 in B; the maximum exact nonblank name frequency is three in each. There are 5,512 exact nonblank names and 162 exact six-field tuples shared across registers. These are distinct strings/tuples, not verified matches. Only four labeled pairs share an exact six-field tuple.

## 2. Name, date, city, and address variation

**Names.** A has 5,079 uppercase names, 1,490 lowercase names, and 3,035 names with consecutive spaces; B has 7,321, 2,379, and 3,077 respectively (Python string casing, ignoring uncased characters). Among labeled pairs with both names present, 1,369/1,639 differ exactly. Of those 1,369, 275 differ only by case; ignoring both case and whitespace differences raises that to 347. These are descriptive comparisons, not identity rules.

**Dates.** Format counts below are mutually exclusive. Valid slash dates were checked under both day-first and month-first interpretations. Valid years range from 1954 to 2024 in both files.

| Incorporation value | A | B | Example or meaning |
|---|---:|---:|---|
| Empty | 18,900 | 18,819 | No text supplied |
| Valid slash date | 12,237 | 12,377 | `19/09/1954`, `09/21/2023` |
| Valid ISO date | 6,160 | 6,170 | `1980-04-04` |
| Day, abbreviated month, year | 6,203 | 6,151 | `2 Nov 1973` |
| Year only | 6,219 | 6,189 | `1957`; day and month unknown |
| Nonempty placeholders | 127 | 152 | `-` (76/76), `N/A` (51/76) |
| Invalid calendar values | 154 | 142 | `0000-00-00` (86/72), `31/02/1990` (68/70) |

Of the valid slash dates, 3,584 A / 3,642 B require day-first, 3,514 / 3,563 require month-first, 482 / 465 give the same result under both (day equals month), and **4,725 / 4,777 can denote two different dates**. The files cannot each be assigned a single slash convention. In the labeled pair `A000144`–`B000034`, `08/06/1986` and `06/08/1986` are compatible under opposite conventions, but the data do not establish which calendar date is correct.

**Locations.** There are 3,912 A / 3,880 B city values shaped like three-letter uppercase codes. Labeled examples include `Singapore` vs `SIN` and `CHI` vs `Chicago`; `Munchen`, `Koln`, and `Sao Paulo` also occur as plain ASCII spellings. There are 142 A / 125 B city values containing comma-space; in 96 / 94 rows the text after the final comma is exactly the entire address field, consistent with the fields being swapped. For example `A000008` has city `34 Compound, Osaka` and address `Osaka`. There are also 221 A / 239 B address values equal to a nonblank, comma-free city string observed in the same file; this includes some suspected swaps and is not an additional disjoint count. Address repetition alone does not establish occupancy or identity.

## 3. What the sample key confirms

The key has 2,569 distinct data rows and 2,500 distinct A IDs (5% of register A). All 2,500 referenced A IDs and all nonblank B IDs resolve; no A ID has both a blank and a nonblank B entry. Treating a blank B as the supplied no-match label:

| Labeled A outcome | A records | % of labeled A |
|---|---:|---:|
| No match | 920 | 36.80% |
| Exactly one match | 1,514 | 60.56% |
| Exactly two matches | 63 | 2.52% |
| Exactly three matches | 3 | 0.12% |
| Multiple matches (two or three) | 66 | 2.64% |

The 1,649 positive pairs involve 1,647 distinct B IDs: 1,645 B IDs link to one A and two (`B001094`, `B018762`) link to two A IDs in the key. The remaining 47,500 A rows have unknown match counts, and the 48,353 B IDs not named in the key are **not** confirmed unmatched. The key is sorted by A ID; its coverage does not establish that it is representative, that B-side degrees are complete, or that three is a dataset-wide maximum.

### Labeled matches and nonmatches

| Labeled pair | Observed differences |
|---|---|
| `A000003`–`B020583` | `Mahenust  and Sons Infrastructure Private Limited` vs `Mahenust & Sons Infrastruucture Pvt Limited`; same Jaipur, but jurisdiction and date only in A and address only in B. |
| `A000085`–`B002280` | `Ravika International Glass SA` vs `Ravika Intl. Glass SA`; same BR, Curitiba, and address. |
| `A000047`–`B030418` | `LORORN CABLES PTE LTD` vs `Lororn Cables Pte. Ltd.`; same SG and Singapore, date and address only in A, same reference digits. |
| `A000702`–`B040260` | `Jetty Brothers Trading KK` vs `jetty bros. trading kabushiki kaisha`; same JP, city only in A, date only in B. |
| `A014757`–`B047094` | Same name and jurisdiction. A has city `SIN` and address `170 Export Promotion Zone, Singapore`; B puts that full address in `city` and `Singapore` in `address_line`. |
| `A011258`–`B005120`, `B024769`, `B045020` | Three B rows for `Arind Exports Logistics A.G.`; suffix punctuation/case varies, and the B rows differ in which address, date and reference values are present. |

Even identical names can occur on different companies **according to the supplied no-match labels**. Eight exact and one additional case-insensitive same-name cross-register pair involve a no-match A row. Examples:

| No-match A vs lookalike B | Evidence beyond the label |
|---|---|
| `A005815` vs `B030936`: `Xanzon and Sons Paper Pte. Ltd.` | AE / Abu Dhabi vs SG / Singapore. |
| `A023263` vs `B035111`: `Galith Allied Systems Pte. Ltd.` | IN / Bengaluru / `1986` vs SG / blank city / `11/10/1990`. |
| `A046811` vs `B021740`: `Shantyer Imports Holdings Private Limited` (uppercase in B) | Both IN, but Ahmedabad / `1 Oct 1990` vs Bengaluru / `2004`. |

The differences support the key's interpretation, not independent proof of corporate identity. Conversely, `A000930`–`B034658` **is** labeled positive despite `YORAVI INTERNATIONAL ENTERPRISES CORP` vs `Lorind Brothers Glass Corporation`; the address is identical and reference digits agree. An alias, injected noise, and a label issue cannot be distinguished from the supplied data alone.

## 4. Field agreement on the 1,649 positive pairs

Each pair contributes once, so A rows with several matches contribute several times. Equal means **exact and nonblank**. The final column uses only pairs with both fields populated, not all 1,649 pairs.

| Field | Both blank | A only blank | B only blank | Equal | Different | Equal when both present |
|---|---:|---:|---:|---:|---:|---:|
| `record_id` | 0 | 0 | 0 | 0 | 1,649 | 0% (different namespaces) |
| `name` | 0 | 5 | 5 | 270 | 1,369 | 16.47% |
| `jurisdiction` | 13 | 108 | 123 | 1,405 | 0 | 100% |
| `city` | 74 | 296 | 305 | 805 | 169 | 82.65% |
| `address_line` | 530 | 386 | 410 | 320 | 3 | 99.07% |
| `incorporated` | 236 | 396 | 383 | 126 | 508 | 19.87% |
| `registry_ref` | 836 | 345 | 326 | 0 | 142 | 0% raw; 100% on digits |

For incorporation, 634 pairs have two nonblank strings but only 627 have two parseable dates or years. Of those 627, 298 have two unambiguous full dates that agree, 119 have at least one ambiguous full date with a compatible interpretation, and 210 agree at year precision (at least one side supplies only a year). None are incompatible when allowing both slash conventions. This is **compatibility**, not verification of the ambiguous dates, and says nothing about dates outside the labeled pairs. For addresses, the 99.07% rate is conditional on only 323/1,649 pairs having both fields. The three raw disagreements are the Tejasan field swap above and `A001041`–`B019846` and `A045557`–`B038507`, where one side records only the city and the other a fuller address.

## 5. Unusual patterns and potential leakage

- **Reference digits are a strong dataset artifact to investigate.** Every populated reference has the form `A` or `B` followed by eight digits, with the prefix determined by the file. Raw references cannot agree across files, but **all 142** positive pairs with two populated references share the numeric portion. Across both complete registers, 2,531 distinct numeric portions are shared, producing 2,580 cross-file row pairs with the same digits. Among these, 142 have a labeled A row and all 142 are in the key; the other 2,438 involve unlabeled A rows. Inside A/B, respectively, 156/151 distinct reference values each occur twice. The digits could be a legitimate shared identifier or an artifact of data construction; their provenance, precision beyond the key, and behavior on unseen data are unknown. Only 8.61% of labeled positives have two references at all.
- **Labels and row identifiers are separate concerns.** `sample_key.csv` directly gives answers for some A rows and is not an input listed for the required command. Results on labels inspected here are descriptive, not independent held-out evidence. Row IDs are sequential in file order from `000000` to `049999` under each prefix. The numeric portion identifies position within a file, not a proven shared entity ID. Whether any ordering pattern generalizes is unknown.
- **Correlated rows and templated data.** Exact duplicate payloads, multiple labeled links for some companies, recurring address templates (e.g. numbered `Commerce House`, `Compound`, `Trade Centre`), and repeated names make a random row- or pair-level evaluation split vulnerable to having near-copies on both sides of the split. These patterns are consistent with constructed data but do not prove how it was generated. Full-population match rates, the sample design, label accuracy, and the prevalence of these artifacts on unseen data remain unverified.
