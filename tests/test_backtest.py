import numpy as np
import pytest

from backtesting.backtest import Backtester, LOOKBACK_PERIODS, PREDICTION_HORIZON
from broker.strategies.profit_gate_strategy import ProfitGateStrategy


def _candles(closes):
    candles = np.zeros((len(closes), 6), dtype=float)
    candles[:, 0] = np.arange(len(closes))
    candles[:, 1:5] = np.asarray(closes)[:, None]
    candles[:, 5] = 1.0
    return candles


def test_simulated_prediction_does_not_depend_on_future_candles():
    history = np.linspace(100.0, 120.0, LOOKBACK_PERIODS)
    first = np.concatenate([history, np.full(PREDICTION_HORIZON, 110.0)])
    second = np.concatenate([history, [1000.0, 10.0, 500.0, 1.0]])
    backtester = Backtester()

    first_prediction = backtester.simulate_prediction(_candles(first))
    second_prediction = backtester.simulate_prediction(_candles(second))

    assert first_prediction == second_prediction
    assert first_prediction[0] > 0


def test_backtest_records_trades_after_fees_and_exit_conditions(monkeypatch):
    strategy = ProfitGateStrategy(
        profit_gate_threshold=0.01,
        min_profit_target=0.01,
        max_loss_cutoff=-0.5,
        portfolio_drawdown_limit=-0.9,
        position_size_limit=10.0,
        max_positions=1,
    )
    monkeypatch.setattr(strategy, "_maybe_reload_settings", lambda: None)
    backtester = Backtester(strategy)
    backtester.simulate_prediction = lambda _: (0.02, 0.8)
    prices = [100.0] * LOOKBACK_PERIODS + [100.0, 110.0, 110.0, 110.0, 110.0, 110.0]

    results = backtester.run_backtest('BTC/EUR', _candles(prices))

    assert results.trades
    assert results.trades[0]['pnl'] == pytest.approx(0.9454)
    assert not backtester.position_manager.get_all_positions()
