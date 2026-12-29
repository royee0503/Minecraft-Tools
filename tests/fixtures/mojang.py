"""假的 Mojang 伺服器：一個最小版本的 manifest、版本 JSON、資源與函式庫。"""

from __future__ import annotations

import hashlib
import json

from conftest import FakeResponse

from minecraft_tools.providers import mojang

BASE = "https://example.invalid"


class FakeMojang:
    def __init__(self, version="1.0", library_path="a/lib.jar", extra_libraries=()):
        self.files, self.requests = {}, []
        asset = self.add("asset", b"asset-bytes")
        index = self.add("index", json.dumps({"objects": {
            name: {"hash": asset["sha1"], "size": asset["size"]} for name in ("one", "dup")
        }}).encode())
        self.files[f"{mojang.ASSET_URL}/{asset['sha1'][:2]}/{asset['sha1']}"] = b"asset-bytes"
        libraries = [
            {"name": "lib", "downloads": {"artifact": dict(
                self.add("lib", b"library"), path=library_path)}},
            {"name": "mac-only", "rules": [{"action": "allow", "os": {"name": "osx"}}],
             "downloads": {"artifact": dict(self.add("mac", b"mac"), path="m/mac.jar")}},
            *extra_libraries,
        ]
        meta = self.add("version", json.dumps({
            "id": version,
            "assetIndex": dict(index, id="1"),
            "javaVersion": {"majorVersion": 21},
            "libraries": libraries,
            "downloads": {"client": self.add("client", b"client-jar")},
            "logging": {"client": {"file": dict(self.add("log", b"<xml/>"), id="log.xml")}},
        }).encode())
        self.files[mojang.MANIFEST_URL] = json.dumps(
            {"versions": [dict(meta, id=version)]}
        ).encode()

    def add(self, name, content):
        url = f"{BASE}/{name}"
        self.files[url] = content
        return {"url": url, "sha1": hashlib.sha1(content).hexdigest(), "size": len(content)}

    def get(self, url, **kwargs):
        self.requests.append(url)
        if url not in self.files:
            return FakeResponse(404)
        content = self.files[url]
        return FakeResponse(content=content, json_data={})
