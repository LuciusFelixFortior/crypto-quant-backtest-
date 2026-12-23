# Forward Paper Trading 前向模拟盘日报（当下数据）

- Run date / 运行日期: 2026-12-22
- Inception / 设立: 2026-12-21 (2026-12-21T12:16:18.482259+00:00), 每策略 $100.00 起步
- Forward days / 前向天数: 1（已记账交易日）
- Last processed / 已记账至: 2026-12-21
- Signal locked / 已锁定信号日: 2026-12-21，下一根日线开盘成交
- Mark prices / 当下标记价: BTC=48285.37890625, ETH=1553.9599609375, BNB=461.3900146484375, XRP=0.7817999720573425, SOL=60.849998474121094, TRX=0.282988041639328, HYPE=68.91, ZEC=794.77001953125, LEO=8.995870590209961, DOGE=0.051089998334646225（2026-12-22）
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
| 10 | `fear_greed` | 100.00 | +0.00 | 100.00 | BTC:82%, ETH:61%, BNB:80%, XRP:78%, SOL:70%, TRX:62%, HYPE:46%, ZEC:78%, LEO:70%, DOGE:66% |

## Main strategy 主力策略

尚未产生主力：前向满20个交易日后，净值最高者自动成为主力（当前 1 天，暂领先 `sma_cross` $100.00，仅为暂定）。

自己的策略通道由此形成：信号规则预先写死、逐日记账、主力只按净值规则切换，不临场改参数追涨杀跌。
