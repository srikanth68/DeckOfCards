"""
Kanth Trading Agent — main orchestration.

This module is the documented workflow. In practice, Claude Code runs this
as a live agent using Robinhood MCP + Notion MCP tool calls. The functions
below define the exact steps and decision logic.

Execution schedule (ET, Mon–Fri):
  09:30 — pre_market_scan()
  09:45 — post_open_scan()
  09:45–15:55 — monitor_positions()  [continuous]
  15:55 — cancel_unfilled_orders()
  16:05 — log_daily_summary()
"""

from datetime import datetime
from typing import Any
import pytz

from .config import (
    ACCOUNT_NUMBER, WATCHLIST, READ_ONLY_MODE,
    MAX_LOSS_PER_TRADE, DAILY_MAX_LOSS, ACCOUNT_PAUSE_BELOW,
    SCREEN,
)
from .rules import (
    spy_direction, is_trading_hours, is_pre_market,
    size_position, calc_target, score_to_signal,
)
from .signals import evaluate_setup
from .notion_logger import build_signal_page, build_portfolio_page, build_daily_summary_content

ET = pytz.timezone("America/New_York")


# ─────────────────────────────────────────────────────────────────────────────
# Step 1 — Pre-market scan (9:30 AM ET)
# ─────────────────────────────────────────────────────────────────────────────

def pre_market_scan_checklist() -> list[str]:
    """
    Returns the ordered checklist for the 9:30 AM run.
    Claude executes each step via MCP tool calls.
    """
    return [
        "1. Call get_portfolio(ACCOUNT_NUMBER) — note cash, check if below $1,000",
        "2. Call get_equity_quotes(WATCHLIST) — log pre-market prices and % changes",
        "3. Call get_equity_quotes(['SPY']) — note direction vs yesterday's close",
        "4. Flag any gaps >4% on open (do NOT enter these on open)",
        "5. Note any earnings events ±2 days — skip those symbols",
        "6. Log pre-market snapshot to Notion (Nexus Signals with signal=WATCH or SKIP)",
        "7. Shortlist top 3–5 candidates for the 9:45 AM scan",
    ]


# ─────────────────────────────────────────────────────────────────────────────
# Step 2 — Post-open scan (9:45 AM ET)
# ─────────────────────────────────────────────────────────────────────────────

def post_open_scan_checklist() -> list[str]:
    """
    Returns the ordered checklist for the 9:45 AM run.
    First 15-min candle must have closed before entries.
    """
    return [
        "1. Confirm time >= 9:45 AM ET (first 15-min candle closed)",
        "2. Call get_equity_quotes(['SPY', 'QQQ']) — determine market regime",
        "3. Calculate SPY VWAP approximation: if SPY > yesterday_close × 1.002 → BULL",
        "4. If SPY below VWAP → flag BEAR regime, skip long setups",
        "5. For each watchlist symbol: get_equity_quotes() — check VWAP reclaim + volume",
        "6. Run evaluate_setup() for each candidate",
        "7. Log all WATCH/BUY/STRONG BUY signals to Nexus Signals database",
        "8. If READ_ONLY_MODE=True → print signals only, no orders",
        "9. If READ_ONLY_MODE=False → call review_equity_order() then confirm with Kanth",
    ]


# ─────────────────────────────────────────────────────────────────────────────
# Step 3 — Position monitoring (9:45 AM – 3:55 PM)
# ─────────────────────────────────────────────────────────────────────────────

def position_monitor_checklist() -> list[str]:
    """
    Ongoing checks for open positions.
    Run every ~15–30 min or on price alert.
    """
    return [
        "1. Call get_equity_positions(ACCOUNT_NUMBER) — check open positions",
        "2. For each position: get_equity_quotes(symbol) — calculate current P&L",
        "3. If price up $2+/share from entry → move stop to breakeven",
        "4. If price breaks below VWAP → exit immediately (market order)",
        "5. Check daily_pnl — if >= $600 loss → stop all trading, log alert to Notion",
        "6. No averaging down. Ever.",
        "7. Check SPY direction every 30 min — exit longs if SPY turns BEAR",
    ]


