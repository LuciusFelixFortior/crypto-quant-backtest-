# Forward Paper Trading 前向模拟盘日报（当下数据）

- Run date / 运行日期: 2026-12-24
- Inception / 设立: 2026-12-21 (2026-12-21T12:16:18.482259+00:00), 每策略 $100.00 起步
- Forward days / 前向天数: 3（已记账交易日）
- Last processed / 已记账至: 2026-12-23
- Signal locked / 已锁定信号日: 2026-12-23，下一根日线开盘成交
- Mark prices / 当下标记价: BTC=49102.0703125, ETH=1558.25, BNB=462.1700134277344, XRP=0.8090000152587891, SOL=61.040000915527344, TRX=0.2859289050102234, HYPE=70.12, ZEC=801.030029296875, LEO=8.909624099731445, DOGE=0.04994000121951103（2026-12-24）
- Costs / 成本: 手续费10.0bps+滑点5.0bps（单边）
- 纯模拟：不连券商、不下真单。回测收益不计入本账户；净值只由设立日之后的当下行情逐日记账形成。

## Leaderboard 排行榜（前向净值，$100起步）

| Rank | Strategy 策略 | Equity $ | P&L $ | 当下标记 $ | 明日目标仓位 |
|---|---|---|---|---|---|
| 1 | `macd_trend` | 104.10 | +4.10 | 107.63 | BTC:100%, ETH:100%, BNB:100%, XRP:100%, SOL:100%, TRX:100%, HYPE:100%, ZEC:100%, LEO:0%, DOGE:100% |
| 2 | `dca` | 104.08 | +4.08 | 107.62 | BTC:100%, ETH:100%, BNB:100%, XRP:100%, SOL:100%, TRX:100%, HYPE:92%, ZEC:100%, LEO:100%, DOGE:100% |
| 3 | `grid_dip` | 103.88 | +3.88 | 107.21 | BTC:100%, ETH:100%, BNB:100%, XRP:100%, SOL:100%, TRX:25%, HYPE:50%, ZEC:100%, LEO:0%, DOGE:100% |
| 4 | `rsi_reversion` | 103.66 | +3.66 | 106.89 | BTC:100%, ETH:100%, BNB:100%, XRP:100%, SOL:100%, TRX:100%, HYPE:0%, ZEC:100%, LEO:0%, DOGE:100% |
| 5 | `fear_greed` | 103.55 | +3.55 | 105.35 | BTC:67%, ETH:54%, BNB:67%, XRP:68%, SOL:63%, TRX:47%, HYPE:37%, ZEC:55%, LEO:66%, DOGE:55% |
| 6 | `bollinger_reversion` | 101.75 | +1.75 | 101.75 | BTC:0%, ETH:0%, BNB:0%, XRP:0%, SOL:0%, TRX:0%, HYPE:0%, ZEC:0%, LEO:0%, DOGE:0% |
| 7 | `donchian` | 100.01 | +0.01 | 100.05 | BTC:0%, ETH:0%, BNB:0%, XRP:0%, SOL:0%, TRX:0%, HYPE:0%, ZEC:0%, LEO:100%, DOGE:0% |
| 8 | `sma_cross` | 100.00 | +0.00 | 100.00 | BTC:0%, ETH:0%, BNB:0%, XRP:0%, SOL:0%, TRX:0%, HYPE:0%, ZEC:0%, LEO:0%, DOGE:0% |
| 9 | `momentum` | 100.00 | +0.00 | 100.00 | BTC:0%, ETH:0%, BNB:0%, XRP:0%, SOL:0%, TRX:0%, HYPE:0%, ZEC:0%, LEO:0%, DOGE:0% |
| 10 | `ema_cross` | 99.93 | -0.07 | 100.22 | BTC:0%, ETH:0%, BNB:0%, XRP:0%, SOL:0%, TRX:0%, HYPE:100%, ZEC:0%, LEO:0%, DOGE:0% |

## Main strategy 主力策略

尚未产生主力：前向满20个交易日后，净值最高者自动成为主力（当前 3 天，暂领先 `macd_trend` $104.10，仅为暂定）。

自己的策略通道由此形成：信号规则预先写死、逐日记账、主力只按净值规则切换，不临场改参数追涨杀跌。
