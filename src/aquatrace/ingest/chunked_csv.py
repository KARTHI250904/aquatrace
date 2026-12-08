"""Chunked CSV reading utilities for large raw archive files (FR-01, FR-02, FR-03).

Reads CSV files strictly in read-only streaming chunks with ``dtype=str`` so no
silent numeric or date coercions occur during ingestion.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pandas as pd

DEFAULT_CHUNK_SIZE = 50_000


def read_csv_header(csv_path: Path) -> list[str]:
    """Read only the column header of a CSV file without loading data rows.

    Args:
        csv_path: Path to an existing readable CSV file.

    Returns:
        List of column names in exact published order.
    """
    header_df = pd.read_csv(
        csv_path,
        dtype=str,
        nrows=0,
        encoding="utf-8-sig",
    )
    return [str(col) for col in header_df.columns]


def iter_raw_csv_chunks(
    csv_path: Path,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
) -> Iterator[tuple[int, pd.DataFrame]]:
    """Yield ``(start_row, chunk_df)`` pairs from a CSV file in fixed-size chunks.

    Args:
        csv_path: Path to a raw CSV file (never modified).
        chunk_size: Maximum number of data rows per chunk (must be >= 1).

    Yields:
        Tuples of ``(start_row, dataframe)`` where ``start_row`` is the 1-based
        data row number in the source file for row-level lineage (FR-20) and
        ``dataframe`` has all columns as raw strings (or ``NaN`` when missing).

    Raises:
        ValueError: If ``chunk_size`` is less than 1.
        FileNotFoundError: If ``csv_path`` does not exist.
    """
    if chunk_size < 1:
        raise ValueError(f"chunk_size must be >= 1, got {chunk_size}")
    if not csv_path.exists():
        raise FileNotFoundError(f"CSV file not found: {csv_path}")

    row_offset = 1
    reader = pd.read_csv(
        csv_path,
        dtype=str,
        chunksize=chunk_size,
        encoding="utf-8-sig",
        low_memory=False,
    )
    for chunk in reader:
        yield row_offset, chunk
        row_offset += len(chunk)
