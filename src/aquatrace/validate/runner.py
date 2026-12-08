"""Chunked validation runner for raw CSV files (FR-06..FR-14, NFR-02).

Reads ``raw/*.csv`` in chunks without modifying any file in ``raw/``, verifies
mandatory columns, runs non-destructive quality checks, and reconciles counts
against ``data/dataset_registry.csv`` and ``docs/SRS.md`` Section 13.
"""

from __future__ import annotations

import csv
import json
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from aquatrace.ingest.archive import compute_sha256, list_raw_csvs
from aquatrace.ingest.chunked_csv import DEFAULT_CHUNK_SIZE, iter_raw_csv_chunks, read_csv_header
from aquatrace.validate.checks import (
    DuplicateSummary,
    classify_key_duplicates,
    flag_validation_issues,
    normalize_target_district,
)
from aquatrace.validate.schemas import (
    DATASET_SPECS,
    ColumnCheckResult,
    DatasetSpec,
    check_mandatory_columns,
)

EXCLUDED_SIMILAR_DISTRICTS: tuple[str, ...] = ("tirupati", "tirupattur", "tirupathur")
TARGET_DISTRICT_ORDER: tuple[str, ...] = ("Coimbatore", "Erode", "Nilgiris", "Tiruppur")

# Reference counts from docs/SRS.md Section 13.1-13.3 for automated comparison
SRS_SECTION13_EXPECTED: dict[str, dict[str, int]] = {
    "G1": {
        "total_rows": 1_303_242,
        "target_rows": 206_883,
        "target_stations": 653,
        "missing_depth": 0,
        "negative": 127,
        "zero": 815,
        "above_50m": 366,
        "above_100m": 36,
        "depth_gt_well_depth": 6_485,
        "missing_well_depth": 613,
    },
    "G2": {
        "total_rows": 310_254,
        "target_rows": 25_749,
        "target_stations": 115,
        "missing_depth": 0,
        "negative": 8,
        "zero": 18,
        "above_50m": 1_214,
        "above_100m": 168,
    },
    "G3": {
        "total_rows": 64_744,
        "target_rows": 10_144,
        "target_stations": 206,
        "missing_depth": 0,
        "negative": 14,
        "zero": 2,
        "above_50m": 86,
    },
    "G4": {
        "total_rows": 12_379,
        "target_rows": 2_216,
        "target_stations": 335,
        "missing_depth": 2,
        "above_100m": 1,
    },
    "G5": {
        "total_rows": 175_788,
        "target_rows": 32_426,
        "target_stations_composite": 215,
        "target_stations_name": 59,
        "missing_depth": 0,
        "sentinel_999": 49,
        "ref_error_erode": 19_729,
        "missing_coords": 264,
    },
    "G6": {
        "total_rows": 917_463,
        "target_rows": 139_635,
        "target_stations_composite": 789,
        "target_stations_name": 200,
        "missing_depth": 0,
        "sentinel_999": 8_049,
        "above_100m": 208,
        "negative": 27,
        "zero": 841,
        "missing_coords": 1_183,
    },
    "R1": {
        "total_rows": 10_547,
        "target_rows": 0,
        "missing_value": 0,
    },
    "R2": {
        "total_rows": 24_306,
        "target_rows": 0,
        "missing_value": 0,
    },
    "R3": {
        "total_rows": 75_655,
        "tamil_nadu_rows": 3_791,
        "target_rows": 416,
        "missing_value": 0,
    },
}


class MissingMandatoryColumnError(ValueError):
    """Raised when a raw CSV lacks one or more mandatory schema columns (FR-06, TC-03)."""

    def __init__(self, filename: str, missing_columns: tuple[str, ...]) -> None:
        self.filename = filename
        self.missing_columns = missing_columns
        cols = ", ".join(missing_columns)
        super().__init__(f"{filename} missing mandatory column(s): {cols}")


