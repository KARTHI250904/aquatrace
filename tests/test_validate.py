"""Fixture-based tests for chunked CSV reading and Phase B validation (TC-03..TC-07, TC-10)."""

from __future__ import annotations

import csv
from pathlib import Path

import pandas as pd
import pytest

from aquatrace.ingest.chunked_csv import iter_raw_csv_chunks, read_csv_header
from aquatrace.validate.checks import (
    build_composite_station_keys,
    classify_key_duplicates,
    detect_corrupt_station_names,
    flag_target_districts,
    flag_validation_issues,
    normalize_target_district,
    parse_dates_explicit,
    validate_coordinates,
)
from aquatrace.validate.report import write_all_validation_outputs
from aquatrace.validate.runner import MissingMandatoryColumnError, validate_csv_file
from aquatrace.validate.schemas import (
    DATASET_SPECS,
    G1_G2_COLUMNS,
    G3_G6_COLUMNS,
    check_mandatory_columns,
)


def test_iter_raw_csv_chunks_preserves_strings_and_row_offsets(tmp_path: Path) -> None:
    """Chunked reader yields exact 1-based offsets and keeps strings uncoerced."""
    csv_path = tmp_path / "sample.csv"
    csv_path.write_text(
        "Station,Code,Val\n#REF!,001,999\nS2,002,5.50\nS3,003,\n",
        encoding="utf-8",
    )
    assert read_csv_header(csv_path) == ["Station", "Code", "Val"]

    chunks = list(iter_raw_csv_chunks(csv_path, chunk_size=2))
    assert len(chunks) == 2
    assert chunks[0][0] == 1
    assert len(chunks[0][1]) == 2
    assert chunks[0][1].iloc[0]["Station"] == "#REF!"
    assert chunks[0][1].iloc[0]["Code"] == "001"
    assert chunks[1][0] == 3
    assert len(chunks[1][1]) == 1

    with pytest.raises(ValueError, match="chunk_size"):
        list(iter_raw_csv_chunks(csv_path, chunk_size=0))


def test_tc03_missing_mandatory_column_rejected(tmp_path: Path) -> None:
    """TC-03 / FR-06: File lacking depth column fails check and names missing column."""
    g1_spec = DATASET_SPECS["ground_water_level_man_tamilnadu_sf_1970_2026.csv"]
    cols_without_depth = [c for c in G1_G2_COLUMNS if c != "Ground Water Level"]

    res = check_mandatory_columns(cols_without_depth, g1_spec)
    assert not res.passed
    assert res.missing_mandatory == ("Ground Water Level",)

    bad_csv = tmp_path / "missing_depth.csv"
    bad_csv.write_text(",".join(cols_without_depth) + "\n", encoding="utf-8")
    with pytest.raises(MissingMandatoryColumnError) as exc_info:
        validate_csv_file(bad_csv, g1_spec, strict_columns=True)
    assert "Ground Water Level" in str(exc_info.value)


def test_fr07_explicit_dayfirst_date_parsing_rejects_bad_formats() -> None:
    """FR-07: Explicit day-first parsing never flips day/month and flags invalid strings."""
    s = pd.Series(["05-01-2020 06:00", "2020-01-05", "not-a-date", None, ""])
    parsed, bad = parse_dates_explicit(s, ("%d-%m-%Y %H:%M",))

    assert parsed.iloc[0] == pd.Timestamp("2020-01-05 06:00:00")
    assert pd.isna(parsed.iloc[1])
    assert bool(bad.iloc[0]) is False
    assert bool(bad.iloc[1]) is True
    assert bool(bad.iloc[2]) is True
    assert bool(bad.iloc[3]) is False
    assert bool(bad.iloc[4]) is False


def test_tc06_district_matching_excludes_tirupati_and_tirupattur() -> None:
    """TC-06 / FR-16: Four study districts match; Tirupati and Tirupattur do not."""
    raw_districts = pd.Series(
        [
            "COIMBATORE",
            "Erode",
            "NILGIRI",
            "The Nilgiris",
            "TIRUPPUR",
            "TIRUPATI",
            "TIRUPATTUR",
            "Tirupathur",
            "Madurai",
        ]
    )
    assert normalize_target_district("NILGIRI") == "Nilgiris"
    assert normalize_target_district("TIRUPATTUR") is None
    assert normalize_target_district("TIRUPATI") is None

    flags = flag_target_districts(raw_districts)
    assert flags.tolist() == [True, True, True, True, True, False, False, False, False]


def test_tc05_and_tc07_corrupt_station_and_composite_key() -> None:
    """TC-05 / TC-07: #REF! flagged; composite key distinguishes same-name stations."""
    names = pd.Series(["#REF!", "WellA", "WellA", "WellB"])
    lats = pd.Series(["11.34101", "11.01234", "11.02349", None])
    lons = pd.Series(["77.71721", "76.95581", "76.99991", None])

    is_ref, is_corrupt = detect_corrupt_station_names(names)
    assert is_ref.tolist() == [True, False, False, False]
    assert is_corrupt.tolist() == [True, False, False, False]

    keys = build_composite_station_keys(names, lats, lons)
    assert keys.iloc[0] == "#REF!|11.3410|77.7172"
    assert keys.iloc[1] == "WellA|11.0123|76.9558"
    assert keys.iloc[2] == "WellA|11.0235|76.9999"
    assert keys.iloc[1] != keys.iloc[2]
    assert keys.iloc[3] == "WellB|MISSING_COORDS"


