const formatINR = (num) => {
  const sign = num < 0 ? "-" : "";
  return `${sign}₹${Math.abs(Math.round(num)).toLocaleString("en-IN")}`;
};

const formatSignedINR = (num) => {
  const sign = num > 0 ? "+" : num < 0 ? "-" : "";
  return `${sign}₹${Math.abs(Math.round(num)).toLocaleString("en-IN")}`;
};

let debounceTimer = null;

function getBaselinePayload() {
  const lockSeed = document.getElementById("lockSeed").checked;
  return {
    starting_balance: parseFloat(document.getElementById("starting_balance").value) || 0,
    monthly_income: parseFloat(document.getElementById("monthly_income").value) || 0,
    fixed_expenses: parseFloat(document.getElementById("fixed_expenses").value) || 0,
    variable_expense_mean: parseFloat(document.getElementById("variable_expense_mean").value) || 0,
    variable_expense_std: parseFloat(document.getElementById("variable_expense_std").value) || 0,
    shock_probability: (parseFloat(document.getElementById("shock_probability_pct").value) || 0) / 100,
    shock_min_cost: parseFloat(document.getElementById("shock_min_cost").value) || 0,
    shock_max_cost: parseFloat(document.getElementById("shock_max_cost").value) || 0,
    months: parseInt(document.getElementById("months").value, 10) || 12,
    n_simulations: parseInt(document.getElementById("n_simulations").value, 10) || 5000,
    seed: lockSeed ? 42 : null,
  };
}

function getWhatIfModifiers() {
  return {
    cutSpendPct: parseFloat(document.getElementById("cutSpendSlider").value) || 0,
    extraIncome: parseFloat(document.getElementById("extraIncomeSlider").value) || 0,
    extraBuffer: parseFloat(document.getElementById("extraBufferSlider").value) || 0,
  };
}

function isWhatIfActive(mods) {
  return mods.cutSpendPct > 0 || mods.extraIncome > 0 || mods.extraBuffer > 0;
}

function buildAdjustedPayload(baseline, mods) {
  const spendFactor = 1 - mods.cutSpendPct / 100;
  return {
    ...baseline,
    starting_balance: baseline.starting_balance + mods.extraBuffer,
    monthly_income: baseline.monthly_income + mods.extraIncome,
    variable_expense_mean: Math.round(baseline.variable_expense_mean * spendFactor),
    variable_expense_std: Math.round(baseline.variable_expense_std * spendFactor),
  };
}

function applyPresetToForm(preset) {
  const p = preset.params;
  document.getElementById("starting_balance").value = p.starting_balance;
  document.getElementById("monthly_income").value = p.monthly_income;
  document.getElementById("fixed_expenses").value = p.fixed_expenses;
  document.getElementById("variable_expense_mean").value = p.variable_expense_mean;
  document.getElementById("variable_expense_std").value = p.variable_expense_std;
  document.getElementById("shock_probability_pct").value = Math.round(p.shock_probability * 100);
  document.getElementById("shock_min_cost").value = p.shock_min_cost;
  document.getElementById("shock_max_cost").value = p.shock_max_cost;
  document.getElementById("months").value = p.months;
  document.getElementById("n_simulations").value = p.n_simulations;
  document.getElementById("personaTagline").textContent = preset.tagline;
}

function setDeltaBadge(el, value, formattedText, invertGood = false) {
  if (value === null || value === 0) {
    el.classList.add("hidden");
    return;
  }
  const isPositive = invertGood ? value < 0 : value > 0;
  el.textContent = formattedText;
  el.className = `delta-badge ${isPositive ? "positive" : "negative"}`;
}

