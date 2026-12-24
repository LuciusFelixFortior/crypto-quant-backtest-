# Forward Paper Trading 前向模拟盘日报（当下数据）

- Run date / 运行日期: 2026-12-23
- Inception / 设立: 2026-12-21 (2026-12-21T12:16:18.482259+00:00), 每策略 $100.00 起步
- Forward days / 前向天数: 2（已记账交易日）
- Last processed / 已记账至: 2026-12-22
- Signal locked / 已锁定信号日: 2026-12-22，下一根日线开盘成交
- Mark prices / 当下标记价: BTC=47021.23828125, ETH=1521.5999755859375, BNB=453.2099914550781, XRP=0.7734000086784363, SOL=59.060001373291016, TRX=0.28442683815956116, HYPE=68.11, ZEC=715.4400024414062, LEO=8.883489608764648, DOGE=0.04969999939203262（2026-12-23）
- Costs / 成本: 手续费10.0bps+滑点5.0bps（单边）
- 纯模拟：不连券商、不下真单。回测收益不计入本账户；净值只由设立日之后的当下行情逐日记账形成。

## Leaderboard 排行榜（前向净值，$100起步）

| Rank | Strategy 策略 | Equity $ | P&L $ | 当下标记 $ | 明日目标仓位 |
|---|---|---|---|---|---|
| 1 | `dca` | 106.48 | +6.48 | 104.07 | BTC:100%, ETH:100%, BNB:100%, XRP:100%, SOL:100%, TRX:100%, HYPE:92%, ZEC:100%, LEO:100%, DOGE:100% |
| 2 | `macd_trend` | 106.39 | +6.39 | 104.09 | BTC:100%, ETH:100%, BNB:100%, XRP:100%, SOL:100%, TRX:100%, HYPE:100%, ZEC:100%, LEO:0%, DOGE:100% |
| 3 | `grid_dip` | 106.18 | +6.18 | 103.87 | BTC:100%, ETH:100%, BNB:100%, XRP:100%, SOL:100%, TRX:25%, HYPE:50%, ZEC:100%, LEO:0%, DOGE:100% |
| 4 | `rsi_reversion` | 105.90 | +5.90 | 103.66 | BTC:100%, ETH:100%, BNB:100%, XRP:100%, SOL:100%, TRX:100%, HYPE:0%, ZEC:100%, LEO:0%, DOGE:100% |
| 5 | `fear_greed` | 104.76 | +4.76 | 102.96 | BTC:63%, ETH:51%, BNB:63%, XRP:66%, SOL:59%, TRX:50%, HYPE:35%, ZEC:44%, LEO:60%, DOGE:49% |
| 6 | `bollinger_reversion` | 101.82 | +1.82 | 101.11 | BTC:0%, ETH:0%, BNB:0%, XRP:0%, SOL:0%, TRX:0%, HYPE:0%, ZEC:0%, LEO:0%, DOGE:0% |
| 7 | `donchian` | 100.14 | +0.14 | 100.02 | BTC:0%, ETH:0%, BNB:0%, XRP:0%, SOL:0%, TRX:0%, HYPE:0%, ZEC:0%, LEO:100%, DOGE:0% |
| 8 | `sma_cross` | 100.00 | +0.00 | 100.00 | BTC:0%, ETH:0%, BNB:0%, XRP:0%, SOL:0%, TRX:0%, HYPE:0%, ZEC:0%, LEO:0%, DOGE:0% |
| 9 | `momentum` | 100.00 | +0.00 | 100.00 | BTC:0%, ETH:0%, BNB:0%, XRP:0%, SOL:0%, TRX:0%, HYPE:0%, ZEC:0%, LEO:0%, DOGE:0% |
| 10 | `ema_cross` | 100.00 | +0.00 | 100.00 | BTC:0%, ETH:0%, BNB:0%, XRP:0%, SOL:0%, TRX:0%, HYPE:100%, ZEC:0%, LEO:0%, DOGE:0% |

## Main strategy 主力策略

尚未产生主力：前向满20个交易日后，净值最高者自动成为主力（当前 2 天，暂领先 `dca` $106.48，仅为暂定）。

自己的策略通道由此形成：信号规则预先写死、逐日记账、主力只按净值规则切换，不临场改参数追涨杀跌。
