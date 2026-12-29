"""基準測試共用設定：禁止真實網路，所有 I/O 只能落在 tmp_path。"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest
import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


@pytest.fixture(autouse=True)
def isolate(monkeypatch, tmp_path):
    def no_network(*args, **kwargs):
        raise AssertionError(f"測試嘗試連線網路：{args[1:]}")

    monkeypatch.setattr(requests.sessions.Session, "request", no_network)
    monkeypatch.setattr("time.sleep", lambda seconds: None)
    for name in ("HOME", "USERPROFILE"):
        monkeypatch.setenv(name, str(tmp_path / "home"))


class FakeResponse:
    def __init__(self, status=200, json_data=None, content=b"", headers=None, text=None):
        self.status_code = status
        self.headers = headers or {}
        self.content = content
        self._json = json_data
        self.text = text if text is not None else json.dumps(json_data, default=str)

    def json(self):
        if isinstance(self._json, Exception):
            raise self._json
        return self._json

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}")

    def iter_content(self, chunk_size):
        for start in range(0, len(self.content), chunk_size):
            yield self.content[start:start + chunk_size]

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def file_info(content=b"jar-bytes", filename="mod-1.jar", **extra):
    info = {
        "filename": filename,
        "url": f"https://cdn.example/{filename}",
        "size": len(content),
        "hashes": {"sha512": hashlib.sha512(content).hexdigest()},
        "primary": True,
    }
    info.update(extra)
    return info


def mod_version(info=None, **extra):
    version = {
        "version_type": "release",
        "version_number": "1.0",
        "date_published": "2026-01-01",
        "files": [info or file_info()],
        "dependencies": [],
    }
    version.update(extra)
    return version
