"""Application settings (env-overridable, no absolute local paths required)."""

from __future__ import annotations

import os
from dataclasses import dataclass, field


def _env_float(name: str, default: float) -> float:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    return float(raw)


def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    return int(raw)


@dataclass(frozen=True)
class Settings:
    """Runtime configuration for inventory turnover analysis."""

    # Assumed length of the movement period in the source report (days).
    analysis_period_days: int = 30

    # Target stock cover in days used for "Норматив" / excess calculation.
    norm_days: int = 30

    # Status thresholds by days of stock cover.
    status_attention_days: float = 45.0
    status_critical_days: float = 90.0

    # Stock group buckets (days of cover).
    group_ok_max_days: float = 90.0
    group_mid_max_days: float = 210.0
    group_high_max_days: float = 300.0

    # Sentinel used when there is no sales velocity.
    no_sales_days_sentinel: float = 9999.0

    # Barcode validation.
    barcode_min_length: int = 8

    # Return quantity ratios.
    return_ratio_no_movement: float = 0.5
    return_ratio_critical: float = 0.5

    # Output naming (business-oriented prefix).
    report_prefix: str = "Analiz_Kachestva_Ostatkov"

    # Logging.
    log_level: str = "INFO"

    extra: dict = field(default_factory=dict)

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            analysis_period_days=_env_int("ANALYSIS_PERIOD_DAYS", 30),
            norm_days=_env_int("NORM_DAYS", 30),
            status_attention_days=_env_float("STATUS_ATTENTION_DAYS", 45.0),
            status_critical_days=_env_float("STATUS_CRITICAL_DAYS", 90.0),
            group_ok_max_days=_env_float("GROUP_OK_MAX_DAYS", 90.0),
            group_mid_max_days=_env_float("GROUP_MID_MAX_DAYS", 210.0),
            group_high_max_days=_env_float("GROUP_HIGH_MAX_DAYS", 300.0),
            no_sales_days_sentinel=_env_float("NO_SALES_DAYS_SENTINEL", 9999.0),
            barcode_min_length=_env_int("BARCODE_MIN_LENGTH", 8),
            return_ratio_no_movement=_env_float("RETURN_RATIO_NO_MOVEMENT", 0.5),
            return_ratio_critical=_env_float("RETURN_RATIO_CRITICAL", 0.5),
            report_prefix=(
                os.getenv("REPORT_PREFIX", "Analiz_Kachestva_Ostatkov")
                or "Analiz_Kachestva_Ostatkov"
            ),
            log_level=(os.getenv("LOG_LEVEL", "INFO") or "INFO").upper(),
        )


def get_settings() -> Settings:
    return Settings.from_env()
