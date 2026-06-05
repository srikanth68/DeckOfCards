"""Kanth Trading Agent — autonomous swing/day trading via Robinhood + Notion MCP."""
from .config import WATCHLIST, ACCOUNT_NUMBER, READ_ONLY_MODE
from .agent import (
    pre_market_scan_checklist,
    post_open_scan_checklist,
    position_monitor_checklist,
    eod_checklist,
    daily_summary_checklist,
    format_scan_report,
)
from .rules import evaluate_setup  # noqa: F401 (re-export for convenience)
