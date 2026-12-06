# Offline setup

The tested submission target is **x86-64 Linux, CPython 3.12, glibc 2.27 or newer**, with Python's `venv` and `pip` available. Bring these prerequisites and the repository (including `vendor/wheels`) onto the machine before disconnecting it. No package download or `uv` sync is needed at runtime. The supplied offline wheel does not cover other Python versions, architectures, or musl-based Linux.

From a fresh copy of the repository, create the submission environment and install the hash-pinned wheel:

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip --isolated install --no-index \
  --find-links vendor/wheels --require-hashes -r requirements.txt
```

Use an empty `.venv` path; do not reuse a development environment created for a different Python version. `pyproject.toml` and `uv.lock` describe a separate development environment, not the offline submission install. The launcher prefers the repository's `.venv/bin/python` and otherwise uses `python3` on `PATH`.

```sh
./run.sh dataset/register_a.csv dataset/register_b.csv /tmp/matches.csv
python3 dataset/check_format.py /tmp/matches.csv
```

The assessment command takes any paths to the two registers and the output file. It does not use the sample key. The format checker only checks syntax, not whether the companies match.

## Verify labeled development results

```sh
python3 scripts/verify_matches.py /tmp/matches.csv dataset/sample_key.csv
```

The verifier reports pair precision and recall, counts of false positives and missed links, and up to five examples of each. Predictions for A IDs absent from the key are excluded, not counted as errors. An empty predictions file is valid for the verifier and yields undefined precision; the supplied format checker reports an empty file as a failure. Metrics from the supplied sample are development diagnostics, not independent accuracy estimates.

## Run tests

In a development environment with `pytest` and RapidFuzz installed, run `python -m pytest -q` from the repository root. Neither `pytest` nor the verifier is required by `run.sh`.

See [PR 6 validation results](docs/09-validation.md) for the clean-container run.
