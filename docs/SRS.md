# AquaTrace — Software Requirements Specification

**An Integrated Big Data and Explainable Machine Learning Framework for Groundwater Depletion Analysis and Regional Water Stress Prediction**

Master of Computer Applications (MCA) — Major Project

| Field | Value |
| --- | --- |
| Project name | AquaTrace |
| Student | Karthi |
| Institution | KIT – Kalaignarkarunanidhi Institute of Technology, Coimbatore |
| Study region | Coimbatore, Tiruppur, Erode and The Nilgiris districts, Tamil Nadu |
| Document | Software Requirements Specification (IEEE 830 / ISO/IEC/IEEE 29148 style) |
| Version / status | 0.1 — Draft for supervisor review |
| Date | 01 December 2026 |
| Project guide | [to be entered] |
| Register number | [to be entered] |

## Document Control and Revision History

| Version | Date | Author | Description |
| --- | --- | --- | --- |
| 0.1 | 01-12-2026 | Karthi | First complete draft. All nine downloaded CSV files were profiled; findings are recorded in Section 13. |

### Status labels used throughout this document

| Label | Meaning |
| --- | --- |
| VERIFIED | Supported by inspection of the original uploaded files or by authoritative documentation. |
| PROPOSED | Intended AquaTrace functionality; not implemented. |
| ASSUMED | Design assumption that still requires validation. |
| PENDING VERIFICATION | Not yet confirmed. |
| NOT AVAILABLE | No suitable source has been established. |

### Project progress, as of this draft

| Category | Items |
| --- | --- |
| A. Completed | Project title finalised; four study districts selected; research objective and scope defined; official data sources identified; technology stack selected; initial architecture direction set; nine original CSV files downloaded; file-level profiling of all nine files (Section 13, VERIFIED). |
| B. In progress | Dataset acquisition (a rainfall source covering the four districts is still missing); provenance documentation; data-quality assessment. |
| C. Proposed | Database, ETL, analytics, machine learning, SHAP explainability, API, dashboard, reporting and testing (all PROPOSED; none implemented). |
| D. Requires additional research | Rainfall source for the four districts; station-identity reconciliation across networks; district-boundary history; unit confirmation of groundwater columns; implausible well-depth relationships. |

## Abstract

AquaTrace is a proposed analytical framework for studying groundwater-level behaviour in four districts of western Tamil Nadu (Coimbatore, Tiruppur, Erode and The Nilgiris). It integrates historical groundwater-level observations, rainfall records and geospatial attributes in a PostgreSQL/PostGIS database; performs seasonal, trend and station-level analysis; trains chronologically validated Random Forest and XGBoost regressors for groundwater depth below ground level where the data supports it; explains predictions with SHAP; and presents results through a Streamlit dashboard backed by a FastAPI service. This SRS records the requirements of the system and, importantly, the results of inspecting the nine CSV files downloaded so far. Those files contain about 2.78 million Tamil Nadu groundwater records, of which 417,053 fall in the four study districts, so the groundwater side of the project is well supported. The three rainfall files, however, contain no station records for any of the four districts, and the IMD district-wise file covers only 104 days (19 Aug – 1 Dec 2026). Rainfall–groundwater modelling therefore cannot yet be supported and a rainfall acquisition plan is specified. No model performance, prediction or trend result is claimed in this document.

## 1. Introduction

Groundwater is the dominant dry-season water source for agriculture, industry and households across much of Tamil Nadu. The western districts studied here differ sharply in terrain, rainfall regime and aquifer type: The Nilgiris is a high-rainfall hill district, while Coimbatore, Tiruppur and Erode lie largely in the rain-shadow of the Western Ghats on hard-rock (gneissic/charnockitic) aquifers. Historical groundwater-level records exist for hundreds of observation wells, but they are published as large, heterogeneous CSV exports that are hard to compare, quality-control and relate to rainfall without dedicated tooling.

AquaTrace is intended to close that gap as an MCA major project: a reproducible, provenance-aware analytics pipeline rather than a monitoring or policy system.

## 2. Purpose

This document specifies the functional, non-functional, data, architectural and testing requirements of AquaTrace, and records the verified state of the project's datasets so that implementation decisions rest on inspected data. It is intended for the project guide and evaluation committee, the developer, and future readers of any research paper derived from the project.

## 3. Scope

### 3.1 In scope (all PROPOSED unless stated)

Historical groundwater-level and rainfall analysis; district-wise and station-wise comparison; data cleaning, missing-data assessment and preprocessing; seasonal and trend analysis; geospatial visualisation; groundwater-depth prediction subject to data suitability; SHAP explainability; project-defined regional water-stress indicators; interactive dashboards; downloadable analytical reports; dataset provenance and metadata management.

### 3.2 Out of scope

| Excluded item | Reason |
| --- | --- |
| Real-time groundwater monitoring | No live data feed is available; the files are historical exports. |
| Sensor installation | Hardware deployment is outside an analytics project. |
| Control of groundwater extraction | AquaTrace is analytical, with no authority or actuator. |
| Guaranteed future availability predictions | Statistical models carry uncertainty and cannot guarantee outcomes. |
| Automatic policy decisions | Policy requires governance, legal and social context. |
| Individual agricultural water-use monitoring | No consumption data exists in the datasets. |
| Identifying illegal borewells | Would require verified field evidence. |
| Water-quality certification | No quality parameters are in the datasets. |

## 4. Definitions, Acronyms and Abbreviations

| Term | Definition |
| --- | --- |
| bgl | Below ground level. Groundwater depth is measured downward from the surface; a larger value means a deeper water table. |
| CGWB | Central Ground Water Board. |
| NWIC / NWDP | National Water Informatics Centre / National Water Data Portal. |
| India-WRIS | India Water Resources Information System. |
| IMD | India Meteorological Department. |
| SW&GW | Tamil Nadu Surface Water and Ground Water Department (as labelled in the files). |
| SHAP | SHapley Additive exPlanations. |
| MAE / RMSE / R² | Mean absolute error / root mean square error / coefficient of determination. |
| PRECTOTCORR | NASA POWER bias-corrected daily precipitation parameter. |
| Composite station key | Station name plus rounded latitude and longitude, required where a station-name column is not unique (Section 13). |
| Sentinel value | A placeholder such as 999 used instead of a measurement; it is not a real depth. |

## 5. Project Overview

AquaTrace covers acquisition, validation, preprocessing, integration, analysis, prediction, explanation, visualisation and reporting for the four districts. The finalised title, study districts and research direction are retained unchanged. Nine original CSV files have been downloaded (six groundwater, three rainfall) and were profiled for this SRS.

Supervisor-style assessment (summary of Section 13):

| Question | Finding |
| --- | --- |
| Do the groundwater files cover all four districts? | Yes. All six files contain records for Coimbatore, Erode, Nilgiris and Tiruppur. |
| Is there enough groundwater history to analyse trends and build models? | Yes for a subset of stations. The 1970–2026 monthly file is the strongest series. Coverage is uneven; the Nilgiris has far fewer stations. |
| Do the rainfall files cover the four districts? | No. The two station-level files contain no record in any of the four districts. The IMD district file covers only 19 Aug – 1 Dec 2026. |
| Can rainfall–groundwater relationships or rainfall-driven prediction be done with the current files? | Not yet. A rainfall source must be added before these objectives can be pursued. |
| Is the Big Data / PySpark component justified by data volume? | Not by current evidence. See Sections 14 and 18. |
| Does the project title or region need to change? | No. The gap is in data acquisition, not in project direction. |

## 6. Background and Problem Statement

**Importance of groundwater.** Groundwater supports irrigated agriculture, textile and industrial clusters (notably Tiruppur and Coimbatore) and rural and urban domestic supply. Dependence is greatest where surface water is limited. Water-table depth varies seasonally with recharge and pumping, and over decades with rainfall variability and abstraction.

**Rainfall variability and recharge.** Recharge responds to rainfall amount, intensity, timing, soil, geology and land use, usually with a lag. The Southwest and Northeast monsoons affect the districts differently, so any analysis must be seasonal and spatially aware.

**Geographical differences.** The Nilgiris is hilly with comparatively shallow water levels in the observed files, while the plains districts show deeper levels. Pooled analysis would hide these differences, so district-level and station-level analysis are both needed.

**Limitations of current practice.** Public portals publish observations, but users must still download separate files per agency, period and variable; reconcile different schemas, station identifiers and frequencies; detect sentinel values and duplicates; and join rainfall and geospatial layers themselves. Our inspection shows concrete examples: a station-name column containing the spreadsheet error value `#REF!` for every Erode record in one file, the value 999 used as a placeholder in more than 8,000 rows, and files whose labels ("quarterly") do not match the actual observation frequency.

**Problem statement.** Descriptive summaries alone cannot reveal how seasonality, rainfall history, location and aquifer settings jointly relate to groundwater depth across hundreds of stations. There is no reproducible, provenance-tracked pipeline that cleans these files, integrates them with rainfall and geospatial data, produces chronologically validated predictions and explains them. AquaTrace proposes to provide one. It does not claim to prevent depletion or to provide guaranteed predictions.

## 7. Objectives

### 7.1 Research objectives

| ID | Objective | Data status after inspection |
| --- | --- | --- |
| RO-1 | Acquire genuine historical groundwater datasets | Met in principle: six files, all four districts (provenance still to be documented). |
| RO-2 | Acquire historical rainfall observations | **Not met** for the four districts; see Section 13.6. |
| RO-3 | Integrate multiple environmental datasets | Groundwater files can be integrated after station reconciliation; rainfall pending. |
| RO-4 | Examine depth variation across the four districts | Supported. |
| RO-5 | Identify seasonal and long-term patterns | Supported for stations with long, fairly complete series. |
| RO-6 | Analyse rainfall–groundwater relationships | Blocked until district-relevant rainfall is acquired. |
| RO-7 | Investigate depletion indicators | Supported by groundwater data; rainfall-adjusted indicators blocked. |
| RO-8 | Develop prediction models where data suffices | Possible only for stations meeting completeness criteria; rainfall features pending. |
| RO-9 | Explain predictions with SHAP | Depends on RO-8. |

### 7.2 Software implementation objectives

| ID | Objective | Traces to |
| --- | --- | --- |
| SO-1 | Build a validated ingestion pipeline preserving original files | RO-1, RO-2 |
| SO-2 | Build a PostgreSQL/PostGIS store with provenance | RO-3 |
| SO-3 | Provide interactive geographic and analytical dashboards | RO-4, RO-5 |
| SO-4 | Generate district-wise analytical reports | RO-4 to RO-7 |
| SO-5 | Maintain source provenance and data-quality documentation | RO-1, RO-2 |
| SO-6 | Expose analysis through a documented API | SO-2, SO-3 |

## 8. Existing Systems

