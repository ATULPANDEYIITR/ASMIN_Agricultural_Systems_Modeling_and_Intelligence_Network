# Model assumptions and interpretation

## Purpose

ASMIN 1.0 is a transparent seasonal scenario calculator. It translates a user-supplied field scenario into resource-sufficiency indicators and an indicative yield index. It is suitable for exploring input sensitivity and checking arithmetic. It has not been calibrated against field observations and must not be treated as a validated prediction or agronomic prescription.

## Input conventions

- Water depths are millimetres (mm) over the modeled season.
- Field area is hectares (ha).
- Yield potential and estimated yield are tonnes per hectare (t/ha).
- Nitrogen values are kilograms of nitrogen per hectare (kg N/ha).
- Efficiency/recovery values are decimal fractions between 0 and 1.
- `initial_available_soil_water_mm` is plant-available water at the start of the modeled period. It is not total soil moisture.
- The user supplies the crop coefficient, potential yield, crop nitrogen requirement, and all other scenario values. ASMIN does not infer them from a crop database.

## Water calculations

Seasonal crop water demand:

`crop_water_demand_mm = seasonal_et0_mm × crop_coefficient`

Effective rainfall:

`effective_rainfall_mm = seasonal_rainfall_mm × rainfall_effectiveness_fraction`

Effective irrigation:

`effective_irrigation_mm = applied_irrigation_mm × irrigation_efficiency_fraction`

Total modeled water supply:

`total_water_supply_mm = effective_rainfall_mm + effective_irrigation_mm + initial_available_soil_water_mm`

Actual crop water use is bounded by demand and the available seasonal supply:

`actual_crop_water_use_mm = min(crop_water_demand_mm, total_water_supply_mm)`

Water sufficiency is capped at 100%:

`water_sufficiency = min(1, actual_crop_water_use_mm / crop_water_demand_mm)`

Water deficit and surplus:

`water_deficit_mm = max(0, demand - actual_crop_water_use_mm)`

`water_surplus_mm = max(0, total_water_supply_mm - demand)`

The initial soil-water input is validated not to exceed the stated soil-water capacity. The current seasonal aggregate does not route daily rainfall through a soil-storage bucket and does not calculate infiltration, runoff, drainage, capillary rise, or timing-dependent water stress. A reported surplus is not proof that the water can be stored or used later.

## Nitrogen calculations

Recovered fertilizer nitrogen:

`recovered_fertilizer_n = fertilizer_n_kg_ha × fertilizer_n_recovery_fraction`

Modeled available nitrogen:

`available_n = soil_available_n_kg_ha + recovered_fertilizer_n`

Nitrogen sufficiency is capped at 100%:

`nitrogen_sufficiency = min(1, available_n / crop_n_requirement_kg_ha)`

A positive modeled nitrogen surplus is simply the amount above the supplied crop requirement. The model does not estimate leaching, volatilization, denitrification, mineralization, immobilization, timing, or crop-specific uptake curves.

## Yield response

The yield index uses an intentionally simple multiplicative heuristic:

`yield_index = water_sufficiency^0.75 × nitrogen_sufficiency^0.25`

`estimated_yield_t_ha = yield_potential_t_ha × yield_index`

`estimated_production_t = estimated_yield_t_ha × area_ha`

The response exponents are transparent design assumptions, not empirically fitted parameters. They are the same in all scenarios and for all crop labels. The model does not represent crop phenology, growth stages, heat stress, light, pests, disease, salinity, soil type, cultivar, management, or interactions beyond this formula.

## Water volumes and productivity

For one hectare, a water depth of one millimetre corresponds to 10 cubic metres:

`water_volume_m3 = depth_mm × area_ha × 10`

Water productivity is calculated as estimated grain/biomass production converted to kilograms divided by modeled actual crop-water-use volume:

`water_productivity_kg_m3 = estimated_production_t × 1000 / crop_water_use_m3`

The measure is only as meaningful as the user-supplied yield potential, water assumptions, and the modeled water-use definition. It should not be compared with published metrics unless their crop, boundary, and water-use definitions match.

## Interpretation rules

1. Use the same units, seasonal window, and measurement basis across scenarios.
2. Source field inputs and record the source outside this application when an auditable decision is needed.
3. Test plausible low/base/high input ranges instead of relying on one point estimate.
4. Treat a 100% sufficiency result as a model cap, not evidence that the field has no stress.
5. Do not convert ASMIN outputs into fertilizer or irrigation prescriptions without locally validated crop and soil information and qualified agronomic review.

## Validation still required

A scientific release would require crop-specific calibration, independent field datasets, error metrics, uncertainty analysis, sensitivity review, regional applicability testing, and reproducible evaluation protocols. None of those empirical validation claims are made in ASMIN 1.0.
