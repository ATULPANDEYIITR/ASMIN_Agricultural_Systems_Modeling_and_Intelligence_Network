"""Dependency-free HTTP server for the ASMIN dashboard and analysis APIs."""
from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from asmin import __version__
from asmin.engine import (
    FieldScenario,
    compare_scenarios,
    sensitivity_analysis,
    simulate,
)

STATIC_FILES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/index.html": ("index.html", "text/html; charset=utf-8"),
    "/styles.css": ("styles.css", "text/css; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
}
MAX_BODY_BYTES = 65_536


class ASMINHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


class ASMINRequestHandler(BaseHTTPRequestHandler):
    server_version = "ASMIN/2.0"
    sys_version = ""

    def _send(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; style-src 'self'; script-src 'self'; connect-src 'self'; "
            "img-src 'self' data:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'",
        )
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        self._send(
            status,
            json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            "application/json; charset=utf-8",
        )

    def _read_json_body(self) -> Any:
        if self.headers.get("Transfer-Encoding"):
            raise ValueError("transfer-encoded request bodies are not supported")
        if self.headers.get_content_type() != "application/json":
            raise TypeError("Content-Type must be application/json")
        raw_length = self.headers.get("Content-Length")
        if raw_length is None:
            raise LookupError("Content-Length is required")
        try:
            length = int(raw_length)
        except ValueError as exc:
            raise ValueError("invalid Content-Length") from exc
        if length < 0:
            raise ValueError("invalid Content-Length")
        if length > MAX_BODY_BYTES:
            raise OverflowError(f"request body exceeds {MAX_BODY_BYTES} bytes")
        try:
            return json.loads(self.rfile.read(length).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError(f"invalid JSON request: {exc}") from exc

    def do_GET(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler API
        path = urlsplit(self.path).path
        if path == "/api/health":
            self._send_json(
                200,
                {
                    "status": "ok",
                    "service": "ASMIN",
                    "version": __version__,
                    "model_version": "2.0.0",
                    "capabilities": ["aggregate", "stage-resolved", "comparison", "sensitivity"],
                },
            )
            return
        entry = STATIC_FILES.get(path)
        if entry is None:
            self._send_json(404, {"error": "resource not found"})
            return
        filename, content_type = entry
        asset = Path(__file__).resolve().parent / "static" / filename
        try:
            body = asset.read_bytes()
        except OSError:
            self._send_json(500, {"error": "dashboard asset unavailable"})
            return
        self._send(200, body, content_type)

    def do_POST(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler API
        path = urlsplit(self.path).path
        if path not in {"/api/simulate", "/api/compare", "/api/sensitivity"}:
            self._send_json(404, {"error": "resource not found"})
            return
        try:
            payload = self._read_json_body()
            if path == "/api/simulate":
                report = simulate(FieldScenario.from_mapping(payload))
            elif path == "/api/compare":
                if not isinstance(payload, dict) or set(payload) != {"scenarios"}:
                    raise ValueError("comparison request must contain only a scenarios array")
                report = compare_scenarios(payload["scenarios"])
            else:
                if not isinstance(payload, dict) or not {"scenario"} <= set(payload) <= {
                    "scenario", "perturbation_fraction"
                }:
                    raise ValueError("sensitivity request requires scenario and optional perturbation_fraction")
                scenario = FieldScenario.from_mapping(payload["scenario"])
                report = sensitivity_analysis(
                    scenario, payload.get("perturbation_fraction", 0.10)
                )
        except LookupError as exc:
            self._send_json(411, {"error": str(exc)})
            return
        except OverflowError as exc:
            self._send_json(413, {"error": str(exc)})
            return
        except TypeError as exc:
            self._send_json(415, {"error": str(exc)})
            return
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
            self._send_json(400, {"error": str(exc)})
            return
        self._send_json(200, report)


def create_server(host: str = "127.0.0.1", port: int = 8000) -> ASMINHTTPServer:
    """Create, but do not start, the ASMIN HTTP server."""
    if not isinstance(host, str) or not host.strip():
        raise ValueError("host must be a non-empty string")
    if isinstance(port, bool) or not isinstance(port, int) or not 1 <= port <= 65535:
        raise ValueError("port must be an integer between 1 and 65535")
    return ASMINHTTPServer((host, port), ASMINRequestHandler)
