# SynGuard

SynGuard is a small offline prototype for recording manual release checks and deciding whether a candidate is ready for review. It has no dependencies beyond Python 3.10+. It does not inspect your system, run the checks, or publish anything.

## Quick start

```sh
python syn_guard.py example-checklist.json
python -m unittest discover -v
```

The example intentionally reports `BLOCKED`. Copy it for a real release and update each status to match what was actually tested.

A checklist has a release name and one or more checks with a unique ID, title, and status: `pass`, `fail`, or `pending`. Checks are required unless explicitly marked `"required": false`. Pending or failed required checks block readiness; optional ones are listed as advisory.

| Exit | Meaning |
| --- | --- |
| 0 | All required checks passed |
| 1 | One or more required checks did not pass |
| 2 | Invalid arguments, unreadable file, or invalid checklist |
