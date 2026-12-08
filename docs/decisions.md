# AquaTrace — Decisions and Traceability Log

Records engineering and research decisions (including SRS Appendix C open items) and updated requirement/test traceability.

## Phase A Notes
- Python 3.14.2 virtual environment (`.venv`) present; Docker Desktop (`29.10.1`, Compose `v5.8.1`) installed and `aquatrace-db` (`postgis/postgis:16-3.4`) is running and healthy (`PostGIS 3.4` verified after running `CREATE EXTENSION IF NOT EXISTS postgis;` in the `aquatrace` database — Phase C `sql/schema.sql` must include `CREATE EXTENSION IF NOT EXISTS postgis;` for fresh volumes).
- Nine original CSVs archived read-only in `raw/` and registered in `data/dataset_registry.csv` (`source_url`, `download_date`, `licence` left `PENDING VERIFICATION` for manual completion per FR-04).
- `docs/SRS.md` (32 sections) is confirmed as the authoritative, latest SRS (`VERIFIED`).
- `02_technology_stack` (Figure 1a) and `07_dfd_level2_process_4` (Figure 5a) in `docs/diagrams/` are marked supplementary, not in the 32-section SRS; Figure 1a maps to nearest existing Sections `14.2, 14.3`, and Figure 5a maps to Section `15` (no `15.4`). Per `.agents/rules/architecture.md`, where a diagram has no matching SRS section, the SRS wins and supplementary figures are not built without user confirmation.

## Figure 1 & SRS Section 9 — Module-to-Folder Mapping (`PROPOSED`)

| Module # | SRS / Figure 1 Module | Architecture Layer | Package / Location |
| --- | --- | --- | --- |
| 1 | Data Acquisition (`Validation modules 1-2`) | Processing / Data | `src/aquatrace/ingest/` (`raw/` archive) |
| 2 | Dataset Validation (`Validation modules 1-2`) | Processing | `src/aquatrace/validate/` |
| 3 | Preprocessing (`module 3`) | Processing | `src/aquatrace/preprocess/` |
| 4 | Big Data Processing (chunked Pandas; PySpark optional per SRS 14.3) | Processing | `src/aquatrace/bigdata/` |
| 5 | Geospatial Integration (`module 5`) | Processing | `src/aquatrace/geo/` |
| 6 | Groundwater Trend Analysis (`seasonal, trend (6)`) | Analytics | `src/aquatrace/analysis/` |
| 7 | Rainfall Analysis (`module 7`) | Processing | `src/aquatrace/rainfall/` |
| 8 | Depletion Analysis (`Indicators: depletion, stress (8, 11)`) | Analytics | `src/aquatrace/indicators/` |
| 9 | Prediction (`RF, XGBoost (9)`) | Analytics | `src/aquatrace/ml/` |
| 10 | Explainable AI (`SHAP (10)`) | Analytics | `src/aquatrace/xai/` |
| 11 | Water Stress Indicator (`Indicators: depletion, stress (8, 11)`) | Analytics | `src/aquatrace/indicators/` |
| 12 | Visualisation and Dashboard (`Streamlit + Plotly dashboard (module 12)`) | Presentation | `src/aquatrace/dashboard/` |
| 13 | Report Generation (`PDF, CSV (module 13)`) | Presentation | `src/aquatrace/reports/` |
| 14 | Database Management (`PostgreSQL + PostGIS (14)`) | Data | `src/aquatrace/db/` and `sql/` |
| — | FastAPI Service (`REST endpoints, OpenAPI schema`) | Presentation | `src/aquatrace/api/` |


## Phase B / B2 Proposals (PROPOSED — Not Applied Across Datasets Until Approved)

