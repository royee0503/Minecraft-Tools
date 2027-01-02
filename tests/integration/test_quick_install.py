"""start/ 的雙擊安裝入口（mock 網路；只寫入 tmp_path）。"""

from __future__ import annotations

import importlib.util
import os
import shutil
import subprocess
import sys

import pytest
from conftest import ROOT
from fixtures.fabric import FakeFabric
from fixtures.modrinth import FakeModrinth

from minecraft_tools.cli import recovery_prompt
from minecraft_tools.providers import modrinth as api
from minecraft_tools.services import launcher_manager
from minecraft_tools.services import version_manager as vm

START = ROOT / "start"
FILE, STORE_FILE = launcher_manager.PROFILE_FILES
PROFILES = b'{\n  "profiles" : {},\n  "version" : 3\n}'

spec = importlib.util.spec_from_file_location("quick_install", START / "quick_install.py")
quick = importlib.util.module_from_spec(spec)
spec.loader.exec_module(quick)


@pytest.fixture
def server(monkeypatch):
    server = FakeFabric()
    server.headers = {}
    mods = FakeModrinth()
    server.files[mods.version["files"][0]["url"]] = mods.content
    monkeypatch.setattr(api.SESSION, "get", mods.get)
    monkeypatch.setattr(api, "PROJECT_NAME_CACHE", {})
    monkeypatch.setattr(vm.requests, "Session", lambda: server)
    monkeypatch.setattr(vm, "secure", lambda session: session)
    monkeypatch.setattr(launcher_manager, "launcher_running", lambda: False)
    monkeypatch.setattr(recovery_prompt, "is_interactive", lambda: True)
    return server


@pytest.fixture
def game(tmp_path):
    folder = tmp_path / "遊戲 資料 (a&b)"
    folder.mkdir()
    (folder / FILE).write_bytes(PROFILES)
    return folder


def answers(monkeypatch, *replies):
    prompts = []
    queue = list(replies)

    def fake_input(prompt=""):
        prompts.append(prompt)
        if not queue:
            raise EOFError
        return queue.pop(0)

    monkeypatch.setattr("builtins.input", fake_input)
    return prompts


def snapshot(folder):
    return {p.relative_to(folder): p.read_bytes() for p in folder.rglob("*") if p.is_file()}


def test_install_then_rerun(server, game, monkeypatch, capsys):
    answers(monkeypatch, "1.0", "y")
    assert quick.run(game) == 0
    assert (game / "versions" / "fabric-loader-1.5-1.0").is_dir()
    assert b"mctools fabric-loader-1.5-1.0" in (game / FILE).read_bytes()
    assert "[完成]" in capsys.readouterr().out

    answers(monkeypatch, "１．０", "Y")  # 全形輸入
    assert quick.run(game) == 0
    assert "新增 0 個檔案" in capsys.readouterr().out


@pytest.mark.parametrize("reply", ["", "n", "yes please"])
def test_not_agreeing_writes_nothing(server, game, monkeypatch, reply):
    before = snapshot(game)
    answers(monkeypatch, "1.0", reply)
    assert quick.run(game) == 0
    assert snapshot(game) == before


def test_non_interactive_never_installs(server, game, monkeypatch):
    monkeypatch.setattr(recovery_prompt, "is_interactive", lambda: False)
    before = snapshot(game)
    answers(monkeypatch, "1.0", "y")
    assert quick.run(game) == 1
    assert snapshot(game) == before


@pytest.mark.parametrize("wrong", ["9.9", "", "--dir", "-h", "1.0 & del *", '1.0"', "..\\x"])
def test_wrong_version_asks_again(server, game, monkeypatch, wrong):
    before = snapshot(game)
    prompts = answers(monkeypatch, wrong, "q")
    assert quick.run(game) == 0
    assert len(prompts) == 2
    assert snapshot(game) == before


def test_failed_preview_stops_before_consent(server, game, monkeypatch):
    monkeypatch.setattr(launcher_manager, "launcher_running", lambda: True)
    before = snapshot(game)
    prompts = answers(monkeypatch, "1.0", "y")
    with pytest.raises(quick.Stop, match="預覽"):
        quick.run(game)
    assert len(prompts) == 1
    assert snapshot(game) == before


def test_missing_launcher_stops(server, tmp_path):
    with pytest.raises(quick.Stop, match="Launcher"):
        quick.run(tmp_path / "none")


