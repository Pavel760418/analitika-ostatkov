"""Colorful BI sheets: management + analytics with traffic lights and AI verdict."""

from __future__ import annotations

import pandas as pd
from openpyxl.worksheet.worksheet import Worksheet

from src.models.constants import (
    COLORS,
    COVER_BUCKET_COLORS,
    PRIORITY_COLORS,
    RISK_LEVEL_STYLE,
    SEGMENT_COLORS,
    SEGMENT_LIGHT,
    align,
    border,
    fill,
    font,
    header_cell,
    paint_row,
)


def _section(ws: Worksheet, row: int, title: str, bg: str, end_col: int = 9) -> int:
    ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=end_col)
    c = ws.cell(row, 2, title)
    c.font = font(bold=True, size=11, color=COLORS["header_fg"])
    c.fill = fill(bg)
    c.alignment = align("left")
    for col in range(2, end_col + 1):
        ws.cell(row, col).fill = fill(bg)
        ws.cell(row, col).border = border()
    ws.row_dimensions[row].height = 22
    return row + 1


def write_management_sheet(ws: Worksheet, df: pd.DataFrame, kpis: dict) -> None:
    """Управленческий уровень со светофорами и AI-вердиктом."""
    from src.services.insights import build_management_brief

    brief = build_management_brief(df, kpis)
    ws.sheet_view.showGridLines = False

    # Title
    ws.merge_cells("B1:I1")
    h = ws["B1"]
    h.value = "УПРАВЛЕНЧЕСКИЙ УРОВЕНЬ — РЕШЕНИЯ, РИСКИ, AI-ВЫВОДЫ"
    h.font = font(bold=True, size=15, color=COLORS["header_fg"])
    h.fill = fill(COLORS["dark_blue"])
    h.alignment = align("center")
    ws.row_dimensions[1].height = 30

    # Overall risk traffic light banner
    risk = brief.overall_risk
    fg, bg, icon = RISK_LEVEL_STYLE.get(risk, RISK_LEVEL_STYLE["Средний"])
    banner_bg = fg if risk in ("Критический", "Высокий") else bg
    banner_fg = COLORS["header_fg"] if risk in ("Критический", "Высокий") else fg
    ws.merge_cells("B2:I2")
    banner = ws["B2"]
    banner.value = f"{icon}  ИНТЕГРАЛЬНЫЙ РИСК ПОРТФЕЛЯ: {risk.upper()}"
    banner.font = font(bold=True, size=14, color=banner_fg)
    banner.fill = fill(banner_bg)
    banner.alignment = align("center")
    for col in range(2, 10):
        ws.cell(2, col).fill = fill(banner_bg)
    ws.row_dimensions[2].height = 28

    # AI verdict card
    row = 4
    row = _section(ws, row, "  AI-АГЕНТ — ВЕРДИКТ", COLORS["ai_accent"])
    ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=9)
    cell = ws.cell(row, 2, brief.agent_verdict)
    cell.font = font(bold=True, size=10, color=COLORS["ai_accent"])
    cell.fill = fill(COLORS["ai_bg"])
    cell.alignment = align("left", wrap=True)
    paint_row(ws, row, 2, 9, COLORS["ai_bg"])
    ws.row_dimensions[row].height = 36
    row += 1
    for text in brief.agent_narrative:
        ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=9)
        c = ws.cell(row, 2, f"→ {text}")
        c.font = font(size=9)
        c.fill = fill(COLORS["ai_bg"])
        c.alignment = align("left", wrap=True)
        paint_row(ws, row, 2, 9, COLORS["ai_bg"])
        ws.row_dimensions[row].height = 28
        row += 1

    # Traffic KPI cards
    row += 1
    row = _section(ws, row, "  СВЕТОФОР KPI (фокус внимания)", COLORS["mid_blue"])
    for j, title in enumerate(["Светофор", "Показатель", "Значение", "Уровень риска"], 2):
        header_cell(ws.cell(row, j, title), title)
    row += 1
    level_bg = {
        "Норма": COLORS["tl_green_bg"],
        "Внимание": COLORS["tl_yellow_bg"],
        "Риск": COLORS["tl_orange_bg"],
        "Критично": COLORS["tl_red_bg"],
    }
    for item in brief.traffic_kpis:
        vals = [item["Светофор"], item["Показатель"], item["Значение"], item["Уровень"]]
        bg = level_bg.get(item["Уровень"], COLORS["white"])
        for j, v in enumerate(vals, 2):
            cell = ws.cell(row, j, v)
            cell.font = font(bold=(j in (2, 5)), size=10)
            cell.fill = fill(bg)
            cell.border = border()
            cell.alignment = align("center" if j != 3 else "left")
        ws.row_dimensions[row].height = 20
        row += 1

    # Headlines
    row += 1
    row = _section(ws, row, "  КЛЮЧЕВЫЕ ВЫВОДЫ", COLORS["mid_blue"])
    for text in brief.headlines:
        ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=9)
        c = ws.cell(row, 2, f"• {text}")
        c.font = font(size=10)
        c.alignment = align("left", wrap=True)
        c.fill = fill(COLORS["pale_blue"])
        paint_row(ws, row, 2, 9, COLORS["pale_blue"])
        ws.row_dimensions[row].height = 24
        row += 1

    # Scored risks with traffic
    row += 1
    row = _section(ws, row, "  РЕЕСТР РИСКОВ (severityтитет AI-агента)", COLORS["tl_red"])
    for j, title in enumerate(["Светофор", "Уровень", "Риск", "Пояснение / метрика"], 2):
        header_cell(ws.cell(row, j, title), title, bg=COLORS["tl_red"])
    row += 1
    for sr in brief.scored_risks:
        fg, rbg, icon = RISK_LEVEL_STYLE.get(sr.severity, RISK_LEVEL_STYLE["Средний"])
        vals = [icon, sr.severity, sr.title, f"{sr.detail}  [{sr.metric_hint}]"]
        for j, v in enumerate(vals, 2):
            cell = ws.cell(row, j, v)
            cell.font = font(bold=(j <= 3), size=9, color=fg if j == 3 else "000000")
            cell.fill = fill(rbg)
            cell.border = border()
            cell.alignment = align("left", wrap=True)
        ws.merge_cells(start_row=row, start_column=5, end_row=row, end_column=9)
        for col in range(5, 10):
            ws.cell(row, col).fill = fill(rbg)
            ws.cell(row, col).border = border()
        ws.row_dimensions[row].height = 40
        row += 1

    # Decision matrix
    row += 1
    row = _section(ws, row, "  МАТРИЦА РЕШЕНИЙ ПО СЕГМЕНТАМ", COLORS["mid_blue"])
    for j, title in enumerate(
        ["Светофор", "Сегмент", "SKU", "Остаток, руб.", "Ответственный", "Решение"], 2
    ):
        header_cell(ws.cell(row, j, title), title)
    row += 1
    for item in brief.decision_matrix:
        seg = item["Сегмент"]
        bg = SEGMENT_COLORS.get(seg, COLORS["white"])
        vals = [
            item["Светофор"],
            seg,
            item["SKU"],
            item["Остаток, руб."],
            item["Ответственный"],
            item["Решение"],
        ]
        for j, v in enumerate(vals, 2):
            cell = ws.cell(row, j, v)
            cell.font = font(bold=(j == 3), size=9)
            cell.fill = fill(bg)
            cell.border = border()
            if j == 5 and isinstance(v, (int, float)):
                cell.number_format = "#,##0"
        ws.row_dimensions[row].height = 20
        row += 1

    # Actions
    row += 1
    row = _section(ws, row, "  ПРИОРИТЕТНЫЕ ДЕЙСТВИЯ (чеклист)", COLORS["tl_orange"])
    for i, text in enumerate(brief.actions, 1):
        ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=9)
        c = ws.cell(row, 2, f"{i}. {text}")
        c.font = font(size=10)
        c.fill = fill(COLORS["tl_orange_bg"])
        c.alignment = align("left", wrap=True)
        paint_row(ws, row, 2, 9, COLORS["tl_orange_bg"])
        ws.row_dimensions[row].height = 24
        row += 1

    # Category hotspots
    row += 1
    row = _section(ws, row, "  ОЧАГИ ПО КАТЕГОРИЯМ (светофор)", COLORS["mid_blue"])
    headers = [
        "Светофор",
        "Категория",
        "SKU",
        "Остаток, руб.",
        "К возврату, руб.",
        "Излишек, руб.",
        "Красная зона",
        "Доля кр.зоны %",
    ]
    for j, title in enumerate(headers, 2):
        header_cell(ws.cell(row, j, title), title)
    row += 1
    for item in brief.focus_categories:
        light = item.get("Светофор", "")
        bg = {
            "🔴": COLORS["tl_red_bg"],
            "🟠": COLORS["tl_orange_bg"],
            "🟡": COLORS["tl_yellow_bg"],
            "🟢": COLORS["tl_green_bg"],
        }.get(light, COLORS["white"])
        vals = [
            light,
            item.get("Категория", ""),
            item.get("SKU", 0),
            item.get("Остаток, руб.", 0),
            item.get("К возврату, руб.", 0),
            item.get("Излишек, руб.", 0),
            item.get("Красная зона, SKU", 0),
            item.get("Доля красной зоны, %", 0),
        ]
        for j, v in enumerate(vals, 2):
            cell = ws.cell(row, j, v)
            cell.font = font(bold=(j == 3), size=9)
            cell.fill = fill(bg)
            cell.border = border()
            if isinstance(v, (int, float)) and j >= 4:
                cell.number_format = "#,##0"
        row += 1

    # Priority SKU table
    row += 1
    row = _section(ws, row, "  TOP SKU ДЛЯ ЭСКАЛАЦИИ", COLORS["mid_blue"])
    if brief.priority_table is not None and not brief.priority_table.empty:
        pcols = [
            c
            for c in [
                "Номенклатура",
                "Категория",
                "Сегмент",
                "Действие",
                "Дней остатка",
                "Сумма остатка",
                "Сумма излишка",
                "Сумма возврата",
                "Приоритет",
            ]
            if c in brief.priority_table.columns
        ]
        for j, title in enumerate(pcols, 2):
            header_cell(ws.cell(row, j, title), title)
        row += 1
        for _, prow in brief.priority_table.head(25).iterrows():
            seg = str(prow.get("Сегмент", ""))
            prio = str(prow.get("Приоритет", ""))
            row_bg = SEGMENT_COLORS.get(seg, PRIORITY_COLORS.get(prio, COLORS["white"]))
            for j, col_name in enumerate(pcols, 2):
                val = prow.get(col_name, "")
                cell = ws.cell(row, j, val)
                cell.font = font(size=9)
                cell.fill = fill(row_bg)
                cell.border = border()
            row += 1
    else:
        ws.cell(row, 2, "Нет позиций высокого/среднего приоритета.").font = font(size=10)

    # Legend
    row += 2
    row = _section(ws, row, "  ЛЕГЕНДА СВЕТОФОРА", COLORS["dark_blue"])
    legend = [
        ("🟢 ЗЕЛЁНЫЙ", "Норма / контроль", COLORS["tl_green_bg"]),
        ("🟡 ЖЁЛТЫЙ", "Внимание / медленная оборачиваемость", COLORS["tl_yellow_bg"]),
        ("🟠 ОРАНЖЕВЫЙ", "Риск / избыточный запас", COLORS["tl_orange_bg"]),
        ("🔴 КРАСНЫЙ", "Критично / критический избыток", COLORS["tl_red_bg"]),
        ("⚫ СЕРЫЙ", "Нет движения (dead stock)", COLORS["tl_gray_bg"]),
    ]
    for label, meaning, color in legend:
        ws.cell(row, 2, label).fill = fill(color)
        ws.cell(row, 2).font = font(bold=True, size=9)
        ws.cell(row, 2).border = border()
        ws.merge_cells(start_row=row, start_column=3, end_row=row, end_column=5)
        ws.cell(row, 3, meaning).fill = fill(color)
        ws.cell(row, 3).border = border()
        for col in range(3, 6):
            ws.cell(row, col).fill = fill(color)
            ws.cell(row, col).border = border()
        row += 1

    for col_letter, width in {
        "B": 14,
        "C": 34,
        "D": 14,
        "E": 16,
        "F": 16,
        "G": 14,
        "H": 14,
        "I": 14,
    }.items():
        ws.column_dimensions[col_letter].width = width


