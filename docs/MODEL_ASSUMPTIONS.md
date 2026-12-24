# Model assumptions and interpretation

## Purpose and model modes

ASMIN 2.0 is a deterministic scenario-planning tool. It has two water-model modes:

- **Seasonal aggregate:** preserves the ASMIN 1.x calculation for existing scenario files.
- **Stage-resolved bucket:** processes a sequence of crop-development stages, carries available soil water between stages, and applies user-supplied stage-specific yield-response factors.

Neither mode is a calibrated crop forecast, fertilizer prescription, irrigation recommendation, or substitute for locally reviewed agronomic information.

## Input conventions

- Water depths are millimetres (mm) over the modeled season or stage.
- Field area is hectares (ha).
- Yield is tonnes per hectare (t/ha).
- Nitrogen is kilograms of nitrogen per hectare (kg N/ha).
- Efficiency/recovery values are decimal fractions between 0 and 1.
- \`initial_available_soil_water_mm\` is plant-available water at the start of the modeled period.
- The user supplies crop coefficient, potential yield, crop nitrogen requirement, stage Ky values, and all weather/water inputs. ASMIN does not infer these from a crop database.

## Seasonal aggregate mode

When \`crop_stages\` is absent, ASMIN uses these equations.

\`crop_water_demand_mm = seasonal_et0_mm × crop_coefficient\`

\`effective_rainfall_mm = seasonal_rainfall_mm × rainfall_effectiveness_fraction\`

\`effective_irrigation_mm = applied_irrigation_mm × irrigation_efficiency_fraction\`

\`total_water_supply_mm = effective_rainfall_mm + effective_irrigation_mm + initial_available_soil_water_mm\`

\`actual_crop_water_use_mm = min(crop_water_demand_mm, total_water_supply_mm)\`

\`water_sufficiency = min(1, actual_crop_water_use_mm / crop_water_demand_mm)\`

The legacy aggregate yield relationship is:

\`water_yield_factor = water_sufficiency^0.75\`

This is a deliberately simplified response and is retained for backwards compatibility.

## Stage-resolved soil-water bucket

When \`crop_stages\` is provided, each stage is processed in array order. The stage inputs override the aggregate seasonal ET₀, crop coefficient, rainfall, and irrigation totals for the water calculation.

For stage \(i\):

\`ETm_i = et0_i × Kc_i\`

\`Pe_i = rainfall_i × rainfall_effectiveness_i\`

\`Ie_i = irrigation_i × irrigation_efficiency_i\`

\`available_i = storage_start_i + Pe_i + Ie_i\`

\`ETa_i = min(ETm_i, available_i)\`

\`residual_i = max(0, available_i - ETa_i)\`

\`storage_end_i = min(soil_water_capacity, residual_i)\`

\`unretained_i = max(0, residual_i - soil_water_capacity)\`

The ending storage of one stage is the starting storage of the next. The model caps storage at the user-supplied available-water capacity. It reports water above that capacity as unretained water; it does not distinguish runoff, deep drainage, or other pathways.

The stage inputs are period totals distributed uniformly across the entered stage days. For each day, ASMIN adds the stage's evenly distributed effective rainfall and irrigation to soil storage, caps accessible water at the available-water capacity, applies that day's potential crop ET, and carries the remaining storage to the next day and stage. This daily bucket is driven by uniform stage averages, not observed daily weather. It does not represent storm timing, infiltration rates, soil hydraulic curves, root growth, maximum allowable depletion, capillary rise, or a FAO-56 daily stress coefficient. Actual daily ET is limited by the capped water available to the simplified bucket.

## Stage water-yield response

ASMIN accepts a stage-specific, user-supplied \(Ky_i\) and computes:

\`stage_factor_i = max(0, 1 - Ky_i × (1 - ETa_i / ETm_i))\`

The staged water-yield factor is the product of stage factors:

\`water_yield_factor = product(stage_factor_i)\`

This uses the empirical Ky relationship between relative yield reduction and relative evapotranspiration deficit as its stage-level response form. FAO discusses the Ky relationship and its use across crop growth stages; the multiplicative aggregation used by ASMIN is an explicit simplification for scenario analysis, not a claim that ASMIN reproduces FAO CROPWAT or AquaCrop.

Ky values are crop- and stage-specific. The dashboard's starting values are illustrative placeholders. They must be replaced with locally appropriate, documented values before operational interpretation.

References:
- [FAO, Crop yield response to water, Irrigation and Drainage Paper 66 (2012)](https://www.fao.org/4/i2800e/i2800e.pdf).
- [FAO, Deficit irrigation practices, stage-specific yield response factors](https://www.fao.org/4/y3655e/y3655e05.htm).

## Nitrogen response

Recovered fertilizer nitrogen:

\`recovered_fertilizer_n = fertilizer_n_kg_ha × fertilizer_n_recovery_fraction\`

Modeled available nitrogen:

\`available_n = soil_available_n_kg_ha + recovered_fertilizer_n\`

Nitrogen sufficiency is capped at 100%:

\`nitrogen_sufficiency = min(1, available_n / crop_n_requirement_kg_ha)\`

The nitrogen yield multiplier is:

\`nitrogen_yield_factor = nitrogen_sufficiency^0.25\`

This exponent is a transparent heuristic inherited from the ASMIN aggregate model. The calculation does not estimate mineralization, immobilization, uptake curves, nutrient losses, timing, or interactions between water and nitrogen stress.

## Overall yield and production

\`yield_index = min(1, water_yield_factor × nitrogen_yield_factor)\`

\`estimated_yield_t_ha = yield_potential_t_ha × yield_index\`

\`estimated_production_t = estimated_yield_t_ha × area_ha\`

Water productivity is calculated from estimated production divided by modeled actual crop-water-use volume:

\`water_productivity_kg_m3 = estimated_production_t × 1000 / crop_water_use_m3\`

These metrics are only as meaningful as the user-supplied potential yield, water inputs, Ky values, nitrogen assumptions, and their units.

## Scenario comparison

The comparison service accepts 2–12 named scenarios. The first submitted item is the baseline. Results are ranked by indicative yield, and deltas are shown relative to that baseline. Rankings are deterministic and do not represent probabilities or measured field performance.

## Sensitivity analysis

ASMIN runs a deterministic one-at-a-time sensitivity analysis across:
- seasonal reference ET₀,
- seasonal rainfall,
- applied irrigation,
- available soil nitrogen,
- fertilizer nitrogen, and
- yield potential.

Each parameter is independently changed by a user-selected fraction (1% to 50%; default 10%). Other inputs remain fixed. Results are ranked by the largest absolute yield change.

These perturbations are not probability distributions, confidence intervals, Monte Carlo samples, or estimates of forecast uncertainty. Interactions between parameters are not estimated.

## Interpretation rules and validation boundary

1. Use consistent units, seasonal windows, and measurement boundaries.
2. Source all crop coefficients, Ky values, potential yield, water inputs, soil capacity, and N assumptions.
3. Test plausible low/base/high scenarios rather than relying on a single point estimate.
4. A 100% sufficiency metric is a model cap, not evidence that a field experiences no stress.
5. Do not turn ASMIN outputs into input prescriptions without local calibration and qualified agronomic review.

A scientific release would require crop-specific calibration, independent field datasets, uncertainty evaluation, sensitivity review, regional applicability testing, and reproducible validation protocols. ASMIN 2.0 does not claim those validations.
