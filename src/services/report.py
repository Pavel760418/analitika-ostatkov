"""Excel worksheet writers for the analytical report."""

from __future__ import annotations

from datetime import datetime

import pandas as pd
from openpyxl.utils import get_column_letter
from openpyxl.workbook.workbook import Workbook
from openpyxl.worksheet.worksheet import Worksheet

from src.models.constants import (
    COLORS,
    COVER_BUCKET_COLORS,
    PRIORITY_COLORS,
    RISK_LEVEL_STYLE,
    SEGMENT_COLORS,
    SEGMENT_LIGHT,
    STATUS_COLORS,
    STOCK_GROUP_ORDER,
    STOCK_GROUP_RECOMMENDATIONS,
    align,
    border,
    border_med,
    fill,
    font,
    header_cell,
    paint_row,
)


def write_summary_sheet(
    ws: Worksheet,
    df: pd.DataFrame,
    source_file: str,
    analysis_period_days: int = 30,
) -> None:
    ws.sheet_view.showGridLines = False
    ws.freeze_panes = "B5"

    total = len(df)
    stock_sum = float(df["Сумма остатка"].sum()) if total else 0.0
    return_sum = float(df["Сумма возврата"].sum()) if total else 0.0
    excess_sum = float(df["Сумма излишка"].sum()) if total else 0.0
    problem = int(df["Статус"].isin(["Нет движения", "Критично"]).sum()) if total else 0
    ok_count = int((df["Статус"] == "OK").sum()) if total else 0

    ws.merge_cells("B1:L1")
    h = ws["B1"]
    h.value = "КАЧЕСТВО ОСТАТКОВ · ОБОРАЧИВАЕМОСТЬ · БЕЗ ДВИЖЕНИЯ · ИЗЛИШКИ"
    h.font = font(bold=True, size=16, color=COLORS["header_fg"])
    h.fill = fill(COLORS["dark_blue"])
    h.alignment = align("center")
    ws.row_dimensions[1].height = 32

    ws.merge_cells("B2:L2")
    s = ws["B2"]
    s.value = (
        f"Файл: {source_file}   |   "
        f"Сформирован: {datetime.now().strftime('%d.%m.%Y %H:%M')}   |   "
        f"Период анализа: {analysis_period_days} дней"
    )
    s.font = font(size=9, color="555555")
    s.alignment = align("center")
    ws.row_dimensions[2].height = 14
    ws.row_dimensions[3].height = 8

    problem_pct = round(problem / total * 100, 1) if total else 0.0
    ok_pct = round(ok_count / total * 100, 1) if total else 0.0

    kpi = [
        ("Всего позиций", f"{total:,}", COLORS["light_blue"]),
        ("Общий остаток, руб.", f"{stock_sum:,.0f}", COLORS["light_blue"]),
        ("Проблемных позиций", f"{problem:,} ({problem_pct}%)", COLORS["critical"]),
        ("К возврату, руб.", f"{return_sum:,.0f}", COLORS["warning"]),
        ("Излишек (норм.), руб.", f"{excess_sum:,.0f}", COLORS["warning"]),
        ("Позиций OK", f"{ok_count:,} ({ok_pct}%)", COLORS["ok"]),
    ]

    kpi_row = 4
    ws.row_dimensions[kpi_row].height = 48
    ws.row_dimensions[kpi_row + 1].height = 28
    ws.row_dimensions[kpi_row + 2].height = 10

    col = 2
    for label, value, color in kpi:
        lc = ws.cell(kpi_row, col, label)
        lc.font = font(bold=True, size=8, color="444444")
        lc.fill = fill(color)
        lc.alignment = align("center", "bottom")
        lc.border = border()

        vc = ws.cell(kpi_row + 1, col, value)
        vc.font = font(bold=True, size=13, color=COLORS["dark_blue"])
        vc.fill = fill(color)
        vc.alignment = align("center", "top")
        vc.border = border()

        ws.merge_cells(
            start_row=kpi_row,
            start_column=col,
            end_row=kpi_row,
            end_column=col + 1,
        )
        ws.merge_cells(
            start_row=kpi_row + 1,
            start_column=col,
            end_row=kpi_row + 1,
            end_column=col + 1,
        )
        col += 2

    cur_row = kpi_row + 3

    def section_header(row: int, text: str) -> int:
        ws.merge_cells(f"B{row}:L{row}")
        c = ws[f"B{row}"]
        c.value = text
        c.font = font(bold=True, size=11, color=COLORS["header_fg"])
        c.fill = fill(COLORS["mid_blue"])
        c.alignment = align("left")
        c.border = border()
        ws.row_dimensions[row].height = 20
        return row + 1

    hdr_cols = list(range(2, 9))

    cur_row = section_header(cur_row, "  АНАЛИЗ ПО СТАТУСАМ ОБОРАЧИВАЕМОСТИ")
    status_hdrs = [
        "Статус",
        "Кол-во",
        "% позиций",
        "Сумма остатка, руб.",
        "% суммы",
        "К возврату, шт",
        "Сумма возврата, руб.",
    ]
    for j, h_txt in enumerate(status_hdrs):
        header_cell(ws.cell(cur_row, hdr_cols[j], h_txt), h_txt)
    ws.row_dimensions[cur_row].height = 20
    cur_row += 1

    if total:
        by_status = (
            df.groupby("Статус", dropna=False)
            .agg(
                cnt=("Номенклатура", "count"),
                sum_stock=("Сумма остатка", "sum"),
                ret_qty=("К возврату, шт", "sum"),
                ret_sum=("Сумма возврата", "sum"),
            )
            .reset_index()
        )
        for _, r in by_status.iterrows():
            bg = STATUS_COLORS.get(str(r["Статус"]), COLORS["white"])
            row_vals = [
                r["Статус"],
                int(r["cnt"]),
                f"{round(r['cnt'] / total * 100, 1)}%",
                round(r["sum_stock"], 0),
                f"{round(r['sum_stock'] / stock_sum * 100, 1) if stock_sum else 0}%",
                round(r["ret_qty"], 1),
                round(r["ret_sum"], 0),
            ]
            for j, v in enumerate(row_vals):
                c = ws.cell(cur_row, hdr_cols[j], v)
                c.fill = fill(bg)
                c.font = font(size=9)
                c.alignment = align("right" if j > 0 else "left")
                c.border = border()
                if isinstance(v, (int, float)):
                    c.number_format = "#,##0.00" if j in (3, 6) else "#,##0"
            ws.row_dimensions[cur_row].height = 16
            cur_row += 1

    cur_row += 1
    cur_row = section_header(cur_row, "  СТРУКТУРА ЗАПАСА ПО ГРУППАМ ОБОРАЧИВАЕМОСТИ")

    grp_hdrs = [
        "Группа запаса",
        "Кол-во",
        "% позиций",
        "Сумма остатка, руб.",
        "% суммы",
        "Рекомендация",
    ]
    for j, h_txt in enumerate(grp_hdrs):
        header_cell(ws.cell(cur_row, hdr_cols[j], h_txt), h_txt)
    ws.row_dimensions[cur_row].height = 20
    cur_row += 1

    if total:
        by_grp = (
            df.groupby("Группа запаса", dropna=False)
            .agg(cnt=("Номенклатура", "count"), sum_stock=("Сумма остатка", "sum"))
            .reset_index()
        )
        by_grp["_ord"] = (
            by_grp["Группа запаса"].map({v: i for i, v in enumerate(STOCK_GROUP_ORDER)}).fillna(99)
        )
        by_grp = by_grp.sort_values("_ord")

        for _, r in by_grp.iterrows():
            grp_name = str(r["Группа запаса"])
            bg = (
                COLORS["no_move"]
                if grp_name == "Нет движения"
                else COLORS["warning"]
                if "300" in grp_name
                else COLORS["light_blue"]
                if "90-210" in grp_name
                else COLORS["ok"]
            )
            row_vals = [
                grp_name,
                int(r["cnt"]),
                f"{round(r['cnt'] / total * 100, 1)}%",
                round(r["sum_stock"], 0),
                f"{round(r['sum_stock'] / stock_sum * 100, 1) if stock_sum else 0}%",
                STOCK_GROUP_RECOMMENDATIONS.get(grp_name, ""),
            ]
            for j, v in enumerate(row_vals):
                c = ws.cell(cur_row, hdr_cols[j], v)
                c.fill = fill(bg)
                c.font = font(size=9)
                c.alignment = align("right" if j in (1, 2, 3, 4) else "left")
                c.border = border()
                if isinstance(v, (int, float)):
                    c.number_format = "#,##0.00" if j == 3 else "#,##0"
            ws.row_dimensions[cur_row].height = 16
            cur_row += 1

    cur_row += 1
    cur_row = section_header(cur_row, "  ТОП-10 ПОЗИЦИЙ ДЛЯ ПЕРВООЧЕРЕДНОГО ВОЗВРАТА")

    top10_hdrs = [
        "#",
        "Номенклатура",
        "Статус",
        "Дней остатка",
        "Остаток, шт",
        "Сумма остатка",
        "К возврату, шт",
        "Сумма возврата",
    ]
    top10_cols = list(range(2, 2 + len(top10_hdrs)))
    for j, h_txt in enumerate(top10_hdrs):
        header_cell(ws.cell(cur_row, top10_cols[j], h_txt), h_txt)
    ws.row_dimensions[cur_row].height = 20
    cur_row += 1

    top10 = (
        df[df["Сумма возврата"] > 0]
        .sort_values("Сумма возврата", ascending=False)
        .head(10)
        .reset_index(drop=True)
    )
    for idx, (_, row) in enumerate(top10.iterrows(), 1):
        status = str(row.get("Статус", ""))
        bg = STATUS_COLORS.get(status, COLORS["white"])
        row_vals = [
            idx,
            str(row.get("Номенклатура", ""))[:60],
            status,
            round(row.get("Дней остатка", 0), 1),
            round(row.get("Остаток кон, шт", 0), 1),
            round(row.get("Сумма остатка", 0), 0),
            round(row.get("К возврату, шт", 0), 1),
            round(row.get("Сумма возврата", 0), 0),
        ]
        for j, v in enumerate(row_vals):
            c = ws.cell(cur_row, top10_cols[j], v)
            c.fill = fill(bg)
            c.font = font(size=9)
            c.alignment = align(
                "right" if j not in (0, 1, 2) else "center" if j == 0 else "left"
            )
            c.border = border()
            if isinstance(v, (int, float)) and j in (5, 7):
                c.number_format = "#,##0.00"
            elif isinstance(v, (int, float)) and j > 2:
                c.number_format = "#,##0.0"
        ws.row_dimensions[cur_row].height = 16
        cur_row += 1

    cur_row += 1
    cur_row = section_header(cur_row, "  СВОД ПО КАТЕГОРИЯМ (ИЕРАРХИЯ)")

    cat_hdrs = [
        "Категория / Подкатегория",
        "Позиций",
        "Остаток, руб.",
        "К возврату, руб.",
        "Излишек, руб.",
        "Проблемных",
    ]
    for j, h_txt in enumerate(cat_hdrs):
        header_cell(ws.cell(cur_row, hdr_cols[j], h_txt), h_txt)
    ws.row_dimensions[cur_row].height = 20
    cur_row += 1

    for cat in sorted(df["Категория"].fillna("").unique()) if total else []:
        cat_df = df[df["Категория"].fillna("") == cat]
        cat_vals = [
            f"  {cat or '— Без категории —'}",
            len(cat_df),
            round(cat_df["Сумма остатка"].sum(), 0),
            round(cat_df["Сумма возврата"].sum(), 0),
            round(cat_df["Сумма излишка"].sum(), 0),
            int(cat_df["Статус"].isin(["Нет движения", "Критично"]).sum()),
        ]
        for j, v in enumerate(cat_vals):
            c = ws.cell(cur_row, hdr_cols[j], v)
            c.fill = fill(COLORS["group_bg"])
            c.font = font(bold=True, size=10, color=COLORS["dark_blue"])
            c.alignment = align("right" if j > 0 else "left")
            c.border = border()
            if isinstance(v, (int, float)) and j in (2, 3, 4):
                c.number_format = "#,##0.00"
        ws.row_dimensions[cur_row].height = 18
        cur_row += 1

        for sub in sorted(cat_df["Подкатегория"].fillna("").unique()):
            sub_df = cat_df[cat_df["Подкатегория"].fillna("") == sub]
            sub_vals = [
                f"      {sub or 'Общие позиции'}",
                len(sub_df),
                round(sub_df["Сумма остатка"].sum(), 0),
                round(sub_df["Сумма возврата"].sum(), 0),
                round(sub_df["Сумма излишка"].sum(), 0),
                int(sub_df["Статус"].isin(["Нет движения", "Критично"]).sum()),
            ]
            for j, v in enumerate(sub_vals):
                c = ws.cell(cur_row, hdr_cols[j], v)
                c.fill = fill(COLORS["subgroup_bg"])
                c.font = font(size=9, color="2C3E50")
                c.alignment = align("right" if j > 0 else "left")
                c.border = border()
                if isinstance(v, (int, float)) and j in (2, 3, 4):
                    c.number_format = "#,##0.00"
            ws.row_dimensions[cur_row].height = 15
            cur_row += 1

    total_vals = [
        "ИТОГО",
        total,
        round(stock_sum, 0),
        round(return_sum, 0),
        round(excess_sum, 0),
        problem,
    ]
    for j, v in enumerate(total_vals):
        c = ws.cell(cur_row, hdr_cols[j], v)
        c.fill = fill(COLORS["total_bg"])
        c.font = font(bold=True, size=10)
        c.alignment = align("right" if j > 0 else "left")
        c.border = border_med()
        if isinstance(v, (int, float)) and j in (2, 3, 4):
            c.number_format = "#,##0.00"
    ws.row_dimensions[cur_row].height = 20

    for col_letter, width in {
        "B": 4,
        "C": 38,
        "D": 12,
        "E": 12,
        "F": 16,
        "G": 12,
        "H": 16,
        "I": 40,
    }.items():
        ws.column_dimensions[col_letter].width = width


