"""Application services.

Import concrete modules directly, e.g.:
  from src.services.analysis import run_analysis
to avoid circular imports at package import time.
"""

__all__ = [
    "AnalysisResult",
    "ManagementBrief",
    "build_management_brief",
    "build_workbook",
    "run_analysis",
    "run_analysis_to_file",
]


def __getattr__(name: str):
    if name in {"AnalysisResult", "run_analysis", "run_analysis_to_file"}:
        from src.services import analysis as _analysis

        return getattr(_analysis, name)
    if name in {"ManagementBrief", "build_management_brief"}:
        from src.services import insights as _insights

        return getattr(_insights, name)
    if name == "build_workbook":
        from src.services import report as _report

        return getattr(_report, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
