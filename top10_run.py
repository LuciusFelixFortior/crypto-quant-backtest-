#!/usr/bin/env python3
"""Top-10 coins x top-10 strategies, $100 simulation.

市值前10可交易币 × 前10策略，初始资金100美元等分（每币10美元）。
Each strategy runs independently on every coin sleeve; sleeve equity
curves are summed into one $100 portfolio curve per strategy.
Real daily OHLC: Yahoo Finance (9 coins) + Coinbase (HYPE).
Simulation only — no exchange keys, no orders, not financial advice.
纯模拟，不连交易所账户、不下真单。
"""
from __future__ import annotations

import argparse
import json
import math
import statistics
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

import main as engine

UA = {"User-Agent": "Mozilla/5.0 (crypto-quant-backtest top10_run)"}


def _get_json(url: str):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def fetch_yahoo(ticker: str, days: int = 900) -> list:
    end = datetime.now(timezone.utc)
    start = end - timedelta(days=days)
    url = ("https://query1.finance.yahoo.com/v8/finance/chart/"
           + urllib.parse.quote(ticker)
           + f"?period1={int(start.timestamp())}&period2={int(end.timestamp())}"
             "&interval=1d")
    data = _get_json(url)
    result = data["chart"]["result"][0]
    quote = result["indicators"]["quote"][0]
    bars = []
    for i, ts in enumerate(result["timestamp"]):
        vals = [quote[k][i] for k in ("open", "high", "low", "close")]
        if any(v is None for v in vals):
            continue
        day = datetime.fromtimestamp(ts, timezone.utc).date().isoformat()
        bars.append(engine.Bar(day, *vals, quote["volume"][i] or 0.0))
    return bars


def fetch_coinbase(product: str = "HYPE-USD", days: int = 900) -> list:
    """Coinbase candles, max 300 per request, paged in chunks."""
    end = datetime.now(timezone.utc).date()
    start = end - timedelta(days=days)
    rows = {}
    cur = start
    while cur < end:
        nxt = min(cur + timedelta(days=290), end)
        url = (f"https://api.exchange.coinbase.com/products/{product}/candles"
               f"?granularity=86400&start={cur}T00:00:00Z&end={nxt}T00:00:00Z")
        for ts, low, high, open_, close, vol in _get_json(url):
            day = datetime.fromtimestamp(ts, timezone.utc).date().isoformat()
            rows[day] = engine.Bar(day, open_, high, low, close, vol)
        cur = nxt
    return [rows[d] for d in sorted(rows)]


def fetch_all(days: int = 900) -> dict:
    """{symbol: [Bar]} trimmed to common dates, last (incomplete) day dropped."""
    raw = {}
    for symbol, _name, _rank, ticker in engine.TOP10_COINS:
        raw[symbol] = fetch_yahoo(ticker, days) if ticker else fetch_coinbase(days=days)
        if len(raw[symbol]) < 120:
            raise RuntimeError(f"{symbol}: only {len(raw[symbol])} bars fetched")
    common = set.intersection(*[{b.date for b in v} for v in raw.values()])
    dates = sorted(common)[:-1]  # drop today's incomplete bar
    keep = set(dates)
    return {s: [b for b in v if b.date in keep] for s, v in raw.items()}


def aggregate(results: list, cash: float) -> dict:
    """Sum per-coin sleeve equity curves into one portfolio result."""
    curves = [[v for _d, v in r.equity_curve] for r in results]
    n = min(len(c) for c in curves)
    equity = [sum(c[i] for c in curves) for i in range(n)]
    dates = [d for d, _v in results[0].equity_curve][:n]
    rets = [equity[i] / equity[i - 1] - 1.0 for i in range(1, n)
            if equity[i - 1] > 0]
    dd, peak_i, trough_i = engine.max_drawdown(equity, dates)
    sd = statistics.pstdev(rets) if len(rets) > 1 else 0.0
    sharpe = (statistics.fmean(rets) / sd * math.sqrt(365)) if sd > 0 else 0.0
    years = max(n / 365.0, 1e-9)
    return {
        "final_equity": equity[-1],
        "total_return": equity[-1] / cash - 1.0,
        "cagr": (equity[-1] / cash) ** (1.0 / years) - 1.0,
        "sharpe": sharpe,
        "max_drawdown": dd,
        "max_dd_peak_date": dates[peak_i],
        "max_dd_trough_date": dates[trough_i],
        "trades": sum(r.trade_count for r in results),
        "fees": sum(r.total_fees for r in results),
        "equity": equity,
        "dates": dates,
    }