The following descriptions are limited to capabilities the project team can reasonably state; each must be confirmed against the portal's current documentation (PENDING VERIFICATION) before the final submission. The comparison is between documented purposes and AquaTrace's specific needs, not a claim that these systems lack functionality.

| System | Purpose | Relevance to AquaTrace | Limitation for this project | Integration opportunity |
| --- | --- | --- | --- | --- |
| CGWB (`cgwb.gov.in`) | National groundwater monitoring, assessment and publications | Source of the CGWB quarterly files and dynamic resource assessments | Observation files are per period and not pre-integrated with rainfall or models | Use as the official reference for resource assessment categories; do not replicate them |
| NWIC / NWDP | National water data repository and data portal | Probable catalogue source for CSV resources | Data are delivered as separate resources; harmonisation is left to the user | Primary acquisition channel for further rainfall resources |
| India-WRIS | Water-resource information, maps and data | Observation data and thematic layers | General-purpose; no project-specific station reconciliation or explainable prediction | Source of boundaries and thematic layers (PENDING VERIFICATION) |
| IMD | National meteorological services | District-wise rainfall; gridded daily rainfall (0.25°, per Pai et al., 2014) | The downloaded district file is a short rolling snapshot, not a long history | Gridded historical rainfall for station-level features |
| NASA POWER | Global meteorological parameters on a grid | PRECTOTCORR daily precipitation, long record | Modelled/satellite-based, not a rain-gauge measurement | Gap-filling comparison and sensitivity checks, labelled clearly |
| ISRO Bhuvan | Geospatial portal | Land use, terrain, thematic layers | Availability for each layer must be checked | Optional environmental covariates |

AquaTrace's difference is integration, provenance and explanation for four specific districts, not new data collection.

## 9. Proposed System

AquaTrace is a layered pipeline of fourteen PROPOSED modules, none implemented yet. Data flows from archived original files, through validation and preprocessing, into PostgreSQL/PostGIS; analysis, prediction and explanation read from the database and write results back; the API and dashboard expose them; and the report module packages them.

| # | Module | Inputs | Processing | Outputs | Depends on | Failure condition |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Data Acquisition | Portal CSV downloads | Archive originals read-only; compute SHA-256; register source metadata | Raw archive, dataset records | Portal availability | Corrupt or unreadable file; checksum mismatch |
| 2 | Dataset Validation | Raw files | Schema, date, unit, coordinate, sentinel, duplicate and district checks | Data-quality report per file | 1 | Mandatory column missing; unparseable dates |
| 3 | Preprocessing | Validated files | Standardise names, dates, district IDs, composite station keys; flag (never delete) invalid values | Staged clean tables with flags | 2 | Station identity cannot be resolved |
| 4 | Big Data Processing | Large staged tables | Chunked or partitioned processing; PySpark only if justified (Section 14.3) | Aggregated tables | 3 | Memory exhaustion |
| 5 | Geospatial Integration | Station coordinates, district boundaries | Coordinate validation; spatial join to district; nearest-rainfall-source assignment | Station–district and station–rainfall links | 3, boundary layer | Coordinates outside the study area; boundary mismatch |
| 6 | Groundwater Trend Analysis | Monthly station series | Seasonal decomposition; Mann–Kendall and Sen's slope on qualifying stations | Trend table with test statistics | 3, 5 | Insufficient observations |
| 7 | Rainfall Analysis | Rainfall series | Aggregate to monthly/seasonal/cumulative; lag features | Rainfall indicator tables | Rainfall data (pending) | No rainfall source for a district |
| 8 | Depletion Analysis | Trend and level tables | Project-defined indicators (Section 22) | Indicator table | 6, 7 | Missing seasonal pairs |
| 9 | Prediction | Feature table | Baselines, Random Forest, XGBoost; chronological validation | Model metadata, predictions | 3, 5, 7 | Dataset suitability gate not passed |
| 10 | Explainable AI | Trained models | SHAP global and local explanations | Explanation records and plots | 9 | Model unavailable |
| 11 | Water Stress Indicator | Indicators, trends | Documented composite score, if validated | Stress layer | 6–8 | Thresholds unvalidated |
| 12 | Visualisation and Dashboard | Database, API | Interactive charts and maps | Streamlit pages | 14, API | API unreachable |
| 13 | Report Generation | Results | District reports in PDF/CSV | Downloadable reports | 6–11 | Template error |
| 14 | Database Management | All modules | Schema, migrations, backups, indexing | PostgreSQL/PostGIS store | — | Constraint violation; disk full |

## 10. Stakeholder and User Requirements

| Stakeholder | Role | Need |
| --- | --- | --- |
| Researcher (student, guide) | Primary user | Trustworthy, documented analysis; reproducible results |
| Data Analyst | Primary user | Filtered data, comparison charts, exports |
| Administrator | Maintains the system | Controlled data loading, quality reports, user control |
| Evaluators | Review the project | Evidence of traceability from objective to requirement to test |

User-level requirements are:
- **UR-1** data trustworthiness (every figure traceable to a source file)
- **UR-2** district and station comparison
- **UR-3** transparent uncertainty and limitations in every output
- **UR-4** exportable reports
- **UR-5** explanations that do not imply causation.

## 11. Functional Requirements

All requirements are PROPOSED. Priority: H = high, M = medium, L = low. Each acceptance criterion is testable.

### 11.1 Data acquisition

| ID | Description | Pri | Input | Output | Acceptance criterion |
| --- | --- | --- | --- | --- | --- |
| FR-01 | Import groundwater CSV files | H | CSV path | Staged table | Row count in staging equals file row count minus header |
| FR-02 | Import rainfall CSV files | H | CSV path | Staged table | Same row-count check |
| FR-03 | Support files up to at least 300 MB by chunked reading | H | Large CSV | Complete import | The 286 MB monthly file imports without memory error on a 16 GB machine (design target) |
| FR-04 | Record source metadata per dataset | H | Publisher, URL, download date | `datasets` row | No dataset can be loaded without a source record |
| FR-05 | Preserve original files unchanged | H | Original CSV | Read-only archive and SHA-256 | Re-hashing the archive file matches the stored hash |

### 11.2 Data validation

| ID | Description | Pri | Input | Output | Acceptance criterion |
| --- | --- | --- | --- | --- | --- |
| FR-06 | Verify mandatory columns per file schema | H | Staged file | Pass/fail with missing names | A file lacking the depth column is rejected with its name listed |
| FR-07 | Parse dates with an explicit format and report failures | H | Date strings | Parsed timestamps, failure count | Zero silent coercions; failures counted in the report |
| FR-08 | Validate units and record the declared unit | H | Column header | Unit field | Files without a declared unit are marked PENDING VERIFICATION |
| FR-09 | Detect missing values per column and district | H | Staged file | Missingness table | Counts equal an independent recount |
| FR-10 | Detect exact and key duplicates; separate identical from conflicting | H | Staged file | Duplicate report | Conflicting duplicates are listed, not auto-resolved |
| FR-11 | Flag sentinel values (e.g. 999) and negative or implausible depths | H | Depth column | Flag column | All 999 values flagged; originals untouched |
| FR-12 | Validate coordinates against a bounding box and the district polygon | H | Lat/lon | Coordinate flags | Points outside Tamil Nadu bounds are flagged |
| FR-13 | Identify records outside the four districts | M | District names | Filter report | Records of other districts excluded from analysis but retained in raw storage |
| FR-14 | Detect non-unique or corrupt station identifiers (e.g. `#REF!`) | H | Station column | Identifier report | Every row with an error-value name is listed |

### 11.3 Data processing

| ID | Description | Pri | Input | Output | Acceptance criterion |
| --- | --- | --- | --- | --- | --- |
| FR-15 | Standardise timestamps to ISO 8601 | H | Parsed dates | Date column | All dates in a single format |
| FR-16 | Standardise district names and LGD codes | H | District text | District ID | Variants (e.g. Nilgiri/Nilgiris) map to one ID; Tirupattur never maps to Tiruppur |
| FR-17 | Build composite station keys where names are not unique | H | Name, lat, lon | Station ID | One ID per distinct name–coordinate pair |
| FR-18 | Aggregate daily rainfall to monthly, seasonal and cumulative values | H | Daily rainfall | Aggregates | Aggregates match manual calculation on a sample; incomplete months flagged |
| FR-19 | Prepare station-month groundwater series without interpolation | H | Observations | Monthly series with gaps visible | No synthetic values present |
| FR-20 | Preserve source-level traceability for every cleaned row | H | Cleaned rows | Source file and row reference | Any record traceable to its original row |

### 11.4 Groundwater analysis

| ID | Description | Pri | Input | Output | Acceptance criterion |
| --- | --- | --- | --- | --- | --- |
| FR-21 | District-wise comparison of depth statistics | H | Series | Comparison table | Matches independent recomputation |
| FR-22 | Station-wise comparison | H | Series | Station table | Station filter returns only that station |
| FR-23 | Long-term trend with Mann–Kendall and Sen's slope for qualifying stations | M | Series | Slope, p-value | Output equals a reference library on test data |
| FR-24 | Seasonal pattern analysis | H | Series | Monthly climatology | Twelve month values per district where data exists |
| FR-25 | Depth-change calculation with explicit sign convention | H | Two periods | Change in m | Positive change always means deeper water |
| FR-26 | Project-defined depletion indicators | M | Trend, seasonal values | Indicator table | Each indicator carries its formula and the label `PROJECT-DEFINED` |

### 11.5 Machine learning

| ID | Description | Pri | Input | Output | Acceptance criterion |
| --- | --- | --- | --- | --- | --- |
| FR-27 | Evaluate dataset suitability before any training | H | Series | Suitability report | Training is blocked until a suitability record is approved |
| FR-28 | Build lagged and calendar features without future leakage | H | Series | Feature table | Test confirms no feature uses data later than the prediction time |
| FR-29 | Train baseline (persistence and seasonal naive) models | H | Features | Baseline metrics | Baselines stored for every evaluated station |
| FR-30 | Train Random Forest and XGBoost regressors | H | Features | Model files | Models reload and reproduce predictions with a fixed seed |
| FR-31 | Chronological train/validation/test split | H | Features | Split indices | All test dates later than all training dates |
| FR-32 | Report MAE, RMSE and R² against baselines | H | Test set | Metrics | Metrics recomputed independently agree |
| FR-33 | Store predictions with model version | M | Predictions | `prediction_results` rows | Every prediction links to a model and dataset version |

### 11.6 Explainability

| ID | Description | Pri | Input | Output | Acceptance criterion |
| --- | --- | --- | --- | --- | --- |
| FR-34 | Global SHAP importance | H | Model, data | Ranking | Sum of SHAP values plus base value equals the prediction within tolerance |
| FR-35 | Local SHAP explanation for one prediction | H | Row | Contribution list | Contributions reconcile with the prediction |
| FR-36 | Waterfall and dependence plots | M | SHAP values | Figures | Plots render for any stored explanation |
| FR-37 | Explanation report with a non-causation statement | M | SHAP output | Report | Statement present on every explanation output |

