"""End-to-end analysis pipeline."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import BinaryIO, Optional, Union

import pandas as pd

from config.settings import Settings, get_settings
from src.core.metrics import compute_kpis, enrich_with_metrics
from src.core.parsing import parse_items, validate_source_columns
from src.dataio.excel_io import build_report_bytes, read_source_excel, save_workbook
from src.services.report import build_workbook
from src.utils.logging_setup import get_logger

logger = get_logger(__name__)


@dataclass
class AnalysisResult:
    df: pd.DataFrame
    kpis: dict
    source_name: str
    report_bytes: bytes
    report_filename: str


def _analyze_frame(
    source: Union[str, Path, BinaryIO, bytes],
    source_name: Optional[str] = None,
    settings: Optional[Settings] = None,
    norm_days: Optional[int] = None,
    analysis_period_days: Optional[int] = None,
) -> tuple[pd.DataFrame, dict, str, Settings, int]:
    settings = settings or get_settings()
    period = analysis_period_days if analysis_period_days is not None else settings.analysis_period_days
    norm = norm_days if norm_days is not None else settings.norm_days

    if isinstance(source, (str, Path)):
        name = source_name or Path(source).name
    else:
        name = source_name or "uploaded.xlsx"

    logger.info("Reading source: %s", name)
    raw = read_source_excel(source)
    validate_source_columns(raw)

    df = parse_items(raw, settings=settings)
    if df.empty:
        raise ValueError(
            "Не удалось распознать товарные строки. Проверьте структуру исходного файла."
        )

    df = enrich_with_metrics(
        df,
        settings=settings,
        norm_days=norm,
        analysis_period_days=period,
    )
    kpis = compute_kpis(df)
    logger.info(
        "Parsed %s items; problem=%s; return_sum=%.2f",
        kpis["total"],
        kpis["problem"],
        kpis["return_sum"],
    )
    return df, kpis, name, settings, period


def run_analysis(
    source: Union[str, Path, BinaryIO, bytes],
    source_name: Optional[str] = None,
    settings: Optional[Settings] = None,
    norm_days: Optional[int] = None,
    analysis_period_days: Optional[int] = None,
    build_excel: bool = True,
) -> AnalysisResult:
    """
    Full pipeline: read → validate → parse → enrich → (optional) Excel report bytes.
    """
    df, kpis, name, settings, period = _analyze_frame(
        source,
        source_name=source_name,
        settings=settings,
        norm_days=norm_days,
        analysis_period_days=analysis_period_days,
    )

    ts = datetime.now().strftime("%Y%m%d_%H%M")
    report_filename = f"{settings.report_prefix}_{ts}.xlsx"
    report_bytes = b""
    if build_excel:
        logger.info("Building Excel report in memory...")
        report_bytes = build_report_bytes(df, source_file=name, analysis_period_days=period)
        logger.info("Excel report bytes ready (%s KB).", max(1, len(report_bytes) // 1024))

    return AnalysisResult(
        df=df,
        kpis=kpis,
        source_name=name,
        report_bytes=report_bytes,
        report_filename=report_filename,
    )


def run_analysis_to_file(
    input_path: Union[str, Path],
    output_path: Optional[Union[str, Path]] = None,
    settings: Optional[Settings] = None,
    norm_days: Optional[int] = None,
    analysis_period_days: Optional[int] = None,
) -> tuple[AnalysisResult, Path]:
    """CLI-friendly variant that writes the Excel report to disk once (no double build)."""
    settings = settings or get_settings()
    input_path = Path(input_path)

    # Skip in-memory bytes build; write workbook once to disk.
    result = run_analysis(
        input_path,
        source_name=input_path.name,
        settings=settings,
        norm_days=norm_days,
        analysis_period_days=analysis_period_days,
        build_excel=False,
    )

    if output_path is None:
        output_path = input_path.parent / result.report_filename
    else:
        output_path = Path(output_path)

    period = analysis_period_days if analysis_period_days is not None else settings.analysis_period_days
    logger.info("Writing Excel to disk: %s", output_path)
    wb = build_workbook(result.df, source_file=input_path.name, analysis_period_days=period)
    saved = save_workbook(wb, output_path)
    logger.info("Report saved: %s", saved)
    return result, saved
