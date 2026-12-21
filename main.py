#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
crypto-quant-backtest —— 加密货币量化回测工具箱（纯 Python 标准库，零依赖）

Spot, long-only crypto backtesting for people who hate leverage.

Twelve classic long-only spot strategies — buy & hold, SMA / EMA cross,
200-day trend filter, RSI mean reversion, MACD, Bollinger reversion,
momentum, Donchian breakout, grid-lite dip-buying, DCA (定投) and a
fear-&-greed proxy — on one honest engine: signals are formed at the
close of bar *i* and filled at the open of bar *i+1* (no lookahead),
every fill pays fees + slippage in basis points, and every result ships
with CAGR, Sharpe, Sortino, Calmar, max drawdown (with dates), win
rate, profit factor, VaR / CVaR, turnover and total fees paid.

Bring your own OHLCV CSV (Binance / Kraken / Coinbase header styles and
millisecond timestamps are auto-detected), or run the built-in demo on
clearly-labelled SYNTHETIC data. Parameter sweeps, walk-forward
validation and Monte Carlo resampling are included so you can see how
easily a beautiful backtest falls apart out of sample.

设计原则（与作者的交易纪律一致）：
- 只做现货、只做多：不加杠杆、不做空、不碰合约、不高频。
  仓位目标只有 0..1 之间的比例，永远不会超过 1。
- 信号在第 i 根 K 线收盘后产生，第 i+1 根开盘成交，杜绝未来函数。
- 手续费与滑点按基点（bps）计入每笔成交，回测不自欺欺人。
- 加密货币一年交易 365 天，年化指标按 365 天计算（不是股市的 252）。
- 回测好看不等于能赚钱：内置参数扫描的过拟合警告、走步验证
  （walk-forward）与蒙特卡洛重抽样，专门用来拆自己的台。

本工具仅供学习研究，不构成投资建议。没有实盘下单代码，
没有 API key，没有联网请求——它只读你给的 CSV，只算账。
"""

from __future__ import annotations

import argparse
import csv
import itertools
import json
import math
import random
import statistics
import sys
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Callable, Iterable, Optional, Sequence

# Crypto trades every calendar day. Annualisation uses 365, not 252.
TRADING_DAYS = 365
EPS = 1e-12

HONEST_WARNINGS = [
    "Spot, long-only only: no leverage, no shorting, no futures, no margin. "
    "Target weights are always between 0 and 1.",
    "Past performance does not predict future results. A backtest is a "
    "hypothesis about the past, not a promise about tomorrow.",
    "Demo data in this repo is SYNTHETIC and fictional. It demonstrates the "
    "workflow; it is not real BTC/ETH history and proves nothing.",
    "Fees, slippage, spread, funding, taxes, exchange failure and your own "
    "panic are real. This engine models fees + slippage only.",
    "Survivorship bias: backtesting only coins that still exist flatters "
    "every strategy. Dead coins do not appear in your CSV.",
    "This is education software, not financial advice. Simulation first; "
    "any live decision is yours alone.",
]


# --------------------------------------------------------------------------
# 数据层 Data layer
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class Bar:
    """One OHLCV bar. ``date`` is an ISO string (YYYY-MM-DD or datetime)."""
    date: str
    open: float
    high: float
    low: float
    close: float
    volume: float = 0.0


@dataclass
class Trade:
    """One completed round trip (entry fill -> exit fill)."""
    entry_date: str
    entry_price: float
    exit_date: str
    exit_price: float
    units: float
    pnl: float
    return_pct: float
    holding_bars: int
    exit_reason: str = "signal"  # signal | stop_loss | take_profit | end


@dataclass
class Fill:
    """One executed fill (buy or sell) inside the engine."""
    date: str
    side: str            # "buy" | "sell"
    price: float         # price after slippage
    units: float
    notional: float
    fee: float
    reason: str = "signal"


@dataclass
class BacktestResult:
    strategy: str
    params: dict
    bars: int
    start_date: str
    end_date: str
    initial_cash: float
    final_equity: float
    total_return: float
    cagr: float
    annual_volatility: float
    sharpe: float
    sortino: float
    calmar: float
    max_drawdown: float
    max_dd_peak_date: str
    max_dd_trough_date: str
    win_rate: float
    profit_factor: float
    avg_win_pct: float
    avg_loss_pct: float
    expectancy_pct: float
    var_95: float
    var_99: float
    cvar_95: float
    turnover: float
    total_fees: float
    exposure_pct: float
    trades: list = field(default_factory=list)       # list[Trade]
    fills: list = field(default_factory=list)        # list[Fill]
    equity_curve: list = field(default_factory=list)  # list[(date, equity)]
    daily_returns: list = field(default_factory=list)

    @property
    def trade_count(self) -> int:
        return len(self.trades)

    def summary_dict(self) -> dict:
        """JSON-friendly summary without the bulky curves."""
        d = asdict(self)
        d.pop("equity_curve", None)
        d.pop("daily_returns", None)
        d["trade_count"] = self.trade_count
        return d


# Header aliases seen in the wild. Binance klines CSV exports use
# "Open time,Open,High,Low,Close,Volume,..."; Kraken OHLC exports use
# "time,open,high,low,close,vwap,volume,count"; Coinbase / ccxt style
# files use "timestamp,low,high,open,close,volume" (note the order!).
# We map by NAME, never by position, when a header row exists.
_HEADER_ALIASES = {
    "date": "date", "time": "date", "timestamp": "date",
    "open_time": "date", "open time": "date", "datetime": "date",
    "opentime": "date", "ts": "date", "day": "date",
    "open": "open", "o": "open",
    "high": "high", "h": "high",
    "low": "low", "l": "low",
    "close": "close", "c": "close", "price": "close",
    "volume": "volume", "vol": "volume", "v": "volume",
    "base_volume": "volume", "quote_volume": "quote_volume",
}


def _normalise_header(name: str) -> str:
    return name.strip().strip('"').strip("'").lower().replace("-", "_")


def parse_timestamp(raw: str) -> str:
    """Parse a date / datetime / epoch-seconds / epoch-milliseconds cell.

    Returns an ISO date (or datetime) string in UTC. Millisecond epochs
    (Binance style, e.g. 1704067200000) and second epochs are detected
    by magnitude. Raises ValueError on anything unrecognisable.
    """
    s = str(raw).strip().strip('"').strip("'")
    if not s:
        raise ValueError("empty timestamp")
    # Pure number? Epoch seconds (~1.7e9) or milliseconds (~1.7e12),
    # possibly microseconds (~1.7e15) from some exchanges.
    try:
        num = float(s)
        is_number = True
    except ValueError:
        is_number = False
    if is_number and ("." not in s or s.replace(".", "", 1).isdigit()):
        # A bare 8-digit number like 20240101 is a YYYYMMDD date, not epoch.
        if len(s.split(".")[0]) == 8 and 1900 <= int(s[:4]) <= 2100:
            d = datetime.strptime(s[:8], "%Y%m%d").date()
            return d.isoformat()
        if abs(num) >= 1e14:        # microseconds
            num /= 1_000_000.0
        elif abs(num) >= 1e11:      # milliseconds
            num /= 1_000.0
        if abs(num) >= 1e8:         # plausible epoch seconds
            dt = datetime.fromtimestamp(num, tz=timezone.utc)
            if dt.hour == dt.minute == dt.second == 0:
                return dt.date().isoformat()
            return dt.strftime("%Y-%m-%d %H:%M:%S")
    # ISO-ish strings: 2024-01-01, 2024/01/01, 2024-01-01T00:00:00Z, ...
    cleaned = s.replace("/", "-").replace("T", " ").rstrip("Zz").strip()
    for fmt in ("%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S",
                "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            dt = datetime.strptime(cleaned, fmt)
        except ValueError:
            continue
        if dt.hour == dt.minute == dt.second == 0:
            return dt.date().isoformat()
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    raise ValueError(f"unrecognised timestamp: {raw!r}")


def _to_float(raw, what: str) -> float:
    s = str(raw).strip().replace(",", "").strip('"')
    if s in ("", "-", "null", "None", "nan", "NaN"):
        raise ValueError(f"missing {what}")
    return float(s)


def _validate_bar(bar: Bar) -> None:
    for name in ("open", "high", "low", "close"):
        v = getattr(bar, name)
        if not math.isfinite(v) or v <= 0:
            raise ValueError(f"{bar.date}: {name} must be > 0, got {v}")
    if bar.high < max(bar.open, bar.close) - 1e-9:
        raise ValueError(f"{bar.date}: high below open/close")
    if bar.low > min(bar.open, bar.close) + 1e-9:
        raise ValueError(f"{bar.date}: low above open/close")
    if bar.volume < 0:
        raise ValueError(f"{bar.date}: negative volume")


def load_csv(path) -> list:
    """Load OHLCV bars from a CSV file.

    Supported layouts (auto-detected):
    * Header row with named columns in ANY order — Binance
      (``Open time,Open,High,Low,Close,Volume,...``), Kraken
      (``time,open,high,low,close,vwap,volume,count``), Coinbase/ccxt
      (``timestamp,low,high,open,close,volume``), plain
      (``date,open,high,low,close,volume``). Volume is optional.
    * Headerless Binance klines: ``open_time,open,high,low,close,volume,
      close_time,...`` with millisecond timestamps.
    * Headerless plain: ``date,open,high,low,close[,volume]``.

    Rows are sorted by timestamp; duplicate timestamps keep the last row.
    Raises ValueError with the offending line number on bad data —
    silently repairing market data is how backtests lie.
    """
    text_path = Path(path)
    rows = []
    with text_path.open(newline="", encoding="utf-8-sig") as fh:
        sample = fh.read(8192)
        fh.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
        except csv.Error:
            dialect = csv.excel
        reader = csv.reader(fh, dialect)
        for lineno, row in enumerate(reader, start=1):
            if not row or all(not c.strip() for c in row):
                continue
            rows.append((lineno, [c.strip() for c in row]))
    if not rows:
        raise ValueError(f"{path}: empty CSV")

    first_lineno, first = rows[0]
    header_map = {}
    for idx, cell in enumerate(first):
        canon = _HEADER_ALIASES.get(_normalise_header(cell))
        if canon and canon not in header_map:
            header_map[canon] = idx
    has_header = {"date", "open", "high", "low", "close"} <= set(header_map)

    bars_by_date: dict = {}
    if has_header:
        data_rows = rows[1:]
        for lineno, row in data_rows:
            try:
                bar = Bar(
                    date=parse_timestamp(row[header_map["date"]]),
                    open=_to_float(row[header_map["open"]], "open"),
                    high=_to_float(row[header_map["high"]], "high"),
                    low=_to_float(row[header_map["low"]], "low"),
                    close=_to_float(row[header_map["close"]], "close"),
                    volume=(_to_float(row[header_map["volume"]], "volume")
                            if "volume" in header_map
                            and header_map["volume"] < len(row) else 0.0),
                )
                _validate_bar(bar)
            except (ValueError, IndexError) as exc:
                raise ValueError(f"{path}:{lineno}: {exc}") from exc
            bars_by_date[bar.date] = bar
    else:
        # Headerless: date,open,high,low,close[,volume,...]
        for lineno, row in rows:
            if len(row) < 5:
                raise ValueError(
                    f"{path}:{lineno}: expected at least 5 columns, "
                    f"got {len(row)}")
            try:
                bar = Bar(
                    date=parse_timestamp(row[0]),
                    open=_to_float(row[1], "open"),
                    high=_to_float(row[2], "high"),
                    low=_to_float(row[3], "low"),
                    close=_to_float(row[4], "close"),
                    volume=_to_float(row[5], "volume") if len(row) > 5 else 0.0,
                )
                _validate_bar(bar)
            except ValueError as exc:
                raise ValueError(f"{path}:{lineno}: {exc}") from exc
            bars_by_date[bar.date] = bar

    bars = [bars_by_date[k] for k in sorted(bars_by_date)]
    if len(bars) < 2:
        raise ValueError(f"{path}: need at least 2 bars, got {len(bars)}")
    return bars


def closes(bars: Sequence[Bar]) -> list:
    return [b.close for b in bars]


def daily_returns_of(prices: Sequence[float]) -> list:
    out = []
    for i in range(1, len(prices)):
        prev = prices[i - 1]
        out.append(prices[i] / prev - 1.0 if prev > EPS else 0.0)
    return out


# --------------------------------------------------------------------------
# 指标层 Indicators (all causal: value at i uses bars <= i only)
# --------------------------------------------------------------------------

def sma(values: Sequence[float], period: int) -> list:
    """Simple moving average; None during warm-up."""
    if period <= 0:
        raise ValueError("period must be positive")
    out: list = [None] * len(values)
    window_sum = 0.0
    for i, v in enumerate(values):
        window_sum += v
        if i >= period:
            window_sum -= values[i - period]
        if i >= period - 1:
            out[i] = window_sum / period
    return out


def ema(values: Sequence[float], period: int) -> list:
    """Exponential moving average seeded with the SMA of the first window."""
    if period <= 0:
        raise ValueError("period must be positive")
    out: list = [None] * len(values)
    if len(values) < period:
        return out
    k = 2.0 / (period + 1.0)
    seed = sum(values[:period]) / period
    out[period - 1] = seed
    prev = seed
    for i in range(period, len(values)):
        prev = values[i] * k + prev * (1.0 - k)
        out[i] = prev
    return out


def rolling_max(values: Sequence[float], period: int) -> list:
    if period <= 0:
        raise ValueError("period must be positive")
    out: list = [None] * len(values)
    for i in range(len(values)):
        if i >= period - 1:
            out[i] = max(values[i - period + 1:i + 1])
    return out


def rolling_min(values: Sequence[float], period: int) -> list:
    if period <= 0:
        raise ValueError("period must be positive")
    out: list = [None] * len(values)
    for i in range(len(values)):
        if i >= period - 1:
            out[i] = min(values[i - period + 1:i + 1])
    return out


def rolling_std(values: Sequence[float], period: int) -> list:
    """Population standard deviation over a rolling window."""
    if period <= 1:
        raise ValueError("period must be > 1")
    out: list = [None] * len(values)
    for i in range(len(values)):
        if i >= period - 1:
            out[i] = statistics.pstdev(values[i - period + 1:i + 1])
    return out


def rsi(values: Sequence[float], period: int = 14) -> list:
    """Wilder's RSI (0..100). None during warm-up; 100 if no losses."""
    if period <= 0:
        raise ValueError("period must be positive")
    out: list = [None] * len(values)
    if len(values) <= period:
        return out
    gains, losses = [], []
    for i in range(1, period + 1):
        diff = values[i] - values[i - 1]
        gains.append(max(diff, 0.0))
        losses.append(max(-diff, 0.0))
    avg_gain = sum(gains) / period
    avg_loss = sum(losses) / period

    def _rsi_value(ag: float, al: float) -> float:
        if al <= EPS:
            return 100.0 if ag > EPS else 50.0
        rs = ag / al
        return 100.0 - 100.0 / (1.0 + rs)

    out[period] = _rsi_value(avg_gain, avg_loss)
    for i in range(period + 1, len(values)):
        diff = values[i] - values[i - 1]
        avg_gain = (avg_gain * (period - 1) + max(diff, 0.0)) / period
        avg_loss = (avg_loss * (period - 1) + max(-diff, 0.0)) / period
        out[i] = _rsi_value(avg_gain, avg_loss)
    return out


