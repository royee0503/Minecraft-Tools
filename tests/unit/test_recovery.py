"""P1-OPT-02：鎖所有權、殘鎖接手、唯讀預覽、受控復原與傳統下載保護（服務層）。"""

from __future__ import annotations

import hashlib
import json
import multiprocessing
import os
import subprocess
import time

import pytest
from conftest import FakeResponse, mod_version
from fixtures.mojang import FakeMojang

from minecraft_tools.cli import mods as mods_cli
from minecraft_tools.core.exceptions import DownloadError, InstallError
from minecraft_tools.providers import modrinth as api
from minecraft_tools.services import install_transaction as tx
from minecraft_tools.services import mod_folder, recovery, resourcepack_manager
from minecraft_tools.services import version_manager as vm

LIB = "libraries/a/lib.jar"


def plan_for(server):
    return vm.build_plan(server, "1.0", ("windows", "x86_64", "10.0"))


def install(root, server=None, **kwargs):
    server = server or FakeMojang()
    return vm.install(plan_for(server), root, session_factory=lambda: server, **kwargs)


def tree(root):
    return {
        p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in root.rglob("*") if p.is_file()
    }


def outside_state(root):
    return {k: v for k, v in tree(root).items() if not k.startswith(".mctools/")}


def marker(root):
    return root / ".mctools" / "lock"


# ---------- 子程序：真正結束程序，不執行任何 finally ----------

def _die_after_publish(root):
    original = tx.Transaction.published

    def die(self, relative):
        original(self, relative)
        if relative == LIB:
            os._exit(77)

    tx.Transaction.published = die
    install(root)


def _die_holding_lock(root):
    with tx.lock(root):
        os._exit(77)


def _hold_lock(root, ready, release):
    with tx.lock(root):
        ready.set()
        release.wait(30)


def run_child(target, *args):
    child = multiprocessing.get_context("spawn").Process(target=target, args=args)
    child.start()
    child.join(30)
    assert child.exitcode == 77


def acquire_soon(root, **kwargs):
    """Windows 在程序結束後釋放檔案鎖可能稍有延遲。"""
    deadline = time.monotonic() + 10
    while recovery.preview(root).lock == "active" and time.monotonic() < deadline:
        pass
    return tx.lock(root, **kwargs)


# ---------- 鎖 ----------

def test_lock_is_exclusive_and_leaves_nothing(tmp_path):
    with tx.lock(tmp_path):
        assert json.loads(marker(tmp_path).read_text())["format"] == 2
        with pytest.raises(InstallError, match="另一個"), tx.lock(tmp_path, takeover=True):
            pass
        assert recovery.preview(tmp_path).status == "blocked"
        assert recovery.preview(tmp_path).lock == "active"
    assert not marker(tmp_path).exists()
    assert not (tmp_path / ".mctools" / "lock.guard").exists()


def test_stale_lock_needs_explicit_takeover(tmp_path):
    run_child(_die_holding_lock, tmp_path)
    assert marker(tmp_path).exists()
    with pytest.raises(InstallError, match="另一個"), tx.lock(tmp_path):
        pass
    found = recovery.preview(tmp_path)
    assert (found.status, found.lock, found.items) == ("recoverable", "stale", ())
    assert recovery.recover(tmp_path, found).status == "complete"
    assert not marker(tmp_path).exists()


@pytest.mark.parametrize("content", [b"1234", b"", b"{bad", b'{"format": 1}'])
def test_old_or_unreadable_lock_is_never_taken_over(tmp_path, content):
    (tmp_path / ".mctools").mkdir()
    marker(tmp_path).write_bytes(content)
    found = recovery.preview(tmp_path)
    assert (found.status, found.lock) == ("blocked", "unknown")
    assert recovery.recover(tmp_path, found).status == "blocked"
    with pytest.raises(InstallError), tx.lock(tmp_path, takeover=True):
        pass
    assert marker(tmp_path).read_bytes() == content


