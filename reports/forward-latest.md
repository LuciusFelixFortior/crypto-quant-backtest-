# Forward Paper Trading 前向模拟盘日报（当下数据）

- Run date / 运行日期: 2026-12-25
- Inception / 设立: 2026-12-21 (2026-12-21T12:16:18.482259+00:00), 每策略 $100.00 起步
- Forward days / 前向天数: 4（已记账交易日）
- Last processed / 已记账至: 2026-12-24
- Signal locked / 已锁定信号日: 2026-12-24，下一根日线开盘成交
- Mark prices / 当下标记价: BTC=49841.41015625, ETH=1587.4000244140625, BNB=466.95001220703125, XRP=0.8172000050544739, SOL=61.310001373291016, TRX=0.28605929017066956, HYPE=70.12, ZEC=812.260009765625, LEO=8.904191017150879, DOGE=0.05023999884724617（2026-12-25）
- Costs / 成本: 手续费10.0bps+滑点5.0bps（单边）
- 纯模拟：不连券商、不下真单。回测收益不计入本账户；净值只由设立日之后的当下行情逐日记账形成。

## Leaderboard 排行榜（前向净值，$100起步）

| Rank | Strategy 策略 | Equity $ | P&L $ | 当下标记 $ | 明日目标仓位 |
|---|---|---|---|---|---|
| 1 | `macd_trend` | 107.99 | +7.99 | 108.51 | BTC:100%, ETH:100%, BNB:100%, XRP:100%, SOL:100%, TRX:100%, HYPE:100%, ZEC:100%, LEO:0%, DOGE:100% |
| 2 | `dca` | 107.97 | +7.97 | 108.48 | BTC:100%, ETH:100%, BNB:100%, XRP:100%, SOL:100%, TRX:100%, HYPE:92%, ZEC:100%, LEO:100%, DOGE:100% |
| 3 | `grid_dip` | 107.54 | +7.54 | 108.08 | BTC:100%, ETH:100%, BNB:100%, XRP:100%, SOL:100%, TRX:25%, HYPE:50%, ZEC:100%, LEO:0%, DOGE:100% |
| 4 | `rsi_reversion` | 107.22 | +7.22 | 107.77 | BTC:100%, ETH:100%, BNB:100%, XRP:100%, SOL:100%, TRX:100%, HYPE:0%, ZEC:100%, LEO:0%, DOGE:100% |
| 5 | `fear_greed` | 105.82 | +5.82 | 106.14 | BTC:55%, ETH:48%, BNB:60%, XRP:53%, SOL:54%, TRX:43%, HYPE:29%, ZEC:41%, LEO:64%, DOGE:53% |
| 6 | `bollinger_reversion` | 101.75 | +1.75 | 101.75 | BTC:0%, ETH:0%, BNB:0%, XRP:0%, SOL:0%, TRX:0%, HYPE:0%, ZEC:0%, LEO:0%, DOGE:0% |
| 7 | `ema_cross` | 100.25 | +0.25 | 100.22 | BTC:0%, ETH:0%, BNB:0%, XRP:0%, SOL:0%, TRX:0%, HYPE:100%, ZEC:0%, LEO:0%, DOGE:0% |
| 8 | `donchian` | 100.05 | +0.05 | 100.04 | BTC:0%, ETH:0%, BNB:0%, XRP:0%, SOL:0%, TRX:0%, HYPE:0%, ZEC:0%, LEO:100%, DOGE:0% |
| 9 | `sma_cross` | 100.00 | +0.00 | 100.00 | BTC:0%, ETH:0%, BNB:0%, XRP:0%, SOL:0%, TRX:0%, HYPE:0%, ZEC:0%, LEO:0%, DOGE:0% |
| 10 | `momentum` | 100.00 | +0.00 | 100.00 | BTC:0%, ETH:0%, BNB:0%, XRP:0%, SOL:0%, TRX:0%, HYPE:0%, ZEC:0%, LEO:100%, DOGE:0% |

## Main strategy 主力策略

尚未产生主力：前向满20个交易日后，净值最高者自动成为主力（当前 4 天，暂领先 `macd_trend` $107.99，仅为暂定）。

自己的策略通道由此形成：信号规则预先写死、逐日记账、主力只按净值规则切换，不临场改参数追涨杀跌。
