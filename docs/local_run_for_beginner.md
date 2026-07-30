# Локальный запуск «для чайника» (PyCharm → проверка → GitHub → Streamlit)

Пошаговая инструкция **без лишней теории**. Цель: убедиться, что проект работает на вашем компьютере, и только потом выкладывать на GitHub и Streamlit.

Рабочая папка проекта: `[ВСТАВЛЮ_ПУТЬ_К_ПАПКЕ]`  
(фактически сейчас: папка `analitika-ostatkov`)

---

## 0. Самый простой локальный тест (выбор файла → итоговый Excel)

Именно это удобно проверять в **PyCharm**:

1. Откройте папку `analitika-ostatkov` в PyCharm.
2. Установите зависимости (`pip install -r requirements.txt`), если ещё не ставили.
3. Правый клик по файлу **`run_local.py`** → **Run 'run_local'**.
4. Появится окно: **выберите исходный Excel**.
5. Затем окно: **куда сохранить итоговый Excel-отчёт**.
6. В консоли появятся KPI; всплывёт сообщение «готово»; откроется папка с отчётом.

Если нажали «Отмена» на сохранении — отчёт всё равно сохранится **рядом с исходным файлом** (чтобы результат не потерялся).

То же из Terminal:

```powershell
cd C:\Users\Администратор\Documents\ЗЯ\ПЮ\Бездвижения\analitika-ostatkov
python run_local.py
```

Или:

```powershell
python main.py
python main.py --gui
```

---

## 1. Что установить заранее

1. **Python 3.10 или 3.11** (лучше 3.11).  
   Проверка в PowerShell:
   ```powershell
   python --version
   ```
2. **PyCharm** (Community или Professional).
3. Интернет для скачивания библиотек.

Самые важные библиотеки проекта (ставятся из `requirements.txt`):
- `streamlit` — веб-интерфейс  
- `pandas` — таблицы  
- `numpy` — числа  
- `openpyxl` — Excel  
- `xlrd` — старые `.xls`  
- `pytest` — тесты  

`tkinter` для диалогов выбора файла входит в стандартную поставку Python на Windows.

---

## 2. Что сделать в PyCharm

### Шаг A. Открыть проект
1. PyCharm → **Open**.
2. Выберите папку проекта `[ВСТАВЛЮ_ПУТЬ_К_ПАПКЕ]`.
3. Дождитесь индексации.

### Шаг B. Создать виртуальное окружение (venv)
1. **File → Settings** (или Ctrl+Alt+S).
2. **Project → Python Interpreter**.
3. Шестерёнка / **Add Interpreter → Add Local Interpreter**.
4. **Virtualenv Environment → New**.
5. Base interpreter = ваш Python 3.10/3.11.
6. OK.

### Шаг C. Установить зависимости
Откройте внизу **Terminal** в PyCharm и выполните:

```powershell
pip install -r requirements.txt
```

Проверьте:

```powershell
python -c "import streamlit, pandas, openpyxl, pytest; print('OK')"
```

Должно напечатать `OK`.

---

## 3. Какие проверки сделать перед GitHub

Минимальный обязательный набор:

| № | Проверка | Как понять, что ок |
|---|----------|--------------------|
| 1 | Тесты | `pytest -q` → все passed |
| 2 | Локальный диалог | `run_local.py` просит выбрать Excel и сохраняет отчёт |
| 3 | Итоговый Excel | файл открывается, есть листы Сводка / Все позиции / К возврату |
| 4 | Streamlit стартует | `streamlit run app.py` открывает страницу |
| 5 | Upload в Streamlit | файл принимается uploader’ом |
| 6 | Расчёт в Streamlit | появляются KPI / вкладки |
| 7 | Скачивание в Streamlit | кнопка отдаёт `.xlsx` |
| 8 | Консоль | нет необработанных Exception |

---

## 4. Команды (Windows / PowerShell)

В терминале PyCharm (уже в папке проекта):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pytest -q
python run_local.py
streamlit run app.py
```

Если PowerShell ругается на политику скриптов:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

CLI без окон (пути вручную):

```powershell
python main.py --input "[УКАЖИТЕ_ПУТЬ_К_ДАННЫМ]" --output "[УКАЖИТЕ_ПУТЬ_К_ОТЧЁТУ]" --no-messagebox
```

---

## 5. Как запустить тесты и приложение в PyCharm

### Тесты
**Вариант 1 (проще):** в Terminal → `pytest -q`.  
**Вариант 2:** правый клик по папке `tests` → **Run 'pytest in tests'**.

### Локальный анализ с выбором файла (рекомендуется)
Правый клик → **`run_local.py`** → **Run**.

Можно также Run для **`main.py`** (без параметров) — тоже откроет диалоги.

### Streamlit
В Terminal:

```powershell
streamlit run app.py
```

Браузер обычно открывается сам (`http://localhost:8501`).  
В сайдбаре загрузите Excel и нажмите **«Сформировать аналитику»**.

---

## 6. Как понять, что можно выкладывать на GitHub

Чеклист «можно пушить»:

- [ ] `pytest -q` — все тесты зелёные  
- [ ] `run_local.py` — выбран файл, итоговый Excel создан  
- [ ] `streamlit run app.py` — страница открылась  
- [ ] На реальном Excel формируется аналитика  
- [ ] В терминале нет падений  
- [ ] В git не попадут ваши боевые `.xlsx` (смотрите `.gitignore`)  

Тогда:

```powershell
git init
git add .
git commit -m "Release: analitika ostatkov BI"
git remote add origin [УКАЖИТЕ_URL_РЕПОЗИТОРИЯ]
git push -u origin main
```

После пуша — деплой на Streamlit Community Cloud: Main file = `app.py`  
Подробности: `docs/deployment.md`.

---

## 7. Частые проблемы

| Проблема | Что сделать |
|----------|-------------|
| `python` не находится | Переустановить Python и отметить “Add to PATH” |
| `Activate.ps1` запрещён | Команда Bypass выше или `cmd` + `.venv\Scripts\activate.bat` |
| Диалог выбора файла не видно | Смотрите панель задач — окно может быть «под» PyCharm |
| Streamlit не открывается | Смотрите URL в терминале |
| Файл не разбирается | Проверьте структуру колонок (`docs/user_guide.md`) |
| Путаете папки | Рабочая версия — **`analitika-ostatkov`** |

Если все пункты раздела 6 выполнены — проект готов к публикации.