function updateKPIs(activeSim, comparison = null) {
  document.getElementById("kpiSurvival").textContent = `${activeSim.survival_odds_pct.toFixed(1)}%`;
  document.getElementById("kpiMedian").textContent = formatINR(activeSim.median_final_balance);
  document.getElementById("kpiBuffer").textContent = formatINR(activeSim.recommended_safety_buffer);
  document.getElementById("kpiRuin").textContent = `${(activeSim.ruin_probability * 100).toFixed(1)}%`;

  const badge = document.getElementById("statusBadge");
  badge.textContent = activeSim.status_badge;
  if (activeSim.survival_odds_pct >= 85) {
    badge.className = "status-pill smooth";
  } else if (activeSim.survival_odds_pct >= 60) {
    badge.className = "status-pill turbulence";
  } else {
    badge.className = "status-pill danger";
  }

  const dSurv = document.getElementById("deltaSurvival");
  const dMed = document.getElementById("deltaMedian");
  const dBuf = document.getElementById("deltaBuffer");

  if (comparison) {
    const sDelta = comparison.survival_odds_delta_pct;
    setDeltaBadge(dSurv, sDelta, `${sDelta > 0 ? "+" : ""}${sDelta.toFixed(1)}%`);
    setDeltaBadge(dMed, comparison.median_balance_delta, formatSignedINR(comparison.median_balance_delta));
    setDeltaBadge(dBuf, comparison.safety_buffer_delta, formatSignedINR(comparison.safety_buffer_delta), true);
  } else {
    dSurv.classList.add("hidden");
    dMed.classList.add("hidden");
    dBuf.classList.add("hidden");
  }
}

function renderFanChart(baselineSim, adjustedSim = null) {
  const xLabels = baselineSim.months.map((m) => (m === 0 ? "Start" : `M${m}`));

  const traces = [
    {
      x: xLabels,
      y: baselineSim.p90_trajectory,
      mode: "lines",
      name: "90th Percentile (Best Case)",
      line: { color: "rgba(99, 102, 241, 0.35)", width: 1.5, dash: "dot" },
    },
    {
      x: xLabels,
      y: baselineSim.p10_trajectory,
      mode: "lines",
      name: "10th Percentile (Worst Case)",
      fill: "tonexty",
      fillcolor: "rgba(99, 102, 241, 0.14)",
      line: { color: "rgba(99, 102, 241, 0.45)", width: 1.5, dash: "dot" },
    },
    {
      x: xLabels,
      y: baselineSim.p50_trajectory,
      mode: "lines+markers",
      name: adjustedSim ? "Baseline Median (50th)" : "Median Trajectory (50th)",
      line: { color: "#4f46e5", width: 3 },
      marker: { size: 5 },
    },
  ];

  if (adjustedSim) {
    traces.push({
      x: xLabels,
      y: adjustedSim.p50_trajectory,
      mode: "lines+markers",
      name: "What-If Median (Scenario B)",
      line: { color: "#10b981", width: 3.5 },
      marker: { size: 6 },
    });
  }

  const layout = {
    margin: { t: 18, r: 20, b: 40, l: 64 },
    paper_bgcolor: "rgba(0,0,0,0)",
    plot_bgcolor: "rgba(0,0,0,0)",
    font: { family: "Plus Jakarta Sans, sans-serif", color: "#334155" },
    hovermode: "x unified",
    legend: { orientation: "h", y: 1.13, x: 0 },
    xaxis: { gridcolor: "rgba(148, 163, 184, 0.18)" },
    yaxis: {
      tickprefix: "₹",
      separatethousands: true,
      gridcolor: "rgba(148, 163, 184, 0.18)",
    },
    shapes: [
      {
        type: "line",
        xref: "paper",
        x0: 0,
        x1: 1,
        y0: 0,
        y1: 0,
        line: { color: "#f43f5e", width: 2, dash: "dash" },
      },
    ],
    annotations: [
      {
        xref: "paper",
        x: 0.99,
        y: 0,
        yshift: 10,
        text: "Zero-Balance Line (₹0)",
        showarrow: false,
        font: { size: 11, color: "#e11d48" },
      },
    ],
  };

  Plotly.react("fanChart", traces, layout, { responsive: true, displayModeBar: false });
}

function renderHistogram(activeSim) {
  const safeBalances = activeSim.final_balance_sample.filter((v) => v >= 0);
  const ruinBalances = activeSim.final_balance_sample.filter((v) => v < 0);

  const traces = [
    {
      x: safeBalances,
      type: "histogram",
      name: "Positive Balance (≥ ₹0)",
      marker: { color: "rgba(99, 102, 241, 0.78)" },
      nbinsx: 24,
    },
    {
      x: ruinBalances,
      type: "histogram",
      name: "Deficit (< ₹0)",
      marker: { color: "rgba(244, 63, 94, 0.8)" },
      nbinsx: 15,
    },
  ];

  const layout = {
    barmode: "overlay",
    margin: { t: 14, r: 20, b: 40, l: 50 },
    paper_bgcolor: "rgba(0,0,0,0)",
    plot_bgcolor: "rgba(0,0,0,0)",
    font: { family: "Plus Jakarta Sans, sans-serif", color: "#334155" },
    legend: { orientation: "h", y: 1.16, x: 0 },
    xaxis: {
      tickprefix: "₹",
      separatethousands: true,
      gridcolor: "rgba(148, 163, 184, 0.18)",
    },
    yaxis: {
      title: "Simulated Runs",
      gridcolor: "rgba(148, 163, 184, 0.18)",
    },
  };

  Plotly.react("histChart", traces, layout, { responsive: true, displayModeBar: false });
}