def test_two_launcher_files_asks_which(server, game, monkeypatch):
    (game / STORE_FILE).write_bytes(PROFILES)
    answers(monkeypatch, "1.0", "3", "2", "y")
    assert quick.run(game) == 0
    assert (game / FILE).read_bytes() == PROFILES
    assert b"mctools" in (game / STORE_FILE).read_bytes()


def project(tmp_path):
    root = tmp_path / "專案 (x)"
    root.mkdir()
    (root / "pyproject.toml").write_text("", encoding="utf-8")
    return root


def fake_processes(monkeypatch, root, outcomes):
    """依序回傳 outcomes 的結束碼，並記下呼叫的參數。"""
    calls = []

    def fake_run(command, **kwargs):
        assert isinstance(command, list) and not kwargs.get("shell")
        calls.append(command)
        if command[1:3] == ["-m", "venv"]:
            (root / ".venv").mkdir()
        return subprocess.CompletedProcess(command, outcomes.pop(0))

    monkeypatch.setattr(quick.subprocess, "run", fake_run)
    return calls


def test_first_run_creates_venv_and_installs(tmp_path, monkeypatch):
    root = project(tmp_path)
    # venv、版本檢查、依賴檢查(缺)、pip、依賴複查
    calls = fake_processes(monkeypatch, root, [0, 0, 1, 0, 0])
    assert quick.prepare(root) == quick.venv_python(root)
    assert calls[0][1:3] == ["-m", "venv"]
    assert calls[3][-2:] == ["-e", "."]


def test_ready_venv_is_reused(tmp_path, monkeypatch):
    root = project(tmp_path)
    (root / ".venv").mkdir()
    calls = fake_processes(monkeypatch, root, [0, 0])
    quick.prepare(root)
    assert len(calls) == 2


def test_unusable_venv_is_kept(tmp_path, monkeypatch):
    root = project(tmp_path)
    (root / ".venv").mkdir()
    (root / ".venv" / "mine").write_text("x", encoding="utf-8")
    fake_processes(monkeypatch, root, [1])
    with pytest.raises(quick.Stop, match="無法使用"):
        quick.prepare(root)
    assert (root / ".venv" / "mine").exists()


def test_dependency_failure_stops(tmp_path, monkeypatch):
    root = project(tmp_path)
    (root / ".venv").mkdir()
    fake_processes(monkeypatch, root, [0, 1, 1])
    with pytest.raises(quick.Stop, match="套件安裝失敗"):
        quick.prepare(root)


def test_start_folder_alone_stops(tmp_path):
    with pytest.raises(quick.Stop, match="專案"):
        quick.prepare(tmp_path)


def test_ctrl_c_does_not_kill_the_installer(monkeypatch):
    class Process:
        waits = 0

        def wait(self):
            self.waits += 1
            if self.waits == 1:
                raise KeyboardInterrupt
            return 130

    process = Process()
    monkeypatch.setattr(quick.subprocess, "Popen", lambda command: process)
    assert quick.wait_for(["x"]) == 130
    assert process.waits == 2


def test_cmd_is_ascii():
    assert (START / "install.cmd").read_bytes().isascii()


def run_cmd(folder, path_value):
    env = dict(os.environ, PATH=path_value)
    # /s 加上雙層引號：路徑含 & 或括號時 cmd 才不會把引號剝掉。
    command = f'cmd /d /s /c ""{folder / "install.cmd"}""'
    return subprocess.run(
        command, check=False, env=env, stdin=subprocess.DEVNULL, capture_output=True, timeout=120,
    )


@pytest.mark.skipif(sys.platform != "win32", reason="Windows 批次檔")
@pytest.mark.parametrize("case", ["missing", "too-old"])
def test_cmd_without_suitable_python(tmp_path, case):
    folder = tmp_path / "中文 資料夾 (1) & 2" / "start"
    shutil.copytree(START, folder)
    system = os.path.join(os.environ["SystemRoot"], "System32")
    path_value = system
    if case == "too-old":  # 把最低版本調高，讓現有的 Python 被判定為太舊
        script = folder / "install.cmd"
        script.write_bytes(script.read_bytes().replace(b"(3, 9)", b"(99, 0)"))
        path_value = os.pathsep.join([os.path.dirname(sys.base_exec_prefix + "\\x"), system])
    result = run_cmd(folder, path_value)
    assert result.returncode == 1
    assert "找不到可用的 Python" in result.stdout.decode("utf-8", errors="replace")
