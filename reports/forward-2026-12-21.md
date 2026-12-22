# Forward Paper Trading 前向模拟盘日报（当下数据）

- Run date / 运行日期: 2026-12-21
- Inception / 设立: 2026-12-21 (2026-12-21T12:16:18.482259+00:00), 每策略 $100.00 起步
- Forward days / 前向天数: 0（已记账交易日）
- Last processed / 已记账至: 2026-12-20
- Signal locked / 已锁定信号日: 2026-12-20，下一根日线开盘成交
- Mark prices / 当下标记价: BTC=44930.73046875, ETH=1481.1300048828125, BNB=440.8500061035156, XRP=0.7520999908447266, SOL=57.900001525878906, TRX=0.27754899859428406, HYPE=65.25, ZEC=612.47998046875, LEO=8.861138343811035, DOGE=0.04766999930143356（2026-12-21）
- Costs / 成本: 手续费10.0bps+滑点5.0bps（单边）
- 纯模拟：不连券商、不下真单。回测收益不计入本账户；净值只由设立日之后的当下行情逐日记账形成。

## Leaderboard 排行榜（前向净值，$100起步）

| Rank | Strategy 策略 | Equity $ | P&L $ | 当下标记 $ | 明日目标仓位 |
|---|---|---|---|---|---|
| 1 | `sma_cross` | 100.00 | +0.00 | 100.00 | BTC:0%, ETH:0%, BNB:0%, XRP:0%, SOL:0%, TRX:0%, HYPE:0%, ZEC:0%, LEO:0%, DOGE:0% |
| 2 | `donchian` | 100.00 | +0.00 | 100.00 | BTC:0%, ETH:0%, BNB:0%, XRP:0%, SOL:0%, TRX:0%, HYPE:0%, ZEC:0%, LEO:100%, DOGE:0% |
| 3 | `momentum` | 100.00 | +0.00 | 100.00 | BTC:0%, ETH:0%, BNB:0%, XRP:0%, SOL:0%, TRX:0%, HYPE:0%, ZEC:0%, LEO:0%, DOGE:0% |
| 4 | `ema_cross` | 100.00 | +0.00 | 100.00 | BTC:0%, ETH:0%, BNB:0%, XRP:0%, SOL:0%, TRX:0%, HYPE:0%, ZEC:0%, LEO:0%, DOGE:0% |
| 5 | `macd_trend` | 100.00 | +0.00 | 100.00 | BTC:100%, ETH:100%, BNB:100%, XRP:100%, SOL:100%, TRX:100%, HYPE:100%, ZEC:100%, LEO:0%, DOGE:100% |
| 6 | `bollinger_reversion` | 100.00 | +0.00 | 100.00 | BTC:100%, ETH:0%, BNB:100%, XRP:100%, SOL:100%, TRX:0%, HYPE:0%, ZEC:0%, LEO:0%, DOGE:0% |
| 7 | `rsi_reversion` | 100.00 | +0.00 | 100.00 | BTC:100%, ETH:100%, BNB:100%, XRP:100%, SOL:100%, TRX:100%, HYPE:0%, ZEC:100%, LEO:0%, DOGE:100% |
| 8 | `grid_dip` | 100.00 | +0.00 | 100.00 | BTC:100%, ETH:100%, BNB:100%, XRP:100%, SOL:100%, TRX:50%, HYPE:75%, ZEC:100%, LEO:0%, DOGE:100% |
| 9 | `dca` | 100.00 | +0.00 | 100.00 | BTC:100%, ETH:100%, BNB:100%, XRP:100%, SOL:100%, TRX:100%, HYPE:92%, ZEC:100%, LEO:100%, DOGE:100% |
| 10 | `fear_greed` | 100.00 | +0.00 | 100.00 | BTC:77%, ETH:53%, BNB:75%, XRP:71%, SOL:65%, TRX:58%, HYPE:38%, ZEC:70%, LEO:68%, DOGE:62% |

## Main strategy 主力策略

尚未产生主力：前向满20个交易日后，净值最高者自动成为主力（当前 0 天，暂领先 `sma_cross` $100.00，仅为暂定）。

自己的策略通道由此形成：信号规则预先写死、逐日记账、主力只按净值规则切换，不临场改参数追涨杀跌。
