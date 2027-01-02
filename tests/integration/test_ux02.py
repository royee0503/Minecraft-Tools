"""P1-UX-02：鎖提示（D03）、中斷生命週期（D01）、復原摘要（D02）、模組查詢分類（D04）。"""

from __future__ import annotations

import os
import shutil
import signal
import subprocess
import sys

import pytest
import requests
import test_quick_install as ux1
from conftest import ROOT, FakeResponse

sys.path.insert(0, str(ROOT / "tests" / "unit"))
from test_recovery import LIB, _die_after_publish, _hold_lock, marker, run_child, tree

from minecraft_tools.cli import install as install_cli
from minecraft_tools.cli import recovery_prompt
from minecraft_tools.core.config import Config
from minecraft_tools.infrastructure import interrupts
from minecraft_tools.models.recovery import RecoveryItem, RecoveryPreview
from minecraft_tools.providers import modrinth as api
from minecraft_tools.services import install_transaction as tx
from minecraft_tools.services import mod_folder, mod_manager, recovery

FILE, PROFILES, START, answers, quick = ux1.FILE, ux1.PROFILES, ux1.START, ux1.answers, ux1.quick
server = ux1.server  # 同一組假伺服器 fixture


@pytest.fixture
def leftover(tmp_path):
    """真的被強制結束的安裝留下的目錄，並帶有 Launcher 設定。"""
    folder = tmp_path / "game"
    folder.mkdir()
    (folder / FILE).write_bytes(PROFILES)
    run_child(_die_after_publish, folder)
    return folder


def state(folder):
    return tree(folder)


# ---------- UX-D03：鎖提示 ----------

def assert_safe_advice(message):
    assert "請勿手動刪除鎖檔" in message
    for advice in ("請手動刪除", "可手動刪除", "再刪除"):
        assert advice not in message


def test_every_lock_message_forbids_manual_deletion():
    assert set(tx.LOCK_MESSAGES) == {"active", "stale", "unknown"}
    for message in tx.LOCK_MESSAGES.values():
        assert_safe_advice(message)


def test_active_writer_message_and_lock_untouched(tmp_path, capsys):
    import multiprocessing

    context = multiprocessing.get_context("spawn")
    ready, release = context.Event(), context.Event()
    child = context.Process(target=_hold_lock, args=(tmp_path, ready, release))
    child.start()
    try:
        assert ready.wait(30)
        content = marker(tmp_path).read_bytes()
        for found in (recovery.preview(tmp_path), mod_folder.preview(tmp_path)):
            assert found.status == "blocked" and found.lock == "active"
            assert "等待該程序完成" in found.reason
            assert_safe_advice(found.reason)
        assert install_cli.main(["rollback", "--dir", str(tmp_path)]) == 1
        assert_safe_advice(capsys.readouterr().err)
        assert marker(tmp_path).read_bytes() == content
    finally:
        release.set()
        child.join(30)


@pytest.mark.parametrize("content", [b"1234", b"", b"{broken", b'{"format": 2}'])
def test_unknown_lock_blocks_without_deletion_advice(tmp_path, capsys, content):
    (tmp_path / ".mctools").mkdir()
    marker(tmp_path).write_bytes(content)
    assert recovery.preview(tmp_path).lock == "unknown"
    assert install_cli.main(["rollback", "--dir", str(tmp_path)]) == 1
    assert_safe_advice(capsys.readouterr().err)
    assert marker(tmp_path).read_bytes() == content


def test_stale_lock_refusal_points_to_safe_recovery(leftover, capsys):
    before = state(leftover)
    assert install_cli.main(["rollback", "--dir", str(leftover)]) == 1
    error = capsys.readouterr().err
    assert "重新執行安裝或下載" in error
    assert_safe_advice(error)
    assert {k: v for k, v in state(leftover).items() if not k.endswith("lock.guard")} \
        == {k: v for k, v in before.items() if not k.endswith("lock.guard")}


# ---------- UX-D01：中斷 ----------

def ctrl_c():
    signal.raise_signal(signal.SIGINT)


