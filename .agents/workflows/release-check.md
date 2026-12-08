---
description: Run tests, rebuild containers, run the end-to-end pipeline on sample data, and report.
---

1. Read `docs/SRS.md` Sections 25 and 30.
2. Run the full `pytest` suite and record observed pass/fail counts and timings.
3. Verify `docker compose build` and `docker compose up -d` (database, API, dashboard) if Docker is available.
4. Run the end-to-end pipeline on the sample fixtures (archive, validate, preprocess, load, analysis, suitability check) and verify no `raw/` files were modified (re-hash SHA-256 check).
5. Report all observed logs and remind the user to fill in the "Actual" and "Status" columns in `docs/SRS.md` Section 25 from verified runs.
