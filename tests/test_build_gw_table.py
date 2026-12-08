"""Fixture tests for Phase B2 staged groundwater table builder."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from aquatrace.preprocess.build_gw_table import (
    FLAG_ABOVE_100M,
    FLAG_ABOVE_50M,
    FLAG_CONFLICTING_DUPLICATE,
    FLAG_CORRUPT_STATION,
    FLAG_DEPTH_GT_WELL_DEPTH,
    FLAG_EXACT_DUPLICATE,
    FLAG_MISSING_DEPTH,
    FLAG_NEGATIVE,
    FLAG_SENTINEL_999,
    FLAG_ZERO,
    build_staged_groundwater_table,
    clean_station_name,
    compute_station_keys,
    mark_duplicates_and_flags,
    normalize_gw_chunk,
)
from aquatrace.validate.schemas import DATASET_SPECS, G1_G2_COLUMNS, G3_G6_COLUMNS


def test_clean_station_name_flags_ref_and_blanks() -> None:
    """#REF! and blank labels are flagged corrupt and cleaned to None."""
    assert clean_station_name("#REF!") == ("#REF!", None, True)
    assert clean_station_name("   ") == ("", None, True)
    assert clean_station_name("Pollachi") == ("Pollachi", "Pollachi", False)


def test_compute_station_keys_uses_rounded_coords_and_corrupt_prefix() -> None:
    """Station keys round coordinates to 4 decimals and isolate #REF! names."""
    names = pd.Series(["#REF!", "WellA", "WellB"])
    lats = pd.Series([11.34104, 11.01684, float("nan")])
    lons = pd.Series([77.71726, 76.95584, float("nan")])

    skeys, ckeys = compute_station_keys(names, lats, lons)
    assert skeys.iloc[0] == "CORRUPT_NAME|11.3410|77.7173"
    assert ckeys.iloc[0] == "11.3410|77.7173"
    assert skeys.iloc[1] == "WellA|11.0168|76.9558"
    assert skeys.iloc[2] == "WellB|MISSING_COORDS"
    assert pd.isna(ckeys.iloc[2])


def test_normalize_and_flag_invalid_vs_review_values() -> None:
    """999, missing, and negative become NaN in depth_bgl_m; review flags stay numeric."""
    g1_spec = DATASET_SPECS["ground_water_level_man_tamilnadu_sf_1970_2026.csv"]
    rows = [
        # 1: Valid zero depth (review flag, stays 0.0 in depth_bgl_m)
        ["C1", "St1", "SW", "Tamil Nadu", "Coimbatore", "T", "V", "11.0", "77.0",
         "Dug Well", "Domestic", "15", "Hard Rock", "Gneiss", "01-01-2020 10:00:00", "0"],
        # 2: Negative depth (invalid -> NaN in depth_bgl_m, raw_value_m preserved)
        ["C2", "St2", "SW", "Tamil Nadu", "Coimbatore", "T", "V", "11.1", "77.1",
         "Bore Well", "Irrigation", "50", "Hard Rock", "Gneiss", "01-02-2020 10:00:00", "-1.5"],
        # 3: Depth > 100 m AND > Well Depth (review flags, stays 120.0 in depth_bgl_m)
        ["C3", "St3", "SW", "Tamil Nadu", "Tiruppur", "T", "V", "11.2", "77.3",
         "Bore Well", "Irrigation", "80", "Hard Rock", "Gneiss", "01-03-2020 10:00:00", "120"],
        # 4: Missing depth (invalid -> NaN)
        ["C4", "St4", "SW", "Tamil Nadu", "Nilgiris", "T", "V", "11.4", "76.7",
         "Dug Well", "Domestic", "10", "Hard Rock", "Gneiss", "01-04-2020 10:00:00", ""],
        # 5: Excluded district Tirupathur (not included in 4-district staged table)
        ["C5", "St5", "SW", "Tamil Nadu", "Tirupathur", "T", "V", "12.5", "78.5",
         "Dug Well", "Domestic", "10", "Hard Rock", "Gneiss", "01-04-2020 10:00:00", "5.0"],
    ]
    chunk = pd.DataFrame(rows, columns=list(G1_G2_COLUMNS))
    norm = normalize_gw_chunk(chunk, g1_spec, start_row=1)
    flagged = mark_duplicates_and_flags(norm)

    assert len(flagged) == 4  # Tirupathur excluded
    assert flagged["source_row"].tolist() == [1, 2, 3, 4]

    # Row 1: zero depth kept as 0.0, flagged FLAG_ZERO
    assert flagged.iloc[0]["depth_bgl_m"] == 0.0
    assert bool(flagged.iloc[0]["is_zero_depth"]) is True
    assert bool(flagged.iloc[0]["is_analysis_ready"]) is True
    assert int(flagged.iloc[0]["quality_flag"]) & FLAG_ZERO

    # Row 2: negative depth becomes NaN, raw_value_m kept as "-1.5"
    assert pd.isna(flagged.iloc[1]["depth_bgl_m"])
    assert flagged.iloc[1]["raw_value_m"] == "-1.5"
    assert bool(flagged.iloc[1]["is_analysis_ready"]) is False
    assert int(flagged.iloc[1]["quality_flag"]) & FLAG_NEGATIVE

    # Row 3: >100 m and depth > well depth kept as 120.0 with review flags
    assert flagged.iloc[2]["depth_bgl_m"] == 120.0
    assert bool(flagged.iloc[2]["is_above_50m"]) is True
    assert bool(flagged.iloc[2]["is_above_100m"]) is True
    assert bool(flagged.iloc[2]["is_depth_gt_well_depth"]) is True
    assert bool(flagged.iloc[2]["is_analysis_ready"]) is True
    q3 = int(flagged.iloc[2]["quality_flag"])
    assert (q3 & FLAG_ABOVE_50M) and (q3 & FLAG_ABOVE_100M) and (q3 & FLAG_DEPTH_GT_WELL_DEPTH)

    # Row 4: missing depth
    assert pd.isna(flagged.iloc[3]["depth_bgl_m"])
    assert int(flagged.iloc[3]["quality_flag"]) & FLAG_MISSING_DEPTH


