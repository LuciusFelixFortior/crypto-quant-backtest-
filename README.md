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


## Top-10 coins x top-10 strategies, $100 simulation 前10币×前10策略

Market-cap top-10 tradable coins (2026-12-21: BTC, ETH, BNB, XRP,
SOL, TRX, HYPE, ZEC, LEO, DOGE — USDT/USDC stablecoins and STETH
excluded) × ranked top-10 strategies (1 双均线 sma_cross, 2 唐奇安
donchian, 3 动量 momentum, 4 EMA, 5 MACD, 6 布林带, 7 RSI,
8 网格, 9 定投, 10 恐惧贪婪). Initial cash **$100**, $10 per coin.

```bash
python3 top10_run.py   # real daily OHLC, writes reports/top10-latest.md
```

Latest run (2026-02-05 → 2026-12-20, 319 bars, HYPE history limits
the window): EMA cross $128.89 (+28.89%, maxDD -18.28%), SMA cross
$119.72, Donchian $106.74, buy & hold benchmark $119.09 with
-47.74% drawdown. Full table: `reports/top10-latest.md`.
Simulation only — not a return promise. 纯模拟，不代表收益。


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

## 13 个策略逐个讲（以 `main.py` 代码为准）

先说清加密市场和股市的三个根本差别，后面每个策略的优缺点都从这里来：

- **24/7 不停盘**：没有开盘收盘、没有周末休市。所谓"日线"只是人为切
  的 24 小时窗口（通常按 UTC 0 点），周末照样能暴跌 20%。本引擎用
  365 天年化（股市是 252），信号收盘产生、下一根开盘成交——但加密
  的"下一根开盘"紧挨着上一根收盘，跳空比股市少，**盘中插针**却多得
  多：日线回测看不见一根 K 线内部先跌 30% 再拉回的过程，止损在真实
  市场可能已被扫掉，回测里却毫发无损。
- **波动大一个量级**：BTC 年化波动常见 50%–80%，小币更高。均线、
  RSI、布林带这些为股市设计的指标，在加密里触发频率和极端程度完全
  不同——RSI 跌破 30 在股市是大事，在加密熊市可以连续几个月趴在
  30 以下。
- **回撤深且久**：主流币历史最大回撤 70%–85% 是常态量级，山寨币
  归零不稀奇。任何"满仓扛过去"的策略，先问自己能不能看着账户腰斩
  再腰斩而不动手。下面的演示表里买入持有回撤 -72%、趋势过滤 -24%，
  这个差距比收益差距重要得多。

每个策略输出的都是**目标仓位权重（0 到 1）**：1 = 满仓现货，
0 = 全现金，中间值 = 部分仓位。没有负权重（不做空），没有大于 1
（不加杠杆），引擎层面硬性钳制，改参数也改不出来。

### 1. `buy_hold` 买入持有（基准）

- **原理**：相信长期上涨，就一直拿着，不择时。
- **本库规则**：从第一根 K 线起权重恒为 1，无参数。
- **适用行情**：长期牛市、且标的最终活下来并创新高时，它几乎打败
  一切择时策略——因为择时必然错过一部分涨幅、还要付手续费。
- **缺点/失效**：熊市全程满仓吃回撤，-70% 是真实量级；买在周期
  顶部可能套牢数年；标的若归零（交易所暴雷、项目死亡），回测 CSV
  里根本不会有它的尸体——幸存者偏差就是这么来的。它是**基准**，
  不是推荐：任何聪明策略先要回答"扣完费后凭什么比它强、回撤凭
  什么比它小"。

### 2. `sma_cross` 双均线交叉（默认 fast=20, slow=50）

- **原理**：短期平均价站上长期平均价，说明近期买盘占优，顺势持有。
- **本库规则**：20 日简单均线 > 50 日均线时权重 1，否则 0。
- **适用行情**：持续数月的大趋势（牛市主升段、熊市主跌段的空仓
  躲避）。
- **缺点/失效**：震荡市反复交叉、反复挨打（whipsaw），每次切换都
  付手续费+滑点；信号天生滞后——顶部跌了一大截才死叉离场，底部
  涨了一大截才金叉进场。加密波动大，20/50 在横盘期交叉频率远高
  于股市，演示数据里它的回撤仍有 -61.58%，说明"有均线保护"远不
  等于"回撤小"。

### 3. `ema_cross` EMA 交叉（默认 fast=12, slow=26）

