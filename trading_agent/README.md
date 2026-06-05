# Kanth Trading Agent

Autonomous swing/day trading agent for Kanth's strategy.
Runs via **Claude Code on the web** using Robinhood MCP + Notion MCP.

## Architecture

```
Claude Code session
  ├── Robinhood MCP  → live quotes, order execution (account 822045407)
  └── Notion MCP     → logging, signals, portfolio tracking
```

## Notion Infrastructure

| Database | Purpose | Collection ID |
|----------|---------|---------------|
| Nexus Signals | Trade signals per scan | `d3032dc0-6e32-4e07-8161-3634e320ac1c` |
| Sentinel Portfolio | Open/closed positions | `ddb7926e-e571-4bac-8fff-f24e9da95d76` |
| Watchlist | Screened tickers | `faf360af-a088-49e2-a2ed-0a8b5635a8cd` |
| Agent Run Log | Per-run audit trail | `ed0944e4-a2a4-453a-a9de-1a264866d2ea` |

## Robinhood Accounts

| Account | Type | Purpose |
|---------|------|---------|
| 5RW31286 | Margin | Main trading (Kanth executes) |
| 822045407 | Cash / Agentic | Claude executes autonomously |

## Daily Schedule (ET, Mon–Fri)

| Time | Action |
|------|--------|
| 09:30 | Pre-market scan — gaps, volume, overnight moves |
| 09:45 | Post-open scan — first 15-min candle confirmed, VWAP check |
| 09:45–15:55 | Monitor positions — stop management, VWAP exits |
| 15:55 | Cancel all unfilled orders |
| 16:05 | Daily summary → Notion |

## Core Rules (Non-Negotiable)

- **No entries before 9:45 AM ET** (first 15-min candle must close)
- **SPY above VWAP** before any long entry
- **Sizing:** `shares = $160 ÷ (entry − stop)` — never override
- **Max loss/trade:** $160 | **Daily hard stop:** $600
- **Min R:R:** 1.25:1
- **Exit on VWAP break** — not candle noise
- **Move stop to BE** once up $2/share
- **No revenge trading. No averaging down.**
- **Cancel all unfilled orders** by 3:55 PM ET

## Mode

`READ_ONLY_MODE = True` in `config.py` — Claude logs signals only, no live orders.
Set to `False` once Kanth approves live execution.

> **Account note:** Agentic account currently $143.60 — below the $1,000 pause
> threshold. Kanth should top up before enabling live trading. Signals are sized
> for the main Webull account; fractional execution only on agentic account.

## Signal Scoring

| Score | Label | Action |
|-------|-------|--------|
| 78+ | STRONG BUY | Execute + log |
| 62+ | BUY | Execute + log |
| 48+ | WATCH | Log only |
| <48 | SKIP | Discard |

## Watchlist

19 symbols: `AAPL MSFT GOOGL NVDA AMZN TSLA JPM BAC SBUX NFLX CRM MU INTC PYPL DIS META AMD SPY QQQ`

META/AMD/MU currently over $500 — monitor only, not traded.