### 11.7 Dashboard, API and reporting

| ID | Description | Pri | Input | Output | Acceptance criterion |
| --- | --- | --- | --- | --- | --- |
| FR-38 | District and station selection | H | User choice | Filtered views | Only selected entities appear |
| FR-39 | Date-range filtering | H | Dates | Filtered charts | Chart range equals selection |
| FR-40 | Groundwater trend and seasonal charts with gaps shown | H | Series | Plotly charts | Gaps are not joined by lines |
| FR-41 | Rainfall charts | M | Rainfall series | Charts | Shown only where rainfall data exists; otherwise a clear notice |
| FR-42 | Geospatial map of stations and districts | H | PostGIS | Map | Station count on the map equals the database count |
| FR-43 | Prediction view with uncertainty note | M | Predictions | Chart | Observed and predicted series visibly distinct |
| FR-44 | Downloadable district reports (PDF/CSV) | M | District | File | Report lists dataset versions and limitations |
| FR-45 | Data-quality dashboard | H | Quality reports | Tables and charts | Counts equal the validation report |

## 12. Non-Functional Requirements

Any numeric threshold below is a **project design target** to be measured during testing, not a demonstrated capability.

| ID | Category | Requirement | Design target / verification |
| --- | --- | --- | --- |
| NFR-01 | Performance | Dashboard pages respond interactively on pre-aggregated tables | Typical filter interaction under 3 s on the development machine; measured in system tests |
| NFR-02 | Performance | Full ingestion of the nine files completes in a documented time | Time recorded per run; no fixed guarantee |
| NFR-03 | Scalability | Pipeline handles more districts or additional files without redesign | District is a parameter; tested by loading one extra district |
| NFR-04 | Reliability | Failed ingestion leaves the database unchanged | Transactional loads; verified by fault-injection test |
| NFR-05 | Availability | Local or single-server deployment for demonstration | No uptime figure claimed |
| NFR-06 | Security | Role-based access (viewer, analyst, admin); parameterised SQL; secrets in environment variables | Security tests in Section 25 |
| NFR-07 | Usability | Every chart states its data source, period and known limitation | Checklist review of all pages |
| NFR-08 | Maintainability | Modular code, type hints, automated tests, documented schema | Test suite runs in one command |
| NFR-09 | Portability | Runs on Linux and Windows through containers or a documented environment | Build verified on two systems |
| NFR-10 | Data integrity | Originals read-only; every transformation logged; row-level lineage | Hash and lineage audits |
| NFR-11 | Reproducibility | Fixed random seeds, pinned dependency versions, versioned datasets and models | Rerun reproduces stored metrics exactly |
| NFR-12 | Explainability | Every prediction has a stored explanation and a non-causation notice | Coverage check |
| NFR-13 | Interoperability | CSV, GeoJSON and JSON outputs; REST API with OpenAPI schema | Schema validation tests |

## 13. Dataset Requirements and Source Provenance

All counts in this section are VERIFIED: they were computed by parsing the nine uploaded files in full on 01 December 2026. "Four districts" means records whose `District` field is exactly `Coimbatore`, `Erode`, `Nilgiris` or `Tiruppur` (`Tirupathur`/`Tirupattur`, a different district, is excluded). No file embeds its own source URL, download date or licence; those fields are PENDING VERIFICATION and must be completed from the portal pages from which the files were downloaded.

### 13.1 Master dataset inventory (identity)

| ID | Original filename | Category | Publisher (Agency field) | Tamil Nadu rows | Size |
| --- | --- | --- | --- | --- | --- |
| G1 | `ground_water_level_man_tamilnadu_sf_1970_2026.csv` | Groundwater, manual | Tamil Nadu SW GW | 1,303,242 | 286.5 MB |
| G2 | `ground_water_level_tel_tamilnadu_sf_1992_2026.csv` | Groundwater, telemetry | Tamil Nadu SW GW | 310,254 | 57.3 MB |
| G3 | `gwl_manual_quarterly_cgwb_tn_1991_2020.csv` | Groundwater, manual | CGWB | 64,744 | 9.2 MB |
| G4 | `gwl_manual_quarterly_cgwb_tn_2021_2025.csv` | Groundwater, manual | CGWB | 12,379 | 1.7 MB |
| G5 | `gwl_manual_quarterly_tamil-nadu-sw-gw_tn_1950_1990.csv` | Groundwater, manual | Tamil Nadu SW GW | 175,788 | 23.9 MB |
| G6 | `gwl_manual_quarterly_tamil-nadu-sw-gw_tn_1991_2020.csv` | Groundwater, manual | Tamil Nadu SW GW | 917,463 | 124.8 MB |
| R1 | `rainfall_manual_daily_tamil-nadu-sw-gw_tn_1961_1990.csv` | Rainfall, station daily | Tamil Nadu SW GW | 10,547 | 2.1 MB |
| R2 | `rainfall_manual_daily_tamil-nadu-sw-gw_tn_1991_2020.csv` | Rainfall, station daily | Tamil Nadu SW GW | 24,306 | 4.8 MB |
| R3 | `rainfall_districtwise_daily_imd.csv` | Rainfall, district daily | Publisher not stated in file (IMD district-wise product assumed) | 3,791 (75,655 India-wide) | 12.4 MB |

The six groundwater files total 2,783,870 records (503.4 MB); the three rainfall files total 19.2 MB.

### 13.2 Master dataset inventory (coverage within the four districts)

| ID | Portal catalogue period | Observed period (4 districts) | Stations: total (Coimbatore / Erode / Nilgiris / Tiruppur) | Observations | Observed frequency | Unit | Validation status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| G1 | 1970–2026 | Dec 1970 – Jun 2026 | 653 (178 / 176 / 51 / 248) | 206,883 | Monthly (median gap 30 days) | Not declared in header; metres bgl ASSUMED | Parsed in full; metadata, geographic, temporal coverage and quality inspected; unit and source PENDING |
| G2 | 1992–2026 | Jul 1997 – Jun 2026 | 115 (30 / 48 / 3 / 34) | 25,749 | Monthly (median gap 30 days) | Not declared; metres bgl ASSUMED | As G1 |
| G3 | 1991–2020 | Jan 1996 – Nov 2020 | 206 (72 / 88 / 11 / 35) | 10,144 | Four rounds a year (Jan, May, Aug, Nov) | metre (header) | As G1 |
| G4 | 2021–2025 | Jan 2021 – Jan 2025 | 335 (117 / 166 / 13 / 39) | 2,216 | Four rounds a year, short record | metre (header) | As G1 |
| G5 | 1950–1990 | Jan 1980 – Dec 1990 | 215 by composite key (38 / 114 / 14 / 49); only 59 by name | 32,426 | Monthly (all 12 months present), not quarterly | metre (header) | As G1; station identity defective |
| G6 | 1991–2020 | Jan 1991 – Oct 2019 | 789 by composite key; 200 by name | 139,635 | Monthly (all 12 months present), not quarterly | metre (header) | As G1; sentinel values and duplicates |
| R1 | 1961–1990 | 1976–1990 | 0 (all 15 stations in Madurai) | 0 | Daily records, sparse | mm (header) | Not suitable for the four districts |
| R2 | 1991–2020 | 1991–2019 | 0 (66 stations in Madurai, Theni, Kanyakumari, Tirunelveli, Virudhunagar, Tuticorin, Ramanathapuram, Sivaganga, Dindigul) | 0 | Daily records, sparse | mm (header) | Not suitable for the four districts |
| R3 | — | 19 Aug – 1 Dec 2026 | 4 districts (district-level, not stations) | 416 (104 per district) | Daily | mm assumed | Suitable only as a recent snapshot |

The catalogue periods quoted by the portal differ from what the files contain: G2 starts in 1997 for these districts, G3 in 1996, G5 in 1980 (not 1950), and G6 ends in October 2019 (not 2020).

### 13.3 Data-quality findings

| ID | Missing depth values | Duplicates | Invalid or suspect values | Coordinates |
| --- | --- | --- | --- | --- |
| G1 | 0 | 6 identical rows; 8 duplicate station-date keys, 2 with conflicting values | 127 negative; 815 zero; 366 above 50 m, of which 36 (two Tiruppur bore wells) exceed 100 m; 6,485 rows (6,431 of them dug wells) where the depth to water is greater than the recorded well depth; well depth missing in 613 rows | Present for all rows; inside Tamil Nadu bounds |
| G2 | 0 | 3 identical rows | 8 negative; 18 zero; 1,214 above 50 m; 168 above 100 m (seven stations) | Present; inside bounds |
| G3 | 0 | 3 conflicting station-date keys | 14 negative; 2 zero; 86 above 50 m; `RL_MSL` column entirely empty | Present for all four-district rows |
| G4 | 2 | 1 conflicting key | 1 above 100 m (119.35); `RL_MSL` mostly empty | Present |
| G5 | 0 | Under a name-only key 24,221 rows collide (22,842 conflicting); 227 genuine duplicates remain under the composite key | 49 sentinel values of 999; the `Station` field holds the spreadsheet error `#REF!` in all 19,729 Erode rows | 264 rows lack coordinates |
| G6 | 0 | Under a name-only key 90,867 rows collide; 5 composite keys carry more than one district label | 8,049 sentinel values of 999 (Coimbatore 514, Erode 4,576, Nilgiris 20, Tiruppur 2,939); 208 further values above 100 m; 27 negative; 841 zero | 1,183 rows lack coordinates |
| R1 | 0 | 0 | None found; maximum 200.2 mm | Present, 15 distinct points |
| R2 | 0 | 4 repeated station-date records | None found; maximum 287 mm | Present, 66 distinct points |
| R3 | 0 daily values | 0 | Percent columns stored as text such as `"-54%"`; header names contain line breaks and misspellings (`"Departue"`, `"Acutual"`); IMD also lists TIRUPATI (Andhra Pradesh) and TIRUPATTUR, which must not be matched to Tiruppur | None (district names only) |

Treatment of these findings: sentinel values are flagged and excluded from analysis but kept in raw storage; negative depths are retained with a flag (they may denote water above ground level and need hydrogeological review); depth greater than well depth is an unresolved anomaly (PENDING VERIFICATION: the well-depth field may refer to a different unit or datum); no value is interpolated.

The rainfall files R1 and R2 contain roughly 700–1,000 rows a year across 15–66 stations, which suggests they record rainy days rather than complete daily series. This is an inference and PENDING VERIFICATION; if true, zero-rain days cannot be assumed from absent rows.

### 13.4 Relationships between the groundwater files

