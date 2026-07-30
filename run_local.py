#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Локальный запуск для теста в PyCharm.

Что делает:
1) Просит выбрать исходный Excel (диалог Windows).
2) Считает аналитику.
3) Просит выбрать, куда сохранить итоговый Excel-отчёт.
4) Показывает краткий итог.

Запуск в PyCharm: правый клик по этому файлу → Run 'run_local'.
Или в Terminal:  python run_local.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from main import main


if __name__ == "__main__":
    # Force interactive dialogs even if args are present from Run Configuration.
    raise SystemExit(main(["--gui"]))
