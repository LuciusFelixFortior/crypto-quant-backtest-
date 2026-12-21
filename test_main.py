#!/usr/bin/env python3
"""Tests for crypto-quant-backtest. Run: python3 -m unittest -v"""
import csv
import json
import math
import tempfile
import unittest
from pathlib import Path

import main
from main import Bar


def bars_from_closes(closes, start="2024-01-01"):
    from datetime import date, timedelta
    y, m, d = map(int, start.split("-"))
    day = date(y, m, d)
    out, prev = [], closes[0]
    for c in closes:
        out.append(Bar(day.isoformat(), prev, max(prev, c) * 1.001,
                       min(prev, c) * 0.999, c, 1000.0))
        prev = c
        day += timedelta(days=1)
    return out


def write_csv(text):
    fh = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False,
                                     encoding="utf-8")
    fh.write(text)
    fh.close()
    return fh.name


class TestTimestampsAndCsv(unittest.TestCase):
    def test_iso_date(self):
        self.assertEqual(main.parse_timestamp("2024-01-15"), "2024-01-15")

    def test_ms_epoch_binance(self):
        # 2024-01-01T00:00:00Z in milliseconds
        self.assertEqual(main.parse_timestamp("1704067200000"), "2024-01-01")

    def test_seconds_epoch(self):
        self.assertEqual(main.parse_timestamp("1704067200"), "2024-01-01")

    def test_yyyymmdd(self):
        self.assertEqual(main.parse_timestamp("20240115"), "2024-01-15")

    def test_bad_timestamp_raises(self):
        with self.assertRaises(ValueError):
            main.parse_timestamp("not-a-date")

    def test_plain_csv(self):
        path = write_csv("date,open,high,low,close,volume\n"
                         "2024-01-01,100,110,90,105,10\n"
                         "2024-01-02,105,115,100,112,12\n")
        bars = main.load_csv(path)
        self.assertEqual(len(bars), 2)
        self.assertEqual(bars[1].close, 112.0)

    def test_binance_header_ms(self):
        path = write_csv(
            "Open time,Open,High,Low,Close,Volume,Close time\n"
            "1704067200000,100,110,90,105,10,1704153599999\n"
            "1704153600000,105,115,100,112,12,1704239999999\n")
        bars = main.load_csv(path)
        self.assertEqual(bars[0].date, "2024-01-01")
        self.assertEqual(bars[0].close, 105.0)

    def test_kraken_header(self):
        path = write_csv(
            "time,open,high,low,close,vwap,volume,count\n"
            "1704067200,100,110,90,105,102,10,50\n"
            "1704153600,105,115,100,112,108,12,60\n")
        bars = main.load_csv(path)
        self.assertEqual(bars[1].close, 112.0)
        self.assertEqual(bars[1].volume, 12.0)

    def test_coinbase_column_order(self):
        # Coinbase/ccxt: timestamp,low,high,open,close,volume
        path = write_csv(
            "timestamp,low,high,open,close,volume\n"
            "2024-01-01,90,110,100,105,10\n"
            "2024-01-02,100,115,105,112,12\n")
        bars = main.load_csv(path)
        self.assertEqual((bars[0].open, bars[0].low, bars[0].high),
                         (100.0, 90.0, 110.0))

    def test_headerless_binance_klines(self):
        path = write_csv(
            "1704067200000,100,110,90,105,10,1704153599999,0,0,0,0,0\n"
            "1704153600000,105,115,100,112,12,1704239999999,0,0,0,0,0\n")
        bars = main.load_csv(path)
        self.assertEqual(len(bars), 2)
        self.assertEqual(bars[0].date, "2024-01-01")

    def test_unsorted_rows_get_sorted_and_deduped(self):
        path = write_csv("date,open,high,low,close\n"
                         "2024-01-02,105,115,100,112\n"
                         "2024-01-01,100,110,90,105\n"
                         "2024-01-02,105,116,100,113\n")
        bars = main.load_csv(path)
        self.assertEqual([b.date for b in bars],
                         ["2024-01-01", "2024-01-02"])
        self.assertEqual(bars[1].close, 113.0)  # last duplicate wins

    def test_invalid_ohlc_raises(self):
        path = write_csv("date,open,high,low,close\n"
                         "2024-01-01,100,90,110,105\n"
                         "2024-01-02,105,115,100,112\n")
        with self.assertRaises(ValueError):
            main.load_csv(path)

    def test_empty_csv_raises(self):
        with self.assertRaises(ValueError):
            main.load_csv(write_csv(""))