| Pair | Evidence | Interpretation | Planned handling |
| --- | --- | --- | --- |
| G1 with G5 | 30 stations share coordinates (4 decimals); 3,226 overlapping station-months; 96.6% agree to two decimals | Same underlying state network for those stations | Keep one copy; G1 preferred |
| G1 with G6 | 118 stations share coordinates; 10,555 overlapping station-months; 95.3% agree | As above | As above |
| G1 with G3, G4 | No shared coordinates | Different network (CGWB) or different coordinate precision; PENDING VERIFICATION | Keep as separate series; do not merge |
| G1 with G2 | 1 shared coordinate; 57 overlapping station-months, none equal, median absolute difference 0.92 m | Different wells (telemetry bore wells) | Keep separate; compare, do not merge |
| G3 with G4 | Same agency and schema, consecutive periods | One continuous CGWB series | Concatenate after identity check |

Most G5 and G6 stations (about 660 of 780 in G6) do not match a G1 station by exact coordinate. Whether they are distinct wells or the same wells with different coordinate rounding is PENDING VERIFICATION and will be resolved by a distance-based match (for example within 100 m) plus name comparison, with every decision logged.

### 13.5 Groundwater coverage suitable for modelling (G1 only, project design view)

Stations with a valid value in at least the stated share of months, after removing flagged values. Counts are VERIFIED; the thresholds are ASSUMED design choices.

| Window and completeness | Coimbatore | Erode | Nilgiris | Tiruppur |
| --- | --- | --- | --- | --- |
| 2000–2025, at least 80% of months | 33 | 64 | 13 | 79 |
| 2000–2025, at least 60% of months | 63 | 78 | 13 | 123 |
| 2010–2025, at least 80% of months | 101 | 73 | 36 | 147 |
| 2010–2025, at least 60% of months | 113 | 113 | 36 | 176 |
| Any observation in 2000–2025 | 178 | 175 | 51 | 243 |

Reporting stations per district grow over time (for example Coimbatore 39 in 1980, 51 in 2000 and 141 in 2020), so a district average built from whatever stations report in a given year would mix real change with changes in the network. Analyses must use a fixed station panel.

### 13.6 Rainfall: can it be integrated with groundwater?

**Answer: not with the three files supplied.**

| Test | R1 | R2 | R3 |
| --- | --- | --- | --- |
| Records in the four districts | None | None | Yes (district level) |
| Historical depth | 1976–1990 | 1991–2019 | 104 days only |
| Station coordinates | Yes, but in Madurai | Yes, but in nine other districts | None |
| Usable to build lagged rainfall features | No | No | No |

Assigning Madurai-district gauges to Coimbatore or Erode stations would be scientifically indefensible, so it is not permitted. R3 is retained only for a current-conditions panel (daily, weekly and cumulative departure from normal) and for evidence that the district names match.

Recommended acquisition (PROPOSED; none downloaded yet):

| Option | What it provides | Strength | Limitation |
| --- | --- | --- | --- |
| IMD 0.25° daily gridded rainfall, 1901–2024 (Pai et al., 2014) | Gridded daily rainfall for India | Long, continuous, official, suits station-level feature extraction by nearest cell or district mean | About 25 km cells smooth local and hill rainfall (important for The Nilgiris); ends 2024 |
| NASA POWER daily `PRECTOTCORR` | Daily precipitation at any coordinate | Covers 2025–2026 and cross-checks IMD | Modelled product, not a rain-gauge record; coarser than IMD, resolution PENDING VERIFICATION |
| Other NWIC/India-WRIS daily rainfall resources with stations inside the four districts | Gauge records | Closest to the wells | Existence for these districts is NOT YET VERIFIED |

Gauge data, if found, take priority for validation; the gridded products give continuity. Every rainfall feature will carry its source label so the two kinds are never confused.

### 13.7 Supervisor assessment against the objectives

| Objective or requirement | Do the nine files support it? | Defensible course |
| --- | --- | --- |
| Groundwater analysis in all four districts | Yes | Use G1 as the primary series with a fixed station panel |
| Seasonal analysis | Yes (monthly files); CGWB files give pre-/post-monsoon rounds | Use monthly G1/G6 for seasonality; use CGWB rounds for pre/post-monsoon change |
| Long-term trends (decades) | Partly: strongest where stations have long, fairly complete records | Qualify stations by completeness before any trend test |
| Rainfall–groundwater relationship | No | Acquire IMD gridded and NASA POWER before this objective starts |
| Groundwater prediction | Possible for qualifying stations; rainfall predictors absent | Start with groundwater-only lag/seasonal models plus baselines; add rainfall after acquisition |
| District-level prediction | Weak | Predict station-level; aggregate only over a fixed panel |
| The Nilgiris | Limited: 51 stations in G1, only 3 in telemetry, 13 CGWB stations in 2021–2025 | Report results with explicit station counts; avoid strong conclusions |
| Big Data processing (PySpark) | Not justified by volume | See Section 14.3 |
| Official depletion classification | Not available from these files | Use project-defined indicators only (Section 22) |

The title, districts and research direction stand. What changes is the order of work: rainfall acquisition and station reconciliation come before modelling.

### 13.8 Provenance requirements

For every dataset the system shall store: dataset name, publisher, official source URL, actual download URL, original format, geographic and district coverage, station information, observation period, frequency, attributes, units, missing and duplicate counts, spatial resolution (where relevant), quality limitations, licence and attribution terms, download date, SHA-256 of the original file, and every transformation applied. Fields not yet known are PENDING VERIFICATION. Source-portal homepages for later completion are listed in Section 31.2.

## 14. System Architecture

### 14.1 High-level architecture

AquaTrace is a four-layer architecture (PROPOSED): a data layer of archived originals and a PostgreSQL/PostGIS store; a processing layer of Python pipelines; an analytics layer of statistical and machine-learning services; and a presentation layer of a FastAPI service and a Streamlit dashboard. Analytics modules also write their results back to the database.

### 14.2 Technology selection

| Technology | Role | Reason for selection |
| --- | --- | --- |
| Python, Pandas, NumPy | Ingestion, cleaning, features | Handle the current volume (2.78 million groundwater rows; about 417,000 in the four districts) comfortably on one machine |
| PostgreSQL + PostGIS | Storage, spatial joins, time-series queries | Open source; constraints protect integrity; spatial indexes support district and nearest-source joins |
| GeoPandas | Boundary and point handling | Reads boundary files and runs spatial operations in Python |
| scikit-learn | Baselines, Random Forest, metrics, time-series splitting | Standard, reproducible implementations (Pedregosa et al., 2011) |
| XGBoost | Gradient-boosted regression | Strong on tabular data with lag features (Chen and Guestrin, 2016) |
| SHAP | Explanations | Exact tree-model algorithm for Random Forest and XGBoost (Lundberg et al., 2020) |
| FastAPI | Service layer | Typed request validation and automatic OpenAPI documentation |
| Streamlit + Plotly | Dashboard | Fast to build interactive pages for a single developer |
| PySpark | Optional distributed processing | See 14.3 |

### 14.3 When PySpark is, and is not, justified

The six groundwater files hold 503 MB of CSV; the four-district subset is about 417,000 rows. A single machine with Pandas, or DuckDB/Parquet if needed, handles this without difficulty. PySpark is therefore **not justified by the current evidence**, and the SRS does not claim Big Data capability on that basis. It becomes justifiable if the project adds data of a different order of magnitude, such as gridded NetCDF rainfall for many decades at full resolution, or all-India station data. Until a measured bottleneck (for example a job exceeding available memory or a stated time budget) is documented, module 4 shall be implemented with chunked Pandas and Parquet, with a Spark implementation kept as an optional, tested alternative.

### 14.4 Deployment architecture

The design target is a single-host deployment using containers for the database, API and dashboard, which suits demonstration and evaluation. Only the dashboard is browser-facing; the raw archive is mounted read-only. Cloud deployment is outside the initial scope.

## 15. Data Flow Diagrams

The diagrams use the Yourdon–DeMarco convention: rectangles are external entities, rounded boxes are processes, and open-ended bars are data stores. All flows are PROPOSED.

### 15.1 Level 0 (context)

AquaTrace exchanges requests and results with the researcher or analyst, load jobs and quality reports with the administrator, and receives original CSV files from the official portals.

### 15.2 Level 1

Six processes work through two stores: D1, the read-only archive of original files, and D2, the PostgreSQL/PostGIS database. Processes: 1.0 Validate and archive, 2.0 Preprocess and integrate, 3.0 Analyse groundwater, 4.0 Predict and explain, 5.0 Serve and visualise, 6.0 Generate reports. Every process reads and writes D2 rather than passing data directly to another process, which keeps lineage in one place.

### 15.3 Level 2 for process 2.0 (preprocess and integrate)

This is the most defect-prone module, because the inspected files contain non-unique station names, sentinel values and mixed frequencies. Process 2.0 turns validated rows into monthly station series in five steps: 2.1 Standardise dates and district IDs -> 2.2 Resolve station (name + lat + lon) -> 2.3 Flag sentinels and duplicates -> 2.4 Spatial join to district polygons -> 2.5 Aggregate in time (monthly, seasonal) -> D2 database. No step creates observations: aggregation only summarises what exists, and gaps remain gaps.

## 16. Use Cases

Actors: **Researcher / Data Analyst** (explores data, runs analyses and predictions, reads explanations, downloads reports) and **Administrator** (loads datasets, reviews data quality, manages users).

| ID | Use case | Actor | Preconditions | Main flow | Alternative flow | Postconditions |
| --- | --- | --- | --- | --- | --- | --- |
| UC-01 | Load and register datasets | Administrator | Original file available; source metadata known | Upload file; system hashes and archives it; validation runs; record created | Validation fails: file rejected with reasons | Dataset registered with status and quality report |
| UC-02 | Review data quality | Administrator | UC-01 complete | Open quality dashboard; inspect missing, duplicate and flagged counts | Unresolved flags: mark dataset PENDING VERIFICATION | Review decision stored |
| UC-03 | Explore groundwater data | Analyst | Data loaded | Select district, station and dates; view series and map | No data in range: notice shown | None |
| UC-04 | Analyse trends and seasonality | Analyst | Stations meet completeness rules | Choose scope; run tests; view results | Too few observations: station excluded with reason | Results stored with parameters |
| UC-05 | Run prediction | Analyst | Suitability record approved; model exists | Select station and horizon; system predicts | Suitability not approved: request refused | Prediction stored with model version |
| UC-06 | View SHAP explanation | Analyst | Prediction exists | Open explanation; view global and local plots | Explanation missing: regenerate | None |
| UC-07 | View water stress indicators | Analyst | Indicators computed | Select district; view indicator layers and definitions | Indicators unvalidated: shown as exploratory | None |
| UC-08 | Generate and download reports | Analyst | Results exist | Choose district and sections; generate PDF/CSV | Generation error: message and retry | Report stored |
| UC-09 | Manage users and roles | Administrator | Admin signed in | Create or disable users; assign role | Duplicate user: rejected | Account list updated |

