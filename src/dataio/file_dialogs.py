"""Local file selection dialogs for PyCharm / desktop runs (tkinter)."""

from __future__ import annotations

from pathlib import Path
from typing import Optional


def select_input_excel(title: str = "Выберите исходный Excel для анализа") -> Optional[Path]:
    """
    Open a native file dialog and return the chosen Excel path.
    Returns None if the user cancels.
    """
    import tkinter as tk
    from tkinter import filedialog

    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    try:
        path = filedialog.askopenfilename(
            title=title,
            filetypes=[
                ("Excel файлы", "*.xlsx *.xls"),
                ("Все файлы", "*.*"),
            ],
        )
    finally:
        root.destroy()

    if not path:
        return None
    return Path(path)


def select_output_excel(
    default_name: str,
    initial_dir: Optional[Path] = None,
    title: str = "Куда сохранить итоговый Excel-отчёт",
) -> Optional[Path]:
    """
    Open a save-as dialog for the result workbook.
    Returns None if the user cancels.
    """
    import tkinter as tk
    from tkinter import filedialog

    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    try:
        path = filedialog.asksaveasfilename(
            title=title,
            defaultextension=".xlsx",
            initialfile=default_name,
            initialdir=str(initial_dir) if initial_dir else None,
            filetypes=[("Excel файл", "*.xlsx"), ("Все файлы", "*.*")],
        )
    finally:
        root.destroy()

    if not path:
        return None
    return Path(path)


def show_info(title: str, message: str) -> None:
    """Show a simple info message box (best-effort; ignore failures in headless)."""
    try:
        import tkinter as tk
        from tkinter import messagebox

        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        try:
            messagebox.showinfo(title, message)
        finally:
            root.destroy()
    except Exception:
        pass


def show_error(title: str, message: str) -> None:
    try:
        import tkinter as tk
        from tkinter import messagebox

        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        try:
            messagebox.showerror(title, message)
        finally:
            root.destroy()
    except Exception:
        pass
