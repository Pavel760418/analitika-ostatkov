"""Smoke and unit tests for core parsing/metrics/insights."""

from __future__ import annotations

import io
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config.settings import Settings
from src.core.metrics import compute_kpis, enrich_with_metrics
from src.core.parsing import parse_items, to_num, validate_source_columns
from src.services.analysis import run_analysis
from src.services.insights import build_management_brief
from src.services.report import build_workbook


def _sample_raw() -> pd.DataFrame:
    rows = [
        [None, "", "Категория А", "", "", 1, 1, 0, 0, 0, 0, 0, 0],
        [None, "", "", "Подкат 1", "", 1, 1, 0, 0, 0, 0, 0, 0],
        [None, "", "", "Товар OK", "4600000000001", 10, 1000, 0, 0, 8, 800, 5, 500],
        [None, "", "", "Товар Стоп", "4600000000002", 3, 300, 0, 0, 0, 0, 3, 300],
    ]
    return pd.DataFrame(rows)


def test_to_num_basic():
    assert to_num("1 234,5") == 1234.5
    assert to_num("-") == 0.0
    assert to_num(None) == 0.0


def test_validate_source_columns_ok():
    validate_source_columns(_sample_raw())


def test_validate_source_columns_fail():
    with pytest.raises(ValueError):
        validate_source_columns(pd.DataFrame([[1, 2, 3]]))


def test_parse_and_enrich():
    settings = Settings()
    items = parse_items(_sample_raw(), settings=settings)
    assert not items.empty
    assert set(["Товар OK", "Товар Стоп"]).issubset(set(items["Номенклатура"]))

    enriched = enrich_with_metrics(items, settings=settings, norm_days=30, analysis_period_days=30)
    assert "Статус" in enriched.columns
    assert "Сегмент" in enriched.columns
    assert "Действие" in enriched.columns
    assert "Корзина покрытия" in enriched.columns
    assert "ABC_остаток" in enriched.columns
    assert (enriched.loc[enriched["Номенклатура"] == "Товар Стоп", "Статус"] == "Нет движения").all()
    assert (enriched.loc[enriched["Номенклатура"] == "Товар Стоп", "Сегмент"] == "Без движения").all()

    kpis = compute_kpis(enriched)
    assert kpis["total"] == len(enriched)
    assert kpis["problem"] >= 1
    assert "no_move_count" in kpis
    assert "red_zone_count" in kpis


def test_management_brief():
    settings = Settings()
    items = parse_items(_sample_raw(), settings=settings)
    enriched = enrich_with_metrics(items, settings=settings)
    brief = build_management_brief(enriched, compute_kpis(enriched))
    assert brief.headlines
    assert brief.actions


def test_workbook_builds():
    settings = Settings()
    items = parse_items(_sample_raw(), settings=settings)
    enriched = enrich_with_metrics(items, settings=settings)
    wb = build_workbook(enriched, source_file="sample.xlsx", analysis_period_days=30)
    assert wb.sheetnames == [
        "1. Управленческий",
        "2. Аналитический",
        "3. Сводка",
        "4. Все позиции",
        "5. К возврату",
    ]
    assert "Сегмент" in enriched.columns
    mgmt = wb["1. Управленческий"]
    assert "УПРАВЛЕНЧЕСКИЙ" in str(mgmt["B1"].value)
    assert "РИСК" in str(mgmt["B2"].value).upper() or "риск" in str(mgmt["B2"].value).lower()
    analytics = wb["2. Аналитический"]
    assert "АНАЛИТИЧЕСКИЙ" in str(analytics["B1"].value)

    from src.services.insights import build_management_brief
    from src.core.metrics import compute_kpis

    brief = build_management_brief(enriched, compute_kpis(enriched))
    assert brief.overall_risk in {"Низкий", "Средний", "Высокий", "Критический"}
    assert brief.agent_verdict
    assert brief.traffic_kpis
    assert brief.decision_matrix


def test_run_analysis_bytes():
    buf = io.BytesIO()
    _sample_raw().to_excel(buf, index=False, header=False)
    result = run_analysis(buf.getvalue(), source_name="sample.xlsx")
    assert result.kpis["total"] >= 1
    assert result.report_bytes[:2] == b"PK"


def test_cli_generates_excel_without_gui(tmp_path: Path):
    """Local non-GUI path: input Excel → output Excel (PyCharm/CI friendly)."""
    from main import main as cli_main

    src = tmp_path / "source.xlsx"
    out = tmp_path / "report.xlsx"
    _sample_raw().to_excel(src, index=False, header=False)

    code = cli_main(
        [
            "--input",
            str(src),
            "--output",
            str(out),
            "--no-messagebox",
        ]
    )
    assert code == 0
    assert out.exists()
    assert out.stat().st_size > 1000