# Above this size use a faster sheet writer (less per-cell styling).
_FAST_ROWS = 2500

_ALL_ITEM_COLS = [
    ("Категория", "Категория", 22),
    ("Подкатегория", "Подкатегория", 22),
    ("Группа", "Группа", 18),
    ("Номенклатура", "Номенклатура", 40),
    ("Штрихкод", "Штрихкод", 16),
    ("Сегмент", "Сегмент", 22),
    ("Действие", "Рекомендуемое действие", 36),
    ("Кандидат на возврат", "Кандидат на возврат", 14),
    ("Корзина покрытия", "Корзина покрытия", 14),
    ("ABC_остаток", "ABC", 8),
    ("Цена", "Цена", 10),
    ("Нач_кол", "Нач, шт", 10),
    ("Приход_кол", "Приход, шт", 10),
    ("Расход_кол", "Расход, шт", 10),
    ("Кон_кол", "Остаток, шт", 12),
    ("Сумма остатка", "Сумма остатка", 14),
    ("Дней остатка", "Дней остатка", 12),
    ("Группа запаса", "Группа запаса", 16),
    ("Статус", "Статус", 14),
    ("Приоритет", "Приоритет", 12),
    ("Норматив, шт", "Норматив, шт", 12),
    ("Излишек, шт", "Излишек, шт", 12),
    ("Сумма излишка", "Сумма излишка", 14),
    ("К возврату, шт", "К возврату, шт", 14),
    ("Сумма возврата", "Сумма возврата", 14),
]