class TestIndicators(unittest.TestCase):
    def test_sma(self):
        out = main.sma([1, 2, 3, 4, 5], 3)
        self.assertEqual(out[:2], [None, None])
        self.assertAlmostEqual(out[2], 2.0)
        self.assertAlmostEqual(out[4], 4.0)

    def test_ema_seeded_and_reacts(self):
        out = main.ema([10.0] * 10 + [20.0] * 10, 5)
        self.assertAlmostEqual(out[4], 10.0)
        self.assertGreater(out[-1], 15.0)
        self.assertLess(out[-1], 20.0)

    def test_rsi_all_gains_is_100(self):
        out = main.rsi([float(i) for i in range(1, 40)], 14)
        self.assertEqual(out[-1], 100.0)

    def test_rsi_all_losses_is_0(self):
        out = main.rsi([float(40 - i) for i in range(40)], 14)
        self.assertAlmostEqual(out[-1], 0.0)

    def test_rsi_flat_is_50(self):
        out = main.rsi([100.0] * 40, 14)
        self.assertEqual(out[-1], 50.0)

    def test_macd_shapes(self):
        values = [100 + i * 0.5 for i in range(80)]
        line, sig, hist = main.macd(values)
        self.assertEqual(len(line), len(sig))
        self.assertIsNotNone(hist[-1])
        self.assertGreater(line[-1], 0)  # steady uptrend

    def test_bollinger_bands_ordered(self):
        values = [100 + (i % 7) for i in range(50)]
        mid, upper, lower = main.bollinger(values, 20, 2.0)
        self.assertLess(lower[-1], mid[-1])
        self.assertLess(mid[-1], upper[-1])

    def test_atr_positive(self):
        bars = bars_from_closes([100 + i for i in range(30)])
        out = main.atr(bars, 14)
        self.assertGreater(out[-1], 0)

    def test_momentum(self):
        out = main.momentum([100.0, 110.0, 121.0], 2)
        self.assertAlmostEqual(out[2], 0.21)

    def test_drawdown_from_peak(self):
        out = main.drawdown_from_peak([100.0, 120.0, 90.0], 3)
        self.assertAlmostEqual(out[2], 0.25)

    def test_indicator_bad_period(self):
        with self.assertRaises(ValueError):
            main.sma([1, 2], 0)


class TestStrategies(unittest.TestCase):
    def setUp(self):
        self.bars = main.generate_synthetic_bars(400, seed=7)

    def test_at_least_ten_strategies(self):
        self.assertGreaterEqual(len(main.STRATEGIES), 10)

    def test_all_weights_in_unit_interval(self):
        for name in main.STRATEGIES:
            weights, _ = main.strategy_weights(name, self.bars)
            self.assertEqual(len(weights), len(self.bars), name)
            self.assertTrue(all(0.0 <= w <= 1.0 for w in weights), name)

    def test_buy_hold_always_full(self):
        weights, _ = main.strategy_weights("buy_hold", self.bars)
        self.assertTrue(all(w == 1.0 for w in weights))

    def test_unknown_strategy_raises(self):
        with self.assertRaises(ValueError):
            main.strategy_weights("short_everything", self.bars)

    def test_unknown_param_raises(self):
        with self.assertRaises(ValueError):
            main.strategy_weights("sma_cross", self.bars, {"nope": 1})

    def test_sma_cross_fast_must_be_smaller(self):
        with self.assertRaises(ValueError):
            main.strategy_weights("sma_cross", self.bars,
                                  {"fast": 50, "slow": 20})

    def test_trend_filter_flat_in_downtrend(self):
        bars = bars_from_closes([200.0 - i * 0.5 for i in range(300)])
        weights, _ = main.strategy_weights("trend_200", bars)
        self.assertEqual(weights[-1], 0.0)

    def test_dca_ramp_reaches_full(self):
        weights, _ = main.strategy_weights(
            "dca", self.bars, {"interval": 10, "slices": 5})
        self.assertEqual(weights[-1], 1.0)
        self.assertLess(weights[0], 1.0)

    def test_fear_greed_extremes(self):
        down = bars_from_closes([200.0 - i for i in range(60)])
        weights, _ = main.strategy_weights("fear_greed", down)
        self.assertEqual(weights[-1], 1.0)  # extreme fear = full weight
        up = bars_from_closes([100.0 + i for i in range(60)])
        weights, _ = main.strategy_weights("fear_greed", up)
        self.assertEqual(weights[-1], 0.0)  # extreme greed = flat

    def test_grid_dip_scales_with_drawdown(self):
        closes = [100.0] * 95 + [85.0, 75.0, 65.0]
        bars = bars_from_closes(closes)
        weights, _ = main.strategy_weights(
            "grid_dip", bars,
            {"lookback": 90, "step_pct": 0.10, "steps": 4})
        self.assertLess(weights[-3], weights[-2])
        self.assertLess(weights[-2], weights[-1])


