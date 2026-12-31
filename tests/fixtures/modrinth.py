"""假的 Modrinth：只回應 Fabric API 查詢與下載。"""

from __future__ import annotations

import io
import json
import zipfile

from conftest import FakeResponse, file_info, mod_version

CDN = "https://cdn.example/"


def jar(tag, requirement=">=1.0"):
    """含 fabric.mod.json 的最小模組 jar；相同參數產生相同內容。"""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        metadata = {"id": tag, "depends": {"fabricloader": requirement}}
        archive.writestr(zipfile.ZipInfo("fabric.mod.json"), json.dumps(metadata))
    return buffer.getvalue()


class FakeModrinth:
    def __init__(self, number="1", game="1.0", filename=None, requirement=">=1.0", **extra):
        self.content = jar(f"fabric-api-{number}", requirement)
        info = file_info(self.content, filename or f"fabric-api-{number}.jar")
        self.version = mod_version(
            info, id=f"v{number}", project_id="P7", version_number=number,
            game_versions=[game], loaders=["fabric"], **extra,
        )

    def get(self, url, **kwargs):
        if url.endswith("/project/fabric-api/version"):
            wanted = kwargs["params"]["game_versions"]
            matches = [self.version] if self.version["game_versions"][0] in wanted else []
            return FakeResponse(json_data=matches)
        if url.endswith("/projects"):
            return FakeResponse(json_data=[{"id": "P7", "title": "Fabric API 🧵"}])
        return FakeResponse(404)