def test_tc10_coordinate_validation_flags_zero_zero() -> None:
    """TC-10 / FR-12: (0, 0) is flagged outside Tamil Nadu bounds; missing flagged separately."""
    lats = pd.Series(["0", "11.0168", None])
    lons = pd.Series(["0", "76.9558", "77.0"])
    missing, outside = validate_coordinates(lats, lons)
    assert missing.tolist() == [False, False, True]
    assert outside.tolist() == [True, False, False]


def test_tc04_flags_sentinels_anomalies_and_duplicates_without_row_loss(tmp_path: Path) -> None:
    """TC-04 / FR-10 / FR-11: Sentinels (999), #REF!, and duplicates flagged; 0 rows deleted."""
    g6_spec = DATASET_SPECS["gwl_manual_quarterly_tamil-nadu-sw-gw_tn_1991_2020.csv"]
    rows = [
        # Valid Coimbatore row
        ["1", "S1", "SWGW", "33", "Tamil Nadu", "569", "Coimbatore", "T", "B", "V",
         "R", "Ba", "Tr", "Su", "Ssu", "LR", "11.0000", "77.0000", "", "01-01-2010 00:00", "12.5"],
        # Sentinel 999 in Erode with #REF! station name
        ["2", "#REF!", "SWGW", "33", "Tamil Nadu", "573", "Erode", "T", "B", "V",
         "R", "Ba", "Tr", "Su", "Ssu", "LR", "11.3000", "77.7000", "", "01-02-2010 00:00", "999"],
        # Exact duplicate of row 1
        ["1", "S1", "SWGW", "33", "Tamil Nadu", "569", "Coimbatore", "T", "B", "V",
         "R", "Ba", "Tr", "Su", "Ssu", "LR", "11.0000", "77.0000", "", "01-01-2010 00:00", "12.5"],
        # Conflicting duplicate for S1 on 01-01-2010
        ["3", "S1", "SWGW", "33", "Tamil Nadu", "569", "Coimbatore", "T", "B", "V",
         "R", "Ba", "Tr", "Su", "Ssu", "LR", "11.0000", "77.0000", "", "01-01-2010 00:00", "15.0"],
        # Non-target district Madurai (retained in reporting, not deleted)
        ["4", "S_MDU", "SWGW", "33", "Tamil Nadu", "580", "Madurai", "T", "B", "V",
         "R", "Ba", "Tr", "Su", "Ssu", "LR", "9.9252", "78.1198", "", "01-03-2010 00:00", "-1.2"],
    ]
    df = pd.DataFrame(rows, columns=list(G3_G6_COLUMNS))
    flagged = flag_validation_issues(df, g6_spec)

    assert len(flagged) == 5
    assert int(flagged["is_sentinel_999"].sum()) == 1
    assert flagged.loc[1, g6_spec.value_column] == "999"  # original value untouched
    assert int(flagged["is_ref_error_station"].sum()) == 1
    assert int(flagged["is_negative_value"].sum()) == 1
    assert int(flagged["is_target_district"].sum()) == 4

    t_only = flagged[flagged["is_target_district"]]
    dups = classify_key_duplicates(
        t_only,
        key_cols=("station_composite_key", "parsed_observed_at"),
        value_col="numeric_value",
        raw_columns=list(G3_G6_COLUMNS),
    )
    assert dups.exact_duplicate_rows == 1
    assert dups.duplicate_key_rows == 2
    assert dups.conflicting_key_groups == 1

    # End-to-end fixture file validation & report generation
    csv_path = tmp_path / "gwl_manual_quarterly_tamil-nadu-sw-gw_tn_1991_2020.csv"
    df.to_csv(csv_path, index=False)
    val_res = validate_csv_file(csv_path, g6_spec, chunk_size=2)
    assert val_res.total_rows == 5
    assert val_res.target_rows == 4
    assert val_res.non_target_rows == 1
    assert val_res.sentinel_999_target == 1
    assert val_res.ref_error_erode == 1
    assert val_res.declared_unit == "metre (header)"
    assert val_res.unit_status == "VERIFIED"

    out_dir = tmp_path / "validation"
    inv_path = tmp_path / "dataset_inventory.md"
    consolidated = write_all_validation_outputs(
        [val_res], validation_dir=out_dir, inventory_path=inv_path
    )
    assert consolidated.exists()
    assert (out_dir / "G6_quality.csv").exists()
    assert (out_dir / "G6_quality.md").exists()
    assert inv_path.exists()
    with consolidated.open("r", encoding="utf-8", newline="") as handle:
        qrows = list(csv.DictReader(handle))
    assert any(r["metric"] == "sentinel_999_count" and r["value"] == "1" for r in qrows)
