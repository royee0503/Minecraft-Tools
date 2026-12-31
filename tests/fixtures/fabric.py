"""在假的 Mojang 伺服器上加上 Fabric Meta 與 Maven。"""

from __future__ import annotations

import hashlib
import json

from conftest import FakeResponse

from fixtures.mojang import FakeMojang
from minecraft_tools.providers import fabric


class FakeFabric(FakeMojang):
    def __init__(self, loaders=(("2.0-beta", False), ("1.5", True), ("1.4", False)),
                 profile=None, stamp="t1"):
        super().__init__()
        self.status = {}
        base = f"{fabric.META_URL}/versions/loader/1.0"
        self.files[base] = json.dumps(
            [{"loader": {"version": v, "stable": s}} for v, s in loaders]
        ).encode()
        hashed = {"name": "org.x:hashed:1", "url": fabric.MAVEN_URL,
                  "sha1": hashlib.sha1(b"hashed").hexdigest(), "size": 6}
        bare = {"name": "net.y:bare:2", "url": fabric.MAVEN_URL}
        self.files[f"{fabric.MAVEN_URL}org/x/hashed/1/hashed-1.jar"] = b"hashed"
        url = f"{fabric.MAVEN_URL}net/y/bare/2/bare-2.jar"
        self.files[url] = b"bare"
        self.files[url + ".sha1"] = hashlib.sha1(b"bare").hexdigest().encode()
        for version, _ in loaders:
            data = {"id": f"fabric-loader-{version}-1.0", "inheritsFrom": "1.0",
                    "releaseTime": stamp, "time": stamp, "libraries": [hashed, bare]}
            data.update(profile or {})
            self.files[f"{base}/{version}/profile/json"] = json.dumps(data).encode()

    def get(self, url, **kwargs):
        if url in self.status:
            return FakeResponse(self.status[url], content=b"[]")
        return super().get(url, **kwargs)
