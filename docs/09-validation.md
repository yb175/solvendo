# PR 6: Offline validation and sample-key verifier

[`scripts/verify_matches.py`](../scripts/verify_matches.py) is independent of the submission command and requires only Python's standard library. It checks the two-column format and ID syntax, rejects duplicate rows and contradictory key entries, and scores only A IDs covered by the supplied key. The key can list multiple positive B IDs per A; a blank B means that A is labeled unmatched. Precision and recall are reported as undefined when their denominator is zero. The verifier does not establish whether IDs exist in either input register or whether labels are correct.

## Clean-container run

A fresh staging directory contained only the tracked runtime package, launcher, pinned requirements, local wheel, two full registers, and the supplied format checker. It did not contain a virtual environment, prior predictions, or the sample key. The run used a local `python:3.12-slim` Linux/amd64 image (ID `sha256:229a2c5bfa27522db7815ea81f9bed70af17ccb9de9fc7ad142b1877b5830d36`), CPython 3.12.13, and glibc 2.41.

The container used `--pull=never --network=none --cpuset-cpus=<one allowed CPU>`. Inside it, the commands in [SETUP.md](../SETUP.md) installed RapidFuzz from the local wheel and ran the submission. CPU affinity was checked to contain exactly one CPU. The 90-second timeout and elapsed-time measurement covered `run.sh` from process start through completion, including reading inputs and writing predictions, but excluded environment creation and dependency installation.

| Check | Observed result |
|---|---|
| Offline setup with `--no-index --require-hashes` | Passed with bundled RapidFuzz 3.14.6 |
| Full-input single-core command | **52.62 seconds** out of the 90-second limit |
| Supplied format checker | Passed: **25,731** unique output pairs |
| Pytest | **71 passed** in both the pinned-runtime and existing development environments |

## Evaluation outside the container

The generated output was evaluated separately on the supplied sample key, never passed to the runtime container:

| Measure | Result |
|---|---:|
| Labeled A rows | 2,500 |
| Predictions excluded because A was unlabeled | 24,401 |
| Correct predictions | 1,325 |
| False positives relative to the key | 5 |
| Missed labeled links | 324 |
| Sample-key pair precision | 99.62% |
| Sample-key pair recall | 80.35% |
| Labeled no-match A rows with predictions | 2 of 920 |

No untouched labels were available, so **unseen accuracy was not verified**. The measured runtime applies to the supplied files on the tested machine, not to arbitrary register distributions or hardware. PR 6 does not change the matching rules or tune against the sample key.