@dataclass
class _ColumnTypeTracker:
    """Track observed value types across streamed string chunks for one column."""

    non_null_count: int = 0
    all_int: bool = True
    all_float: bool = True
    all_date: bool = False

    def update(self, series: pd.Series, is_date_col: bool = False) -> None:
        """Update type inference with non-null values from a chunk."""
        non_null = series.dropna()
        non_null = non_null[non_null.astype(str).str.strip() != ""]
        if non_null.empty:
            return
        self.non_null_count += len(non_null)
        if is_date_col:
            self.all_date = True
            self.all_int = False
            self.all_float = False
            return
        if self.all_float:
            num = pd.to_numeric(non_null, errors="coerce")
            if num.isna().any():
                self.all_float = False
                self.all_int = False
            elif self.all_int:
                if not (num % 1 == 0).all():
                    self.all_int = False

    def inferred_dtype(self) -> str:
        """Return inferred dtype label from accumulated observations."""
        if self.non_null_count == 0:
            return "empty (all null)"
        if self.all_date:
            return "datetime_str"
        if self.all_int:
            return "int64 (from str)"
        if self.all_float:
            return "float64 (from str)"
        return "string"


@dataclass
class ValidationResult:
    """Complete validation and profiling report for a single raw CSV file."""

    dataset_code: str
    original_filename: str
    category: str
    sha256: str
    file_size_bytes: int
    generated_at: str
    column_check: ColumnCheckResult
    columns: list[str]
    column_dtypes: dict[str, str]
    declared_unit: str
    unit_status: str
    total_rows: int = 0
    target_rows: int = 0
    non_target_rows: int = 0
    exact_duplicate_rows_all: int = 0
    missing_by_column_all: dict[str, int] = field(default_factory=dict)
    missing_by_column_target: dict[str, int] = field(default_factory=dict)
    state_counts: dict[str, int] = field(default_factory=dict)
    district_count_all: int = 0
    target_district_counts: dict[str, int] = field(default_factory=dict)
    excluded_similar_district_counts: dict[str, int] = field(default_factory=dict)
    bad_dates_all: int = 0
    bad_dates_target: int = 0
    min_date_all: str | None = None
    max_date_all: str | None = None
    min_date_target: str | None = None
    max_date_target: str | None = None
    sentinel_999_all: int = 0
    sentinel_999_target: int = 0
    sentinel_999_by_district: dict[str, int] = field(default_factory=dict)
    negative_target: int = 0
    zero_target: int = 0
    above_50m_target: int = 0
    above_100m_target: int = 0
    depth_gt_well_depth_target: int = 0
    missing_well_depth_target: int = 0
    missing_coords_all: int = 0
    missing_coords_target: int = 0
    outside_tn_bounds_all: int = 0
    outside_tn_bounds_target: int = 0
    ref_error_all: int = 0
    ref_error_target: int = 0
    ref_error_erode: int = 0
    corrupt_station_target: int = 0
    target_stations_by_name: int = 0
    target_stations_by_composite: int = 0
    target_stations_by_coords: int = 0
    target_stations_per_district_composite: dict[str, int] = field(default_factory=dict)
    target_stations_per_district_coords: dict[str, int] = field(default_factory=dict)
    target_duplicates: DuplicateSummary = field(
        default_factory=lambda: DuplicateSummary(0, 0, 0, 0, 0, 0)
    )
    name_only_key_collisions_target: int = 0
    composite_keys_multi_district_count: int = 0
    registry_row_count: int | None = None
    registry_sha256_match: bool | None = None
    srs_comparisons: list[dict[str, object]] = field(default_factory=list)


def _load_registry_map(registry_path: Path) -> dict[str, dict[str, str]]:
    """Load ``data/dataset_registry.csv`` keyed by ``original_filename``."""
    if not registry_path.exists():
        return {}
    with registry_path.open("r", encoding="utf-8", newline="") as handle:
        return {
            row["original_filename"]: row
            for row in csv.DictReader(handle)
            if row.get("original_filename")
        }


