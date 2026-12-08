---
description: Add one FastAPI endpoint from SRS Section 23 with validation, error handling, and tests.
---

1. Read `docs/SRS.md` Section 23 (and relevant schema/methodology sections) for the target endpoint row.
2. Implement the endpoint in `src/aquatrace/api/` with typed Pydantic request/response models, parameterised SQL queries, pagination (`limit` default 100, max 1000; `offset`), role checks if applicable, and the standard error body `{code, message, details}`.
3. Enforce required research-integrity labels (`PROJECT-DEFINED`, non-causation notice, sign convention, or `404`/`409`/`422` refusal rules) as specified in Section 23.
4. Add unit/API tests in `tests/` covering valid requests, invalid inputs, error codes (`400`, `404`, `409`, `422`), and SQL-injection safety (`TC-22`).
5. Run `pytest` and report the exact test results.