class TestEngine(unittest.TestCase):
    def test_no_lookahead_next_open_fill(self):
        # Signal on bar 0, price doubles at bar 1 open: buyer pays the
        # doubled price, not bar 0's close.
        bars = [Bar("2024-01-01", 100, 100, 100, 100, 1),
                Bar("2024-01-02", 200, 200, 200, 200, 1),
                Bar("2024-01-03", 200, 200, 200, 200, 1)]
        result = main.run_backtest(bars, [1, 1, 1], fee_bps=0,
                                   slippage_bps=0)
        self.assertAlmostEqual(result.final_equity, 10_000.0, places=2)
        self.assertEqual(result.fills[0].date, "2024-01-02")

    def test_buy_hold_captures_rise(self):
        bars = bars_from_closes([100.0 + i for i in range(50)])
        result = main.backtest_strategy("buy_hold", bars, fee_bps=0,
                                        slippage_bps=0)
        self.assertGreater(result.total_return, 0.4)
        self.assertEqual(result.trade_count, 1)
        self.assertEqual(result.trades[0].exit_reason, "end")

    def test_fees_reduce_equity(self):
        bars = main.generate_synthetic_bars(300, seed=3)
        free = main.backtest_strategy("sma_cross", bars, fee_bps=0,
                                      slippage_bps=0)
        costly = main.backtest_strategy("sma_cross", bars, fee_bps=50,
                                        slippage_bps=50)
        self.assertGreater(free.final_equity, costly.final_equity)
        self.assertGreater(costly.total_fees, 0)

    def test_position_size_caps_exposure(self):
        bars = bars_from_closes([100.0 * (1.01 ** i) for i in range(60)])
        full = main.backtest_strategy("buy_hold", bars, fee_bps=0,
                                      slippage_bps=0)
        half = main.backtest_strategy("buy_hold", bars, fee_bps=0,
                                      slippage_bps=0, position_size=0.5)
        self.assertLess(half.total_return, full.total_return)
        self.assertGreater(half.total_return, 0)

    def test_stop_loss_triggers_and_blocks_reentry(self):
        closes = [100.0, 100.0, 100.0, 80.0, 80.0, 120.0, 120.0]
        bars = bars_from_closes(closes)
        result = main.run_backtest(bars, [1] * len(bars), fee_bps=0,
                                   slippage_bps=0, stop_loss=0.10)
        reasons = [t.exit_reason for t in result.trades]
        self.assertIn("stop_loss", reasons)
        # Blocked from re-buying while target stays 1: only one buy fill.
        buys = [f for f in result.fills if f.side == "buy"]
        self.assertEqual(len(buys), 1)

    def test_take_profit_triggers(self):
        closes = [100.0, 100.0, 130.0, 130.0]
        bars = bars_from_closes(closes)
        result = main.run_backtest(bars, [1] * len(bars), fee_bps=0,
                                   slippage_bps=0, take_profit=0.20)
        self.assertEqual(result.trades[0].exit_reason, "take_profit")
        self.assertGreater(result.trades[0].return_pct, 0.19)

    def test_flat_strategy_never_trades(self):
        bars = main.generate_synthetic_bars(200, seed=5)
        result = main.run_backtest(bars, [0.0] * len(bars))
        self.assertEqual(result.final_equity, 10_000.0)
        self.assertEqual(result.trade_count, 0)
        self.assertEqual(result.max_drawdown, 0.0)

    def test_metrics_sane_on_demo(self):
        bars = main.generate_synthetic_bars()
        result = main.backtest_strategy("buy_hold", bars)
        self.assertLessEqual(result.max_drawdown, 0.0)
        self.assertTrue(result.max_dd_peak_date <=
                        result.max_dd_trough_date)
        self.assertGreaterEqual(result.var_99, result.var_95)
        self.assertGreaterEqual(result.cvar_95, result.var_95 - 1e-9)
        self.assertGreater(result.turnover, 0)
        self.assertGreater(result.exposure_pct, 0.9)

    def test_weights_length_mismatch_raises(self):
        bars = bars_from_closes([100.0, 101.0, 102.0])
        with self.assertRaises(ValueError):
            main.run_backtest(bars, [1.0, 1.0])

    def test_compare_sorted_by_sharpe(self):
        bars = main.generate_synthetic_bars(400, seed=11)
        results = main.compare_strategies(bars)
        sharpes = [r.sharpe for r in results]
        self.assertEqual(sharpes, sorted(sharpes, reverse=True))


