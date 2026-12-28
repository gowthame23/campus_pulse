"""CORS must not trust private-network origins in production.

Outside production, any http://localhost / 10.x / 172.16-31.x / 192.168.x origin
is allowed so local and LAN dev servers work. In production that would let
anyone on the same network (e.g. campus Wi-Fi) host a page that makes
credentialed requests with a visitor's session, so only CORS_ORIGINS count.

api.main reads ENVIRONMENT at import time, so each case runs in a fresh
Python process.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent

PROBE = r"""
import json, sys
from fastapi.testclient import TestClient
from api.main import app

client = TestClient(app)
result = {}
for origin in sys.argv[1:]:
    r = client.options(
        "/health",
        headers={"Origin": origin, "Access-Control-Request-Method": "GET"},
    )
    result[origin] = r.headers.get("access-control-allow-origin")
print("RESULT=" + json.dumps(result))
"""

ALLOWED = "https://campus.example.edu"
LAN = "http://192.168.1.50:5173"
LOCAL = "http://localhost:5173"


def _probe(environment, tmp_path):
    env = dict(os.environ)
    env.update(
        {
            "ENVIRONMENT": environment,
            "CORS_ORIGINS": ALLOWED,
            "DATABASE_PATH": str(tmp_path / "cors_probe.db"),
            "RUN_SCHEDULER": "false",
            "RELOAD": "false",
            "PYTHONDONTWRITEBYTECODE": "1",
        }
    )
    out = subprocess.run(
        [sys.executable, "-c", PROBE, ALLOWED, LAN, LOCAL],
        cwd=BACKEND_DIR,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    line = next(
        (l for l in out.stdout.splitlines() if l.startswith("RESULT=")), None
    )
    assert line, f"probe failed:\nSTDOUT:\n{out.stdout[-2000:]}\nSTDERR:\n{out.stderr[-2000:]}"
    return json.loads(line[len("RESULT="):])


def test_production_rejects_private_network_origins(tmp_path):
    result = _probe("production", tmp_path)
    assert result[ALLOWED] == ALLOWED
    assert result[LAN] is None
    assert result[LOCAL] is None


def test_development_still_allows_local_dev_servers(tmp_path):
    result = _probe("development", tmp_path)
    assert result[ALLOWED] == ALLOWED
    assert result[LAN] == LAN
    assert result[LOCAL] == LOCAL
