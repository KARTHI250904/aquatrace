"""Staged groundwater table builder for the four study districts (Phase B2, PROPOSED).

Reads ``raw/*.csv`` groundwater files (G1-G6) in chunks without modifying ``raw/``,
normalises schemas and timestamps to ISO 8601, preserves ``raw_value_m`` and
``source_row`` lineage, converts invalid measurements (``999``, missing, negative)
to ``NaN`` in ``depth_bgl_m`` while retaining them in staging with quality flags,
and keeps review flags (zero, >50 m, >100 m, depth > well depth) without deletion.

All groundwater depths are in metres below ground level (larger = deeper).
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from aquatrace.ingest.chunked_csv import DEFAULT_CHUNK_SIZE, iter_raw_csv_chunks
from aquatrace.validate.checks import (
    EXCEL_ERROR_TOKENS,
    SENTINEL_DEPTH_VALUE,
    TN_LAT_MAX,
    TN_LAT_MIN,
    TN_LON_MAX,
    TN_LON_MIN,
    normalize_target_district,
    parse_dates_explicit,
)
from aquatrace.validate.schemas import DATASET_SPECS, DatasetSpec

# Quality bitmask flags aligned with SRS Section 17.1 (groundwater_observations)
FLAG_SENTINEL_999 = 1 << 0
FLAG_NEGATIVE = 1 << 1
FLAG_ZERO = 1 << 2
FLAG_ABOVE_50M = 1 << 3
FLAG_ABOVE_100M = 1 << 4
FLAG_EXACT_DUPLICATE = 1 << 5
FLAG_CONFLICTING_DUPLICATE = 1 << 6
FLAG_DEPTH_GT_WELL_DEPTH = 1 << 7
FLAG_CORRUPT_STATION = 1 << 8
FLAG_MISSING_COORDS = 1 << 9
FLAG_MISSING_DEPTH = 1 << 10
FLAG_BAD_DATE = 1 << 11
FLAG_OUTSIDE_TN_BOUNDS = 1 << 12

NETWORK_BY_DATASET: dict[str, str] = {
    "G1": "TN_SWGW_MANUAL",
    "G2": "TN_SWGW_TELEMETRY",
    "G3": "CGWB",
    "G4": "CGWB",
    "G5": "TN_SWGW_MANUAL",
    "G6": "TN_SWGW_MANUAL",
}

STAGED_COLUMNS: tuple[str, ...] = (
    "dataset_code",
    "source_row",
    "network",
    "station_code",
    "station_name_raw",
    "station_name_clean",
    "station_key",
    "coord_key_4dp",
    "district",
    "tehsil",
    "village",
    "latitude",
    "longitude",
    "well_type",
    "well_use",
    "well_depth_m",
    "aquifer_type",
    "major_aquifer",
    "observed_at",
    "raw_value_m",
    "depth_bgl_m",
    "unit_status",
    "is_sentinel_999",
    "is_negative_depth",
    "is_missing_depth",
    "is_corrupt_station",
    "is_zero_depth",
    "is_above_50m",
    "is_above_100m",
    "is_depth_gt_well_depth",
    "is_missing_coords",
    "is_outside_tn_bounds",
    "is_bad_date",
    "is_exact_duplicate",
    "is_conflicting_duplicate",
    "is_analysis_ready",
    "quality_flag",
)


@dataclass(frozen=True)
class StagingStats:
    """Summary metrics for a staged groundwater build run."""

    total_rows_scanned: int
    staged_rows: int
    analysis_ready_rows: int
    by_dataset: dict[str, dict[str, int]]
    by_district: dict[str, dict[str, int]]
    by_well_type: dict[str, dict[str, int]]


def clean_station_name(value: object) -> tuple[str, str | None, bool]:
    """Return ``(raw_text, cleaned_name_or_none, is_corrupt)`` for a station label.

    Spreadsheet errors such as ``#REF!`` and blank strings are flagged as corrupt
    and cleaned to ``None`` rather than treated as station names (FR-14).

    Args:
        value: Raw station name cell value.

    Returns:
        Tuple of raw string, cleaned station name (or ``None`` if corrupt), and
        boolean corrupt-station flag.
    """
    if value is None or pd.isna(value):
        return "", None, True
    raw_text = str(value).strip()
    if not raw_text or raw_text.upper() in EXCEL_ERROR_TOKENS:
        return raw_text, None, True
    return raw_text, raw_text, False


def compute_station_keys(
    names_raw: pd.Series,
    lats: pd.Series,
    lons: pd.Series,
) -> tuple[pd.Series, pd.Series]:
    """Build composite ``station_key`` and coordinate-only ``coord_key_4dp``.

    Uses latitude and longitude rounded to 4 decimal places. When the raw
    station name is corrupt (e.g. ``#REF!``), ``CORRUPT_NAME`` is used as the
    name prefix so coordinate identity remains explicit without trusting the
    error token.

    Args:
        names_raw: Raw station name Series.
        lats: Numeric latitude Series (degrees north).
        lons: Numeric longitude Series (degrees east).

    Returns:
        Tuple ``(station_key, coord_key_4dp)`` of string/nullable Series.
    """
    lat4 = lats.round(4)
    lon4 = lons.round(4)
    has_coords = lat4.notna() & lon4.notna()

    coord_key = pd.Series(pd.NA, index=names_raw.index, dtype="object")
    coord_key.loc[has_coords] = (
        lat4.loc[has_coords].map(lambda v: f"{v:.4f}")
        + "|"
        + lon4.loc[has_coords].map(lambda v: f"{v:.4f}")
    )

    cleaned_prefixes = names_raw.map(
        lambda v: clean_station_name(v)[1] or "CORRUPT_NAME"
    )
    station_key = pd.Series(index=names_raw.index, dtype="object")
    station_key.loc[has_coords] = cleaned_prefixes.loc[has_coords] + "|" + coord_key.loc[has_coords]
    station_key.loc[~has_coords] = cleaned_prefixes.loc[~has_coords] + "|MISSING_COORDS"
    return station_key, coord_key


def normalize_gw_chunk(
    chunk: pd.DataFrame,
    spec: DatasetSpec,
    start_row: int,
) -> pd.DataFrame:
    """Normalise one raw groundwater CSV chunk to staged four-district schema.

    Filters strictly to the four target districts (Coimbatore, Erode, Nilgiris,
    Tiruppur) for staging without touching ``raw/``. Invalid depths (``999``,
    missing, negative) become ``NaN`` in ``depth_bgl_m`` with ``raw_value_m``
    preserved; review flags (zero, >50 m, >100 m, depth > well depth) are
    retained without nullifying ``depth_bgl_m``.

    Args:
        chunk: Raw string dataframe chunk from ``iter_raw_csv_chunks``.
        spec: ``DatasetSpec`` for one of ``G1``..``G6``.
        start_row: 1-based data row index of the first row in ``chunk``.

    Returns:
        Dataframe conforming to ``STAGED_COLUMNS`` (empty if chunk has no rows
        in the four study districts).
    """
    if not spec.is_groundwater:
        raise ValueError(f"Expected groundwater spec, got {spec.dataset_code}")

    chunk = chunk.copy()
    chunk["_source_row"] = range(start_row, start_row + len(chunk))
    canonical_dist = chunk["District"].map(normalize_target_district)
    target_mask = canonical_dist.notna()
    if not target_mask.any():
        return pd.DataFrame(columns=list(STAGED_COLUMNS))

    sub = chunk.loc[target_mask].copy()
    sub_dist = canonical_dist.loc[target_mask]

    parsed_ts, is_bad_date = parse_dates_explicit(
        sub[spec.date_column],
        spec.explicit_date_formats,
    )
    observed_at = parsed_ts.dt.strftime("%Y-%m-%dT%H:%M:%S")

    raw_val = sub[spec.value_column].where(sub[spec.value_column].notna(), None)
    num_val = pd.to_numeric(sub[spec.value_column], errors="coerce")

    is_missing_depth = num_val.isna()
    is_sentinel = num_val == SENTINEL_DEPTH_VALUE
    is_negative = num_val < 0
    is_zero = num_val == 0
    is_above_50 = (num_val > 50) & (~is_sentinel)
    is_above_100 = (num_val > 100) & (~is_sentinel)

    # Cleaned depth_bgl_m (metres bgl, larger = deeper): invalid values become NaN
    cleaned_depth = num_val.where(~(is_missing_depth | is_sentinel | is_negative))

    lats = pd.to_numeric(sub[spec.lat_column], errors="coerce") if spec.lat_column else pd.Series(float("nan"), index=sub.index)
    lons = pd.to_numeric(sub[spec.lon_column], errors="coerce") if spec.lon_column else pd.Series(float("nan"), index=sub.index)
    is_missing_coords = lats.isna() | lons.isna()
    is_outside_bounds = (
        (~is_missing_coords)
        & ((lats < TN_LAT_MIN) | (lats > TN_LAT_MAX) | (lons < TN_LON_MIN) | (lons > TN_LON_MAX))
    )

    station_col = spec.station_column or "Station"
    parsed_names = sub[station_col].map(clean_station_name)
    station_raw = parsed_names.map(lambda x: x[0])
    station_clean = parsed_names.map(lambda x: x[1])
    is_corrupt_station = parsed_names.map(lambda x: x[2])

    station_key, coord_key = compute_station_keys(sub[station_col], lats, lons)

    if spec.well_depth_column and spec.well_depth_column in sub.columns:
        well_depth = pd.to_numeric(sub[spec.well_depth_column], errors="coerce")
        is_depth_gt_well = (
            num_val.notna() & well_depth.notna() & (~is_sentinel) & (num_val > well_depth)
        )
    else:
        well_depth = pd.Series(float("nan"), index=sub.index)
        is_depth_gt_well = pd.Series(False, index=sub.index)

    def _opt_col(col_name: str) -> pd.Series:
        if col_name in sub.columns:
            return sub[col_name]
        return pd.Series(pd.NA, index=sub.index, dtype="object")

    unit_status = (
        "VERIFIED (metre)"
        if spec.unit_status == "VERIFIED"
        else "PENDING VERIFICATION (ASSUMED metre bgl)"
    )

    out = pd.DataFrame(
        {
            "dataset_code": spec.dataset_code,
            "source_row": sub["_source_row"].astype("int64"),
            "network": NETWORK_BY_DATASET[spec.dataset_code],
            "station_code": _opt_col(spec.station_code_column) if spec.station_code_column else pd.Series(pd.NA, index=sub.index, dtype="object"),
            "station_name_raw": station_raw,
            "station_name_clean": station_clean,
            "station_key": station_key,
            "coord_key_4dp": coord_key,
            "district": sub_dist,
            "tehsil": _opt_col("Tehsil"),
            "village": _opt_col("Village"),
            "latitude": lats,
            "longitude": lons,
            "well_type": _opt_col("Well Type"),
            "well_use": _opt_col("Well Use"),
            "well_depth_m": well_depth,
            "aquifer_type": _opt_col("Aquifer Type"),
            "major_aquifer": _opt_col("Major Aquifer"),
            "observed_at": observed_at,
            "raw_value_m": raw_val,
            "depth_bgl_m": cleaned_depth,
            "unit_status": unit_status,
            "is_sentinel_999": is_sentinel.astype(bool),
            "is_negative_depth": is_negative.astype(bool),
            "is_missing_depth": is_missing_depth.astype(bool),
            "is_corrupt_station": is_corrupt_station.astype(bool),
            "is_zero_depth": is_zero.astype(bool),
            "is_above_50m": is_above_50.astype(bool),
            "is_above_100m": is_above_100.astype(bool),
            "is_depth_gt_well_depth": is_depth_gt_well.astype(bool),
            "is_missing_coords": is_missing_coords.astype(bool),
            "is_outside_tn_bounds": is_outside_bounds.astype(bool),
            "is_bad_date": is_bad_date.astype(bool),
            "is_exact_duplicate": False,
            "is_conflicting_duplicate": False,
            "is_analysis_ready": False,
            "quality_flag": 0,
        }
    )
    return out[list(STAGED_COLUMNS)]


def mark_duplicates_and_flags(df: pd.DataFrame) -> pd.DataFrame:
    """Flag exact duplicates, conflicting key duplicates, and bitmask flags.

    Never deletes rows. Conflicting ``(dataset_code, station_key, observed_at)``
    duplicates are flagged across all colliding rows and excluded from
    ``is_analysis_ready`` (Section 18.2). Exact duplicates mark the extra copy
    while keeping the first occurrence analysis-ready if otherwise valid.

    Args:
        df: Staged dataframe for one or more datasets.

    Returns:
        Copy of ``df`` with duplicate flags, ``is_analysis_ready``, and
        ``quality_flag`` integer bitmask populated.
    """
    if df.empty:
        return df.copy()

    out = df.copy()
    exact_cols = [
        "dataset_code",
        "station_key",
        "observed_at",
        "raw_value_m",
    ]
    out["is_exact_duplicate"] = out.duplicated(subset=exact_cols, keep="first")

    key_cols = ["dataset_code", "station_key", "observed_at"]
    valid_key = out[key_cols].notna().all(axis=1)
    sub = out.loc[valid_key]
    if not sub.empty:
        dup_mask = sub.duplicated(subset=key_cols, keep=False)
        if dup_mask.any():
            dup_sub = sub.loc[dup_mask]
            n_vals = dup_sub.groupby(key_cols, dropna=False)["raw_value_m"].transform("nunique", dropna=False)
            conflict_idx = dup_sub.index[n_vals > 1]
            out.loc[conflict_idx, "is_conflicting_duplicate"] = True

    invalid_for_analysis = (
        out["is_sentinel_999"]
        | out["is_negative_depth"]
        | out["is_missing_depth"]
        | out["is_bad_date"]
        | out["is_exact_duplicate"]
        | out["is_conflicting_duplicate"]
    )
    out["is_analysis_ready"] = ~invalid_for_analysis

    mask = pd.Series(0, index=out.index, dtype="int64")
    flag_map = (
        ("is_sentinel_999", FLAG_SENTINEL_999),
        ("is_negative_depth", FLAG_NEGATIVE),
        ("is_zero_depth", FLAG_ZERO),
        ("is_above_50m", FLAG_ABOVE_50M),
        ("is_above_100m", FLAG_ABOVE_100M),
        ("is_exact_duplicate", FLAG_EXACT_DUPLICATE),
        ("is_conflicting_duplicate", FLAG_CONFLICTING_DUPLICATE),
        ("is_depth_gt_well_depth", FLAG_DEPTH_GT_WELL_DEPTH),
        ("is_corrupt_station", FLAG_CORRUPT_STATION),
        ("is_missing_coords", FLAG_MISSING_COORDS),
        ("is_missing_depth", FLAG_MISSING_DEPTH),
        ("is_bad_date", FLAG_BAD_DATE),
        ("is_outside_tn_bounds", FLAG_OUTSIDE_TN_BOUNDS),
    )
    for col, bit in flag_map:
        mask = mask.where(~out[col], mask | bit)
    out["quality_flag"] = mask
    return out


def summarize_staged_table(df: pd.DataFrame, total_rows_scanned: int = 0) -> StagingStats:
    """Compute verified summary counts from a staged groundwater dataframe."""
    by_dataset: dict[str, dict[str, int]] = {}
    for code, grp in df.groupby("dataset_code", sort=True):
        by_dataset[str(code)] = {
            "staged_rows": int(len(grp)),
            "analysis_ready_rows": int(grp["is_analysis_ready"].sum()),
            "sentinel_999": int(grp["is_sentinel_999"].sum()),
            "negative_depth": int(grp["is_negative_depth"].sum()),
            "missing_depth": int(grp["is_missing_depth"].sum()),
            "corrupt_station": int(grp["is_corrupt_station"].sum()),
            "zero_depth": int(grp["is_zero_depth"].sum()),
            "above_50m": int(grp["is_above_50m"].sum()),
            "above_100m": int(grp["is_above_100m"].sum()),
            "depth_gt_well_depth": int(grp["is_depth_gt_well_depth"].sum()),
            "exact_duplicate": int(grp["is_exact_duplicate"].sum()),
            "conflicting_duplicate": int(grp["is_conflicting_duplicate"].sum()),
            "missing_coords": int(grp["is_missing_coords"].sum()),
        }

    by_district: dict[str, dict[str, int]] = {}
    for dist, grp in df.groupby("district", sort=True):
        by_district[str(dist)] = {
            "staged_rows": int(len(grp)),
            "analysis_ready_rows": int(grp["is_analysis_ready"].sum()),
            "distinct_station_keys": int(grp["station_key"].nunique()),
            "distinct_coord_keys": int(grp["coord_key_4dp"].dropna().nunique()),
        }

    wt_series = df["well_type"].fillna("UNSPECIFIED (G3-G6)").astype(str).str.strip()
    wt_series = wt_series.replace("", "UNSPECIFIED (G3-G6)")
    by_well_type: dict[str, dict[str, int]] = {}
    for wtype, grp in df.groupby(wt_series, sort=True):
        by_well_type[str(wtype)] = {
            "staged_rows": int(len(grp)),
            "analysis_ready_rows": int(grp["is_analysis_ready"].sum()),
            "distinct_station_keys": int(grp["station_key"].nunique()),
        }

    return StagingStats(
        total_rows_scanned=total_rows_scanned,
        staged_rows=int(len(df)),
        analysis_ready_rows=int(df["is_analysis_ready"].sum()),
        by_dataset=by_dataset,
        by_district=by_district,
        by_well_type=by_well_type,
    )


def build_staged_groundwater_table(
    raw_dir: Path = Path("raw"),
    output_csv: Path = Path("data/staging/groundwater_4districts.csv"),
    summary_json: Path = Path("data/staging/groundwater_staging_summary.json"),
    chunk_size: int = DEFAULT_CHUNK_SIZE,
) -> StagingStats:
    """Build the four-district staged groundwater CSV from ``raw/`` G1-G6 files.

    Reads each groundwater CSV in chunks (``raw/`` is never modified), flags
    invalid and review anomalies without deletions, writes staged rows to
    ``output_csv``, and writes ``summary_json``.

    Args:
        raw_dir: Directory containing read-only original CSV files.
        output_csv: Destination staged CSV path under ``data/staging/``.
        summary_json: Destination JSON path for verified staging counts.
        chunk_size: Streaming chunk size in rows.

    Returns:
        ``StagingStats`` summarizing staged and analysis-ready counts.
    """
    gw_specs = sorted(
        (spec for spec in DATASET_SPECS.values() if spec.is_groundwater),
        key=lambda s: s.dataset_code,
    )

    total_scanned = 0
    staged_parts: list[pd.DataFrame] = []

    for spec in gw_specs:
        csv_path = raw_dir / spec.original_filename
        if not csv_path.exists():
            raise FileNotFoundError(f"Expected groundwater CSV not found: {csv_path}")

        dataset_chunks: list[pd.DataFrame] = []
        for start_row, chunk in iter_raw_csv_chunks(csv_path, chunk_size=chunk_size):
            total_scanned += len(chunk)
            norm = normalize_gw_chunk(chunk, spec=spec, start_row=start_row)
            if not norm.empty:
                dataset_chunks.append(norm)

        if dataset_chunks:
            ds_df = pd.concat(dataset_chunks, ignore_index=True)
            ds_flagged = mark_duplicates_and_flags(ds_df)
            staged_parts.append(ds_flagged)

    full_staged = (
        pd.concat(staged_parts, ignore_index=True)
        if staged_parts
        else pd.DataFrame(columns=list(STAGED_COLUMNS))
    )

    output_csv.parent.mkdir(parents=True, exist_ok=True)
    full_staged.to_csv(output_csv, index=False)

    stats = summarize_staged_table(full_staged, total_rows_scanned=total_scanned)
    summary_json.parent.mkdir(parents=True, exist_ok=True)
    summary_json.write_text(
        json.dumps(
            {
                "total_rows_scanned": stats.total_rows_scanned,
                "staged_rows": stats.staged_rows,
                "analysis_ready_rows": stats.analysis_ready_rows,
                "by_dataset": stats.by_dataset,
                "by_district": stats.by_district,
                "by_well_type": stats.by_well_type,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    return stats


def main() -> int:
    """CLI entry point to build the staged groundwater table."""
    stats = build_staged_groundwater_table()
    print(
        f"Staged {stats.staged_rows:,} four-district groundwater rows "
        f"(from {stats.total_rows_scanned:,} scanned); "
        f"analysis_ready={stats.analysis_ready_rows:,}"
    )
    for code, counts in stats.by_dataset.items():
        print(f"  [{code}] {counts}")
    print(f"  Well types: {stats.by_well_type}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
