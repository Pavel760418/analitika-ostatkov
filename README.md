# Аналитика остатков: без движения, излишки, оборачиваемость

> **Это не просто отчёт по остаткам.**  
> Это BI-инструмент анализа **качества товарных остатков**: оборачиваемость, товары без движения (dead / slow-moving stock), завышенные и сверхнормативные запасы, риск заморозки оборотного капитала, потенциал возврата и приоритизация действий для категорийного менеджмента и закупок.

Техническое имя репозитория / папки: **`analitika-ostatkov`**  
(ранее: `inventory-stock-report`)

---

## Для кого

- коммерческий менеджер (КМ);
- категорийный менеджер;
- закупки / supply;
- аналитик запасов;
- руководитель, которому нужны решения, а не «просто таблицы».

---

## Что умеет

- выявлять **товары без движения**;
- оценивать **оборачиваемость** и дни покрытия;
- находить **избыточные / критически избыточные** запасы;
- считать **потенциал возврата** и излишек относительно норматива;
- давать **управленческие выводы** и приоритетные действия;
- выгружать Excel (Сводка / Все позиции / К возврату);
- работать через **Streamlit** (без абсолютных локальных путей) и **CLI**.

---

## Три уровня представления (BI)

| Уровень | Вопрос | Что видит пользователь |
|---------|--------|-------------------------|
| **Управленческий** | Что делать? | выводы, риски, очаги по категориям, приоритетные действия |
| **Аналитический** | Где и какого масштаба проблема? | KPI, сегменты, корзины покрытия, графики, Pareto, ABC, scatter |
| **Оперативный** | Какие именно SKU? | фильтры, детальная таблица, Excel-скачивание |

---

## Быстрый старт

### Локальный тест в PyCharm (выбор Excel → итоговый Excel)

Самый простой способ:

1. Откройте проект `analitika-ostatkov` в PyCharm.
2. Правый клик по файлу **`run_local.py`** → **Run**.
3. В окне выберите **исходный** Excel.
4. В следующем окне укажите, **куда сохранить итоговый** отчёт.
5. Дождитесь сообщения «готово» — отчёт сформирован, папка с файлом откроется.

Альтернатива в Terminal:

```powershell
cd [ВСТАВЛЮ_ПУТЬ_К_ПАПКЕ]
python run_local.py
# или:
python main.py
python main.py --gui
```

Без диалогов (пути вручную):

```powershell
python main.py --input "[УКАЖИТЕ_ПУТЬ_К_ДАННЫМ]" --output "[УКАЖИТЕ_ПУТЬ_К_ОТЧЁТУ]" --no-messagebox
```

### Streamlit (веб)

```powershell
cd [ВСТАВЛЮ_ПУТЬ_К_ПАПКЕ]
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pytest -q
streamlit run app.py
```

В браузере: загрузить Excel → «Сформировать аналитику» → скачать отчёт.

**Инструкция «для чайника»:** [`docs/local_run_for_beginner.md`](docs/local_run_for_beginner.md)
---

## Важно про период анализа

Параметр **«Период анализа, дней»** — это длина периода в исходной выгрузке.  
От него считаются продажи в день и дни покрытия.  
Если изменить период, **пересчитаются оборачиваемость, статусы, сегменты и возвраты**.  
**Норматив запаса** — отдельный параметр (целевой cover), он влияет на излишек.

---

## Структура

```
analitika-ostatkov/
├── run_local.py           # PyCharm: диалог выбора Excel → итоговый отчёт
├── app.py                 # Streamlit BI (3 уровня)
├── main.py                # CLI + GUI-диалоги
├── config/settings.py
├── src/core/              # parsing + metrics + сегменты
├── src/services/          # pipeline, Excel, management insights
├── src/dataio/            # excel + file dialogs (не называть io — конфликт со stdlib)
├── docs/
│   ├── local_run_for_beginner.md
│   ├── audit_report.md
│   ├── architecture.md
│   ├── deployment.md
│   ├── user_guide.md
│   └── bi_enhancements.md
└── tests/
```

---

## GitHub → Streamlit (публикация)

Пошаговый чеклист: [`docs/publish_checklist.md`](docs/publish_checklist.md)

Репозиторий: `[УКАЖИТЕ_ИМЯ_РЕПОЗИТОРИЯ]` (рекомендуется `analitika-ostatkov`)

```powershell
cd C:\Users\Администратор\Documents\ЗЯ\ПЮ\Бездвижения\analitika-ostatkov
git init
git add .
git commit -m "Initial release: analitika ostatkov BI for Streamlit"
git branch -M main
git remote add origin [УКАЖИТЕ_URL_РЕПОЗИТОРИЯ]
git push -u origin main
```

Затем: [share.streamlit.io](https://share.streamlit.io) → New app → Main file **`app.py`** → Deploy.

Не коммитьте боевые `.xlsx` и `venv/` — они в `.gitignore`.

---

## Префикс Excel-файла

По умолчанию: `Analiz_Kachestva_Ostatkov_YYYYMMDD_HHMM.xlsx`  
Альтернативы (через `REPORT_PREFIX`): см. `docs/bi_enhancements.md`.

---

## Документация

- [Чеклист публикации GitHub + Streamlit](docs/publish_checklist.md)
- [Инструкция для новичка](docs/local_run_for_beginner.md)
- [Деплой](docs/deployment.md)
- [BI-улучшения и roadmap](docs/bi_enhancements.md)
- [Архитектура](docs/architecture.md)
- [Руководство пользователя](docs/user_guide.md)
- [Аудит исходника](docs/audit_report.md)

---

## Предложение собственнику

Краткая HTML-презентация и сопроводительные материалы по формату  
«коммерческая аналитика + AI-агенты» (150 000 ₽/мес): каталог [`offer/`](offer/).

- Презентация: [`offer/presentation/index.html`](offer/presentation/index.html)
- One-pager: [`offer/presentation/summary.html`](offer/presentation/summary.html)
- Текст для отправки: [`offer/OWNER_MESSAGE.md`](offer/OWNER_MESSAGE.md)

## License

MIT — см. `LICENSE`.
