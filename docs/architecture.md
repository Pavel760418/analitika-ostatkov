# Architecture

## Product positioning

`analitika-ostatkov` — BI-инструмент **качества товарных остатков** (inventory health):
оборачиваемость, dead/slow-moving stock, сверхнормативные запасы, риск заморозки капитала,
потенциал возврата и управленческая приоритизация действий.

## Three presentation layers

```
Управленческий  →  insights (headlines, risks, actions, category hotspots)
Аналитический   →  KPI + сегменты + buckets + charts + ABC/Pareto
Оперативный     →  filters + SKU table + Excel download
```

## Pipeline

```
Excel upload / CLI path
        │
        ▼
  dataio.excel_io      raw matrix / dialogs
        │
        ▼
  core.parsing         hierarchy → flat SKU
        │
        ▼
  core.metrics         cover / status / segment / action / ABC / buckets
        │
        ├──────────────► services.insights   management brief
        │
        ▼
  services.report      Excel workbook
```

## Packages

| Path | Responsibility |
|------|----------------|
| `config/settings.py` | Env settings (period, norm, thresholds, report prefix) |
| `src/core/parsing.py` | Source layout validation & parse |
| `src/core/metrics.py` | Metrics, segments, KPIs |
| `src/services/analysis.py` | Orchestration |
| `src/services/insights.py` | Management-layer narrative |
| `src/services/report.py` | Excel writers |
| `src/dataio/` | Excel read/write + local file dialogs (**not** named `io` — would shadow stdlib) |
| `app.py` | Streamlit BI UI |
| `main.py` / `run_local.py` | CLI + PyCharm local dialogs |

## Period vs norm

- `ANALYSIS_PERIOD_DAYS` — длина периода выгрузки → sales/day & cover days.  
- `NORM_DAYS` — целевой запас → норматив и излишек.  

Changing period recalculates turnover-derived statuses/segments.

## Entry points

- Local PyCharm test (file dialogs): `python run_local.py` or `python main.py --gui`
- Web: `streamlit run app.py`
- CLI (paths): `python main.py --input "[УКАЖИТЕ_ПУТЬ_К_ДАННЫМ]" --output "[УКАЖИТЕ_ПУТЬ_К_ОТЧЁТУ]"`