# ─────────────────────────────────────────────────────────────────────────────
# Step 4 — EOD cleanup (3:55 PM ET)
# ─────────────────────────────────────────────────────────────────────────────

def eod_checklist() -> list[str]:
    """
    Market close cleanup — no open orders overnight.
    """
    return [
        "1. Call get_equity_orders(ACCOUNT_NUMBER, state='new') — find unfilled orders",
        "2. For each unfilled order: call cancel_equity_order(order_id)",
        "3. Confirm all cancellations succeeded",
        "4. Log cancellation count to Notion daily summary",
    ]


# ─────────────────────────────────────────────────────────────────────────────
# Step 5 — Daily summary (4:05 PM ET)
# ─────────────────────────────────────────────────────────────────────────────

def daily_summary_checklist() -> list[str]:
    """
    End-of-day logging to Notion.
    """
    return [
        "1. Call get_portfolio(ACCOUNT_NUMBER) — final cash + equity value",
        "2. Call get_equity_orders(ACCOUNT_NUMBER, state='filled') — filled trades today",
        "3. Calculate total P&L from fills",
        "4. Call get_equity_positions(ACCOUNT_NUMBER) — any overnight holds (unlikely in cash acct)",
        "5. Write daily summary page to Notion under NEXUS",
        "6. Update Sentinel Portfolio for any closed trades (Status=closed, PnL%)",
        "7. If max loss hit today → add red alert banner to summary",
    ]


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def should_pause_trading(account_cash: float) -> tuple[bool, str]:
    """Return (should_pause, reason) based on account state."""
    if account_cash < ACCOUNT_PAUSE_BELOW:
        return True, f"Account cash ${account_cash:.2f} below ${ACCOUNT_PAUSE_BELOW:,.0f} threshold"
    return False, ""


def compute_daily_pnl(fills: list[dict]) -> float:
    """Sum P&L from a list of fill records {side, price, qty, avg_cost}."""
    total = 0.0
    for f in fills:
        if f.get("side") == "sell":
            total += (f["price"] - f.get("avg_cost", f["price"])) * f["qty"]
    return total


def format_scan_report(setups: list[Any], spy_price: float, spy_bull: bool, account_cash: float) -> str:
    """Format a human-readable scan report for output."""
    now = datetime.now(ET).strftime("%H:%M ET")
    regime = "BULL" if spy_bull else "BEAR"
    lines = [
        f"── Kanth Trading Agent · Scan @ {now} ──────────────────",
        f"SPY ${spy_price:.2f} | Regime: {regime} | Cash: ${account_cash:.2f} | Mode: {'READ-ONLY' if READ_ONLY_MODE else 'LIVE'}",
        "",
    ]
    actionable = [s for s in setups if s.signal in ("STRONG BUY", "BUY", "WATCH")]
    skipped    = [s for s in setups if s.signal == "SKIP"]

    if actionable:
        lines.append("ACTIONABLE SIGNALS:")
        for s in sorted(actionable, key=lambda x: x.score, reverse=True):
            lines.append(
                f"  {s.signal:<11} {s.symbol:<6} score={s.score} "
                f"entry=${s.entry:.2f} stop=${s.stop:.2f} target=${s.target:.2f} "
                f"R:R={s.rr_ratio:.2f} shares={s.shares} risk=${s.risk_usd:.0f}"
            )
            lines.append(f"    → {s.reasoning}")
            if not s.valid:
                lines.append(f"    ⚠ BLOCKED: {s.reject_reason}")
    else:
        lines.append("No actionable signals this scan.")

    lines.append(f"\nSkipped ({len(skipped)}): {', '.join(s.symbol for s in skipped)}")
    lines.append("─" * 60)
    return "\n".join(lines)