- **原理**：同双均线，但指数加权让近期价格权重更大，反应更快。
- **本库规则**：12 日 EMA > 26 日 EMA 时权重 1，否则 0。
- **适用行情**：趋势启动快、节奏快的行情；加密的拉升往往以天计，
  EMA 比 SMA 更早跟上。
- **缺点/失效**：快是双刃剑——假突破、插针后的快速反转都会触发
  无效切换，交易次数和费用明显多于 SMA 版（演示里 12 笔 vs 8 笔，
  费用 461 vs 217）。参数 12/26 源自 MACD 的经典设置，不是为加密
  优化过的；用 `sweep` 扫参数时谨防过拟合（见下文走步验证）。

### 4. `trend_200` 200 日趋势过滤（默认 period=200, buffer=0）

- **原理**：价格在 200 日均线之上才持有，之下全现金。绝大多数灾难
  性回撤发生在 200 日线下方，先躲开再说。
- **本库规则**：收盘价 > 200 日 SMA 时权重 1，否则 0；可选
  `buffer` 滞回带（如 0.02 = 跌破均线 2% 才离场、站上 2% 才进场）
  减少贴线震荡时的反复切换。前 200 根 K 线是预热期，权重为 0。
- **适用行情**：长熊市躲避、长牛市持有；它是"回撤控制"策略，
  不是"收益最大化"策略。
- **缺点/失效**：V 型反转时进场很晚，吃不到底部一大段；价格在
  200 日线附近横盘数月时会反复进出。演示里它收益约 0、回撤只有
  -24.21%——这正是它的设计目标：**用收益换生存**。数据不足
  200 根时它永远空仓，短 CSV 上跑它没有意义。

### 5. `rsi_reversion` RSI 均值回归（默认 period=14, buy_below=30, sell_above=55, trend_period=0）

- **原理**：跌得太急（RSI 超卖）往往有反弹，买超卖、卖回中性。
- **本库规则**：14 日 RSI < 30 进场满仓，RSI > 55 离场；可选
  `trend_period`（如设 200）加趋势守卫：价格在该均线下方时不抄底。
- **适用行情**：牛市中的急跌回调、宽幅震荡市。
- **缺点/失效**：**加密熊市里 RSI 可以长期超卖**，30 以下抄底、
  20 再抄、10 还在跌——"接飞刀"是这个策略在加密里的头号死法，
  这正是 `trend_period` 守卫存在的原因（默认关闭，自己决定）。
  另外它满仓进出、不分批，一次抄在半山腰就是全仓套牢。

### 6. `macd_trend` MACD 趋势（默认 fast=12, slow=26, signal=9, require_positive=0）

- **原理**：MACD 线（快慢 EMA 之差）站上其信号线，说明动量转强。
- **本库规则**：MACD 线 > 信号线时权重 1，否则 0；可选
  `require_positive=1` 额外要求 MACD > 0（只在多头格局里进场，
  交易更少、进场更晚、熊市假信号更少）。
- **适用行情**：趋势市，尤其动量加速段。
- **缺点/失效**：本质仍是均线家族，震荡市同样反复打脸；MACD 数值
  随价格量级放大，跨币种不可直接比较（本库只用它与信号线的相对
  位置，不用绝对值，这一点是安全的）。演示里它交易 28 笔为全场
  最多、费用最高——频繁切换的成本要盯着 `fees` 列看。

### 7. `bollinger_reversion` 布林带回归（默认 period=20, num_std=2.0）

- **原理**：价格跌破"均值 − 2 倍标准差"属于统计上的极端偏离，
  赌它回归均值。
- **本库规则**：收盘价 < 下轨进场满仓，收盘价回到中轨（20 日均线）
  离场。
- **适用行情**：震荡市、波动率自适应的抄底（带宽随波动自动放宽，
  不像固定百分比跌幅那样在高波动期天天触发）。
- **缺点/失效**：趋势性暴跌中价格可以"沿着下轨一路走"（walking
  the band），每根 K 线都在下轨外，均值回归迟迟不来；演示里它是
  表现最差之一（-16.19%）。它和 RSI 回归是同类风险：**逆势策略
  在加密单边行情里亏得最惨**，区别只是触发条件不同。

### 8. `momentum` 时间序列动量（默认 lookback=90, threshold=0）

- **原理**：过去 90 天涨的，倾向于继续涨；跌的，倾向于继续跌。
- **本库规则**：90 根 K 线 trailing 收益 > 0（`threshold` 可调）
  时权重 1，否则 0。