def write_all_items_sheet(ws: Worksheet, df: pd.DataFrame) -> None:
    """Write detail sheet; switches to fast mode for large datasets."""
    if len(df) >= _FAST_ROWS:
        _write_all_items_fast(ws, df)
    else:
        _write_all_items_rich(ws, df)


def _write_all_items_fast(ws: Worksheet, df: pd.DataFrame) -> None:
    """
    Fast path for large files: values + header/filter, status column tint only.
    Avoids per-cell borders/fills on every column (openpyxl bottleneck).
    """
    from src.utils.logging_setup import get_logger

    log = get_logger(__name__)
    log.info("Writing sheet 'Все позиции' (fast mode, %s rows)...", len(df))

    cols = _ALL_ITEM_COLS
    fields = [c[0] for c in cols]
    last_col = len(cols)

    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=last_col)
    h = ws.cell(1, 1, f"ВСЕ ПОЗИЦИИ — ОПЕРАТИВНЫЙ УРОВЕНЬ ({len(df)} SKU, ускоренный режим)")
    h.font = font(bold=True, size=13, color=COLORS["header_fg"])
    h.fill = fill(COLORS["dark_blue"])
    h.alignment = align("center")

    for j, (_, hdr, width) in enumerate(cols, 1):
        c = ws.cell(2, j, hdr)
        header_cell(c, hdr)
        ws.column_dimensions[get_column_letter(j)].width = width
    ws.auto_filter.ref = f"A2:{get_column_letter(last_col)}2"
    ws.freeze_panes = "A3"

    df_sorted = df.sort_values(
        ["Категория", "Подкатегория", "Группа", "Статус", "Сумма остатка"],
        ascending=[True, True, True, True, False],
    )
    # Ensure missing optional columns do not break export.
    for f in fields:
        if f not in df_sorted.columns:
            df_sorted[f] = ""

    status_fills = {k: fill(v) for k, v in STATUS_COLORS.items()}
    segment_fills = {k: fill(v) for k, v in SEGMENT_COLORS.items()}
    status_col = fields.index("Статус") + 1 if "Статус" in fields else None
    segment_col = fields.index("Сегмент") + 1 if "Сегмент" in fields else None
    prio_col = fields.index("Приоритет") + 1 if "Приоритет" in fields else None
    cover_col = fields.index("Корзина покрытия") + 1 if "Корзина покрытия" in fields else None
    action_col = fields.index("Действие") + 1 if "Действие" in fields else None

    values = df_sorted.loc[:, fields].to_numpy().tolist()
    for i, row_vals in enumerate(values):
        excel_row = i + 3
        for j, val in enumerate(row_vals, 1):
            if val is None or (isinstance(val, float) and pd.isna(val)):
                val = ""
            elif isinstance(val, bool):
                val = "Да" if val else "Нет"
            ws.cell(excel_row, j, val)
        if status_col:
            status = str(row_vals[status_col - 1])
            bg = status_fills.get(status)
            if bg is not None:
                ws.cell(excel_row, status_col).fill = bg
        if segment_col:
            seg = str(row_vals[segment_col - 1])
            bg = segment_fills.get(seg)
            if bg is not None:
                ws.cell(excel_row, segment_col).fill = bg
                if action_col:
                    ws.cell(excel_row, action_col).fill = bg
        if prio_col:
            pr = str(row_vals[prio_col - 1])
            bg = fill(PRIORITY_COLORS[pr]) if pr in PRIORITY_COLORS else None
            if bg is not None:
                ws.cell(excel_row, prio_col).fill = bg
        if cover_col:
            bucket = str(row_vals[cover_col - 1])
            if bucket in COVER_BUCKET_COLORS:
                ws.cell(excel_row, cover_col).fill = fill(COVER_BUCKET_COLORS[bucket])
        if (i + 1) % 5000 == 0:
            log.info("  ... written %s / %s rows", i + 1, len(values))

    log.info("Sheet 'Все позиции' done (%s rows).", len(values))


