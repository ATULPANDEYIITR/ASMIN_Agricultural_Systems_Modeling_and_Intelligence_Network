import json
from pathlib import Path
import socket
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from asmin.server import create_server

ROOT = Path(__file__).resolve().parents[1]
SCENARIO = json.loads((ROOT / "data" / "example_scenario.json").read_text(encoding="utf-8"))


class ServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        cls.server = create_server("127.0.0.1", port)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base_url = "http://127.0.0.1:" + str(port)

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def test_health_endpoint(self):
        with urlopen(self.base_url + "/api/health", timeout=3) as response:
            payload = json.loads(response.read().decode("utf-8"))
            self.assertEqual(response.status, 200)
            self.assertEqual(payload["status"], "ok")

    def test_dashboard_security_headers(self):
        with urlopen(self.base_url + "/", timeout=3) as response:
            self.assertIn("ASMIN", response.read().decode("utf-8"))
            self.assertEqual(response.headers.get("X-Frame-Options"), "DENY")
            self.assertIn("Content-Security-Policy", response.headers)

    def test_simulation_endpoint(self):
        request = Request(self.base_url + "/api/simulate", data=json.dumps(SCENARIO).encode("utf-8"),
                          headers={"Content-Type": "application/json"}, method="POST")
        with urlopen(request, timeout=3) as response:
            payload = json.loads(response.read().decode("utf-8"))
            self.assertEqual(response.status, 200)
            self.assertIn("estimated_yield_t_ha", payload["metrics"])

    def test_invalid_scenario_returns_400(self):
        request = Request(self.base_url + "/api/simulate", data=b'{"field_name":"incomplete"}',
                          headers={"Content-Type": "application/json"}, method="POST")
        with self.assertRaises(HTTPError) as raised:
            urlopen(request, timeout=3)
        self.assertEqual(raised.exception.code, 400)

    def test_unknown_route_returns_404(self):
        with self.assertRaises(HTTPError) as raised:
            urlopen(self.base_url + "/private/file", timeout=3)
        self.assertEqual(raised.exception.code, 404)


if __name__ == "__main__":
    unittest.main()
