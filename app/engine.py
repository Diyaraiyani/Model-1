from dataclasses import dataclass
import time
import numpy as np


@dataclass
class SimulationParams:
    starting_balance: float
    monthly_income: float
    fixed_expenses: float
    variable_expense_mean: float
    variable_expense_std: float
    shock_probability: float = 0.15      # 15% chance per month
    shock_min_cost: float = 1500.0       # Minimum shock in INR
    shock_max_cost: float = 5000.0       # Maximum shock in INR
    months: int = 12
    n_simulations: int = 5000
    seed: int | None = None


def run_monte_carlo(params: SimulationParams) -> dict:
    """
    Runs a vectorized Monte Carlo cash-flow simulation and returns
    fan-chart trajectories, ruin probability, and safety buffer metrics.
    """
    start_time = time.perf_counter()
    rng = np.random.default_rng(params.seed)

    n = params.n_simulations
    t = params.months

    # 1. Generate variable monthly expenses: shape (n, t), clipped at 0
    variable_expenses = np.clip(
        rng.normal(
            loc=params.variable_expense_mean,
            scale=params.variable_expense_std,
            size=(n, t),
        ),
        a_min=0.0,
        a_max=None,
    )

    # 2. Generate random life shocks: Bernoulli trigger * Uniform cost
    shock_occurs = rng.binomial(n=1, p=params.shock_probability, size=(n, t))
    shock_costs = rng.uniform(
        low=params.shock_min_cost,
        high=params.shock_max_cost,
        size=(n, t),
    )
    shocks = shock_occurs * shock_costs

    # 3. Compute monthly net cash flow matrix: shape (n, t)
    net_monthly_flow = (
        params.monthly_income
        - params.fixed_expenses
        - variable_expenses
        - shocks
    )

    # 4. Build cumulative cash-flow matrix starting at Month 0 = 0.0
    # Shape becomes (n, t + 1)
    zeros = np.zeros((n, 1))
    cumulative_flow = np.hstack([zeros, np.cumsum(net_monthly_flow, axis=1)])
    balances = params.starting_balance + cumulative_flow

    # 5. Compute Quant Risk Metrics
    # Ruin: Did the balance dip below 0 at ANY month along the path?
    min_balances_per_path = np.min(balances, axis=1)
    ruin_probability = float(np.mean(min_balances_per_path < 0.0))

    # Recommended starting buffer to keep ruin risk <= 5%
    deepest_dips = np.min(cumulative_flow, axis=1)  # <= 0
    required_buffer_95 = float(max(0.0, np.percentile(-deepest_dips, 95)))

    # Percentile trajectories for the fan chart (Month 0 to Month T)
    p10 = np.percentile(balances, 10, axis=0)
    p50 = np.percentile(balances, 50, axis=0)
    p90 = np.percentile(balances, 90, axis=0)

    # Final month balances for the outcome histogram
    final_balances = balances[:, -1]

    elapsed_ms = (time.perf_counter() - start_time) * 1000

    return {
        "months": list(range(t + 1)),
        "p10_trajectory": np.round(p10, 2).tolist(),
        "p50_trajectory": np.round(p50, 2).tolist(),
        "p90_trajectory": np.round(p90, 2).tolist(),
        "ruin_probability": round(ruin_probability, 4),
        "survival_odds_pct": round((1.0 - ruin_probability) * 100, 1),
        "median_final_balance": round(float(np.median(final_balances)), 2),
        "recommended_safety_buffer": round(required_buffer_95, 2),
        "final_balance_sample": np.round(final_balances[:500], 2).tolist(),
        "runtime_ms": round(elapsed_ms, 2),
    }


if __name__ == "__main__":
    # Quick smoke test: Hostel Student Persona
    sample = SimulationParams(
        starting_balance=6000,
        monthly_income=10000,
        fixed_expenses=5500,
        variable_expense_mean=3800,
        variable_expense_std=900,
        shock_probability=0.15,
        shock_min_cost=1500,
        shock_max_cost=4500,
        months=12,
        n_simulations=10000,
        seed=42,
    )
    result = run_monte_carlo(sample)
    print(f"Simulated {sample.n_simulations} paths in {result['runtime_ms']} ms")
    print(f"Survival Odds: {result['survival_odds_pct']}% (Ruin Risk: {result['ruin_probability']*100:.1f}%)")
    print(f"Median Year-End Balance: ₹{result['median_final_balance']:,.2f}")
    print(f"Recommended Safety Buffer (95% safe): ₹{result['recommended_safety_buffer']:,.2f}")