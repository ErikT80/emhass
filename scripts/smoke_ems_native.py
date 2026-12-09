"""Smoke-test the real Gunicorn app against a loopback-only Home Assistant fixture."""

import hashlib
import json
import os
import secrets
import stat
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

posts = []
token = secrets.token_hex(32)
ha_token = secrets.token_hex(32)
repo = Path.cwd()


class Hass(BaseHTTPRequestHandler):
    def answer(self, data):
        data = json.dumps(data).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/api/config":
            self.answer(
                {
                    "time_zone": "Europe/Amsterdam",
                    "latitude": 52.0,
                    "longitude": 5.0,
                    "elevation": 1,
                }
            )
        else:
            self.answer([])

    def do_POST(self):
        posts.append(self.path)
        self.rfile.read(int(self.headers["Content-Length"]))
        self.answer({})

    def log_message(self, *_):
        pass


def call(path, credential=token, body=None, port=18211):
    headers = {"Authorization": f"Bearer {credential}"} if credential else {}
    if body is not None:
        headers["Content-Type"] = "application/json"
    req = Request(
        f"http://127.0.0.1:{port}{path}",
        headers=headers,
        data=json.dumps(body).encode() if body is not None else None,
    )
    try:
        with urlopen(req, timeout=30) as reply:
            raw = reply.read()
            try:
                return reply.status, json.loads(raw)
            except ValueError:
                return reply.status, raw.decode()
    except HTTPError as reply:
        return reply.code, reply.read().decode()


def ready():
    for _ in range(60):
        try:
            if call("/get-config")[0] == 200:
                return
        except (URLError, TimeoutError):
            pass
        time.sleep(0.5)
    raise RuntimeError("EMHASS never returned a valid configuration")


def checksum(path):
    return hashlib.sha256(path.read_bytes()).digest()


def main():
    with tempfile.TemporaryDirectory() as folder, ThreadingHTTPServer(("127.0.0.1", 0), Hass) as ha:
        thread = threading.Thread(target=ha.serve_forever, daemon=True)
        thread.start()
        temp = Path(folder)
        data = temp / "data"
        data.mkdir(mode=0o700)
        config = temp / "config.json"
        initial = {"optimization_time_step": 15, "continual_publish": False, "set_use_pv": False}
        config.write_text(json.dumps(initial))
        options = temp / "options.json"
        options.write_text(
            json.dumps(
                {
                    "emhass_api_token": token,
                    "hass_url": f"http://127.0.0.1:{ha.server_port}/",
                    "long_lived_token": ha_token,
                    "time_zone": "Europe/Amsterdam",
                    "Latitude": 52,
                    "Longitude": 5,
                    "Altitude": 1,
                }
            )
        )
        for name in ("params.pkl", "injection_dict.pkl"):
            (data / name).write_bytes(b"obsolete state sentinel")
        env = {
            **os.environ,
            "DATA_PATH": str(data),
            "OPTIONS_PATH": str(options),
            "CONFIG_PATH": str(config),
            "ROOT_PATH": str(repo / "src/emhass"),
            "DEFAULTS_PATH": str(repo / "src/emhass/data/config_defaults.json"),
            "ASSOCIATIONS_PATH": str(repo / "src/emhass/data/associations.csv"),
            "UV_SYSTEM_CERTS": "true",
            "IP": "127.0.0.1",
            "PORT": "18211",
            "EMHASS_URL": f"http://127.0.0.1:{ha.server_port}/",
            "EMHASS_KEY": ha_token,
            "EMHASS_INGRESS_PORT": "18212",
            "OPENBLAS_NUM_THREADS": "1",
            "OMP_NUM_THREADS": "1",
        }
        cmd = [
            sys.executable,
            "-m",
            "gunicorn",
            "emhass.web_server:app",
            "-c",
            "gunicorn.conf.py",
            "-k",
            "uvicorn.workers.UvicornWorker",
            "--control-socket",
            str(temp / "gunicorn.ctl"),
        ]

        proc = subprocess.Popen(cmd, env=env)
        try:
            ready()
            assert call("/get-config", None)[0] == 401
            assert call("/get-config", "wrong")[0] == 401
            assert call("/get-config", port=18212)[0] == 403
            assert json.loads(config.read_text()) == initial
            for name in ("params.json", "data_signing.key"):
                assert stat.S_IMODE((data / name).stat().st_mode) == 0o600
            assert not list(data.glob("*.pkl"))
            key = checksum(data / "data_signing.key")
            n = 12
            body = {
                "prediction_horizon": n,
                "set_use_pv": False,
                "set_use_battery": False,
                "number_of_deferrable_loads": 2,
                "nominal_power_of_deferrable_loads": [100, 150],
                "operating_hours_of_each_deferrable_load": [0.25, 0.25],
                "load_power_forecast": [400] * n,
                # Pre-2027 Dutch daylight net metering at €0.10/kWh wholesale.
                "load_cost_forecast": [0.25185] * n,
                "prod_price_forecast": [0.26385] * n,
            }
            code, dry = call("/api/v1/dry-run/naive-mpc-optim", body=body)
            assert code == 200 and dry["schema_version"] == "1.1", (code, dry)
            assert len(dry["plan"]) == n and dry["plan"][0]["optim_status"] == "Optimal", dry
            assert all(
                row["P_grid_pos"] > 0 and abs(row["P_grid_neg"]) < 0.01 for row in dry["plan"]
            )
            assert call("/api/v1/last-run")[1]["status"] == "no-run"
            received = call("/action/naive-mpc-optim", body=body)
            assert received[0] == 201 or received[0] == 200, str(received)[:300]
            code, last = call("/api/v1/last-run")
            assert code == 200 and last["schema_version"] == "1.1", last
            expected_version = os.environ.get("EXPECTED_EMHASS_VERSION", "0.20.0+ems1")
            assert last["emhass_version"] == expected_version, last
            assert last["status"] == "ok", last
            code, plan = call("/api/v1/plan")
            assert code == 200 and len(plan["plan"]) == n and plan["status"] == "ok", plan
            assert plan["generated_at"] == last["timestamp"]
            assert all(row["optim_status"] == "Optimal" for row in plan["plan"])
            assert not posts, posts
            code, result = call("/action/publish-data", body={})
            assert code in (200, 201) and any("/api/states" in path for path in posts), (
                code,
                result,
                posts,
            )
            assert (data / "injection_dict.json").is_file()
        finally:
            proc.terminate()
            proc.wait(timeout=30)
        proc = subprocess.Popen(cmd, env=env)
        try:
            ready()
            assert checksum(data / "data_signing.key") == key
            assert json.loads(config.read_text()) == initial
        finally:
            proc.terminate()
            proc.wait(timeout=30)
            ha.shutdown()
        print(
            "PASS authenticated dry-run, live MPC, readback, publication via local HA fixture, "
            "ingress peer refusal, config preservation, obsolete pickle cleanup, private JSON, "
            "single writer and signing key persistence"
        )


if __name__ == "__main__":
    main()
