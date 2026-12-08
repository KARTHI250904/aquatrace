"""Non-destructive validation checks and flag builders (FR-07 to FR-14, Section 18.2).

Every function operates on copies or returns flag Series without deleting rows
or interpolating missing values. Groundwater depth values are in metres below
ground level (larger = deeper); rainfall values are in millimetres.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import pandas as pd

from aquatrace.validate.schemas import DatasetSpec

SENTINEL_DEPTH_VALUE = 999.0

# Tamil Nadu bounding box (degrees, EPSG:4326) covering all four study districts
# and observed Tamil Nadu stations (lat 8.08..13.92, lon 76.25..80.34).
TN_LAT_MIN = 8.0
TN_LAT_MAX = 14.0
TN_LON_MIN = 76.0
TN_LON_MAX = 80.5

EXCEL_ERROR_TOKENS: frozenset[str] = frozenset(
    {"#REF!", "#N/A", "#NAME?", "#VALUE!", "#DIV/0!", "#NUM!", "#NULL!"}
)

TARGET_DISTRICT_ALIASES: dict[str, str] = {
    "coimbatore": "Coimbatore",
    "erode": "Erode",
    "nilgiris": "Nilgiris",
    "nilgiri": "Nilgiris",
    "the nilgiris": "Nilgiris",
    "tiruppur": "Tiruppur",
}


@dataclass(frozen=True)
class DuplicateSummary:
    """Counts of exact and key-level duplicates (FR-10).

    Attributes:
        exact_duplicate_rows: Extra rows identical across all columns.
        duplicate_key_rows: Extra rows sharing ``(station_key, parsed_observed_at)``.
        identical_key_duplicates: Key collisions whose target value matches.
        conflicting_key_duplicates: Key collisions whose target values disagree.
        duplicate_key_groups: Distinct ``(station_key, parsed_observed_at)`` keys
            appearing more than once.
        conflicting_key_groups: Distinct keys with >1 unique target value.
    """

    exact_duplicate_rows: int
    duplicate_key_rows: int
    identical_key_duplicates: int
    conflicting_key_duplicates: int
    duplicate_key_groups: int
    conflicting_key_groups: int


def normalize_target_district(value: object) -> str | None:
    """Map a raw district string to one of the four study districts, or ``None``.

    Strictly excludes distinct districts such as ``Tirupathur``,
    ``Tirupattur``, and ``Tirupati`` (FR-16, TC-06).

    Args:
        value: Raw ``District`` field value.

    Returns:
        Canonical district name (``Coimbatore``, ``Erode``, ``Nilgiris``,
        ``Tiruppur``) or ``None`` if outside the four study districts.
    """
    if value is None or pd.isna(value):
        return None
    cleaned = " ".join(str(value).strip().lower().split())
    return TARGET_DISTRICT_ALIASES.get(cleaned)


def flag_target_districts(
    series: pd.Series,
    exact_only: bool = False,
) -> pd.Series:
    """Return a boolean Series marking rows inside the four target districts.

    Args:
        series: Series of raw ``District`` values.
        exact_only: If True, match only exact canonical spellings
            (``Coimbatore``, ``Erode``, ``Nilgiris``, ``Tiruppur``); if False,
            also match case variants and ``Nilgiri`` / ``The Nilgiris``.

    Returns:
        Boolean ``pd.Series`` aligned with ``series``.
    """
    if exact_only:
        exact_set = {"Coimbatore", "Erode", "Nilgiris", "Tiruppur"}
        return series.fillna("").astype(str).str.strip().isin(exact_set)
    return series.map(normalize_target_district).notna()


def parse_dates_explicit(
    series: pd.Series,
    formats: Sequence[str],
) -> tuple[pd.Series, pd.Series]:
    """Parse date strings using explicit formats only (no silent guessing, FR-07).

    Args:
        series: Raw date/timestamp string Series.
        formats: Ordered sequence of ``strptime`` format strings.

    Returns:
        Tuple ``(parsed_timestamps, bad_date_mask)`` where ``bad_date_mask`` is
        True for non-empty raw strings that fail every format in ``formats``.
    """
    stripped = series.map(lambda x: str(x).strip() if pd.notna(x) else None)
    non_empty = stripped.notna() & (stripped != "")

    parsed = pd.Series(pd.NaT, index=series.index, dtype="datetime64[ns]")
    remaining = non_empty.copy()

    for fmt in formats:
        if not remaining.any():
            break
        attempt = pd.to_datetime(stripped[remaining], format=fmt, errors="coerce")
        parsed.loc[remaining] = attempt
        remaining = non_empty & parsed.isna()

    bad_mask = non_empty & parsed.isna()
    return parsed, bad_mask


def detect_corrupt_station_names(series: pd.Series) -> tuple[pd.Series, pd.Series]:
    """Flag spreadsheet error tokens (e.g. ``#REF!``) and blank station names.

    Args:
        series: Raw station name Series.

    Returns:
        Tuple ``(is_ref_error, is_corrupt_or_missing)`` boolean Series.
    """
    text = series.fillna("").astype(str).str.strip()
    upper = text.str.upper()
    is_ref = upper == "#REF!"
    is_corrupt = (text == "") | upper.isin(EXCEL_ERROR_TOKENS)
    return is_ref, is_corrupt


def build_composite_station_keys(
    names: pd.Series,
    lats: pd.Series,
    lons: pd.Series,
) -> pd.Series:
    """Build composite station keys ``name|lat_4dp|lon_4dp`` (FR-17, TC-07).

    Latitude and longitude are rounded to 4 decimal places. Rows missing valid
    coordinates use ``MISSING_COORDS`` so they remain distinct from geocoded
    stations without losing rows.

    Args:
        names: Station name Series.
        lats: Numeric or string latitude Series (degrees).
        lons: Numeric or string longitude Series (degrees).

    Returns:
        String Series of composite station keys.
    """
    lat_num = pd.to_numeric(lats, errors="coerce").round(4)
    lon_num = pd.to_numeric(lons, errors="coerce").round(4)
    clean_name = names.fillna("").astype(str).str.strip()

    has_coords = lat_num.notna() & lon_num.notna()
    keys = pd.Series(index=names.index, dtype="object")
    keys.loc[has_coords] = (
        clean_name.loc[has_coords]
        + "|"
        + lat_num.loc[has_coords].map(lambda v: f"{v:.4f}")
        + "|"
        + lon_num.loc[has_coords].map(lambda v: f"{v:.4f}")
    )
    keys.loc[~has_coords] = clean_name.loc[~has_coords] + "|MISSING_COORDS"
    return keys


def validate_coordinates(
    lats: pd.Series,
    lons: pd.Series,
    lat_min: float = TN_LAT_MIN,
    lat_max: float = TN_LAT_MAX,
    lon_min: float = TN_LON_MIN,
    lon_max: float = TN_LON_MAX,
) -> tuple[pd.Series, pd.Series]:
    """Validate latitude/longitude presence and Tamil Nadu bounding box (FR-12, TC-10).

    Args:
        lats: Latitude Series (degrees north).
        lons: Longitude Series (degrees east).
        lat_min: Minimum valid latitude (degrees).
        lat_max: Maximum valid latitude (degrees).
        lon_min: Minimum valid longitude (degrees).
        lon_max: Maximum valid longitude (degrees).

    Returns:
        Tuple ``(is_missing_coords, is_outside_bounds)`` boolean Series.
    """
    lat_num = pd.to_numeric(lats, errors="coerce")
    lon_num = pd.to_numeric(lons, errors="coerce")
    missing = lat_num.isna() | lon_num.isna()
    in_bounds = (
        (~missing)
        & (lat_num >= lat_min)
        & (lat_num <= lat_max)
        & (lon_num >= lon_min)
        & (lon_num <= lon_max)
    )
    outside = (~missing) & (~in_bounds)
    return missing, outside


def flag_validation_issues(df: pd.DataFrame, spec: DatasetSpec) -> pd.DataFrame:
    """Add non-destructive validation flag columns to a dataframe copy (FR-07..FR-14).

    Never deletes rows or modifies raw columns. Depth values are interpreted in
    metres below ground level (larger = deeper); rainfall values in millimetres.

    Args:
        df: Raw chunk or dataframe read with ``dtype=str``.
        spec: ``DatasetSpec`` describing schema and explicit date formats.

    Returns:
        Copy of ``df`` with parsed timestamp, composite key (when station/coords
        exist), and boolean quality flag columns appended.
    """
    out = df.copy()
    out["is_target_district"] = flag_target_districts(out["District"])

    parsed_ts, bad_date = parse_dates_explicit(
        out[spec.date_column],
        spec.explicit_date_formats,
    )
    out["parsed_observed_at"] = parsed_ts
    out["is_bad_date"] = bad_date

    raw_val = out[spec.value_column]
    num_val = pd.to_numeric(raw_val, errors="coerce")
    out["numeric_value"] = num_val
    out["is_missing_value"] = num_val.isna()
    out["is_sentinel_999"] = num_val == SENTINEL_DEPTH_VALUE
    out["is_negative_value"] = num_val < 0
    out["is_zero_value"] = num_val == 0
    out["is_above_50m"] = (
        (num_val > 50) & (num_val != SENTINEL_DEPTH_VALUE)
        if spec.is_groundwater
        else pd.Series(False, index=out.index)
    )
    out["is_above_100m"] = (
        (num_val > 100) & (num_val != SENTINEL_DEPTH_VALUE)
        if spec.is_groundwater
        else pd.Series(False, index=out.index)
    )

    if spec.well_depth_column and spec.well_depth_column in out.columns:
        well_depth = pd.to_numeric(out[spec.well_depth_column], errors="coerce")
        out["is_missing_well_depth"] = well_depth.isna()
        out["is_depth_gt_well_depth"] = (
            num_val.notna()
            & well_depth.notna()
            & (num_val != SENTINEL_DEPTH_VALUE)
            & (num_val > well_depth)
        )
    else:
        out["is_missing_well_depth"] = pd.Series(False, index=out.index)
        out["is_depth_gt_well_depth"] = pd.Series(False, index=out.index)

    if spec.lat_column and spec.lon_column:
        missing_coords, outside_bounds = validate_coordinates(
            out[spec.lat_column],
            out[spec.lon_column],
        )
        out["is_missing_coords"] = missing_coords
        out["is_outside_tn_bounds"] = outside_bounds
    else:
        out["is_missing_coords"] = pd.Series(True, index=out.index)
        out["is_outside_tn_bounds"] = pd.Series(False, index=out.index)

    if spec.station_column:
        is_ref, is_corrupt = detect_corrupt_station_names(out[spec.station_column])
        out["is_ref_error_station"] = is_ref
        out["is_corrupt_station_name"] = is_corrupt
        if spec.lat_column and spec.lon_column:
            out["station_composite_key"] = build_composite_station_keys(
                out[spec.station_column],
                out[spec.lat_column],
                out[spec.lon_column],
            )
    else:
        out["is_ref_error_station"] = pd.Series(False, index=out.index)
        out["is_corrupt_station_name"] = pd.Series(False, index=out.index)
        out["station_composite_key"] = out["District"].fillna("").astype(str).str.strip()

    return out


def classify_key_duplicates(
    df: pd.DataFrame,
    key_cols: Sequence[str],
    value_col: str,
    raw_columns: Sequence[str] | None = None,
) -> DuplicateSummary:
    """Count exact row duplicates and identical vs conflicting key duplicates (FR-10).

    Args:
        df: Flagged dataframe containing ``key_cols`` and ``value_col``.
        key_cols: Columns defining the station-timestamp key.
        value_col: Numeric or raw value column to test for value agreement.
        raw_columns: Original raw columns used to check exact row duplicates;
            defaults to all columns in ``df``.

    Returns:
        ``DuplicateSummary`` separating exact, identical-key, and conflicting
        key duplicates without auto-resolving any row.
    """
    exact_cols = list(raw_columns) if raw_columns is not None else list(df.columns)
    exact_dup_rows = int(df.duplicated(subset=exact_cols, keep="first").sum())

    valid_keys = df[list(key_cols)].notna().all(axis=1)
    sub = df.loc[valid_keys]
    if sub.empty:
        return DuplicateSummary(exact_dup_rows, 0, 0, 0, 0, 0)

    key_dup_mask = sub.duplicated(subset=list(key_cols), keep="first")
    dup_key_rows = int(key_dup_mask.sum())
    if dup_key_rows == 0:
        return DuplicateSummary(exact_dup_rows, 0, 0, 0, 0, 0)

    dup_keys_df = sub.loc[sub.duplicated(subset=list(key_cols), keep=False)]
    grouped = dup_keys_df.groupby(list(key_cols), dropna=False)[value_col]
    n_unique_vals = grouped.nunique(dropna=False)
    group_sizes = grouped.size()

    conflicting_groups_mask = n_unique_vals > 1
    conflicting_groups = int(conflicting_groups_mask.sum())
    duplicate_groups = int(len(group_sizes))
    conflicting_extra_rows = int((group_sizes[conflicting_groups_mask] - 1).sum())
    identical_extra_rows = dup_key_rows - conflicting_extra_rows

    return DuplicateSummary(
        exact_duplicate_rows=exact_dup_rows,
        duplicate_key_rows=dup_key_rows,
        identical_key_duplicates=identical_extra_rows,
        conflicting_key_duplicates=conflicting_extra_rows,
        duplicate_key_groups=duplicate_groups,
        conflicting_key_groups=conflicting_groups,
    )
