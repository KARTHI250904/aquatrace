# AquaTrace — Dataset Inventory (Phase B Validation)

Generated from chunked read-only scans of `raw/*.csv` (`VERIFIED` counts from raw files; undeclared units and missing portal provenance remain `PENDING VERIFICATION`). Groundwater depths are in metres below ground level (**larger = deeper**). Non-target districts are reported for completeness and never deleted.

## 1. File-Level Summary & Registry Reconciliation

| ID | Filename | Rows (All) | Registry Rows | SHA-256 Match | 4-District Rows | Unit | Unit Status |
| --- | --- | ---: | ---: | --- | ---: | --- | --- |
| G1 | `ground_water_level_man_tamilnadu_sf_1970_2026.csv` | 1,303,242 | 1303242 | True | 206,883 | `PENDING VERIFICATION` | `PENDING VERIFICATION` |
| G2 | `ground_water_level_tel_tamilnadu_sf_1992_2026.csv` | 310,254 | 310254 | True | 25,749 | `PENDING VERIFICATION` | `PENDING VERIFICATION` |
| G3 | `gwl_manual_quarterly_cgwb_tn_1991_2020.csv` | 64,744 | 64744 | True | 10,144 | `metre (header)` | `VERIFIED` |
| G4 | `gwl_manual_quarterly_cgwb_tn_2021_2025.csv` | 12,379 | 12379 | True | 2,216 | `metre (header)` | `VERIFIED` |
| G5 | `gwl_manual_quarterly_tamil-nadu-sw-gw_tn_1950_1990.csv` | 175,788 | 175788 | True | 32,426 | `metre (header)` | `VERIFIED` |
| G6 | `gwl_manual_quarterly_tamil-nadu-sw-gw_tn_1991_2020.csv` | 917,463 | 917463 | True | 139,635 | `metre (header)` | `VERIFIED` |
| R1 | `rainfall_manual_daily_tamil-nadu-sw-gw_tn_1961_1990.csv` | 10,547 | 10547 | True | 0 | `mm (header)` | `VERIFIED` |
| R2 | `rainfall_manual_daily_tamil-nadu-sw-gw_tn_1991_2020.csv` | 24,306 | 24306 | True | 0 | `mm (header)` | `VERIFIED` |
| R3 | `rainfall_districtwise_daily_imd.csv` | 75,655 | 75655 | True | 416 | `PENDING VERIFICATION` | `PENDING VERIFICATION` |

## 2. Temporal, Geographic & Station Coverage (4 Study Districts)

| ID | Observed Date Range (4 Districts) | Bad Dates (All) | States | District Breakdown (Coimbatore / Erode / Nilgiris / Tiruppur) | Stations (Composite / Coord / Name) |
| --- | --- | ---: | ---: | --- | --- |
| G1 | 1970-12-01 to 2026-06-09 | 0 | 1 | 42489 / 78333 / 13501 / 72560 | 648 / 645 / 588 |
| G2 | 1997-07-08 to 2026-06-10 | 0 | 1 | 6468 / 10737 / 1010 / 7534 | 115 / 115 / 114 |
| G3 | 1996-01-05 to 2020-11-30 | 0 | 1 | 2892 / 4359 / 823 / 2070 | 206 / 202 / 206 |
| G4 | 2021-01-10 to 2025-01-30 | 0 | 1 | 702 / 1129 / 137 / 248 | 335 / 267 / 335 |
| G5 | 1980-01-01 to 1990-12-11 | 0 | 1 | 5345 / 19729 / 1837 / 5515 | 217 / 197 / 59 |
| G6 | 1991-01-01 to 2019-10-11 | 0 | 1 | 32572 / 55553 / 7884 / 43626 | 795 / 721 / 200 |
| R1 | None (0 target rows) | 0 | 1 | 0 / 0 / 0 / 0 | 0 / 0 / 0 |
| R2 | None (0 target rows) | 0 | 1 | 0 / 0 / 0 / 0 | 0 / 0 / 0 |
| R3 | 2026-08-19 to 2026-12-01 | 0 | 39 | 104 / 104 / 104 / 104 | 4 / 0 / 0 |