def test_second_ctrl_c_does_not_interrupt_cleanup():
    notes, steps = [], []
    with pytest.raises(KeyboardInterrupt), interrupts.interrupt_once(notes.append):
        try:
            ctrl_c()
        finally:
            ctrl_c()
            steps.append("cleanup")
    assert steps == ["cleanup"] and notes == [interrupts.NOTICE]


@pytest.mark.parametrize("reraise", [False, True])
def test_deferred_finishes_then_honours_cancel(reraise):
    previous = signal.getsignal(signal.SIGINT)
    steps = []

    def work():
        with interrupts.deferred(lambda note: None, reraise=reraise):
            ctrl_c()
            steps.append("done")

    if reraise:
        with pytest.raises(KeyboardInterrupt):
            work()
    else:
        work()
    assert steps == ["done"] and signal.getsignal(signal.SIGINT) is previous


def interrupt_during_rollback(monkeypatch):
    """只在回滾執行中送出一次 Ctrl+C（預覽也會呼叫 judge_created，不可在那時送）。"""
    rollback, judge = tx.Transaction.rollback, tx.Transaction.judge_created
    inside, pressed = [], []

    def tracked(self):
        inside.append(True)
        return rollback(self)

    def judged(self, *args):
        if inside and not pressed:
            pressed.append(True)
            ctrl_c()
        return judge(self, *args)

    monkeypatch.setattr(tx.Transaction, "rollback", tracked)
    monkeypatch.setattr(tx.Transaction, "judge_created", judged)
    return pressed


def test_ctrl_c_twice_during_install_still_rolls_back(server, tmp_path, monkeypatch, capsys):
    target = tmp_path / "mc"
    pressed = interrupt_during_rollback(monkeypatch)
    monkeypatch.setattr(install_cli, "_progress", lambda done, total: ctrl_c() if done == 3 else None)
    assert install_cli.main(["install", "1.0", "--dir", str(target)]) == 130
    assert pressed and "已回滾本次安裝" in capsys.readouterr().out
    assert not [p for p in target.rglob("*") if p.is_file() and p.parts[-3] != ".mctools"
                and ".mctools" not in p.parts]
    assert not marker(target).exists() and tx.pending(target) == []


def test_ctrl_c_during_recovery_finishes_and_does_not_install(leftover, monkeypatch, server):
    pressed = interrupt_during_rollback(monkeypatch)
    answers(monkeypatch, "y")
    monkeypatch.setattr(recovery_prompt, "is_interactive", lambda: True)
    assert install_cli.main(["install", "1.0", "--dir", str(leftover)]) == 130
    assert pressed and tx.pending(leftover) == []
    assert not marker(leftover).exists() and not (leftover / LIB).exists()
    assert not (leftover / "versions").exists()


def test_outer_process_ignores_repeated_ctrl_c(monkeypatch):
    previous = signal.getsignal(signal.SIGINT)

    class Process:
        def wait(self):
            ctrl_c()
            ctrl_c()
            return 130

    monkeypatch.setattr(quick.subprocess, "Popen", lambda command: Process())
    assert quick.wait_for(["x"]) == 130
    assert signal.getsignal(signal.SIGINT) is previous


@pytest.mark.skipif(sys.platform != "win32", reason="Windows 批次檔")
def test_cmd_passes_exit_code_through(tmp_path):
    folder = tmp_path / "中文 (1) & 2" / "start"
    shutil.copytree(START, folder)
    (folder / "quick_install.py").write_text("raise SystemExit(7)\n", encoding="utf-8")
    result = subprocess.run(
        f'cmd /d /s /c ""{folder / "install.cmd"}""', check=False, env=dict(os.environ),
        stdin=subprocess.DEVNULL, capture_output=True, timeout=120,
    )
    assert result.returncode == 7


# ---------- UX-D02：復原摘要 ----------

def test_menu_detail_then_agree(server, leftover, monkeypatch, capsys):
    before = state(leftover)
    seen = []
    queue = ["d", "y", "1.0", "y"]

    def fake_input(prompt=""):
        seen.append((prompt, state(leftover)))
        return queue.pop(0)

    monkeypatch.setattr("builtins.input", fake_input)
    assert quick.run(leftover) == 0
    out = capsys.readouterr().out
    summary = out[:out.index("[Y] 同意安全復原")]
    assert "待清理檔案：" in summary and LIB not in summary
    assert LIB in out and "--dry-run" not in out
    assert seen[0][1] == before and seen[1][1] == before      # 查看清單不寫入
    assert "[Y/D/N]" in seen[0][0] and "Minecraft 版本" in seen[2][0]   # 兩種同意分開
    assert "[y/N]" in seen[3][0]


