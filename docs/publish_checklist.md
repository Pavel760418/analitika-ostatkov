# Чеклист публикации: GitHub → Streamlit Community Cloud

Проект: **analitika-ostatkov**  
Продукт: Аналитика остатков — без движения, излишки, оборачиваемость  
Entrypoint для облака: **`app.py`**

---

## Перед выкладкой (уже проверено локально)

- [x] `pytest -q` — тесты зелёные
- [x] Локальный Excel через `run_local.py` / `main.py`
- [x] Streamlit UI: upload → аналитика → download
- [x] `.gitignore` исключает `venv/`, `.xlsx`, `.env`
- [x] Нет обязательных абсолютных путей
- [x] `requirements.txt` и `runtime.txt` (Python 3.11)

---

## A. GitHub (первый раз)

### 1. Создайте пустой репозиторий на GitHub
Имя (рекомендуется): `analitika-ostatkov`  
Или: `[УКАЖИТЕ_ИМЯ_РЕПОЗИТОРИЯ]`  
**Не** добавляйте README/License через GitHub UI (они уже есть в проекте).

### 2. В Terminal PyCharm / PowerShell

```powershell
cd C:\Users\Администратор\Documents\ЗЯ\ПЮ\Бездвижения\analitika-ostatkov

git init
git add .
git status
git commit -m "Initial release: analitika ostatkov BI for Streamlit"

git branch -M main
git remote add origin [УКАЖИТЕ_URL_РЕПОЗИТОРИЯ]
git push -u origin main
```

Пример URL: `https://github.com/[ВАШ_АККАУНТ]/analitika-ostatkov.git`

### 3. Проверьте на GitHub
В репозитории должны быть видны: `app.py`, `requirements.txt`, `README.md`, `src/`, `docs/`.  
Не должно быть: `venv/`, боевых `.xlsx`, `.env`.

---

## B. Streamlit Community Cloud

1. Откройте https://share.streamlit.io и войдите через GitHub.
2. **New app** / **Create app**.
3. Repository: ваш `analitika-ostatkov` (или `[УКАЖИТЕ_ИМЯ_РЕПОЗИТОРИЯ]`).
4. Branch: `main`.
5. **Main file path:** `app.py`
6. (Опционально) Advanced settings → Python version 3.11 / Secrets из `.env.example`.
7. **Deploy**.

После деплоя:
- откройте URL приложения;
- загрузите тестовый Excel (не секреты в публичный git);
- нажмите «Сформировать аналитику»;
- скачайте отчёт.

---

## C. Что важно знать

| Тема | Как |
|------|-----|
| Облако | Только upload/download, без диалогов Windows |
| Локальный PyCharm | `run_local.py` с выбором файла — для себя |
| Секреты | Не нужны для базового сценария |
| Данные | Боевые Excel в git не класть |
| Обновления | `git add` → `commit` → `push` — Streamlit пересоберёт app |

---

## D. Если деплой упал

1. Смотрите логи Build на Streamlit Cloud.
2. Частые причины: опечатка в Main file, битый `requirements.txt`, слишком большой репозиторий (venv попал в git).
3. Локально повторите: `pip install -r requirements.txt` и `streamlit run app.py`.

Подробнее: `docs/deployment.md`, `README.md`.
