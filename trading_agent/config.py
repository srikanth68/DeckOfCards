"""
Kanth trading agent — configuration.
All hard-coded IDs and parameters live here.
"""

# ── Robinhood ─────────────────────────────────────────────────────────────────
ACCOUNT_NUMBER = "822045407"          # Agentic cash account (agentic_allowed=True)
MAIN_ACCOUNT   = "5RW31286"           # Main margin account (read-only reference)

# ── Notion database / collection IDs ─────────────────────────────────────────
NOTION = {
    "nexus_signals_ds":      "d3032dc0-6e32-4e07-8161-3634e320ac1c",
    "sentinel_portfolio_ds": "ddb7926e-e571-4bac-8fff-f24e9da95d76",
    "watchlist_ds":          "faf360af-a088-49e2-a2ed-0a8b5635a8cd",
    "agent_run_log_ds":      "ed0944e4-a2a4-453a-a9de-1a264866d2ea",   # created Jun 4 2026
    "nexus_page":            "36ab890b-586e-813c-af5c-f93f9cba7dae",
    "claude_memory_page":    "369b890b-586e-81d6-b477-eab660fe0f89",
}

# ── Risk rules ────────────────────────────────────────────────────────────────
MAX_LOSS_PER_TRADE   = 160.00   # USD
MIN_PROFIT_TARGET    = 200.00   # USD
DAILY_MAX_LOSS       = 600.00   # USD hard stop
ACCOUNT_PAUSE_BELOW  = 1_000.0  # Alert Kanth if balance drops below this

MIN_RR_RATIO    = 1.25          # Minimum risk:reward
MIN_VOLUME_MULT = 1.5           # Entry candle must be 1.5× average volume

# ── Screening filters ─────────────────────────────────────────────────────────
SCREEN = {
    "price_min": 15,
    "price_max": 500,
    "avg_vol_min": 1_000_000,
    "beta_max": 2.0,
    "stop_distance_max": 3.0,   # Preferred max stop distance in dollars
    "rsi_min": 35,
    "rsi_max": 65,
}

# ── Market timing (ET) ────────────────────────────────────────────────────────
ENTRY_START_HOUR,   ENTRY_START_MIN   = 9, 45
EOD_CANCEL_HOUR,    EOD_CANCEL_MIN    = 15, 55
MARKET_CLOSE_HOUR,  MARKET_CLOSE_MIN  = 16, 0
DAILY_SUMMARY_HOUR, DAILY_SUMMARY_MIN = 16, 5

# ── Watchlist ─────────────────────────────────────────────────────────────────
# Quality large-caps matching Kanth's screening criteria.
# Price $15–$500 | Vol >1M | Market cap >$5B | Beta <2.0 | No meme/crypto.
WATCHLIST = [
    "AAPL",  # Apple          – $311  | mega-cap, liquid
    "MSFT",  # Microsoft      – $428  | mega-cap, liquid
    "GOOGL", # Alphabet       – $372  | mega-cap, liquid
    "NVDA",  # NVIDIA         – $218  | semi, liquid
    "AMZN",  # Amazon         – $253  | mega-cap, liquid
    "TSLA",  # Tesla          – $418  | liquid, higher vol
    "META",  # Meta           – $627  | OVER $500 — monitor only
    "AMD",   # AMD            – $523  | OVER $500 — monitor only
    "JPM",   # JPMorgan       – financials proxy
    "BAC",   # BofA           – lower price, high vol
    "SBUX",  # Starbucks      – consumer, lower beta
    "NFLX",  # Netflix        – media, liquid
    "CRM",   # Salesforce     – tech SaaS
    "MU",    # Micron         – semi, cyclical
    "INTC",  # Intel          – semi, lower price
    "PYPL",  # PayPal         – fintech, lower price
    "DIS",   # Disney         – consumer, media
    "SPY",   # S&P 500 ETF    – market direction gauge
    "QQQ",   # NASDAQ 100 ETF – tech direction gauge
]

# ── Execution mode ────────────────────────────────────────────────────────────
READ_ONLY_MODE = True   # True = signal + log only. Set False to enable live orders.
