---
description: Run tests, lint, and list which FR and TC identifiers are covered; update the traceability table.
---

1. Run the full test suite (`pytest`) and linter/type-checker on `src/` and `tests/`.
2. List which Functional Requirements (`FR-01` to `FR-45`) and Test Cases (`TC-01` to `TC-24`) are covered by implemented code and observed passing tests.
3. Update the traceability table in `docs/decisions.md` or `docs/SRS.md` Appendix B (never mark any `TC-*` row as Passed without observed test output in this session).
4. Report any failing tests, uncovered requirements, or discrepancies concisely.
