"""Excel input/output helpers (path-agnostic for Streamlit and CLI)."""

from __future__ import annotations

import io
from pathlib import Path
from typing import BinaryIO, Union

import pandas as pd
from openpyxl.workbook.workbook import Workbook

from src.services.report import build_workbook

PathLike = Union[str, Path]


def read_source_excel(source: Union[PathLike, BinaryIO, bytes]) -> pd.DataFrame:
    """Load source workbook without header assumption (raw matrix)."""
    if isinstance(source, (str, Path)):
        return pd.read_excel(source, header=None, dtype=object)
    if isinstance(source, bytes):
        return pd.read_excel(io.BytesIO(source), header=None, dtype=object)
    return pd.read_excel(source, header=None, dtype=object)


def workbook_to_bytes(wb: Workbook) -> bytes:
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf.getvalue()


def save_workbook(wb: Workbook, output_path: PathLike) -> Path:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    return path


def build_report_bytes(
    df: pd.DataFrame,
    source_file: str,
    analysis_period_days: int = 30,
) -> bytes:
    wb = build_workbook(df, source_file=source_file, analysis_period_days=analysis_period_days)
    return workbook_to_bytes(wb)
