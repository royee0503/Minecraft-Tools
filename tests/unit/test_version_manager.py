"""P0-04：版本查詢、安裝計畫、下載與保護。"""

from __future__ import annotations

import pytest
from fixtures.mojang import BASE, FakeMojang

from minecraft_tools.core.exceptions import DownloadError, InstallError
from minecraft_tools.infrastructure.filesystem import safe_join
from minecraft_tools.providers import mojang
from minecraft_tools.services import version_manager as vm

WINDOWS = ("windows", "x86_64", "10.0")


def plan_for(server, version="1.0", target=WINDOWS):
    return vm.build_plan(server, version, target)


def install(server, root):
    return vm.install(plan_for(server), root, session_factory=lambda: server)


def files(root):
    found = (p.relative_to(root) for p in root.rglob("*") if p.is_file())
    return sorted(p.as_posix() for p in found if p.parts[0] != ".mctools")


def test_plan_filters_and_dedupes():
    plan = plan_for(FakeMojang())
    paths = [t.path for t in plan.tasks]
    assert plan.java_major == 21
    assert "libraries/a/lib.jar" in paths and "libraries/m/mac.jar" not in paths
    assert sum(p.startswith("assets/objects/") for p in paths) == 1
    assert [t.path for t in plan.final] == ["versions/1.0/1.0.jar", "versions/1.0/1.0.json"]


def test_legacy_natives():
    server = FakeMojang()
    native = dict(server.add("native", b"n"), path="n/native-64.jar")
    legacy = {"name": "n", "natives": {"windows": "natives-windows-${arch}"},
              "downloads": {"classifiers": {"natives-windows-64": native}}}
    server = FakeMojang(extra_libraries=[legacy])
    server.add("native", b"n")
    assert "libraries/n/native-64.jar" in [t.path for t in plan_for(server).tasks]


@pytest.mark.parametrize("rules, target, expected", [
    (None, WINDOWS, True),
    ([{"action": "allow", "os": {"name": "osx"}}], WINDOWS, False),
    ([{"action": "allow"}, {"action": "disallow", "os": {"name": "osx"}}], WINDOWS, True),
    ([{"action": "allow", "os": {"name": "osx", "version": "^10\\.5"}}],
     ("osx", "x86_64", "14.1"), False),
    ([{"action": "allow", "os": {"arch": "x86"}}], WINDOWS, False),
    ([{"action": "allow", "features": {"is_demo_user": True}}], WINDOWS, False),
])
def test_rules(rules, target, expected):
    assert vm.rules_allow(rules, target) is expected


@pytest.mark.parametrize("version", ["9.9", "../x", "", "a..b"])
def test_unknown_or_bad_version(version):
    with pytest.raises(InstallError):
        plan_for(FakeMojang(), version)


def test_tampered_version_json():
    server = FakeMojang()
    server.files[f"{BASE}/version"] += b" "
    with pytest.raises(InstallError, match="雜湊"):
        plan_for(server)


@pytest.mark.parametrize("url", [mojang.MANIFEST_URL, f"{BASE}/index"])
def test_missing_metadata(url):
    server = FakeMojang()
    del server.files[url]
    with pytest.raises(InstallError):
        plan_for(server)


@pytest.mark.parametrize("path", ["../x", "/etc/x", "C:/x", "a\\b", "a/../../x", ""])
def test_unsafe_paths(tmp_path, path):
    with pytest.raises(ValueError):
        safe_join(tmp_path, path)


def test_unsafe_library_path_writes_nothing(tmp_path):
    with pytest.raises(InstallError):
        install(FakeMojang(library_path="../../evil.jar"), tmp_path / "mc")
    assert not (tmp_path / "mc").exists()


def test_dry_inspect_writes_nothing(tmp_path):
    missing, conflicts = vm.inspect(plan_for(FakeMojang()), tmp_path / "mc")
    assert len(missing) == 6 and conflicts == []
    assert not (tmp_path / "mc").exists()


def test_install_then_rerun(tmp_path):
    server = FakeMojang()
    assert install(server, tmp_path) == 6
    assert len(files(tmp_path)) == 6
    assert not [p for p in files(tmp_path) if p.endswith(".part")]
    assert install(server, tmp_path) == 0


def test_conflict_stops_before_download(tmp_path):
    target = tmp_path / "libraries" / "a" / "lib.jar"
    target.parent.mkdir(parents=True)
    target.write_bytes(b"mine")
    with pytest.raises(InstallError, match="lib.jar"):
        install(FakeMojang(), tmp_path)
    assert files(tmp_path) == ["libraries/a/lib.jar"]
    assert target.read_bytes() == b"mine"


@pytest.mark.parametrize("broken", [f"{BASE}/lib", f"{BASE}/client"])
def test_failure_leaves_version_uninstalled_and_resumable(tmp_path, broken):
    server = FakeMojang()
    plan = plan_for(server)
    content = server.files.pop(broken)
    with pytest.raises(DownloadError):
        vm.install(plan, tmp_path, session_factory=lambda: server)
    assert not (tmp_path / "versions" / "1.0" / "1.0.json").exists()
    server.files[broken] = content
    vm.install(plan, tmp_path, session_factory=lambda: server)
    assert len(files(tmp_path)) == 6


def test_disk_full_checked_first(monkeypatch, tmp_path):
    monkeypatch.setattr(vm.shutil, "disk_usage", lambda p: type("U", (), {"free": 1})())
    with pytest.raises(InstallError, match="空間"):
        install(FakeMojang(), tmp_path / "mc")
    assert not (tmp_path / "mc").exists()


def test_unsupported_platform(monkeypatch):
    monkeypatch.setattr(vm.sys, "platform", "freebsd")
    with pytest.raises(InstallError):
        vm.current_platform()
