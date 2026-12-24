# ASMIN delivery plan

## Project purpose

Deliver a reproducible agricultural field scenario tool that makes seasonal water and nitrogen assumptions explicit and displays their indicative impact on yield. Keep the application lightweight, deterministic, dependency-free at runtime, and within the existing repository purpose.

## Definition of done

- [x] Preserve the original state with a pushed backup branch.
- [x] Define and document the scenario input contract and units.
- [x] Implement deterministic seasonal water and nitrogen calculations.
- [x] Validate missing/unknown fields, data types, finite values, bounds, and physical input constraints.
- [x] Provide a Python CLI with validation, table, JSON, and server commands.
- [x] Provide a responsive dashboard with accessible form labels, status/errors, and small-screen layout.
- [x] Provide a JSON health and simulation API with bounded request bodies and security headers.
- [x] Keep a native C++17 calculator and repair CMake/CTest integration.
- [x] Add model, CLI, and HTTP integration tests.
- [x] Add a GitHub Actions workflow for Python and native build/test checks.
- [x] Add a non-root Docker image and health check.
- [x] Update README, CHANGELOG, .env.example, .gitignore, architecture, model, and deployment documentation.
- [ ] Complete a fresh local clone/build/test/run from README instructions. The execution environment could not resolve github.com, so a fresh clone was unavailable.
- [ ] Confirm all GitHub Actions runs have completed successfully. Remote runs were queued during the last recorded check.
- [ ] Perform scientific validation against independent field datasets before describing outputs as predictive.

## Prioritized milestones

1. **M1 — Core model:** scenario contract, calculations, validation, CLI, native reference.
2. **M2 — User experience:** browser dashboard, API, accessibility, responsive behavior, errors.
3. **M3 — Quality controls:** test suite, CMake/CTest, CI, safe container packaging.
4. **M4 — Operational documentation:** setup, usage, configuration, architecture, model limits, deployment, progress.
5. **M5 — External verification:** clean clone, remote CI confirmation, and future empirical model validation.

## Scope decisions

- No paid cloud service or public hosting was introduced.
- No database, login system, crop recommendation engine, or external agronomic data integration was invented.
- The model reports scenario indicators only; it does not make fertilizer or irrigation prescriptions.
- The current connected GitHub write interface did not expose tag creation. A backup branch was pushed instead; no release tag is claimed.