def test_live_writer_in_another_process_blocks_then_becomes_stale(tmp_path):
    context = multiprocessing.get_context("spawn")
    ready, release = context.Event(), context.Event()
    child = context.Process(target=_hold_lock, args=(tmp_path, ready, release))
    child.start()
    try:
        assert ready.wait(30)
        assert recovery.preview(tmp_path).lock == "active"
        with pytest.raises(InstallError), tx.lock(tmp_path, takeover=True):
            pass
    finally:
        child.kill()
        child.join(30)
    with acquire_soon(tmp_path, takeover=True):
        pass
    assert not marker(tmp_path).exists()


def test_release_does_not_delete_someone_elses_lock(tmp_path):
    with tx.lock(tmp_path):
        marker(tmp_path).write_bytes(b"999")
    assert marker(tmp_path).read_bytes() == b"999"


@pytest.mark.skipif(os.name != "nt", reason="NTFS junction")
def test_state_folder_junction_is_rejected(tmp_path):
    outside, root = tmp_path / "outside", tmp_path / "mc"
    outside.mkdir()
    root.mkdir()
    subprocess.run(
        ["cmd", "/c", "mklink", "/J", str(root / ".mctools"), str(outside)],
        check=True, capture_output=True,
    )
    with pytest.raises(InstallError), tx.lock(root):
        pass
    assert recovery.preview(root).status == "blocked"
    assert list(outside.iterdir()) == []


# ---------- 預覽與復原 ----------

def test_clean_folder(tmp_path):
    assert recovery.preview(tmp_path / "missing").status == "clean"
    assert not (tmp_path / "missing").exists()
    install(tmp_path)
    assert recovery.preview(tmp_path).status == "clean"


def test_recover_after_real_process_exit(tmp_path):
    (tmp_path / "saves").mkdir()
    (tmp_path / "saves" / "level.dat").write_bytes(b"world")
    before = outside_state(tmp_path)
    run_child(_die_after_publish, tmp_path)

    everything = tree(tmp_path)
    found = recovery.preview(tmp_path)
    assert (found.status, found.lock) == ("recoverable", "stale")
    assert LIB in {item.path for item in found.items if item.action == "remove"}
    assert tree(tmp_path) == everything  # 預覽完全唯讀

    result = recovery.recover(tmp_path, found)
    assert (result.status, result.kept) == ("complete", ())
    assert result.removed >= 1
    assert outside_state(tmp_path) == before
    assert recovery.preview(tmp_path).status == "clean"
    assert install(tmp_path, require_recovered=True) > 0


def test_changed_files_invalidate_consent(tmp_path):
    run_child(_die_after_publish, tmp_path)
    found = recovery.preview(tmp_path)
    (tmp_path / LIB).write_bytes(b"changed by someone else")
    before = tree(tmp_path)
    assert recovery.recover(tmp_path, found).status == "changed"
    assert tree(tmp_path) == before
    assert recovery.preview(tmp_path).lock == "stale"  # 仍可重新預覽再同意


def test_modified_file_is_kept_and_reported_as_partial(tmp_path):
    run_child(_die_after_publish, tmp_path)
    (tmp_path / LIB).write_bytes(b"changed by someone else")
    found = recovery.preview(tmp_path)
    assert LIB in {item.path for item in found.items if item.action == "keep"}
    result = recovery.recover(tmp_path, found)
    assert result.status == "partial"
    assert any(LIB in note for note in result.kept)
    assert (tmp_path / LIB).read_bytes() == b"changed by someone else"


def test_corrupt_journal_is_blocked(tmp_path):
    folder = tmp_path / ".mctools" / "transactions"
    folder.mkdir(parents=True)
    (folder / "1.json").write_text("{bad", encoding="utf-8")
    assert recovery.preview(tmp_path).status == "blocked"


def test_failure_during_rollback_is_not_success(tmp_path, monkeypatch):
    run_child(_die_after_publish, tmp_path)
    found = recovery.preview(tmp_path)

    def fail(self):
        raise PermissionError("denied")

    monkeypatch.setattr(tx.Transaction, "rollback", fail)
    assert recovery.recover(tmp_path, found).status == "failed"
    assert not marker(tmp_path).exists()  # 只釋放自己的鎖
    assert recovery.preview(tmp_path).status == "recoverable"


