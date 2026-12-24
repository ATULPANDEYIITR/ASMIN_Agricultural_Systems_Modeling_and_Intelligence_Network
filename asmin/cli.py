"""Command-line interface for ASMIN."""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import sys
from typing import Any
from asmin import __version__
from asmin.engine import FieldScenario, simulate

MAX_SCENARIO_BYTES = 65_536


def load_scenario(path: str | Path) -> FieldScenario:
    source = Path(path)
    if source.stat().st_size > MAX_SCENARIO_BYTES:
        raise ValueError(f"scenario file exceeds {MAX_SCENARIO_BYTES} bytes")
    try:
        data = json.loads(source.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid JSON at line {exc.lineno}, column {exc.colno}") from exc
    return FieldScenario.from_mapping(data)


def format_table(report: dict[str, Any]) -> str:
    m = report["metrics"]
    rows = (
        ("Estimated yield", f'{m["estimated_yield_t_ha"]:.2f} t/ha'),
        ("Estimated production", f'{m["estimated_production_t"]:.2f} t'),
        ("Water sufficiency", f'{m["water_sufficiency_pct"]:.1f}%'),
        ("Nitrogen sufficiency", f'{m["nitrogen_sufficiency_pct"]:.1f}%'),
        ("Seasonal water deficit", f'{m["water_deficit_mm"]:.1f} mm'),
        ("Water productivity", f'{m["water_productivity_kg_m3"]:.2f} kg/m3'),
        ("Gross irrigation volume", f'{m["irrigation_volume_m3"]:.0f} m3'),
    )
    width = max(len(label) for label, _ in rows)
    lines = [f'ASMIN scenario: {report["scenario"]["field_name"]} / {report["scenario"]["crop_name"]}',
             "-" * (width + 26)]
    lines.extend(f"{label:<{width}}  {value}" for label, value in rows)
    lines.extend(("", "Model warnings:"))
    lines.extend(f"- {warning}" for warning in report["warnings"])
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="asmin", description="Agricultural Systems Modeling and Intelligence Network")
    parser.add_argument("--version", action="version", version=f"ASMIN {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    sim = commands.add_parser("simulate", help="run a field scenario")
    sim.add_argument("--input", required=True, help="path to scenario JSON")
    sim.add_argument("--format", choices=("table", "json"), default="table")
    sim.add_argument("--output", help="optional path for a JSON report")
    val = commands.add_parser("validate", help="validate scenario JSON")
    val.add_argument("--input", required=True, help="path to scenario JSON")
    serve = commands.add_parser("serve", help="start the browser dashboard")
    serve.add_argument("--host", default=os.environ.get("ASMIN_HOST", "127.0.0.1"))
    serve.add_argument("--port", type=int, default=int(os.environ.get("ASMIN_PORT", "8000")))
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "validate":
            scenario = load_scenario(args.input)
            print(f"Valid scenario: {scenario.field_name} / {scenario.crop_name}")
            return 0
        if args.command == "simulate":
            report = simulate(load_scenario(args.input))
            encoded = json.dumps(report, indent=2, ensure_ascii=False) + "\n"
            if args.output:
                Path(args.output).write_text(encoded, encoding="utf-8")
                print(f"JSON report saved to {args.output}")
            print(encoded, end="") if args.format == "json" else print(format_table(report))
            return 0
        if args.command == "serve":
            if not 1 <= args.port <= 65535:
                raise ValueError("port must be between 1 and 65535")
            from asmin.server import create_server
            server = create_server(args.host, args.port)
            print(f"ASMIN dashboard running at http://{args.host}:{args.port}")
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                print("\nShutting down ASMIN.")
            finally:
                server.server_close()
            return 0
        parser.error("a command is required")
    except (OSError, ValueError, TypeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
