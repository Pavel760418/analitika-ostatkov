#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CLI / локальный запуск аналитики остатков.

Режимы:
  1) Без аргументов или с --gui  → диалоги выбора входного и выходного Excel (удобно в PyCharm).
  2) С --input / --output         → без GUI, для скриптов и CI.

Examples:
  python main.py
  python main.py --gui
  python run_local.py
  python main.py --input "[УКАЖИТЕ_ПУТЬ_К_ДАННЫМ]" --output "[УКАЖИТЕ_ПУТЬ_К_ОТЧЁТУ]"
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config.settings import get_settings
from src.dataio.file_dialogs import (
    select_input_excel,
    select_output_excel,
    show_error,
    show_info,
)
from src.services.analysis import run_analysis_to_file
from src.utils.logging_setup import get_logger

logger = get_logger(__name__)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description=(
            "Аналитика качества товарных остатков: оборачиваемость, "
            "товары без движения, избыточные запасы и потенциал возврата."
        )
    )
    p.add_argument(
        "--input",
        "-i",
        default=None,
        help="Путь к исходному Excel. Если не указан — откроется диалог выбора файла.",
    )
    p.add_argument(
        "--output",
        "-o",
        default=None,
        help="Путь для сохранения отчёта. Если не указан в GUI-режиме — диалог «Сохранить как».",
    )
    p.add_argument(
        "--gui",
        action="store_true",
        help="Принудительно открыть диалоги выбора входного и выходного Excel (для PyCharm).",
    )
    p.add_argument(
        "--norm-days",
        type=int,
        default=None,
        help="Норматив запаса в днях (влияет на излишек).",
    )
    p.add_argument(
        "--period-days",
        type=int,
        default=None,
        help=(
            "Период анализа в днях (длина исходного отчёта). "
            "Влияет на продажи/день, дни покрытия и статусы."
        ),
    )
    p.add_argument(
        "--no-messagebox",
        action="store_true",
        help="Не показывать всплывающие окна успеха/ошибки (только консоль).",
    )
    return p


def _resolve_input(args: argparse.Namespace) -> Path | None:
    use_gui = args.gui or not args.input
    if use_gui and not args.input:
        print("Выберите исходный Excel-файл в открывшемся окне...")
        chosen = select_input_excel()
        if chosen is None:
            print("Файл не выбран. Анализ отменён.")
            return None
        print(f"Выбран исходный файл: {chosen}")
        return chosen

    input_path = Path(args.input)
    if not input_path.exists():
        print(f"Файл не найден: {input_path}")
        if args.gui or sys.stdin.isatty():
            print("Открываю диалог выбора файла...")
            chosen = select_input_excel()
            if chosen is None:
                print("Файл не выбран. Анализ отменён.")
                return None
            return chosen
        print("Укажите корректный путь, например: [УКАЖИТЕ_ПУТЬ_К_ДАННЫМ]")
        return None
    return input_path


def _resolve_output(
    args: argparse.Namespace,
    input_path: Path,
    default_name: str,
    interactive: bool,
) -> Path | None:
    if args.output:
        return Path(args.output)

    # Interactive / PyCharm: ask where to save the final Excel.
    if interactive:
        print("Выберите, куда сохранить итоговый Excel-отчёт...")
        chosen = select_output_excel(
            default_name=default_name,
            initial_dir=input_path.parent,
        )
        if chosen is None:
            # Fallback: рядом с исходником, чтобы локальный тест не «терял» результат.
            fallback = input_path.parent / default_name
            print(f"Сохранение отменено в диалоге. Отчёт будет сохранён сюда: {fallback}")
            return fallback
        return chosen

    # Non-interactive CLI: save next to the source file.
    return input_path.parent / default_name


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    settings = get_settings()

    interactive = bool(args.gui or not args.input)
    input_path = _resolve_input(args)
    if input_path is None:
        return 2

    from datetime import datetime

    preview_name = f"{settings.report_prefix}_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx"
    output_path = _resolve_output(args, input_path, preview_name, interactive=interactive)
    if output_path is None:
        return 2

    try:
        result, saved = run_analysis_to_file(
            input_path=input_path,
            output_path=output_path,
            settings=settings,
            norm_days=args.norm_days,
            analysis_period_days=args.period_days,
        )
    except ValueError as exc:
        msg = f"Ошибка структуры файла:\n{exc}"
        print(msg)
        if not args.no_messagebox:
            show_error("Ошибка структуры", str(exc))
        return 1
    except PermissionError:
        msg = "Нет доступа к файлу. Закройте Excel и повторите запуск."
        print(msg)
        if not args.no_messagebox:
            show_error("Ошибка доступа", msg)
        return 1
    except Exception as exc:
        msg = f"Неожиданная ошибка: {type(exc).__name__}: {exc}"
        print(msg)
        logger.exception("CLI failed")
        if not args.no_messagebox:
            show_error("Ошибка", msg)
        return 1

    k = result.kpis
    print("-" * 50)
    print("  Готово!")
    print("-" * 50)
    print(f"  Исходный файл : {input_path}")
    print(f"  Отчёт сохранён: {saved}")
    print("-" * 50)
    print(f"  Всего SKU      : {k['total']}")
    print(f"  Без движения  : {k.get('no_move_count', 0)}")
    print(f"  Красная зона  : {k.get('red_zone_count', 0)}")
    print(f"  Общий остаток : {k['stock_sum']:,.2f} руб.")
    print(f"  К возврату    : {k['return_sum']:,.2f} руб.")
    print("-" * 50)

    summary = (
        f"Отчёт сохранён:\n{saved}\n\n"
        f"Всего SKU: {k['total']}\n"
        f"Без движения: {k.get('no_move_count', 0)}\n"
        f"Красная зона: {k.get('red_zone_count', 0)}\n"
        f"К возврату: {k['return_sum']:,.2f} руб."
    )
    if not args.no_messagebox:
        show_info("Аналитика остатков — готово", summary)

    # Best-effort: open containing folder on Windows.
    try:
        import os

        os.startfile(str(Path(saved).parent))  # type: ignore[attr-defined]
    except Exception:
        pass

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