def test_keep_partial_is_resumable_without_recovery(tmp_path):
    server = FakeMojang()
    url = "https://example.invalid/client"
    content = server.files.pop(url)
    with pytest.raises(DownloadError):
        install(tmp_path, server, keep_partial=True)
    assert tx.pending(tmp_path)[0][1]["keep_partial"] is True
    found = recovery.preview(tmp_path)
    assert (found.status, found.transactions) == ("resumable", ())
    assert len(found.resumable) == 1
    before = tree(tmp_path)
    assert recovery.recover(tmp_path, found).status == "complete"
    assert tree(tmp_path) == before
    server.files[url] = content
    install(tmp_path, server, require_recovered=True)
    assert recovery.preview(tmp_path).status == "clean"


def test_new_install_refuses_unrecovered_transaction(tmp_path):
    run_child(_die_after_publish, tmp_path)
    marker(tmp_path).unlink()
    before = outside_state(tmp_path)
    with pytest.raises(InstallError, match="未完成"):
        install(tmp_path, require_recovered=True)
    assert outside_state(tmp_path) == before
    assert len(tx.pending(tmp_path)) == 1


def test_error_after_rollback_started_is_failed_not_blocked(tmp_path, monkeypatch):
    run_child(_die_after_publish, tmp_path)
    found = recovery.preview(tmp_path)

    def fail(self):
        raise InstallError("midway")

    monkeypatch.setattr(tx.Transaction, "rollback", fail)
    assert recovery.recover(tmp_path, found).status == "failed"


def test_incomplete_rollback_is_not_resumable(tmp_path):
    tx.Transaction.begin(tmp_path, [], keep_partial=True)
    [(path, data)] = tx.pending(tmp_path)
    tx._save(path, {**data, "status": "rollback_incomplete"})
    assert recovery.preview(tmp_path).status == "recoverable"


# ---------- 傳統 Modrinth 下載資料夾 ----------

def _die_mid_download(folder):
    with mod_folder.session(folder) as temps:
        temp = folder / ".mod.jar.0123abcd.part"
        temps.record(temp)
        temp.write_bytes(b"half")
        os._exit(77)


def test_recover_only_recorded_temp_files(tmp_path):
    (tmp_path / "done.jar").write_bytes(b"done")
    (tmp_path / ".other.jar.89abcdef.part").write_bytes(b"unknown owner")
    run_child(_die_mid_download, tmp_path)
    assert mod_folder.TEMP_NAME.fullmatch(".Mod.JAR.0123abcd.part")
    before = tree(tmp_path)
    found = mod_folder.preview(tmp_path)
    assert (found.status, found.lock) == ("recoverable", "stale")
    assert [item.path for item in found.items] == [".mod.jar.0123abcd.part"]
    assert tree(tmp_path) == before
    result = mod_folder.recover(tmp_path, found)
    assert (result.status, result.removed) == ("complete", 1)
    assert sorted(p.name for p in tmp_path.iterdir()) == [".other.jar.89abcdef.part", "done.jar"]


@pytest.mark.parametrize("name", ["done.jar", "../outside.part", "installed.json"])
def test_tampered_temp_log_cannot_delete_other_files(tmp_path, name):
    folder = tmp_path / "mods"
    (folder / ".mctools").mkdir(parents=True)
    target = folder / name
    target.write_bytes(b"keep")
    (folder / ".mctools" / "downloads.log").write_text(json.dumps(name) + "\n", encoding="utf-8")
    assert mod_folder.preview(folder).status == "clean"
    assert target.read_bytes() == b"keep"


