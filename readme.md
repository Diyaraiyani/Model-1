# Runway

**Runway** is a stochastic personal cash-flow and ruin-risk simulator designed to help students, freelancers, and early-career earners stress-test their budgets against spending volatility and unexpected expenses.

Instead of relying on static monthly averages, Runway runs thousands of vectorized Monte Carlo simulations to quantify **zero-balance ruin probability**, visualize **percentile cash-flow trajectories**, and calculate the exact **95% safety buffer** needed to absorb financial shocks.

---

## Key Features

* **Vectorized Monte Carlo Engine (`NumPy`):** Simulates up to 10,000 multi-month cash-flow trajectories in ~125 ms using 2D matrix operations and thread-safe random generators (`np.random.default_rng`).
* **Quant-Inspired Risk Metrics:**
  * **Survival Odds & Ruin Probability:** Probability that the account balance stays above ₹0 across every month in the horizon.
  * **95% Recommended Safety Buffer:** Minimum starting cushion required to keep ruin probability at or below 5%.
  * **Percentile Fan Chart ($P_{10}, P_{50}, P_{90}$):** Visualizes worst-case, median, and best-case balance trajectories over time.
* **Live "What-If" Sensitivity Lab (`POST /api/compare`):** Adjust sliders for cutting variable expenses, adding side income, or boosting starting savings to overlay an adjusted trajectory against the baseline in real time.
* **One-Click Personas (`GET /api/presets`):** Pre-configured financial profiles (*Hostel Student*, *Summer Tech Intern*, *Student Freelancer*, and *College Club Fest Budget*) for immediate exploration.
* **Validated REST API (`FastAPI` + `Pydantic`):** Strictly typed request/response contracts with auto-generated OpenAPI/Swagger documentation at `/docs`.

---

## Mathematical Model

For each simulated path $i \in \{1, \dots, N\}$ and month $t \in \{1, \dots, T\}$, the cash balance $B_{i,t}$ evolves as:

$$B_{i,t} = B_{i,t-1} + I - F - V_{i,t} - S_{i,t}$$

Where:
* **$B_0$:** Starting cash cushion.
* **$I$:** Fixed monthly income (allowance, stipend, or salary).
* **$F$:** Fixed monthly obligations (rent, hostel/mess fees, subscriptions).
* **$V_{i,t} \sim \max\left(0, \mathcal{N}(\mu_v, \sigma_v^2)\right)$:** Variable discretionary spending drawn from a normal distribution and floored at zero.
* **$S_{i,t} = X_{i,t} \cdot M_{i,t}$:** Stochastic "life shock" expenses (medical bills, device repairs, emergency travel), where $X_{i,t} \sim \text{Bernoulli}(p)$ governs shock occurrence and $M_{i,t} \sim \text{Uniform}(s_{\min}, s_{\max})$ governs shock severity.

### Risk Metrics
1. **Ruin Probability:**
   $$P(\text{Ruin}) = \frac{1}{N} \sum_{i=1}^{N} \mathbb{1}\left(\min_{1 \le t \le T} B_{i,t} < 0\right)$$
2. **95% Safety Buffer:** Computed from the 95th percentile of each path's deepest cumulative cash drawdown $D_i = \min_{1 \le t \le T}(B_{i,t} - B_0)$.

---

## Tech Stack

* **Simulation & Math:** Python 3.12, NumPy
* **Backend API:** FastAPI, Uvicorn, Pydantic v2
* **Frontend & Visualization:** HTML5, CSS3, Vanilla JavaScript, Plotly.js
* **Testing:** pytest, FastAPI TestClient (`httpx`)

---

## Project Structure

```text
runway/
├── app/
│   ├── __init__.py
│   ├── engine.py          # Vectorized NumPy Monte Carlo simulation engine
│   ├── schemas.py         # Pydantic request/response models & validators
│   ├── presets.py         # Built-in financial personas
│   └── main.py            # FastAPI routes & static file serving
├── static/
│   ├── index.html         # Dashboard layout
│   ├── styles.css         # Responsive glassmorphic UI styles
│   └── app.js             # API integration, debounced sliders & Plotly charts
├── tests/
│   ├── test_engine.py     # Mathematical edge-case & runtime benchmark tests
│   └── test_api.py        # FastAPI endpoint & validation tests
├── pytest.ini
└── requirements.txt
```

---

## Local Setup & Usage

1. **Navigate to the project directory and create a virtual environment:**
   ```bash
   cd runway
   python -m venv venv
   ```

2. **Activate the virtual environment:**
   * **Windows (Git Bash):**
     ```bash
     source venv/Scripts/activate
     ```
   * **macOS / Linux:**
     ```bash
     source venv/bin/activate
     ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the automated test suite:**
   ```bash
   pytest -v
   ```

5. **Start the FastAPI server:**
   ```bash
   uvicorn app.main:app --reload
   ```

6. **Open the application:**
   * **Interactive Dashboard:** `http://127.0.0.1:8000/`
   * **Swagger API Docs:** `http://127.0.0.1:8000/docs`

---

## API Reference

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Service health check |
| `GET` | `/api/presets` | Returns built-in financial persona configurations |
| `POST` | `/api/simulate` | Runs a Monte Carlo simulation and returns trajectories, risk metrics, and histogram samples |
| `POST` | `/api/compare` | Runs baseline and adjusted scenarios side by side and returns improvement deltas |

---

## Author

Built by **Diya Raiyani**