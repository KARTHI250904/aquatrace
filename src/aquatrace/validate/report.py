"""Report writers for Phase B validation outputs (FR-06..FR-14, Section 17.2).

Generates:
- ``data/validation/data_quality_reports.csv`` matching SRS Section 17.2 schema
- Per-file CSV and Markdown quality reports in ``data/validation/``
- ``docs/dataset_inventory.md`` comparing observed counts against SRS Section 13
  and ``data/dataset_registry.csv``.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

from aquatrace.validate.runner import (
    TARGET_DISTRICT_ORDER,
    ValidationResult,
    validate_all_raw,
)

QUALITY_REPORT_COLUMNS = [
    "dataset_code",
    "original_filename",
    "generated_at",
    "metric",
    "scope",
    "value",
    "detail",
]


def _format_header_name(name: str) -> str:
    """Escape embedded newlines so Markdown tables stay single-line."""
    return name.replace("\n", "\\n")


def _build_quality_rows(res: ValidationResult) -> list[dict[str, object]]:
    """Convert one ``ValidationResult`` into SRS Section 17.2 ``data_quality_reports`` rows."""
    rows: list[dict[str, object]] = []

    def add(metric: str, scope: str, value: int | float | None, detail: dict | None = None) -> None:
        rows.append(
            {
                "dataset_code": res.dataset_code,
                "original_filename": res.original_filename,
                "generated_at": res.generated_at,
                "metric": metric,
                "scope": scope,
                "value": value,
                "detail": json.dumps(detail, ensure_ascii=False) if detail else "",
            }
        )

    add("total_rows", "ALL", res.total_rows, {"registry_row_count": res.registry_row_count})
    add("target_district_rows", "FOUR_DISTRICTS", res.target_rows, res.target_district_counts)
    add("non_target_district_rows", "OUTSIDE_FOUR_DISTRICTS", res.non_target_rows, res.excluded_similar_district_counts)
    add("exact_duplicate_rows", "ALL", res.exact_duplicate_rows_all)
    add("exact_duplicate_rows", "FOUR_DISTRICTS", res.target_duplicates.exact_duplicate_rows)
    add("duplicate_key_rows", "FOUR_DISTRICTS", res.target_duplicates.duplicate_key_rows)
    add("identical_key_duplicates", "FOUR_DISTRICTS", res.target_duplicates.identical_key_duplicates)
    add("conflicting_key_duplicates", "FOUR_DISTRICTS", res.target_duplicates.conflicting_key_duplicates)
    add("bad_date_count", "ALL", res.bad_dates_all)
    add("bad_date_count", "FOUR_DISTRICTS", res.bad_dates_target)
    add("sentinel_999_count", "ALL", res.sentinel_999_all)
    add("sentinel_999_count", "FOUR_DISTRICTS", res.sentinel_999_target, res.sentinel_999_by_district)
    add("negative_value_count", "FOUR_DISTRICTS", res.negative_target)
    add("zero_value_count", "FOUR_DISTRICTS", res.zero_target)
    add("above_50m_count", "FOUR_DISTRICTS", res.above_50m_target)
    add("above_100m_count", "FOUR_DISTRICTS", res.above_100m_target)
    add("depth_gt_well_depth_count", "FOUR_DISTRICTS", res.depth_gt_well_depth_target)
    add("missing_well_depth_count", "FOUR_DISTRICTS", res.missing_well_depth_target)
    add("missing_coords_count", "ALL", res.missing_coords_all)
    add("missing_coords_count", "FOUR_DISTRICTS", res.missing_coords_target)
    add("outside_tn_bounds_count", "ALL", res.outside_tn_bounds_all)
    add("outside_tn_bounds_count", "FOUR_DISTRICTS", res.outside_tn_bounds_target)
    add("ref_error_station_count", "ALL", res.ref_error_all)
    add("ref_error_station_count", "Erode", res.ref_error_erode)
    add("stations_composite_key", "FOUR_DISTRICTS", res.target_stations_by_composite, res.target_stations_per_district_composite)
    add("stations_coord_key", "FOUR_DISTRICTS", res.target_stations_by_coords, res.target_stations_per_district_coords)
    add("stations_name_only", "FOUR_DISTRICTS", res.target_stations_by_name)
    for col, miss_all in res.missing_by_column_all.items():
        add(f"missing_col:{_format_header_name(col)}", "ALL", miss_all)
    for col, miss_t in res.missing_by_column_target.items():
        add(f"missing_col:{_format_header_name(col)}", "FOUR_DISTRICTS", miss_t)
    return rows


def write_per_file_reports(
    res: ValidationResult,
    out_dir: Path,
) -> tuple[Path, Path]:
    """Write per-file CSV and Markdown quality reports to ``out_dir``."""
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / f"{res.dataset_code}_quality.csv"
    md_path = out_dir / f"{res.dataset_code}_quality.md"

    qrows = _build_quality_rows(res)
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=QUALITY_REPORT_COLUMNS)
        writer.writeheader()
        writer.writerows(qrows)

    lines: list[str] = [
        f"# Quality Report — {res.dataset_code} (`{res.original_filename}`)",
        "",
        f"- **Validation status:** `VERIFIED` (counts computed by chunked parsing of `raw/{res.original_filename}`); unit status: `{res.unit_status}`",
        f"- **Category:** {res.category}",
        f"- **Generated at:** `{res.generated_at}`",
        f"- **SHA-256:** `{res.sha256}` (matches registry: `{res.registry_sha256_match}`)",
        f"- **File size:** `{res.file_size_bytes:,}` bytes",
        f"- **Rows (all / 4 districts / outside):** `{res.total_rows:,}` / `{res.target_rows:,}` / `{res.non_target_rows:,}` (registry: `{res.registry_row_count}`)",
        f"- **Declared unit:** `{res.declared_unit}` (`{res.unit_status}`)",
        f"- **Date range (all):** `{res.min_date_all}` to `{res.max_date_all}` (bad dates: `{res.bad_dates_all}`)",
        f"- **Date range (4 districts):** `{res.min_date_target}` to `{res.max_date_target}` (bad dates: `{res.bad_dates_target}`)",
        f"- **States ({len(res.state_counts)}):** {', '.join(f'{k}: {v:,}' for k, v in list(res.state_counts.items())[:10])}{' ...' if len(res.state_counts) > 10 else ''}",
        f"- **Distinct raw districts:** `{res.district_count_all}` | **4-district counts:** {res.target_district_counts}",
        f"- **Excluded similar districts (never matched to Tiruppur):** {res.excluded_similar_district_counts or 'none'}",
        "",
        "## Schema, Dtypes, and Missing Values",
        "",
        "| Column | Inferred dtype | Missing (all rows) | Missing (4 districts) |",
        "| --- | --- | ---: | ---: |",
    ]
    for col in res.columns:
        lines.append(
            f"| `{_format_header_name(col)}` | `{res.column_dtypes[col]}` | "
            f"{res.missing_by_column_all[col]:,} | {res.missing_by_column_target[col]:,} |"
        )

    lines.extend(
        [
            "",
            "## Quality Flags & Duplicates (4 Districts Unless Noted)",
            "",
            f"- **Exact duplicates (all rows / 4 districts):** `{res.exact_duplicate_rows_all:,}` / `{res.target_duplicates.exact_duplicate_rows:,}`",
            f"- **Key duplicates `(station_composite_key, timestamp)`:** `{res.target_duplicates.duplicate_key_rows:,}` extra rows (`{res.target_duplicates.identical_key_duplicates:,}` identical value, `{res.target_duplicates.conflicting_key_duplicates:,}` conflicting across `{res.target_duplicates.conflicting_key_groups}` keys)",
            f"- **Name-only key collisions:** `{res.name_only_key_collisions_target:,}` | **Composite keys with >1 district:** `{res.composite_keys_multi_district_count}`",
            f"- **Sentinel 999 (all / 4 districts):** `{res.sentinel_999_all:,}` / `{res.sentinel_999_target:,}` ({res.sentinel_999_by_district})",
            f"- **Negative / zero / >50 m / >100 m:** `{res.negative_target:,}` / `{res.zero_target:,}` / `{res.above_50m_target:,}` / `{res.above_100m_target:,}`",
            f"- **Depth > well depth / missing well depth:** `{res.depth_gt_well_depth_target:,}` / `{res.missing_well_depth_target:,}`",
            f"- **Missing coords (all / 4 districts):** `{res.missing_coords_all:,}` / `{res.missing_coords_target:,}` | **Outside TN bounds (all / 4 districts):** `{res.outside_tn_bounds_all:,}` / `{res.outside_tn_bounds_target:,}`",
            f"- **`#REF!` station names (all / 4 districts / Erode):** `{res.ref_error_all:,}` / `{res.ref_error_target:,}` / `{res.ref_error_erode:,}`",
            f"- **Stations (composite / coord-4dp / name-only):** `{res.target_stations_by_composite}` / `{res.target_stations_by_coords}` / `{res.target_stations_by_name}`",
            "",
        ]
    )

    if res.srs_comparisons:
        lines.extend(
            [
                "## Comparison With SRS Section 13",
                "",
                "| Metric | SRS Section 13 | Observed | Delta | Status |",
                "| --- | ---: | ---: | ---: | --- |",
            ]
        )
        for row in res.srs_comparisons:
            lines.append(
                f"| `{row['metric']}` | {row['srs_expected']:,} | {row['observed']:,} | "
                f"{row['delta']:+,} | `{row['status']}` |"
            )

    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return csv_path, md_path


def write_dataset_inventory(
    results: list[ValidationResult],
    inventory_path: Path = Path("docs/dataset_inventory.md"),
) -> None:
    """Write ``docs/dataset_inventory.md`` summarizing all 9 raw datasets and SRS diffs."""
    lines: list[str] = [
        "# AquaTrace — Dataset Inventory (Phase B Validation)",
        "",
        "Generated from chunked read-only scans of `raw/*.csv` (`VERIFIED` counts from raw files; "
        "undeclared units and missing portal provenance remain `PENDING VERIFICATION`). "
        "Groundwater depths are in metres below ground level (**larger = deeper**). "
        "Non-target districts are reported for completeness and never deleted.",
        "",
        "## 1. File-Level Summary & Registry Reconciliation",
        "",
        "| ID | Filename | Rows (All) | Registry Rows | SHA-256 Match | 4-District Rows | Unit | Unit Status |",
        "| --- | --- | ---: | ---: | --- | ---: | --- | --- |",
    ]
    for r in results:
        lines.append(
            f"| {r.dataset_code} | `{r.original_filename}` | {r.total_rows:,} | "
            f"{r.registry_row_count if r.registry_row_count is not None else 'N/A'} | "
            f"{r.registry_sha256_match} | {r.target_rows:,} | `{r.declared_unit}` | `{r.unit_status}` |"
        )

    lines.extend(
        [
            "",
            "## 2. Temporal, Geographic & Station Coverage (4 Study Districts)",
            "",
            "| ID | Observed Date Range (4 Districts) | Bad Dates (All) | States | District Breakdown (Coimbatore / Erode / Nilgiris / Tiruppur) | Stations (Composite / Coord / Name) |",
            "| --- | --- | ---: | ---: | --- | --- |",
        ]
    )
    for r in results:
        d_counts = " / ".join(str(r.target_district_counts[d]) for d in TARGET_DISTRICT_ORDER)
        drange = (
            f"{r.min_date_target[:10]} to {r.max_date_target[:10]}"
            if r.min_date_target and r.max_date_target
            else "None (0 target rows)"
        )
        lines.append(
            f"| {r.dataset_code} | {drange} | {r.bad_dates_all:,} | {len(r.state_counts)} | "
            f"{d_counts} | {r.target_stations_by_composite} / {r.target_stations_by_coords} / {r.target_stations_by_name} |"
        )

    lines.extend(
        [
            "",
            "## 3. Quality Flags Summary (4 Study Districts)",
            "",
            "| ID | Missing Target | Exact Dups | Conflicting Key Dups | Sentinel 999 | Negative | Zero | >50 m | >100 m | Depth > Well | Missing Coords | Out of TN Bounds | `#REF!` Station |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for r in results:
        val_col = "Ground Water Level"
        if r.dataset_code in {"G3", "G4", "G5", "G6"}:
            val_col = "Groundwater Level Quarterly Manual (meter)"
        elif r.dataset_code in {"R1", "R2"}:
            val_col = "Manual Daily Rainfall (mm)"
        elif r.dataset_code == "R3":
            val_col = "Daily Actual"
        miss_t = r.missing_by_column_target.get(val_col, 0)
        lines.append(
            f"| {r.dataset_code} | {miss_t:,} | {r.target_duplicates.exact_duplicate_rows:,} | "
            f"{r.target_duplicates.conflicting_key_duplicates:,} | {r.sentinel_999_target:,} | "
            f"{r.negative_target:,} | {r.zero_target:,} | {r.above_50m_target:,} | "
            f"{r.above_100m_target:,} | {r.depth_gt_well_depth_target:,} | "
            f"{r.missing_coords_target:,} | {r.outside_tn_bounds_target:,} | {r.ref_error_target:,} |"
        )

    lines.extend(
        [
            "",
            "## 4. Comparison Against `docs/SRS.md` Section 13",
            "",
            "| ID | Metric | SRS Section 13 | Observed | Delta | Status |",
            "| --- | --- | ---: | ---: | ---: | --- |",
        ]
    )
    for r in results:
        for comp in r.srs_comparisons:
            lines.append(
                f"| {r.dataset_code} | `{comp['metric']}` | {comp['srs_expected']:,} | "
                f"{comp['observed']:,} | {comp['delta']:+,} | `{comp['status']}` |"
            )

    lines.extend(
        [
            "",
            "## 5. Per-File Detailed Reports",
            "",
            "Detailed schema dtypes, column-level missing counts, and `data_quality_reports` rows are stored in `data/validation/` (`data_quality_reports.csv` and `<ID>_quality.csv` / `<ID>_quality.md`).",
            "",
        ]
    )
    inventory_path.parent.mkdir(parents=True, exist_ok=True)
    inventory_path.write_text("\n".join(lines), encoding="utf-8")


def write_all_validation_outputs(
    results: list[ValidationResult],
    validation_dir: Path = Path("data/validation"),
    inventory_path: Path = Path("docs/dataset_inventory.md"),
) -> Path:
    """Write consolidated ``data_quality_reports.csv``, per-file reports, and ``docs/dataset_inventory.md``."""
    validation_dir.mkdir(parents=True, exist_ok=True)
    all_rows: list[dict[str, object]] = []
    for res in results:
        write_per_file_reports(res, validation_dir)
        all_rows.extend(_build_quality_rows(res))

    consolidated_csv = validation_dir / "data_quality_reports.csv"
    with consolidated_csv.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=QUALITY_REPORT_COLUMNS)
        writer.writeheader()
        writer.writerows(all_rows)

    write_dataset_inventory(results, inventory_path=inventory_path)
    return consolidated_csv


def main() -> int:
    """Run Phase B validation across all 9 CSVs in ``raw/`` and write reports."""
    results = validate_all_raw()
    consolidated = write_all_validation_outputs(results)
    print(f"Validated {len(results)} raw datasets -> {consolidated} & docs/dataset_inventory.md")
    for res in results:
        mismatches = [c for c in res.srs_comparisons if c["status"] != "MATCH"]
        print(
            f"  [{res.dataset_code}] rows={res.total_rows:,} target={res.target_rows:,} "
            f"bad_dates={res.bad_dates_all} srs_mismatches={len(mismatches)}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
