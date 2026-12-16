from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "runway-api"}


def test_presets_endpoint():
    response = client.get("/api/presets")
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 3
    assert data[0]["id"] == "hostel_student"


def test_simulate_valid_payload():
    payload = {
        "starting_balance": 6000,
        "monthly_income": 10000,
        "fixed_expenses": 5500,
        "variable_expense_mean": 3800,
        "variable_expense_std": 900,
        "months": 12,
        "n_simulations": 1000,
        "seed": 42,
    }
    response = client.post("/api/simulate", json=payload)
    assert response.status_code == 200
    body = response.json()
    assert len(body["months"]) == 13
    assert "status_badge" in body
    assert 0.0 <= body["ruin_probability"] <= 1.0


def test_simulate_rejects_invalid_shock_bounds():
    payload = {
        "shock_min_cost": 5000,
        "shock_max_cost": 1000,  # Invalid: max < min
    }
    response = client.post("/api/simulate", json=payload)
    assert response.status_code == 422


def test_compare_scenarios_endpoint():
    baseline = {
        "starting_balance": 5000,
        "monthly_income": 10000,
        "fixed_expenses": 5500,
        "variable_expense_mean": 4500,
        "variable_expense_std": 1000,
        "n_simulations": 1000,
        "seed": 7,
    }
    adjusted = {**baseline, "variable_expense_mean": 3200}

    response = client.post(
        "/api/compare", json={"baseline": baseline, "adjusted": adjusted}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["median_balance_delta"] > 0
    assert body["survival_odds_delta_pct"] >= 0