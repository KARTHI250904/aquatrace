---
trigger: always_on
---

# Engineering Rules

- Python 3.11+, type hints, small functions, docstrings stating inputs, outputs and units.
- Every new function gets a `pytest` test in the same task.
- Parameterised SQL only. No secrets in code; use environment variables and `.env` (ignored by Git).
- Fixed random seeds. Pin dependency versions.
- Chronological splits only for time series; no shuffling.
- Ask before running any command that deletes files or installs system packages.
