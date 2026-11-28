# SynGuard 0.1

SynGuard turns manual release checks into a reproducible, offline go/no-go report. It does **not** run the checks, validate external evidence, connect to accounts, or deploy anything. It supports Python 3.10+ and has no runtime dependencies.

## Run it

From a checkout:

```sh
python syn_guard.py example-checklist.json
python syn_guard.py --format json example-checklist.json
python syn_guard.py --version
python -m unittest discover -v
```

Alternatively, in a virtual environment, run `python -m pip install .` and call `synguard` instead of `python syn_guard.py`. Source execution requires no installation; building a wheel requires setuptools and a compatible pip.

The example deliberately exits 1. Copy it to a release-specific path, set the release label, and update the statuses only after the manual checks were actually performed. Use unique, stable IDs such as `smoke-test`. Save JSON as UTF-8; a BOM is accepted. The [checklist schema](checklist.schema.json) provides editor completion; SynGuard itself enforces unique IDs and rejects duplicate JSON keys.

| Exit | Meaning |
| --- | --- |
| 0 | All required checks passed |
| 1 | At least one required check is pending or failed |
| 2 | Invalid arguments, unreadable file, or invalid checklist |

Optional non-passing checks are advisory, not blocking. In CI, call the command directly to enforce the exit code; in scripts, use `--format json` to read structured results. Output version 1 includes `release`, `ready`, `counts`, `blockers`, and `advisories`; invalid input goes to stderr without a partial report.

## Safety and scope

The checklist is local data, not executable configuration. A passing report records assertions, not proof of a completed test. Avoid personal data or secrets in labels if saving reports in CI artifacts.
