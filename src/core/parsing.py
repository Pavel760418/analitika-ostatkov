"""Source Excel parsing and row normalization."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from config.settings import Settings, get_settings


def to_num(x: Any) -> float:
    """Convert cell value to float; invalid / empty values become 0.0."""
    if pd.isna(x):
        return 0.0
    if isinstance(x, (int, float, np.integer, np.floating)):
        return float(x)
    s = str(x).strip().replace(" ", "").replace(",", ".")
    if s in {"", "-", "nan", "None"}:
        return 0.0
    try:
        return float(s)
    except Exception:
        return 0.0


def clean_text(x: Any) -> str:
    if pd.isna(x):
        return ""
    return str(x).strip()


def validate_source_columns(raw: pd.DataFrame) -> None:
    if raw.shape[1] < 9:
        raise ValueError(
            f"В файле найдено только {raw.shape[1]} столбцов.\n"
            f"Ожидалось минимум 9."
        )


def parse_items(raw: pd.DataFrame, settings: Settings | None = None) -> pd.DataFrame:
    """
    Parse hierarchical 1C-like turnover sheet into flat item rows.

    Expected layout (0-based columns):
      1: unused / service
      2: category (level 1 header row)
      3: name / subcategory / group
      4: barcode
      5-12: begin qty/sum, in qty/sum, out qty/sum, end qty/sum
    """
    settings = settings or get_settings()
    items: list[dict] = []
    lvl1 = ""
    lvl2 = ""
    lvl3 = ""
    barcode_min = settings.barcode_min_length

    for i in range(len(raw)):
        c1 = clean_text(raw.iat[i, 1]) if raw.shape[1] > 1 else ""
        c2 = clean_text(raw.iat[i, 2]) if raw.shape[1] > 2 else ""
        c3 = clean_text(raw.iat[i, 3]) if raw.shape[1] > 3 else ""
        c4 = clean_text(raw.iat[i, 4]) if raw.shape[1] > 4 else ""
        n5 = to_num(raw.iat[i, 5]) if raw.shape[1] > 5 else 0
        n6 = to_num(raw.iat[i, 6]) if raw.shape[1] > 6 else 0
        n7 = to_num(raw.iat[i, 7]) if raw.shape[1] > 7 else 0
        n8 = to_num(raw.iat[i, 8]) if raw.shape[1] > 8 else 0
        n9 = to_num(raw.iat[i, 9]) if raw.shape[1] > 9 else 0
        n10 = to_num(raw.iat[i, 10]) if raw.shape[1] > 10 else 0
        n11 = to_num(raw.iat[i, 11]) if raw.shape[1] > 11 else 0
        n12 = to_num(raw.iat[i, 12]) if raw.shape[1] > 12 else 0

        # c1 is reserved for layout compatibility with source exports.
        _ = c1

        has_num = any(x != 0 for x in [n5, n6, n7, n8, n9, n10, n11, n12])

        if c2 and not c3 and not c4 and has_num:
            lvl1 = c2
            lvl2 = ""
            lvl3 = ""
            continue

        if c3 and not c4 and has_num:
            if not lvl2:
                lvl2 = c3
            else:
                lvl3 = c3
            continue

        name = c3
        barcode = c4

        if not name or not barcode:
            continue
        if not barcode.isdigit() or len(barcode) < barcode_min:
            continue

        qty_begin, sum_begin = n5, n6
        qty_in, sum_in = n7, n8
        qty_out, sum_out = n9, n10
        qty_end, sum_end = n11, n12

        if all(
            v == 0
            for v in [
                qty_begin,
                sum_begin,
                qty_in,
                sum_in,
                qty_out,
                sum_out,
                qty_end,
                sum_end,
            ]
        ):
            continue

        price = 0.0
        for q, s in [
            (qty_begin, sum_begin),
            (qty_in, sum_in),
            (qty_out, sum_out),
            (qty_end, sum_end),
        ]:
            if q > 0 and s > 0:
                price = round(s / q, 2)
                break

        items.append(
            {
                "Категория": lvl1,
                "Подкатегория": lvl2,
                "Группа": lvl3,
                "Номенклатура": name,
                "Штрихкод": barcode,
                "Цена": price,
                "Нач_кол": qty_begin,
                "Нач_сум": sum_begin,
                "Приход_кол": qty_in,
                "Приход_сум": sum_in,
                "Расход_кол": qty_out,
                "Расход_сум": sum_out,
                "Кон_кол": qty_end,
                "Кон_сум": sum_end,
            }
        )

    return pd.DataFrame(items)
