"""P1-OPT-03：互動式復原確認（QA-39～46 的 CLI／整合子案例）。"""

from __future__ import annotations

import json
import os
import sys

import pytest
from conftest import ROOT, FakeResponse, mod_version
from fixtures.mojang import FakeMojang

sys.path.insert(0, str(ROOT / "tests" / "unit"))  # 子程序輔助函式與服務層測試共用
from test_recovery import (
    LIB,
    _die_after_publish,
    _die_mid_download,
    marker,
    run_child,
    tree,
)

from minecraft_tools.cli import install as install_cli
from minecraft_tools.cli import mods as mods_cli
from minecraft_tools.cli import recovery_prompt, resourcepacks
from minecraft_tools.core.exceptions import DownloadError
from minecraft_tools.providers import modrinth as api
from minecraft_tools.services import install_transaction as tx
from minecraft_tools.services import recovery
from minecraft_tools.services import version_manager as vm


@pytest.fixture(autouse=True)
def terminal(monkeypatch):
    monkeypatch.setattr(vm, "new_session", FakeMojang)
    monkeypatch.setattr(recovery_prompt, "is_interactive", lambda: True)


def answers(monkeypatch, *values):
    queue, prompts = list(values), []

    def fake_input(prompt=""):
        prompts.append(prompt)
        value = queue.pop(0)
        if isinstance(value, type) and issubclass(value, BaseException):
            raise value
        return value() if callable(value) else value

    monkeypatch.setattr("builtins.input", fake_input)
    return prompts


def spy(monkeypatch):
    calls = []
    original = recovery.recover

    def record(root, found):
        calls.append(found.transactions)
        return original(root, found)

    monkeypatch.setattr(recovery, "recover", record)
    return calls


def run(root, *extra):
    return install_cli.main(["install", "1.0", "--dir", str(root), *extra])


def interrupted(root):
    run_child(_die_after_publish, root)
    return tree(root)


def test_no_leftover_means_no_question(monkeypatch, tmp_path):
    prompts = answers(monkeypatch)
    assert run(tmp_path / "mc") == 0
    assert run(tmp_path / "mc") == 0
    assert prompts == []


@pytest.mark.parametrize("consent", ["Y", "y", "", "  Ｙ  "])
def test_consent_recovers_once_and_installs(monkeypatch, tmp_path, capsys, consent):
    interrupted(tmp_path)
    calls = spy(monkeypatch)
    prompts = answers(monkeypatch, consent)
    assert run(tmp_path) == 0
    assert len(calls) == 1 and len(prompts) == 1
    assert "[Y/n]" in prompts[0]
    out = capsys.readouterr().out
    assert LIB in out and calls[0][0] in out
    assert out.index("復原完成") < out.index("完成：新增")
    assert not marker(tmp_path).exists()
    assert recovery.preview(tmp_path).status == "clean"


@pytest.mark.parametrize("reply,code", [
    ("N", 1), ("n", 1), (EOFError, 1), (KeyboardInterrupt, 130),
])
def test_refusal_changes_nothing(monkeypatch, tmp_path, reply, code):
    before = interrupted(tmp_path)
    calls = spy(monkeypatch)
    answers(monkeypatch, reply)
    assert run(tmp_path) == code
    assert calls == [] and tree(tmp_path) == before


def test_invalid_answer_is_asked_again(monkeypatch, tmp_path):
    before = interrupted(tmp_path)
    prompts = answers(monkeypatch, "yes please", "是", "n")
    assert run(tmp_path) == 1
    assert len(prompts) == 3 and tree(tmp_path) == before


def test_non_interactive_input_is_not_consent(monkeypatch, tmp_path, capsys):
    before = interrupted(tmp_path)
    monkeypatch.setattr(recovery_prompt, "is_interactive", lambda: False)
    prompts = answers(monkeypatch)
    assert run(tmp_path) == 1
    assert prompts == [] and tree(tmp_path) == before
    assert "互動" in capsys.readouterr().out


def test_dry_run_only_previews(monkeypatch, tmp_path, capsys):
    before = interrupted(tmp_path)
    calls = spy(monkeypatch)
    prompts = answers(monkeypatch)
    assert run(tmp_path, "--dry-run") == 0
    assert calls == [] and prompts == [] and tree(tmp_path) == before
    assert LIB in capsys.readouterr().out