def macd(values: Sequence[float], fast: int = 12, slow: int = 26,
         signal: int = 9):
    """MACD line, signal line, histogram. Returns three lists.

    The signal line is an EMA of the MACD line over the region where the
    MACD line exists; entries before that are None.
    """
    if not (0 < fast < slow):
        raise ValueError("need 0 < fast < slow")
    ema_fast = ema(values, fast)
    ema_slow = ema(values, slow)
    macd_line: list = [None] * len(values)
    for i in range(len(values)):
        if ema_fast[i] is not None and ema_slow[i] is not None:
            macd_line[i] = ema_fast[i] - ema_slow[i]
    signal_line: list = [None] * len(values)
    hist: list = [None] * len(values)
    defined = [(i, v) for i, v in enumerate(macd_line) if v is not None]
    if len(defined) >= signal:
        sub = [v for _, v in defined]
        sub_signal = ema(sub, signal)
        for (i, v), s in zip(defined, sub_signal):
            signal_line[i] = s
            if s is not None:
                hist[i] = v - s
    return macd_line, signal_line, hist


def bollinger(values: Sequence[float], period: int = 20,
              num_std: float = 2.0):
    """Bollinger Bands: (middle, upper, lower)."""
    mid = sma(values, period)
    sd = rolling_std(values, period)
    upper: list = [None] * len(values)
    lower: list = [None] * len(values)
    for i in range(len(values)):
        if mid[i] is not None and sd[i] is not None:
            upper[i] = mid[i] + num_std * sd[i]
            lower[i] = mid[i] - num_std * sd[i]
    return mid, upper, lower


def true_ranges(bars: Sequence[Bar]) -> list:
    out = []
    for i, bar in enumerate(bars):
        if i == 0:
            out.append(bar.high - bar.low)
        else:
            prev_close = bars[i - 1].close
            out.append(max(bar.high - bar.low,
                           abs(bar.high - prev_close),
                           abs(bar.low - prev_close)))
    return out


def atr(bars: Sequence[Bar], period: int = 14) -> list:
    """Wilder's Average True Range."""
    if period <= 0:
        raise ValueError("period must be positive")
    trs = true_ranges(bars)
    out: list = [None] * len(bars)
    if len(bars) < period:
        return out
    value = sum(trs[:period]) / period
    out[period - 1] = value
    for i in range(period, len(bars)):
        value = (value * (period - 1) + trs[i]) / period
        out[i] = value
    return out


def momentum(values: Sequence[float], period: int) -> list:
    """Fractional change over ``period`` bars (0.10 == +10%)."""
    if period <= 0:
        raise ValueError("period must be positive")
    out: list = [None] * len(values)
    for i in range(period, len(values)):
        base = values[i - period]
        if base > EPS:
            out[i] = values[i] / base - 1.0
    return out


def drawdown_from_peak(values: Sequence[float], period: int) -> list:
    """How far below the rolling ``period``-bar high each value sits (>=0)."""
    peaks = rolling_max(values, period)
    out: list = [None] * len(values)
    for i, v in enumerate(values):
        if peaks[i]:
            out[i] = 1.0 - v / peaks[i]
    return out



# --------------------------------------------------------------------------
# 策略层 Strategies
#
# Contract: fn(bars, params) -> list[float] of TARGET WEIGHTS, one per bar,
# each in [0, 1]. Weight w at bar i means "after bar i closes, aim to hold
# w of equity in the coin"; the engine fills at bar i+1's open. Strategies
# must be causal: weights[i] may only use bars[0..i]. Long-only spot means
# weights are never negative and never above 1 — enforced by the engine.
# --------------------------------------------------------------------------

def _clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


def _p(params: dict, key: str, default):
    v = params.get(key, default)
    return type(default)(v) if not isinstance(v, type(default)) else v


def strat_buy_hold(bars, params) -> list:
    """Buy & hold 买入持有: fully invested from the first signal onward."""
    return [1.0] * len(bars)


def strat_sma_cross(bars, params) -> list:
    """SMA crossover 双均线: hold while fast SMA > slow SMA."""
    fast = int(_p(params, "fast", 20))
    slow = int(_p(params, "slow", 50))
    if fast >= slow:
        raise ValueError("sma_cross needs fast < slow")
    c = closes(bars)
    f, s = sma(c, fast), sma(c, slow)
    return [1.0 if (f[i] is not None and s[i] is not None and f[i] > s[i])
            else 0.0 for i in range(len(bars))]


def strat_ema_cross(bars, params) -> list:
    """EMA crossover: like SMA cross but reacts faster to recent prices."""
    fast = int(_p(params, "fast", 12))
    slow = int(_p(params, "slow", 26))
    if fast >= slow:
        raise ValueError("ema_cross needs fast < slow")
    c = closes(bars)
    f, s = ema(c, fast), ema(c, slow)
    return [1.0 if (f[i] is not None and s[i] is not None and f[i] > s[i])
            else 0.0 for i in range(len(bars))]


def strat_trend_200(bars, params) -> list:
    """200-day trend filter 趋势过滤: hold only above the long SMA.

    The single most replicated result in trend following: most catastrophic
    crypto drawdowns happen below the 200-day average. ``buffer`` adds a
    hysteresis band (e.g. 0.02 = exit only 2% below) to cut whipsaws.
    """
    period = int(_p(params, "period", 200))
    buffer = float(_p(params, "buffer", 0.0))
    c = closes(bars)
    line = sma(c, period)
    out, holding = [], False
    for i in range(len(bars)):
        if line[i] is None:
            out.append(0.0)
            continue
        if not holding and c[i] > line[i] * (1.0 + buffer):
            holding = True
        elif holding and c[i] < line[i] * (1.0 - buffer):
            holding = False
        out.append(1.0 if holding else 0.0)
    return out


