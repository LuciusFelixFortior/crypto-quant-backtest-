# Crypto quant simulation report 数字货币量化模拟报告

- Date / 日期: 2026-12-21
- Data / 数据: SYNTHETIC demo data (fictional, seeded, 750 bars 2023-01-01 → 2025-01-19) 合成演示数据，非真实行情、非实时数据
- Run / 运行: simulation only, spot long-only, no leverage/shorting, no exchange connection, no real orders 纯模拟，不连交易所、不下真单

```
crypto-quant-backtest demo — spot, long-only, no leverage, no shorting
Source: SYNTHETIC demo data (fictional, seeded) — not real market history 合成演示数据
Bars: 750  2023-01-01 -> 2025-01-19  cash 10,000.00  fee 10.0bps  slippage 5.0bps

strategy                  return     CAGR  Sharpe  Sortino    maxDD   win%  trades      fees  title
---------------------------------------------------------------------------------------------------
buy_hold                 116.52%   45.71%    0.92     1.33  -72.14%   100%       1        10  Buy & Hold 买入持有
ema_cross                 72.10%   30.29%    0.83     1.20  -37.63%    42%      12       461  EMA Crossover EMA 交叉
macd_trend                42.95%   19.02%    0.63     0.92  -46.86%    43%      28       818  MACD Trend MACD 趋势
sma_cross                  9.73%    4.63%    0.32     0.46  -61.58%    38%       8       217  SMA Crossover 双均线交叉
momentum                   8.13%    3.88%    0.29     0.41  -43.09%    42%      19       366  Time-Series Momentum 时间序列动量
dca                       -1.74%   -0.85%    0.24     0.34  -62.40%     0%       1        19  DCA Ramp 定投建仓
trend_200                 -0.15%   -0.07%    0.15     0.21  -24.21%    14%       7       109  200-Day Trend Filter 200 日趋势过滤
vol_target                -6.29%   -3.12%    0.09     0.13  -42.89%    18%      17       313  Volatility Targeting 波动率目标
rsi_reversion             -5.74%   -2.84%    0.05     0.08  -32.52%    50%       4        88  RSI Mean Reversion RSI 均值回归
grid_dip                  -8.93%   -4.46%    0.04     0.05  -42.12%    91%      22       234  Grid-Lite Dip Buying 网格抄底（简化）
fear_greed               -11.12%   -5.59%    0.01     0.02  -53.32%   100%       8       429  Fear & Greed Proxy (RSI) 恐惧贪婪代理
bollinger_reversion      -16.19%   -8.25%   -0.11    -0.15  -52.07%    54%      13       194  Bollinger Reversion 布林带回归
donchian                 -19.10%   -9.81%   -0.11    -0.16  -61.38%    17%       6       145  Donchian Breakout 唐奇安突破

Sorted by Sharpe. Synthetic data proves the workflow works, not that any strategy makes money.
Try: python3 main.py backtest --strategy trend_200 --chart
     python3 main.py compare --csv your_btc.csv
     python3 main.py dca --amount 100 --interval 30
```

Synthetic data proves the workflow runs; it does not prove any strategy makes money. 合成数据只证明流程跑通，不代表收益。