def test_downloader_holds_folder_lock_and_leaves_no_state(monkeypatch, tmp_path, capsys):
    config = tmp_path / "mods.json"
    config.write_text(json.dumps({
        "repository_dir": str(tmp_path / "repo"), "mods": [{"project": "a"}],
    }), encoding="utf-8")
    folder = tmp_path / "repo" / "1.21"
    recorded = []

    def get(url, **kwargs):
        if url.endswith("/tag/game_version"):
            return FakeResponse(json_data=[{"version": "1.21"}])
        if url.endswith("/project/a/version"):
            return FakeResponse(json_data=[mod_version()])
        if url.startswith("https://cdn.example/"):
            recorded.append((folder / ".mctools" / "downloads.log").read_text(encoding="utf-8"))
            return FakeResponse(content=b"jar-bytes")
        return FakeResponse(json_data=[])

    monkeypatch.setattr(api.SESSION, "get", get)
    monkeypatch.setattr("builtins.input", lambda prompt: "1.21")
    with mod_folder.session(folder):
        assert mods_cli.main(config) == 1
    assert "另一個" in capsys.readouterr().err
    assert recorded == []

    assert mods_cli.main(config) == 0
    assert ".mod-1.jar." in recorded[0]
    assert sorted(p.name for p in folder.iterdir()) == [
        "download_report.json", "installed.json", "mod-1.jar",
    ]


# ---------- Vanilla Tweaks：只回報，不清除 ----------

def test_vanillatweaks_leftovers_are_only_reported(tmp_path):
    names = [
        ".VanillaTweaks_MC26.3.zip.0123abcd.part",
        ".something.zip.0123abcd.part",
        "VanillaTweaks_MC26.3.zip",
    ]
    for name in names:
        (tmp_path / name).write_bytes(b"x")
    assert resourcepack_manager.leftover_downloads(tmp_path) == [names[0]]
    assert sorted(p.name for p in tmp_path.iterdir()) == sorted(names)


# ---------- 競爭與提交邊界 ----------

def _race_takeover(root, start, results, release):
    start.wait(30)
    try:
        with tx.lock(root, takeover=True):
            results.put("owner")
            release.wait(30)
    except InstallError:
        results.put("refused")


def test_only_one_of_two_processes_takes_over_a_stale_lock(tmp_path):
    run_child(_die_holding_lock, tmp_path)
    context = multiprocessing.get_context("spawn")
    start, release, results = context.Event(), context.Event(), context.Queue()
    children = [
        context.Process(target=_race_takeover, args=(tmp_path, start, results, release))
        for _ in range(2)
    ]
    for child in children:
        child.start()
    try:
        start.set()
        assert sorted([results.get(timeout=30), results.get(timeout=30)]) == ["owner", "refused"]
    finally:
        release.set()
        for child in children:
            child.join(30)
    assert not marker(tmp_path).exists()


def test_lock_replaced_after_preview_is_refused(tmp_path):
    run_child(_die_holding_lock, tmp_path)
    found = recovery.preview(tmp_path)
    marker(tmp_path).write_bytes(b"1234")
    assert recovery.recover(tmp_path, found).status == "blocked"
    assert marker(tmp_path).read_bytes() == b"1234"


def _die_after_publishing_jar(config):
    def get(url, **kwargs):
        if url.endswith("/tag/game_version"):
            return FakeResponse(json_data=[{"version": "1.21"}])
        if url.endswith("/project/a/version"):
            return FakeResponse(json_data=[mod_version()])
        if url.startswith("https://cdn.example/"):
            return FakeResponse(content=b"jar-bytes")
        return FakeResponse(json_data=[])

    api.SESSION.get = get
    mods_cli.input = lambda prompt: "1.21"
    mods_cli.print_result = lambda result: os._exit(77)  # JAR 已發布，紀錄尚未寫入
    mods_cli.run(config)


def test_published_jar_survives_kill_before_record(tmp_path):
    config = tmp_path / "mods.json"
    config.write_text(json.dumps({
        "repository_dir": str(tmp_path / "repo"), "mods": [{"project": "a"}],
    }), encoding="utf-8")
    folder = tmp_path / "repo" / "1.21"
    run_child(_die_after_publishing_jar, config)
    assert not (folder / "installed.json").exists()

    found = mod_folder.preview(folder)
    assert (found.status, found.lock, found.items) == ("recoverable", "stale", ())
    assert mod_folder.recover(folder, found).status == "complete"
    assert (folder / "mod-1.jar").read_bytes() == b"jar-bytes"
    assert [p.name for p in folder.iterdir()] == ["mod-1.jar"]