def strat_rsi_mean_reversion(bars, params) -> list:
    """RSI mean reversion RSI 均值回归: buy oversold, sell back at neutral.

    Enter when RSI < ``buy_below`` (default 30), exit when RSI >
    ``sell_above`` (default 55). Optional ``trend_period`` > 0 adds a
    long-trend guard so you are not catching a falling knife in a bear
    market — the classic way RSI strategies die in crypto.
    """
    period = int(_p(params, "period", 14))
    buy_below = float(_p(params, "buy_below", 30.0))
    sell_above = float(_p(params, "sell_above", 55.0))
    trend_period = int(_p(params, "trend_period", 0))
    c = closes(bars)
    r = rsi(c, period)
    trend = sma(c, trend_period) if trend_period > 0 else [None] * len(c)
    out, holding = [], False
    for i in range(len(bars)):
        if r[i] is None:
            out.append(0.0)
            continue
        trend_ok = (trend_period == 0 or trend[i] is None
                    or c[i] > trend[i])
        if not holding and r[i] < buy_below and trend_ok:
            holding = True
        elif holding and r[i] > sell_above:
            holding = False
        out.append(1.0 if holding else 0.0)
    return out


def strat_macd_trend(bars, params) -> list:
    """MACD trend: hold while MACD line is above its signal line.

    ``require_positive`` additionally demands MACD > 0 (uptrend regime),
    which trades fewer, later entries for fewer bear-market whipsaws.
    """
    fast = int(_p(params, "fast", 12))
    slow = int(_p(params, "slow", 26))
    signal = int(_p(params, "signal", 9))
    require_positive = bool(int(_p(params, "require_positive", 0)))
    c = closes(bars)
    line, sig, _hist = macd(c, fast, slow, signal)
    out = []
    for i in range(len(bars)):
        ok = (line[i] is not None and sig[i] is not None
              and line[i] > sig[i]
              and (not require_positive or line[i] > 0))
        out.append(1.0 if ok else 0.0)
    return out


def strat_bollinger_reversion(bars, params) -> list:
    """Bollinger reversion 布林带回归: buy below lower band, sell at mid.

    Volatility-adaptive dip buying: the cheaper price is relative to its
    own recent volatility, the more interesting it gets. Exits when price
    reclaims the middle band (the mean it reverted to).
    """
    period = int(_p(params, "period", 20))
    num_std = float(_p(params, "num_std", 2.0))
    c = closes(bars)
    mid, _upper, lower = bollinger(c, period, num_std)
    out, holding = [], False
    for i in range(len(bars)):
        if mid[i] is None or lower[i] is None:
            out.append(0.0)
            continue
        if not holding and c[i] < lower[i]:
            holding = True
        elif holding and c[i] >= mid[i]:
            holding = False
        out.append(1.0 if holding else 0.0)
    return out


def strat_momentum(bars, params) -> list:
    """Time-series momentum 动量: hold while trailing return is positive.

    ``lookback``-bar return > ``threshold`` (default 0) means the trend
    over that horizon is up. Crypto momentum is famously strong and
    famously crash-prone; the backtest will show you both.
    """
    lookback = int(_p(params, "lookback", 90))
    threshold = float(_p(params, "threshold", 0.0))
    c = closes(bars)
    mom = momentum(c, lookback)
    return [1.0 if (mom[i] is not None and mom[i] > threshold) else 0.0
            for i in range(len(bars))]


def strat_donchian_breakout(bars, params) -> list:
    """Donchian breakout 唐奇安突破 (Turtle-style, long-only).

    Enter on a close above the prior ``entry``-bar high; exit on a close
    below the prior ``exit``-bar low. The channel uses bars strictly
    before i for the breakout level, so today's close is compared with
    yesterday's channel — no self-referential breakout.
    """
    entry = int(_p(params, "entry", 55))
    exit_ = int(_p(params, "exit", 20))
    highs = [b.high for b in bars]
    lows = [b.low for b in bars]
    c = closes(bars)
    out, holding = [], False
    for i in range(len(bars)):
        if i < max(entry, exit_):
            out.append(0.0)
            continue
        entry_level = max(highs[i - entry:i])
        exit_level = min(lows[i - exit_:i])
        if not holding and c[i] > entry_level:
            holding = True
        elif holding and c[i] < exit_level:
            holding = False
        out.append(1.0 if holding else 0.0)
    return out