## 17. Database Design

The PROPOSED schema is normalised to third normal form with PostGIS geometry columns in SRID 4326. Observation tables are kept separate by variable and frequency, because groundwater (monthly or four-round), rainfall (daily) and environmental variables (various) have different spatial references. Thirteen core tables span four groups: Provenance (`dataset_sources`, `datasets`, `data_quality_reports`), Spatial reference (`districts`, `monitoring_stations`, `rainfall_stations`), Observations (`groundwater_observations`, `rainfall_observations`, `environmental_observations`), Modelling and outputs (`model_metadata`, `prediction_results`, `shap_explanations`, `analytical_reports`).

### 17.1 Spatial reference and observation tables

**`districts`**

| Column | Type | Key | Null | Constraint / description |
| --- | --- | --- | --- | --- |
| `district_id` | `SERIAL` | PK | No | Surrogate key |
| `name` | `TEXT` | | No | UNIQUE; canonical name (for example Nilgiris) |
| `lgd_code` | `INTEGER` | | Yes | UNIQUE; Local Government Directory code, where provided |
| `alt_names` | `TEXT[]` | | Yes | Spelling variants such as Nilgiri; never contains Tirupattur for Tiruppur |
| `geom` | `geometry(MultiPolygon,4326)` | | Yes | Boundary; GiST index |
| `valid_from`, `valid_to` | `DATE` | | Yes | Boundary validity period (district reorganisations) |

**`monitoring_stations`**

| Column | Type | Key | Null | Constraint / description |
| --- | --- | --- | --- | --- |
| `station_id` | `BIGSERIAL` | PK | No | Surrogate key |
| `station_key` | `TEXT` | | No | UNIQUE; source code, or composite name+lat+lon where the name is not unique |
| `network` | `TEXT` | | No | CHECK in (`TN_SWGW_MANUAL`, `TN_SWGW_TELEMETRY`, `CGWB`) |
| `station_name` | `TEXT` | | Yes | As published; may hold error values, retained and flagged |
| `district_id` | `INTEGER` | FK `districts` | No | Assigned by spatial join and checked against the file's district field |
| `tehsil`, `village` | `TEXT` | | Yes | As published |
| `geom` | `geometry(Point,4326)` | | Yes | GiST index; null if coordinates missing |
| `well_type`, `well_use`, `aquifer_type`, `major_aquifer` | `TEXT` | | Yes | As published |
| `well_depth_m` | `NUMERIC(7,2)` | | Yes | As published, unit PENDING VERIFICATION |

**`groundwater_observations`**

| Column | Type | Key | Null | Constraint / description |
| --- | --- | --- | --- | --- |
| `obs_id` | `BIGSERIAL` | PK | No | Surrogate key |
| `station_id` | `BIGINT` | FK `monitoring_stations` | No | |
| `dataset_id` | `INTEGER` | FK `datasets` | No | Source file |
| `source_row` | `INTEGER` | | No | Row number in the original file (lineage) |
| `observed_at` | `TIMESTAMP` | | No | As published, not rounded |
| `depth_bgl_m` | `NUMERIC(7,2)` | | Yes | Depth below ground level; null if sentinel |
| `raw_value` | `TEXT` | | Yes | Original text, so sentinels stay visible |
| `raw_district` | `TEXT` | | Yes | District label as published on the observation row, preserving historical district labels across reorganisations |
| `quality_flag` | `SMALLINT` | | No | Bit mask: sentinel, negative, zero, implausible, duplicate, depth-over-well-depth |

Unique constraint: `UNIQUE (station_id, observed_at, dataset_id, source_row)`.

**`rainfall_stations`**

| Column | Type | Key | Null | Constraint / description |
| --- | --- | --- | --- | --- |
| `rain_station_id` | `BIGSERIAL` | PK | No | |
| `name` | `TEXT` | | No | Gauge name, grid-cell code or district name |
| `kind` | `TEXT` | | No | CHECK in (`GAUGE`, `GRID_CELL`, `DISTRICT_AGGREGATE`) |
| `district_id` | `INTEGER` | FK `districts` | Yes | |
| `geom` | `geometry(Point,4326)` | | Yes | Cell centre or gauge location |
| `dataset_id` | `INTEGER` | FK `datasets` | No | |

**`rainfall_observations`**

| Column | Type | Key | Null | Constraint / description |
| --- | --- | --- | --- | --- |
| `rain_obs_id` | `BIGSERIAL` | PK | No | |
| `rain_station_id` | `BIGINT` | FK `rainfall_stations` | No | |
| `dataset_id` | `INTEGER` | FK `datasets` | No | |
| `observed_on` | `DATE` | | No | |
| `rainfall_mm` | `NUMERIC(7,1)` | | Yes | `CHECK (rainfall_mm >= 0)` |
| `product` | `TEXT` | | No | `GAUGE`, `IMD_GRID`, `NASA_POWER` or `IMD_DISTRICT`; never mixed silently |
| `record_semantics` | `TEXT` | | No | `FULL_DAILY` or `EVENT_ONLY` (absent rows are not zero) |

Unique constraint: `UNIQUE (rain_station_id, observed_on, dataset_id)`.

**`environmental_observations`** (time-varying variables only, for example temperature; PROPOSED, no such dataset acquired yet)

| Column | Type | Key | Null | Constraint / description |
| --- | --- | --- | --- | --- |
| `env_obs_id` | `BIGSERIAL` | PK | No | |
| `variable` | `TEXT` | | No | Controlled vocabulary |
| `spatial_ref_id` | `BIGINT` | | No | Station or grid cell identifier |
| `observed_on` | `DATE` | | No | |
| `value` | `NUMERIC` | | Yes | |
| `unit` | `TEXT` | | No | |
| `dataset_id` | `INTEGER` | FK `datasets` | No | |

Static layers (elevation, slope, soil, geology, land use) are not forced into this table. They live in `environmental_layers` (layer metadata, resolution, dataset) and `station_environment` (values sampled at each station, with sampling method), both PROPOSED and conditional on acquisition.

### 17.2 Provenance, modelling and output tables

**`dataset_sources`**

| Column | Type | Key | Null | Constraint / description |
| --- | --- | --- | --- | --- |
| `source_id` | `SERIAL` | PK | No | |
| `publisher` | `TEXT` | | No | |
| `official_source_url` | `TEXT` | | Yes | Null until verified |
| `download_url` | `TEXT` | | Yes | |
| `licence_text`, `attribution_text` | `TEXT` | | Yes | As documented by the publisher |
| `status_label` | `TEXT` | | No | CHECK in (`VERIFIED`, `ASSUMED`, `PENDING VERIFICATION`, `NOT AVAILABLE`) |

**`datasets`**

| Column | Type | Key | Null | Constraint / description |
| --- | --- | --- | --- | --- |
| `dataset_id` | `SERIAL` | PK | No | |
| `dataset_code` | `TEXT` | | No | UNIQUE (`G1`…`G6`, `R1`…`R3`) |
| `source_id` | `INTEGER` | FK `dataset_sources` | No | |
| `original_filename` | `TEXT` | | No | |
| `sha256` | `CHAR(64)` | | No | Hash of the original file |
| `file_size_bytes`, `row_count` | `BIGINT` | | No | |
| `archive_path` | `TEXT` | | No | Read-only location |
| `download_date` | `DATE` | | Yes | |
| `validation_status` | `TEXT` | | No | Values from Section 13 status list |
| `suitability` | `TEXT` | | Yes | Research suitability note |

**`data_quality_reports`**

| Column | Type | Key | Null | Constraint / description |
| --- | --- | --- | --- | --- |
| `report_id` | `BIGSERIAL` | PK | No | |
| `dataset_id` | `INTEGER` | FK `datasets` | No | |
| `generated_at` | `TIMESTAMP` | | No | |
| `metric` | `TEXT` | | No | For example `missing_count`, `sentinel_count` |
| `scope` | `TEXT` | | No | `ALL` or a district name |
| `value` | `NUMERIC` | | Yes | |
| `detail` | `JSONB` | | Yes | |

**`model_metadata`**

| Column | Type | Key | Null | Constraint / description |
| --- | --- | --- | --- | --- |
| `model_id` | `SERIAL` | PK | No | |
| `algorithm` | `TEXT` | | No | `BASELINE_PERSISTENCE`, `BASELINE_SEASONAL`, `RANDOM_FOREST`, `XGBOOST` |
| `target_definition` | `TEXT` | | No | |
| `feature_list` | `JSONB` | | No | |
| `train_end`, `validation_end`, `test_end` | `DATE` | | No | `CHECK (train_end < validation_end AND validation_end < test_end)` |
| `hyperparameters` | `JSONB` | | Yes | |
| `random_seed` | `INTEGER` | | No | |
| `metrics` | `JSONB` | | Yes | Null until experiments are run |
| `code_version` | `TEXT` | | No | Git commit |

**`prediction_results`**

| Column | Type | Key | Null | Constraint / description |
| --- | --- | --- | --- | --- |
| `prediction_id` | `BIGSERIAL` | PK | No | |
| `model_id` | `INTEGER` | FK `model_metadata` | No | |
| `station_id` | `BIGINT` | FK `monitoring_stations` | No | |
| `target_date` | `DATE` | | No | |
| `predicted_depth_m` | `NUMERIC(7,2)` | | No | |
| `observed_depth_m` | `NUMERIC(7,2)` | | Yes | Present for test periods |
| `split` | `TEXT` | | No | `CHECK in ('VALIDATION', 'TEST', 'FORECAST')` |

**`shap_explanations`**

| Column | Type | Key | Null | Constraint / description |
| --- | --- | --- | --- | --- |
| `explanation_id` | `BIGSERIAL` | PK | No | |
| `prediction_id` | `BIGINT` | FK `prediction_results` | Yes | Null for a global explanation |
| `model_id` | `INTEGER` | FK `model_metadata` | No | |
| `feature_name` | `TEXT` | | No | |
| `shap_value` | `NUMERIC` | | No | |
| `feature_value` | `NUMERIC` | | Yes | |
| `base_value` | `NUMERIC` | | No | |

**`analytical_reports`**

| Column | Type | Key | Null | Constraint / description |
| --- | --- | --- | --- | --- |
| `report_id` | `SERIAL` | PK | No | |
| `report_type` | `TEXT` | | No | |
| `district_id` | `INTEGER` | FK `districts` | Yes | |
| `parameters` | `JSONB` | | No | |
| `dataset_ids`, `model_ids` | `INTEGER[]` | | Yes | Versions used |
| `file_path` | `TEXT` | | No | |
| `generated_at` | `TIMESTAMP` | | No | |