### 1. Proposed Station Key Rule (`PROPOSED`)
- **Primary spatial identity:** Use `(network, round(latitude, 4), round(longitude, 4))` (`coord_key_4dp`) paired with cleaned station name (`station_name_clean | lat_4dp | lon_4dp`) where multiple distinct stations share rounded 4-decimal coordinates.
- **Corrupt / missing station names:** Spreadsheet error tokens (e.g. `#REF!` in `G5` Erode rows and `G6`) and blanks are never used as station identifiers; they map to `CORRUPT_NAME` in the staging composite key so coordinate identity (`lat_4dp | lon_4dp`) remains deterministic.
- **Missing coordinates:** Rows lacking valid latitude/longitude (`264` in `G5`, `1,183` in `G6`) retain a separate `MISSING_COORDS` suffix in staging, are excluded from spatial joins and station-level mapping, and remain flagged (`FLAG_MISSING_COORDS`).
- **G1 Station Code vs. coordinate disambiguation:** In `G1`, `Station Code` yields `653` distinct codes vs. `648` `(Station Name | lat_4dp | lon_4dp)` composite keys (5 pairs share name + 4-decimal coordinate). Phase C station loading must preserve `station_code` and reconcile these 5 pairs explicitly before deduplicating.

### 2. Proposed Overlap & Duplicate Rule Across `G1`, `G2`, `G3`, `G4`, `G5`, `G6` (`PROPOSED`)
- **Within-file exact duplicates:** Flag extra exact duplicates (`FLAG_EXACT_DUPLICATE`); retain all rows with `source_row` lineage in staging/raw, and keep only the first occurrence in analysis views.
- **Within-file conflicting duplicates:** Any `(dataset_code, station_key, observed_at)` collision with disagreeing values is flagged (`FLAG_CONFLICTING_DUPLICATE`), both rows are preserved in staging/raw, and all colliding rows are excluded from `is_analysis_ready` and ML targets until resolved.
- **`G1` with `G5` / `G6` (`TN_SWGW_MANUAL`):** Where `G5` or `G6` shares exact 4-decimal coordinates with `G1` (SRS Section 13.4: 30 shared stations in `G5`, 118 in `G6`), keep `G1` as primary and suppress the overlapping `G5`/`G6` station-months in merged views. Remaining non-exact `G5`/`G6` stations will be tested by parameterized distance match (default `100 m`) plus name similarity in Phase C, with every match decision logged (no automatic silent merges).
- **`G3` with `G4` (`CGWB`):** Concatenate `G3` (1996–2020) and `G4` (2021–2025) as one continuous `CGWB` series after station identity verification.
- **`G1` with `G2` (`TN_SWGW_TELEMETRY`) and `G1` with `G3`/`G4` (`CGWB`):** **Never merge** across distinct monitoring networks (`CGWB` vs `TN_SWGW_MANUAL` vs `TN_SWGW_TELEMETRY`); keep as separate `network` series for comparison.

## Open Items for Supervisor (`PENDING VERIFICATION` — SRS Appendix C)

1. **Multi-year rainfall data gap for the four study districts (`RO-2`, `RO-6` blocked):**
   - `R1` (`1961–1990`) covers only `Madurai` (`15` stations, `0` rows in the four study districts).
   - `R2` (`1991–2020`) covers only 9 southern districts (`Dindigul`, `Kanyakumari`, `Madurai`, `Ramanathapuram`, `Sivaganga`, `Theni`, `Tirunelveli`, `Tuticorin`, `Virudhunagar`; `66` stations, `0` rows in the four study districts).
   - `R3` covers only `19 Aug – 1 Dec 2026` (`104` days per district, `416` target rows) and lists `TIRUPATI` and `TIRUPATTUR` (excluded from `Tiruppur`).
   - **Decision needed:** Confirm acquisition of IMD 0.25° daily gridded rainfall (1901–2024) and/or NASA POWER `PRECTOTCORR`, and designate the primary rainfall source per district.
2. **Unverified measurement units (`FR-08`):**
   - `G1` (`Ground Water Level`) and `G2` (`Ground Water Level`) declare no unit in CSV headers (`ASSUMED` metres below ground level, larger = deeper).
   - `R3` (`Daily Actual`) declares no unit in CSV headers (`ASSUMED` mm).
   - **Decision needed:** Confirm unit and datum from original NWIC/IMD portal metadata before modelling (`FR-27`).
3. **Well-depth and negative-depth anomalies:**
   - `6,485` rows in `G1` and `23` in `G2` have groundwater depth > recorded `Well Depth` (`PENDING VERIFICATION` — well depth may use another unit or datum).
   - Negative depths (`127` in `G1`, `8` in `G2`, `14` in `G3`, `27` in `G6`) are excluded from `depth_bgl_m` / `is_analysis_ready` in staging pending hydrogeological review.
