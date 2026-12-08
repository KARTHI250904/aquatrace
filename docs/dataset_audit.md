# AquaTrace — Dataset Audit (Derived From Phase B Validation & SRS Section 13)

All counts below are `VERIFIED` from chunked read-only scans of `raw/*.csv` (`data/validation/`, `docs/dataset_inventory.md`, and `data/staging/groundwater_staging_summary.json`). Groundwater depths are measured in metres below ground level (**larger = deeper**). Files in `raw/` were never modified.

---

## 1. Archive & Provenance Summary (`VERIFIED` counts; portal fields `PENDING VERIFICATION`)

| ID | Filename | Category | Total Rows | 4-District Rows | Declared Unit | Unit Status |
| --- | --- | --- | ---: | ---: | --- | --- |
| `G1` | `ground_water_level_man_tamilnadu_sf_1970_2026.csv` | Groundwater, manual | 1,303,242 | 206,883 | Undeclared in header (`ASSUMED` m bgl) | `PENDING VERIFICATION` |
| `G2` | `ground_water_level_tel_tamilnadu_sf_1992_2026.csv` | Groundwater, telemetry | 310,254 | 25,749 | Undeclared in header (`ASSUMED` m bgl) | `PENDING VERIFICATION` |
| `G3` | `gwl_manual_quarterly_cgwb_tn_1991_2020.csv` | Groundwater, manual | 64,744 | 10,144 | `metre (header)` | `VERIFIED` |
| `G4` | `gwl_manual_quarterly_cgwb_tn_2021_2025.csv` | Groundwater, manual | 12,379 | 2,216 | `metre (header)` | `VERIFIED` |
| `G5` | `gwl_manual_quarterly_tamil-nadu-sw-gw_tn_1950_1990.csv` | Groundwater, manual | 175,788 | 32,426 | `metre (header)` | `VERIFIED` |
| `G6` | `gwl_manual_quarterly_tamil-nadu-sw-gw_tn_1991_2020.csv` | Groundwater, manual | 917,463 | 139,635 | `metre (header)` | `VERIFIED` |
| `R1` | `rainfall_manual_daily_tamil-nadu-sw-gw_tn_1961_1990.csv` | Rainfall, station daily | 10,547 | 0 | `mm (header)` | `VERIFIED` |
| `R2` | `rainfall_manual_daily_tamil-nadu-sw-gw_tn_1991_2020.csv` | Rainfall, station daily | 24,306 | 0 | `mm (header)` | `VERIFIED` |
| `R3` | `rainfall_districtwise_daily_imd.csv` | Rainfall, district daily | 75,655 | 416 | Undeclared in header (`ASSUMED` mm) | `PENDING VERIFICATION` |

- Portal `official_source_url`, `download_url`, `download_date`, and `licence` remain `PENDING VERIFICATION` in `data/dataset_registry.csv` (FR-04).

---

## 2. Rainfall Audit (`R1`, `R2`, `R3` — `VERIFIED`)

Direct inspection of `State`, `District`, `District LGD Code`, and `Station` columns confirms that `0` target-district rows in `R1` and `R2` is real and not a naming or column bug:

- **`R1` (`10,547` rows, `1976-01-31` to `1990-12-30`):** Contains only `Madurai` (`District LGD Code = 578`, `10,547` rows, `15` stations). Zero rows in Coimbatore (`569`), Erode (`573`), Nilgiris (`587`), or Tiruppur (`634`).
- **`R2` (`24,306` rows, `1991-01-03` to `2019-09-30`):** Contains `66` stations across 9 southern districts only: `Dindigul (572): 2`, `Kanyakumari (575): 24`, `Madurai (578): 24,221`, `Ramanathapuram (583): 4`, `Sivaganga (585): 2`, `Theni (588): 26`, `Tirunelveli (592): 11`, `Tuticorin (594): 7`, `Virudhunagar (597): 9`. Zero rows in the four study districts.
- **`R3` (`75,655` India-wide rows; `3,791` Tamil Nadu rows; `416` target-district rows, `2026-08-19` to `2026-12-01`):** Covers only `104` days per study district (`Coimbatore`, `Erode`, `NILGIRI`, `Tiruppur`) and has no station coordinates. `TIRUPATI` (`104` rows) and `TIRUPATTUR` (`104` rows) are present and strictly excluded from `Tiruppur`.

