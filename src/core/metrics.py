"""Stock cover metrics, segments and KPI aggregates."""

from __future__ import annotations

import pandas as pd

from config.settings import Settings, get_settings

# User-facing inventory health segments (CAT / BI model).
SEGMENT_NO_MOVE = "Без движения"
SEGMENT_SLOW = "Медленная оборачиваемость"
SEGMENT_NORMAL = "Норма"
SEGMENT_EXCESS = "Избыточный запас"
SEGMENT_CRITICAL_EXCESS = "Критически избыточный"

ACTION_RETURN = "Возврат / переговоры с поставщиком"
ACTION_SELL_STOP = "Распродажа + стоп/снижение закупки"
ACTION_REDUCE_BUY = "Снизить объём закупок, частичный возврат"
ACTION_REVIEW_NORM = "Пересмотреть норматив и объём заказов"
ACTION_MONITOR = "Контроль — в пределах нормы"

COVER_BUCKETS_ORDER = [
    "0–30",
    "31–60",
    "61–90",
    "91–180",
    "180+",
    "Нет продаж",
]


def _cover_bucket(days: float, no_movement: bool, sentinel: float) -> str:
    """
    Days-of-cover buckets (proxy for aging when last-sale date is unavailable).

    This is NOT calendar aging by last movement date — see docs.
    """
    if no_movement or days >= sentinel:
        return "Нет продаж"
    if days <= 30:
        return "0–30"
    if days <= 60:
        return "31–60"
    if days <= 90:
        return "61–90"
    if days <= 180:
        return "91–180"
    return "180+"


def _segment(row: pd.Series, settings: Settings) -> str:
    if row["no_movement"]:
        return SEGMENT_NO_MOVE
    d = float(row["Дней остатка"])
    if d > settings.group_high_max_days:
        return SEGMENT_CRITICAL_EXCESS
    if row["Статус"] == "Критично":
        return SEGMENT_EXCESS
    if row["Статус"] == "Внимание":
        return SEGMENT_SLOW
    return SEGMENT_NORMAL


def _action(segment: str) -> str:
    return {
        SEGMENT_NO_MOVE: ACTION_RETURN,
        SEGMENT_CRITICAL_EXCESS: ACTION_SELL_STOP,
        SEGMENT_EXCESS: ACTION_REDUCE_BUY,
        SEGMENT_SLOW: ACTION_REVIEW_NORM,
        SEGMENT_NORMAL: ACTION_MONITOR,
    }.get(segment, ACTION_MONITOR)


def enrich_with_metrics(
    df: pd.DataFrame,
    settings: Settings | None = None,
    norm_days: int | None = None,
    analysis_period_days: int | None = None,
) -> pd.DataFrame:
    """
    Add cover days, status, priority, excess, return recommendations,
    BI segment, recommended action, cover bucket and ABC by stock value.
    """
    settings = settings or get_settings()
    period = analysis_period_days if analysis_period_days is not None else settings.analysis_period_days
    norm = norm_days if norm_days is not None else settings.norm_days
    if period <= 0:
        raise ValueError("analysis_period_days must be > 0")
    if norm < 0:
        raise ValueError("norm_days must be >= 0")

    out = df.copy()
    out["Сумма остатка"] = out["Кон_сум"].fillna(0)
    out["Остаток кон, шт"] = out["Кон_кол"].fillna(0)
    out["Расход, шт"] = out["Расход_кол"].fillna(0)
    out["Продаж_в_день"] = out["Расход, шт"] / float(period)

    def calc_days(row):
        if row["Продаж_в_день"] > 0:
            return round(row["Остаток кон, шт"] / row["Продаж_в_день"], 1)
        return settings.no_sales_days_sentinel

    def stock_group(row):
        if row["no_movement"]:
            return "Нет движения"
        d = row["Дней остатка"]
        if d <= settings.group_ok_max_days:
            return "до 90 дней"
        if d <= settings.group_mid_max_days:
            return "90-210 дней"
        if d <= settings.group_high_max_days:
            return "210-300 дней"
        return "свыше 300 дней"

    def get_status(row):
        if row["no_movement"]:
            return "Нет движения"
        d = row["Дней остатка"]
        if d > settings.status_critical_days:
            return "Критично"
        if d > settings.status_attention_days:
            return "Внимание"
        return "OK"

    def get_priority(row):
        if row["Статус"] in ("Нет движения", "Критично"):
            return "Высокий"
        if row["Статус"] == "Внимание":
            return "Средний"
        return "Нет"

    def get_return_qty(row):
        if row["Статус"] == "Нет движения":
            return round(row["Остаток кон, шт"] * settings.return_ratio_no_movement, 1)
        if row["Статус"] == "Критично":
            return round(row["Излишек, шт"] * settings.return_ratio_critical, 1)
        return 0.0

    out["Дней остатка"] = out.apply(calc_days, axis=1)
    out["no_movement"] = out["Расход, шт"] <= 0
    out["Группа запаса"] = out.apply(stock_group, axis=1)
    out["Статус"] = out.apply(get_status, axis=1)
    out["Приоритет"] = out.apply(get_priority, axis=1)
    out["Норматив, шт"] = (out["Расход, шт"] / float(period) * norm).round(1)
    out["Излишек, шт"] = (out["Остаток кон, шт"] - out["Норматив, шт"]).clip(lower=0).round(1)
    out["Сумма излишка"] = (out["Излишек, шт"] * out["Цена"]).round(2)
    out["К возврату, шт"] = out.apply(get_return_qty, axis=1)
    out["Сумма возврата"] = (out["К возврату, шт"] * out["Цена"]).round(2)

    out["Сегмент"] = out.apply(lambda r: _segment(r, settings), axis=1)
    out["Действие"] = out["Сегмент"].map(_action)
    out["Кандидат на возврат"] = out["Сумма возврата"] > 0
    out["Корзина покрытия"] = [
        _cover_bucket(d, nm, settings.no_sales_days_sentinel)
        for d, nm in zip(out["Дней остатка"], out["no_movement"])
    ]

    # ABC by stock value (A≈80%, B≈15%, C≈5% of cumulative stock sum).
    out = out.sort_values("Сумма остатка", ascending=False).reset_index(drop=True)
    total_stock = float(out["Сумма остатка"].sum())
    if total_stock > 0:
        cumshare = out["Сумма остатка"].cumsum() / total_stock
        out["ABC_остаток"] = [
            "A" if x <= 0.80 else "B" if x <= 0.95 else "C" for x in cumshare
        ]
    else:
        out["ABC_остаток"] = "C"

    return out