## 3. Quality Flags Summary (4 Study Districts)

| ID | Missing Target | Exact Dups | Conflicting Key Dups | Sentinel 999 | Negative | Zero | >50 m | >100 m | Depth > Well | Missing Coords | Out of TN Bounds | `#REF!` Station |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| G1 | 0 | 6 | 4 | 0 | 127 | 815 | 366 | 36 | 6,485 | 0 | 0 | 0 |
| G2 | 0 | 3 | 0 | 0 | 8 | 18 | 1,214 | 168 | 23 | 0 | 0 | 0 |
| G3 | 0 | 0 | 3 | 0 | 14 | 2 | 86 | 0 | 0 | 0 | 0 | 0 |
| G4 | 2 | 0 | 1 | 0 | 0 | 1 | 9 | 1 | 0 | 0 | 0 | 0 |
| G5 | 0 | 0 | 111 | 49 | 0 | 0 | 1 | 0 | 0 | 264 | 0 | 19,861 |
| G6 | 0 | 0 | 449 | 8,049 | 27 | 841 | 1,297 | 208 | 0 | 1,183 | 0 | 66,244 |
| R1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| R2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| R3 | 0 | 0 | 0 | 0 | 0 | 169 | 0 | 0 | 0 | 416 | 0 | 0 |

## 4. Comparison Against `docs/SRS.md` Section 13

| ID | Metric | SRS Section 13 | Observed | Delta | Status |
| --- | --- | ---: | ---: | ---: | --- |
| G1 | `total_rows` | 1,303,242 | 1,303,242 | +0 | `MATCH` |
| G1 | `target_rows` | 206,883 | 206,883 | +0 | `MATCH` |
| G1 | `target_stations` | 653 | 648 | -5 | `MISMATCH` |
| G1 | `missing_depth` | 0 | 0 | +0 | `MATCH` |
| G1 | `negative` | 127 | 127 | +0 | `MATCH` |
| G1 | `zero` | 815 | 815 | +0 | `MATCH` |
| G1 | `above_50m` | 366 | 366 | +0 | `MATCH` |
| G1 | `above_100m` | 36 | 36 | +0 | `MATCH` |
| G1 | `depth_gt_well_depth` | 6,485 | 6,485 | +0 | `MATCH` |
| G1 | `missing_well_depth` | 613 | 613 | +0 | `MATCH` |
| G2 | `total_rows` | 310,254 | 310,254 | +0 | `MATCH` |
| G2 | `target_rows` | 25,749 | 25,749 | +0 | `MATCH` |
| G2 | `target_stations` | 115 | 115 | +0 | `MATCH` |
| G2 | `missing_depth` | 0 | 0 | +0 | `MATCH` |
| G2 | `negative` | 8 | 8 | +0 | `MATCH` |
| G2 | `zero` | 18 | 18 | +0 | `MATCH` |
| G2 | `above_50m` | 1,214 | 1,214 | +0 | `MATCH` |
| G2 | `above_100m` | 168 | 168 | +0 | `MATCH` |
| G3 | `total_rows` | 64,744 | 64,744 | +0 | `MATCH` |
| G3 | `target_rows` | 10,144 | 10,144 | +0 | `MATCH` |
| G3 | `target_stations` | 206 | 206 | +0 | `MATCH` |
| G3 | `missing_depth` | 0 | 0 | +0 | `MATCH` |
| G3 | `negative` | 14 | 14 | +0 | `MATCH` |
| G3 | `zero` | 2 | 2 | +0 | `MATCH` |
| G3 | `above_50m` | 86 | 86 | +0 | `MATCH` |
| G4 | `total_rows` | 12,379 | 12,379 | +0 | `MATCH` |
| G4 | `target_rows` | 2,216 | 2,216 | +0 | `MATCH` |
| G4 | `target_stations` | 335 | 335 | +0 | `MATCH` |
| G4 | `missing_depth` | 2 | 2 | +0 | `MATCH` |
| G4 | `above_100m` | 1 | 1 | +0 | `MATCH` |
| G5 | `total_rows` | 175,788 | 175,788 | +0 | `MATCH` |
| G5 | `target_rows` | 32,426 | 32,426 | +0 | `MATCH` |
| G5 | `target_stations_composite` | 215 | 217 | +2 | `MISMATCH` |
| G5 | `target_stations_name` | 59 | 59 | +0 | `MATCH` |
| G5 | `missing_depth` | 0 | 0 | +0 | `MATCH` |
| G5 | `sentinel_999` | 49 | 49 | +0 | `MATCH` |
| G5 | `ref_error_erode` | 19,729 | 19,729 | +0 | `MATCH` |
| G5 | `missing_coords` | 264 | 264 | +0 | `MATCH` |
| G6 | `total_rows` | 917,463 | 917,463 | +0 | `MATCH` |
| G6 | `target_rows` | 139,635 | 139,635 | +0 | `MATCH` |
| G6 | `target_stations_composite` | 789 | 795 | +6 | `MISMATCH` |
| G6 | `target_stations_name` | 200 | 200 | +0 | `MATCH` |
| G6 | `missing_depth` | 0 | 0 | +0 | `MATCH` |
| G6 | `sentinel_999` | 8,049 | 8,049 | +0 | `MATCH` |
| G6 | `above_100m` | 208 | 208 | +0 | `MATCH` |
| G6 | `negative` | 27 | 27 | +0 | `MATCH` |
| G6 | `zero` | 841 | 841 | +0 | `MATCH` |
| G6 | `missing_coords` | 1,183 | 1,183 | +0 | `MATCH` |
| R1 | `total_rows` | 10,547 | 10,547 | +0 | `MATCH` |
| R1 | `target_rows` | 0 | 0 | +0 | `MATCH` |
| R1 | `missing_value` | 0 | 0 | +0 | `MATCH` |
| R2 | `total_rows` | 24,306 | 24,306 | +0 | `MATCH` |
| R2 | `target_rows` | 0 | 0 | +0 | `MATCH` |
| R2 | `missing_value` | 0 | 0 | +0 | `MATCH` |
| R3 | `total_rows` | 75,655 | 75,655 | +0 | `MATCH` |
| R3 | `tamil_nadu_rows` | 3,791 | 3,791 | +0 | `MATCH` |
| R3 | `target_rows` | 416 | 416 | +0 | `MATCH` |
| R3 | `missing_value` | 0 | 0 | +0 | `MATCH` |

