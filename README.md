Primary demonstration: docker compose up on your laptop (database, API, dashboard).

# AquaTrace

An integrated, provenance-aware analytics and explainable machine learning framework for groundwater depletion analysis and regional water stress prediction across four western Tamil Nadu districts (**Coimbatore**, **Tiruppur**, **Erode**, and **The Nilgiris**).

> **Research Integrity Notice**: Groundwater depth is measured in metres below ground level (**larger = deeper**). Raw CSVs in `raw/` are read-only and never edited. Every output carries its status (`VERIFIED`, `PROPOSED`, `ASSUMED`, or `PENDING VERIFICATION`), and project-defined indicators carry the `PROJECT-DEFINED` label.

## Repository Structure

```text
AquaTrace/
  raw/                 # Original CSVs, read-only, never edited (git-ignored)
  data/                # Staging, dataset_registry.csv, and Parquet outputs (git-ignored)
  docs/                # SRS.md, dataset_inventory.md, dataset_audit.md, decisions.md
  sql/                 # PostgreSQL + PostGIS schema and migrations
  src/aquatrace/       # ingest, validate, preprocess, geo, analysis, ml, xai, db, api, dashboard
  tests/               # pytest unit and integration tests
  .agents/rules/       # Always-on research integrity and engineering rules
  .agents/workflows/   # Repeatable slash commands (/validate-dataset, /add-endpoint, etc.)
  docker-compose.yml
  pyproject.toml
  README.md
```

## Setup

1. Create and activate a Python 3.11+ virtual environment, then install dependencies:
   ```powershell
   pip install -e .
   ```
2. Copy `.env.example` to `.env` and fill in local PostgreSQL credentials.
3. Place the nine original CSV files read-only inside `raw/` and run the archive registry:
   ```powershell
   python -m aquatrace.ingest.archive
   ```
4. Complete `source_url`, `download_date`, and `licence` in `data/dataset_registry.csv` (FR-04).
5. Start PostgreSQL + PostGIS (and API/dashboard services when built):
   ```powershell
   docker compose up -d
   ```
6. Run the test suite:
   ```powershell
   pytest
   ```