def _build_srs_comparisons(result: ValidationResult) -> list[dict[str, object]]:
    """Compare observed metrics against SRS Section 13 expected counts."""
    expected = SRS_SECTION13_EXPECTED.get(result.dataset_code, {})
    if not expected:
        return []

    observed_map: dict[str, int] = {
        "total_rows": result.total_rows,
        "target_rows": result.target_rows,
        "target_stations": result.target_stations_by_composite,
        "target_stations_composite": result.target_stations_by_composite,
        "target_stations_name": result.target_stations_by_name,
        "missing_depth": result.missing_by_column_target.get(
            DATASET_SPECS[result.original_filename].value_column, 0
        ),
        "missing_value": result.missing_by_column_target.get(
            DATASET_SPECS[result.original_filename].value_column, 0
        ),
        "negative": result.negative_target,
        "zero": result.zero_target,
        "above_50m": result.above_50m_target,
        "above_100m": result.above_100m_target,
        "depth_gt_well_depth": result.depth_gt_well_depth_target,
        "missing_well_depth": result.missing_well_depth_target,
        "sentinel_999": result.sentinel_999_target,
        "ref_error_erode": result.ref_error_erode,
        "missing_coords": result.missing_coords_target,
        "tamil_nadu_rows": result.state_counts.get("TAMIL NADU", 0)
        + result.state_counts.get("Tamil Nadu", 0),
    }

    rows: list[dict[str, object]] = []
    for metric, srs_val in expected.items():
        obs_val = observed_map.get(metric)
        status = "MATCH" if obs_val == srs_val else "MISMATCH"
        rows.append(
            {
                "metric": metric,
                "srs_expected": srs_val,
                "observed": obs_val,
                "delta": (obs_val - srs_val) if obs_val is not None else None,
                "status": status,
            }
        )
    return rows