def strat_grid_dip(bars, params) -> list:
    """Grid-lite dip buying 网格抄底（简化版）: scale in as price falls.

    Weight grows in ``steps`` equal tranches as price drops further below
    its rolling ``lookback``-bar high: first tranche at ``-step_pct``,
    next at ``-2*step_pct``, and so on. When price recovers to within
    ``exit_pct`` of the high, the grid resets to flat. This is NOT a
    resting-order grid bot — it is a daily-rebalanced approximation that
    shows the shape of the risk: you are most invested at the bottom,
    which is wonderful right up until the bottom keeps falling.
    """
    lookback = int(_p(params, "lookback", 90))
    step_pct = float(_p(params, "step_pct", 0.10))
    steps = int(_p(params, "steps", 4))
    exit_pct = float(_p(params, "exit_pct", 0.02))
    if step_pct <= 0 or steps <= 0:
        raise ValueError("grid_dip needs step_pct > 0 and steps > 0")
    c = closes(bars)
    dd = drawdown_from_peak(c, lookback)
    out = []
    for i in range(len(bars)):
        if dd[i] is None:
            out.append(0.0)
            continue
        if dd[i] <= exit_pct:
            out.append(0.0)
            continue
        tranches = int(dd[i] // step_pct)
        out.append(_clamp01(tranches / steps))
    return out


def strat_dca(bars, params) -> list:
    """DCA ramp 定投（权重版）: build the position in equal time slices.

    Weight rises by 1/``slices`` every ``interval`` bars until fully
    invested, then stays. This models DCA *into* a target allocation
    inside the standard engine. For true cash-flow DCA (fixed amount of
    new money every period, 定投现金流版) use ``main.py dca`` /
    :func:`run_dca`, which tracks contributions separately.
    """
    interval = int(_p(params, "interval", 30))
    slices = int(_p(params, "slices", 12))
    if interval <= 0 or slices <= 0:
        raise ValueError("dca needs interval > 0 and slices > 0")
    out = []
    for i in range(len(bars)):
        done = i // interval + 1
        out.append(_clamp01(done / slices))
    return out


def strat_fear_greed(bars, params) -> list:
    """Fear-&-greed proxy 恐惧贪婪代理: RSI as a sentiment thermometer.

    Real fear-&-greed indices blend volatility, momentum, social data and
    surveys — none of which live in an OHLCV CSV. This proxy maps RSI to
    a 0..100 sentiment score and scales weight linearly: full weight in
    extreme fear (RSI <= ``fear``), zero in extreme greed
    (RSI >= ``greed``), proportional in between. "Be fearful when others
    are greedy" — with the honest caveat that RSI is not "others".
    """
    period = int(_p(params, "period", 14))
    fear = float(_p(params, "fear", 25.0))
    greed = float(_p(params, "greed", 75.0))
    if not fear < greed:
        raise ValueError("fear_greed needs fear < greed")
    c = closes(bars)
    r = rsi(c, period)
    out = []
    for i in range(len(bars)):
        if r[i] is None:
            out.append(0.0)
        elif r[i] <= fear:
            out.append(1.0)
        elif r[i] >= greed:
            out.append(0.0)
        else:
            out.append(_clamp01((greed - r[i]) / (greed - fear)))
    return out


def strat_volatility_target(bars, params) -> list:
    """Volatility targeting 波动率目标: size down when the market screams.

    Hold the trend (above ``trend_period`` SMA) but scale weight so that
    trailing annualised volatility targets ``target_vol``: weight =
    clamp(target_vol / realised_vol). Calm uptrend = full size; violent
    chop = small size. A risk-management overlay, not a crystal ball.
    """
    trend_period = int(_p(params, "trend_period", 100))
    vol_period = int(_p(params, "vol_period", 30))
    target_vol = float(_p(params, "target_vol", 0.60))
    c = closes(bars)
    line = sma(c, trend_period)
    rets = daily_returns_of(c)
    out = []
    for i in range(len(bars)):
        if line[i] is None or c[i] <= line[i] or i < vol_period:
            out.append(0.0)
            continue
        window = rets[i - vol_period:i]
        if len(window) < 2:
            out.append(0.0)
            continue
        realised = statistics.pstdev(window) * math.sqrt(TRADING_DAYS)
        out.append(_clamp01(target_vol / realised) if realised > EPS
                   else 1.0)
    return out


@dataclass(frozen=True)
class StrategyInfo:
    name: str
    title_en: str
    title_zh: str
    family: str
    description: str
    defaults: dict
    fn: Callable


STRATEGIES: dict = {}


def _register(info: StrategyInfo) -> None:
    STRATEGIES[info.name] = info


_register(StrategyInfo(
    "buy_hold", "Buy & Hold", "买入持有", "benchmark",
    "Fully invested from day one. The benchmark every clever idea must "
    "beat after fees — most do not.",
    {}, strat_buy_hold))
_register(StrategyInfo(
    "sma_cross", "SMA Crossover", "双均线交叉", "trend",
    "Hold while the fast SMA is above the slow SMA.",
    {"fast": 20, "slow": 50}, strat_sma_cross))
_register(StrategyInfo(
    "ema_cross", "EMA Crossover", "EMA 交叉", "trend",
    "EMA version of the crossover; weights recent prices more heavily.",
    {"fast": 12, "slow": 26}, strat_ema_cross))
_register(StrategyInfo(
    "trend_200", "200-Day Trend Filter", "200 日趋势过滤", "trend",
    "Hold only above the 200-day SMA; sit in cash below it. Optional "
    "hysteresis buffer against whipsaws.",
    {"period": 200, "buffer": 0.0}, strat_trend_200))
_register(StrategyInfo(
    "rsi_reversion", "RSI Mean Reversion", "RSI 均值回归", "mean-reversion",
    "Buy when RSI is oversold, sell when it normalises. Optional "
    "long-trend guard against catching falling knives.",
    {"period": 14, "buy_below": 30.0, "sell_above": 55.0,
     "trend_period": 0}, strat_rsi_mean_reversion))
_register(StrategyInfo(
    "macd_trend", "MACD Trend", "MACD 趋势", "trend",
    "Hold while the MACD line is above its signal line.",
    {"fast": 12, "slow": 26, "signal": 9, "require_positive": 0},
    strat_macd_trend))
_register(StrategyInfo(
    "bollinger_reversion", "Bollinger Reversion", "布林带回归",
    "mean-reversion",
    "Buy a close below the lower Bollinger Band, sell at the middle band.",
    {"period": 20, "num_std": 2.0}, strat_bollinger_reversion))
_register(StrategyInfo(
    "momentum", "Time-Series Momentum", "时间序列动量", "trend",
    "Hold while the trailing lookback return is positive.",
    {"lookback": 90, "threshold": 0.0}, strat_momentum))
_register(StrategyInfo(
    "donchian", "Donchian Breakout", "唐奇安突破", "breakout",
    "Turtle-style: buy a close above the prior 55-bar high, exit below "
    "the prior 20-bar low.",
    {"entry": 55, "exit": 20}, strat_donchian_breakout))
_register(StrategyInfo(
    "grid_dip", "Grid-Lite Dip Buying", "网格抄底（简化）", "scaling",
    "Scale in tranche by tranche as price falls below its rolling high; "
    "reset near the high. Daily approximation of a grid bot.",
    {"lookback": 90, "step_pct": 0.10, "steps": 4, "exit_pct": 0.02},
    strat_grid_dip))
_register(StrategyInfo(
    "dca", "DCA Ramp", "定投建仓", "scaling",
    "Build to full weight in equal time slices, then hold. For cash-flow "
    "DCA use the `dca` subcommand.",
    {"interval": 30, "slices": 12}, strat_dca))
_register(StrategyInfo(
    "fear_greed", "Fear & Greed Proxy (RSI)", "恐惧贪婪代理", "sentiment",
    "Scale weight by an RSI-based sentiment proxy: full in extreme fear, "
    "zero in extreme greed.",
    {"period": 14, "fear": 25.0, "greed": 75.0}, strat_fear_greed))
_register(StrategyInfo(
    "vol_target", "Volatility Targeting", "波动率目标", "risk-overlay",
    "Trend-filtered, volatility-scaled position sizing.",
    {"trend_period": 100, "vol_period": 30, "target_vol": 0.60},
    strat_volatility_target))


# Ranked top-10 strategy set (2026-12-21): trend first, then
# mean-reversion / scaling / sentiment. Order is the ranking, not a
# performance promise. 前10策略排名：趋势优先。
TOP10_STRATEGIES = [
    "sma_cross",        # 1 双均线
    "donchian",         # 2 唐奇安突破
    "momentum",         # 3 时间序列动量
    "ema_cross",        # 4 EMA交叉
    "macd_trend",       # 5 MACD趋势
    "bollinger_reversion",  # 6 布林带回归
    "rsi_reversion",    # 7 RSI均值回归
    "grid_dip",         # 8 网格抄底
    "dca",              # 9 定投建仓
    "fear_greed",       # 10 恐惧贪婪代理
]

# Market-cap top-10 tradable coins as of 2026-12-21 (CoinPaprika).
# Literal top 10 includes USDT (#3), USDC (#4) stablecoins and
# STETH (#10, staked ETH duplicate) — excluded for trading, next
# tradable coins fill in. 市值前10可交易版：剔除稳定币与质押重复。
TOP10_COINS = [
    # (symbol, name, market_cap_rank, yahoo_ticker or None)
    ("BTC", "Bitcoin", 1, "BTC-USD"),
    ("ETH", "Ethereum", 2, "ETH-USD"),
    ("BNB", "BNB", 5, "BNB-USD"),
    ("XRP", "XRP", 6, "XRP-USD"),
    ("SOL", "Solana", 7, "SOL-USD"),
    ("TRX", "TRON", 8, "TRX-USD"),
    ("HYPE", "Hyperliquid", 9, None),  # Coinbase HYPE-USD
    ("ZEC", "Zcash", 11, "ZEC-USD"),
    ("LEO", "LEO Token", 12, "LEO-USD"),
    ("DOGE", "Dogecoin", 14, "DOGE-USD"),
]

INITIAL_CASH_USD = 100.0  # 初始资金100美元，10币等分每币10美元


def strategy_weights(name: str, bars, params: Optional[dict] = None) -> list:
    """Validated target weights for a named strategy."""
    if name not in STRATEGIES:
        raise ValueError(
            f"unknown strategy {name!r}; choose from "
            f"{', '.join(sorted(STRATEGIES))}")
    info = STRATEGIES[name]
    merged = dict(info.defaults)
    if params:
        unknown = set(params) - set(info.defaults)
        if unknown:
            raise ValueError(
                f"{name}: unknown param(s) {sorted(unknown)}; "
                f"valid: {sorted(info.defaults) or 'none'}")
        merged.update(params)
    weights = info.fn(bars, merged)
    if len(weights) != len(bars):
        raise ValueError(f"{name}: weights length != bars length")
    return [_clamp01(float(w)) for w in weights], merged



# --------------------------------------------------------------------------
# 指标计算 Performance metrics
# --------------------------------------------------------------------------

def max_drawdown(equity: Sequence[float], dates: Sequence[str] = ()):
    """Largest peak-to-trough decline. Returns (dd, peak_idx, trough_idx).

    ``dd`` is negative or zero (e.g. -0.42 == -42%).
    """
    peak, peak_idx = -math.inf, 0
    worst, worst_peak, worst_trough = 0.0, 0, 0
    for i, v in enumerate(equity):
        if v > peak:
            peak, peak_idx = v, i
        if peak > EPS:
            dd = v / peak - 1.0
            if dd < worst:
                worst, worst_peak, worst_trough = dd, peak_idx, i
    return worst, worst_peak, worst_trough


def percentile(values: Sequence[float], pct: float) -> float:
    """Linear-interpolation percentile, pct in [0, 100]."""
    if not values:
        return 0.0
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    rank = (pct / 100.0) * (len(ordered) - 1)
    lo = int(math.floor(rank))
    hi = min(lo + 1, len(ordered) - 1)
    frac = rank - lo
    return ordered[lo] * (1.0 - frac) + ordered[hi] * frac


def value_at_risk(daily_rets: Sequence[float], confidence: float = 0.95):
    """Historical VaR as a positive loss fraction (0.05 == 5% daily VaR)."""
    if not daily_rets:
        return 0.0
    q = percentile(list(daily_rets), (1.0 - confidence) * 100.0)
    return max(0.0, -q)


def conditional_var(daily_rets: Sequence[float],
                    confidence: float = 0.95) -> float:
    """CVaR / expected shortfall: mean loss beyond the VaR threshold."""
    if not daily_rets:
        return 0.0
    threshold = percentile(list(daily_rets), (1.0 - confidence) * 100.0)
    tail = [r for r in daily_rets if r <= threshold]
    if not tail:
        return value_at_risk(daily_rets, confidence)
    return max(0.0, -sum(tail) / len(tail))


def sharpe_ratio(daily_rets: Sequence[float],
                 risk_free_annual: float = 0.0) -> float:
    if len(daily_rets) < 2:
        return 0.0
    rf_daily = risk_free_annual / TRADING_DAYS
    excess = [r - rf_daily for r in daily_rets]
    sd = statistics.pstdev(excess)
    if sd <= EPS:
        return 0.0
    return statistics.fmean(excess) / sd * math.sqrt(TRADING_DAYS)


def sortino_ratio(daily_rets: Sequence[float],
                  risk_free_annual: float = 0.0) -> float:
    """Sortino: like Sharpe but only downside deviation is penalised."""
    if len(daily_rets) < 2:
        return 0.0
    rf_daily = risk_free_annual / TRADING_DAYS
    excess = [r - rf_daily for r in daily_rets]
    downside = [min(0.0, r) for r in excess]
    dd = math.sqrt(sum(d * d for d in downside) / len(downside))
    if dd <= EPS:
        return 0.0
    return statistics.fmean(excess) / dd * math.sqrt(TRADING_DAYS)


def cagr_of(initial: float, final: float, n_bars: int) -> float:
    """Compound annual growth rate assuming daily bars (365/year)."""
    if initial <= EPS or final <= 0 or n_bars <= 1:
        return 0.0
    years = (n_bars - 1) / TRADING_DAYS
    if years <= EPS:
        return 0.0
    return (final / initial) ** (1.0 / years) - 1.0


# --------------------------------------------------------------------------
# 回测引擎 Backtest engine
# --------------------------------------------------------------------------

def run_backtest(bars: Sequence[Bar], weights: Sequence[float], *,
                 strategy: str = "custom", params: Optional[dict] = None,
                 initial_cash: float = 10_000.0, fee_bps: float = 10.0,
                 slippage_bps: float = 5.0, stop_loss: float = 0.0,
                 take_profit: float = 0.0, position_size: float = 1.0,
                 rebalance_band: float = 0.01,
                 risk_free_annual: float = 0.0) -> BacktestResult:
    """Run a long-only spot backtest with next-bar-open execution.

    Rules of the house (all deliberate, all documented):
    * Signal at close of bar i -> fill at open of bar i+1. No lookahead.
    * Buys pay ``open * (1 + slippage)``, sells receive
      ``open * (1 - slippage)``; fees are ``fee_bps`` of notional.
      (10 bps = 0.10%, a typical spot taker fee. 设置为 0 来看"无摩擦
      幻觉"有多大。)
    * ``position_size`` caps the invested fraction (0.5 = never more than
      half the account in the coin — Buffett-style cash buffer).
    * ``rebalance_band``: ignore target changes smaller than this
      fraction of equity, so scaled strategies do not churn fees daily.
    * ``stop_loss`` / ``take_profit`` are fractions from average entry
      cost (0.15 = exit if price falls 15% below cost). They are checked
      against each bar's low/high and filled conservatively: at the
      trigger price if the bar traded through it, at the open if the bar
      gapped beyond it. If both trigger in one bar, the stop wins —
      daily bars cannot tell you which came first, so assume the worse.
      After a stop/take-profit exit, re-entry is blocked until the
      strategy's target returns to 0 (no immediate revenge re-buy).
    * Fractional units are allowed (crypto spot reality); cash never
      goes negative and weight never exceeds ``position_size``.
    * A position still open at the end is marked to market, and also
      recorded as a closing trade at the final close for win-rate stats
      (exit_reason="end", no exit fee charged on that mark).
    """
    if len(bars) < 2:
        raise ValueError("need at least 2 bars")
    if len(weights) != len(bars):
        raise ValueError("weights length must equal bars length")
    if initial_cash <= 0:
        raise ValueError("initial_cash must be positive")
    if fee_bps < 0 or slippage_bps < 0:
        raise ValueError("fee_bps / slippage_bps cannot be negative")
    if not 0 < position_size <= 1.0:
        raise ValueError("position_size must be in (0, 1]")
    if not 0 <= stop_loss < 1 or take_profit < 0:
        raise ValueError("stop_loss must be in [0, 1), take_profit >= 0")

    fee_rate = fee_bps / 10_000.0
    slip = slippage_bps / 10_000.0
    cash = float(initial_cash)
    units = 0.0
    avg_cost = 0.0            # per-unit cost incl. entry slippage
    entry_date = ""
    entry_bar = -1
    entry_notional = 0.0      # cash spent building current position
    blocked = False           # stop/TP cooldown until target hits 0
    fills: list = []
    trades: list = []
    equity_curve: list = []
    total_fees = 0.0
    traded_notional = 0.0
    exposure_bars = 0

    def close_trade(exit_date, exit_price, exit_units, proceeds, reason,
                    bar_idx):
        pnl = proceeds - entry_notional * (exit_units / max(units_before, EPS)) \
            if units_before > EPS else proceeds
        cost_basis = avg_cost * exit_units
        ret = (exit_price / avg_cost - 1.0) if avg_cost > EPS else 0.0
        trades.append(Trade(
            entry_date=entry_date, entry_price=avg_cost,
            exit_date=exit_date, exit_price=exit_price,
            units=exit_units, pnl=pnl, return_pct=ret,
            holding_bars=max(0, bar_idx - entry_bar),
            exit_reason=reason))

    for i, bar in enumerate(bars):
        # --- 1) execute yesterday's signal at today's open -------------
        if i > 0:
            target_w = _clamp01(weights[i - 1]) * position_size
            if target_w <= EPS:
                blocked = False
            if blocked and target_w > EPS:
                target_w = 0.0
            equity_at_open = cash + units * bar.open
            current_w = (units * bar.open / equity_at_open
                         if equity_at_open > EPS else 0.0)
            if abs(target_w - current_w) > rebalance_band:
                desired_value = target_w * equity_at_open
                current_value = units * bar.open
                delta_value = desired_value - current_value
                if delta_value > EPS:
                    # Buy: slippage raises the price, fee on notional.
                    price = bar.open * (1.0 + slip)
                    spend = min(delta_value, cash)
                    # Solve units so units*price*(1+fee) <= spend.
                    buy_units = spend / (price * (1.0 + fee_rate))
                    notional = buy_units * price
                    fee = notional * fee_rate
                    if buy_units > EPS:
                        if units <= EPS:
                            entry_date, entry_bar = bar.date, i
                            entry_notional = 0.0
                            avg_cost = price
                        else:
                            avg_cost = ((avg_cost * units + price * buy_units)
                                        / (units + buy_units))
                        units += buy_units
                        entry_notional += notional + fee
                        cash -= notional + fee
                        total_fees += fee
                        traded_notional += notional
                        fills.append(Fill(bar.date, "buy", price, buy_units,
                                          notional, fee))
                elif delta_value < -EPS and units > EPS:
                    price = bar.open * (1.0 - slip)
                    sell_units = min(units, -delta_value / bar.open)
                    notional = sell_units * price
                    fee = notional * fee_rate
                    proceeds = notional - fee
                    units_before = units
                    cash += proceeds
                    units -= sell_units
                    total_fees += fee
                    traded_notional += notional
                    fills.append(Fill(bar.date, "sell", price, sell_units,
                                      notional, fee))
                    if units <= 1e-10:
                        close_trade(bar.date, price, sell_units, proceeds,
                                    "signal", i)
                        units, avg_cost, entry_notional = 0.0, 0.0, 0.0
                    else:
                        # Partial trim: shrink cost basis proportionally.
                        entry_notional *= units / units_before
        # --- 2) intraday stop-loss / take-profit -----------------------
        if units > EPS and avg_cost > EPS and (stop_loss > 0
                                               or take_profit > 0):
            stop_price = avg_cost * (1.0 - stop_loss) if stop_loss > 0 else None
            tp_price = avg_cost * (1.0 + take_profit) if take_profit > 0 else None
            exit_price, reason = None, ""
            if stop_price is not None and bar.low <= stop_price:
                # Gap through the stop? Fill at the (worse) open.
                exit_price = min(bar.open, stop_price) * (1.0 - slip)
                reason = "stop_loss"
            elif tp_price is not None and bar.high >= tp_price:
                exit_price = max(bar.open, tp_price) * (1.0 - slip)
                reason = "take_profit"
            if exit_price is not None:
                notional = units * exit_price
                fee = notional * fee_rate
                proceeds = notional - fee
                units_before = units
                fills.append(Fill(bar.date, "sell", exit_price, units,
                                  notional, fee, reason))
                close_trade(bar.date, exit_price, units, proceeds, reason, i)
                cash += proceeds
                total_fees += fee
                traded_notional += notional
                units, avg_cost, entry_notional = 0.0, 0.0, 0.0
                blocked = True
        # --- 3) mark to market at the close ----------------------------
        equity = cash + units * bar.close
        equity_curve.append((bar.date, equity))
        if units > EPS:
            exposure_bars += 1

    # Final open position: record a marked-to-market closing trade.
    final_equity = equity_curve[-1][1]
    if units > EPS:
        units_before = units
        proceeds = units * bars[-1].close
        close_trade(bars[-1].date, bars[-1].close, units, proceeds,
                    "end", len(bars) - 1)

    equities = [e for _, e in equity_curve]
    dates = [d for d, _ in equity_curve]
    rets = daily_returns_of(equities)
    dd, peak_idx, trough_idx = max_drawdown(equities, dates)
    cagr = cagr_of(initial_cash, final_equity, len(bars))
    wins = [t for t in trades if t.pnl > 0]
    losses = [t for t in trades if t.pnl <= 0]
    gross_win = sum(t.pnl for t in wins)
    gross_loss = -sum(t.pnl for t in losses)
    avg_equity = statistics.fmean(equities) if equities else initial_cash

    return BacktestResult(
        strategy=strategy,
        params=dict(params or {}),
        bars=len(bars),
        start_date=bars[0].date,
        end_date=bars[-1].date,
        initial_cash=float(initial_cash),
        final_equity=final_equity,
        total_return=final_equity / initial_cash - 1.0,
        cagr=cagr,
        annual_volatility=(statistics.pstdev(rets) * math.sqrt(TRADING_DAYS)
                           if len(rets) > 1 else 0.0),
        sharpe=sharpe_ratio(rets, risk_free_annual),
        sortino=sortino_ratio(rets, risk_free_annual),
        calmar=(cagr / abs(dd)) if dd < -EPS else 0.0,
        max_drawdown=dd,
        max_dd_peak_date=dates[peak_idx] if dates else "",
        max_dd_trough_date=dates[trough_idx] if dates else "",
        win_rate=(len(wins) / len(trades)) if trades else 0.0,
        profit_factor=(gross_win / gross_loss) if gross_loss > EPS
        else (math.inf if gross_win > EPS else 0.0),
        avg_win_pct=(statistics.fmean([t.return_pct for t in wins])
                     if wins else 0.0),
        avg_loss_pct=(statistics.fmean([t.return_pct for t in losses])
                      if losses else 0.0),
        expectancy_pct=(statistics.fmean([t.return_pct for t in trades])
                        if trades else 0.0),
        var_95=value_at_risk(rets, 0.95),
        var_99=value_at_risk(rets, 0.99),
        cvar_95=conditional_var(rets, 0.95),
        turnover=(traded_notional / avg_equity) if avg_equity > EPS else 0.0,
        total_fees=total_fees,
        exposure_pct=exposure_bars / len(bars) if bars else 0.0,
        trades=trades,
        fills=fills,
        equity_curve=equity_curve,
        daily_returns=rets,
    )


def backtest_strategy(name: str, bars, params: Optional[dict] = None,
                      **engine_kwargs) -> BacktestResult:
    """Convenience: named strategy -> weights -> engine."""
    weights, merged = strategy_weights(name, bars, params)
    return run_backtest(bars, weights, strategy=name, params=merged,
                        **engine_kwargs)


def compare_strategies(bars, names: Optional[Iterable[str]] = None,
                       **engine_kwargs) -> list:
    """Run several strategies on identical data/costs, best Sharpe first."""
    names = list(names) if names else list(STRATEGIES)
    results = [backtest_strategy(n, bars, **engine_kwargs) for n in names]
    results.sort(key=lambda r: r.sharpe, reverse=True)
    return results



# --------------------------------------------------------------------------
# 定投现金流版 Cash-flow DCA
# --------------------------------------------------------------------------

@dataclass
class DcaResult:
    amount: float
    interval: int
    contributions: int
    total_contributed: float
    total_fees: float
    units: float
    avg_cost: float
    final_price: float
    final_value: float
    profit: float
    return_on_contributed: float
    lump_sum_value: float       # same total cash invested on day one
    equity_curve: list = field(default_factory=list)  # (date, value, paid)
    buys: list = field(default_factory=list)          # list[Fill]

    def summary_dict(self) -> dict:
        d = asdict(self)
        d.pop("equity_curve", None)
        return d


def run_dca(bars: Sequence[Bar], amount: float = 100.0, interval: int = 30,
            fee_bps: float = 10.0, slippage_bps: float = 5.0,
            start_offset: int = 0) -> DcaResult:
    """True cash-flow DCA: invest ``amount`` of NEW money every
    ``interval`` bars at that bar's open (定投：固定金额、固定节奏、
    不看价格). Tracks total contributed vs final value, average cost,
    and the lump-sum counterfactual (all the cash on day one) so you can
    see exactly what the smoothing cost or saved you.

    DCA does not make a bad asset good; it makes your entry price average
    and your behaviour automatic. Both matter, neither is magic.
    """
    if amount <= 0 or interval <= 0:
        raise ValueError("amount and interval must be positive")
    if len(bars) < 2:
        raise ValueError("need at least 2 bars")
    fee_rate = fee_bps / 10_000.0
    slip = slippage_bps / 10_000.0
    units = 0.0
    contributed = 0.0
    total_fees = 0.0
    buys: list = []
    curve: list = []
    for i, bar in enumerate(bars):
        if i >= start_offset and (i - start_offset) % interval == 0:
            price = bar.open * (1.0 + slip)
            bought = amount / (price * (1.0 + fee_rate))
            notional = bought * price
            fee = notional * fee_rate
            units += bought
            contributed += amount
            total_fees += fee
            buys.append(Fill(bar.date, "buy", price, bought, notional, fee,
                             "dca"))
        curve.append((bar.date, units * bar.close, contributed))
    final_price = bars[-1].close
    final_value = units * final_price
    # Lump-sum counterfactual: entire contributed sum at the first open.
    first_price = bars[start_offset].open * (1.0 + slip) \
        if start_offset < len(bars) else bars[0].open
    lump_units = contributed / (first_price * (1.0 + fee_rate)) \
        if first_price > EPS else 0.0
    return DcaResult(
        amount=amount, interval=interval, contributions=len(buys),
        total_contributed=contributed, total_fees=total_fees,
        units=units,
        avg_cost=(contributed / units) if units > EPS else 0.0,
        final_price=final_price, final_value=final_value,
        profit=final_value - contributed,
        return_on_contributed=(final_value / contributed - 1.0)
        if contributed > EPS else 0.0,
        lump_sum_value=lump_units * final_price,
        equity_curve=curve, buys=buys)


# --------------------------------------------------------------------------
# 参数扫描 / 走步验证 / 蒙特卡洛 Sweep, walk-forward, Monte Carlo
# --------------------------------------------------------------------------

def parse_param_value(raw: str):
    """Parse a CLI param value as int, then float, else keep the string."""
    raw = raw.strip()
    try:
        return int(raw)
    except ValueError:
        pass
    try:
        return float(raw)
    except ValueError:
        return raw


def parse_params(pairs: Optional[Iterable[str]]) -> dict:
    """['fast=10', 'buffer=0.02'] -> {'fast': 10, 'buffer': 0.02}."""
    out = {}
    for pair in pairs or []:
        if "=" not in pair:
            raise ValueError(f"param must be key=value, got {pair!r}")
        key, raw = pair.split("=", 1)
        out[key.strip()] = parse_param_value(raw)
    return out


def parse_grid(pairs: Optional[Iterable[str]]) -> dict:
    """['fast=5,10,20', 'slow=50,100'] -> {'fast': [5,10,20], ...}."""
    grid = {}
    for pair in pairs or []:
        if "=" not in pair:
            raise ValueError(f"grid entry must be key=v1,v2,..., got {pair!r}")
        key, raw = pair.split("=", 1)
        grid[key.strip()] = [parse_param_value(v) for v in raw.split(",")
                             if v.strip() != ""]
    return grid


def parameter_sweep(bars, strategy: str, grid: dict,
                    sort_by: str = "sharpe", **engine_kwargs) -> list:
    """Cartesian-product parameter sweep.

    WARNING 过拟合警告: the best cell of a sweep is the luckiest cell,
    not necessarily the best strategy. If neighbours of the winner are
    terrible, the winner is noise. Validate with walk-forward before
    believing any of it.
    """
    if not grid:
        raise ValueError("empty parameter grid")
    keys = sorted(grid)
    results = []
    for combo in itertools.product(*(grid[k] for k in keys)):
        params = dict(zip(keys, combo))
        try:
            results.append(backtest_strategy(strategy, bars, params,
                                             **engine_kwargs))
        except ValueError:
            continue  # e.g. fast >= slow combinations
    if not results:
        raise ValueError("no valid parameter combinations")
    results.sort(key=lambda r: getattr(r, sort_by), reverse=True)
    return results


@dataclass
class WalkForwardFold:
    fold: int
    train_start: str
    train_end: str
    test_start: str
    test_end: str
    best_params: dict
    train_sharpe: float
    test_return: float
    test_sharpe: float
    test_max_drawdown: float


def walk_forward(bars, strategy: str, grid: dict, folds: int = 4,
                 train_ratio: float = 0.6, **engine_kwargs) -> list:
    """Walk-forward validation 走步验证.

    Split history into ``folds`` sequential test windows. For each, pick
    the best parameters on the preceding training window ONLY, then run
    them untouched on the test window. If in-sample brilliance survives
    out of sample, you may have something. Usually it does not — that is
    the point of the exercise.
    """
    if folds < 1:
        raise ValueError("folds must be >= 1")
    n = len(bars)
    test_size = n // (folds + 1)
    if test_size < 10:
        raise ValueError("not enough bars for that many folds")
    out = []
    for f in range(folds):
        test_start = n - test_size * (folds - f)
        test_end = test_start + test_size if f < folds - 1 else n
        train_bars = bars[:test_start]
        test_bars = bars[test_start:test_end]
        # Warm-up: prepend training tail so indicators are defined, but
        # only score the test slice by running the full stitched series
        # and slicing the equity curve.
        swept = parameter_sweep(train_bars, strategy, grid, **engine_kwargs)
        best = swept[0]
        stitched = train_bars[-min(len(train_bars), 250):] + list(test_bars)
        full = backtest_strategy(strategy, stitched, best.params,
                                 **engine_kwargs)
        offset = len(stitched) - len(test_bars)
        test_equity = [e for _, e in full.equity_curve[offset:]]
        test_rets = daily_returns_of(
            [full.equity_curve[offset - 1][1]] + test_equity) \
            if offset > 0 else daily_returns_of(test_equity)
        dd, _, _ = max_drawdown(test_equity)
        out.append(WalkForwardFold(
            fold=f + 1,
            train_start=train_bars[0].date, train_end=train_bars[-1].date,
            test_start=test_bars[0].date, test_end=test_bars[-1].date,
            best_params={k: best.params[k] for k in grid},
            train_sharpe=best.sharpe,
            test_return=(test_equity[-1] / test_equity[0] - 1.0)
            if test_equity and test_equity[0] > EPS else 0.0,
            test_sharpe=sharpe_ratio(test_rets),
            test_max_drawdown=dd))
    return out


@dataclass
class MonteCarloResult:
    runs: int
    horizon_bars: int
    initial_cash: float
    median_final: float
    p5_final: float
    p25_final: float
    p75_final: float
    p95_final: float
    prob_loss: float
    median_max_drawdown: float
    worst_max_drawdown: float


def monte_carlo(daily_rets: Sequence[float], initial_cash: float = 10_000.0,
                runs: int = 500, seed: int = 42,
                horizon: Optional[int] = None) -> MonteCarloResult:
    """Bootstrap Monte Carlo: resample daily returns with replacement.

    Answers "given returns LIKE these, how wide is the distribution of
    outcomes?" — including the ugly left tail your single historical
    path may have luckily avoided. Seeded, so results are reproducible.
    It cannot invent crashes worse than your sample contains; crypto
    history suggests reality can.
    """
    if len(daily_rets) < 10:
        raise ValueError("need at least 10 daily returns")
    if runs < 1:
        raise ValueError("runs must be >= 1")
    horizon = horizon or len(daily_rets)
    rng = random.Random(seed)
    finals, drawdowns = [], []
    for _ in range(runs):
        equity = initial_cash
        peak = equity
        worst_dd = 0.0
        for _step in range(horizon):
            equity *= 1.0 + rng.choice(daily_rets)
            if equity > peak:
                peak = equity
            if peak > EPS:
                worst_dd = min(worst_dd, equity / peak - 1.0)
        finals.append(equity)
        drawdowns.append(worst_dd)
    return MonteCarloResult(
        runs=runs, horizon_bars=horizon, initial_cash=initial_cash,
        median_final=percentile(finals, 50),
        p5_final=percentile(finals, 5),
        p25_final=percentile(finals, 25),
        p75_final=percentile(finals, 75),
        p95_final=percentile(finals, 95),
        prob_loss=sum(1 for f in finals if f < initial_cash) / runs,
        median_max_drawdown=percentile(drawdowns, 50),
        worst_max_drawdown=min(drawdowns) if drawdowns else 0.0)


# --------------------------------------------------------------------------
# 合成演示数据 Synthetic demo data (FICTIONAL — not real market history)
# --------------------------------------------------------------------------

def generate_synthetic_bars(n: int = 750, seed: int = 42,
                            start_price: float = 20_000.0,
                            start: date = date(2023, 1, 1)) -> list:
    """Deterministic fictional BTC-like daily bars for demos/tests.

    Regime-switching geometric Brownian motion: bull, bear and chop
    regimes with crypto-scale volatility (~3%/day) and occasional jumps,
    so trend, reversion and dip-buying strategies each get moments where
    they shine and moments where they bleed. Seeded => identical output
    on every machine. This is NOT real BTC data and must never be quoted
    as market history. 合成虚构行情，只演示流程。
    """
    rng = random.Random(seed)
    regimes = [  # (daily drift, daily vol, mean length in bars)
        (0.0035, 0.028, 140),   # bull 牛市
        (-0.0040, 0.038, 90),   # bear 熊市
        (0.0004, 0.020, 110),   # chop 横盘
        (0.0025, 0.032, 120),   # recovery 复苏
        (-0.0025, 0.045, 60),   # crash leg 暴跌段
        (0.0030, 0.026, 160),   # bull again
    ]
    bars: list = []
    price = start_price
    day = start
    regime_idx = 0
    regime_left = regimes[0][2]
    for _ in range(n):
        drift, vol, _length = regimes[regime_idx % len(regimes)]
        shock = rng.gauss(0.0, 1.0)
        jump = 0.0
        if rng.random() < 0.012:  # occasional liquidation-cascade jump
            jump = rng.choice([-1, 1]) * rng.uniform(0.06, 0.14)
        open_price = price
        close_price = max(100.0, open_price *
                          math.exp(drift - 0.5 * vol * vol
                                   + vol * shock + jump))
        high = max(open_price, close_price) * (1.0 + abs(rng.gauss(0, vol / 2)))
        low = min(open_price, close_price) * (1.0 - abs(rng.gauss(0, vol / 2)))
        volume = 10_000.0 * (0.6 + abs(shock)) * rng.uniform(0.7, 1.4)
        bars.append(Bar(day.isoformat(), round(open_price, 2),
                        round(high, 2), round(low, 2),
                        round(close_price, 2), round(volume, 2)))
        price = close_price
        day += timedelta(days=1)
        regime_left -= 1
        if regime_left <= 0:
            regime_idx += 1
            regime_left = regimes[regime_idx % len(regimes)][2]
    return bars


def write_bars_csv(bars: Sequence[Bar], path) -> None:
    with Path(path).open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["date", "open", "high", "low", "close", "volume"])
        for b in bars:
            writer.writerow([b.date, f"{b.open:.2f}", f"{b.high:.2f}",
                             f"{b.low:.2f}", f"{b.close:.2f}",
                             f"{b.volume:.2f}"])



