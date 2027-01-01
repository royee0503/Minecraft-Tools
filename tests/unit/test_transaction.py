"""P0-09：交易紀錄、備份、回滾與原下載器紀錄保護。"""

from __future__ import annotations

import json

import pytest
from conftest import ROOT  # noqa: F401  (設定匯入路徑)
from fixtures.fabric import FakeFabric
from fixtures.modrinth import FakeModrinth

from minecraft_tools.cli import install as cli
from minecraft_tools.core.exceptions import DownloadError, InstallError
from minecraft_tools.providers import modrinth as api
from minecraft_tools.services import install_transaction as tx
from minecraft_tools.services import loader_manager as lm
from minecraft_tools.services import mod_manager as mm
from minecraft_tools.services import version_manager as vm

MODS = "instances/fabric-loader-1.5-1.0/mods"
BROKEN = "https://example.invalid/client"   # 在其他檔案之後下載


@pytest.fixture
def setup(monkeypatch):
    modrinth = FakeModrinth()
    monkeypatch.setattr(api.SESSION, "get", modrinth.get)
    monkeypatch.setattr(api, "PROJECT_NAME_CACHE", {})
    server = FakeFabric()
    server.files[modrinth.version["files"][0]["url"]] = modrinth.content
    base = vm.build_plan(server, "1.0", ("windows", "x86_64", "10.0"))
    return server, mm.add_fabric_api(lm.add_fabric(server, base))


def install(setup, root, **kwargs):
    server, plan = setup
    return vm.install(plan, root, session_factory=lambda: server, **kwargs)


def files(root):
    found = (p.relative_to(root) for p in root.rglob("*") if p.is_file())
    return sorted(p.as_posix() for p in found if p.parts[0] != ".mctools")


def statuses(root):
    return [data["status"] for _, data in tx._journals(root)]


def mine(root):
    """使用者原有的檔案。"""
    (root / "saves").mkdir()
    (root / "saves" / "level.dat").write_bytes(b"world")
    (root / MODS).mkdir(parents=True)
    (root / MODS / "installed.json").write_bytes(b'{"mine": "mine.jar"}')


def test_success_commits_and_backs_up_record(setup, tmp_path):
    mine(tmp_path)
    install(setup, tmp_path)
    assert statuses(tmp_path) == ["committed"]
    backups = list((tmp_path / ".mctools" / "backups").rglob("*.bak"))
    assert [b.read_bytes() for b in backups] == [b'{"mine": "mine.jar"}']
    assert not (tmp_path / ".mctools" / "lock").exists()
    install(setup, tmp_path)
    assert statuses(tmp_path) == ["committed"]  # 沒有變更就不新增紀錄


@pytest.mark.parametrize("error", [None, KeyboardInterrupt, PermissionError])
def test_failure_rolls_back_only_new_files(setup, tmp_path, monkeypatch, error):
    mine(tmp_path)
    before = files(tmp_path)
    if error:
        def fail(*args):
            raise error()
        monkeypatch.setattr(tx.Transaction, "write_record", fail)
    else:
        del setup[0].files[BROKEN]
    messages = []
    with pytest.raises(error or DownloadError):
        install(setup, tmp_path, notify=messages.append)
    assert files(tmp_path) == before
    assert (tmp_path / "saves" / "level.dat").read_bytes() == b"world"
    assert not (tmp_path / "libraries").exists() and not (tmp_path / "versions").exists()
    assert statuses(tmp_path) == ["rolled_back"]
    assert "已回滾" in messages[0]


def test_record_restored_when_commit_fails(setup, tmp_path, monkeypatch):
    mine(tmp_path)

    def fail(self):
        raise OSError("disk full")

    monkeypatch.setattr(tx.Transaction, "commit", fail)
    with pytest.raises(OSError):
        install(setup, tmp_path)
    assert (tmp_path / MODS / "installed.json").read_bytes() == b'{"mine": "mine.jar"}'


def test_concurrent_record_change_is_preserved(setup, tmp_path):
    mine(tmp_path)

    def change(done, total):
        (tmp_path / MODS / "installed.json").write_bytes(b'{"other": "x.jar"}')

    messages = []
    with pytest.raises(InstallError, match="其他程式修改"):
        install(setup, tmp_path, progress=change, notify=messages.append)
    assert (tmp_path / MODS / "installed.json").read_bytes() == b'{"other": "x.jar"}'
    assert statuses(tmp_path) == ["rolled_back"]  # 本次沒寫過紀錄檔，沒有東西要還原
    assert not any("未能回滾" in m for m in messages)


