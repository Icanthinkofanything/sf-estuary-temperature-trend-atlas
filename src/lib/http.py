from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import requests


def http_get(url: str, params: dict[str, Any] | None = None, *, timeout_s: int = 60) -> requests.Response:
    # Simple retry for transient network issues.
    last_exc: Exception | None = None
    for attempt in range(5):
        try:
            resp = requests.get(url, params=params, timeout=timeout_s)
            resp.raise_for_status()
            return resp
        except Exception as exc:  # noqa: BLE001
            last_exc = exc
            time.sleep(1.5 * (attempt + 1))
    assert last_exc is not None
    raise last_exc


def cache_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))
