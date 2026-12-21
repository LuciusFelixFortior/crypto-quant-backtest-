# Crypto Quant Backtest — Spot, Long-Only, No Leverage, No Lies 加密货币量化回测

**What if you ran 13 classic crypto strategies — buy & hold, trend
following, RSI dip-buying, grid-lite, DCA, fear-&-greed — on the same
data, with the same fees, and let the drawdowns speak for themselves?**

A dependency-free crypto backtesting toolkit for people who hate
leverage. Pure Python standard library, **no `pip install`**, no API
keys, no live-trading code, no lookahead: signals form at the close and
fill at the next bar's open, every fill pays fees + slippage, and every
result reports CAGR, Sharpe, Sortino, Calmar, max drawdown *with
dates*, win rate, profit factor, VaR/CVaR, turnover and total fees.
Bring a Binance / Kraken / Coinbase OHLCV CSV — or run the zero-config
demo on clearly-labelled synthetic data in ten seconds.

把 13 个经典现货策略放进同一台回测引擎：买入持有、双均线、200 日
趋势过滤、RSI 抄底、MACD、布林带、动量、唐奇安突破、网格抄底、
定投、恐惧贪婪代理、波动率目标。只做现货、只做多、不加杠杆、
不做空、不高频。信号收盘产生、次日开盘成交，手续费和滑点一分
不少地扣——回测不自欺欺人，排名一跑便知。

```bash
python3 main.py                                  # demo leaderboard, zero config
python3 main.py compare --csv your_btc.csv        # all 13 strategies, your data
python3 main.py backtest --csv your_btc.csv --strategy trend_200 --chart
python3 main.py dca --csv your_btc.csv --amount 100 --interval 30
python3 main.py sweep --csv your_btc.csv --grid fast=5,10,20 --grid slow=50,100
python3 main.py walkforward --csv your_btc.csv --grid fast=5,10,20 --grid slow=50,100
```

## The demo leaderboard (synthetic data — read the fine print)

`python3 main.py` runs all 13 strategies on 750 bars of **synthetic,
fictional BTC-like data** (seeded regime-switching simulation in
`examples/demo.csv` — it is *not* real BTC history), $10,000 starting
cash, 10 bps fees + 5 bps slippage per fill:

```
strategy                  return     CAGR  Sharpe  Sortino    maxDD   win%  trades      fees  title
---------------------------------------------------------------------------------------------------
buy_hold                 116.52%   45.71%    0.92     1.33  -72.14%   100%       1        10  Buy & Hold 买入持有
ema_cross                 72.10%   30.29%    0.83     1.20  -37.63%    42%      12       461  EMA Crossover EMA 交叉
macd_trend                42.95%   19.02%    0.63     0.92  -46.86%    43%      28       818  MACD Trend MACD 趋势
sma_cross                  9.73%   4.63%    0.32     0.46  -61.58%    38%      8       217  SMA Crossover 双均线交叉
momentum                   8.13%   3.88%    0.29     0.41  -43.09%    42%      19       366  Time-Series Momentum 时间序列动量
dca                       -1.74%   -0.85%    0.24     0.34  -62.40%     0%       1        19  DCA Ramp 定投建仓
trend_200                 -0.15%   -0.07%    0.15     0.21  -24.21%    14%       7       109  200-Day Trend Filter 200 日趋势过滤
vol_target                -6.29%   -3.12%    0.09     0.13  -42.89%    18%      17       313  Volatility Targeting 波动率目标
rsi_reversion             -5.74%   -2.84%    0.05     0.08  -32.52%    50%       4        88  RSI Mean Reversion RSI 均值回归
grid_dip                  -8.93%   -4.46%    0.04     0.05  -42.12%    91%      22       234  Grid-Lite Dip Buying 网格抄底（简化）
fear_greed               -11.12%   -5.59%    0.01     0.02  -53.32%    100%       8       429  Fear & Greed Proxy (RSI) 恐惧贪婪代理
bollinger_reversion      -16.19%   -8.25%   -0.11    -0.15  -52.07%    54%       13       194  Bollinger Reversion 布林带回归
donchian                 -19.10%   -9.81%   -0.11    -0.16  -61.38%    17%       6       145  Donchian Breakout 唐奇安突破
```

