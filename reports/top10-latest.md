# Crypto Top-10 x Top-10 Simulation 数字货币前10币×前10策略模拟

- Run date / 运行日期: 2026-12-21
- Window / 窗口: 2026-02-05 → 2026-12-20 (319 daily bars, common dates; HYPE listing history limits the window)
- Initial cash / 初始资金: $100.00, equal sleeves $10.00 per coin, no rebalancing
- Costs / 成本: 10 bps fee + 5 bps slippage per fill, signal at close, fill at next open
- Data / 数据: real daily OHLC, Yahoo Finance (9 coins) + Coinbase (HYPE); not intraday real-time
- Coins / 币种: market-cap top-10 tradable (2026-12-21 CoinPaprika; USDT/USDC stablecoins and STETH excluded, next tradable fill in)
- Simulation only, spot long-only, no leverage/shorting, no exchange connection, no real orders. 纯模拟，不下真单。

## Coins 市值前10可交易币

| # | Coin | Mkt-cap rank | Last close (USD) |
|---|---|---|---|
| 1 | BTC Bitcoin | #1 | 46,406.3281 |
| 2 | ETH Ethereum | #2 | 1,540.1575 |
| 3 | BNB BNB | #5 | 450.8397 |
| 4 | XRP XRP | #6 | 0.7776 |
| 5 | SOL Solana | #7 | 59.4429 |
| 6 | TRX TRON | #8 | 0.2800 |
| 7 | HYPE Hyperliquid | #9 | 67.2200 |
| 8 | ZEC Zcash | #11 | 666.7889 |
| 9 | LEO LEO Token | #12 | 8.8897 |
| 10 | DOGE Dogecoin | #14 | 0.0488 |

## Strategy leaderboard 策略排行榜（$100组合）

| Rank | Strategy 策略 | Final $ | Return | CAGR | Sharpe | MaxDD | Trades | Fees $ |
|---|---|---|---|---|---|---|---|---|
| 1 | `ema_cross` EMA 交叉 | 128.89 | +28.89% | +33.69% | 1.08 | -18.28% | 46 | 1.02 |
| 2 | `sma_cross` 双均线交叉 | 119.72 | +19.72% | +22.87% | 0.86 | -16.40% | 28 | 0.59 |
| 3 | `donchian` 唐奇安突破 | 106.74 | +6.74% | +7.75% | 0.44 | -14.04% | 21 | 0.41 |
| 4 | `macd_trend` MACD 趋势 | 98.24 | -1.76% | -2.01% | 0.07 | -30.98% | 114 | 2.41 |
| 5 | `dca` 定投建仓 | 88.78 | -11.22% | -12.73% | -0.34 | -38.90% | 10 | 0.18 |
| 6 | `fear_greed` 恐惧贪婪代理 | 89.68 | -10.32% | -11.72% | -0.34 | -29.60% | 31 | 2.21 |
| 7 | `grid_dip` 网格抄底（简化） | 88.98 | -11.02% | -12.50% | -0.53 | -25.35% | 59 | 0.75 |
| 8 | `momentum` 时间序列动量 | 80.23 | -19.77% | -22.28% | -0.76 | -33.97% | 44 | 0.79 |
| 9 | `bollinger_reversion` 布林带回归 | 81.08 | -18.92% | -21.33% | -1.07 | -26.10% | 44 | 0.83 |
| 10 | `rsi_reversion` RSI 均值回归 | 78.02 | -21.98% | -24.72% | -1.28 | -26.35% | 18 | 0.26 |
| — | `buy_hold` 买入持有（基准） | 119.09 | +19.09% | +22.13% | 0.64 | -47.74% | 10 | 0.10 |

## Per-coin final equity 每币终值（每格$10起步）

| Strategy | BTC | ETH | BNB | XRP | SOL | TRX | HYPE | ZEC | LEO | DOGE |
|---|---|---|---|---|---|---|---|---|---|---|
| `sma_cross` | 11.82 | 13.44 | 11.10 | 7.50 | 9.05 | 10.25 | 13.83 | 24.56 | 9.93 | 8.23 |
| `donchian` | 9.51 | 8.94 | 9.72 | 10.10 | 9.36 | 8.66 | 13.64 | 19.98 | 8.87 | 7.98 |
| `momentum` | 6.74 | 6.18 | 8.65 | 5.79 | 7.36 | 7.90 | 15.47 | 7.72 | 8.36 | 6.07 |
| `ema_cross` | 9.79 | 12.25 | 10.93 | 9.09 | 10.95 | 10.27 | 18.65 | 27.64 | 9.26 | 10.06 |
| `macd_trend` | 8.36 | 8.47 | 6.55 | 6.73 | 12.11 | 9.44 | 15.94 | 15.68 | 8.82 | 6.14 |
| `bollinger_reversion` | 5.93 | 5.38 | 7.41 | 7.13 | 7.84 | 9.67 | 10.76 | 9.62 | 11.63 | 5.72 |
| `rsi_reversion` | 6.31 | 7.07 | 7.15 | 6.58 | 6.26 | 9.79 | 10.44 | 7.71 | 10.78 | 5.92 |
| `grid_dip` | 7.84 | 8.30 | 8.43 | 7.28 | 7.35 | 10.09 | 12.20 | 10.41 | 10.34 | 6.74 |
| `dca` | 7.00 | 7.95 | 7.43 | 6.70 | 7.46 | 9.03 | 12.50 | 14.71 | 9.70 | 6.31 |
| `fear_greed` | 6.40 | 7.22 | 7.57 | 6.33 | 6.75 | 9.46 | 16.05 | 13.90 | 9.95 | 6.04 |

Past simulation is not a return promise. Window is short (HYPE history) and ranking can flip in another window. 模拟不代表收益，窗口短，换窗口排名可能反转。
