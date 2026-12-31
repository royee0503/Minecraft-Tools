"""P0-05：Fabric Loader。"""

from __future__ import annotations

import json

import pytest
from fixtures.fabric import FakeFabric

from minecraft_tools.core.exceptions import DownloadError, InstallError
from minecraft_tools.providers import fabric
from minecraft_tools.services import loader_manager as lm
from minecraft_tools.services import version_manager as vm

PROFILE = "versions/fabric-loader-1.5-1.0/fabric-loader-1.5-1.0.json"


def plan_for(server, wanted=None):
    base = vm.build_plan(server, "1.0", ("windows", "x86_64", "10.0"))
    return lm.add_fabric(server, base, wanted)


def install(server, root):
    return vm.install(plan_for(server), root, session_factory=lambda: server)


def test_latest_stable_chosen():
    plan = plan_for(FakeFabric())
    assert plan.loader_version == "1.5"
    assert [d.path for d in plan.documents] == [PROFILE]
    assert {t.path for t in plan.tasks if t.kind == "fabric"} == {
        "libraries/org/x/hashed/1/hashed-1.jar", "libraries/net/y/bare/2/bare-2.jar",
    }


def test_explicit_version():
    assert plan_for(FakeFabric(), "1.4").loader_version == "1.4"


@pytest.mark.parametrize("server, wanted", [
    (FakeFabric(), "9.9"),
    (FakeFabric(loaders=()), None),
    (FakeFabric(loaders=(("2.0-beta", False),)), None),
    (FakeFabric(profile={"inheritsFrom": "2.0"}), None),
    (FakeFabric(profile={"id": "../evil"}), None),
    (FakeFabric(profile={"libraries": [{"name": "a:..:1"}]}), None),
    (FakeFabric(profile={"libraries": [{"name": "a:b:1", "url": "http://x/"}]}), None),
])
def test_rejected(server, wanted):
    with pytest.raises(InstallError):
        plan_for(server, wanted)


def test_unsupported_game_version_is_http_400():
    server = FakeFabric()
    server.status[f"{fabric.META_URL}/versions/loader/1.0"] = 400
    with pytest.raises(InstallError, match="不支援"):
        plan_for(server)


def test_missing_checksum_fails():
    server = FakeFabric()
    del server.files[f"{fabric.MAVEN_URL}net/y/bare/2/bare-2.jar.sha1"]
    with pytest.raises(InstallError):
        plan_for(server)


def test_install_then_rerun_ignores_timestamps(tmp_path):
    assert install(FakeFabric(stamp="t1"), tmp_path) == 9
    before = (tmp_path / PROFILE).read_bytes()
    assert install(FakeFabric(stamp="t2"), tmp_path) == 0
    assert (tmp_path / PROFILE).read_bytes() == before
    assert not list(tmp_path.rglob("*.part"))


@pytest.mark.parametrize("content", [b"{bad", b"[]", json.dumps({"id": "mine"}).encode()])
def test_modified_profile_is_conflict(tmp_path, content):
    path = tmp_path / PROFILE
    path.parent.mkdir(parents=True)
    path.write_bytes(content)
    with pytest.raises(InstallError, match="不符"):
        install(FakeFabric(), tmp_path)
    assert path.read_bytes() == content
    assert not (tmp_path / "libraries").exists()


def test_library_failure_leaves_no_profile(tmp_path):
    server = FakeFabric()
    plan = plan_for(server)
    del server.files[f"{fabric.MAVEN_URL}org/x/hashed/1/hashed-1.jar"]
    with pytest.raises(DownloadError):
        vm.install(plan, tmp_path, session_factory=lambda: server)
    assert not (tmp_path / PROFILE).exists()
