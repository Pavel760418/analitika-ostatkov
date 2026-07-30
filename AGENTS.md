# AGENTS.md — notes for AI / human maintainers

## Product intent

This is an **inventory health / quality-of-stock BI** tool, not a plain stock dump.
Preserve three layers in the UI: management → analytical → operational.

## Do

- Keep business status/return formulas stable unless explicitly changed
- Extend metrics/segments in `src/core/metrics.py`
- Put decision narratives in `src/services/insights.py`
- Keep `app.py` mostly presentation
- Document period vs norm clearly when touching calculations
- Prefer env/settings over hardcoded thresholds

## Don't

- Don't reintroduce tkinter as primary UI
- Don't invent last-sale aging without a real date field
- Don't touch sibling projects (`network-inventory-bi`, etc.)
- Don't commit real store Excel extracts
- Don't silently change return ratios / thresholds without CHANGELOG

## Quick checks

```powershell
pytest -q
python run_local.py
streamlit run app.py
python main.py --input "[УКАЖИТЕ_ПУТЬ_К_ДАННЫМ]" --output "[УКАЖИТЕ_ПУТЬ_К_ОТЧЁТУ]" --no-messagebox
```

Beginner path: `docs/local_run_for_beginner.md`
