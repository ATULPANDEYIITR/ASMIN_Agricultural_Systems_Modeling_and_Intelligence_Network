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
- [x] Keep a native C++17 calculator and strict CMake/CTest integration.
- [x] Add model, CLI, and HTTP integration tests.
- [x] Add GitHub Actions checks for package installation, Python 3.11–3.13, browser JavaScript syntax, and native C++ build/testing.
- [x] Add a non-root Docker image and health check configuration.
- [x] Update README, CHANGELOG, .env.example, .gitignore, architecture, model, and deployment documentation.
- [x] Verify the Python matrix, package install, unit/integration tests, example validation, CLI version, and JavaScript syntax in GitHub Actions run 51500662353.
- [x] Verify the C++17 build and native CTest run, including negative-area input rejection, in GitHub Actions run 51500666975.
- [ ] Verify Docker image build and live container health endpoint. The final container workflow run was queued at the last recorded check.
- [ ] Complete a fresh local clone/build/test/run from README instructions. The execution environment could not resolve github.com, so a fresh clone was unavailable.
- [ ] Create the requested backup/release tag. The connected GitHub actions expose no tag or release creation operation; the original state is preserved by the pushed backup branch.
- [ ] Perform scientific validation against independent field datasets before describing outputs as predictive.

## Prioritized milestones

1. **M1 — Core model:** scenario contract, calculations, validation, CLI, native reference. Complete.
2. **M2 — User experience:** browser dashboard, API, accessibility, responsive behavior, errors. Complete.
3. **M3 — Quality controls:** test suite, CMake/CTest, CI, safe container packaging. Core checks complete; final Docker smoke verification pending.
4. **M4 — Operational documentation:** setup, usage, configuration, architecture, model limits, deployment, progress. Complete.
5. **M5 — External verification:** clean clone, Docker confirmation, release tagging, and future empirical model validation. Partially blocked/pending.

## Scope decisions

- No paid cloud service or public hosting was introduced.
- No database, login system, crop recommendation engine, or external agronomic data integration was invented.
- The model reports scenario indicators only; it does not make fertilizer or irrigation prescriptions.
- The current connected GitHub write interface did not expose tag or release creation. A backup branch was pushed instead; no release tag is claimed.
- The repository's built-in server has no authentication or TLS. Deployment guidance requires a trusted reverse proxy before shared/public use.
