---
description: Run the validation module on a named file, write counts to docs/dataset_inventory.md, and compare with SRS Section 13.
---

1. Read `docs/SRS.md` Sections 11.2, 13.2, 13.3, and 18.2.
2. Run the validation module (`src/aquatrace/validate`) on the named CSV file in `raw/` (read-only; never edit `raw/`).
3. Record observed row counts, station counts, missing values, sentinel (`999`) counts, `#REF!` station names, coordinate bounds flags, and exact vs conflicting duplicate counts in `docs/dataset_inventory.md`.
4. Compare every count against `docs/SRS.md` Section 13 and report any differences without adjusting data to match.
5. Run `pytest` for the validation tests and report the exact output.