A supporting `app_users` table (`id`, `username`, `password_hash`, `role`) serves UC-09.

### 17.3 Storage strategies

**Spatial.** Boundaries and points are stored as PostGIS geometries in EPSG:4326 with GiST indexes; metric operations (nearest source, buffers) transform to a projected system suitable for the region (UTM zone 43N, to be confirmed). Station district is derived by point-in-polygon and compared with the file's own district field; disagreements are reported, not overwritten.

**Time series.** `groundwater_observations` is range-partitioned by year of `observed_at` with a composite index on `(station_id, observed_at)` and a BRIN index on `observed_at`. Monthly station series are produced as a materialised view that keeps gaps as missing months. Irregular timestamps are never snapped to a regular grid without recording the original.

**Provenance.** Every row carries `dataset_id` and `source_row`; every dataset carries a SHA-256 and a source record; every derived table records the transformation version. A row can therefore be traced from a dashboard figure back to a line of an original file.

## 18. Data Processing Methodology

### 18.1 Acquisition and archiving

Files are downloaded manually from the official portals, stored unchanged in a read-only archive, hashed with SHA-256, and registered with their source details before any processing. A transformation is always applied to a copy and logged with the code version, so the pipeline can be rerun from the originals.

### 18.2 Cleaning

| Issue | Treatment |
| --- | --- |
| Missing depth | Kept as missing; counted per station and district; never filled automatically |
| Sentinel values (999) | Flagged, converted to missing in analysis tables; raw value kept |
| Negative or zero depth | Flagged and retained for review; excluded from trend tests until reviewed |
| Depth above recorded well depth | Flagged as unresolved anomaly; excluded from model targets until explained |
| Duplicate station-date | Identical duplicates collapsed; conflicting duplicates flagged and excluded, with both values kept in raw storage |
| Non-unique or corrupt station name | Composite key (name, latitude, longitude); rows with no coordinates cannot be placed on the map and are excluded from spatial analysis |
| Dates | Parsed with an explicit day-first format; failures counted |
| Units | Declared unit recorded; undeclared units labelled ASSUMED |

**Interpolation.** No missing observation is interpolated automatically. It may be scientifically defensible only for short gaps (for example one missing month) in a smoothly varying series, solely to draw a visual trend line or compute a lag feature, and only if the filled value is flagged and never used as a target or in evaluation. It must be avoided across long gaps, across monsoon-onset periods when levels can change quickly, for sentinel values, and wherever a station's behaviour is not smooth.

### 18.3 Temporal integration

Daily rainfall is aggregated to monthly totals, to IMD-style seasons (winter Jan–Feb, pre-monsoon Mar–May, southwest monsoon Jun–Sep, post-monsoon Oct–Dec; to be confirmed against IMD documentation) and to cumulative windows (for example 30, 60 and 90 days) and lagged windows that end before the groundwater observation. A month is marked incomplete when valid days fall below a stated minimum. Where a rainfall file records only rainy days, a missing day is not a zero-rain day unless the product states it.

Groundwater observations keep their own timestamps. Monthly files map to a station-month; CGWB rounds stay separate event observations. Rainfall is attached to each observation by an as-of join that uses only rainfall dated before the observation, and no groundwater value is created to match a rainfall date.

### 18.4 Spatial integration

Coordinates are validated against a Tamil Nadu bounding box and the district polygon; each station's district is derived by point-in-polygon and compared with the file's district field. The nearest rainfall cell or gauge is assigned with its distance recorded. District boundaries change over time: the inspected files assign stations to Tiruppur from the 1970s onwards (VERIFIED), which suggests records are labelled by present-day boundaries (ASSUMED); Tiruppur was formed from parts of Coimbatore and Erode in 2009 (to be confirmed against an official source). Historical district-level comparisons are therefore valid only on present-day boundaries and must say so.

## 19. Analytical Methodology

**Sign convention.** Groundwater level is reported as depth below ground level. An increase in depth means the water table has moved further from the surface (a decline of the water table); a decrease means it has risen. Every chart, table and indicator states this convention.

**Trends.** For stations that pass the completeness rules (Section 13.5), the monotonic trend is tested with the Mann–Kendall test and its magnitude estimated with Sen's slope (Mann, 1945; Sen, 1968), on annual or season-specific series and with attention to serial correlation. District summaries report the number and share of stations with a statistically detectable trend rather than a single pooled slope.

**Seasonality.** Monthly climatologies are computed per district from a fixed station panel. Pre- and post-monsoon change uses the CGWB rounds: January, May, August and November are VERIFIED as the observation months, while their pre/post-monsoon interpretation is ASSUMED pending CGWB documentation.

**Station-level and district-level comparison.** Station results are primary. District statistics use a fixed panel and show station counts, because the network grew over time.

**Depletion indicators (project-defined).**
- **DI-1:** Sen's slope of pre-monsoon depth (m per year).
- **DI-2:** difference between the median depth of two fixed windows.
- **DI-3:** seasonal amplitude (post- minus pre-monsoon depth).
- **DI-4:** share of panel stations with a deepening trend.

A deeper level is not by itself evidence of excessive extraction or official resource depletion, because levels also reflect rainfall, geology, well type and local pumping.

## 20. Machine Learning Requirements

**Gate.** No model is trained until a dataset suitability record is approved. Suitability is judged per station against ASSUMED design criteria that the supervisor may revise: at least 80% of months valid in the modelling window, no run of more than three consecutive missing months, at least ten years of data, and no unresolved quality flags on the target. Section 13.5 shows candidate counts under similar rules; no model has been trained and no accuracy is claimed here.

**Target.** Groundwater depth below ground level in metres at the next observation month (one-step-ahead), for G1 stations. The target is only defined where the source measurement is depth below ground level; the unit of G1 and G2 is ASSUMED until confirmed.

**Candidate features (PROPOSED):**

| Group | Features | Condition |
| --- | --- | --- |
| Autoregressive | Depth at lags 1, 2, 3 and 12 months; rolling mean | Always available for qualifying stations |
| Calendar | Month (cyclic encoding), season | Always available |
| Rainfall | Monthly, seasonal and cumulative rainfall; lags of 1–3 months | Only after a rainfall source covering the four districts is acquired (Section 13.6) |
| Location and well | District, latitude, longitude, well type, aquifer type | Pooled models only; well-depth fields only if their anomaly is resolved |
| Environmental | Elevation, slope, soil, land use | Only if acquired and verified; otherwise omitted |

Variables that are unavailable or unreliable are not included.

**Procedure.**
1. Build lagged features from past data only; verify with a leakage test that no feature uses information dated at or after the target.
2. Split chronologically into training, validation and test periods, with the test period latest; use expanding-window validation inside the training period for tuning (Bergmeir and Benedí, 2012 discuss cross-validation for time series). Random shuffling is prohibited.
3. Fit baselines first: persistence (last value) and seasonal naive (value 12 months earlier). A model is only worth reporting if it is compared with these.
4. Train Random Forest (Breiman, 2001) and XGBoost (Chen and Guestrin, 2016) with fixed seeds; tune on validation data only.
5. Evaluate once on the test period with MAE, RMSE and R², and report them per station and per district together with the baseline scores.

**Station versus district prediction.** Station-level prediction is the primary task because the target is measured at wells. A district series made from whichever stations report in a month changes composition over time, so district prediction is allowed only on a fixed station panel and is secondary. Stations with short or fragmented records (for example most CGWB 2021–2025 stations, which have a median of six observations) are not modelled.

**Limitations to state in every result.** Performance on past test periods does not guarantee future accuracy; results may not generalise to stations outside the qualifying set; extreme depth values and unexplained anomalies may distort errors.

## 21. Explainable AI Requirements

SHAP (Lundberg and Lee, 2017) assigns each feature an additive contribution to a prediction. The tree-specific algorithm computes these exactly and efficiently for Random Forest and XGBoost (Lundberg et al., 2020), which is why SHAP is the primary technique.

The system shall provide: global importance (mean absolute SHAP value per feature); local explanations for a chosen prediction, including waterfall plots; dependence plots for selected features; and exportable explanation reports. Each explanation is checked for additivity (base value plus contributions equals the prediction within tolerance).

**Interpretation limits.** SHAP explains the fitted model, not the aquifer. Highly correlated features, such as overlapping rainfall windows, share credit in ways that depend on the model. A high rainfall contribution does not show that rainfall caused a groundwater change, and every explanation output carries this statement. Explanations are only produced for models that passed their baseline comparison.

## 22. Regional Water Stress Analysis

**Two separate things.** (A) Official groundwater resource assessment categories are produced by CGWB and state authorities from recharge and extraction estimates; AquaTrace does not reproduce them and no such classification is available in the nine files. (B) AquaTrace's own indicators are exploratory, project-defined and labelled `PROJECT-DEFINED` wherever shown. They must never be presented as official categories.

**Candidate inputs (PROPOSED).** Current depth percentile within the station's own history; DI-1 to DI-4 (Section 19); seasonal amplitude; rainfall departure once rainfall is acquired; and spatial context such as the fraction of neighbouring stations that are deepening.

**Composite score, if adopted.** For station or district $s$ and indicator $k$ with value $x$:
$$z_k(s) = \frac{x_k(s) - \min_s x_k}{\max_s x_k - \min_s x_k}, \qquad \mathrm{WSI}(s) = \sum_k w_k\, z_k(s), \qquad \sum_k w_k = 1$$

| Element | Decision |
| --- | --- |
| Normalisation | Min–max (or percentile rank) within the fixed study panel; stated with the panel definition |
| Weights | Equal weights as the default (ASSUMED); alternatives tested in a sensitivity analysis |
| Thresholds | Relative bands (for example terciles of the panel) described as relative, not absolute; no authoritative cut-off is invented |
| Validation | Rank stability under alternative weights and normalisations; agreement with independent information such as official assessments, if obtained (NOT AVAILABLE now); review by a hydrogeology expert |
| Limitations | Depends on station coverage; combines variables with different quality; weights are subjective; the score is a screening aid and not a classification of resource status |

## 23. API Requirements

All endpoints are PROPOSED requirements; none is implemented. Responses are JSON (GeoJSON for map layers) and use a common error body `{code, message, details}`. Pagination uses `limit` (default 100, maximum 1000) and `offset`.