4. **FR-04 provenance metadata:**
   - `official_source_url`, `download_url`, `download_date`, and `licence` in `data/dataset_registry.csv` (and `R3` `publisher`) remain `PENDING VERIFICATION`.
5. **SRS Section 13.3 `#REF!` station-name gap (`VERIFIED` discrepancy to report to supervisor):**
   - `docs/SRS.md` Section 13.3 notes `#REF!` only for `G5`'s `19,729` Erode rows. Chunked inspection of the four study districts (`data/staging/groundwater_4districts.csv`) verifies **`66,244` `#REF!` rows in `G6`** (`8,359` Coimbatore, `47,001` Erode, `2,355` Nilgiris, `8,529` Tiruppur) plus `19,861` in `G5` (`19,729` Erode, `132` Nilgiris), totalling **`86,105` `#REF!` rows**. Per research-integrity rules, SRS Section 13 is not modified to fit; this gap must be reported to the supervisor.
6. **Staging count status (`407,288`) & Build Guide (`380,426`) reconciliation (`VERIFIED` on `data/staging/groundwater_4districts.csv`):**
   - `407,288` is **`analysis-ready before cross-file overlap handling`** (never final) out of `417,053` staged four-district rows.
   - The `26,862` difference vs. Build Guide reference `380,426` reconciles as: **`9,919`** non-overlapping union of review flags within `is_analysis_ready` (`is_depth_gt_well_depth` `6,508`, `is_zero_depth` `1,677`, `is_above_100m` `413`, `is_missing_coords` `1,386` [`1,447` across all staged rows], minus `65` pairwise overlaps: `8` `depth_gt_well_depth & above_100m` and `57` `zero_depth & missing_coords`) + **`13,781`** cross-file `G1`–`G5`/`G1`–`G6` overlapping station-months from SRS Section 13.4 (`3,226` + `10,555`) = **`23,700`** accounted rows (leaving `383,588`). The remaining **`3,162`** rows are **`unexplained (earlier audit script not in workspace)`** (see `docs/dataset_audit.md` Section 3).

## User & Supervisor Pre-Phase D Checklist (`PENDING VERIFICATION`)

Manual actions required from the user and supervisor before starting Phase D (geospatial integration and cross-file station reconciliation):

1. **Custom `.env` password & DB reload:** Replace `change_me_local_only` placeholders in local `.env` (`POSTGRES_PASSWORD`, `DATABASE_URL`, `AQUATRACE_API_TOKEN_SECRET` per `.env.example`) with a custom local password and run a clean reload of `aquatrace-db`.
2. **FR-04 URLs & licences:** Fill the `PENDING VERIFICATION` provenance fields (`official_source_url`, `download_url`, `download_date`, `licence`, and `R3` `publisher`) in `data/dataset_registry.csv` and the `datasets` table from the actual portal pages used for download (SRS Sections 13.8, 31.2).
3. **Unit confirmation (`G1`, `G2`, `R3`) & supervisor open-item sign-off:** Confirm measurement units/datum from portal metadata for `G1` (`ASSUMED` m bgl), `G2` (`ASSUMED` m bgl), and `R3` (`ASSUMED` mm) per `FR-08`/`FR-27`; record supervisor decisions on the `G6` `66,244` (`86,105` total) `#REF!` SRS 13.3 gap, `depth > Well Depth` (`6,508` rows), negative depths (`176` rows), cross-file `G1`/`G5`/`G6` overlap handling, and multi-year rainfall source acquisition (`RO-2`, `RO-6`).
4. **Official post-2009 district boundaries in `docs/boundaries/`:** Download an official post-2009 Tamil Nadu district boundary dataset into `docs/boundaries/` (keeping **Tiruppur** separate from **Tirupathur**/Tirupattur), verify district LGD codes (`Coimbatore: 569`, `Erode: 573`, `Nilgiris: 587`, `Tiruppur: 634`; SRS Section 32, Appendix A), and record the boundary source URL, CRS (for `EPSG:4326` loading), and licence (`PENDING VERIFICATION`).
5. **Git commit:** Commit verified Phase A–C code, SQL schema, tests, and documentation (confirming `.env`, `raw/`, and `data/` remain ignored by `.gitignore`).
