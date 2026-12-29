"""mctools install 指令流程（mock 網路）。"""

from __future__ import annotations

import pytest
from fixtures.mojang import FakeMojang

from minecraft_tools.cli import install as cli
from minecraft_tools.services import version_manager as vm


@pytest.fixture
def server(monkeypatch):
    server = FakeMojang()
    monkeypatch.setattr(vm.requests, "Session", lambda: server)
    monkeypatch.setattr(vm, "secure", lambda session: session)
    server.headers = {}
    return server


def test_dry_run_then_install(server, tmp_path, capsys):
    target = tmp_path / "mc"
    assert cli.main(["install", "1.0", "--dir", str(target), "--dry-run"]) == 0
    assert not target.exists()
    assert "Java 21" in capsys.readouterr().out

    assert cli.main(["install", "1.0", "--dir", str(target)]) == 0
    assert (target / "versions" / "1.0" / "1.0.json").is_file()


def test_missing_version_exit_code(server, tmp_path, capsys):
    assert cli.main(["install", "9.9", "--dir", str(tmp_path)]) == 1
    assert "找不到" in capsys.readouterr().err


def test_dir_is_required():
    with pytest.raises(SystemExit):
        cli.main(["install", "1.0"])
