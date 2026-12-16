from pydantic import BaseModel, Field, model_validator


class SimulationRequest(BaseModel):
    starting_balance: float = Field(
        default=6000.0, ge=0.0, description="Current savings/cushion in INR"
    )
    monthly_income: float = Field(
        default=10000.0, ge=0.0, description="Monthly allowance, stipend, or salary"
    )
    fixed_expenses: float = Field(
        default=5500.0, ge=0.0, description="Predictable monthly bills (rent, mess, subscriptions)"
    )
    variable_expense_mean: float = Field(
        default=3800.0, ge=0.0, description="Average variable monthly spending (food, travel, outings)"
    )
    variable_expense_std: float = Field(
        default=900.0, ge=0.0, description="Standard deviation of variable spending"
    )
    shock_probability: float = Field(
        default=0.15, ge=0.0, le=1.0, description="Monthly probability (0 to 1) of an unexpected expense"
    )
    shock_min_cost: float = Field(
        default=1500.0, ge=0.0, description="Minimum unexpected shock cost in INR"
    )
    shock_max_cost: float = Field(
        default=4500.0, ge=0.0, description="Maximum unexpected shock cost in INR"
    )
    months: int = Field(
        default=12, ge=1, le=60, description="Simulation horizon in months (1 to 60)"
    )
    n_simulations: int = Field(
        default=5000, ge=100, le=20000, description="Number of Monte Carlo paths"
    )
    seed: int | None = Field(
        default=None, description="Optional random seed for reproducible runs"
    )

    @model_validator(mode="after")
    def validate_shock_bounds(self) -> "SimulationRequest":
        if self.shock_max_cost < self.shock_min_cost:
            raise ValueError("shock_max_cost must be greater than or equal to shock_min_cost")
        return self


class SimulationResponse(BaseModel):
    months: list[int]
    p10_trajectory: list[float]
    p50_trajectory: list[float]
    p90_trajectory: list[float]
    ruin_probability: float
    survival_odds_pct: float
    status_badge: str
    median_final_balance: float
    recommended_safety_buffer: float
    final_balance_sample: list[float]
    runtime_ms: float


class CompareRequest(BaseModel):
    baseline: SimulationRequest
    adjusted: SimulationRequest


class CompareResponse(BaseModel):
    baseline: SimulationResponse
    adjusted: SimulationResponse
    survival_odds_delta_pct: float
    median_balance_delta: float
    safety_buffer_delta: float


class PresetPersona(BaseModel):
    id: str
    name: str
    tagline: str
    params: SimulationRequest