# --------------------------------------------------------------------------
# 输出层 Formatting / reports
# --------------------------------------------------------------------------

def fmt_pct(x: float, digits: int = 2) -> str:
    if math.isinf(x):
        return "inf"
    return f"{x * 100:.{digits}f}%"


def fmt_money(x: float) -> str:
    return f"{x:,.2f}"


def ascii_equity_chart(equity_curve: Sequence, width: int = 72,
                       height: int = 16) -> str:
    """Dependency-free ASCII equity curve. Ugly, honest, works everywhere."""
    if not equity_curve:
        return "(no equity curve)"
    values = [e for _, e in equity_curve]
    # Downsample to width buckets, keeping each bucket's last value.
    if len(values) > width:
        step = len(values) / width
        sampled = [values[min(len(values) - 1, int(i * step))]
                   for i in range(width)]
    else:
        sampled = list(values)
    lo, hi = min(sampled), max(sampled)
    span = hi - lo if hi > lo else 1.0
    rows = []
    for level in range(height - 1, -1, -1):
        threshold = lo + span * level / max(1, height - 1)
        line = "".join("*" if v >= threshold else " " for v in sampled)
        label = f"{threshold:>12,.0f} |" if level in (height - 1, 0) \
            else " " * 12 + " |"
        rows.append(label + line)
    rows.append(" " * 12 + " +" + "-" * len(sampled))
    rows.append(f"{equity_curve[0][0]} -> {equity_curve[-1][0]}   "
                f"start {values[0]:,.2f}  end {values[-1]:,.2f}  "
                f"peak {hi:,.2f}  trough {lo:,.2f}")
    return "\n".join(rows)


