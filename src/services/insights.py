"""Management-layer / AI-agent insights and action prioritization."""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from src.core.metrics import (
    SEGMENT_CRITICAL_EXCESS,
    SEGMENT_EXCESS,
    SEGMENT_NO_MOVE,
    SEGMENT_NORMAL,
    SEGMENT_SLOW,
)


@dataclass
class ScoredRisk:
    severity: str  # Критический / Высокий / Средний / Низкий
    title: str
    detail: str
    metric_hint: str = ""


@dataclass
class ManagementBrief:
    headlines: list[str]
    risks: list[str]
    actions: list[str]
    focus_categories: list[dict]
    priority_table: pd.DataFrame
    overall_risk: str = "Средний"
    traffic_kpis: list[dict] = field(default_factory=list)
    scored_risks: list[ScoredRisk] = field(default_factory=list)
    agent_verdict: str = ""
    agent_narrative: list[str] = field(default_factory=list)
    decision_matrix: list[dict] = field(default_factory=list)


def _overall_risk(kpis: dict) -> str:
    red_pct = float(kpis.get("red_zone_pct", 0) or 0)
    no_move_pct = float(kpis.get("no_move_pct", 0) or 0)
    ret_share = 0.0
    stock = float(kpis.get("stock_sum", 0) or 0)
    if stock > 0:
        ret_share = float(kpis.get("return_sum", 0) or 0) / stock * 100
    score = 0
    if red_pct >= 40 or no_move_pct >= 25 or ret_share >= 25:
        score = 3
    elif red_pct >= 25 or no_move_pct >= 15 or ret_share >= 15:
        score = 2
    elif red_pct >= 10 or no_move_pct >= 8 or ret_share >= 8:
        score = 1
    return {0: "Низкий", 1: "Средний", 2: "Высокий", 3: "Критический"}[score]


def _traffic_kpis(kpis: dict) -> list[dict]:
    stock = max(float(kpis.get("stock_sum", 0) or 0), 1.0)
    ret_share = float(kpis.get("return_sum", 0) or 0) / stock * 100
    items = [
        (
            "Доля красной зоны",
            f"{kpis.get('red_zone_pct', 0)}%",
            float(kpis.get("red_zone_pct", 0) or 0),
            (10, 25, 40),
        ),
        (
            "Доля без движения",
            f"{kpis.get('no_move_pct', 0)}%",
            float(kpis.get("no_move_pct", 0) or 0),
            (8, 15, 25),
        ),
        (
            "Доля завышенных запасов",
            f"{kpis.get('excess_pct', 0)}%",
            float(kpis.get("excess_pct", 0) or 0),
            (10, 20, 35),
        ),
        (
            "Доля потенциала возврата в остатке",
            f"{ret_share:.1f}%",
            ret_share,
            (8, 15, 25),
        ),
        (
            "Ср. дни покрытия",
            f"{kpis.get('avg_cover_days', 0)}",
            float(kpis.get("avg_cover_days", 0) or 0),
            (45, 90, 180),
        ),
    ]
    out = []
    for name, display, value, (g, y, r) in items:
        if value < g:
            light, level = "🟢", "Норма"
        elif value < y:
            light, level = "🟡", "Внимание"
        elif value < r:
            light, level = "🟠", "Риск"
        else:
            light, level = "🔴", "Критично"
        out.append(
            {
                "Показатель": name,
                "Значение": display,
                "Светофор": light,
                "Уровень": level,
                "_value": value,
            }
        )
    return out


