from __future__ import annotations

import json
import sys
import time
import urllib.request


BASE_URL = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"


def request(path: str, method: str = "GET", payload: dict | None = None):
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        f"{BASE_URL}{path}",
        data=data,
        method=method,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=5) as response:
        return json.loads(response.read().decode("utf-8"))


def main() -> int:
    health = request("/api/health")
    assert health["status"] == "ok"

    session = request("/api/sessions", method="POST", payload={})
    session_id = session["session_id"]
    request(f"/api/sessions/{session_id}/start", method="POST")
    time.sleep(0.1)
    summary = request(f"/api/sessions/{session_id}")
    assert summary["active"] is True
    request(f"/api/sessions/{session_id}/stop", method="POST")
    print(f"smoke ok: {session_id}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