def _write_all_items_rich(ws: Worksheet, df: pd.DataFrame) -> None:
    ws.sheet_view.showGridLines = False
    cols = _ALL_ITEM_COLS
    money_cols = {"Цена", "Сумма остатка", "Сумма излишка", "Сумма возврата"}
    int_cols = {
        "Нач_кол",
        "Приход_кол",
        "Расход_кол",
        "Кон_кол",
        "Норматив, шт",
        "Излишек, шт",
        "К возврату, шт",
    }
    float1_cols = {"Дней остатка"}
    text_cols = {
        "Категория",
        "Подкатегория",
        "Группа",
        "Номенклатура",
        "Штрихкод",
        "Статус",
        "Приоритет",
        "Группа запаса",
    }

    # Reuse style objects (creating per cell is very slow).
    font_data = font(size=9)
    border_data = border()
    align_left = align("left")
    align_right = align("right")
    fills_cache = {color: fill(color) for color in set(STATUS_COLORS.values()) | {COLORS["item_alt"], COLORS["white"], COLORS["group_bg"], COLORS["subgroup_bg"]}}
    font_cat = font(bold=True, size=10, color=COLORS["dark_blue"])
    font_sub = font(bold=True, size=9, color="2C3E50")

    last_col = len(cols)
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=last_col)
    h = ws.cell(1, 1, "ВСЕ ПОЗИЦИИ — ОПЕРАТИВНЫЙ УРОВЕНЬ")
    h.font = font(bold=True, size=13, color=COLORS["header_fg"])
    h.fill = fill(COLORS["dark_blue"])
    h.alignment = align("center")
    ws.row_dimensions[1].height = 26

    for j, (_, hdr, width) in enumerate(cols, 1):
        c = ws.cell(2, j, hdr)
        header_cell(c, hdr)
        ws.column_dimensions[get_column_letter(j)].width = width
    ws.row_dimensions[2].height = 28
    ws.auto_filter.ref = f"A2:{get_column_letter(last_col)}2"
    ws.freeze_panes = "A3"

    df_sorted = df.sort_values(
        ["Категория", "Подкатегория", "Группа", "Статус", "Сумма остатка"],
        ascending=[True, True, True, True, False],
    ).reset_index(drop=True)

    last_cat = None
    last_sub = None
    alt = False
    row_i = 3

    # iterrows is fine for small files; itertuples breaks on Cyrillic column names.
    for _, row in df_sorted.iterrows():
        cat = str(row.get("Категория", "") or "")
        sub = str(row.get("Подкатегория", "") or "")
        status = str(row.get("Статус", "") or "")

        if cat != last_cat:
            ws.merge_cells(start_row=row_i, start_column=1, end_row=row_i, end_column=last_col)
            gc = ws.cell(row_i, 1, f"  {cat or '— Без категории —'}")
            gc.font = font_cat
            gc.fill = fills_cache[COLORS["group_bg"]]
            gc.alignment = align_left
            gc.border = border_data
            row_i += 1
            last_cat = cat
            last_sub = None

        if sub and sub != last_sub:
            ws.merge_cells(start_row=row_i, start_column=1, end_row=row_i, end_column=last_col)
            sc = ws.cell(row_i, 1, f"      {sub}")
            sc.font = font_sub
            sc.fill = fills_cache[COLORS["subgroup_bg"]]
            sc.alignment = align_left
            sc.border = border_data
            row_i += 1
            last_sub = sub

        bg_key = STATUS_COLORS.get(status, COLORS["item_alt"] if alt else COLORS["white"])
        row_bg = fills_cache[bg_key]
        for j, (field, hdr, _) in enumerate(cols, 1):
            val = row.get(field, "")
            cell = ws.cell(row_i, j, val)
            cell.fill = row_bg
            cell.font = font_data
            cell.border = border_data
            cell.alignment = align_left if hdr in text_cols else align_right
            if isinstance(val, (int, float)) and not isinstance(val, bool):
                if hdr in money_cols:
                    cell.number_format = "#,##0.00"
                elif hdr in int_cols:
                    cell.number_format = "#,##0"
                elif hdr in float1_cols:
                    cell.number_format = "#,##0.0"
        row_i += 1
        alt = not alt