def build_management_brief(df: pd.DataFrame, kpis: dict, top_n: int = 8) -> ManagementBrief:
    """Build decision-oriented AI/management narrative from enriched SKU frame."""
    total = kpis.get("total", 0) or len(df)
    headlines: list[str] = []
    risks: list[str] = []
    actions: list[str] = []
    scored: list[ScoredRisk] = []
    narrative: list[str] = []

    if total == 0:
        return ManagementBrief(
            headlines=["Нет данных для управленческих выводов."],
            risks=[],
            actions=["Загрузите корректную выгрузку товарооборота."],
            focus_categories=[],
            priority_table=pd.DataFrame(),
            overall_risk="Низкий",
            agent_verdict="Недостаточно данных для оценки.",
        )

    overall = _overall_risk(kpis)
    traffic = _traffic_kpis(kpis)

    headlines.append(
        f"В анализе {total:,} SKU; красная зона — "
        f"{kpis.get('red_zone_count', 0):,} SKU ({kpis.get('red_zone_pct', 0)}%)."
    )
    headlines.append(
        f"Остаток {kpis.get('stock_sum', 0):,.0f} руб.; "
        f"потенциал возврата {kpis.get('return_sum', 0):,.0f} руб.; "
        f"излишек к нормативу {kpis.get('excess_sum', 0):,.0f} руб."
    )
    if kpis.get("no_move_count", 0):
        headlines.append(
            f"Без движения: {kpis['no_move_count']:,} SKU ({kpis.get('no_move_pct', 0)}%) — "
            "прямой риск заморозки оборотного капитала."
        )
    headlines.append(f"Интегральный уровень риска портфеля остатков: {overall}.")

    # Scored risks
    if float(kpis.get("no_move_pct", 0) or 0) >= 10:
        sev = "Критический" if kpis.get("no_move_pct", 0) >= 25 else "Высокий"
        scored.append(
            ScoredRisk(
                sev,
                "Dead stock / товары без движения",
                "Значимая доля SKU без расхода в периоде. Капитал заморожен, нужна кампания возвратов и стоп повторных закупок.",
                f"{kpis.get('no_move_pct', 0)}% SKU",
            )
        )
        risks.append("Высокая доля SKU без движения — капитал заморожен в неликвидах.")
    if float(kpis.get("excess_pct", 0) or 0) >= 15:
        sev = "Критический" if kpis.get("excess_pct", 0) >= 35 else "Высокий"
        scored.append(
            ScoredRisk(
                sev,
                "Сверхнормативные / избыточные запасы",
                "Большой блок SKU с покрытием выше критического порога. Нужны снижение закупок, частичный возврат и распродажа.",
                f"{kpis.get('excess_pct', 0)}% SKU",
            )
        )
        risks.append("Существенная доля избыточных / критически избыточных запасов.")
    if float(kpis.get("avg_cover_days", 0) or 0) > 90:
        scored.append(
            ScoredRisk(
                "Средний" if kpis.get("avg_cover_days", 0) < 180 else "Высокий",
                "Слабая оборачиваемость",
                "Средние дни покрытия по движущимся SKU выше целевого коридора — запас «перегрет» относительно спроса.",
                f"{kpis.get('avg_cover_days', 0)} дн.",
            )
        )
        risks.append(
            f"Средние дни покрытия ≈ {kpis.get('avg_cover_days')} — оборачиваемость ниже целевой."
        )
    stock = max(float(kpis.get("stock_sum", 0) or 0), 1.0)
    ret_share = float(kpis.get("return_sum", 0) or 0) / stock
    if ret_share > 0.1:
        scored.append(
            ScoredRisk(
                "Высокий" if ret_share > 0.2 else "Средний",
                "Высокий потенциал возврата",
                "Расчётный возврат превышает 10% стоимости остатка. Требуется приоритизация поставщиков и согласованный план возвратов.",
                f"{ret_share * 100:.1f}% остатка",
            )
        )
        risks.append("Потенциал возврата >10% стоимости остатка — нужна приоритизация поставщиков.")
    if not scored:
        scored.append(
            ScoredRisk(
                "Низкий",
                "Системных критичных рисков не выявлено",
                "Держите точечный контроль красной зоны и регулярный мониторинг оборачиваемости.",
                "ok",
            )
        )
        risks.append("Критичных системных рисков не выявлено; точечный контроль красной зоны.")

    # Categories
    cat = (
        df.groupby("Категория", dropna=False)
        .agg(
            sku=("Номенклатура", "count"),
            stock=("Сумма остатка", "sum"),
            ret=("Сумма возврата", "sum"),
            excess=("Сумма излишка", "sum"),
            red=(
                "Сегмент",
                lambda s: int(s.isin([SEGMENT_NO_MOVE, SEGMENT_EXCESS, SEGMENT_CRITICAL_EXCESS]).sum()),
            ),
        )
        .reset_index()
        .sort_values(["ret", "excess", "stock"], ascending=False)
    )
    focus = []
    for _, r in cat.head(top_n).iterrows():
        name = str(r["Категория"]) or "— Без категории —"
        red_share = (int(r["red"]) / max(int(r["sku"]), 1)) * 100
        if red_share >= 40 or float(r["ret"]) > stock * 0.05:
            cat_light = "🔴"
        elif red_share >= 20 or float(r["ret"]) > 0:
            cat_light = "🟠"
        elif red_share >= 10:
            cat_light = "🟡"
        else:
            cat_light = "🟢"
        focus.append(
            {
                "Светофор": cat_light,
                "Категория": name,
                "SKU": int(r["sku"]),
                "Остаток, руб.": round(float(r["stock"]), 0),
                "К возврату, руб.": round(float(r["ret"]), 0),
                "Излишек, руб.": round(float(r["excess"]), 0),
                "Красная зона, SKU": int(r["red"]),
                "Доля красной зоны, %": round(red_share, 1),
            }
        )
        if float(r["ret"]) > 0 or int(r["red"]) > 0:
            actions.append(
                f"Категория «{name}»: возврат {float(r['ret']):,.0f} руб., красная зона {int(r['red'])} SKU."
            )

    no_move = int((df["Сегмент"] == SEGMENT_NO_MOVE).sum()) if "Сегмент" in df.columns else 0
    crit = int((df["Сегмент"] == SEGMENT_CRITICAL_EXCESS).sum()) if "Сегмент" in df.columns else 0
    excess = int((df["Сегмент"] == SEGMENT_EXCESS).sum()) if "Сегмент" in df.columns else 0
    slow = int((df["Сегмент"] == SEGMENT_SLOW).sum()) if "Сегмент" in df.columns else 0
    normal = int((df["Сегмент"] == SEGMENT_NORMAL).sum()) if "Сегмент" in df.columns else 0

    if no_move:
        actions.insert(0, f"Инициировать возврат / переговоры по {no_move:,} SKU без движения.")
    if crit:
        actions.insert(1, f"Распродажа + стоп закупок по {crit:,} критически избыточным SKU.")
    if excess:
        actions.append(f"Снизить закупки и частично вернуть по {excess:,} избыточным SKU.")
    if slow:
        actions.append(f"КМ: пересмотреть нормативы и объём заказов по {slow:,} медленным SKU.")

    seen: set[str] = set()
    actions = [a for a in actions if not (a in seen or seen.add(a))][:12]

    # Decision matrix by segment
    decision_matrix = []
    for seg, light, owner, action in [
        (SEGMENT_NO_MOVE, "⚫", "Закупки / поставщик", "Возврат 50% остатка, стоп закупки"),
        (SEGMENT_CRITICAL_EXCESS, "🔴", "КМ + маркетинг", "Распродажа + стоп/снижение закупки"),
        (SEGMENT_EXCESS, "🟠", "Закупки", "Снизить заказ, частичный возврат"),
        (SEGMENT_SLOW, "🟡", "КМ", "Пересмотреть норматив и глубину запаса"),
        (SEGMENT_NORMAL, "🟢", "Операции", "Контроль, без эскалации"),
    ]:
        cnt = int((df["Сегмент"] == seg).sum()) if "Сегмент" in df.columns else 0
        mon = float(df.loc[df["Сегмент"] == seg, "Сумма остатка"].sum()) if "Сегмент" in df.columns else 0.0
        decision_matrix.append(
            {
                "Светофор": light,
                "Сегмент": seg,
                "SKU": cnt,
                "Остаток, руб.": round(mon, 0),
                "Ответственный": owner,
                "Решение": action,
            }
        )

    # AI narrative
    top_cat = focus[0]["Категория"] if focus else "—"
    verdict = (
        f"AI-агент: интегральный риск портфеля — «{overall}». "
        f"Фокус №1: категория «{top_cat}». "
        f"К возврату {kpis.get('return_sum', 0):,.0f} руб.; "
        f"замороженный капитал (оценка) {kpis.get('frozen_capital', 0):,.0f} руб."
    )
    narrative = [
        f"Структура качества: норма {normal:,} · медленные {slow:,} · избыток {excess:,} · "
        f"крит. избыток {crit:,} · без движения {no_move:,}.",
        "Приоритет управления: сначала dead stock (без движения), затем критический избыток, "
        "затем корректировка закупок по избыточным и медленным SKU.",
        "Операционный контур: лист «5. К возврату» — для работы с поставщиком; "
        "лист «4. Все позиции» — для фильтрации по сегменту и действию.",
        "Контроль эффекта: через 1 период сравнить долю красной зоны, сумму возврата и ср. дни покрытия.",
    ]
    if ret_share > 0.15:
        narrative.append(
            "Доля возврата в остатке высокая — имеет смысл эскалировать на уровень коммерческого директора "
            "и согласовать квоты возврата по топ-поставщикам."
        )

    priority_cols = [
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
    available = [c for c in priority_cols if c in df.columns]
    priority = (
        df[df["Приоритет"].isin(["Высокий", "Средний"])][available]
        .sort_values(["Сумма возврата", "Сумма излишка", "Сумма остатка"], ascending=False)
        .head(30)
        .reset_index(drop=True)
    )

    return ManagementBrief(
        headlines=headlines,
        risks=risks,
        actions=actions,
        focus_categories=focus,
        priority_table=priority,
        overall_risk=overall,
        traffic_kpis=traffic,
        scored_risks=scored,
        agent_verdict=verdict,
        agent_narrative=narrative,
        decision_matrix=decision_matrix,
    )
