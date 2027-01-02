"""舊格式或損壞的鎖檔：只有本次開機前留下的，才可在同意後接手。"""

from __future__ import annotations

import os
import time

import pytest
from fixtures.mojang import FakeMojang

from minecraft_tools.cli import install as install_cli
from minecraft_tools.cli import recovery_prompt
from minecraft_tools.core.exceptions import InstallError
from minecraft_tools.services import install_transaction as tx
from minecraft_tools.services import mod_folder, recovery
from minecraft_tools.services import version_manager as vm

CONTENTS = [b"4242", b"", b"{broken", b'{"format": 2}']


def old_lock(root, content, age):
    """建立一個 age 秒前寫下的鎖檔。"""
    (root / ".mctools").mkdir(parents=True, exist_ok=True)
    marker = root / ".mctools" / "lock"
    marker.write_bytes(content)
    stamp = time.time() - age
    os.utime(marker, (stamp, stamp))
    return marker


@pytest.fixture(autouse=True)
def booted_an_hour_ago(monkeypatch):
    monkeypatch.setattr(tx, "_boot_time", lambda: time.time() - 3600)
    monkeypatch.setattr(vm, "new_session", FakeMojang)
    monkeypatch.setattr(recovery_prompt, "is_interactive", lambda: True)


def run(root):
    return install_cli.main(["install", "1.0", "--dir", str(root)])


@pytest.mark.parametrize("content", CONTENTS)
def test_lock_from_before_boot_is_taken_over_after_consent(tmp_path, monkeypatch, content):
    marker = old_lock(tmp_path, content, age=7200)
    assert recovery.preview(tmp_path).lock == "stale"
    assert mod_folder.preview(tmp_path).lock == "stale"
    monkeypatch.setattr("builtins.input", lambda prompt="": "n")
    assert run(tmp_path) == 1 and marker.read_bytes() == content
    monkeypatch.setattr("builtins.input", lambda prompt="": "y")
    assert run(tmp_path) == 0 and not marker.exists()


@pytest.mark.parametrize("age", [0, 3600, 3650])
def test_lock_from_this_boot_still_blocks(tmp_path, age):
    marker = old_lock(tmp_path, b"4242", age)
    assert recovery.preview(tmp_path).lock == "unknown"
    with pytest.raises(InstallError, match="重新啟動"), tx.lock(tmp_path, takeover=True):
        pass
    assert marker.read_bytes() == b"4242"


def test_unknown_boot_time_blocks(tmp_path, monkeypatch):
    old_lock(tmp_path, b"4242", age=7200)
    monkeypatch.setattr(tx, "_boot_time", lambda: None)
    assert recovery.preview(tmp_path).lock == "unknown"


def test_never_taken_over_without_consent(tmp_path):
    marker = old_lock(tmp_path, b"4242", age=7200)
    with pytest.raises(InstallError), tx.lock(tmp_path):
        pass
    assert install_cli.main(["rollback", "--dir", str(tmp_path)]) == 1
    assert marker.read_bytes() == b"4242"


def test_held_guard_wins_over_age(tmp_path):
    marker = old_lock(tmp_path, b"4242", age=7200)
    with marker.with_name("lock.guard").open("a+b") as handle:
        tx._os_lock(handle)
        assert recovery.preview(tmp_path).lock == "active"


def test_real_boot_time_is_in_the_past(monkeypatch):
    monkeypatch.undo()
    boot = tx._boot_time()
    assert boot is None or 0 < boot < time.time()
