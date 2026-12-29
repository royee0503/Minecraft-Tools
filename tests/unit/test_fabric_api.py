"""P0-06：Fabric API。"""

from __future__ import annotations

import json

import pytest
from fixtures.fabric import FakeFabric
from fixtures.modrinth import FakeModrinth

from minecraft_tools.core.exceptions import DownloadError, InstallError
from minecraft_tools.providers import modrinth as api
from minecraft_tools.services import loader_manager as lm
from minecraft_tools.services import mod_manager as mm
from minecraft_tools.services import version_manager as vm

MODS = "instances/fabric-loader-1.5-1.0/mods"


class Server(FakeFabric):
    """Mojang、Fabric 與 CDN 下載。"""

    def __init__(self, modrinth):
        super().__init__()
        url = modrinth.version["files"][0]["url"]
        self.files[url] = modrinth.content


@pytest.fixture
def setup(monkeypatch):
    def build(**kwargs):
        modrinth = FakeModrinth(**kwargs)
        monkeypatch.setattr(api.SESSION, "get", modrinth.get)
        monkeypatch.setattr(api, "PROJECT_NAME_CACHE", {})
        server = Server(modrinth)
        base = vm.build_plan(server, "1.0", ("windows", "x86_64", "10.0"))
        return server, mm.add_fabric_api(lm.add_fabric(server, base))

    return build


def install(pair, root):
    server, plan = pair
    return vm.install(plan, root, session_factory=lambda: server)


def test_installs_into_isolated_mods_folder(setup, tmp_path):
    install(setup(), tmp_path)
    assert (tmp_path / MODS / "fabric-api-1.jar").read_bytes() == FakeModrinth().content
    record = json.loads((tmp_path / MODS / "installed.json").read_text(encoding="utf-8"))
    assert record == {"fabric-api": "fabric-api-1.jar"}
    assert not (tmp_path / "mods").exists()
    assert install(setup(), tmp_path) == 0


def test_other_records_preserved(setup, tmp_path):
    (tmp_path / MODS).mkdir(parents=True)
    (tmp_path / MODS / "installed.json").write_text('{"mine": "mine.jar"}', encoding="utf-8")
    install(setup(), tmp_path)
    record = json.loads((tmp_path / MODS / "installed.json").read_text(encoding="utf-8"))
    assert record == {"fabric-api": "fabric-api-1.jar", "mine": "mine.jar"}


def test_newer_version_does_not_create_duplicate(setup, tmp_path):
    install(setup(), tmp_path)
    with pytest.raises(InstallError, match="舊版"):
        install(setup(number="2"), tmp_path)
    assert [p.name for p in (tmp_path / MODS).glob("*.jar")] == ["fabric-api-1.jar"]
    (tmp_path / MODS / "fabric-api-1.jar").unlink()
    install(setup(number="2"), tmp_path)
    assert [p.name for p in (tmp_path / MODS).glob("*.jar")] == ["fabric-api-2.jar"]


@pytest.mark.parametrize("content", ["{bad", "[]", '{"fabric-api": 1}'])
def test_corrupt_record_stops_and_is_kept(setup, tmp_path, content):
    (tmp_path / MODS).mkdir(parents=True)
    (tmp_path / MODS / "installed.json").write_text(content, encoding="utf-8")
    with pytest.raises(InstallError):
        install(setup(), tmp_path)
    assert (tmp_path / MODS / "installed.json").read_text(encoding="utf-8") == content
    assert not (tmp_path / "versions").exists()


@pytest.mark.parametrize("kwargs", [
    {"game": "0.9"}, {"version_type": "beta"}, {"filename": "a.zip"},
])
def test_no_compatible_release(setup, kwargs):
    with pytest.raises(InstallError):
        setup(**kwargs)


def test_path_in_filename_is_stripped(setup):
    _, plan = setup(filename="../../evil.jar")
    assert f"{MODS}/evil.jar" in [t.path for t in plan.tasks]


def test_bad_download_leaves_no_profile_or_record(setup, tmp_path):
    server, plan = setup()
    server.files["https://cdn.example/fabric-api-1.jar"] = b"tampered"
    with pytest.raises(DownloadError):
        vm.install(plan, tmp_path, session_factory=lambda: server)
    assert not (tmp_path / MODS / "installed.json").exists()
    assert not (tmp_path / "versions" / "fabric-loader-1.5-1.0").exists()
