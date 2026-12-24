# ASMIN 2.0 advanced development plan

## Project purpose

Provide a transparent agricultural scenario-analysis platform that models seasonal resource balance, stage-ordered soil-water availability, scenario ranking, and deterministic sensitivity. The product remains a decision-support prototype; it does not claim crop-specific forecast accuracy.

## Definition of done

- [x] Preserve ASMIN 1.x with the \`backup-before-advanced-development\` branch.
- [x] Retain legacy seasonal aggregate inputs and calculations for compatibility.
- [x] Add validated crop-stage objects with ET₀, Kc, rainfall, irrigation, Ky, efficiencies, and stage durations.
- [x] Add sequential soil-water storage with capacity, stage ET, deficit, and unretained-water metrics.
- [x] Add a stage-specific Ky yield-response approximation with explicit limitations.
- [x] Add scenario comparison for 2–12 named scenarios with baseline deltas and ranking.
- [x] Add one-at-a-time sensitivity analysis for six input dimensions.
- [x] Add \`/api/compare\` and \`/api/sensitivity\`, including request-size and schema validation.
- [x] Add CLI \`compare\` and \`sensitivity\` commands.
- [x] Add dashboard stage editor, stage diagnostics, comparison, and sensitivity results.
- [x] Add stage-resolved and comparison example datasets.
- [x] Expand unit, CLI, and HTTP integration coverage.
- [x] Update README, model assumptions, architecture, changelog, version metadata, and CI workflow.
- [ ] Confirm the new Python 3.11–3.13 test matrix and all 34 tests pass on the final branch head.
- [ ] Confirm Docker build and health endpoint on the final branch head.
- [ ] Perform browser-level interaction testing in a headless browser; current CI checks JavaScript syntax and API integration, not real visual interaction.
- [ ] Complete a fresh local clone and README-only verification when network DNS access permits.
- [ ] Calibrate and independently validate crop-specific stage/Ky values using appropriate field observations before predictive use.
- [ ] Create release tags through a GitHub interface that supports tag creation.

## Milestones

1. **M1 — Engine:** aggregate compatibility, stage water bucket, Ky response. Implemented.
2. **M2 — Analytics:** scenario ranking and deterministic sensitivity. Implemented.
3. **M3 — Interfaces:** CLI, HTTP APIs, responsive browser editor and diagnostic tables. Implemented; browser interaction verification pending.
4. **M4 — Quality:** expanded Python/API tests, Python matrix, native build and Docker smoke check. Workflow expanded; final run pending.
5. **M5 — Scientific and operational validation:** independent crop calibration, browser testing, clean clone, and release tagging. Pending.

## Scientific and scope boundaries

- The stage model distributes user-entered period totals evenly over stage days and carries available soil water through a daily bucket between stages.
- The stage yield-response factor uses the FAO Ky relationship as its form; multiplying stage factors is an ASMIN simplification, not a reproduction of CROPWAT or AquaCrop.
- Ky values and crop parameters must be sourced for the relevant crop, cultivar, soil, region, and stage.
- Sensitivity analysis is deterministic one-at-a-time perturbation, not Monte Carlo or statistical uncertainty.
- The C++ executable remains a native reference for the legacy aggregate calculation. Advanced stage analytics are in the Python engine/API.
- No paid cloud service, database, external data integration, agronomic prescription, public hosting, authentication service, or visibility change was introduced.
