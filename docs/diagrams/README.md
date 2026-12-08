# AquaTrace diagrams (source of truth for the system design)

These are the original diagrams from the SRS (`docs/SRS.md`). Build from the pictures and the tables in the SRS, not from prose descriptions. Status of everything shown: PROPOSED (nothing is implemented yet).

| File | SRS figure | SRS section | What it defines |
|---|---|---|---|
| `01_system_architecture.svg/.png` | Figure 1 | 14.1 | Four layers, 14 modules, data direction |
| `02_technology_stack.svg/.png` | Figure 1a (supplementary, not in the 32-section SRS) | 14.2, 14.3 | Libraries per layer; PySpark optional |
| `03_deployment.svg/.png` | Figure 2 | 14.4 | Docker Compose containers and connections |
| `04_dfd_level0.svg/.png` | Figure 3 | 15.1 | Context diagram, external entities |
| `05_dfd_level1.svg/.png` | Figure 4 | 15.2 | Six processes, stores D1 (raw archive) and D2 (database) |
| `06_dfd_level2_process_2.svg/.png` | Figure 5 | 15.3 | Preprocess and integrate, steps 2.1-2.5 |
| `07_dfd_level2_process_4.svg/.png` | Figure 5a (supplementary, not in the 32-section SRS) | 15 (no 15.4) | Predict and explain, steps 4.1-4.5 |
| `08_use_cases.svg/.png` | Figure 6 | 16 | Actors and use cases UC-01 to UC-09 |
| `09_entity_relationship.svg/.png` | Figure 7 | 17 | All 13 tables with keys and relationships |
| `10_project_schedule.svg/.png` | Figure 8 | 28 | 20-week plan with the week 11 suitability gate |

## Editing
- `src/build_svg.py` (with `svgkit.py`) draws figures 1, 1a, 2, 6 and 8 as SVG; edit coordinates or labels and run `python build_svg.py`.
- `src/*.dot` are Graphviz sources for figures 3, 4, 5, 5a and 7; run `python build.py` (needs Graphviz `dot`). `build.py` skips the figures drawn by `build_svg.py`.
- PNGs of the hand-drawn figures can be regenerated with `cairosvg` (`pip install cairosvg`).
- If the SRS changes, change the diagram here in the same commit.

## Reading the DFDs
Rectangles = external entities; rounded boxes = processes; shaded bars = data stores. D1 is the read-only archive of original files; D2 is the PostgreSQL/PostGIS database. Every process reads and writes D2 rather than passing data directly to another process.