def test_fixture_with_999_ref_exact_duplicate_and_conflicting_pair(tmp_path: Path) -> None:
    """Fixture test: 999 value, #REF! station name, exact duplicate, and conflicting pair."""
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    out_csv = tmp_path / "data" / "staging" / "gw.csv"
    summary_json = tmp_path / "data" / "staging" / "summary.json"

    g6_name = "gwl_manual_quarterly_tamil-nadu-sw-gw_tn_1991_2020.csv"
    g6_rows = [
        # 1: Valid Coimbatore
        ["1", "WellOne", "SWGW", "33", "Tamil Nadu", "569", "Coimbatore", "T", "B", "V",
         "R", "Ba", "Tr", "Su", "Ssu", "LR", "11.0000", "77.0000", "", "01-01-2010 00:00", "10.5"],
        # 2: Exact duplicate of row 1
        ["2", "WellOne", "SWGW", "33", "Tamil Nadu", "569", "Coimbatore", "T", "B", "V",
         "R", "Ba", "Tr", "Su", "Ssu", "LR", "11.0000", "77.0000", "", "01-01-2010 00:00", "10.5"],
        # 3: Conflicting pair (row A)
        ["3", "WellTwo", "SWGW", "33", "Tamil Nadu", "569", "Coimbatore", "T", "B", "V",
         "R", "Ba", "Tr", "Su", "Ssu", "LR", "11.0500", "77.0500", "", "01-02-2010 00:00", "12.0"],
        # 4: Conflicting pair (row B)
        ["4", "WellTwo", "SWGW", "33", "Tamil Nadu", "569", "Coimbatore", "T", "B", "V",
         "R", "Ba", "Tr", "Su", "Ssu", "LR", "11.0500", "77.0500", "", "01-02-2010 00:00", "18.0"],
        # 5: #REF! station name + 999 sentinel in Erode
        ["5", "#REF!", "SWGW", "33", "Tamil Nadu", "573", "Erode", "T", "B", "V",
         "R", "Ba", "Tr", "Su", "Ssu", "LR", "11.3410", "77.7172", "", "01-03-2010 00:00", "999"],
    ]
    # Create minimal empty files with valid headers for G1-G5 so build_staged_groundwater_table runs cleanly
    for spec in DATASET_SPECS.values():
        if not spec.is_groundwater:
            continue
        p = raw_dir / spec.original_filename
        if spec.original_filename == g6_name:
            pd.DataFrame(g6_rows, columns=list(G3_G6_COLUMNS)).to_csv(p, index=False)
        else:
            pd.DataFrame(columns=list(spec.expected_columns)).to_csv(p, index=False)

    stats = build_staged_groundwater_table(
        raw_dir=raw_dir,
        output_csv=out_csv,
        summary_json=summary_json,
        chunk_size=2,
    )
    assert stats.staged_rows == 5
    assert stats.analysis_ready_rows == 1  # only first copy of WellOne is analysis-ready

    staged = pd.read_csv(out_csv, dtype={"raw_value_m": str})
    assert len(staged) == 5

    # Exact duplicate row (index 1)
    assert bool(staged.iloc[1]["is_exact_duplicate"]) is True
    assert int(staged.iloc[1]["quality_flag"]) & FLAG_EXACT_DUPLICATE

    # Conflicting pair (indices 2 and 3)
    assert bool(staged.iloc[2]["is_conflicting_duplicate"]) is True
    assert bool(staged.iloc[3]["is_conflicting_duplicate"]) is True
    assert int(staged.iloc[2]["quality_flag"]) & FLAG_CONFLICTING_DUPLICATE

    # #REF! + 999 sentinel row (index 4)
    assert staged.iloc[4]["raw_value_m"] == "999"
    assert pd.isna(staged.iloc[4]["depth_bgl_m"])
    assert pd.isna(staged.iloc[4]["station_name_clean"])
    assert bool(staged.iloc[4]["is_sentinel_999"]) is True
    assert bool(staged.iloc[4]["is_corrupt_station"]) is True
    assert int(staged.iloc[4]["quality_flag"]) & FLAG_SENTINEL_999
    assert int(staged.iloc[4]["quality_flag"]) & FLAG_CORRUPT_STATION