@pytest.mark.parametrize("reply", ["n", "N", "", EOFError])
def test_menu_refusal_changes_nothing(server, leftover, monkeypatch, reply):
    before = state(leftover)

    def fake_input(prompt=""):
        if reply is EOFError:
            raise EOFError
        return reply

    monkeypatch.setattr("builtins.input", fake_input)
    assert quick.run(leftover) == 1
    assert state(leftover) == before


def test_menu_ctrl_c_and_non_interactive(server, leftover, monkeypatch):
    before = state(leftover)

    def interrupted(prompt=""):
        raise KeyboardInterrupt

    monkeypatch.setattr("builtins.input", interrupted)
    with pytest.raises(KeyboardInterrupt):
        quick.run(leftover)
    monkeypatch.setattr(recovery_prompt, "is_interactive", lambda: False)
    monkeypatch.setattr("builtins.input", lambda prompt="": "y")
    assert quick.run(leftover) == 1
    assert state(leftover) == before


def test_agree_recovery_then_decline_install(server, leftover, monkeypatch):
    answers(monkeypatch, "y", "1.0", "")
    assert quick.run(leftover) == 0
    assert not (leftover / LIB).exists() and not (leftover / "versions").exists()
    assert recovery.preview(leftover).status == "clean"


def test_change_after_menu_preview_blocks(server, leftover, monkeypatch):
    def change_then_agree(prompt=""):
        (leftover / LIB).write_bytes(b"changed while asking")
        return "y"

    monkeypatch.setattr("builtins.input", change_then_agree)
    assert quick.run(leftover) == 1
    assert (leftover / LIB).read_bytes() == b"changed while asking"
    assert tx.pending(leftover)


def test_blocked_folder_offers_no_choice(server, leftover, monkeypatch, capsys):
    marker(leftover).write_bytes(b"1234")
    before = state(leftover)
    prompts = answers(monkeypatch, "y")
    assert quick.run(leftover) == 1
    assert prompts == [] and state(leftover) == before
    assert_safe_advice(capsys.readouterr().err)


def test_large_list_is_summarised(monkeypatch, capsys):
    items = tuple(RecoveryItem(f"assets/{n}", "remove", 1) for n in range(500))
    found = RecoveryPreview("recoverable", "none", items)
    monkeypatch.setattr(recovery_prompt, "is_interactive", lambda: True)
    answers(monkeypatch, "x", "n")
    assert recovery_prompt.ask_with_menu(found) is False
    out = capsys.readouterr().out
    assert "待清理檔案：500 個" in out and "assets/" not in out and len(out.splitlines()) < 30
    answers(monkeypatch, "d", "n")
    recovery_prompt.ask_with_menu(found)
    assert capsys.readouterr().out.count("  - assets/") == 500


# ---------- UX-D04：查詢失敗分類 ----------

def lookup(monkeypatch, response, tmp_path):
    def get(url, **kwargs):
        if isinstance(response, Exception):
            raise response
        return response

    monkeypatch.setattr(api.SESSION, "get", get)
    config = Config(mods=[], loaders=["fabric"], version_types=["release"], repository_dir=tmp_path)
    return mod_manager.process_mod({"project": "some-mod"}, "1.0", config, tmp_path, {}, set())


@pytest.mark.parametrize("response,result,text", [
    (FakeResponse(404), mod_manager.RESULT_ERROR, "找不到專案或版本"),
    (requests.ConnectionError("offline"), mod_manager.RESULT_ERROR, "連線 Modrinth API 失敗"),
    (FakeResponse(json_data=[]), mod_manager.RESULT_NOT_UPDATED, ""),
])
def test_lookup_failures_stay_distinct(monkeypatch, tmp_path, response, result, text):
    found = lookup(monkeypatch, response, tmp_path)
    assert found.result == result and text in found.status
    assert list(tmp_path.iterdir()) == []