| Method and path | Purpose | Request parameters | Response | Validation and errors |
| --- | --- | --- | --- | --- |
| `GET /api/districts` | List districts, optionally with geometry | `include_geometry` (bool) | List of district objects | 400 on bad boolean |
| `GET /api/datasets` | List registered datasets with provenance and status | `category`, `status` | Dataset records | 400 on unknown status |
| `GET /api/stations` | List stations | `district`, `network`, `bbox` | Station list or GeoJSON | 400 on malformed bbox; 404 on unknown district |
| `GET /api/groundwater` | Observations or monthly series | `station_id`, `district`, `from`, `to`, `frequency`, `include_flagged` | Series with flags and dataset IDs | 400 on invalid dates or `from` after `to`; 422 if no station or district given; 404 if station unknown |
| `GET /api/rainfall` | Rainfall series | `district` or `station_id`, `from`, `to`, `aggregation`, `product` | Series with product label | 404 with message when no rainfall source exists for the district |
| `GET /api/trends` | Trend results | `district`, `station_id`, `window`, `season` | Slope, test statistic, p-value, observation count | 422 if the station fails completeness rules (reason returned) |
| `GET /api/analysis` | Seasonal and indicator results | `district`, `indicator`, `from`, `to` | Indicator values with `PROJECT-DEFINED` label | 400 on unknown indicator |
| `POST /api/predictions` | Run or retrieve a prediction | JSON body: `station_id`, `model_id`, `target_date` | Prediction, model version, baseline value | 409 if suitability not approved; 404 if model unknown; 422 on invalid body |
| `GET /api/explanations` | SHAP output | `prediction_id` or `model_id` (global) | Feature contributions and non-causation notice | 404 if absent |
| `GET /api/reports` | List or download reports | `district`, `type`, `report_id`, `format` | Report metadata or file | 404 if unknown; 400 on unsupported format |

Authentication uses token-based access with the roles `viewer`, `analyst` and `administrator`; write-type operations (dataset loading, user management) are administrator-only and are outside the table because they are performed through UC-01 and UC-09.

## 24. User Interface Requirements

The PROPOSED Streamlit dashboard has eleven pages. Every chart shows its data source, period and a link to known limitations; missing data appear as gaps.

| # | Page | Controls and filters | Expected output |
| --- | --- | --- | --- |
| 1 | Home | None | Project summary, dataset status, station counts per district, limitation notice |
| 2 | Dataset overview | Category, status | Provenance table with VERIFIED / PENDING labels |
| 3 | Data quality | Dataset, district | Missing, duplicate and flagged-value counts; coordinate checks |
| 4 | District groundwater | District, network, date range, station | Depth series, distribution, station comparison, sign-convention note |
| 5 | Rainfall | District, product, aggregation | Rainfall series and cumulative totals; clear notice when no source exists |
| 6 | Trends and seasonality | Station panel, window, season | Sen's slope table, seasonal climatology, count of qualifying stations |
| 7 | Map | Layer (stations, districts, trend), date | Station map with district boundaries and popups showing station ID and data span |
| 8 | Prediction | Station, model, horizon | Observed vs predicted for the test period with baseline; uncertainty note |
| 9 | SHAP | Model or prediction | Global importance, waterfall and dependence plots with non-causation notice |
| 10 | Water stress | District, indicator set, weights | PROJECT-DEFINED indicator layers; sensitivity view |
| 11 | Reports | District, sections, format | PDF/CSV download listing dataset versions and limitations |

Usability requirements: filters persist between pages; each page loads from pre-aggregated tables; text is readable on a laptop display; and every numeric output can be exported as CSV.

## 25. Testing Requirements

### 25.1 Strategy

| Level | Scope | Approach |
| --- | --- | --- |
| Unit | Parsers, flagging rules, composite keys, aggregation, trend functions, feature builders | `pytest` with small fixtures taken from the inspected files |
| Integration | Pipeline stages and database loads | Run on a sample of each file; compare counts end to end |
| System | Complete flow from archive to report | Scripted run on all nine files |
| Dataset validation | Row counts, sentinel and duplicate detection against independent recounts | Reproduce the Section 13 figures with the pipeline |
| API | Every endpoint, valid and invalid input | HTTP tests against the OpenAPI schema |
| Database | Constraints, foreign keys, partitions, rollback | SQL tests with deliberately bad rows |
| Dashboard | Filters, charts, gaps, exports | Manual checklist plus automated UI smoke tests |
| Geospatial | Point-in-polygon, nearest-source assignment, coordinate validation | Known points checked against a reference |
| ML evaluation | Leakage, split order, reproducibility, metric correctness | Automated checks plus independent metric recomputation |
| Explainability | Additivity and reload consistency | SHAP values reconcile with predictions |
| Security | Authentication, roles, SQL injection, input limits | Negative tests and a checklist review |
| User acceptance | Supervisor and peers run defined tasks | Task list with sign-off |

### 25.2 Test cases

Actual results stay pending until tests are run; no test is recorded as passed in this SRS.

| ID | Module | Scenario | Input | Expected result | Actual | Status |
| --- | --- | --- | --- | --- | --- | --- |
| TC-01 | Acquisition | Hash an original file | G3 CSV | SHA-256 stored and equal to a recomputed hash | Pending | Not run |
| TC-02 | Acquisition | Re-import same file | G3 CSV twice | Second import rejected or deduplicated; counts unchanged | Pending | Not run |
| TC-03 | Validation | Missing mandatory column | G1 with depth column removed | File rejected, column named | Pending | Not run |
| TC-04 | Validation | Sentinel detection | G6 | 8,049 four-district rows with value 999 flagged (Section 13.3) | Pending | Not run |
| TC-05 | Validation | Corrupt station name | G5 | All 19,729 Erode rows with `#REF!` reported | Pending | Not run |
| TC-06 | Validation | District matching | IMD file | Four target districts matched; TIRUPATI and TIRUPATTUR not matched to Tiruppur | Pending | Not run |
| TC-07 | Processing | Composite key | G6 | 789 composite keys versus 200 names, as in Section 13.2 | Pending | Not run |
| TC-08 | Processing | No interpolation | Series with a 3-month gap | Gap remains; no synthetic rows | Pending | Not run |
| TC-09 | Processing | Rainfall aggregation | Known daily sample | Monthly sum equals hand calculation; incomplete month flagged | Pending | Not run |
| TC-10 | Geospatial | Coordinates outside bounds | Point at `(0, 0)` | Flagged invalid | Pending | Not run |
| TC-11 | Analysis | Sign convention | Depth rising 2 m to 5 m | Reported as 3 m deeper | Pending | Not run |
| TC-12 | Analysis | Trend test | Synthetic monotone series | Sen's slope equals the known slope | Pending | Not run |
| TC-13 | ML | Leakage | Feature builder | No feature uses data at or after the target date | Pending | Not run |
| TC-14 | ML | Chronological split | Any station | Max training date earlier than min test date | Pending | Not run |
| TC-15 | ML | Suitability gate | Station failing criteria | Training request refused with reasons | Pending | Not run |
| TC-16 | ML | Reproducibility | Same seed twice | Identical predictions | Pending | Not run |
| TC-17 | XAI | Additivity | Any explained prediction | Base value plus SHAP sum equals prediction within tolerance | Pending | Not run |
| TC-18 | API | Invalid date range | `from` later than `to` | 400 with message | Pending | Not run |
| TC-19 | API | Rainfall with no source | District without rainfall data | 404 with explanatory message | Pending | Not run |
| TC-20 | Database | Foreign key | Observation with unknown station | Insert rejected | Pending | Not run |
| TC-21 | Dashboard | Gaps displayed | Station with missing months | Line broken at gaps | Pending | Not run |
| TC-22 | Security | SQL injection | Quote characters in `district` | Parameterised query; no error or leak | Pending | Not run |
| TC-23 | Security | Role check | Analyst calls dataset load | 403 | Pending | Not run |
| TC-24 | Report | Limitation statement | Any report | Dataset versions and limitations listed | Pending | Not run |

## 26. System Constraints and Assumptions

| Area | Constraint or assumption | Status |
| --- | --- | --- |
| Dataset availability | The system can only analyse what portals publish and the project has downloaded; rainfall for the four districts is not yet in hand | VERIFIED |
| Station coverage | Uneven by district and decade; The Nilgiris has the fewest stations (51 in G1, 3 in telemetry) | VERIFIED |
| Missing observations | Gaps exist; completeness varies by station | VERIFIED |
| Sampling frequency | Monthly (G1, G2, G5, G6) versus four rounds a year (G3, G4); files labelled "quarterly" in G5 and G6 are monthly in practice | VERIFIED |
| Measurement consistency | Depth above well depth, negatives, sentinels, unresolved units | VERIFIED as present; cause PENDING VERIFICATION |
| District boundaries | Records appear labelled by present-day boundaries | ASSUMED |
| Spatial resolution | Gridded rainfall (about 0.25°) is coarse for hill terrain | ASSUMED, to be checked against product documentation |
| Computational limits | Single machine, student resources; current data fit comfortably | ASSUMED |
| Model generalisation | Models apply only to qualifying stations and similar conditions | ASSUMED |
| Portal availability and format changes | Portals may change, move or withdraw files; archived originals mitigate this | ASSUMED |
| Licensing | Terms of each dataset not yet recorded; redistribution of files is not assumed to be allowed | PENDING VERIFICATION |

AquaTrace's capabilities depend on the actual dataset coverage and quality; they cannot exceed what the verified data support.

## 27. Feasibility Study

| Type | Assessment |
| --- | --- |
| Technical | Feasible for the groundwater part: the data load and analyse on one machine and every proposed library is open source. Rainfall-dependent work is feasible only once a rainfall source is added; gridded IMD data require handling large binary or NetCDF files, which is within Python's scope but must be tested. |
| Operational | Feasible: a single developer can operate a containerised stack for demonstration. The system needs periodic manual data refresh because there is no live feed. |
| Economic | Feasible with open-source software and public data; no cost estimate is given because none is supported by evidence. Hardware is a student laptop or a modest server; the only possible cost is hosting if the project is deployed beyond the institution. |
| Schedule | Feasible if rainfall acquisition and station reconciliation start immediately; the chief schedule risk is the data work, not the application work. The plan below is an ASSUMED 20-week plan to be matched to the institution's calendar. |

## 28. Project Schedule

The schedule follows the research order set by the project: data acquisition and validation first, a suitability gate at the end of week 10, and machine learning only afterwards. Weeks are relative to the start of the implementation phase; no calendar dates are asserted.

- **Literature review:** W1–W3
- **Dataset acquisition:** W1–W4
- **Validation, provenance:** W3–W6
- **Database and ETL:** W5–W8
- **Geospatial integration:** W7–W9
- **Groundwater, rainfall:** W8–W10
- **Suitability gate:** W11
- **Machine learning:** W11–W14
- **SHAP explainability:** W13–W15
- **FastAPI and Streamlit:** W13–W18
- **Testing, final report:** W17–W20

## 29. Risk Analysis