class TestMetricsMath(unittest.TestCase):
    def test_max_drawdown(self):
        dd, peak, trough = main.max_drawdown([100, 120, 60, 90])
        self.assertAlmostEqual(dd, -0.5)
        self.assertEqual((peak, trough), (1, 2))

    def test_percentile(self):
        self.assertAlmostEqual(main.percentile([1, 2, 3, 4], 50), 2.5)

    def test_var_cvar_ordering(self):
        rets = [-0.10, -0.05] + [0.01] * 98
        self.assertGreaterEqual(main.conditional_var(rets, 0.95),
                                main.value_at_risk(rets, 0.95))

    def test_sharpe_zero_vol(self):
        self.assertEqual(main.sharpe_ratio([0.0] * 30), 0.0)

    def test_cagr(self):
        # Double in exactly one crypto year (366 bars => 365 steps).
        self.assertAlmostEqual(main.cagr_of(100.0, 200.0, 366), 1.0)


class TestDcaSweepWalkForwardMonteCarlo(unittest.TestCase):
    def setUp(self):
        self.bars = main.generate_synthetic_bars(500, seed=13)

    def test_dca_contributions(self):
        d = main.run_dca(self.bars, amount=100.0, interval=30)
        self.assertEqual(d.contributions, 17)
        self.assertAlmostEqual(d.total_contributed, 1700.0)
        self.assertGreater(d.units, 0)
        self.assertAlmostEqual(d.profit,
                               d.final_value - d.total_contributed)

    def test_dca_flat_price_keeps_value_minus_fees(self):
        bars = bars_from_closes([100.0] * 100)
        d = main.run_dca(bars, amount=100.0, interval=10,
                         fee_bps=0, slippage_bps=0)
        self.assertAlmostEqual(d.final_value, d.total_contributed)

    def test_sweep_sorted_and_complete(self):
        results = main.parameter_sweep(
            self.bars, "sma_cross", {"fast": [5, 10], "slow": [30, 60]})
        self.assertEqual(len(results), 4)
        self.assertGreaterEqual(results[0].sharpe, results[-1].sharpe)

    def test_walk_forward_folds(self):
        folds = main.walk_forward(
            self.bars, "sma_cross", {"fast": [5, 10], "slow": [30, 60]},
            folds=3)
        self.assertEqual(len(folds), 3)
        for f in folds:
            self.assertIn("fast", f.best_params)
            self.assertLess(f.train_end, f.test_start)

    def test_monte_carlo_reproducible(self):
        rets = main.daily_returns_of([b.close for b in self.bars])
        a = main.monte_carlo(rets, runs=100, seed=1)
        b = main.monte_carlo(rets, runs=100, seed=1)
        self.assertEqual(a.median_final, b.median_final)
        self.assertLessEqual(a.p5_final, a.median_final)
        self.assertLessEqual(a.median_final, a.p95_final)
        self.assertTrue(0.0 <= a.prob_loss <= 1.0)

    def test_parse_params_and_grid(self):
        self.assertEqual(main.parse_params(["fast=10", "buffer=0.02"]),
                         {"fast": 10, "buffer": 0.02})
        self.assertEqual(main.parse_grid(["fast=5,10,20"]),
                         {"fast": [5, 10, 20]})