def write_return_sheet(ws: Worksheet, df: pd.DataFrame) -> None:
    from src.utils.logging_setup import get_logger

    log = get_logger(__name__)
    ws.sheet_view.showGridLines = False

    ret_df = (
        df[df["Сумма возврата"] > 0]
        .copy()
        .sort_values(["Категория", "Сумма возврата"], ascending=[True, False])
        .reset_index(drop=True)
    )
    log.info("Writing sheet 'К возврату' (%s rows)...", len(ret_df))

    cols = [
        ("Категория", "Категория", 22),
        ("Подкатегория", "Подкатегория", 22),
        ("Номенклатура", "Номенклатура", 40),
        ("Штрихкод", "Штрихкод", 16),
        ("Сегмент", "Сегмент", 22),
        ("Действие", "Действие", 34),
        ("Статус", "Статус", 14),
        ("Дней остатка", "Дней остатка", 12),
        ("Кон_кол", "Остаток, шт", 12),
        ("Сумма остатка", "Сумма остатка", 14),
        ("К возврату, шт", "К возврату, шт", 14),
        ("Сумма возврата", "Сумма возврата", 14),
    ]
    fields = [c[0] for c in cols]
    last_col = len(cols)

    ws.merge_cells(f"A1:{get_column_letter(last_col)}1")
    h = ws.cell(1, 1, f"К ВОЗВРАТУ ПОСТАВЩИКУ — {len(ret_df)} позиций (оперативный уровень)")
    h.font = font(bold=True, size=13, color=COLORS["header_fg"])
    h.fill = fill(COLORS["dark_blue"])
    h.alignment = align("center")
    ws.row_dimensions[1].height = 26

    for j, (_, hdr, width) in enumerate(cols, 1):
        c = ws.cell(2, j, hdr)
        header_cell(c, hdr)
        ws.column_dimensions[get_column_letter(j)].width = width
    ws.row_dimensions[2].height = 24
    ws.auto_filter.ref = f"A2:{get_column_letter(last_col)}2"
    ws.freeze_panes = "A3"

    status_fills = {
        "Нет движения": fill(COLORS["tl_gray_bg"]),
        "Критично": fill(COLORS["tl_red_bg"]),
        "Внимание": fill(COLORS["tl_yellow_bg"]),
    }
    segment_fills = {k: fill(v) for k, v in SEGMENT_COLORS.items()}
    # Status column index after adding Сегмент/Действие
    status_col = fields.index("Статус") + 1
    segment_col = fields.index("Сегмент") + 1 if "Сегмент" in fields else None
    action_col = fields.index("Действие") + 1 if "Действие" in fields else None
    qty_col = fields.index("К возврату, шт") + 1
    sum_col = fields.index("Сумма возврата") + 1

    if len(ret_df) >= _FAST_ROWS:
        values = ret_df.loc[:, fields].to_numpy().tolist()
        for i, row_vals in enumerate(values):
            excel_row = i + 3
            for j, val in enumerate(row_vals, 1):
                if val is None or (isinstance(val, float) and pd.isna(val)):
                    val = ""
                ws.cell(excel_row, j, val)
            status = str(row_vals[status_col - 1])
            bg = status_fills.get(status)
            if bg is not None:
                ws.cell(excel_row, status_col).fill = bg
            if segment_col:
                seg = str(row_vals[segment_col - 1])
                sbg = segment_fills.get(seg)
                if sbg is not None:
                    ws.cell(excel_row, segment_col).fill = sbg
                    if action_col:
                        ws.cell(excel_row, action_col).fill = sbg
            # Highlight money columns for return focus
            ws.cell(excel_row, sum_col).fill = fill(COLORS["tl_orange_bg"])
        total_row = len(values) + 3
    else:
        font_data = font(size=9)
        border_data = border()
        font_cat = font(bold=True, size=10, color=COLORS["dark_blue"])
        fill_cat = fill(COLORS["group_bg"])
        fill_alt = fill(COLORS["item_alt"])
        fill_white = fill(COLORS["white"])
        last_cat = None
        row_i = 3
        alt = False
        text_cols = {"Категория", "Подкатегория", "Номенклатура", "Штрихкод", "Статус"}
        for _, row in ret_df.iterrows():
            cat = str(row.get("Категория", "") or "")
            status = str(row.get("Статус", "") or "")
            if cat != last_cat:
                ws.merge_cells(start_row=row_i, start_column=1, end_row=row_i, end_column=last_col)
                gc = ws.cell(row_i, 1, f"  {cat or '— Без категории —'}")
                gc.font = font_cat
                gc.fill = fill_cat
                row_i += 1
                last_cat = cat
            row_bg = status_fills.get(status, fill_alt if alt else fill_white)
            for j, (field, hdr, _) in enumerate(cols, 1):
                val = row.get(field, "")
                cell = ws.cell(row_i, j, val)
                cell.fill = row_bg
                cell.font = font_data
                cell.border = border_data
                cell.alignment = align("left" if hdr in text_cols else "right")
                if isinstance(val, (int, float)) and not isinstance(val, bool):
                    if "сум" in hdr.lower() or "остаток" in hdr.lower():
                        cell.number_format = "#,##0.00"
                    else:
                        cell.number_format = "#,##0.0"
            row_i += 1
            alt = not alt
        total_row = row_i

    ws.cell(total_row, 1, "ИТОГО К ВОЗВРАТУ").font = font(bold=True, size=10)
    ws.cell(total_row, 1).fill = fill(COLORS["total_bg"])
    t9 = ws.cell(
        total_row,
        qty_col,
        round(float(ret_df["К возврату, шт"].sum()) if len(ret_df) else 0.0, 1),
    )
    t9.fill = fill(COLORS["total_bg"])
    t9.font = font(bold=True, size=10)
    t10 = ws.cell(
        total_row,
        sum_col,
        round(float(ret_df["Сумма возврата"].sum()) if len(ret_df) else 0.0, 0),
    )
    t10.fill = fill(COLORS["total_bg"])
    t10.font = font(bold=True, size=10)
    t10.number_format = "#,##0.00"
    ws.row_dimensions[total_row].height = 20
    log.info("Sheet 'К возврату' done.")