**Audit finding:** None of `R1`, `R2`, or `R3` provides multi-year historical rainfall for Coimbatore, Tiruppur, Erode, or The Nilgiris (`RO-2`, `RO-6` remain blocked per SRS Section 13.6).

---

## 3. Groundwater Staging & Cleaning Audit (`G1`–`G6`, Four Study Districts — `VERIFIED`)

The staging builder (`src/aquatrace/preprocess/build_gw_table.py`) scans `2,783,870` Tamil Nadu rows in chunks and extracts all **`417,053`** four-district rows into `data/staging/groundwater_4districts.csv` without deleting any four-district row or modifying `raw/`.

### Cleaning & Flagging Rules Applied in Staging (`PROPOSED` pipeline; `VERIFIED` counts)
- **Invalidated in `depth_bgl_m` (set to `NaN`, `raw_value_m` preserved):** sentinel `999` (`8,098` rows: `49` in `G5`, `8,049` in `G6`), negative depths (`176` rows: `127` in `G1`, `8` in `G2`, `14` in `G3`, `27` in `G6`), and missing depths (`2` rows in `G4`).
- **Corrupt station labels (`is_corrupt_station`):** **`86,105`** `#REF!` four-district rows total across `G5` (`19,861`: `19,729` in Erode, `132` in Nilgiris) and `G6` (`66,244`: `8,359` in Coimbatore, `47,001` in Erode, `2,355` in Nilgiris, `8,529` in Tiruppur) are cleaned to `None` in `station_name_clean` and mapped to `CORRUPT_NAME|<lat_4dp>|<lon_4dp>` in `station_key`.
  - **SRS Section 13.3 gap (`VERIFIED` difference to report to supervisor):** SRS Section 13.3 documents `#REF!` only in `G5` (`19,729` Erode rows) and omits `G5`'s `132` Nilgiris `#REF!` rows as well as all **`66,244` `#REF!` rows in `G6`** (`86,105` total with `G5`).
- **Retained with review flags (NOT deleted or nullified):** zero depth (`1,677` rows), `>50 m` (`2,973` rows), `>100 m` (`413` rows), and `depth > Well Depth` (`6,508` rows: `6,485` in `G1`, `23` in `G2`).
- **Duplicates:** `503` extra exact-duplicate rows (`97` in `G1`, `3` in `G2`, `403` in `G6`) and `1,136` rows involved in conflicting `(dataset_code, station_key, observed_at)` pairs (`8` in `G1`, `6` in `G3`, `2` in `G4`, `222` in `G5`, `898` in `G6`) are flagged and excluded from `is_analysis_ready` (analysis-ready before cross-file overlap handling).

| Dataset | Staged Rows | Analysis-Ready (Before Cross-File Overlap Handling) | `999` | Negative | Missing Depth | `#REF!` Station | Zero | `>50 m` | `>100 m` | Depth > Well | Exact Dup (extra) | Conflicting Dup (rows) | Missing Coords |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `G1` | 206,883 | 206,651 | 0 | 127 | 0 | 0 | 815 | 366 | 36 | 6,485 | 97 | 8 | 0 |
| `G2` | 25,749 | 25,738 | 0 | 8 | 0 | 0 | 18 | 1,214 | 168 | 23 | 3 | 0 | 0 |
| `G3` | 10,144 | 10,124 | 0 | 14 | 0 | 0 | 2 | 86 | 0 | 0 | 0 | 6 | 0 |
| `G4` | 2,216 | 2,212 | 0 | 0 | 2 | 0 | 1 | 9 | 1 | 0 | 0 | 2 | 0 |
| `G5` | 32,426 | 32,155 | 49 | 0 | 0 | 19,861 | 0 | 1 | 0 | 0 | 0 | 222 | 264 |
| `G6` | 139,635 | 130,408 | 8,049 | 27 | 0 | 66,244 | 841 | 1,297 | 208 | 0 | 403 | 898 | 1,183 |
| **Total** | **417,053** | **407,288** | **8,098** | **176** | **2** | **86,105** | **1,677** | **2,973** | **413** | **6,508** | **503** | **1,136** | **1,447** |

### Reconciliation of `407,288` (Analysis-Ready Before Cross-File Overlap Handling) vs. Build Guide `380,426` (`VERIFIED`)

