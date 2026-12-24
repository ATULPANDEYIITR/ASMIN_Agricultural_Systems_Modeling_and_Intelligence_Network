# ASMIN progress log

**Last updated:** 2026-12-24  
**Target branch:** \`main\`  
**Release work:** ASMIN 2.0 advanced model and analysis features committed; final CI verification is pending.

## Access and preservation

- Repository read/push/admin access verified.
- Default branch is \`main\`; branch protection was reported disabled.
- Original v1 scaffold remains preserved on \`backup-before-agent\` at \`7e26292cbc6da6f597d8c69bda5aaf14c95b65b5\`.
- The v1.0.0 completed application state is preserved on \`backup-before-advanced-development\` at \`556909aa6b6a58dc6098b773bec91cd58f36c78e\`.
- No force-pushes, history rewrites, or branch deletions were performed.
- The connected GitHub interface still does not expose tag/release creation.
- A local fresh clone could not be run because this execution environment could not resolve \`github.com\`. GitHub Actions performs remote clean checkouts.

## ASMIN 1.x baseline

ASMIN 1.x added the aggregate seasonal water/nitrogen scenario engine, dashboard, Python CLI/API, C++17 reference calculator, tests, CI, Docker packaging, and operational documentation. Its completed CI and Docker health check were previously verified.

## ASMIN 2.0 implementation completed

- Added optional \`CropStage\` inputs with validation for stage labels, positive integer duration, finite/non-negative values, bounded efficiencies, Ky range, unique names, maximum stage count, and maximum season length.
- Added a sequential daily soil-water bucket using stage-period totals distributed evenly across entered days: effective rainfall/irrigation, storage carry-over, capacity limits, actual ET, stage deficit, and unretained water.
- Added a stage-specific Ky yield-response approximation and stage diagnostic results.
- Preserved the aggregate model for existing scenario JSON files.
- Added 2–12 scenario comparison with ranking and deltas against the first scenario.
- Added deterministic one-at-a-time sensitivity analysis for ET₀, rainfall, irrigation, soil N, fertilizer N, and yield potential.
- Added CLI \`compare\` and \`sensitivity\` commands.
- Added HTTP \`/api/compare\` and \`/api/sensitivity\` routes; health metadata advertises v2 capabilities.
- Added dashboard controls for stage inputs, stage output tables, scenario comparison, and sensitivity ranking.
- Added \`data/example_staged_scenario.json\` and \`data/example_comparison.json\`.
- Bumped Python and CMake project metadata to 2.0.0.
- Expanded tests to 19 model/analytics tests, 5 CLI tests, and 8 HTTP integration tests (32 total).
- Updated README, architecture, model assumptions, changelog, CI examples and this progress record.

## Model boundaries

- Stage input values and Ky parameters are user-provided, illustrative unless sourced.
- Stage totals do not represent daily weather or within-stage event timing.
- Stage-factor multiplication is a simplified composition and is not an implementation of FAO CROPWAT or AquaCrop.
- The C++17 executable continues as an aggregate-mode reference; advanced stage analysis runs through Python.
- No public deployment, authentication, or data persistence was added.

## Verification

- Previous v1.0 Python 3.11–3.13 matrix, C++17 build/tests, and Docker health endpoint passed on their respective GitHub Actions runs.
- v2.0 unit, CLI, and HTTP tests plus staged/comparison sample commands have been added to the workflow.
- Current v2.0 GitHub Actions runs were queued at the last check; no v2.0 pass claim is made until the final head is green.
- Node syntax check is part of CI. Browser-level click/visual tests have not been performed.
- No independent agronomic field calibration has been performed.

## Next steps

1. Verify all Python matrix jobs, all 32 Python tests, and staged/comparison/sensitivity CLI sample commands.
2. Verify native build and Docker image health endpoint.
3. Fix any real CI failures without relaxing tests.
4. Run real browser-level interactions when a browser test runner is available.
5. Complete crop- and region-specific empirical calibration before using outputs as predictive guidance.
6. Create a 2.0.0 release/tag through a GitHub action that exposes tag creation.