def validate_csv_file(
    csv_path: Path,
    spec: DatasetSpec,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    registry_row: dict[str, str] | None = None,
    strict_columns: bool = True,
) -> ValidationResult:
    """Validate a single raw CSV file in streaming chunks without modifying ``csv_path``.

    Args:
        csv_path: Path to the raw CSV file.
        spec: Schema and unit specification for this dataset.
        chunk_size: Number of rows per streaming chunk.
        registry_row: Optional row from ``data/dataset_registry.csv`` for cross-check.
        strict_columns: If True, raise ``MissingMandatoryColumnError`` when any
            mandatory column is absent (FR-06, TC-03).

    Returns:
        Populated ``ValidationResult`` containing counts, flags summary, dtypes,
        registry cross-check, and SRS Section 13 comparison rows.
    """
    columns = read_csv_header(csv_path)
    col_check = check_mandatory_columns(columns, spec)
    if strict_columns and not col_check.passed:
        raise MissingMandatoryColumnError(csv_path.name, col_check.missing_mandatory)

    sha256_hex = compute_sha256(csv_path)
    size_bytes = csv_path.stat().st_size
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    result = ValidationResult(
        dataset_code=spec.dataset_code,
        original_filename=csv_path.name,
        category=spec.category,
        sha256=sha256_hex,
        file_size_bytes=size_bytes,
        generated_at=generated_at,
        column_check=col_check,
        columns=columns,
        column_dtypes={},
        declared_unit=spec.declared_unit,
        unit_status=spec.unit_status,
        missing_by_column_all={c: 0 for c in columns},
        missing_by_column_target={c: 0 for c in columns},
        target_district_counts={d: 0 for d in TARGET_DISTRICT_ORDER},
        sentinel_999_by_district={d: 0 for d in TARGET_DISTRICT_ORDER},
    )

    if registry_row is not None:
        reg_rows = registry_row.get("row_count")
        result.registry_row_count = int(reg_rows) if reg_rows and reg_rows.isdigit() else None
        result.registry_sha256_match = registry_row.get("sha256") == sha256_hex

    type_trackers = {c: _ColumnTypeTracker() for c in columns}
    state_counter: Counter[str] = Counter()
    all_districts: set[str] = set()
    similar_counter: Counter[str] = Counter()
    seen_row_hashes: set[int] = set()
    target_key_frames: list[pd.DataFrame] = []

    min_ts_all: pd.Timestamp | None = None
    max_ts_all: pd.Timestamp | None = None
    min_ts_target: pd.Timestamp | None = None
    max_ts_target: pd.Timestamp | None = None

    for _, chunk in iter_raw_csv_chunks(csv_path, chunk_size=chunk_size):
        result.total_rows += len(chunk)

        for col in columns:
            result.missing_by_column_all[col] += int(chunk[col].isna().sum())
            type_trackers[col].update(chunk[col], is_date_col=(col == spec.date_column))

        row_hashes = pd.util.hash_pandas_object(chunk, index=False)
        for h in row_hashes.tolist():
            if h in seen_row_hashes:
                result.exact_duplicate_rows_all += 1
            else:
                seen_row_hashes.add(h)

        state_vals = chunk["State"].dropna().astype(str).str.strip()
        state_counter.update(state_vals.tolist())

        dist_vals = chunk["District"].dropna().astype(str).str.strip()
        all_districts.update(dist_vals.tolist())
        dist_lower = dist_vals.str.lower()
        for sim in EXCLUDED_SIMILAR_DISTRICTS:
            cnt = int((dist_lower == sim).sum())
            if cnt:
                similar_counter[sim] += cnt

        flagged = flag_validation_issues(chunk, spec)

        valid_ts_all = flagged["parsed_observed_at"].dropna()
        if not valid_ts_all.empty:
            c_min, c_max = valid_ts_all.min(), valid_ts_all.max()
            min_ts_all = c_min if min_ts_all is None or c_min < min_ts_all else min_ts_all
            max_ts_all = c_max if max_ts_all is None or c_max > max_ts_all else max_ts_all

        result.bad_dates_all += int(flagged["is_bad_date"].sum())
        result.sentinel_999_all += int(flagged["is_sentinel_999"].sum())
        result.missing_coords_all += int(flagged["is_missing_coords"].sum())
        result.outside_tn_bounds_all += int(flagged["is_outside_tn_bounds"].sum())
        result.ref_error_all += int(flagged["is_ref_error_station"].sum())

        target_mask = flagged["is_target_district"]
        if not target_mask.any():
            continue

        t_chunk = chunk.loc[target_mask]
        t_flagged = flagged.loc[target_mask].copy()
        t_flagged["canonical_district"] = t_chunk["District"].map(normalize_target_district)
        t_flagged["raw_row_hash"] = row_hashes.loc[target_mask].values

        result.target_rows += len(t_flagged)
        for col in columns:
            result.missing_by_column_target[col] += int(t_chunk[col].isna().sum())

        for dist_name, count in t_flagged["canonical_district"].value_counts().items():
            if dist_name in result.target_district_counts:
                result.target_district_counts[dist_name] += int(count)

        valid_ts_t = t_flagged["parsed_observed_at"].dropna()
        if not valid_ts_t.empty:
            c_min, c_max = valid_ts_t.min(), valid_ts_t.max()
            min_ts_target = c_min if min_ts_target is None or c_min < min_ts_target else min_ts_target
            max_ts_target = c_max if max_ts_target is None or c_max > max_ts_target else max_ts_target

        result.bad_dates_target += int(t_flagged["is_bad_date"].sum())
        result.sentinel_999_target += int(t_flagged["is_sentinel_999"].sum())
        for dist_name, cnt in (
            t_flagged.loc[t_flagged["is_sentinel_999"], "canonical_district"]
            .value_counts()
            .items()
        ):
            if dist_name in result.sentinel_999_by_district:
                result.sentinel_999_by_district[dist_name] += int(cnt)

        result.negative_target += int(t_flagged["is_negative_value"].sum())
        result.zero_target += int(t_flagged["is_zero_value"].sum())
        result.above_50m_target += int(t_flagged["is_above_50m"].sum())
        result.above_100m_target += int(t_flagged["is_above_100m"].sum())
        result.depth_gt_well_depth_target += int(t_flagged["is_depth_gt_well_depth"].sum())
        result.missing_well_depth_target += int(t_flagged["is_missing_well_depth"].sum())
        result.missing_coords_target += int(t_flagged["is_missing_coords"].sum())
        result.outside_tn_bounds_target += int(t_flagged["is_outside_tn_bounds"].sum())
        result.ref_error_target += int(t_flagged["is_ref_error_station"].sum())
        result.ref_error_erode += int(
            (t_flagged["is_ref_error_station"] & (t_flagged["canonical_district"] == "Erode")).sum()
        )
        result.corrupt_station_target += int(t_flagged["is_corrupt_station_name"].sum())

        keep_cols = [
            "raw_row_hash",
            "canonical_district",
            "station_composite_key",
            "parsed_observed_at",
            "numeric_value",
        ]
        if spec.station_column:
            t_flagged["station_name_raw"] = t_chunk[spec.station_column].fillna("").str.strip()
            keep_cols.append("station_name_raw")
        if spec.lat_column and spec.lon_column:
            lat4 = pd.to_numeric(t_chunk[spec.lat_column], errors="coerce").round(4)
            lon4 = pd.to_numeric(t_chunk[spec.lon_column], errors="coerce").round(4)
            t_flagged["coord_key"] = pd.Series(index=t_flagged.index, dtype="object")
            has_c = lat4.notna() & lon4.notna()
            t_flagged.loc[has_c, "coord_key"] = (
                lat4.loc[has_c].map(lambda v: f"{v:.4f}")
                + "|"
                + lon4.loc[has_c].map(lambda v: f"{v:.4f}")
            )
            keep_cols.append("coord_key")

        target_key_frames.append(t_flagged[keep_cols])

    result.non_target_rows = result.total_rows - result.target_rows
    result.column_dtypes = {c: type_trackers[c].inferred_dtype() for c in columns}
    result.state_counts = dict(sorted(state_counter.items()))
    result.district_count_all = len(all_districts)
    result.excluded_similar_district_counts = dict(sorted(similar_counter.items()))
    result.min_date_all = min_ts_all.isoformat() if min_ts_all is not None else None
    result.max_date_all = max_ts_all.isoformat() if max_ts_all is not None else None
    result.min_date_target = min_ts_target.isoformat() if min_ts_target is not None else None
    result.max_date_target = max_ts_target.isoformat() if max_ts_target is not None else None

    if target_key_frames:
        all_t = pd.concat(target_key_frames, ignore_index=True)
        result.target_duplicates = classify_key_duplicates(
            all_t,
            key_cols=("station_composite_key", "parsed_observed_at"),
            value_col="numeric_value",
            raw_columns=("raw_row_hash",),
        )
        result.target_stations_by_composite = int(all_t["station_composite_key"].nunique(dropna=True))
        if "station_name_raw" in all_t.columns:
            non_empty_names = all_t.loc[all_t["station_name_raw"] != "", "station_name_raw"]
            result.target_stations_by_name = int(non_empty_names.nunique())
            result.name_only_key_collisions_target = int(
                all_t.duplicated(subset=["station_name_raw", "parsed_observed_at"], keep="first").sum()
            )
        if "coord_key" in all_t.columns:
            result.target_stations_by_coords = int(all_t["coord_key"].dropna().nunique())
            for dist_name in TARGET_DISTRICT_ORDER:
                sub_d = all_t[all_t["canonical_district"] == dist_name]
                result.target_stations_per_district_composite[dist_name] = int(
                    sub_d["station_composite_key"].nunique(dropna=True)
                )
                result.target_stations_per_district_coords[dist_name] = int(
                    sub_d["coord_key"].dropna().nunique()
                )
        multi_dist = all_t.groupby("station_composite_key")["canonical_district"].nunique()
        result.composite_keys_multi_district_count = int((multi_dist > 1).sum())

    result.srs_comparisons = _build_srs_comparisons(result)
    return result


def validate_all_raw(
    raw_dir: Path = Path("raw"),
    registry_path: Path = Path("data/dataset_registry.csv"),
    chunk_size: int = DEFAULT_CHUNK_SIZE,
) -> list[ValidationResult]:
    """Validate every known CSV inside ``raw_dir`` in deterministic dataset order."""
    registry = _load_registry_map(registry_path)
    csv_map = {p.name: p for p in list_raw_csvs(raw_dir)}

    ordered_specs = sorted(DATASET_SPECS.values(), key=lambda s: s.dataset_code)
    results: list[ValidationResult] = []
    for spec in ordered_specs:
        csv_path = csv_map.get(spec.original_filename)
        if csv_path is None:
            raise FileNotFoundError(
                f"Expected raw dataset {spec.dataset_code} missing: {raw_dir / spec.original_filename}"
            )
        results.append(
            validate_csv_file(
                csv_path=csv_path,
                spec=spec,
                chunk_size=chunk_size,
                registry_row=registry.get(spec.original_filename),
                strict_columns=True,
            )
        )
    return results