def test_long_list_is_shortened_only_when_asking(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(recovery_prompt, "LIST_LIMIT", 1)
    interrupted(tmp_path)
    answers(monkeypatch, "n")
    run(tmp_path)
    assert "--dry-run" in capsys.readouterr().out
    run(tmp_path, "--dry-run")
    assert "另有" not in capsys.readouterr().out


def test_unconfirmed_version_never_asks(monkeypatch, tmp_path):
    before = interrupted(tmp_path)
    prompts = answers(monkeypatch)
    assert install_cli.main(["install", "9.9", "--dir", str(tmp_path)]) == 1
    assert prompts == [] and tree(tmp_path) == before


def test_old_format_lock_blocks(monkeypatch, tmp_path, capsys):
    interrupted(tmp_path)
    marker(tmp_path).write_bytes(b"1234")
    before = tree(tmp_path)
    prompts = answers(monkeypatch)
    assert run(tmp_path) == 1
    assert prompts == [] and tree(tmp_path) == before
    assert str(marker(tmp_path)) in capsys.readouterr().err


def test_change_after_preview_cancels_consent(monkeypatch, tmp_path):
    interrupted(tmp_path)

    def change_then_agree():
        (tmp_path / LIB).write_bytes(b"changed while asking")
        return "y"

    answers(monkeypatch, change_then_agree)
    assert run(tmp_path) == 1
    assert (tmp_path / LIB).read_bytes() == b"changed while asking"
    assert recovery.preview(tmp_path).status == "recoverable"


def test_partial_recovery_stops_before_installing(monkeypatch, tmp_path, capsys):
    interrupted(tmp_path)
    (tmp_path / LIB).write_bytes(b"user edit")
    answers(monkeypatch, "y")
    assert run(tmp_path) == 1
    out = capsys.readouterr().out
    assert "復原完成" not in out and "完成：新增" not in out and LIB in out
    assert (tmp_path / LIB).read_bytes() == b"user edit"


def test_keep_partial_resumes_without_asking(monkeypatch, tmp_path):
    server = FakeMojang()
    url = "https://example.invalid/client"
    content = server.files.pop(url)
    monkeypatch.setattr(vm, "new_session", lambda: server)
    prompts = answers(monkeypatch)
    assert run(tmp_path, "--keep-partial") == 1
    server.files[url] = content
    assert run(tmp_path) == 0
    assert prompts == []


def test_failure_in_this_run_still_rolls_back_without_asking(monkeypatch, tmp_path):
    server = FakeMojang()
    server.files.pop("https://example.invalid/client")
    monkeypatch.setattr(vm, "new_session", lambda: server)
    prompts = answers(monkeypatch)
    assert run(tmp_path) == 1
    assert prompts == [] and not tx.pending(tmp_path)
    with pytest.raises(DownloadError):
        vm.install(vm.build_plan(server, "1.0"), tmp_path, session_factory=lambda: server)


def test_interrupt_during_rollback_stops_and_stays_recoverable(monkeypatch, tmp_path):
    interrupted(tmp_path)

    def stop(self):
        raise KeyboardInterrupt

    with monkeypatch.context() as patch:
        patch.setattr(tx.Transaction, "rollback", stop)
        answers(patch, "y")
        assert run(tmp_path) == 130
    assert recovery.preview(tmp_path).status == "recoverable"
    answers(monkeypatch, "y")
    assert run(tmp_path) == 0


def test_new_leftover_after_recovery_stops_install(monkeypatch, tmp_path, capsys):
    interrupted(tmp_path)
    original = recovery.recover

    def then_another_writer(root, found):
        result = original(root, found)
        tx.Transaction.begin(root, [])
        return result

    monkeypatch.setattr(recovery, "recover", then_another_writer)
    answers(monkeypatch, "y")
    assert run(tmp_path) == 1
    assert "完成：新增" not in capsys.readouterr().out


# ---------- 傳統 Modrinth ----------

@pytest.fixture
def downloader(monkeypatch, tmp_path):
    config = tmp_path / "mods.json"
    config.write_text(json.dumps({
        "repository_dir": str(tmp_path / "repo"), "mods": [{"project": "a"}],
    }), encoding="utf-8")

    def get(url, **kwargs):
        if url.endswith("/tag/game_version"):
            return FakeResponse(json_data=[{"version": "1.21"}])
        if url.endswith("/project/a/version"):
            return FakeResponse(json_data=[mod_version()])
        if url.startswith("https://cdn.example/"):
            return FakeResponse(content=b"jar-bytes")
        return FakeResponse(json_data=[])

    monkeypatch.setattr(api.SESSION, "get", get)
    folder = tmp_path / "repo" / "1.21"
    folder.mkdir(parents=True)
    run_child(_die_mid_download, folder)
    return config, folder


@pytest.mark.parametrize("reply,code", [("n", 1), (KeyboardInterrupt, 130)])
def test_downloader_refusal(monkeypatch, downloader, reply, code):
    config, folder = downloader
    before = tree(folder)
    answers(monkeypatch, "1.21", reply)
    assert mods_cli.main(config) == code
    assert tree(folder) == before


def test_downloader_consent(monkeypatch, downloader, capsys):
    config, folder = downloader

    def forbidden(*args):
        raise AssertionError("傳統下載資料夾不可使用遊戲安裝回滾")

    monkeypatch.setattr(recovery, "recover", forbidden)
    answers(monkeypatch, "1.21", "y")
    assert mods_cli.main(config) == 0
    assert ".mod.jar.0123abcd.part" in capsys.readouterr().out
    assert sorted(p.name for p in folder.iterdir()) == [
        "download_report.json", "installed.json", "mod-1.jar",
    ]


# ---------- Vanilla Tweaks：只提示 ----------

def test_resourcepack_leftovers_are_listed_not_removed(tmp_path, capsys):
    leftover = tmp_path / ".VanillaTweaks_MC26.3.zip.0123abcd.part"
    leftover.write_bytes(b"x")
    resourcepacks.report_leftovers(tmp_path)
    out = capsys.readouterr().out
    assert leftover.name in out and "不會刪除" in out
    assert os.path.exists(leftover)
