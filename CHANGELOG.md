# Changelog

All notable project changes are recorded here.

## [2.0.0] - 2026-12-24

### Added
- Optional stage-resolved crop water model with sequential soil-water storage.
- Stage-specific Ky yield response inputs and per-stage diagnostics.
- Scenario comparison API/CLI for ranking 2–12 named scenarios.
- Deterministic one-at-a-time sensitivity analysis across six model inputs.
- Dashboard stage editor, stage diagnostics, strategy comparison, and sensitivity outputs.
- Stage-resolved and multi-scenario example JSON files.
- Expanded model documentation and scientific references for the Ky relationship.

### Changed
- Python package and native project version updated to 2.0.0.
- HTTP health endpoint advertises advanced model capabilities.
- Existing aggregate scenario mode remains available for compatibility.

### Limitations
- Stage inputs and Ky parameters remain user-supplied and uncalibrated.
- The staged bucket uses period totals and a multiplicative stage-response approximation; it is not a daily soil-water solver or reproduction of FAO CROPWAT/AquaCrop.
- Sensitivity analysis is deterministic and is not a probabilistic uncertainty interval.

## [1.0.0] - 2026-12-24

### Added
- Deterministic seasonal field scenario engine with input validation.
- Seasonal water balance, nitrogen sufficiency, indicative yield, production, irrigation volume, and water productivity metrics.
- Responsive browser dashboard backed by a bounded JSON API.
- Python CLI for scenario validation, table output, JSON output, and local server startup.
- Native C++17 reference calculator and CMake/CTest smoke test.
- Example scenario, unit/integration tests, GitHub Actions CI, and non-root Docker image.
- Architecture, model assumptions, deployment, setup, and operational documentation.

### Notes
- The yield response is an illustrative heuristic and has not been calibrated against field data.
- No hosted deployment, external dataset integration, or production authentication layer is included.
