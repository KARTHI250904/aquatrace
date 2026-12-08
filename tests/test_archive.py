"""Tests for read-only raw CSV archiving and dataset registry (TC-01, TC-02)."""

from __future__ import annotations

import csv
import hashlib
from pathlib import Path

import pytest

from aquatrace.ingest.archive import (
    PENDING_LABEL,
    compute_sha256,
    count_csv_data_rows,
    list_raw_csvs,
    register_raw_archive,
)


def test_list_raw_csvs_ignores_non_csv_and_subdirs(tmp_path: Path) -> None:
    """Only top-level *.csv files inside raw_dir are discovered."""
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    (raw_dir / "sample.csv").write_text("a,b\n1,2\n", encoding="utf-8")
    (raw_dir / "notes.txt").write_text("ignore me\n", encoding="utf-8")
    sub = raw_dir / "nested"
    sub.mkdir()
    (sub / "nested.csv").write_text("a,b\n3,4\n", encoding="utf-8")

    found = list_raw_csvs(raw_dir)
    assert [p.name for p in found] == ["sample.csv"]


def test_compute_sha256_and_row_count_with_multiline_header(tmp_path: Path) -> None:
    """SHA-256 matches hashlib and multiline quoted headers count as one header."""
    csv_path = tmp_path / "test_gwl.csv"
    payload = 'Station,"Ground Water\nLevel (m)",District\nS1,4.5,Coimbatore\nS2,8.1,Erode\n'
    csv_path.write_bytes(payload.encode("utf-8"))

    expected_hash = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    assert compute_sha256(csv_path) == expected_hash
    assert count_csv_data_rows(csv_path) == 2


def test_register_raw_archive_writes_registry_and_preserves_raw(tmp_path: Path) -> None:
    """TC-01: Registry records accurate hash, size, row count and leaves raw untouched."""
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    fixture_csv = raw_dir / "gwl_manual_quarterly_cgwb_tn_1991_2020.csv"
    content = "SlNo,Station,District,Groundwater Level Quarterly Manual (meter)\n1,A,Coimbatore,5.2\n"
    fixture_csv.write_bytes(content.encode("utf-8"))

    registry_path = tmp_path / "data" / "dataset_registry.csv"
    records = register_raw_archive(raw_dir=raw_dir, registry_path=registry_path)

    assert len(records) == 1
    rec = records[0]
    assert rec.dataset_code == "G3"
    assert rec.publisher == "CGWB"
    assert rec.row_count == 1
    assert rec.file_size_bytes == len(content.encode("utf-8"))
    assert rec.sha256 == hashlib.sha256(content.encode("utf-8")).hexdigest()
    assert rec.official_source_url == PENDING_LABEL
    assert rec.download_date == PENDING_LABEL
    assert rec.licence == PENDING_LABEL

    # Verify raw file content was never modified
    assert fixture_csv.read_bytes() == content.encode("utf-8")

    with registry_path.open("r", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 1
    assert rows[0]["sha256"] == rec.sha256


def test_register_raw_archive_idempotent_and_duplicate_rejection(tmp_path: Path) -> None:
    """TC-02: Re-running preserves manual metadata without duplicating; strict mode rejects."""
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    fixture_csv = raw_dir / "tiny_sample.csv"
    fixture_csv.write_text("col1,col2\n10,20\n", encoding="utf-8")
    registry_path = tmp_path / "data" / "dataset_registry.csv"

    first = register_raw_archive(raw_dir=raw_dir, registry_path=registry_path)
    assert len(first) == 1

    # Simulate user filling in FR-04 source metadata by hand
    with registry_path.open("r", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
        fieldnames = list(rows[0].keys())
    rows[0]["official_source_url"] = "https://nwic.gov.in"
    rows[0]["download_url"] = "https://nwic.gov.in/file.csv"
    rows[0]["download_date"] = "2026-12-01"
    rows[0]["licence"] = "CC-BY-4.0"
    with registry_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    second = register_raw_archive(raw_dir=raw_dir, registry_path=registry_path)
    assert len(second) == 1
    assert second[0].official_source_url == "https://nwic.gov.in"
    assert second[0].download_date == "2026-12-01"
    assert second[0].licence == "CC-BY-4.0"

    with pytest.raises(ValueError, match="Duplicate archive import rejected"):
        register_raw_archive(
            raw_dir=raw_dir,
            registry_path=registry_path,
            reject_existing=True,
        )