- **适用行情**：加密动量效应出了名的强，牛市里它能全程在车上；
  熊市里自动空仓。
- **缺点/失效**：动量崩溃（momentum crash）——趋势在高位突然反转
  时，它要等 90 天窗口的收益转负才离场，回吐一大段；90 天是长
  窗口，短周期行情完全跟不上。它和 `trend_200` 都是"慢"策略，
  慢的代价是顶部回吐，好处是假信号少。

### 9. `donchian` 唐奇安突破（默认 entry=55, exit=20）

- **原理**：海龟交易法则的做多版：突破 55 日新高说明趋势确立，
  跟；跌破 20 日新低说明趋势坏了，走。
- **本库规则**：收盘价 > 此前 55 根 K 线最高价进场，收盘价 <
  此前 20 根最低价离场（通道用严格在今天之前的 K 线，避免
  "自己突破自己"的未来函数）。
- **适用行情**：大趋势的启动与延续；胜率低、盈亏比高是它的常态
  （演示胜率 17%）。
- **缺点/失效**：震荡市假突破连环套：追高买入、跌破离场、再追高；
  加密假突破（插针拉过前高再砸回）尤其多，日线收盘确认能过滤
  一部分但过滤不完。演示里它 -19.10% 垫底——合成数据里趋势不够
  "干净"时突破策略就是这样，真实数据换个区间排名可能完全不同。

### 10. `grid_dip` 网格抄底·简化版（默认 lookback=90, step_pct=0.10, steps=4, exit_pct=0.02）

- **原理**：越跌越买、分批摊低成本；涨回高点附近清仓重置。
- **本库规则**：以 90 日滚动高点为锚，回撤每加深 10% 加一档仓位，
  共 4 档（回撤 10%–20% 仓位 25%，20%–30% 仓位 50%，30%–40%
  仓位 75%，40% 以上满仓）；回撤收窄到 2% 以内权重归零。
  **注意**：这是日线再平衡的近似，**不是**挂单网格机器人——没有
  限价单队列、没有盘中成交模拟。
- **适用行情**：宽幅震荡、跌下去能涨回来的市场；胜率通常很高
  （演示 91%）。
- **缺点/失效**：胜率高不等于赚钱——演示里 91% 胜率仍然亏
  -8.93%。死法很典型：单边熊市里档位越加越满，**在真正的底部
  之前就已满仓**，之后只能全程陪跌；标的若不回高点（如周期结束、
  项目衰落），网格永远不重置、资金长期被套。网格赚的是震荡的钱，
  亏的是趋势的钱。

### 11. `dca` 定投建仓（权重版，默认 interval=30, slices=12）

- **原理**：不择时，把建仓摊到时间里，用纪律对冲入场时点运气。
- **本库规则**：每 30 根 K 线加 1/12 仓位，约一年建满后一直持有。
  这是"权重版"定投（在标准引擎里建仓到目标仓位）；**现金流版**
  定投（每期投入固定金额的新钱）用 `python3 main.py dca` 子命令，
  它单独统计总投入、平均成本，并和"同等总金额第一天一把买入"
  的孪生对照并排展示。
- **适用行情**：长期看好、但不知道底在哪；心理层面最容易执行。
- **缺点/失效**：上涨市里必然跑输一把买入（钱还没投完价格已涨）；
  它不控制回撤——建满之后和买入持有一样全程吃熊市。定投是行为
  保险，不是收益魔法，`dca` 子命令会把"保险费"算给你看。

### 12. `fear_greed` 恐惧贪婪代理（默认 period=14, fear=25, greed=75）

- **原理**：别人恐惧时贪婪、别人贪婪时恐惧——用仓位表达情绪逆向。
- **本库规则**：真实恐惧贪婪指数混了波动率、社交数据、调查问卷，
  OHLCV CSV 里没有这些，所以本库用 14 日 RSI 做**代理**：RSI ≤ 25
  （极度恐惧）满仓，RSI ≥ 75（极度贪婪）空仓，中间线性缩放。
- **适用行情**：情绪周期明显的市场；仓位渐变而非全进全出，切换
  成本比二值策略平滑。
- **缺点/失效**：RSI 不是"别人"，它只是价格涨跌速度的函数——
  牛市主升段 RSI 可以长期停在 75 上方，策略会过早空仓、眼睁睁
  看着涨；熊市里 RSI 长期低位，策略长期重仓陪跌。名字叫"代理"
  就是提醒你：别把代理指标当成真实情绪数据。

