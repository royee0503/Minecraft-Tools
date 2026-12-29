"""假的 Modrinth：只回應 Fabric API 查詢與下載。"""

from __future__ import annotations

from conftest import FakeResponse, file_info, mod_version

CDN = "https://cdn.example/"


class FakeModrinth:
    def __init__(self, number="1", game="1.0", filename=None, **extra):
        self.content = f"fabric-api-{number}".encode()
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
