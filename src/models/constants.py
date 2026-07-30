"""Excel visual theme + traffic-light risk palette."""

from __future__ import annotations

from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

COLORS = {
    "dark_blue": "1F3864",
    "mid_blue": "1F4E78",
    "light_blue": "D6E4F7",
    "pale_blue": "EBF3FB",
    "header_fg": "FFFFFF",
    "group_bg": "BDD7EE",
    "subgroup_bg": "DDEBF7",
    "item_alt": "F2F8FF",
    "critical": "FF4C4C",
    "warning": "FFD966",
    "ok": "C6EFCE",
    "no_move": "D9D9D9",
    "total_bg": "FFF2CC",
    "section_bg": "B4C7E7",
    "white": "FFFFFF",
    # Traffic lights / BI accents
    "tl_green": "2E7D32",
    "tl_green_bg": "C8E6C9",
    "tl_yellow": "F9A825",
    "tl_yellow_bg": "FFF9C4",
    "tl_orange": "EF6C00",
    "tl_orange_bg": "FFE0B2",
    "tl_red": "C62828",
    "tl_red_bg": "FFCDD2",
    "tl_gray": "616161",
    "tl_gray_bg": "EEEEEE",
    "ai_bg": "E8EAF6",
    "ai_accent": "3949AB",
    "card_border": "90A4AE",
}

THIN = Side(style="thin", color="BFBFBF")
MED = Side(style="medium", color="1F3864")

STATUS_COLORS = {
    "Нет движения": COLORS["tl_gray_bg"],
    "Критично": COLORS["tl_red_bg"],
    "Внимание": COLORS["tl_yellow_bg"],
    "OK": COLORS["tl_green_bg"],
}

SEGMENT_COLORS = {
    "Без движения": COLORS["tl_gray_bg"],
    "Критически избыточный": COLORS["tl_red_bg"],
    "Избыточный запас": COLORS["tl_orange_bg"],
    "Медленная оборачиваемость": COLORS["tl_yellow_bg"],
    "Норма": COLORS["tl_green_bg"],
}

SEGMENT_LIGHT = {
    "Без движения": "⚫ СЕРЫЙ",
    "Критически избыточный": "🔴 КРАСНЫЙ",
    "Избыточный запас": "🟠 ОРАНЖЕВЫЙ",
    "Медленная оборачиваемость": "🟡 ЖЁЛТЫЙ",
    "Норма": "🟢 ЗЕЛЁНЫЙ",
}

PRIORITY_COLORS = {
    "Высокий": COLORS["tl_red_bg"],
    "Средний": COLORS["tl_yellow_bg"],
    "Нет": COLORS["tl_green_bg"],
}

RISK_LEVEL_STYLE = {
    "Критический": (COLORS["tl_red"], COLORS["tl_red_bg"], "🔴"),
    "Высокий": (COLORS["tl_orange"], COLORS["tl_orange_bg"], "🟠"),
    "Средний": (COLORS["tl_yellow"], COLORS["tl_yellow_bg"], "🟡"),
    "Низкий": (COLORS["tl_green"], COLORS["tl_green_bg"], "🟢"),
}

STOCK_GROUP_ORDER = [
    "Нет движения",
    "свыше 300 дней",
    "210-300 дней",
    "90-210 дней",
    "до 90 дней",
]

STOCK_GROUP_RECOMMENDATIONS = {
    "Нет движения": "Срочный возврат (50% остатка)",
    "до 90 дней": "Норма — продолжить заказы",
    "90-210 дней": "Снизить объём заказов",
    "210-300 дней": "Приостановить заказы, частичный возврат",
    "свыше 300 дней": "Полный возврат / переговоры с поставщиком",
}

COVER_BUCKET_COLORS = {
    "0–30": COLORS["tl_green_bg"],
    "31–60": COLORS["tl_green_bg"],
    "61–90": COLORS["tl_yellow_bg"],
    "91–180": COLORS["tl_orange_bg"],
    "180+": COLORS["tl_red_bg"],
    "Нет продаж": COLORS["tl_gray_bg"],
}


def border() -> Border:
    return Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def border_med() -> Border:
    return Border(left=MED, right=MED, top=MED, bottom=MED)


def fill(color: str) -> PatternFill:
    return PatternFill("solid", fgColor=color)


def font(bold: bool = False, size: int = 10, color: str = "000000", name: str = "Calibri") -> Font:
    return Font(name=name, bold=bold, size=size, color=color)


def align(h: str = "left", v: str = "center", wrap: bool = False) -> Alignment:
    return Alignment(horizontal=h, vertical=v, wrap_text=wrap)


def header_cell(cell, text, bg=None, fg=None, size=10, bold=True) -> None:
    bg = bg or COLORS["mid_blue"]
    fg = fg or COLORS["header_fg"]
    cell.value = text
    cell.font = font(bold=bold, size=size, color=fg)
    cell.fill = fill(bg)
    cell.alignment = align("center", wrap=True)
    cell.border = border()


def paint_row(ws, row: int, start_col: int, end_col: int, color: str) -> None:
    bg = fill(color)
    for col in range(start_col, end_col + 1):
        ws.cell(row, col).fill = bg
        ws.cell(row, col).border = border()