def compute_kpis(df: pd.DataFrame) -> dict:
    """Aggregate KPI block used by UI and Excel summary."""
    total = len(df)
    stock_sum = float(df["Сумма остатка"].sum()) if total else 0.0
    stock_qty = float(df["Остаток кон, шт"].sum()) if total else 0.0
    return_sum = float(df["Сумма возврата"].sum()) if total else 0.0
    excess_sum = float(df["Сумма излишка"].sum()) if total else 0.0
    problem = int(df["Статус"].isin(["Нет движения", "Критично"]).sum()) if total else 0
    ok_count = int((df["Статус"] == "OK").sum()) if total else 0

    no_move = int(df["no_movement"].sum()) if total and "no_movement" in df.columns else 0
    if total and "Сегмент" in df.columns:
        excess_cnt = int(
            df["Сегмент"].isin([SEGMENT_EXCESS, SEGMENT_CRITICAL_EXCESS]).sum()
        )
        red_zone = int(
            df["Сегмент"].isin(
                [SEGMENT_NO_MOVE, SEGMENT_EXCESS, SEGMENT_CRITICAL_EXCESS]
            ).sum()
        )
    else:
        excess_cnt = int((df["Статус"] == "Критично").sum()) if total else 0
        red_zone = problem

    # Average cover days excluding no-sales sentinel.
    avg_cover = 0.0
    if total and "Дней остатка" in df.columns:
        moving = df.loc[~df["no_movement"], "Дней остатка"] if "no_movement" in df.columns else df["Дней остатка"]
        avg_cover = float(moving.mean()) if len(moving) else 0.0

    if total and "Сегмент" in df.columns:
        frozen = float(
            df.loc[
                df["Сегмент"].isin(
                    [SEGMENT_NO_MOVE, SEGMENT_EXCESS, SEGMENT_CRITICAL_EXCESS]
                ),
                "Сумма остатка",
            ].sum()
        )
    elif total and "no_movement" in df.columns:
        frozen = float(df.loc[df["no_movement"], "Сумма остатка"].sum())
    else:
        frozen = 0.0

    return {
        "total": total,
        "stock_qty": stock_qty,
        "stock_sum": stock_sum,
        "return_sum": return_sum,
        "excess_sum": excess_sum,
        "problem": problem,
        "ok_count": ok_count,
        "problem_pct": round(problem / total * 100, 1) if total else 0.0,
        "ok_pct": round(ok_count / total * 100, 1) if total else 0.0,
        "no_move_count": no_move,
        "no_move_pct": round(no_move / total * 100, 1) if total else 0.0,
        "excess_count": excess_cnt,
        "excess_pct": round(excess_cnt / total * 100, 1) if total else 0.0,
        "red_zone_count": red_zone,
        "red_zone_pct": round(red_zone / total * 100, 1) if total else 0.0,
        "avg_cover_days": round(avg_cover, 1),
        "frozen_capital": round(frozen, 2),
    }