def test_record_changed_after_write_is_kept_and_reported(setup, tmp_path, monkeypatch):
    mine(tmp_path)

    def change_then_fail(self):
        (tmp_path / MODS / "installed.json").write_bytes(b'{"other": "x.jar"}')
        raise OSError("disk full")

    monkeypatch.setattr(tx.Transaction, "commit", change_then_fail)
    messages = []
    with pytest.raises(OSError):
        install(setup, tmp_path, notify=messages.append)
    assert (tmp_path / MODS / "installed.json").read_bytes() == b'{"other": "x.jar"}'
    assert statuses(tmp_path) == ["rollback_incomplete"]
    assert any("未能回滾" in m for m in messages)


def test_lock_refuses_second_writer(setup, tmp_path):
    with tx.lock(tmp_path), pytest.raises(InstallError, match="另一個"):
        install(setup, tmp_path)
    assert files(tmp_path) == []


def test_keep_partial_then_rollback(setup, tmp_path, capsys):
    server = setup[0]
    content = server.files.pop(BROKEN)
    with pytest.raises(DownloadError):
        install(setup, tmp_path, keep_partial=True)
    assert files(tmp_path) and statuses(tmp_path) == ["in_progress"]
    assert cli.main(["rollback", "--dir", str(tmp_path)]) == 0
    assert files(tmp_path) == [] and statuses(tmp_path) == ["rolled_back"]
    server.files[BROKEN] = content


def test_resume_supersedes_so_rollback_cannot_break_install(setup, tmp_path):
    server = setup[0]
    content = server.files.pop(BROKEN)
    with pytest.raises(DownloadError):
        install(setup, tmp_path, keep_partial=True)
    server.files[BROKEN] = content
    install(setup, tmp_path)
    installed = files(tmp_path)
    assert statuses(tmp_path).count("superseded") == 1
    assert cli.main(["rollback", "--dir", str(tmp_path)]) == 0
    assert files(tmp_path) == installed


def test_recover_after_hard_kill(setup, tmp_path):
    """模擬下載途中程序被終止：只有交易紀錄、部分檔案與暫存檔。"""
    mine(tmp_path)
    before = files(tmp_path)
    _, plan = setup
    missing, _ = vm.inspect(plan, tmp_path)
    transaction = tx.Transaction.begin(tmp_path, missing, mm.planned_record(plan, tmp_path))
    # Legacy P0 journal and temporary filename.
    transaction.data.pop("staged", None)
    tx._save(transaction.path, transaction.data)
    transaction.published("libraries/a/lib.jar")
    lib = tmp_path / "libraries" / "a" / "lib.jar"
    lib.parent.mkdir(parents=True)
    lib.write_bytes(b"library")
    (lib.parent / ".lib.jar.0000abcd.part").write_bytes(b"lib")
    assert tx.rollback_pending(tmp_path) == (1, 1, [])
    assert files(tmp_path) == before


def test_rollback_keeps_modified_file(setup, tmp_path):
    _, plan = setup
    missing, _ = vm.inspect(plan, tmp_path)
    tx.Transaction.begin(tmp_path, missing).published("libraries/a/lib.jar")
    lib = tmp_path / "libraries" / "a" / "lib.jar"
    lib.parent.mkdir(parents=True)
    lib.write_bytes(b"changed by someone")
    _, removed, kept = tx.rollback_pending(tmp_path)
    assert removed == 0 and len(kept) == 1 and lib.exists()


def test_tampered_journal_cannot_delete_outside(tmp_path):
    outside = tmp_path / "outside.txt"
    outside.write_bytes(b"x")
    journal = tmp_path / "mc" / ".mctools" / "transactions" / "1.json"
    journal.parent.mkdir(parents=True)
    journal.write_text(json.dumps({"status": "in_progress", "created": [
        {"path": "../outside.txt", "sha1": "11f6ad8ec52a2984abaafd7c3b516503785c2072"},
    ]}), encoding="utf-8")
    _, removed, kept = tx.rollback_pending(tmp_path / "mc")
    assert removed == 0 and kept and outside.exists()


def test_corrupt_journal_stops(setup, tmp_path):
    journal = tmp_path / ".mctools" / "transactions" / "1.json"
    journal.parent.mkdir(parents=True)
    journal.write_text("{bad", encoding="utf-8")
    assert cli.main(["rollback", "--dir", str(tmp_path)]) == 1


# ---- 原模組下載器的紀錄保護（D1、D3） ----