### 13. `vol_target` 波动率目标（默认 trend_period=100, vol_period=30, target_vol=0.60）

- **原理**：市场越狂躁仓位越小，市场越平静仓位越大，让组合波动
  维持在目标水平附近——这是风险管理叠加层，不是选时信号。
- **本库规则**：价格在 100 日均线上方才持有，仓位 =
  `clamp(0.60 / 近 30 日年化已实现波动率)`；均线下方直接空仓。
  目标年化波动 60% 大致是 BTC 的常态量级（股市的 60% 是末日，
  加密的 60% 是日常，这也是参数不能从股市照抄的原因）。
- **适用行情**：波动率剧烈变化的阶段——暴跌初期波动飙升，它自动
  降仓；平静上涨期它自动满仓。
- **缺点/失效**：波动率是滞后指标，暴跌第一天仓位还是满的；
  高波动横盘期仓位被压得很小，反弹也吃不满；频繁调仓产生费用
  （靠引擎的再平衡带 `rebalance_band` 抑制小幅调仓）。它管的是
  "下注大小"，不管"方向对不对"，方向仍由 100 日趋势决定。

### 怎么读这 13 个策略的对比

- **趋势家族**（双均线/EMA/MACD/动量/唐奇安/200 日过滤）：赚趋势
  的钱，亏震荡的钱。区别在速度：EMA/MACD 快而吵，200 日/90 日
  动量慢而稳。
- **回归家族**（RSI/布林/恐惧贪婪代理）：赚震荡和急跌反弹的钱，
  亏单边趋势的钱。加密单边行情的幅度远超股市，这类策略的尾部
  风险被放大，趋势守卫（`trend_period`）值得认真考虑。
- **分批家族**（网格/定投）：赚纪律和时间的钱，不预测方向；共同
  软肋是建满之后对熊市毫无防御。
- **风险叠加**（波动率目标）：不预测，只调仓位大小，可以和任何
  方向判断叠加理解。

参数调优的警告写在前面：`sweep` 扫出来的最优参数大概率是过拟合。
本库演示里样本内 Sharpe 3.96 的参数，`walkforward` 样本外变成
-0.95。**先看回撤、再看收益，先看样本外、再看样本内**——顺序
反了，回测就是自欺欺人。

## 沙盒隔离：三个仓库为什么必须隔开

这个仓库和另外两个是同一套研究体系的三个**独立沙盒**，刻意互不
相通：

| 沙盒 | 仓库 | 管什么 | 明确不管什么 |
|---|---|---|---|
| 美股量化 | `us-stock-quant-backtest` | 美股策略回测/模拟 | 不碰加密资产、不下真实单 |
| 数字货币量化 | `crypto-quant-backtest-`（本仓库） | 加密现货策略回测 | 无杠杆、无合约、无实盘下单代码 |
| 节点工具 | `vps-node-toolkit` | 自有 VPS 节点/代理配置工具 | 不跑交易、不存交易所密钥 |

### 为什么隔开

1. **密钥风险面不同**。节点工具天生要接触服务器地址、订阅链接、
   代理配置；量化仓库要接触行情数据。把交易所 API key 放进任何
   一个公开仓库的目录里，都是把"能动钱的东西"和"要分享的代码"
   放在一起。公开仓库意味着任何人可读——密钥一旦提交进 git 历史，
   就算下一秒删掉，也已经被克隆走了，**必须按已泄露处理、立即
   作废重发**。
2. **网络身份不能串**。用节点/代理的出口 IP 去访问交易所账户，
   会触发交易所的风控（异地登录、IP 频繁变动、机房 IP 段），
   轻则二次验证、限制提现，重则冻结账户审查；若出口落在交易所
   不服务的地区，还可能被判定为规避地区限制，违反服务条款、
   危及账户本身。节点是上网工具，不是交易通道。
3. **资金与账目不能混**。美股资金、加密资金、经营资金是不同主体、
   不同税务口径、不同风险等级的钱。回测里混在一起算收益，会让
   每个策略的风险都看不清；真实账户里混在一起，出了问题分不清
   是哪笔决策亏的钱，也说不清资金来源。
4. **故障域隔离**。节点工具改配置改崩了，最多上不了网；量化脚本
   写错了，最多回测数字难看。如果它们共用目录、共用环境变量、
   共用一台机器上的同一套凭据，一个沙盒的事故就会蔓延成另一个
   沙盒的事故——比如节点脚本误读了量化目录里的 `.env`，或量化
   脚本把带密钥的配置同步去了公开仓库。

