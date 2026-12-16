import pytest
from app.engine import SimulationParams, run_monte_carlo


def test_deterministic_zero_volatility():
    """With 0 std dev and 0 shock probability, balance must grow linearly."""
    params = SimulationParams(
        starting_balance=1000,
        monthly_income=5000,
        fixed_expenses=3000,
        variable_expense_mean=1000,
        variable_expense_std=0.0,
        shock_probability=0.0,
        months=6,
        n_simulations=100,
        seed=1,
    )
    res = run_monte_carlo(params)
    # Net +1000/month for 6 months -> 1000 + 6000 = 7000
    assert res["median_final_balance"] == 7000.0
    assert res["ruin_probability"] == 0.0
    assert res["p10_trajectory"] == res["p90_trajectory"]


def test_guaranteed_ruin():
    """If expenses strictly exceed income with zero buffer, ruin must be 100%."""
    params = SimulationParams(
        starting_balance=0,
        monthly_income=2000,
        fixed_expenses=3000,
        variable_expense_mean=500,
        variable_expense_std=0.0,
        shock_probability=0.0,
        months=6,
        n_simulations=100,
        seed=1,
    )
    res = run_monte_carlo(params)
    assert res["ruin_probability"] == 1.0
    assert res["survival_odds_pct"] == 0.0


def test_reproducibility_with_seed():
    """Same seed must yield identical trajectories."""
    params = SimulationParams(
        starting_balance=5000,
        monthly_income=8000,
        fixed_expenses=4000,
        variable_expense_mean=3500,
        variable_expense_std=800,
        n_simulations=1000,
        seed=99,
    )
    res1 = run_monte_carlo(params)
    res2 = run_monte_carlo(params)
    assert res1["p50_trajectory"] == res2["p50_trajectory"]
    assert res1["ruin_probability"] == res2["ruin_probability"]


def test_performance_10k_paths():
    """10,000 12-month paths should compute in under 250ms."""
    params = SimulationParams(
        starting_balance=5000,
        monthly_income=10000,
        fixed_expenses=5000,
        variable_expense_mean=4000,
        variable_expense_std=1000,
        months=12,
        n_simulations=10000,
        seed=42,
    )
    res = run_monte_carlo(params)
    assert res["runtime_ms"] < 250.0