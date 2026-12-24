# Architecture

## Overview

ASMIN 1.0 is a small, deterministic scenario tool with three entry surfaces over one documented model concept:

1. **Browser dashboard** — semantic HTML, responsive CSS, and plain JavaScript collect inputs and render results.
2. **Python application** — validates a scenario, runs the seasonal model, exposes the JSON API, and supports CLI reports.
3. **C++17 reference executable** — runs a compact native calculation using the same example defaults and response relationship.

There is no database, queue, external API dependency, tracking service, or third-party Python runtime package.

## Component map

| Component | Responsibility |
|---|---|
| `asmin/engine.py` | Immutable input contract, validation, deterministic water/nitrogen/yield calculations |
| `asmin/cli.py` | Scenario file loading, validation, table/JSON output, server startup |
| `asmin/server.py` | Allow-listed static routes, health endpoint, bounded JSON simulation endpoint |
| `asmin/static/` | Browser interface and client-side presentation |
| `main.py` | Source checkout entry point |
| `main.cpp` | Native C++17 reference calculator |
| `data/example_scenario.json` | Reproducible example inputs |
| `tests/` | Model unit, CLI subprocess, and HTTP integration tests |
| `.github/workflows/ci.yml` | Python and CMake build/test automation |

## Request flow

1. A user enters field, crop, water, and nitrogen parameters in the dashboard or provides a JSON file to the CLI.
2. The request is checked for required keys, unexpected keys, data types, finite numeric values, non-negative values, positive denominators, bounded efficiency fractions, and the soil-water-capacity constraint.
3. A validated immutable `FieldScenario` is passed to `simulate()`.
4. The engine returns model metadata, the echoed input scenario, named metrics, optional per-stage diagnostics, and interpretation warnings. Analysis APIs return ranked scenario rows or one-at-a-time sensitivity rows.
5. The browser formats the response; the CLI prints a table or JSON and can write a JSON report to a user-selected path.

The web server does not have a separate calculation implementation. Dashboard and API results come from the Python engine.

## API contract

- `GET /api/health`: returns `status`, `service`, and `version`.
- `POST /api/simulate`: accepts one JSON object matching `FieldScenario` and returns the complete simulation report.
- `POST /api/compare`: accepts 2–12 named scenarios and ranks their outputs against the first submitted baseline.
- `POST /api/sensitivity`: accepts a scenario and optional perturbation fraction (0.01–0.50) and returns six deterministic low/high input tests.
- JSON request body limit: 65,536 bytes.
- Unsupported content types return 415; missing length returns 411; malformed or invalid scenarios return 400; unknown routes return 404.

Static file serving uses an explicit URL-to-filename allow-list. The server does not join arbitrary URL paths to a filesystem root.

## Security boundaries

- Default bind address is loopback (127.0.0.1).
- The HTTP layer sends CSP, X-Content-Type-Options, X-Frame-Options, Referrer-Policy, Permissions-Policy, and no-store headers.
- API input is size-bounded and validated before model execution.
- No upload, shell execution, arbitrary file read, persistent user storage, or credential access route exists.
- The built-in server has no authentication or TLS. Shared or public hosting requires an authenticated TLS reverse proxy and suitable network controls.

## Operational choices

- The Python runtime uses only the standard library to avoid dependency drift and supply-chain exposure in the core engine.
- The immutable dataclass prevents scenario values being changed during a run.
- The model is deterministic so that identical inputs produce identical outputs.
- The C++ executable is a reference calculator, not a separately calibrated scientific model.
- The app is stateless; persistence and user accounts are excluded from this release.
