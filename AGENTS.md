# AquaTrace

AquaTrace is a reproducible, provenance-aware analytics framework for studying historical groundwater-level behaviour, rainfall relationships, depletion indicators, and explainable groundwater-depth prediction in western Tamil Nadu. It is an MCA major project built around a read-only raw archive, a PostgreSQL/PostGIS database, Python processing/ML/SHAP pipelines, a FastAPI service, and a Streamlit + Plotly dashboard.

The study region covers four districts of western Tamil Nadu: **Coimbatore**, **Tiruppur**, **Erode**, and **The Nilgiris** (explicitly excluding distinct districts such as Tirupathur/Tirupattur and Tirupati). All groundwater depths are measured in metres below ground level (larger = deeper), and analyses use fixed station panels with explicit gaps rather than interpolated observations.

The full specification is in [docs/SRS.md](docs/SRS.md); read the relevant SRS sections before starting any task. Every task must follow the always-on workspace rules in [.agents/rules/research-integrity.md](.agents/rules/research-integrity.md) and [.agents/rules/engineering.md](.agents/rules/engineering.md).
