"""P0-08：Launcher profile。一律使用暫存目錄。"""

from __future__ import annotations

import json
import subprocess

import pytest
from conftest import ROOT  # noqa: F401  (設定匯入路徑)
from fixtures.fabric import FakeFabric

from minecraft_tools.cli import install as cli
from minecraft_tools.core.exceptions import InstallError
from minecraft_tools.services import install_transaction as tx
from minecraft_tools.services import launcher_manager as lm
from minecraft_tools.services import version_manager as vm

FILE = "launcher_profiles.json"
ORIGINAL = (
    b'{\r\n  "profiles" : {\r\n    "abc" : {\r\n      "name" : "\xe6\x88\x91",\r\n'
    b'      "lastVersionId" : "1.0",\r\n      "unknownField" : [\r\n        1\r\n      ]\r\n'
    b'    }\r\n  },\r\n  "settings" : {\r\n    "soundOn" : true\r\n  },\r\n'
    b'  "version" : 6\r\n}'
)


@pytest.fixture(autouse=True)
def not_running(monkeypatch):
    monkeypatch.setattr(lm, "launcher_running", lambda: False)


@pytest.fixture
def root(tmp_path):
    (tmp_path / FILE).write_bytes(ORIGINAL)
    return tmp_path


def profiles(root):
    return json.loads((root / FILE).read_bytes())["profiles"]


def test_adds_profile_and_preserves_everything_else(root):
    change, backup = lm.add_profile(root, "v1")
    data = json.loads((root / FILE).read_bytes())
    added = data["profiles"].pop("mctools-v1")
    assert data == json.loads(ORIGINAL)
    assert added["lastVersionId"] == "v1" and added["type"] == "custom"
    assert added["gameDir"] == str((root / "instances" / "v1").resolve())
    assert (root / backup).read_bytes() == ORIGINAL
    assert change.filename == FILE


def test_formatting_matches_launcher(root):
    assert lm._serialize(json.loads(ORIGINAL), ORIGINAL) == ORIGINAL


def test_ascii_escapes_preserved():
    original = ORIGINAL.replace(b"\xe6\x88\x91", b"\\u539f\\u7248")
    assert original.isascii()
    assert lm._serialize(json.loads(original), original) == original


def test_repeat_is_noop(root):
    lm.add_profile(root, "v1")
    after = (root / FILE).read_bytes()
    change, backup = lm.add_profile(root, "v1")
    assert change.new is None and backup == ""
    assert (root / FILE).read_bytes() == after


def test_existing_key_not_overwritten(root):
    data = json.loads(ORIGINAL)
    data["profiles"]["mctools-v1"] = {"name": "mine", "lastVersionId": "other"}
    (root / FILE).write_text(json.dumps(data), encoding="utf-8")
    before = (root / FILE).read_bytes()
    with pytest.raises(InstallError, match="未覆蓋"):
        lm.add_profile(root, "v1")
    assert (root / FILE).read_bytes() == before


@pytest.mark.parametrize("content", [b"{bad", b"[]", b'{"profiles": []}', b"\xff"])
def test_corrupt_file_untouched(root, content):
    (root / FILE).write_bytes(content)
    with pytest.raises(InstallError):
        lm.add_profile(root, "v1")
    assert (root / FILE).read_bytes() == content


def test_running_launcher_blocks(root, monkeypatch):
    monkeypatch.setattr(lm, "launcher_running", lambda: True)
    with pytest.raises(InstallError, match="正在執行"):
        lm.add_profile(root, "v1")
    assert (root / FILE).read_bytes() == ORIGINAL


def test_missing_and_ambiguous_files(tmp_path):
    with pytest.raises(InstallError, match="沒有"):
        lm.add_profile(tmp_path, "v1")
    for name in lm.PROFILE_FILES:
        (tmp_path / name).write_bytes(ORIGINAL)
    with pytest.raises(InstallError, match="--launcher-file"):
        lm.add_profile(tmp_path, "v1")
    lm.add_profile(tmp_path, "v1", lm.PROFILE_FILES[1])
    assert (tmp_path / FILE).read_bytes() == ORIGINAL


def test_concurrent_change_is_preserved(root, monkeypatch):
    backup_file = tx.backup_file

    def change_after_backup(*args):
        result = backup_file(*args)
        (root / FILE).write_bytes(b'{"profiles": {}, "new": 1}')
        return result

    monkeypatch.setattr(tx, "backup_file", change_after_backup)
    with pytest.raises(InstallError, match="其他程式修改"):
        lm.add_profile(root, "v1")
    assert (root / FILE).read_bytes() == b'{"profiles": {}, "new": 1}'


def test_write_failure_keeps_original(root, monkeypatch):
    real = tx.replace_file

    def fail_profile(path, content):
        if path.name == FILE:
            raise OSError("disk full")
        real(path, content)

    monkeypatch.setattr(tx, "replace_file", fail_profile)
    with pytest.raises(OSError):
        lm.add_profile(root, "v1")
    assert (root / FILE).read_bytes() == ORIGINAL


@pytest.mark.parametrize("platform, output, expected", [
    ("win32", '"Minecraft.exe","1","Console","1","1 K"\n', True),
    ("win32", '"MinecraftLauncher.exe","1"\n', True),
    ("win32", '"javaw.exe","1"\n', False),
    ("linux", "bash\nminecraft-launcher\n", True),
    ("darwin", "/Applications/x/Contents/MacOS/launcher\n", True),
])
def test_process_detection(monkeypatch, platform, output, expected):
    monkeypatch.undo()
    monkeypatch.setattr(lm.sys, "platform", platform)
    monkeypatch.setattr(lm.subprocess, "run",
                        lambda *a, **k: subprocess.CompletedProcess(a, 0, stdout=output))
    assert lm.launcher_running() is expected


def test_detection_failure_blocks(monkeypatch):
    monkeypatch.undo()

    def fail(*args, **kwargs):
        raise OSError("no tasklist")

    monkeypatch.setattr(lm.subprocess, "run", fail)
    with pytest.raises(InstallError):
        lm.launcher_running()


# ---- 指令流程 ----

@pytest.fixture
def server(monkeypatch):
    server = FakeFabric()
    server.headers = {}
    monkeypatch.setattr(vm.requests, "Session", lambda: server)
    monkeypatch.setattr(vm, "secure", lambda session: session)
    return server


def command(root, *extra):
    return cli.main(["install", "1.0", "--loader", "fabric", "--no-fabric-api",
                     "--add-profile", "--dir", str(root), *extra])


def test_cli_adds_profile_after_files(server, root, capsys):
    assert command(root, "--dry-run") == 0
    assert (root / FILE).read_bytes() == ORIGINAL and not (root / "versions").exists()
    assert command(root) == 0
    assert "mctools-fabric-loader-1.5-1.0" in profiles(root)
    assert command(root) == 0
    assert "已存在" in capsys.readouterr().out


def test_cli_checks_launcher_before_downloading(server, tmp_path):
    assert command(tmp_path) == 1
    assert not (tmp_path / "versions").exists()


def test_cli_keeps_game_files_when_profile_fails(server, root, monkeypatch, capsys):
    states = iter([False, True])
    monkeypatch.setattr(lm, "launcher_running", lambda: next(states))
    assert command(root) == 1
    assert (root / FILE).read_bytes() == ORIGINAL
    assert (root / "versions" / "1.0" / "1.0.json").is_file()
    assert "遊戲檔案已安裝完成" in capsys.readouterr().err