def format_result_text(r: BacktestResult, chart: bool = False) -> str:
    info = STRATEGIES.get(r.strategy)
    title = f"{r.strategy}" + (f" — {info.title_en} {info.title_zh}"
                                if info else "")
    pf = "inf" if math.isinf(r.profit_factor) else f"{r.profit_factor:.2f}"
    lines = [
        f"=== {title} ===",
        f"Period        : {r.start_date} -> {r.end_date}  ({r.bars} bars)",
        f"Params        : {r.params or 'default'}",
        f"Initial cash  : {fmt_money(r.initial_cash)}",
        f"Final equity  : {fmt_money(r.final_equity)}",
        f"Total return  : {fmt_pct(r.total_return)}",
        f"CAGR          : {fmt_pct(r.cagr)}",
        f"Annual vol    : {fmt_pct(r.annual_volatility)}",
        f"Sharpe        : {r.sharpe:.2f}",
        f"Sortino       : {r.sortino:.2f}",
        f"Calmar        : {r.calmar:.2f}",
        f"Max drawdown  : {fmt_pct(r.max_drawdown)}  "
        f"({r.max_dd_peak_date} -> {r.max_dd_trough_date})",
        f"Trades        : {r.trade_count}  win rate {fmt_pct(r.win_rate, 1)}"
        f"  profit factor {pf}",
        f"Avg win/loss  : {fmt_pct(r.avg_win_pct)} / {fmt_pct(r.avg_loss_pct)}"
        f"  expectancy {fmt_pct(r.expectancy_pct)} per trade",
        f"Daily VaR95/99: {fmt_pct(r.var_95)} / {fmt_pct(r.var_99)}"
        f"   CVaR95 {fmt_pct(r.cvar_95)}",
        f"Exposure      : {fmt_pct(r.exposure_pct, 1)} of bars invested",
        f"Turnover      : {r.turnover:.2f}x avg equity",
        f"Total fees    : {fmt_money(r.total_fees)}",
    ]
    if chart:
        lines += ["", ascii_equity_chart(r.equity_curve)]
    return "\n".join(lines)


