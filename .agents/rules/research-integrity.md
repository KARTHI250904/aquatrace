---
trigger: always_on
---

# Research Integrity Rules

- Never create, simulate or guess groundwater, rainfall, station or coordinate data.
- Files in `raw/` are read-only. Never modify, move or delete them. Work on copies in `data/`.
- Never interpolate missing values unless the task says so, and flag any filled value.
- Groundwater depth is metres below ground level. Larger = deeper. State this in outputs.
- Label every output `VERIFIED`, `PROPOSED`, `ASSUMED` or `PENDING VERIFICATION` as in `docs/SRS.md`.
- Project-defined indicators are labelled `PROJECT-DEFINED`, never as official CGWB classes.
- No model training until a suitability record exists. Always compare with persistence and seasonal-naive baselines.
- Never claim causation from correlation or SHAP.
- If a result differs from `docs/SRS.md` Section 13, report the difference; do not adjust data to match.
- Station identity is latitude/longitude rounded to 4 decimals (composite key with name where needed), never the station name alone (many names are `#REF!`).
- Never use the Madurai-area rainfall files (`R1`, `R2`), or the 2026 IMD snapshot (`R3`), as district rainfall for the four districts.