from src.services.report_bi_sheets import write_analytics_sheet, write_management_sheet


def build_workbook(
    df: pd.DataFrame,
    source_file: str,
    analysis_period_days: int = 30,
) -> Workbook:
    from src.core.metrics import compute_kpis
    from src.utils.logging_setup import get_logger

    log = get_logger(__name__)
    kpis = compute_kpis(df)
    log.info(
        "Building BI Excel for %s SKU (уровни: управленческий / аналитический / оперативный)...",
        len(df),
    )
    wb = Workbook()

    ws_m = wb.active
    ws_m.title = "1. Управленческий"
    log.info("Writing sheet '1. Управленческий'...")
    write_management_sheet(ws_m, df, kpis)

    ws_a = wb.create_sheet("2. Аналитический")
    log.info("Writing sheet '2. Аналитический'...")
    write_analytics_sheet(ws_a, df, kpis)

    ws_s = wb.create_sheet("3. Сводка")
    log.info("Writing sheet '3. Сводка'...")
    write_summary_sheet(ws_s, df, source_file, analysis_period_days=analysis_period_days)

    ws_all = wb.create_sheet("4. Все позиции")
    log.info("Writing sheet '4. Все позиции'...")
    write_all_items_sheet(ws_all, df)

    ws_ret = wb.create_sheet("5. К возврату")
    log.info("Writing sheet '5. К возврату'...")
    write_return_sheet(ws_ret, df)

    log.info("Excel workbook built (5 sheets, BI levels).")
    return wb