def format_compare_table(results: Sequence[BacktestResult]) -> str:
    header = (f"{'strategy':<22}{'return':>10}{'CAGR':>9}{'Sharpe':>8}"
              f"{'Sortino':>9}{'maxDD':>9}{'win%':>7}{'trades':>8}"
              f"{'fees':>10}  title")
    lines = [header, "-" * len(header)]
    for r in results:
        info = STRATEGIES.get(r.strategy)
        title = f"{info.title_en} {info.title_zh}" if info else ""
        lines.append(
            f"{r.strategy:<22}{fmt_pct(r.total_return):>10}"
            f"{fmt_pct(r.cagr):>9}{r.sharpe:>8.2f}{r.sortino:>9.2f}"
            f"{fmt_pct(r.max_drawdown):>9}{r.win_rate * 100:>6.0f}%"
            f"{r.trade_count:>8}{r.total_fees:>10,.0f}  {title}")
    return "\n".join(lines)


def format_compare_markdown(results: Sequence[BacktestResult],
                            note: str = "") -> str:
    lines = []
    if note:
        lines += [note, ""]
    lines += [
        "| Strategy | Return | CAGR | Sharpe | Sortino | Max DD | "
        "Win rate | Trades | Fees |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in results:
        lines.append(
            f"| `{r.strategy}` | {fmt_pct(r.total_return)} | "
            f"{fmt_pct(r.cagr)} | {r.sharpe:.2f} | {r.sortino:.2f} | "
            f"{fmt_pct(r.max_drawdown)} | {fmt_pct(r.win_rate, 0)} | "
            f"{r.trade_count} | {r.total_fees:,.2f} |")
    return "\n".join(lines)


def format_result_markdown(r: BacktestResult) -> str:
    pf = "inf" if math.isinf(r.profit_factor) else f"{r.profit_factor:.2f}"
    rows = [
        ("Strategy", f"`{r.strategy}`"),
        ("Period", f"{r.start_date} -> {r.end_date} ({r.bars} bars)"),
        ("Params", f"`{r.params}`"),
        ("Initial cash", fmt_money(r.initial_cash)),
        ("Final equity", fmt_money(r.final_equity)),
        ("Total return", fmt_pct(r.total_return)),
        ("CAGR", fmt_pct(r.cagr)),
        ("Annual volatility", fmt_pct(r.annual_volatility)),
        ("Sharpe", f"{r.sharpe:.2f}"),
        ("Sortino", f"{r.sortino:.2f}"),
        ("Calmar", f"{r.calmar:.2f}"),
        ("Max drawdown",
         f"{fmt_pct(r.max_drawdown)} ({r.max_dd_peak_date} -> "
         f"{r.max_dd_trough_date})"),
        ("Trades / win rate",
         f"{r.trade_count} / {fmt_pct(r.win_rate, 1)}"),
        ("Profit factor", pf),
        ("Daily VaR 95 / 99", f"{fmt_pct(r.var_95)} / {fmt_pct(r.var_99)}"),
        ("CVaR 95", fmt_pct(r.cvar_95)),
        ("Exposure", fmt_pct(r.exposure_pct, 1)),
        ("Turnover", f"{r.turnover:.2f}x"),
        ("Total fees", fmt_money(r.total_fees)),
    ]
    lines = [f"## Backtest: {r.strategy}", "", "| Metric | Value |",
             "|---|---|"]
    lines += [f"| {k} | {v} |" for k, v in rows]
    lines += ["", "> Spot long-only simulation. Past performance does not "
              "predict future results. Not financial advice."]
    return "\n".join(lines)


def format_dca_text(d: DcaResult) -> str:
    return "\n".join([
        "=== DCA 定投 (cash-flow) ===",
        f"Amount / interval : {fmt_money(d.amount)} every {d.interval} bars",
        f"Contributions     : {d.contributions} x = "
        f"{fmt_money(d.total_contributed)} total paid in",
        f"Units accumulated : {d.units:.8f}",
        f"Average cost      : {fmt_money(d.avg_cost)} per unit "
        f"(fees included)",
        f"Final price       : {fmt_money(d.final_price)}",
        f"Final value       : {fmt_money(d.final_value)}",
        f"Profit            : {fmt_money(d.profit)} "
        f"({fmt_pct(d.return_on_contributed)} on contributed cash)",
        f"Total fees        : {fmt_money(d.total_fees)}",
        f"Lump-sum twin     : {fmt_money(d.lump_sum_value)} "
        f"(same cash, all in on day one)",
    ])


def format_monte_carlo_text(mc: MonteCarloResult) -> str:
    return "\n".join([
        f"=== Monte Carlo ({mc.runs} bootstrap runs, "
        f"{mc.horizon_bars} bars each) ===",
        f"Start            : {fmt_money(mc.initial_cash)}",
        f"Median final     : {fmt_money(mc.median_final)}",
        f"5th / 25th pct   : {fmt_money(mc.p5_final)} / "
        f"{fmt_money(mc.p25_final)}",
        f"75th / 95th pct  : {fmt_money(mc.p75_final)} / "
        f"{fmt_money(mc.p95_final)}",
        f"P(loss)          : {fmt_pct(mc.prob_loss, 1)}",
        f"Median max DD    : {fmt_pct(mc.median_max_drawdown)}",
        f"Worst max DD     : {fmt_pct(mc.worst_max_drawdown)}",
    ])


def write_trades_csv(result: BacktestResult, path) -> None:
    with Path(path).open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["entry_date", "entry_price", "exit_date",
                         "exit_price", "units", "pnl", "return_pct",
                         "holding_bars", "exit_reason"])
        for t in result.trades:
            writer.writerow([t.entry_date, f"{t.entry_price:.6f}",
                             t.exit_date, f"{t.exit_price:.6f}",
                             f"{t.units:.8f}", f"{t.pnl:.2f}",
                             f"{t.return_pct:.6f}", t.holding_bars,
                             t.exit_reason])


def write_equity_csv(result: BacktestResult, path) -> None:
    with Path(path).open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["date", "equity"])
        for d, e in result.equity_curve:
            writer.writerow([d, f"{e:.2f}"])


def _jsonable(obj):
    if isinstance(obj, float) and (math.isinf(obj) or math.isnan(obj)):
        return str(obj)
    if isinstance(obj, dict):
        return {k: _jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_jsonable(v) for v in obj]
    return obj


def dump_json(payload, path: Optional[str] = None) -> str:
    text = json.dumps(_jsonable(payload), indent=2, ensure_ascii=False)
    if path:
        Path(path).write_text(text + "\n", encoding="utf-8")
    return text



# --------------------------------------------------------------------------
# 命令行 CLI
# --------------------------------------------------------------------------