## 5. Observed Differences vs. `docs/SRS.md` Section 13 & Appendix A

1. **G1 `target_stations` (`648` composite vs. `653` SRS, delta `-5`):** In `G1`, `Station Code` `nunique` is `653` (`Coimbatore: 178`, `Erode: 176`, `Nilgiris: 51`, `Tiruppur: 248`), matching SRS Section 13.2 exactly; `(Station Name | lat_4dp | lon_4dp)` yields `648` because 5 pairs of `Station Code`s share the same name and 4-decimal coordinates.
2. **G5 `target_stations_composite` (`217` observed vs. `215` SRS, delta `+2`):** Geocoded rows (`32,162`) yield `215` composite keys; the `264` rows with missing coordinates introduce `2` distinct station names (`215 + 2 = 217`).
3. **G6 `target_stations_composite` (`795` observed vs. `789` SRS, delta `+6`):** Geocoded rows (`138,452`) yield `789` composite keys; the `1,183` rows with missing coordinates introduce `6` distinct station names (`789 + 6 = 795`).
4. **G1 duplicate keys (`4` conflicting across `4` keys under composite key vs. `8` duplicate keys / `2` conflicting in SRS 13.3):** Caused by grouping on `(Station Name | lat_4dp | lon_4dp, timestamp)` rather than `Station Code` + `timestamp`.
5. **G1/G2 header spacing:** Actual CSV header is `Major Aquifer` (with space), whereas SRS Appendix A lists `MajorAquifer`.

## 6. Per-File Detailed Reports

Detailed schema dtypes, column-level missing counts, and `data_quality_reports` rows are stored in `data/validation/` (`data_quality_reports.csv` and `<ID>_quality.csv` / `<ID>_quality.md`).
