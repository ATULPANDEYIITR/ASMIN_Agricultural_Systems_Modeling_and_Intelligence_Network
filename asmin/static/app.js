(function () {
  "use strict";

  const fieldIds = [
    "field_name", "crop_name", "area_ha", "yield_potential_t_ha",
    "seasonal_et0_mm", "crop_coefficient", "seasonal_rainfall_mm",
    "rainfall_effectiveness_fraction", "applied_irrigation_mm",
    "irrigation_efficiency_fraction", "initial_available_soil_water_mm",
    "soil_water_capacity_mm", "soil_available_n_kg_ha", "fertilizer_n_kg_ha",
    "fertilizer_n_recovery_fraction", "crop_n_requirement_kg_ha"
  ];
  const byId = function (id) { return document.getElementById(id); };
  const number = function (value, digits) {
    return new Intl.NumberFormat(undefined, {
      maximumFractionDigits: digits === undefined ? 1 : digits
    }).format(value);
  };
  const setText = function (id, value) { byId(id).textContent = value; };
  const setStatus = function (state, message) {
    const status = byId("run-status");
    status.className = "run-status" + (state ? " " + state : "");
    status.lastChild.textContent = " " + message;
  };

  function toggleStageEditor() {
    const enabled = byId("use-stages").checked;
    byId("stage-editor").hidden = !enabled;
    byId("stage-editor").querySelectorAll("input").forEach(function (input) {
      input.disabled = !enabled;
    });
    byId("stage-results-panel").hidden = true;
  }

  function collectScenario() {
    const values = {};
    fieldIds.forEach(function (id) {
      const input = byId(id);
      values[id] = input.type === "text"
        ? input.value.trim()
        : (input.value === "" ? null : Number(input.value));
    });

    if (byId("use-stages").checked) {
      values.crop_stages = Array.from(
        byId("stage-editor").querySelectorAll(".stage-card")
      ).map(function (card) {
        const stage = { name: card.dataset.stageName };
        card.querySelectorAll("input[data-field]").forEach(function (input) {
          stage[input.dataset.field] = input.value === ""
            ? null
            : Number(input.value);
        });
        return stage;
      });
    }
    return values;
  }

  function validateForm(scenario) {
    const form = byId("scenario-form");
    if (!form.reportValidity()) {
      return "Review the highlighted fields and enter valid values.";
    }
    if (!scenario.field_name || !scenario.crop_name) {
      return "Field name and crop must not be empty.";
    }
    if (scenario.initial_available_soil_water_mm > scenario.soil_water_capacity_mm) {
      return "Initial available soil water cannot exceed soil water capacity.";
    }
    if (scenario.crop_stages) {
      const totalDays = scenario.crop_stages.reduce(function (sum, stage) {
        return sum + stage.days;
      }, 0);
      if (totalDays > 366) {
        return "Crop-stage duration cannot exceed 366 days.";
      }
      if (scenario.crop_stages.length < 1) {
        return "Add at least one crop-development stage.";
      }
    }
    return "";
  }

  async function postJson(path, payload) {
    const response = await fetch(path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });
    const result = await response.json();
    if (!response.ok) {
      throw new Error(result.error || "The analysis request could not be completed.");
    }
    return result;
  }

  function createTable(headId, bodyId, columns, rows) {
    const head = byId(headId);
    const body = byId(bodyId);
    head.replaceChildren();
    body.replaceChildren();
    const headerRow = document.createElement("tr");
    columns.forEach(function (column) {
      const cell = document.createElement("th");
      cell.scope = "col";
      cell.textContent = column.label;
      headerRow.appendChild(cell);
    });
    head.appendChild(headerRow);

    rows.forEach(function (row) {
      const tableRow = document.createElement("tr");
      columns.forEach(function (column) {
        const cell = document.createElement("td");
        const value = row[column.key];
        cell.textContent = column.format ? column.format(value, row) :
          (value === null || value === undefined ? "—" : String(value));
        tableRow.appendChild(cell);
      });
      body.appendChild(tableRow);
    });
  }

  function renderWarnings(targetId, warnings) {
    const list = byId(targetId);
    list.replaceChildren();
    (warnings || []).forEach(function (warning) {
      const item = document.createElement("li");
      item.textContent = warning;
      list.appendChild(item);
    });
  }

  function updateStageResults(report) {
    const panel = byId("stage-results-panel");
    const rows = report.stage_results || [];
    panel.hidden = rows.length === 0;
    if (!rows.length) return;
    createTable(
      "stage-results-body-head",
      "stage-results-body",
      [
        { label: "Stage", key: "stage" },
        { label: "Days", key: "days" },
        { label: "ET demand (mm)", key: "potential_crop_et_mm", format: v => number(v, 1) },
        { label: "Effective rain (mm)", key: "effective_rainfall_mm", format: v => number(v, 1) },
        { label: "Effective irrigation (mm)", key: "effective_irrigation_mm", format: v => number(v, 1) },
        { label: "Soil water start (mm)", key: "soil_water_start_mm", format: v => number(v, 1) },
        { label: "Actual ET (mm)", key: "actual_crop_et_mm", format: v => number(v, 1) },
        { label: "Soil water end (mm)", key: "soil_water_end_mm", format: v => number(v, 1) },
        { label: "Water deficit (mm)", key: "water_deficit_mm", format: v => number(v, 1) },
        { label: "Unretained (mm)", key: "unretained_water_mm", format: v => number(v, 1) },
        { label: "Ky", key: "ky", format: v => number(v, 2) },
        { label: "Yield response", key: "stage_yield_response_factor", format: v => number(v * 100, 1) + "%" }
      ],
      rows
    );
  }

  function updateReport(report) {
    const metrics = report.metrics;
    const scenario = report.scenario;
    setText("yield-value", number(metrics.estimated_yield_t_ha, 2));
    setText("production-value", number(metrics.estimated_production_t, 1));
    setText("productivity-value", number(metrics.water_productivity_kg_m3, 2));
    setText("yield-index", "Yield index " + number(metrics.yield_index_pct, 1) + "%");
    setText("area-label", "Field area " + number(scenario.area_ha, 1) + " ha");
    setText("water-use-label", "Crop water use " + number(metrics.actual_crop_water_use_mm, 1) + " mm");
    setText("water-score", number(metrics.water_sufficiency_pct, 1));
    setText("nitrogen-score", number(metrics.nitrogen_sufficiency_pct, 1));
    byId("water-bar").style.width = Math.min(100, metrics.water_sufficiency_pct) + "%";
    byId("nitrogen-bar").style.width = Math.min(100, metrics.nitrogen_sufficiency_pct) + "%";
    setText("water-supply", "Supply " + number(metrics.total_water_supply_mm, 1) + " mm");
    setText("water-demand", "Demand " + number(metrics.crop_water_demand_mm, 1) + " mm");
    setText("nitrogen-available", "Available " + number(metrics.available_nitrogen_kg_ha, 1) + " kg/ha");
    setText("nitrogen-required", "Required " + number(scenario.crop_n_requirement_kg_ha, 1) + " kg/ha");
    setText("deficit-value", number(metrics.water_deficit_mm, 1) + " mm");
    setText("surplus-label", metrics.mode === "stage-resolved-daily-bucket" ? "Unretained water" : "Water surplus");
    setText("surplus-value", number(metrics.water_surplus_mm, 1) + " mm");
    setText("rain-value", number(metrics.effective_rainfall_mm, 1) + " mm");
    setText("irrigation-value", number(metrics.effective_irrigation_mm, 1) + " mm");
    setText("irrigation-volume", number(metrics.irrigation_volume_m3, 0) + " m³");
    renderWarnings("warning-list", report.warnings);
    updateStageResults(report);
    byId("analysis-panel").hidden = true;
    setStatus("", "Scenario updated · " + metrics.mode);
  }

  async function runScenario(event) {
    if (event) event.preventDefault();
    const scenario = collectScenario();
    const message = validateForm(scenario);
    const error = byId("form-error");
    if (message) {
      error.textContent = message;
      error.hidden = false;
      setStatus("is-error", "Check inputs");
      return;
    }
    error.hidden = true;
    setStatus("is-running", "Calculating");
    try {
      const report = await postJson("/api/simulate", scenario);
      updateReport(report);
    } catch (failure) {
      error.textContent = failure.message || "The ASMIN service could not be reached.";
      error.hidden = false;
      setStatus("is-error", "Request failed");
    }
  }

  function scaledScenario(base, parameter, multiplier) {
    const copy = JSON.parse(JSON.stringify(base));
    copy[parameter] *= multiplier;
    const stageField = {
      seasonal_et0_mm: "et0_mm",
      seasonal_rainfall_mm: "rainfall_mm",
      applied_irrigation_mm: "irrigation_mm"
    }[parameter];
    if (copy.crop_stages && stageField) {
      copy.crop_stages.forEach(function (stage) {
        stage[stageField] *= multiplier;
      });
    }
    return copy;
  }

  function efficiencyScenario(base) {
    const copy = JSON.parse(JSON.stringify(base));
    copy.irrigation_efficiency_fraction = Math.min(1, copy.irrigation_efficiency_fraction + 0.1);
    if (copy.crop_stages) {
      copy.crop_stages.forEach(function (stage) {
        stage.irrigation_efficiency_fraction = Math.min(
          1, stage.irrigation_efficiency_fraction + 0.1
        );
      });
    }
    return copy;
  }

  async function runComparison() {
    const scenario = collectScenario();
    const message = validateForm(scenario);
    if (message) {
      byId("form-error").textContent = message;
      byId("form-error").hidden = false;
      return;
    }
    setStatus("is-running", "Comparing strategies");
    try {
      const report = await postJson("/api/compare", {
        scenarios: [
          { name: "Baseline", scenario: scenario },
          { name: "Drier season (-20% rainfall)", scenario: scaledScenario(scenario, "seasonal_rainfall_mm", 0.8) },
          { name: "Reduced irrigation (-25%)", scenario: scaledScenario(scenario, "applied_irrigation_mm", 0.75) },
          { name: "Higher delivery efficiency", scenario: efficiencyScenario(scenario) }
        ]
      });
      byId("analysis-title").textContent = "Scenario strategy comparison";
      byId("analysis-description").textContent =
        "Four deterministic cases are ranked by indicative yield. Changes are relative to the baseline inputs.";
      createTable(
        "analysis-table-head",
        "analysis-table-body",
        [
          { label: "Rank", key: "rank" },
          { label: "Scenario", key: "name" },
          { label: "Yield (t/ha)", key: "estimated_yield_t_ha", format: v => number(v, 2) },
          { label: "Change vs baseline", key: "yield_delta_pct", format: v => v === null ? "n/a" : (v > 0 ? "+" : "") + number(v, 1) + "%" },
          { label: "Water deficit (mm)", key: "water_deficit_mm", format: v => number(v, 1) }
        ],
        report.results
      );
      renderWarnings("analysis-warnings", report.warnings);
      byId("analysis-panel").hidden = false;
      setStatus("", "Comparison complete");
    } catch (failure) {
      setStatus("is-error", failure.message || "Comparison failed");
    }
  }

  async function runSensitivity() {
    const scenario = collectScenario();
    const message = validateForm(scenario);
    if (message) {
      byId("form-error").textContent = message;
      byId("form-error").hidden = false;
      return;
    }
    setStatus("is-running", "Testing sensitivity");
    try {
      const report = await postJson("/api/sensitivity", {
        scenario: scenario,
        perturbation_fraction: 0.1
      });
      byId("analysis-title").textContent = "Input sensitivity ranking";
      byId("analysis-description").textContent =
        "Each input is changed independently by ±10%. This is a deterministic sensitivity test, not a confidence interval.";
      createTable(
        "analysis-table-head",
        "analysis-table-body",
        [
          { label: "Input", key: "parameter" },
          { label: "Baseline", key: "baseline_value", format: v => number(v, 2) },
          { label: "Low yield (t/ha)", key: "low_yield_t_ha", format: v => number(v, 2) },
          { label: "High yield (t/ha)", key: "high_yield_t_ha", format: v => number(v, 2) },
          { label: "Max impact (t/ha)", key: "max_absolute_delta_t_ha", format: v => number(v, 3) }
        ],
        report.results
      );
      renderWarnings("analysis-warnings", report.warnings);
      byId("analysis-panel").hidden = false;
      setStatus("", "Sensitivity complete");
    } catch (failure) {
      setStatus("is-error", failure.message || "Sensitivity analysis failed");
    }
  }

  function resetExample() {
    fieldIds.forEach(function (id) {
      const input = byId(id);
      input.value = input.defaultValue;
    });
    byId("use-stages").checked = false;
    byId("stage-editor").querySelectorAll("input[data-field]").forEach(function (input) {
      input.value = input.defaultValue;
    });
    toggleStageEditor();
    byId("form-error").hidden = true;
    runScenario();
  }

  byId("use-stages").addEventListener("change", toggleStageEditor);
  byId("scenario-form").addEventListener("submit", runScenario);
  byId("reset-button").addEventListener("click", resetExample);
  byId("compare-button").addEventListener("click", runComparison);
  byId("sensitivity-button").addEventListener("click", runSensitivity);
  toggleStageEditor();
  runScenario();
}());