### 怎么隔开（本仓库的实际做法）

- **独立仓库、独立目录**：三个项目各一个 GitHub 仓库、本地各一个
  目录，不共用代码文件、不互相 import。哲学相同，代码不共享——
  共享代码就意味着改一处动三处，隔离名存实亡。
- **本仓库根本不需要密钥**：没有 API key、没有联网请求、没有
  实盘下单代码（全文可查：只有读 CSV 和算账）。这是最强的隔离——
  不存在的东西不会泄露。任何"给这个仓库加上自动下单"的改动，
  都应该先被拒绝，或至少另开仓库、另做审查。
- **数据隔离**：行情 CSV 放在本地 `data/` 目录，`.gitignore` 已
  排除 `data/`、`.env`、`*.key`、交易导出文件。从交易所导出的
  账户流水、持仓截图、带账户信息的 CSV **永远不进仓库**；仓库里
  只有明确标注的合成演示数据 `examples/demo.csv`。
- **现货只做多、无杠杆无合约**：仓位权重被引擎钳制在 [0, 1]，
  没有做空、保证金、永续合约、资金费率的任何代码路径。回测沙盒
  和真实账户之间隔着一层"根本没有下单功能"——想实盘，必须由人
  在沙盒之外、看着回测结果、自己做决定、自己动手。
- **模拟与真实隔离**：回测的初始资金、成交价、手续费都是模型
  假设（默认 10 bps 手续费 + 5 bps 滑点），不是真实账户的镜像。
  回测赚钱不等于实盘赚钱，中间隔着滑点、深度、交易所故障、
  提现冻结和你自己的手抖——诚实声明一节逐条列了未建模项。
- **将来若真要接 API**（本仓库不提供、也不鼓励）：密钥只放本地
  环境变量或密钥管理器，永不进 git；用只读权限、关提现权限、
  绑 IP 白名单；加密、美股、节点三套凭据互不复用，一套泄露只
  影响一个沙盒。

### 串了会怎样（真实后果清单）

- **密钥进公开仓库** → 机器人分钟级扫描到，账户被盗刷/被拿去
  拉盘出货；有提现权限的 key 等于把钱直接送人。
- **用节点代理登录/交易交易所** → 风控冻结、限制提现、要求
  补充材料审查；地区规避判定可能导致账户关闭，资金取出都成
  问题。
- **美股与加密资金混账** → 收益归因失真、税务申报说不清、一个
  市场的爆仓拖垮另一个市场的仓位（心理上先崩，账面上后崩）。
- **回测脚本与实盘共用代码路径** → 一次参数实验、一个 bug，
  就可能变成真实订单。这就是本仓库"没有下单代码"的原因：
  不是功能没做完，是**故意不做**。
- **节点配置与交易凭据同目录同步** → 分享节点工具时顺手把
  交易所密钥一起公开，泄露面从"一个仓库"变成"所有克隆者"。

一句话：**节点管上网，美股管美股，加密管加密；密钥不进仓库，
代理不跑交易，资金不混账，模拟不碰真实账户。** 隔离的成本是
多维护两个仓库，隔离的收益是任何一个沙盒出事，另外两个毫发
无损。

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
and fundamental value strategies on one honest engine. And
**vps-node-toolkit** for self-hosted node/proxy tooling. Three
sandboxes, deliberately isolated — see 沙盒隔离 above: keys never enter
a repo, proxies never carry trades, funds never mix.

---

*Built for simulation-first, value-minded, leverage-free research.
Star it if the drawdown column saved you from a strategy you were
about to fund. Fork it, feed it real data, and let the walk-forward
hurt your feelings before the market does.*

## 前向模拟盘（2026-12-21起，当下数据每日记账）

回测排行榜是历史参考；真正看 $100 能挣多少，跑前向账户：

```bash
python3 forward_paper.py
```

前10策略每策略独立 $100 账户（等分市值前10币，每币$10），
2026-12-21 设立。已完成日线（UTC）收盘算信号并锁定进
`paper_state.json`，下一根日线开盘成交（手续费10bps+滑点5bps），
`paper_ledger.csv` 每日记净值、`paper_trades.csv` 记逐笔成交、
`reports/forward-日期.md` 出日报（含当下标记价与明日目标仓位）。
前向满20个交易日后净值最高者自动成为主力策略，挑战者高出2%
才切换。纯模拟，不下真单。
