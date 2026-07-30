"""
Streamlit BI: Аналитика остатков — без движения, излишки, оборачиваемость.

Три уровня представления:
  1) Управленческий — выводы и решения
  2) Аналитический — KPI, сегменты, визуализации
  3) Оперативный — SKU, фильтры, Excel

Запуск: streamlit run app.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config.settings import get_settings
from src.core.metrics import COVER_BUCKETS_ORDER
from src.services.analysis import run_analysis
from src.services.insights import build_management_brief
from src.utils.logging_setup import get_logger

logger = get_logger(__name__)
settings = get_settings()

st.set_page_config(
    page_title="Аналитика остатков: без движения, излишки, оборачиваемость",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# BI color accents (status logic for captions / markdown).
COLOR_OK = "#2E7D32"
COLOR_WARN = "#F9A825"
COLOR_RISK = "#EF6C00"
COLOR_CRIT = "#C62828"


def _fmt_money(v: float) -> str:
    return f"{v:,.0f}".replace(",", " ")


def _fmt_num(v: float, digits: int = 0) -> str:
    if digits == 0:
        return f"{v:,.0f}".replace(",", " ")
    return f"{v:,.{digits}f}".replace(",", " ")


def _inject_css() -> None:
    st.markdown(
        """
        <style>
        div[data-testid="stMetric"] {
            background: #F7FAFC;
            border: 1px solid #E2E8F0;
            border-radius: 8px;
            padding: 10px 12px;
        }
        .block-hint {
            color: #4A5568;
            font-size: 0.95rem;
            margin-bottom: 0.75rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_positioning() -> None:
    st.markdown(
        """
**Это не просто отчёт по остаткам.**

Инструмент аналитики **качества товарных остатков**: оборачиваемость, товары без движения (dead stock),
завышенные и сверхнормативные запасы, риск заморозки оборотного капитала, потенциал возврата,
а также приоритизация действий для категорийного менеджмента и закупок
(возврат, распродажа, перераспределение, корректировка закупок).
"""
    )


def render_methodology(period: int, norm: int) -> None:
    st.markdown(
        f"""
### Методика (кратко)

| Параметр | Значение сейчас | На что влияет |
|----------|----------------:|---------------|
| Период анализа | **{period} дн.** | Продажи/день = расход ÷ период; дни покрытия = остаток ÷ продажи/день |
| Норматив запаса | **{norm} дн.** | Норматив шт. и сумма излишка |

Изменение **периода анализа** пересчитывает оборачиваемость и все производные статусы.
Изменение **норматива** влияет на излишек и (для статуса «Критично») на объём к возврату.

### Три уровня BI

1. **Управленческий** — что делать: риски, очаги, приоритетные решения.
2. **Аналитический** — где проблема и какого масштаба: KPI, сегменты, графики, категории.
3. **Оперативный** — что именно на SKU: фильтры, таблица, Excel-выгрузка.

### Сегменты качества остатков

- **Без движения** — расход = 0  
- **Медленная оборачиваемость** — дни покрытия выше порога внимания  
- **Норма** — в целевом коридоре  
- **Избыточный запас** — сверх критического порога дней  
- **Критически избыточный** — крайне высокий cover (свыше верхнего bucket)  
- **Кандидат на возврат** — отдельный признак при ненулевой сумме возврата  

### Ограничения и следующий этап

- **Корзина покрытия** — это days-of-cover buckets, а не календарный aging по дате последней продажи
  (даты последнего движения в текущей выгрузке нет; true aging — потенциал следующего этапа).
- **ABC** строится по сумме остатка; **XYZ** по вариативности спроса не считается (нет временного ряда).
- Бренды / поставщики в агрегатах появятся, когда эти поля будут в исходных данных.
"""
    )


def apply_filters(df: pd.DataFrame) -> pd.DataFrame:
    """Operational filters in sidebar (applied after analysis)."""
    st.sidebar.markdown("---")
    st.sidebar.subheader("Фильтры результатов")

    cats = sorted(df["Категория"].fillna("").unique().tolist())
    segs = sorted(df["Сегмент"].fillna("").unique().tolist()) if "Сегмент" in df.columns else []
    priorities = sorted(df["Приоритет"].fillna("").unique().tolist())

    sel_cats = st.sidebar.multiselect("Категории", cats, default=[])
    sel_segs = st.sidebar.multiselect("Сегменты", segs, default=[]) if segs else []
    sel_prio = st.sidebar.multiselect("Приоритет", priorities, default=[])
    only_return = st.sidebar.checkbox("Только кандидаты на возврат", value=False)
    query = st.sidebar.text_input("Поиск SKU / штрихкод", "")

    out = df
    if sel_cats:
        out = out[out["Категория"].fillna("").isin(sel_cats)]
    if sel_segs and "Сегмент" in out.columns:
        out = out[out["Сегмент"].fillna("").isin(sel_segs)]
    if sel_prio:
        out = out[out["Приоритет"].fillna("").isin(sel_prio)]
    if only_return and "Кандидат на возврат" in out.columns:
        out = out[out["Кандидат на возврат"]]
    if query.strip():
        q = query.strip().lower()
        mask = (
            out["Номенклатура"].astype(str).str.lower().str.contains(q, na=False)
            | out["Штрихкод"].astype(str).str.contains(q, na=False)
        )
        out = out[mask]
    return out


def render_kpi_strip(kpis: dict) -> None:
    r1 = st.columns(4)
    r1[0].metric("SKU в анализе", f"{kpis['total']:,}")
    r1[1].metric("Остаток, шт", _fmt_num(kpis.get("stock_qty", 0)))
    r1[2].metric("Остаток, руб.", _fmt_money(kpis["stock_sum"]))
    r1[3].metric(
        "Потенциал возврата, руб.",
        _fmt_money(kpis["return_sum"]),
    )

    r2 = st.columns(4)
    r2[0].metric(
        "Без движения",
        f"{kpis.get('no_move_count', 0):,}",
        f"{kpis.get('no_move_pct', 0)}%",
    )
    r2[1].metric(
        "Завышенные запасы",
        f"{kpis.get('excess_count', 0):,}",
        f"{kpis.get('excess_pct', 0)}%",
    )
    r2[2].metric(
        "Красная зона риска",
        f"{kpis.get('red_zone_count', 0):,}",
        f"{kpis.get('red_zone_pct', 0)}%",
    )
    r2[3].metric(
        "Ср. дни покрытия*",
        f"{kpis.get('avg_cover_days', 0)}",
        help="По SKU с движением (без «нет продаж»).",
    )
    st.caption(
        f"*Средние дни покрытия по движущимся SKU. "
        f"Оценка замороженного капитала в проблемных сегментах: "
        f"**{_fmt_money(kpis.get('frozen_capital', 0))} руб.**"
    )


def render_management(df: pd.DataFrame, kpis: dict) -> None:
    st.subheader("Управленческий уровень")
    st.markdown(
        '<p class="block-hint">Готовые выводы для руководителя: риски, очаги, приоритетные действия.</p>',
        unsafe_allow_html=True,
    )
    brief = build_management_brief(df, kpis)

    st.markdown("#### Главные выводы")
    for h in brief.headlines:
        st.markdown(f"- {h}")

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("#### Основные риски")
        for r in brief.risks:
            st.markdown(f"- :red[{r}]" if "Высокая" in r or "Существенная" in r or "превышает" in r else f"- {r}")
    with c2:
        st.markdown("#### Приоритетные действия")
        for a in brief.actions:
            st.markdown(f"- {a}")

    st.markdown("#### Очаги по категориям")
    if brief.focus_categories:
        st.dataframe(pd.DataFrame(brief.focus_categories), use_container_width=True, hide_index=True)
    else:
        st.info("Недостаточно данных для рейтинга категорий.")

    st.markdown("#### Таблица приоритетов (top-30)")
    if not brief.priority_table.empty:
        st.dataframe(brief.priority_table, use_container_width=True, hide_index=True)
    else:
        st.success("Позиций с приоритетом «Высокий/Средний» не найдено.")


def render_analytical(df: pd.DataFrame, kpis: dict) -> None:
    st.subheader("Аналитический уровень")
    st.markdown(
        '<p class="block-hint">Масштаб и распределение проблемы: сегменты, корзины покрытия, категории, Pareto.</p>',
        unsafe_allow_html=True,
    )
    render_kpi_strip(kpis)

    left, right = st.columns(2)
    with left:
        st.markdown("##### Сегментация качества остатков")
        if "Сегмент" in df.columns:
            by_seg = (
                df.groupby("Сегмент", dropna=False)
                .agg(SKU=("Номенклатура", "count"), Остаток=("Сумма остатка", "sum"), Возврат=("Сумма возврата", "sum"))
                .reset_index()
            )
            st.dataframe(by_seg, use_container_width=True, hide_index=True)
            chart_df = by_seg.set_index("Сегмент")[["SKU"]]
            st.bar_chart(chart_df, height=280)
        else:
            st.warning("Сегменты не рассчитаны.")

    with right:
        st.markdown("##### Корзины покрытия (days-of-cover)")
        st.caption("Прокси aging по дням покрытия. Не путать с датой последней продажи.")
        if "Корзина покрытия" in df.columns:
            by_b = (
                df.groupby("Корзина покрытия", dropna=False)
                .agg(SKU=("Номенклатура", "count"), Остаток=("Сумма остатка", "sum"))
                .reindex(COVER_BUCKETS_ORDER)
                .dropna(how="all")
                .reset_index()
            )
            st.dataframe(by_b, use_container_width=True, hide_index=True)
            st.bar_chart(by_b.set_index("Корзина покрытия")[["SKU"]], height=280)

    st.markdown("##### Сравнение категорий (риск / остаток / возврат)")
    cat = (
        df.groupby("Категория", dropna=False)
        .agg(
            SKU=("Номенклатура", "count"),
            Остаток=("Сумма остатка", "sum"),
            Излишек=("Сумма излишка", "sum"),
            Возврат=("Сумма возврата", "sum"),
        )
        .reset_index()
        .sort_values("Возврат", ascending=False)
        .head(20)
    )
    st.dataframe(cat, use_container_width=True, hide_index=True)
    if not cat.empty:
        st.bar_chart(cat.set_index("Категория")[["Возврат", "Излишек"]], height=320)

    st.markdown("##### Pareto: top SKU по сумме излишка")
    top_ex = (
        df[df["Сумма излишка"] > 0]
        .sort_values("Сумма излишка", ascending=False)
        .head(15)[["Номенклатура", "Категория", "Сегмент", "Сумма излишка", "Сумма возврата"]]
    )
    st.dataframe(top_ex, use_container_width=True, hide_index=True)

    st.markdown("##### Scatter: продажи/день vs остаток (руб.)")
    scatter = df.loc[
        :,
        ["Продаж_в_день", "Сумма остатка", "Номенклатура", "Сегмент"],
    ].copy()
    scatter = scatter[scatter["Сумма остатка"] > 0]
    if not scatter.empty:
        st.scatter_chart(
            scatter,
            x="Продаж_в_день",
            y="Сумма остатка",
            color="Сегмент" if "Сегмент" in scatter.columns else None,
            height=360,
        )
    else:
        st.info("Недостаточно точек для scatter.")

    if "ABC_остаток" in df.columns:
        st.markdown("##### ABC по сумме остатка")
        abc = (
            df.groupby("ABC_остаток")
            .agg(SKU=("Номенклатура", "count"), Остаток=("Сумма остатка", "sum"))
            .reindex(["A", "B", "C"])
            .reset_index()
        )
        st.dataframe(abc, use_container_width=True, hide_index=True)


def render_operational(
    df_full: pd.DataFrame,
    df_view: pd.DataFrame,
    result_filename: str,
    report_bytes: bytes,
) -> None:
    st.subheader("Оперативный уровень")
    st.markdown(
        '<p class="block-hint">Конкретные SKU для ручной работы: фильтры, детализация, Excel.</p>',
        unsafe_allow_html=True,
    )

    st.download_button(
        label="Скачать Excel-отчёт (Сводка / Все позиции / К возврату)",
        data=report_bytes,
        file_name=result_filename,
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        type="primary",
    )

    st.caption(f"Показано {len(df_view):,} из {len(df_full):,} SKU (с учётом фильтров).")

    show_cols = [
        c
        for c in [
            "Категория",
            "Подкатегория",
            "Группа",
            "Номенклатура",
            "Штрихкод",
            "Сегмент",
            "Действие",
            "Статус",
            "Приоритет",
            "Корзина покрытия",
            "ABC_остаток",
            "Дней остатка",
            "Остаток кон, шт",
            "Сумма остатка",
            "Излишек, шт",
            "Сумма излишка",
            "К возврату, шт",
            "Сумма возврата",
            "Кандидат на возврат",
        ]
        if c in df_view.columns
    ]
    st.dataframe(df_view[show_cols], use_container_width=True, hide_index=True, height=480)

    problem = df_view[df_view["Приоритет"].isin(["Высокий", "Средний"])] if "Приоритет" in df_view.columns else df_view
    with st.expander("Проблемные позиции (высокий/средний приоритет)"):
        st.dataframe(problem[show_cols], use_container_width=True, hide_index=True)


def main() -> None:
    _inject_css()
    st.title("Аналитика остатков: без движения, излишки, оборачиваемость")
    st.caption(
        "Качество остатков · оборачиваемость · dead stock · сверхнормативные запасы · "
        "риск заморозки капитала · решения для КМ и закупок"
    )
    render_positioning()

    with st.sidebar:
        st.header("Параметры расчёта")
        analysis_period_days = st.number_input(
            "Период анализа, дней",
            min_value=1,
            max_value=365,
            value=int(settings.analysis_period_days),
            help=(
                "Длина периода в исходной выгрузке. "
                "Меняет продажи/день, дни покрытия, статусы и сегменты."
            ),
        )
        norm_days = st.number_input(
            "Норматив запаса, дней",
            min_value=0,
            max_value=365,
            value=int(settings.norm_days),
            help="Целевой запас в днях: влияет на излишек и возврат для «Критично».",
        )
        st.info(
            "Период анализа ≠ норматив. "
            "Период — длина отчёта; норматив — целевой cover."
        )
        st.markdown("---")
        st.markdown("**Входной файл**")
        uploaded = st.file_uploader(
            "Excel (.xlsx / .xls)",
            type=["xlsx", "xls"],
            help="Выгрузка товарооборота. Абсолютные пути не требуются.",
        )
        run_btn = st.button("Сформировать аналитику", type="primary", use_container_width=True)

    tabs = st.tabs(
        [
            "Управленческий",
            "Аналитический",
            "Оперативный",
            "Методика и инструкция",
        ]
    )

    with tabs[3]:
        render_methodology(int(analysis_period_days), int(norm_days))
        st.markdown("---")
        st.markdown(
            """
### Как пользоваться
1. Загрузите Excel в боковой панели.  
2. Проверьте период и норматив.  
3. Нажмите **Сформировать аналитику**.  
4. Читайте вкладки сверху вниз: управленческий → аналитический → оперативный.  
5. Скачайте Excel на оперативном уровне для работы «в полях».
"""
        )

    if not run_btn:
        with tabs[0]:
            st.info("Загрузите файл и нажмите «Сформировать аналитику», чтобы увидеть управленческие выводы.")
        return

    if uploaded is None:
        st.warning("Файл не выбран.")
        return

    try:
        with st.spinner("Считаем качество остатков, оборачиваемость и риски..."):
            result = run_analysis(
                uploaded.getvalue(),
                source_name=uploaded.name,
                settings=settings,
                norm_days=int(norm_days),
                analysis_period_days=int(analysis_period_days),
            )
    except ValueError as exc:
        st.error(f"Ошибка структуры / разбора: {exc}")
        logger.exception("Validation/parse error")
        return
    except Exception as exc:
        st.error(f"Неожиданная ошибка: {type(exc).__name__}: {exc}")
        logger.exception("Unexpected analysis error")
        return

    df = result.df
    kpis = result.kpis
    df_view = apply_filters(df)
    # Recompute light KPIs for filtered view on analytical? Keep full for management/analytical overview,
    # operational uses filters. Management & analytical use full dataset for true picture;
    # show filter note on operational only. Optionally allow "apply filters to all" — keep full for L2/L3.

    with tabs[0]:
        render_management(df, kpis)
    with tabs[1]:
        render_analytical(df, kpis)
    with tabs[2]:
        render_operational(df, df_view, result.report_filename, result.report_bytes)


if __name__ == "__main__":
    main()
