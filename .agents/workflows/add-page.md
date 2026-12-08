---
description: Add one Streamlit page from SRS Section 24 with source, period, and limitation notes.
---

1. Read `docs/SRS.md` Section 24 (and FR-38 to FR-45) for the target page row.
2. Implement the Streamlit page in `src/aquatrace/dashboard/` consuming pre-aggregated tables or FastAPI endpoints, with persistent filters and CSV export where applicable.
3. Ensure every chart states its data source, observation period, sign convention (larger = deeper, metres bgl), and link/notice of known limitations, and keeps missing months as visible gaps (never joined by lines).
4. Add smoke tests or rendering checks in `tests/`.
5. Open the page in the built-in browser (or verify via browser subagent), capture a screenshot, and check against FR-38 to FR-45.