class TestSyntheticAndOutputs(unittest.TestCase):
    def test_synthetic_deterministic(self):
        a = main.generate_synthetic_bars(100, seed=42)
        b = main.generate_synthetic_bars(100, seed=42)
        self.assertEqual(a, b)
        self.assertEqual(len(main.generate_synthetic_bars()), 750)

    def test_synthetic_bars_valid_ohlc(self):
        for bar in main.generate_synthetic_bars(300, seed=9):
            main._validate_bar(bar)

    def test_ascii_chart(self):
        bars = main.generate_synthetic_bars(200, seed=2)
        result = main.backtest_strategy("buy_hold", bars)
        chart = main.ascii_equity_chart(result.equity_curve)
        self.assertIn("*", chart)
        self.assertIn(bars[0].date, chart)

    def test_markdown_and_json_outputs(self):
        bars = main.generate_synthetic_bars(300, seed=4)
        result = main.backtest_strategy("momentum", bars)
        md = main.format_result_markdown(result)
        self.assertIn("Max drawdown", md)
        payload = json.loads(main.dump_json(result.summary_dict()))
        self.assertEqual(payload["strategy"], "momentum")
        table = main.format_compare_markdown(
            main.compare_strategies(bars, ["buy_hold", "momentum"]))
        self.assertIn("| `buy_hold` |", table)

    def test_trades_and_equity_csv_roundtrip(self):
        bars = main.generate_synthetic_bars(300, seed=6)
        result = main.backtest_strategy("ema_cross", bars)
        with tempfile.TemporaryDirectory() as tmp:
            trades_path = Path(tmp) / "trades.csv"
            equity_path = Path(tmp) / "equity.csv"
            main.write_trades_csv(result, trades_path)
            main.write_equity_csv(result, equity_path)
            with trades_path.open() as fh:
                rows = list(csv.reader(fh))
            self.assertEqual(rows[0][0], "entry_date")
            self.assertEqual(len(rows) - 1, result.trade_count)
            with equity_path.open() as fh:
                eq_rows = list(csv.reader(fh))
            self.assertEqual(len(eq_rows) - 1, len(bars))

    def test_cli_demo_and_backtest_exit_zero(self):
        self.assertEqual(main.main(["demo"]), 0)
        self.assertEqual(
            main.main(["backtest", "--strategy", "rsi_reversion"]), 0)
        self.assertEqual(main.main(["dca", "--amount", "50"]), 0)
        self.assertEqual(main.main(["strategies"]), 0)

    def test_cli_bad_csv_returns_2(self):
        self.assertEqual(
            main.main(["compare", "--csv", "/nonexistent/nope.csv"]), 2)


if __name__ == "__main__":
    unittest.main()


class TestTop10(unittest.TestCase):
    def test_top10_rankings(self):
        self.assertEqual(len(main.TOP10_STRATEGIES), 10)
        self.assertEqual(main.TOP10_STRATEGIES[0], "sma_cross")
        self.assertEqual(main.TOP10_STRATEGIES[-1], "fear_greed")
        for name in main.TOP10_STRATEGIES:
            self.assertIn(name, main.STRATEGIES)
        self.assertEqual(len(main.TOP10_COINS), 10)
        self.assertEqual(main.TOP10_COINS[0][0], "BTC")
        self.assertEqual(main.INITIAL_CASH_USD, 100.0)
