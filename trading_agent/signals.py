"""
Signal evaluation: combines live quote data + indicators into Setup objects.
VWAP is approximated from open + price action when intraday data is limited.
"""

from .rules import (
    Quote, Setup, size_position, calc_target,
    score_setup, score_to_signal, validate_entry,
    check_gap, screen_symbol,
)
from .config import SCREEN, MAX_LOSS_PER_TRADE, MIN_RR_RATIO


def evaluate_setup(
    symbol: str,
    price: float,
    prev_close: float,
    vwap: float,
    rsi: float,
    macd_bullish: bool,
    avg_volume: float,
    current_volume: float,
    beta: float,
    account_cash: float,
    spy_bull: bool,
    stop_hint: float | None = None,
) -> Setup:
    """
    Evaluate a full setup for a given symbol. Returns a Setup dataclass.
    stop_hint: if the caller knows a support level, use it; otherwise auto-placed.
    """
    # Screen
    passes, reject_reason = screen_symbol(
        price=price,
        avg_volume=avg_volume,
        beta=beta,
        price_min=SCREEN["price_min"],
        price_max=SCREEN["price_max"],
        vol_min=SCREEN["avg_vol_min"],
        beta_max=SCREEN["beta_max"],
    )
    if not passes:
        return Setup(
            symbol=symbol, entry=price, stop=0, target=0, shares=0,
            risk_usd=0, reward_usd=0, rr_ratio=0, score=0,
            signal="SKIP", reasoning=reject_reason, valid=False,
            reject_reason=reject_reason,
        )

    gap_pct = (price - prev_close) / prev_close * 100
    gap_ok = check_gap(gap_pct)
    volume_spike = current_volume >= avg_volume * SCREEN["min_volume_mult"] if "min_volume_mult" in SCREEN else current_volume >= avg_volume * 1.5
    above_vwap = price >= vwap
    stop_distance_hint = abs(price - (stop_hint or vwap))

    # Score
    score, reasons = score_setup(
        above_vwap=above_vwap,
        volume_spike=volume_spike,
        rsi=rsi,
        macd_bullish=macd_bullish,
        gap_ok=gap_ok,
        spy_bull=spy_bull,
        stop_distance=stop_distance_hint,
        rsi_min=SCREEN["rsi_min"],
        rsi_max=SCREEN["rsi_max"],
    )

    signal = score_to_signal(score)
    if signal == "SKIP":
        reasoning = "; ".join(reasons)
        return Setup(
            symbol=symbol, entry=price, stop=0, target=0, shares=0,
            risk_usd=0, reward_usd=0, rr_ratio=0, score=score,
            signal="SKIP", reasoning=reasoning, valid=False,
            reject_reason=f"score {score} < 48",
        )

    # Size the trade
    entry = price
    stop = stop_hint if stop_hint else round(vwap - 0.10, 2)
    stop = min(stop, entry - 0.01)
    shares = size_position(entry, stop, MAX_LOSS_PER_TRADE)
    target = calc_target(entry, stop, MIN_RR_RATIO)

    stop_distance = entry - stop
    risk_usd = stop_distance * shares
    reward_usd = (target - entry) * shares
    rr_ratio = round(reward_usd / risk_usd, 2) if risk_usd > 0 else 0

    # Final validation
    valid, reject = validate_entry(
        entry=entry, stop=stop, target=target,
        account_cash=account_cash, shares=shares,
    )

    reasoning = "; ".join(reasons)
    return Setup(
        symbol=symbol,
        entry=round(entry, 2),
        stop=round(stop, 2),
        target=round(target, 2),
        shares=shares,
        risk_usd=round(risk_usd, 2),
        reward_usd=round(reward_usd, 2),
        rr_ratio=rr_ratio,
        score=score,
        signal=signal,
        reasoning=reasoning,
        valid=valid,
        reject_reason=reject,
    )
