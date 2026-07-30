"""Data input/output helpers (named dataio to avoid shadowing stdlib `io`).

Prefer direct imports:
  from src.dataio.excel_io import read_source_excel
  from src.dataio.file_dialogs import select_input_excel
"""

__all__ = [
    "build_report_bytes",
    "read_source_excel",
    "save_workbook",
    "select_input_excel",
    "select_output_excel",
    "show_error",
    "show_info",
    "workbook_to_bytes",
]


def __getattr__(name: str):
    if name in {
        "build_report_bytes",
        "read_source_excel",
        "save_workbook",
        "workbook_to_bytes",
    }:
        from src.dataio import excel_io as _excel_io

        return getattr(_excel_io, name)
    if name in {
        "select_input_excel",
        "select_output_excel",
        "show_error",
        "show_info",
    }:
        from src.dataio import file_dialogs as _dialogs

        return getattr(_dialogs, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
