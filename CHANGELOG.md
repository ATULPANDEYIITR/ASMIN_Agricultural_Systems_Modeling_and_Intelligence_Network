# Changelog

All notable project changes are recorded here.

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
