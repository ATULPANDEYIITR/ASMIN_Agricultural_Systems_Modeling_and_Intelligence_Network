# ASMIN 2.0 — Agricultural Systems Modeling and Intelligence Network

ASMIN is a lightweight agricultural scenario-planning application. It estimates seasonal field water sufficiency, nitrogen sufficiency, indicative crop yield, field production, irrigation volumes, and crop-water productivity from explicit user-supplied inputs.

The repository contains a responsive browser dashboard, a Python command-line application and HTTP API, and a dependency-free C++17 reference calculator.

> **Model boundary:** ASMIN 1.0 is an educational and exploratory scenario model. Its yield response is a transparent heuristic, not a validated crop forecast, fertilizer prescription, irrigation recommendation, or substitute for local agronomic advice. Review [the model assumptions](docs/MODEL_ASSUMPTIONS.md) before interpreting results.

## Product capabilities

- Edit field, crop, seasonal weather, irrigation, soil-water, and nitrogen parameters in a responsive dashboard.
- Recalculate scenario outputs through a JSON HTTP endpoint.
- Validate structured scenario files and produce table or JSON reports from the CLI.
- Inspect the water balance, nitrogen sufficiency, indicative yield, total production, water deficit/surplus, irrigation volume, and water productivity.
- Switch between the original seasonal aggregate calculation and a stage-resolved soil-water bucket with period-specific ET₀, Kc, rainfall, irrigation, and yield-response factors.
- Compare two to twelve named scenarios and rank their indicative yield outcomes.
- Run deterministic one-at-a-time sensitivity analysis across six core inputs.
- Run the legacy seasonal aggregate calculation from a native C++17 reference executable. Stage-resolved analysis, comparison, and sensitivity run through the Python engine.
- Use a standard-library-only Python runtime, automated tests, GitHub Actions CI, and a non-root Docker image.

## Requirements

- Python 3.11 or newer.
- A C++17 compiler and CMake 3.20+ for the native executable.
- Docker Engine only if using the container workflow.

There are no third-party Python runtime dependencies.

## Quick start

### 1. Create an environment

Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e .
```

Windows PowerShell:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e .
```

For an offline or source-only run, skip package installation and prefix each command below with `python main.py` instead of using the installed `asmin` entry point. For example, use `python main.py validate --input data/example_scenario.json
python main.py validate --input data/example_staged_scenario.json
python main.py compare --input data/example_comparison.json
python main.py sensitivity --input data/example_staged_scenario.json`.

### 2. Validate and simulate the example

```bash
asmin validate --input data/example_scenario.json
asmin simulate --input data/example_scenario.json
asmin simulate --input data/example_scenario.json --format json --output output/example-report.json
asmin validate --input data/example_staged_scenario.json
asmin simulate --input data/example_staged_scenario.json
asmin compare --input data/example_comparison.json
asmin sensitivity --input data/example_staged_scenario.json --perturbation 0.10
```

The JSON report contains the original scenario, model/version metadata, calculated metrics, optional stage diagnostics, and interpretation warnings. The stage example is explicitly illustrative; use locally sourced stage values and Ky parameters.

### 3. Start the dashboard

```bash
asmin serve --host 127.0.0.1 --port 8000
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). The dashboard submits scenario values to the local ASMIN service and renders the returned model results.

When running directly from source without installation:

```bash
python main.py serve --host 127.0.0.1 --port 8000
```

### 4. Run the native C++ calculator

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release
ctest --test-dir build -C Release --output-on-failure
./build/asmin-native
```

Windows users can run the executable from the generated build directory, for example `build\Release\asmin-native.exe` with a Visual Studio generator.

The native calculator implements the aggregate reference mode and accepts the following overrides; stage-resolved inputs and analysis commands use the Python engine. All other native values use the documented example defaults:

```bash
./build/asmin-native --area-ha 12 --rainfall-mm 420 --irrigation-mm 150 --soil-n 55 --fertilizer-n 100
```

## Scenario input

A scenario is one JSON object. All fields are required and unknown fields are rejected so spelling mistakes do not silently change a run.

| Field | Unit | Meaning |
|---|---:|---|
| `field_name` | text | Descriptive field identifier |
| `crop_name` | text | Crop label |
| `area_ha` | ha | Field area; must be positive |
| `yield_potential_t_ha` | t/ha | User-supplied attainable-yield reference |
| `seasonal_et0_mm` | mm | Seasonal reference evapotranspiration |
| `crop_coefficient` | ratio | Seasonal crop coefficient |
| `seasonal_rainfall_mm` | mm | Seasonal rainfall |
| `rainfall_effectiveness_fraction` | 0–1 | Fraction of rainfall counted as effective |
| `applied_irrigation_mm` | mm | Gross applied irrigation depth |
| `irrigation_efficiency_fraction` | 0–1 | Fraction of applied irrigation counted as effective |
| `initial_available_soil_water_mm` | mm | Plant-available water at the start of the modeled period |
| `soil_water_capacity_mm` | mm | Maximum available-water storage represented by this input |
| `soil_available_n_kg_ha` | kg N/ha | User-supplied available soil nitrogen |
| `fertilizer_n_kg_ha` | kg N/ha | Applied fertilizer nitrogen |
| `fertilizer_n_recovery_fraction` | 0–1 | Fraction of fertilizer nitrogen counted as recovered |
| `crop_n_requirement_kg_ha` | kg N/ha | User-supplied crop nitrogen requirement; must be positive |

The example data is illustrative, not a regional default. Replace it with values that have a defensible source and matching units.
### Optional stage-resolved model

Add a `crop_stages` array to a scenario to enable the ordered soil-water bucket. Each stage requires:

| Stage field | Unit | Meaning |
|---|---:|---|
| `name` | text | Unique development-stage label |
| `days` | days | Stage duration; all stages together may not exceed 366 days |
| `et0_mm` | mm | Reference ET total for this stage |
| `crop_coefficient` | ratio | Stage crop coefficient (Kc) |
| `rainfall_mm` | mm | Rainfall total during this stage |
| `rainfall_effectiveness_fraction` | 0–1 | Effective rainfall fraction |
| `irrigation_mm` | mm | Gross applied irrigation during this stage |
| `irrigation_efficiency_fraction` | 0–1 | Effective irrigation fraction |
| `ky` | ratio | User-supplied stage yield-response factor |

When `crop_stages` is present, stage ET₀, Kc, rainfall and irrigation values are authoritative for the staged calculation; the legacy seasonal values remain required for backwards-compatible input contracts but are not used as staged water totals. Stage weather and water inputs are period totals distributed uniformly across the entered number of days; they are not observed daily time series. Up to eight ordered stages are accepted. See [the staged example](data/example_staged_scenario.json) and [model assumptions](docs/MODEL_ASSUMPTIONS.md).


## HTTP API

The local server exposes:

- `GET /api/health` — service status and version.
- `POST /api/simulate` — accepts one scenario JSON object and returns the simulation report.
- `POST /api/compare` — accepts `{ "scenarios": [{ "name": "Baseline", "scenario": { ... } }, ...] }` and ranks 2–12 scenarios against the first entry.
- `POST /api/sensitivity` — accepts `{ "scenario": { ... }, "perturbation_fraction": 0.10 }` and evaluates independent low/high changes to six parameters.

The API accepts `Content-Type: application/json` and limits request bodies to 65,536 bytes. Invalid or incomplete scenarios return an HTTP 400 response with an `error` field. Unsupported routes return 404.

## Configuration

The server reads `ASMIN_HOST` and `ASMIN_PORT` from process environment variables. Command-line options override their defaults:

```bash
ASMIN_HOST=127.0.0.1 ASMIN_PORT=8000 python main.py serve
```

See [.env.example](.env.example) for the documented variable names. The application does not load dotenv files automatically; export the values in your shell or provide them through your container/orchestrator.

By default, the server binds to loopback (127.0.0.1). For container use, bind to 0.0.0.0 inside the container and publish the port only on a trusted network.

## Architecture

- `asmin/engine.py` — immutable input models, aggregate and stage-resolved calculations, scenario ranking, sensitivity analysis, and result metadata.
- `asmin/cli.py` — command parsing, scenario loading, table output, JSON export, and server startup.
- `asmin/server.py` — allow-listed static asset serving, health endpoint, bounded JSON API, and security response headers.
- `asmin/static/` — accessible responsive dashboard assets.
- `main.cpp` — standalone C++17 scenario calculator.
- `tests/` — model unit tests, CLI tests, and HTTP integration tests.
- `.github/workflows/ci.yml` — Python and CMake build/test jobs.

See [architecture](docs/ARCHITECTURE.md), [model assumptions](docs/MODEL_ASSUMPTIONS.md), and [deployment notes](docs/DEPLOYMENT.md).

## Tests and quality checks

```bash
python -m compileall -q asmin tests main.py
python -m unittest discover -s tests -v
python main.py validate --input data/example_scenario.json
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release
ctest --test-dir build -C Release --output-on-failure
```

GitHub Actions tests Python 3.11, 3.12, and 3.13; installs the package; runs the unit and HTTP integration suite; validates the example; checks CLI and browser JavaScript syntax; builds and tests the C++17 target (including invalid-input rejection); and builds and smoke-tests the Docker image on pushes to `main` and pull requests.

## Deployment

A container image can be built and run without a paid service:

```bash
docker build -t asmin:local .
docker run --rm -p 127.0.0.1:8000:8000 asmin:local
```

The image runs as a non-root user and includes an HTTP health check. See [deployment notes](docs/DEPLOYMENT.md) for network and reverse-proxy considerations.

No cloud deployment target or production credentials were present in the repository configuration, so no public hosted instance is claimed.

## Security and operational notes

- No credentials, external API tokens, or production datasets are required.
- Scenario files are treated as untrusted input and validated before calculations.
- The HTTP server serves only explicitly mapped static paths; it does not expose arbitrary filesystem paths.
- The local HTTP server does not implement authentication or TLS. Do not expose it directly to the public internet. Place it behind a trusted reverse proxy with TLS and access control before any shared deployment.
- Input values are not saved by the application. JSON output is written only when a CLI output path is supplied.

## Troubleshooting

- **`asmin` is not found:** activate the virtual environment and run `python -m pip install -e .`, or use `python main.py`.
- **Port is already in use:** select another port with `--port` or `ASMIN_PORT`.
- **Dashboard does not load:** confirm the Python process is running and that the browser uses the same host and port.
- **Scenario rejected:** check all required keys, numeric units, fractions in the 0–1 range, positive capacity/requirements, and the initial-soil-water capacity constraint.
- **CMake cannot find a compiler:** install a C++17-capable compiler and CMake 3.20 or newer.

## Project status

ASMIN 2.0 is an advanced scenario-analysis prototype with aggregate and stage-resolved water modelling, scenario comparisons, deterministic sensitivity analysis, a browser dashboard, CLI, HTTP APIs, automated tests, CI, and container packaging. Stage factors and input profiles remain user-supplied and uncalibrated. Daily weather simulation, full crop-growth physiology, empirical crop calibration, persistent field records, user authentication, and production hosting remain outside this release.
