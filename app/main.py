from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.engine import SimulationParams, run_monte_carlo
from app.presets import PRESETS
from app.schemas import (
    CompareRequest,
    CompareResponse,
    PresetPersona,
    SimulationRequest,
    SimulationResponse,
)

app = FastAPI(
    title="Runway API",
    description="Vectorized Monte Carlo personal cash-flow and ruin-risk simulator.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


def _classify_status(survival_odds_pct: float) -> str:
    if survival_odds_pct >= 85.0:
        return "Smooth Landing"
    if survival_odds_pct >= 60.0:
        return "Moderate Turbulence"
    return "High Ruin Risk"


def _execute_simulation(req: SimulationRequest) -> SimulationResponse:
    engine_params = SimulationParams(**req.model_dump())
    raw_result = run_monte_carlo(engine_params)
    raw_result["status_badge"] = _classify_status(raw_result["survival_odds_pct"])
    return SimulationResponse(**raw_result)


@app.get("/", include_in_schema=False)
def root():
    index_file = STATIC_DIR / "index.html"
    if index_file.exists():
        return FileResponse(str(index_file))
    return RedirectResponse(url="/docs")


@app.get("/api/health")
def health_check() -> dict[str, str]:
    return {"status": "ok", "service": "runway-api"}


@app.get("/api/presets", response_model=list[PresetPersona])
def get_presets() -> list[PresetPersona]:
    return PRESETS


@app.post("/api/simulate", response_model=SimulationResponse)
def simulate_cash_flow(request: SimulationRequest) -> SimulationResponse:
    return _execute_simulation(request)


@app.post("/api/compare", response_model=CompareResponse)
def compare_scenarios(request: CompareRequest) -> CompareResponse:
    baseline_res = _execute_simulation(request.baseline)
    adjusted_res = _execute_simulation(request.adjusted)

    return CompareResponse(
        baseline=baseline_res,
        adjusted=adjusted_res,
        survival_odds_delta_pct=round(
            adjusted_res.survival_odds_pct - baseline_res.survival_odds_pct, 1
        ),
        median_balance_delta=round(
            adjusted_res.median_final_balance - baseline_res.median_final_balance, 2
        ),
        safety_buffer_delta=round(
            adjusted_res.recommended_safety_buffer - baseline_res.recommended_safety_buffer, 2
        ),
    )