"""P0-10 QA 缺陷的回歸測試（原始重現見 docs/QA_Report.md）。"""

from __future__ import annotations

import os
import subprocess

import pytest
from conftest import FakeResponse
from fixtures.fabric import FakeFabric
from fixtures.modrinth import jar
from fixtures.mojang import FakeMojang

from minecraft_tools.cli import install as cli
from minecraft_tools.core.exceptions import DownloadError, InstallError
from minecraft_tools.models.mods import Resolution, ResolvedMod
from minecraft_tools.services import install_transaction as transactions
from minecraft_tools.services import (
    launcher_manager,
    loader_manager,
    mod_manager,
    version_manager,
)

TARGET = ("windows", "x86_64", "10.0")


def plan_for(server, version="1.0"):
    return version_manager.build_plan(server, version, TARGET)


def do_install(plan, root, server, **kwargs):
    return version_manager.install(plan, root, session_factory=lambda: server, **kwargs)


def test_rollback_must_not_write_launcher_file_while_launcher_runs(tmp_path, monkeypatch):
    path = tmp_path / "launcher_profiles.json"
    path.write_bytes(b'{"profiles": {}}')
    monkeypatch.setattr(launcher_manager, "launcher_running", lambda: False)

    class Killed(BaseException):
        pass

    # 模擬寫入後、commit 前被強制終止。
    with monkeypatch.context() as patch:
        def die(self):
            raise Killed

        patch.setattr(transactions.Transaction, "commit_profile", die)
        patch.setattr(transactions.Transaction, "rollback", lambda self: (0, []))
        with pytest.raises(Killed):
            launcher_manager.add_profile(tmp_path, "1.0")
    written = path.read_bytes()

    monkeypatch.setattr(launcher_manager, "launcher_running", lambda: True)
    try:
        transactions.rollback_pending(tmp_path)
    except InstallError:
        pass
    assert path.read_bytes() == written, "Launcher 執行中仍改寫了它的設定檔"


def test_rollback_keeps_file_created_by_another_program(tmp_path):
    server = FakeMojang()
    plan = plan_for(server)
    original_get = server.get
    foreign = tmp_path / "libraries/a/lib.jar"

    def get(url, **kwargs):
        if url.endswith("/lib"):  # 另一個程式搶先放好同一個檔案
            foreign.parent.mkdir(parents=True, exist_ok=True)
            foreign.write_bytes(b"library")
        return original_get(url, **kwargs)

    server.get = get
    with pytest.raises(DownloadError):
        do_install(plan, tmp_path, server)
    assert foreign.exists(), "回滾刪除了別的程式建立的檔案"


def test_partial_files_still_removable_after_unrelated_success(tmp_path):
    broken = FakeMojang("1.0")
    plan = plan_for(broken)
    del broken.files["https://example.invalid/client"]
    with pytest.raises(DownloadError):
        do_install(plan, tmp_path, broken, keep_partial=True)

    other = FakeMojang("2.0", library_path="b/other.jar")
    do_install(plan_for(other, "2.0"), tmp_path, other)

    transactions.rollback_pending(tmp_path)
    assert not (tmp_path / "libraries/a/lib.jar").exists(), "1.0 的殘留檔已無法用 rollback 清除"


def test_resume_after_keep_partial_never_leaves_two_fabric_api_jars(tmp_path, monkeypatch):
    import hashlib

    server = FakeFabric()

    def resolution(name):
        content = jar(name)
        url = f"https://cdn.example/{name}"
        server.files[url] = content
        info = {"filename": name, "url": url, "size": len(content),
                "hashes": {"sha512": hashlib.sha512(content).hexdigest()}}
        return Resolution([ResolvedMod("P7", "Fabric API", "v", "1", info)])

    def plan(name):
        monkeypatch.setattr(mod_manager, "resolve", lambda *a, **k: resolution(name))
        return mod_manager.add_fabric_api(loader_manager.add_fabric(server, plan_for(server)))

    client = server.files.pop("https://example.invalid/client")
    with pytest.raises(DownloadError):
        do_install(plan("fabric-api-1.jar"), tmp_path, server, keep_partial=True)
    server.files["https://example.invalid/client"] = client

    newer = plan("fabric-api-2.jar")  # Fabric API 在兩次執行之間出新版
    try:
        do_install(newer, tmp_path, server)
    except InstallError:
        return  # 停下來要求移除舊版也算通過
    jars = sorted(p.name for p in (tmp_path / newer.mods_dir).glob("*.jar"))
    assert len(jars) == 1, f"同一資料夾出現兩個版本：{jars}"


@pytest.mark.parametrize("manifest", [b'{"versions": null}', b'{"versions": ["x"]}'])
def test_malformed_manifest_is_a_clean_error(tmp_path, monkeypatch, manifest):
    class Server:
        def get(self, url, **kwargs):
            return FakeResponse(content=manifest)

    monkeypatch.setattr(version_manager, "new_session", lambda: Server())
    assert cli.main(["install", "1.0", "--dir", str(tmp_path), "--dry-run"]) == 1


@pytest.mark.parametrize("payload", [
    b'[{"loader": "0.1"}]',
    b'[{"loader": {"stable": true}}]',
])
def test_malformed_loader_list_is_a_clean_error(payload):
    class Server:
        def get(self, url, **kwargs):
            return FakeResponse(content=payload)

    with pytest.raises(InstallError):
        loader_manager.choose_loader(Server(), "1.0", None)


@pytest.mark.skipif(os.name != "nt", reason="NTFS junction")
def test_junction_escape_rejected(tmp_path):
    root, outside = tmp_path / "game", tmp_path / "outside"
    root.mkdir()
    outside.mkdir()
    subprocess.run(["cmd", "/c", "mklink", "/J", str(root / "libraries"), str(outside)],
                   check=True, capture_output=True)
    server = FakeMojang()
    with pytest.raises(InstallError):
        do_install(plan_for(server), root, server)
    assert not list(outside.iterdir())