The staged total (`417,053`) matches across all checks; removing the `9,765` invalid/duplicate rows yields **`407,288` analysis-ready before cross-file overlap handling** (never final). Compared with the Build Guide reference count of `380,426`, the difference is **`26,862`** rows (`407,288 - 380,426`), reconciled from `data/staging/groundwater_4districts.csv` and SRS Section 13.4 as follows:

| Reconciliation Step / Component | Rows | Remaining Count / Gap | Notes (`VERIFIED` on `data/staging/groundwater_4districts.csv`) |
| --- | ---: | ---: | --- |
| Analysis-ready before cross-file overlap handling (`is_analysis_ready`) | — | **407,288** | `417,053` staged minus `9,765` sentinel/negative/missing/duplicate exclusions; not final |
| Review flag: `is_depth_gt_well_depth` (within `is_analysis_ready`) | 6,508 | — | `6,508` in all staged rows |
| Review flag: `is_zero_depth` (within `is_analysis_ready`) | 1,677 | — | `1,677` in all staged rows |
| Review flag: `is_above_100m` (within `is_analysis_ready`) | 413 | — | `413` in all staged rows |
| Review flag: `is_missing_coords` (within `is_analysis_ready`) | 1,386 | — | `1,447` in all staged rows (`61` already excluded by sentinel/negative/duplicate flags) |
| Pairwise overlaps among the 4 review flags (within `is_analysis_ready`) | -65 | — | `8` (`depth_gt_well_depth` & `above_100m`) + `57` (`zero_depth` & `missing_coords`); zero 3/4-way overlaps |
| **Non-overlapping union of the 4 review flags** | **9,919** | 397,369 | `6,508 + 1,677 + 413 + 1,386 - 65 = 9,919` (`9,980` across all `417,053` staged rows) |
| Cross-file `G1`–`G5` / `G1`–`G6` overlapping station-months (SRS Section 13.4) | **13,781** | — | `3,226` (`G1`–`G5`) + `10,555` (`G1`–`G6`); overlap with the `9,919` review-flag union is not separately subtracted |
| **Combined accounted reduction (`9,919 + 13,781`)** | **23,700** | 383,588 | Accounts for `23,700` of the `26,862` difference |
| **Remaining difference vs. Build Guide `380,426`** | **3,162** | **380,426** | **Unexplained (earlier audit script not in workspace)** |

---

## 4. Well-Type Separation & District Coverage (`VERIFIED`)

In `G1` and `G2`, `Well Type` separates dug wells and bore wells; `G3`–`G6` do not include a `Well Type` column and must not be pooled blindly with typed wells in Phase E.

| Well Type | Staged Rows | Analysis-Ready (Before Cross-File Overlap Handling) | Distinct `station_key` |
| --- | ---: | ---: | ---: |
| `Dug Well` (`G1`, `G2`) | 197,667 | 197,509 | 584 |
| `Bore Well` (`G1`, `G2`) | 34,965 | 34,880 | 179 |
| `UNSPECIFIED (G3-G6)` | 184,421 | 174,899 | 1,171 |

| District | Staged Rows | Analysis-Ready (Before Cross-File Overlap Handling) | Distinct `station_key` | Distinct `coord_key_4dp` |
| --- | ---: | ---: | ---: | ---: |
| `Coimbatore` | 90,468 | 89,756 | 561 | 497 |
| `Erode` | 169,840 | 164,470 | 656 | 586 |
| `Nilgiris` | 25,192 | 25,146 | 121 | 102 |
| `Tiruppur` | 131,553 | 127,916 | 596 | 554 |

---

## 5. Open Gaps & Proposed Reconciliation Rules (`PENDING VERIFICATION` / `PROPOSED`)

- **Open supervisor items** (logged in `docs/decisions.md`): `G6` `66,244` `#REF!` rows (`86,105` total with `G5`) as an SRS Section 13.3 gap; multi-year rainfall acquisition for the four study districts (`RO-2`, `RO-6`); unit/datum confirmation for `G1`, `G2`, and `R3`; hydrogeological review of `depth > Well Depth` (`6,508` rows) and negative depths (`176` rows); FR-04 portal provenance fields.
- **Proposed cross-file station key and overlap/duplicate rules** (logged as `PROPOSED` in `docs/decisions.md`; not applied in staging until approved for Phase C).
