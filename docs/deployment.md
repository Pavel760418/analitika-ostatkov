# Deployment — Streamlit Community Cloud

## Entrypoint

| Параметр | Значение |
|----------|----------|
| Main file | **`app.py`** |
| Python | **3.11** (`runtime.txt`) |
| Dependencies | `requirements.txt` |
| System packages | `packages.txt` (пусто) |
| Repo / folder | `analitika-ostatkov` |

Полный чеклист: [`publish_checklist.md`](publish_checklist.md).

## Environment variables (все опциональны)

| Variable | Default | Meaning |
|----------|---------|---------|
| `ANALYSIS_PERIOD_DAYS` | 30 | Длина периода исходного отчёта |
| `NORM_DAYS` | 30 | Норматив запаса, дней |
| `STATUS_ATTENTION_DAYS` | 45 | Порог «Внимание» |
| `STATUS_CRITICAL_DAYS` | 90 | Порог «Критично» |
| `BARCODE_MIN_LENGTH` | 8 | Мин. длина штрихкода |
| `RETURN_RATIO_NO_MOVEMENT` | 0.5 | Доля возврата без движения |
| `RETURN_RATIO_CRITICAL` | 0.5 | Доля возврата от излишка |
| `REPORT_PREFIX` | Analiz_Kachestva_Ostatkov | Префикс имени Excel |
| `LOG_LEVEL` | INFO | Уровень логов |

Абсолютные локальные пути **не нужны**.

Задать можно в Streamlit Cloud → **App settings → Secrets** (TOML) или Environment.

Пример Secrets:

```toml
ANALYSIS_PERIOD_DAYS = "30"
NORM_DAYS = "30"
REPORT_PREFIX = "Analiz_Kachestva_Ostatkov"
```

## GitHub → Streamlit (кратко)

1. Создайте репозиторий `[УКАЖИТЕ_ИМЯ_РЕПОЗИТОРИЯ]` (рекомендуется `analitika-ostatkov`).
2. Из папки проекта:

```powershell
git init
git add .
git commit -m "Initial release: analitika ostatkov BI for Streamlit"
git branch -M main
git remote add origin [УКАЖИТЕ_URL_РЕПОЗИТОРИЯ]
git push -u origin main
```

3. https://share.streamlit.io → New app → repo + branch `main` → Main file **`app.py`** → Deploy.

## Ограничения облака

- Нет доступа к дискам вашего ПК — только upload / download в UI.
- Диалоги Windows (`run_local.py`, tkinter) в облаке **не используются**; для Streamlit нужен только `app.py`.
- Лимит upload: `.streamlit/config.toml` → `maxUploadSize` (сейчас 200 MB).
- Не коммитьте коммерческие `.xlsx` и `.env`.

## Локальная проверка перед деплоем

```powershell
cd C:\Users\Администратор\Documents\ЗЯ\ПЮ\Бездвижения\analitika-ostatkov
.\venv\Scripts\Activate.ps1
pytest -q
streamlit run app.py
```