The lesson is already in the table: buy & hold "won" on return while
eating a **-72% drawdown**; the 200-day trend filter made roughly
nothing but cut the drawdown to **-24%**; the 91%-win-rate grid still
lost money. Win rate is not profit, return is not risk-adjusted
return, and synthetic data proves the workflow — nothing else. Swap in
your own CSV and the ranking can flip completely. That is the point.

演示数据是合成虚构行情，只演示流程，不是收益承诺。换上你自己的
CSV，排名完全可能反过来——这恰恰是重点。

## The 13 strategies

| Strategy | 策略 | Family | Rule in one line |
|---|---|---|---|
| `buy_hold` | 买入持有 | benchmark | Fully invested from day one; the benchmark to beat after fees |
| `sma_cross` | 双均线交叉 | trend | Hold while fast SMA > slow SMA (20/50) |
| `ema_cross` | EMA 交叉 | trend | EMA crossover (12/26), reacts faster |
| `trend_200` | 200 日趋势过滤 | trend | Hold only above the 200-day SMA; cash below it |
| `rsi_reversion` | RSI 均值回归 | mean-reversion | Buy RSI < 30, sell RSI > 55; optional trend guard |
| `macd_trend` | MACD 趋势 | trend | Hold while MACD line > signal line |
| `bollinger_reversion` | 布林带回归 | mean-reversion | Buy below lower band, sell at the middle band |
| `momentum` | 时间序列动量 | trend | Hold while 90-bar trailing return > 0 |
| `donchian` | 唐奇安突破 | breakout | Turtle-style: buy 55-bar high breakout, exit 20-bar low |
| `grid_dip` | 网格抄底（简化） | scaling | Scale in tranche by tranche as price falls below its rolling high |
| `dca` | 定投建仓 | scaling | Build to full weight in equal time slices, then hold |
| `fear_greed` | 恐惧贪婪代理 | sentiment | RSI sentiment proxy: full weight in extreme fear, zero in greed |
| `vol_target` | 波动率目标 | risk-overlay | Trend-filtered, volatility-scaled position sizing |

Every parameter is tunable: `--param fast=10 --param slow=60`,
`--param buy_below=25`, `--param step_pct=0.05` … then `sweep` to scan
a grid and `walkforward` to check whether the winner survives out of
sample (spoiler from our own demo: in-sample Sharpe 3.96 became
out-of-sample **-0.95**. The overfitting tax is real, and this toolkit
makes you look at it).

## Why this engine is honest

- **No lookahead.** Signal at close of bar *i*, fill at open of bar
  *i+1*. A test in the suite proves you pay the doubled price when the
  market gaps — not yesterday's close.
- **Costs are not optional decoration.** Fees + slippage in basis
  points on every fill (defaults: 10 + 5 bps). Set both to 0 and watch
  how big the frictionless fantasy is.
- **Long-only spot, hard-capped.** Target weights live in [0, 1];
  `--position-size 0.5` caps exposure at half the account. There is no
  leverage, shorting, margin or futures code to accidentally enable.
- **Stop-loss / take-profit** from average cost, filled conservatively
  on gaps, with re-entry blocked until the strategy itself goes flat
  (no revenge re-buys). If both trigger in one daily bar, the stop
  wins — daily bars cannot tell you which came first.
- **Crypto annualisation.** 365 trading days a year, not the stock
  market's 252. CAGR/Sharpe/Sortino use the right calendar.
- **Risk metrics up front.** Max drawdown with peak/trough dates,
  daily VaR 95/99, CVaR (expected shortfall), turnover, exposure,
  total fees — next to the return, not buried under it.
- **Anti-self-deception tools.** Parameter sweep with an overfitting
  warning, walk-forward validation, and seeded bootstrap Monte Carlo
  (`--monte-carlo 500`) showing the distribution of outcomes, including
  the left tail your one historical path may have dodged.

## Bring your own data

CSV loading auto-detects the layouts exchanges actually export —
columns are matched **by name**, so Coinbase's
`timestamp,low,high,open,close,volume` order works, as do:

- Binance klines: `Open time,Open,High,Low,Close,Volume,...` with
  **millisecond** timestamps (also headerless klines files)