@pytest.mark.parametrize("content", ["{bad", "[]", '{"a": 1}'])
def test_invalid_installed_is_backed_up(tmp_path, content):
    (tmp_path / "installed.json").write_text(content, encoding="utf-8")
    backup = mm.backup_invalid_installed(tmp_path)
    assert backup.read_text(encoding="utf-8") == content


def test_valid_or_missing_installed_not_backed_up(tmp_path):
    assert mm.backup_invalid_installed(tmp_path) is None
    mm.save_installed(tmp_path, {"a": "a.jar"})
    assert mm.backup_invalid_installed(tmp_path) is None


def test_failed_save_keeps_old_record(tmp_path, monkeypatch):
    mm.save_installed(tmp_path, {"a": "a.jar"})

    def fail(*args):
        raise OSError("disk full")

    monkeypatch.setattr("os.replace", fail)
    with pytest.raises(OSError):
        mm.save_installed(tmp_path, {"b": "b.jar"})
    assert mm.load_installed(tmp_path) == {"a": "a.jar"}
    assert [p.name for p in tmp_path.iterdir() if p.is_file()] == ["installed.json"]


def _r2_exit(root, target):
    """Exit without unwinding the installer or flushing a publication record."""
    import os

    from fixtures.mojang import FakeMojang

    server = FakeMojang()
    plan = vm.build_plan(server, "1.0", ("windows", "x86_64", "10.0"))
    original = tx.Transaction.published

    def interrupt(self, relative):
        if relative == target and (root / relative).is_file():
            os._exit(77)
        original(self, relative)

    tx.Transaction.published = interrupt
    if target == "installed.json":
        tx.Transaction.begin(root, [], (target, None, b"{}")).write_record()
    else:
        vm.install(plan, root, session_factory=lambda: server)


@pytest.mark.parametrize("target", ["libraries/a/lib.jar", "installed.json"])
def test_r2_process_exit(tmp_path, target):
    import multiprocessing

    child = multiprocessing.get_context("spawn").Process(target=_r2_exit, args=(tmp_path, target))
    child.start()
    child.join(15)
    if child.is_alive():
        child.kill()
        child.join()
    assert child.exitcode == 77
    assert (tmp_path / target).exists()
    # The original CLI requires manual lock removal after confirming process death.
    (tmp_path / ".mctools/lock").unlink(missing_ok=True)
    count, removed, kept = tx.rollback_pending(tmp_path)
    assert count == 1 and removed >= 1 and not kept
    assert files(tmp_path) == []
    assert tx.rollback_pending(tmp_path) == (0, 0, [])


@pytest.mark.parametrize("change", ["none", "modified", "foreign"])
def test_r2_document(setup, tmp_path, monkeypatch, change):
    target = setup[1].documents[0].path
    original = tx.Transaction.published

    def interrupt(self, relative):
        if relative == target:
            raise KeyboardInterrupt
        original(self, relative)

    monkeypatch.setattr(tx.Transaction, "published", interrupt)
    with pytest.raises(KeyboardInterrupt):
        install(setup, tmp_path, keep_partial=True)
    path = tmp_path / target
    if change == "modified":
        path.write_bytes(b"changed")
    if change == "foreign":
        data = path.read_bytes()
        path.unlink()
        path.write_bytes(data)
    before = path.read_bytes()
    _, _, kept = tx.rollback_pending(tmp_path)
    if change == "none":
        assert not kept and not path.exists()
    else:
        assert kept and path.read_bytes() == before


def test_r2_no_hard_links(tmp_path, monkeypatch):
    def unsupported(*args):
        raise OSError("unsupported")

    monkeypatch.setattr(tx.os, "link", unsupported)
    transaction = tx.Transaction.begin(tmp_path, [], ("installed.json", None, b"{}"))
    with pytest.raises(InstallError, match="硬連結"):
        transaction.write_record()
    assert tx.rollback_pending(tmp_path) == (1, 0, [])
    assert not files(tmp_path)


def test_r2_adoption_after_interruption(tmp_path, monkeypatch):
    transaction = tx.Transaction.begin(tmp_path, [], ("installed.json", None, b"{}"))

    def interrupt(relative):
        raise KeyboardInterrupt

    monkeypatch.setattr(transaction, "published", interrupt)
    with pytest.raises(KeyboardInterrupt):
        transaction.write_record()
    tx.supersede_pending(tmp_path, {"installed.json"})
    assert tx.rollback_pending(tmp_path) == (0, 0, [])
    assert files(tmp_path) == ["installed.json"]