def write_analytics_sheet(ws: Worksheet, df: pd.DataFrame, kpis: dict) -> None:
    """Аналитический уровень с цветными KPI, сегментами и корзинами."""
    from src.core.metrics import COVER_BUCKETS_ORDER
    from src.services.insights import build_management_brief

    brief = build_management_brief(df, kpis)
    ws.sheet_view.showGridLines = False

    ws.merge_cells("B1:H1")
    h = ws["B1"]
    h.value = "АНАЛИТИЧЕСКИЙ УРОВЕНЬ — МАСШТАБ, СЕГМЕНТЫ, СВЕТОФОРЫ"
    h.font = font(bold=True, size=14, color=COLORS["header_fg"])
    h.fill = fill(COLORS["dark_blue"])
    h.alignment = align("center")
    ws.row_dimensions[1].height = 28

    risk = brief.overall_risk
    fg, bg, icon = RISK_LEVEL_STYLE.get(risk, RISK_LEVEL_STYLE["Средний"])
    banner_bg = fg if risk in ("Критический", "Высокий") else bg
    banner_fg = COLORS["header_fg"] if risk in ("Критический", "Высокий") else fg
    ws.merge_cells("B2:H2")
    b = ws["B2"]
    b.value = f"{icon} Риск портфеля: {risk}  |  {brief.agent_verdict}"
    b.font = font(bold=True, size=9, color=banner_fg)
    b.fill = fill(banner_bg)
    b.alignment = align("left", wrap=True)
    for col in range(2, 9):
        ws.cell(2, col).fill = fill(banner_bg)
    ws.row_dimensions[2].height = 32

    row = 4
    row = _section(ws, row, "  KPI КАЧЕСТВА ОСТАТКОВ + СВЕТОФОР", COLORS["mid_blue"], end_col=8)

    # Map KPI rows to traffic from brief.traffic_kpis where possible
    traffic_map = {t["Показатель"]: t for t in brief.traffic_kpis}
    kpi_defs = [
        ("SKU в анализе", kpis.get("total", 0), None),
        ("Остаток, руб.", round(kpis.get("stock_sum", 0), 0), None),
        ("Потенциал возврата, руб.", round(kpis.get("return_sum", 0), 0), "Доля потенциала возврата в остатке"),
        ("Замороженный капитал, руб.", round(kpis.get("frozen_capital", 0), 0), None),
        ("Без движения, SKU / %", f"{kpis.get('no_move_count', 0)} / {kpis.get('no_move_pct', 0)}%", "Доля без движения"),
        ("Завышенные запасы, SKU / %", f"{kpis.get('excess_count', 0)} / {kpis.get('excess_pct', 0)}%", "Доля завышенных запасов"),
        ("Красная зона, SKU / %", f"{kpis.get('red_zone_count', 0)} / {kpis.get('red_zone_pct', 0)}%", "Доля красной зоны"),
        ("Ср. дни покрытия", kpis.get("avg_cover_days", 0), "Ср. дни покрытия"),
    ]
    for j, title in enumerate(["Светофор", "Показатель", "Значение", "Уровень"], 2):
        header_cell(ws.cell(row, j, title), title)
    row += 1
    level_bg = {
        "Норма": COLORS["tl_green_bg"],
        "Внимание": COLORS["tl_yellow_bg"],
        "Риск": COLORS["tl_orange_bg"],
        "Критично": COLORS["tl_red_bg"],
    }
    for name, val, traffic_key in kpi_defs:
        t = traffic_map.get(traffic_key or "", {})
        light = t.get("Светофор", "⚪")
        level = t.get("Уровень", "Инфо")
        bg = level_bg.get(level, COLORS["pale_blue"])
        for j, v in enumerate([light, name, val, level], 2):
            cell = ws.cell(row, j, v)
            cell.font = font(bold=(j in (2, 4)), size=10)
            cell.fill = fill(bg)
            cell.border = border()
            if isinstance(v, (int, float)) and j == 4:
                cell.number_format = "#,##0"
        row += 1

    # Segments colored
    row += 1
    row = _section(ws, row, "  СЕГМЕНТАЦИЯ КАЧЕСТВА ОСТАТКОВ", COLORS["mid_blue"], end_col=8)
    for j, title in enumerate(
        ["Светофор", "Сегмент", "SKU", "% SKU", "Остаток, руб.", "К возврату, руб."], 2
    ):
        header_cell(ws.cell(row, j, title), title)
    row += 1
    total = max(int(kpis.get("total", 0) or len(df)), 1)
    if "Сегмент" in df.columns and len(df):
        by_seg = (
            df.groupby("Сегмент", dropna=False)
            .agg(
                sku=("Номенклатура", "count"),
                stock=("Сумма остатка", "sum"),
                ret=("Сумма возврата", "sum"),
            )
            .reset_index()
            .sort_values("stock", ascending=False)
        )
        for _, r in by_seg.iterrows():
            seg = str(r["Сегмент"])
            bg = SEGMENT_COLORS.get(seg, COLORS["white"])
            light = SEGMENT_LIGHT.get(seg, "⚪")
            vals = [
                light,
                seg,
                int(r["sku"]),
                round(r["sku"] / total * 100, 1),
                round(float(r["stock"]), 0),
                round(float(r["ret"]), 0),
            ]
            for j, v in enumerate(vals, 2):
                cell = ws.cell(row, j, v)
                cell.font = font(bold=(j == 3), size=9)
                cell.fill = fill(bg)
                cell.border = border()
                if isinstance(v, (int, float)) and j >= 5:
                    cell.number_format = "#,##0"
            row += 1

    # Cover buckets
    row += 1
    row = _section(ws, row, "  КОРЗИНЫ ПОКРЫТИЯ (светофор aging-proxy)", COLORS["mid_blue"], end_col=8)
    for j, title in enumerate(["Светофор", "Корзина", "SKU", "Остаток, руб."], 2):
        header_cell(ws.cell(row, j, title), title)
    row += 1
    bucket_light = {
        "0–30": "🟢",
        "31–60": "🟢",
        "61–90": "🟡",
        "91–180": "🟠",
        "180+": "🔴",
        "Нет продаж": "⚫",
    }
    if "Корзина покрытия" in df.columns and len(df):
        by_b = (
            df.groupby("Корзина покрытия", dropna=False)
            .agg(sku=("Номенклатура", "count"), stock=("Сумма остатка", "sum"))
            .reindex(COVER_BUCKETS_ORDER)
            .dropna(how="all")
            .reset_index()
        )
        for _, r in by_b.iterrows():
            bucket = str(r["Корзина покрытия"])
            bg = COVER_BUCKET_COLORS.get(bucket, COLORS["white"])
            vals = [
                bucket_light.get(bucket, "⚪"),
                bucket,
                int(r["sku"]),
                round(float(r["stock"]), 0),
            ]
            for j, v in enumerate(vals, 2):
                cell = ws.cell(row, j, v)
                cell.font = font(size=9)
                cell.fill = fill(bg)
                cell.border = border()
            row += 1

    # ABC
    row += 1
    row = _section(ws, row, "  ABC ПО СУММЕ ОСТАТКА", COLORS["mid_blue"], end_col=8)
    for j, title in enumerate(["ABC", "SKU", "Остаток, руб.", "Комментарий AI"], 2):
        header_cell(ws.cell(row, j, title), title)
    row += 1
    abc_note = {
        "A": ("A", COLORS["tl_red_bg"], "Концентрация капитала — контроль №1"),
        "B": ("B", COLORS["tl_yellow_bg"], "Средний слой — выборочный контроль"),
        "C": ("C", COLORS["tl_green_bg"], "Хвост ассортимента — упрощённый мониторинг"),
    }
    if "ABC_остаток" in df.columns and len(df):
        by_abc = (
            df.groupby("ABC_остаток")
            .agg(sku=("Номенклатура", "count"), stock=("Сумма остатка", "sum"))
            .reindex(["A", "B", "C"])
            .reset_index()
        )
        for _, r in by_abc.iterrows():
            if pd.isna(r["ABC_остаток"]):
                continue
            code = str(r["ABC_остаток"])
            _, bg, note = abc_note.get(code, (code, COLORS["white"], ""))
            sku_v = 0 if pd.isna(r["sku"]) else int(r["sku"])
            stock_v = 0.0 if pd.isna(r["stock"]) else float(r["stock"])
            for j, v in enumerate([code, sku_v, round(stock_v, 0), note], 2):
                cell = ws.cell(row, j, v)
                cell.font = font(bold=(j == 2), size=9)
                cell.fill = fill(bg)
                cell.border = border()
            row += 1

    # Top categories
    row += 1
    row = _section(ws, row, "  ТОП КАТЕГОРИЙ ПО ВОЗВРАТУ (светофор)", COLORS["mid_blue"], end_col=8)
    for j, title in enumerate(
        ["Светофор", "Категория", "SKU", "Остаток", "Излишек", "К возврату"], 2
    ):
        header_cell(ws.cell(row, j, title), title)
    row += 1
    if len(df):
        cat = (
            df.groupby("Категория", dropna=False)
            .agg(
                sku=("Номенклатура", "count"),
                stock=("Сумма остатка", "sum"),
                excess=("Сумма излишка", "sum"),
                ret=("Сумма возврата", "sum"),
            )
            .reset_index()
            .sort_values("ret", ascending=False)
            .head(15)
        )
        max_ret = float(cat["ret"].max()) if len(cat) else 1.0
        max_ret = max(max_ret, 1.0)
        for _, r in cat.iterrows():
            share = float(r["ret"]) / max_ret
            if share >= 0.5:
                light, bg = "🔴", COLORS["tl_red_bg"]
            elif share >= 0.25:
                light, bg = "🟠", COLORS["tl_orange_bg"]
            elif float(r["ret"]) > 0:
                light, bg = "🟡", COLORS["tl_yellow_bg"]
            else:
                light, bg = "🟢", COLORS["tl_green_bg"]
            vals = [
                light,
                r["Категория"] or "— Без категории —",
                int(r["sku"]),
                round(float(r["stock"]), 0),
                round(float(r["excess"]), 0),
                round(float(r["ret"]), 0),
            ]
            for j, v in enumerate(vals, 2):
                cell = ws.cell(row, j, v)
                cell.font = font(size=9)
                cell.fill = fill(bg)
                cell.border = border()
            row += 1

    for col_letter, width in {"B": 14, "C": 36, "D": 12, "E": 14, "F": 14, "G": 14, "H": 14}.items():
        ws.column_dimensions[col_letter].width = width
