"""Fabric API 與 Loader 版本的相容性檢查，以及缺陷修正的補充案例。"""

from __future__ import annotations

import pytest
from fixtures.fabric import FakeFabric
from fixtures.modrinth import FakeModrinth, jar

from minecraft_tools.core.exceptions import InstallError
from minecraft_tools.providers import modrinth as api
from minecraft_tools.services import install_transaction as tx
from minecraft_tools.services import launcher_manager
from minecraft_tools.services import loader_manager as lm
from minecraft_tools.services import mod_manager as mm
from minecraft_tools.services import version_manager as vm
from minecraft_tools.services.loader_requirements import loader_problem, satisfies


@pytest.mark.parametrize("version, requirement, expected", [
    ("0.16.9", ">=0.16.9", True),
    ("0.14.0", ">=0.16.9", False),
    ("0.20.1", ">=0.16.9", True),       # 依數字比較，不是字串
    ("0.16.9-beta.1", ">=0.16.9", False),
    ("0.16.9-beta.1", ">=0.16.9-", True),
    ("0.17.0", ">=0.16 <0.17", False),
    ("0.16.5", ">=0.16 <0.17", True),
    ("0.16.5", "0.16.x", True),
    ("0.17.0", "0.16.x", False),
    ("0.16.5", "~0.16.0", True),
    ("0.17.0", "~0.16.0", False),
    ("0.16.5", "^0.1.0", True),
    ("0.16.5", "*", True),
    ("0.15.0", ["0.15.0", ">=0.17"], True),
    ("0.16.0", ["0.15.0", ">=0.17"], False),
])
def test_predicates(version, requirement, expected):
    assert satisfies(version, requirement) is expected


@pytest.mark.parametrize("content", [b"not a zip", jar("x", "newest")])
def test_unreadable_requirement_stops(tmp_path, content):
    path = tmp_path / "x.jar"
    path.write_bytes(content)
    assert "無法確認" in loader_problem(path, "1.5")


def build(monkeypatch, requirement):
    modrinth = FakeModrinth(requirement=requirement)
    monkeypatch.setattr(api.SESSION, "get", modrinth.get)
    monkeypatch.setattr(api, "PROJECT_NAME_CACHE", {})
    server = FakeFabric()
    server.files[modrinth.version["files"][0]["url"]] = modrinth.content
    base = vm.build_plan(server, "1.0", ("windows", "x86_64", "10.0"))
    return server, mm.add_fabric_api(lm.add_fabric(server, base)), modrinth


def test_incompatible_loader_stops_before_game_download(monkeypatch, tmp_path):
    server, plan, _ = build(monkeypatch, ">=9.0")
    requested = []
    get = server.get
    server.get = lambda url, **kw: requested.append(url) or get(url, **kw)
    with pytest.raises(InstallError, match="不相容"):
        vm.install(plan, tmp_path, session_factory=lambda: server)
    assert len(requested) == 1  # 只下載了模組
    assert not list(tmp_path.rglob("*.jar"))


def test_existing_incompatible_mod_is_a_conflict(monkeypatch, tmp_path):
    _, plan, modrinth = build(monkeypatch, ">=9.0")
    path = tmp_path / plan.mods_dir / "fabric-api-1.jar"
    path.parent.mkdir(parents=True)
    path.write_bytes(modrinth.content)
    _, conflicts = vm.inspect(plan, tmp_path)
    assert len(conflicts) == 1 and "不相容" in conflicts[0]


def test_rollback_restores_launcher_file_after_launcher_closes(tmp_path, monkeypatch):
    path = tmp_path / "launcher_profiles.json"
    path.write_bytes(b"old")
    transaction = tx.Transaction.begin(tmp_path, [])
    transaction.replace(path.name, b"old", b"new")

    monkeypatch.setattr(launcher_manager, "launcher_running", lambda: True)
    _, _, kept = tx.rollback_pending(tmp_path)
    assert path.read_bytes() == b"new" and "Launcher" in kept[0]

    monkeypatch.setattr(launcher_manager, "launcher_running", lambda: False)
    assert tx.rollback_pending(tmp_path) == (1, 0, [])
    assert path.read_bytes() == b"old"