async function runSimulation() {
  const baseline = getBaselinePayload();
  if (baseline.shock_max_cost < baseline.shock_min_cost) {
    document.getElementById("runtimeBadge").textContent = "⚠️ Max shock must be ≥ Min shock";
    return;
  }

  const mods = getWhatIfModifiers();
  const runtimeBadge = document.getElementById("runtimeBadge");

  try {
    if (isWhatIfActive(mods)) {
      const adjusted = buildAdjustedPayload(baseline, mods);
      const res = await fetch("/api/compare", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ baseline, adjusted }),
      });
      const data = await res.json();
      updateKPIs(data.adjusted, data);
      renderFanChart(data.baseline, data.adjusted);
      renderHistogram(data.adjusted);
      const totalMs = (data.baseline.runtime_ms + data.adjusted.runtime_ms).toFixed(1);
      runtimeBadge.textContent = `⚡ ${baseline.n_simulations.toLocaleString()} × 2 paths in ${totalMs} ms`;
    } else {
      const res = await fetch("/api/simulate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(baseline),
      });
      const data = await res.json();
      updateKPIs(data, null);
      renderFanChart(data, null);
      renderHistogram(data);
      runtimeBadge.textContent = `⚡ ${baseline.n_simulations.toLocaleString()} paths in ${data.runtime_ms} ms`;
    }
  } catch (err) {
    runtimeBadge.textContent = "❌ Server unreachable";
    console.error(err);
  }
}

function scheduleSimulation() {
  clearTimeout(debounceTimer);
  debounceTimer = setTimeout(runSimulation, 120);
}

async function initDashboard() {
  // Load presets from backend
  try {
    const res = await fetch("/api/presets");
    const presets = await res.json();
    const container = document.getElementById("presetList");

    presets.forEach((preset, idx) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = `preset-btn ${idx === 0 ? "active" : ""}`;
      btn.innerHTML = `<strong>${preset.name}</strong><span>${preset.tagline}</span>`;

      btn.addEventListener("click", () => {
        document.querySelectorAll(".preset-btn").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        applyPresetToForm(preset);
        runSimulation();
      });

      container.appendChild(btn);
    });

    if (presets.length > 0) {
      applyPresetToForm(presets[0]);
    }
  } catch (err) {
    console.error("Could not load presets:", err);
  }

  // Wire form inputs
  document.getElementById("runBtn").addEventListener("click", runSimulation);
  document.getElementById("simForm").addEventListener("change", scheduleSimulation);
  document.getElementById("lockSeed").addEventListener("change", runSimulation);

  // Wire What-If sliders
  const cutSlider = document.getElementById("cutSpendSlider");
  const incSlider = document.getElementById("extraIncomeSlider");
  const bufSlider = document.getElementById("extraBufferSlider");

  cutSlider.addEventListener("input", () => {
    document.getElementById("cutSpendLabel").textContent = `${cutSlider.value}%`;
    scheduleSimulation();
  });

  incSlider.addEventListener("input", () => {
    document.getElementById("extraIncomeLabel").textContent = `+₹${Number(incSlider.value).toLocaleString("en-IN")}`;
    scheduleSimulation();
  });

  bufSlider.addEventListener("input", () => {
    document.getElementById("extraBufferLabel").textContent = `+₹${Number(bufSlider.value).toLocaleString("en-IN")}`;
    scheduleSimulation();
  });

  document.getElementById("resetWhatIfBtn").addEventListener("click", () => {
    cutSlider.value = 0;
    incSlider.value = 0;
    bufSlider.value = 0;
    document.getElementById("cutSpendLabel").textContent = "0%";
    document.getElementById("extraIncomeLabel").textContent = "+₹0";
    document.getElementById("extraBufferLabel").textContent = "+₹0";
    runSimulation();
  });

  // Initial simulation run
  runSimulation();
}

window.addEventListener("DOMContentLoaded", initDashboard);