def _add_common(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--csv", help="OHLCV CSV path (Binance/Kraken/"
                        "Coinbase/plain headers). Omit = synthetic demo.")
    parser.add_argument("--cash", type=float, default=10_000.0,
                        help="initial cash (default 10000)")
    parser.add_argument("--fee-bps", type=float, default=10.0,
                        help="fee per fill in bps, 10 = 0.10%% (default 10)")
    parser.add_argument("--slippage-bps", type=float, default=5.0,
                        help="slippage per fill in bps (default 5)")
    parser.add_argument("--stop-loss", type=float, default=0.0,
                        help="stop-loss fraction from avg cost, e.g. 0.15")
    parser.add_argument("--take-profit", type=float, default=0.0,
                        help="take-profit fraction from avg cost, e.g. 0.5")
    parser.add_argument("--position-size", type=float, default=1.0,
                        help="max invested fraction 0..1 (default 1.0)")
    parser.add_argument("--format", choices=["text", "json", "markdown"],
                        default="text", help="output format")
    parser.add_argument("--output", help="also write output to this file")


def _engine_kwargs(args) -> dict:
    return {
        "initial_cash": args.cash,
        "fee_bps": args.fee_bps,
        "slippage_bps": args.slippage_bps,
        "stop_loss": args.stop_loss,
        "take_profit": args.take_profit,
        "position_size": args.position_size,
    }


def _load_bars_or_demo(args):
    """Return (bars, source_note). Demo data is loudly labelled."""
    if getattr(args, "csv", None):
        return load_csv(args.csv), f"CSV: {args.csv}"
    return (generate_synthetic_bars(),
            "SYNTHETIC demo data (fictional, seeded) — not real market "
            "history 合成演示数据")


def _emit(text: str, output: Optional[str]) -> None:
    print(text)
    if output:
        Path(output).write_text(text + "\n", encoding="utf-8")
        print(f"\n[written to {output}]", file=sys.stderr)


def cmd_demo(args) -> int:
    bars, note = _load_bars_or_demo(args)
    results = compare_strategies(bars, **_engine_kwargs(args))
    if args.format == "json":
        _emit(dump_json({"source": note,
                         "results": [r.summary_dict() for r in results]}),
              args.output)
    elif args.format == "markdown":
        _emit(format_compare_markdown(
            results, note=f"Demo leaderboard — {note}"), args.output)
    else:
        lines = [
            "crypto-quant-backtest demo — spot, long-only, no leverage, "
            "no shorting",
            f"Source: {note}",
            f"Bars: {len(bars)}  {bars[0].date} -> {bars[-1].date}  "
            f"cash {fmt_money(args.cash)}  fee {args.fee_bps}bps  "
            f"slippage {args.slippage_bps}bps",
            "",
            format_compare_table(results),
            "",
            "Sorted by Sharpe. Synthetic data proves the workflow works, "
            "not that any strategy makes money.",
            "Try: python3 main.py backtest --strategy trend_200 --chart",
            "     python3 main.py compare --csv your_btc.csv",
            "     python3 main.py dca --amount 100 --interval 30",
        ]
        _emit("\n".join(lines), args.output)
    return 0


def cmd_strategies(args) -> int:
    if args.format == "json":
        payload = [{"name": s.name, "title_en": s.title_en,
                    "title_zh": s.title_zh, "family": s.family,
                    "description": s.description, "defaults": s.defaults}
                   for s in STRATEGIES.values()]
        _emit(dump_json(payload), args.output)
        return 0
    lines = [f"{len(STRATEGIES)} long-only spot strategies "
             f"(all weights in [0, 1], no leverage/shorting):", ""]
    for s in STRATEGIES.values():
        lines.append(f"{s.name:<22} [{s.family}] {s.title_en} {s.title_zh}")
        lines.append(f"{'':<22} {s.description}")
        lines.append(f"{'':<22} defaults: {s.defaults or 'none'}")
        lines.append("")
    _emit("\n".join(lines).rstrip(), args.output)
    return 0


def cmd_backtest(args) -> int:
    bars, note = _load_bars_or_demo(args)
    params = parse_params(args.param)
    result = backtest_strategy(args.strategy, bars, params,
                               **_engine_kwargs(args))
    if args.trades_csv:
        write_trades_csv(result, args.trades_csv)
    if args.equity_csv:
        write_equity_csv(result, args.equity_csv)
    if args.format == "json":
        payload = result.summary_dict()
        payload["source"] = note
        if args.monte_carlo:
            mc = monte_carlo(result.daily_returns, args.cash,
                             runs=args.monte_carlo, seed=args.seed)
            payload["monte_carlo"] = asdict(mc)
        _emit(dump_json(payload), args.output)
    elif args.format == "markdown":
        _emit(f"Source: {note}\n\n" + format_result_markdown(result),
              args.output)
    else:
        text = f"Source: {note}\n" + format_result_text(result,
                                                        chart=args.chart)
        if args.monte_carlo:
            mc = monte_carlo(result.daily_returns, args.cash,
                             runs=args.monte_carlo, seed=args.seed)
            text += "\n\n" + format_monte_carlo_text(mc)
        _emit(text, args.output)
    return 0


def cmd_compare(args) -> int:
    bars, note = _load_bars_or_demo(args)
    names = ([n.strip() for n in args.strategies.split(",") if n.strip()]
             if args.strategies else None)
    results = compare_strategies(bars, names, **_engine_kwargs(args))
    if args.format == "json":
        _emit(dump_json({"source": note,
                         "results": [r.summary_dict() for r in results]}),
              args.output)
    elif args.format == "markdown":
        _emit(format_compare_markdown(results, note=f"Source: {note}"),
              args.output)
    else:
        _emit(f"Source: {note}\n\n" + format_compare_table(results),
              args.output)
    return 0


def cmd_sweep(args) -> int:
    bars, note = _load_bars_or_demo(args)
    grid = parse_grid(args.grid)
    results = parameter_sweep(bars, args.strategy, grid,
                              sort_by=args.sort_by, **_engine_kwargs(args))
    shown = results[:args.top]
    if args.format == "json":
        _emit(dump_json({"source": note, "strategy": args.strategy,
                         "grid": grid,
                         "results": [r.summary_dict() for r in shown]}),
              args.output)
    else:
        lines = [f"Source: {note}",
                 f"Sweep {args.strategy} over {grid} "
                 f"({len(results)} combos, sorted by {args.sort_by})",
                 "WARNING: best cell = luckiest cell. Check neighbours "
                 "and walk-forward before believing it.", ""]
        for r in shown:
            swept = {k: r.params[k] for k in grid}
            lines.append(
                f"{str(swept):<44} return {fmt_pct(r.total_return):>9}  "
                f"Sharpe {r.sharpe:>6.2f}  maxDD {fmt_pct(r.max_drawdown):>9}"
                f"  trades {r.trade_count}")
        _emit("\n".join(lines), args.output)
    return 0


def cmd_walkforward(args) -> int:
    bars, note = _load_bars_or_demo(args)
    grid = parse_grid(args.grid)
    folds = walk_forward(bars, args.strategy, grid, folds=args.folds,
                         **_engine_kwargs(args))
    if args.format == "json":
        _emit(dump_json({"source": note, "strategy": args.strategy,
                         "folds": [asdict(f) for f in folds]}), args.output)
    else:
        lines = [f"Source: {note}",
                 f"Walk-forward {args.strategy} grid={grid}", ""]
        for f in folds:
            lines.append(
                f"fold {f.fold}: train {f.train_start}->{f.train_end} "
                f"best={f.best_params} trainSharpe={f.train_sharpe:.2f} | "
                f"test {f.test_start}->{f.test_end} "
                f"return={fmt_pct(f.test_return)} "
                f"Sharpe={f.test_sharpe:.2f} "
                f"maxDD={fmt_pct(f.test_max_drawdown)}")
        avg_test = (statistics.fmean([f.test_sharpe for f in folds])
                    if folds else 0.0)
        lines += ["", f"Mean out-of-sample Sharpe: {avg_test:.2f}. "
                  "Compare with in-sample Sharpes above — the gap is "
                  "the overfitting tax."]
        _emit("\n".join(lines), args.output)
    return 0


def cmd_dca(args) -> int:
    bars, note = _load_bars_or_demo(args)
    result = run_dca(bars, amount=args.amount, interval=args.interval,
                     fee_bps=args.fee_bps, slippage_bps=args.slippage_bps)
    if args.format == "json":
        payload = result.summary_dict()
        payload["source"] = note
        _emit(dump_json(payload), args.output)
    elif args.format == "markdown":
        d = result
        _emit("\n".join([
            f"Source: {note}", "", "## DCA 定投", "",
            "| Metric | Value |", "|---|---|",
            f"| Amount / interval | {fmt_money(d.amount)} every "
            f"{d.interval} bars |",
            f"| Total contributed | {fmt_money(d.total_contributed)} |",
            f"| Final value | {fmt_money(d.final_value)} |",
            f"| Profit | {fmt_money(d.profit)} "
            f"({fmt_pct(d.return_on_contributed)}) |",
            f"| Average cost | {fmt_money(d.avg_cost)} |",
            f"| Lump-sum twin | {fmt_money(d.lump_sum_value)} |",
        ]), args.output)
    else:
        text = f"Source: {note}\n" + format_dca_text(result)
        if args.chart:
            curve = [(d, v) for d, v, _paid in result.equity_curve]
            text += "\n\n" + ascii_equity_chart(curve)
        _emit(text, args.output)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="crypto-quant-backtest",
        description="Spot, long-only crypto backtesting. No leverage, no "
                    "shorting, no lookahead, zero dependencies. "
                    "Simulation only — not financial advice.")
    sub = parser.add_subparsers(dest="command")

    p = sub.add_parser("demo", help="leaderboard on synthetic demo data")
    _add_common(p)
    p.set_defaults(func=cmd_demo)

    p = sub.add_parser("strategies", help="list all strategies + params")
    p.add_argument("--format", choices=["text", "json"], default="text")
    p.add_argument("--output")
    p.set_defaults(func=cmd_strategies)

    p = sub.add_parser("backtest", help="backtest one strategy")
    _add_common(p)
    p.add_argument("--strategy", default="trend_200",
                   choices=sorted(STRATEGIES))
    p.add_argument("--param", action="append", default=[],
                   help="strategy param key=value (repeatable)")
    p.add_argument("--chart", action="store_true",
                   help="print ASCII equity curve")
    p.add_argument("--trades-csv", help="write trades to this CSV")
    p.add_argument("--equity-csv", help="write equity curve to this CSV")
    p.add_argument("--monte-carlo", type=int, default=0, metavar="N",
                   help="also run N bootstrap Monte Carlo paths")
    p.add_argument("--seed", type=int, default=42)
    p.set_defaults(func=cmd_backtest)

    p = sub.add_parser("compare", help="compare strategies, same costs")
    _add_common(p)
    p.add_argument("--strategies",
                   help="comma-separated names (default: all)")
    p.set_defaults(func=cmd_compare)

    p = sub.add_parser("sweep", help="parameter sweep (overfitting trap!)")
    _add_common(p)
    p.add_argument("--strategy", default="sma_cross",
                   choices=sorted(STRATEGIES))
    p.add_argument("--grid", action="append", required=True,
                   help="key=v1,v2,v3 (repeatable)")
    p.add_argument("--sort-by", default="sharpe",
                   choices=["sharpe", "sortino", "cagr", "total_return",
                            "calmar"])
    p.add_argument("--top", type=int, default=15)
    p.set_defaults(func=cmd_sweep)

    p = sub.add_parser("walkforward", help="out-of-sample validation")
    _add_common(p)
    p.add_argument("--strategy", default="sma_cross",
                   choices=sorted(STRATEGIES))
    p.add_argument("--grid", action="append", required=True,
                   help="key=v1,v2,v3 (repeatable)")
    p.add_argument("--folds", type=int, default=4)
    p.set_defaults(func=cmd_walkforward)

    p = sub.add_parser("dca", help="cash-flow DCA 定投 simulation")
    _add_common(p)
    p.add_argument("--amount", type=float, default=100.0,
                   help="new money per contribution (default 100)")
    p.add_argument("--interval", type=int, default=30,
                   help="bars between contributions (default 30)")
    p.add_argument("--chart", action="store_true")
    p.set_defaults(func=cmd_dca)

    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "func", None):
        # Bare `python3 main.py` runs the demo: zero-config first win.
        args = parser.parse_args(["demo"])
    try:
        return args.func(args)
    except (ValueError, FileNotFoundError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