- Kraken OHLC: `time,open,high,low,close,vwap,volume,count`
  (epoch seconds)
- Plain: `date,open,high,low,close,volume` (volume optional)

Rows are sorted, duplicates de-duplicated (last wins), and invalid
OHLC (high below close, non-positive prices…) raises an error with the
line number instead of being silently "repaired". Silently repaired
market data is how backtests lie.

## DCA 定投, the cash-flow way

```bash
python3 main.py dca --csv your_btc.csv --amount 100 --interval 30
```

Invests a fixed amount of *new* money every N bars, tracks total
contributed vs final value, average cost (fees included), and the
lump-sum twin — the same total cash invested all on day one — so you
see exactly what smoothing your entry cost or saved. On the synthetic
demo: 25 × $100 = $2,500 contributed → $2,861.52 final value
(+14.46%), while the lump-sum twin reached $5,407.96. DCA is behaviour
insurance, not return magic; in a rising market it usually trails
lump-sum, and the tool shows you by how much instead of hiding it.

## Outputs for humans and machines

- `--format text|json|markdown` on every subcommand; `--output file`
  to save.
- `--chart` prints an ASCII equity curve (ugly, honest, works in any
  terminal, SSH session or CI log).
- `--trades-csv trades.csv --equity-csv equity.csv` for spreadsheets.
- Library use: `import main` — `load_csv`, `backtest_strategy`,
  `compare_strategies`, `parameter_sweep`, `walk_forward`,
  `monte_carlo`, `run_dca`, plus indicators (`sma`, `ema`, `rsi`,
  `macd`, `bollinger`, `atr`, …) are all importable, typed and tested.

## Quickstart

```bash
git clone <this-repo> && cd crypto-quant-backtest
python3 main.py                 # demo leaderboard (synthetic data)
python3 -m unittest -v          # 62 tests, all green, ~0.5s
python3 main.py strategies      # every strategy + its parameters
python3 main.py backtest --strategy fear_greed --chart --monte-carlo 500
python3 main.py compare --csv examples/demo.csv --format markdown
```

Requires Python 3.9+. Zero dependencies — the standard library is the
whole supply chain.

## Honest disclaimer 诚实声明

- **Synthetic demo data.** `examples/demo.csv` and the built-in demo
  are fictional, seeded simulations. They are not BTC/ETH history and
  must never be quoted as market performance.
- **Past performance does not predict future results.** A backtest is
  a hypothesis about the past. Crypto can fall 70%+ and stay down for
  years; several strategies above still lost money on friendly
  synthetic data.
- **Spot, long-only by design.** No leverage, no shorting, no
  futures, no high-frequency anything. If you want those risks, this
  is the wrong repo — deliberately.
- **Costs modelled:** fees + slippage. **Not modelled:** spread
  beyond slippage, taxes, exchange failure/hacks, stablecoin depegs,
  withdrawal freezes, and your own panic at -50%.
- **Survivorship bias:** backtesting only coins that still exist
  flatters every strategy. Dead coins are not in your CSV.
- **Not financial advice.** Education and research software.
  Simulation first; any live decision — and its consequences — are
  yours alone. There is no order-placement code in this repo at all.

## Repo layout

```
main.py            # the whole toolkit: data, indicators, 13 strategies,
                   # engine, metrics, DCA, sweep, walk-forward, Monte
                   # Carlo, CLI (2,100+ lines, stdlib only)
test_main.py       # 62 unit tests (CSV dialects, no-lookahead proof,
                   # stops, DCA, sweep, walk-forward, Monte Carlo…)
examples/demo.csv  # 750 synthetic fictional daily bars (labelled!)
LICENSE            # MIT
```

## Sister project

Same philosophy, stock market edition: **us-stock-quant-backtest** —
ten legendary investors (Buffett, Munger, Graham, Soros,
Druckenmiller, Rogers, Livermore, O'Neil, Darvas, Lynch) plus classic
and fundamental value strategies on one honest engine.

---

*Built for simulation-first, value-minded, leverage-free research.
Star it if the drawdown column saved you from a strategy you were
about to fund. Fork it, feed it real data, and let the walk-forward
hurt your feelings before the market does.*