def run(cash: float = engine.INITIAL_CASH_USD, fee_bps: float = 10.0,
        slippage_bps: float = 5.0, bars_by_coin: dict | None = None) -> dict:
    bars_by_coin = bars_by_coin or fetch_all()
    sleeve = cash / len(engine.TOP10_COINS)
    per_strategy, matrix = {}, {}
    for strat in engine.TOP10_STRATEGIES:
        results = {}
        for symbol, _n, _r, _t in engine.TOP10_COINS:
            results[symbol] = engine.backtest_strategy(
                strat, bars_by_coin[symbol], initial_cash=sleeve,
                fee_bps=fee_bps, slippage_bps=slippage_bps)
        per_strategy[strat] = aggregate(list(results.values()), cash)
        matrix[strat] = {s: r.final_equity for s, r in results.items()}
    # buy & hold benchmark on the same sleeves
    bh = [engine.backtest_strategy("buy_hold", bars_by_coin[s],
                                   initial_cash=sleeve, fee_bps=fee_bps,
                                   slippage_bps=slippage_bps)
          for s, _n, _r, _t in engine.TOP10_COINS]
    dates = [b.date for b in next(iter(bars_by_coin.values()))]
    return {"cash": cash, "sleeve": sleeve, "dates": dates,
            "per_strategy": per_strategy, "matrix": matrix,
            "buy_hold": aggregate(bh, cash),
            "last_close": {s: bars_by_coin[s][-1].close
                           for s, _n, _r, _t in engine.TOP10_COINS}}


def report_markdown(out: dict, run_date: str) -> str:
    dates, cash = out["dates"], out["cash"]
    lines = [
        "# Crypto Top-10 x Top-10 Simulation 数字货币前10币×前10策略模拟",
        "",
        f"- Run date / 运行日期: {run_date}",
        f"- Window / 窗口: {dates[0]} → {dates[-1]} ({len(dates)} daily bars, "
        "common dates; HYPE listing history limits the window)",
        f"- Initial cash / 初始资金: ${cash:.2f}, equal sleeves "
        f"${out['sleeve']:.2f} per coin, no rebalancing",
        "- Costs / 成本: 10 bps fee + 5 bps slippage per fill, "
        "signal at close, fill at next open",
        "- Data / 数据: real daily OHLC, Yahoo Finance (9 coins) + "
        "Coinbase (HYPE); not intraday real-time",
        "- Coins / 币种: market-cap top-10 tradable (2026-12-21 CoinPaprika; "
        "USDT/USDC stablecoins and STETH excluded, next tradable fill in)",
        "- Simulation only, spot long-only, no leverage/shorting, "
        "no exchange connection, no real orders. 纯模拟，不下真单。",
        "",
        "## Coins 市值前10可交易币",
        "",
        "| # | Coin | Mkt-cap rank | Last close (USD) |",
        "|---|---|---|---|",
    ]
    for i, (sym, name, rank, _t) in enumerate(engine.TOP10_COINS, 1):
        lines.append(f"| {i} | {sym} {name} | #{rank} | "
                     f"{out['last_close'][sym]:,.4f} |")
    lines += ["", "## Strategy leaderboard 策略排行榜（$100组合）", "",
              "| Rank | Strategy 策略 | Final $ | Return | CAGR | Sharpe | "
              "MaxDD | Trades | Fees $ |",
              "|---|---|---|---|---|---|---|---|---|"]
    ranked = sorted(out["per_strategy"].items(),
                    key=lambda kv: kv[1]["sharpe"], reverse=True)
    for i, (strat, r) in enumerate(ranked, 1):
        info = engine.STRATEGIES[strat]
        lines.append(
            f"| {i} | `{strat}` {info.title_zh} | {r['final_equity']:.2f} | "
            f"{r['total_return']:+.2%} | {r['cagr']:+.2%} | {r['sharpe']:.2f} | "
            f"{r['max_drawdown']:.2%} | {r['trades']} | {r['fees']:.2f} |")
    bh = out["buy_hold"]
    lines.append(f"| — | `buy_hold` 买入持有（基准） | {bh['final_equity']:.2f} | "
                 f"{bh['total_return']:+.2%} | {bh['cagr']:+.2%} | "
                 f"{bh['sharpe']:.2f} | {bh['max_drawdown']:.2%} | "
                 f"{bh['trades']} | {bh['fees']:.2f} |")
    lines += ["", "## Per-coin final equity 每币终值（每格$10起步）", "",
              "| Strategy | " + " | ".join(s for s, *_ in engine.TOP10_COINS) + " |",
              "|---|" + "---|" * len(engine.TOP10_COINS)]
    for strat in engine.TOP10_STRATEGIES:
        row = " | ".join(f"{out['matrix'][strat][s]:.2f}"
                         for s, *_ in engine.TOP10_COINS)
        lines.append(f"| `{strat}` | {row} |")
    lines += ["",
              "Past simulation is not a return promise. Window is short "
              "(HYPE history) and ranking can flip in another window. "
              "模拟不代表收益，窗口短，换窗口排名可能反转。", ""]
    return "\n".join(lines)


def main_cli(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--cash", type=float, default=engine.INITIAL_CASH_USD)
    ap.add_argument("--output", default="reports/top10-latest.md")
    args = ap.parse_args(argv)
    out = run(cash=args.cash)
    run_date = datetime.now(timezone.utc).date().isoformat()
    md = report_markdown(out, run_date)
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    Path(args.output).write_text(md, encoding="utf-8")
    print(md)
    print(f"[written to {args.output}]")
    return 0


if __name__ == "__main__":
    raise SystemExit(main_cli())
