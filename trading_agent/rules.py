"""
Kanth's trading rules as pure, testable functions.
No I/O, no MCP calls — just logic.
"""

from dataclasses import dataclass
from typing import Optional
from datetime import datetime, time
import pytz

ET = pytz.timezone("America/New_York")


@dataclass
class Quote:
    symbol: str
    price: float
    prev_close: float
    bid: float
    ask: float

    @property
    def gap_pct(self) -> float:
        return (self.price - self.prev_close) / self.prev_close * 100


@dataclass
class Setup:
    symbol: str
    entry: float
    stop: float
    target: float
    shares: int
    risk_usd: float
    reward_usd: float
    rr_ratio: float
    score: int
    signal: str           # STRONG BUY | BUY | WATCH | SKIP
    reasoning: str
    valid: bool
    reject_reason: str = ""


def size_position(entry: float, stop: float, max_risk: float = 160.0) -> int:
    """shares = max_risk / stop_distance, floored to whole shares."""
    stop_distance = abs(entry - stop)
    if stop_distance <= 0:
        return 0
    return max(1, int(max_risk / stop_distance))


def calc_target(entry: float, stop: float, rr: float = 1.25) -> float:
    """Minimum target based on R:R ratio."""
    stop_distance = abs(entry - stop)
    return round(entry + stop_distance * rr, 2)


def is_trading_hours(now: Optional[datetime] = None) -> bool:
    """True during 9:45 AM – 3:55 PM ET on weekdays."""
    if now is None:
        now = datetime.now(ET)
    if now.weekday() >= 5:  # Saturday / Sunday
        return False
    t = now.time()
    return time(9, 45) <= t <= time(15, 55)


def is_pre_market(now: Optional[datetime] = None) -> bool:
    """True 4 AM – 9:30 AM ET."""
    if now is None:
        now = datetime.now(ET)
    t = now.time()
    return time(4, 0) <= t < time(9, 30)


def spy_direction(spy_price: float, spy_vwap: float) -> str:
    """BULL if SPY is above VWAP, BEAR otherwise."""
    return "BULL" if spy_price > spy_vwap else "BEAR"


def check_gap(gap_pct: float, max_gap: float = 4.0) -> bool:
    """Return True if the gap is acceptable (not chasing)."""
    return abs(gap_pct) <= max_gap


def screen_symbol(
    price: float,
    avg_volume: float,
    beta: float,
    price_min: float = 15,
    price_max: float = 500,
    vol_min: float = 1_000_000,
    beta_max: float = 2.0,
) -> tuple[bool, str]:
    """Screen a symbol against Kanth's baseline criteria. Returns (pass, reason)."""
    if not (price_min <= price <= price_max):
        return False, f"price ${price:.2f} outside ${price_min}–${price_max}"
    if avg_volume < vol_min:
        return False, f"avg vol {avg_volume:,.0f} < {vol_min:,.0f}"
    if beta > beta_max:
        return False, f"beta {beta:.2f} > {beta_max}"
    return True, ""


def score_setup(
    above_vwap: bool,
    volume_spike: bool,
    rsi: float,
    macd_bullish: bool,
    gap_ok: bool,
    spy_bull: bool,
    stop_distance: float,
    rsi_min: float = 35,
    rsi_max: float = 65,
) -> tuple[int, list[str]]:
    """
    Score a setup 0–100. Returns (score, list_of_reasons).
    Scoring weights align with Kanth's entry checklist.
    """
    score = 0
    reasons = []

    if spy_bull:
        score += 20
        reasons.append("SPY above VWAP")
    else:
        reasons.append("SPY below VWAP — longs risky")

    if above_vwap:
        score += 20
        reasons.append("price reclaiming VWAP")
    else:
        reasons.append("price below VWAP")

    if volume_spike:
        score += 20
        reasons.append("1.5× volume spike on entry candle")
    else:
        reasons.append("no volume confirmation")

    if rsi_min <= rsi <= rsi_max:
        score += 15
        reasons.append(f"RSI {rsi:.0f} in range")
    elif rsi < rsi_min:
        reasons.append(f"RSI {rsi:.0f} oversold")
    else:
        reasons.append(f"RSI {rsi:.0f} overbought")

    if macd_bullish:
        score += 15
        reasons.append("MACD bullish crossover")
    else:
        reasons.append("MACD not confirmed")

    if gap_ok:
        score += 5
        reasons.append("gap within 4%")
    else:
        reasons.append("gap >4% — chasing risk")

    if stop_distance <= 3.0:
        score += 5
        reasons.append(f"tight stop ${stop_distance:.2f}")
    else:
        reasons.append(f"wide stop ${stop_distance:.2f}")

    return score, reasons


def score_to_signal(score: int) -> str:
    if score >= 78:
        return "STRONG BUY"
    elif score >= 62:
        return "BUY"
    elif score >= 48:
        return "WATCH"
    else:
        return "SKIP"


def validate_entry(
    entry: float,
    stop: float,
    target: float,
    account_cash: float,
    shares: int,
    min_rr: float = 1.25,
) -> tuple[bool, str]:
    """Final entry gate. Returns (valid, reject_reason)."""
    cost = entry * shares
    risk = (entry - stop) * shares
    reward = (target - entry) * shares
    rr = reward / risk if risk > 0 else 0

    if rr < min_rr:
        return False, f"R:R {rr:.2f} below {min_rr}"
    if cost > account_cash:
        return False, f"position cost ${cost:.0f} exceeds cash ${account_cash:.0f}"
    if risk > 160:
        return False, f"risk ${risk:.0f} exceeds $160 limit"
    return True, ""