| ID | Risk | Likelihood | Impact | Mitigation |
| --- | --- | --- | --- | --- |
| R-01 | No suitable rainfall source for the four districts is found, or only gridded data are available | Medium | High | Acquire IMD gridded and NASA POWER early; label products; fall back to groundwater-only models with baselines |
| R-02 | Station identities cannot be reconciled across files | Medium | High | Distance and name matching with a manual review log; analyse G1 alone if needed |
| R-03 | Unexplained anomalies (depth above well depth, negatives) distort results | High | Medium | Flag and exclude from targets; report counts; seek portal documentation |
| R-04 | Too few complete station series in The Nilgiris | High | Medium | Report with explicit counts; avoid strong claims; no pooling that hides it |
| R-05 | Models do not beat the baselines | Medium | Medium | Report honestly; the finding is still valid research output |
| R-06 | Portal files change or disappear | Low | Medium | Hashed, archived originals |
| R-07 | Licence terms restrict redistribution | Medium | Low | Record terms; do not redistribute raw files |
| R-08 | Schedule slips because of data work | Medium | High | Start rainfall acquisition in week 1; keep the application layer simple |
| R-09 | Misinterpretation of indicators as official classifications | Medium | High | `PROJECT-DEFINED` labels on every output; supervisor review |

## 30. Acceptance Criteria

| ID | Criterion | Related requirement |
| --- | --- | --- |
| AC-01 | All nine original files are archived with SHA-256 and registered with source records | FR-04, FR-05 |
| AC-02 | The Section 13 counts are reproduced by the pipeline | FR-06 to FR-14, TC-04 to TC-07 |
| AC-03 | A rainfall source covering the four districts is acquired and documented | RO-2 |
| AC-04 | No interpolated or synthetic observation exists in any analysis table | FR-19, TC-08 |
| AC-05 | Models are compared against baselines on a chronologically separated test period | FR-27 to FR-32 |
| AC-06 | Every explanation and indicator carries its non-causation or `PROJECT-DEFINED` label | FR-26, FR-37 |
| AC-07 | Dashboard pages 1–11 and the listed API endpoints work as specified | Sections 23 and 24 |
| AC-08 | All test cases in Section 25 are executed and results recorded | Section 25 |
| AC-09 | The final report states dataset limitations and does not claim real-time monitoring or guaranteed prediction | Sections 3 and 26 |

## 31. References

Entries below are cited from the author's knowledge of the published record and must each be re-checked against the publisher's page before submission. The literature review (Phase 1) has not yet been carried out; no groundwater-forecasting or rainfall–recharge studies are cited here, and none will be invented.

### 31.1 Literature references (IEEE style)

1. ISO/IEC/IEEE 29148:2018, *Systems and software engineering — Life cycle processes — Requirements engineering*, 2018, doi: `10.1109/IEEESTD.2018.8559686`.
2. IEEE Std 830-1998, *IEEE Recommended Practice for Software Requirements Specifications*, 1998 (superseded by [1]), doi: `10.1109/IEEESTD.1998.88286`.
3. S. M. Lundberg and S.-I. Lee, "A unified approach to interpreting model predictions," in *Proc. Adv. Neural Inf. Process. Syst. 30 (NIPS)*, 2017, pp. 4765–4774.
4. S. M. Lundberg *et al.*, "From local explanations to global understanding with explainable AI for trees," *Nature Mach. Intell.*, vol. 2, no. 1, pp. 56–67, 2020, doi: `10.1038/s42256-019-0138-9`.
5. L. Breiman, "Random forests," *Mach. Learn.*, vol. 45, no. 1, pp. 5–32, 2001, doi: `10.1023/A:1010933404324`.
6. T. Chen and C. Guestrin, "XGBoost: A scalable tree boosting system," in *Proc. 22nd ACM SIGKDD Int. Conf. Knowl. Discovery Data Mining*, 2016, pp. 785–794, doi: `10.1145/2939672.2939785`.
7. F. Pedregosa *et al.*, "Scikit-learn: Machine learning in Python," *J. Mach. Learn. Res.*, vol. 12, pp. 2825–2830, 2011.
8. H. B. Mann, "Nonparametric tests against trend," *Econometrica*, vol. 13, no. 3, pp. 245–259, 1945, doi: `10.2307/1907187`.
9. P. K. Sen, "Estimates of the regression coefficient based on Kendall's tau," *J. Amer. Statist. Assoc.*, vol. 63, no. 324, pp. 1379–1389, 1968, doi: `10.1080/01621459.1968.10480934`.
10. C. Bergmeir and J. M. Benedítez, "On the use of cross-validation for time series predictor evaluation," *Inf. Sci.*, vol. 191, pp. 192–213, 2012, doi: `10.1016/j.ins.2011.12.028`.
11. M. Rodell, I. Velicogna, and J. S. Famiglietti, "Satellite-based estimates of groundwater depletion in India," *Nature*, vol. 460, pp. 999–1002, 2009, doi: `10.1038/nature08238`.
12. D. S. Pai *et al.*, "Development of a new high spatial resolution (0.25° × 0.25°) long period (1901–2010) daily gridded rainfall data set over India and its comparison with existing data sets over the region," *MAUSAM*, vol. 65, no. 1, pp. 1–18, 2014.
13. H. Tao *et al.*, "Groundwater level prediction using machine learning models: A comprehensive review," *Neurocomputing*, vol. 489, pp. 271–308, 2022, doi: `10.1016/j.neucom.2022.03.014`.

Still to be located and reviewed (not yet cited): CGWB dynamic groundwater resource assessment reports and the groundwater estimation methodology; groundwater-level forecasting studies for hard-rock aquifers; rainfall–recharge relationship studies for peninsular India; geospatial machine-learning studies; explainable-AI studies in environmental modelling; IMD and NASA POWER technical documentation.

### 31.2 Dataset-source references

Only portal home pages are listed. Dataset pages and the actual download URLs are PENDING VERIFICATION and must be recorded in `dataset_sources` from the pages used to download each file.

| ID | Source | Home page | Used for |
| --- | --- | --- | --- |
| D-1 | Central Ground Water Board | `https://cgwb.gov.in` | G3, G4 (Agency field CGWB) |
| D-2 | National Water Informatics Centre | `https://nwic.gov.in` | Probable catalogue source of the CSV exports (PENDING VERIFICATION) |
| D-3 | India-WRIS | `https://indiawris.gov.in` | Probable source of exports, boundaries and layers (PENDING VERIFICATION) |
| D-4 | India Meteorological Department | `https://mausam.imd.gov.in` | R3; gridded rainfall (to acquire) |
| D-5 | NASA POWER | `https://power.larc.nasa.gov` | PRECTOTCORR precipitation (to acquire) |
| D-6 | ISRO Bhuvan | `https://bhuvan.nrsc.gov.in` | Optional geospatial layers |
| D-7 | Tamil Nadu Surface Water and Ground Water Department | NOT AVAILABLE (official URL not established) | G1, G2, G5, G6, R1, R2 (Agency field) |

## 32. Appendices

### Appendix A. Original file schemas (VERIFIED)

| Files | Columns |
| --- | --- |
| G1, G2 | `Station Code`, `Station Name`, `Agency`, `State`, `District`, `Tehsil`, `Village`, `Latitude`, `Longitude`, `Well Type`, `Well Use`, `Well Depth`, `Aquifer Type`, `MajorAquifer`, `Data Acquisition Time`, `Ground Water Level` |
| G3, G4, G5, G6 | `SlNo`, `Station`, `Agency`, `State LGD Code`, `State`, `District LGD Code`, `District`, `Tehsil`, `Block`, `Village`, `River`, `Basin`, `Tributary`, `Subtributary`, `SubSubtributary`, `Local River`, `Latitude`, `Longitude`, `RL_MSL`, `Data Acquisition Time`, `Groundwater Level Quarterly Manual (meter)` |
| R1, R2 | As G3–G6 without `RL_MSL`; final column `Manual Daily Rainfall (mm)` |
| R3 | `State`, `District`, `Date`, `DailyActual`, `Daily Normal`, `Daily Departure Per`, `Daily Category`, `Week Date`, `WeeklyActual`, `Weekly Normal`, `Weekly Departure Per`, `Weekly Category`, `Cumulative Date`, `Cumulative Actual`, `Cumulative Normal`, `Cumulative Departue Per`, `Cumulative Category`, `Monthly Date`, `MonthlyAcutual`, `Monthly Normal`, `Monthly Departure Per`, `Monthly Category` (names as published, including spelling errors) |

District LGD codes seen in G3–G6: Coimbatore `569`, Erode `573`, Nilgiris `587`, Tiruppur `634`.

### Appendix B. Traceability matrix

| Objective | Functional requirements | Test cases | Status |
| --- | --- | --- | --- |
| RO-1 Groundwater data | FR-01, FR-04, FR-05, FR-13 | TC-01, TC-02 | Data in hand |
| RO-2 Rainfall data | FR-02, FR-18 | TC-09 | Blocked on acquisition |
| RO-3 Integration | FR-15 to FR-20 | TC-07, TC-08, TC-10 | Pending design |
| RO-4 District variation | FR-21, FR-22, FR-38 | TC-21 | Supported |
| RO-5 Seasonal and long-term patterns | FR-23, FR-24 | TC-12 | Supported for qualifying stations |
| RO-6 Rainfall–groundwater | FR-18, FR-41 | TC-19 | Blocked on acquisition |
| RO-7 Depletion indicators | FR-25, FR-26 | TC-11 | Supported (groundwater-only) |
| RO-8 Prediction | FR-27 to FR-33 | TC-13 to TC-16 | Gated |
| RO-9 SHAP | FR-34 to FR-37 | TC-17 | Depends on RO-8 |
| SO-3 Dashboards | FR-38 to FR-45 | TC-21 | Proposed |
| SO-4 Reports | FR-44 | TC-24 | Proposed |
| SO-5 Provenance | FR-04, FR-05, FR-20, FR-45 | TC-01 | Proposed |
| SO-6 API | Section 23 | TC-18, TC-19, TC-22, TC-23 | Proposed |

### Appendix C. Open items for the supervisor

- Confirm the unit and datum of the G1 and G2 depth columns and the meaning of the well-depth field (depth to water greater than well depth in 6,485 G1 rows).
- Decide which rainfall source is primary for each district, and whether a hydrogeology expert will review the water stress indicators.
- Confirm completeness thresholds for the suitability gate (Section 20).
- Record source URLs, download dates and licences for all nine files.
- Decide how to reconcile G5 and G6 stations with G1 (distance threshold and name rules).
- Confirm the pre/post-monsoon meaning of CGWB rounds (January, May, August, November).

### Appendix D. How the file profile was produced

Each CSV was parsed in full with Python (Pandas), dates read as day-first, depth columns converted to numbers, and four-district records selected by exact `District` value. Duplicate keys used station identifier (or composite name and coordinates) plus timestamp. Cross-file overlap used coordinates rounded to four decimals and station-month means. These steps are repeatable and will be implemented as the validation module (FR-06 to FR-14).
