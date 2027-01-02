"""QA-29（既有入口）：版本未經確認不得下載或寫入；預期錯誤不顯示 traceback。"""

from __future__ import annotations

import json
import zipfile

import pytest
import requests
from conftest import FakeResponse

from minecraft_tools.cli import install as install_cli
from minecraft_tools.cli import mods as cli
from minecraft_tools.cli import resourcepacks
from minecraft_tools.providers import modrinth as api
from minecraft_tools.providers import vanillatweaks
from minecraft_tools.services import version_manager

VERSIONS = [{"version": "1.21"}, {"version": "24w14a"}]


def answers(monkeypatch, *values):
    """依序回答 input()；例外類別代表使用者中斷。回傳出現過的提示文字。"""
    queue, prompts = list(values), []

    def fake_input(prompt):
        prompts.append(prompt)
        value = queue.pop(0)
        if isinstance(value, type) and issubclass(value, BaseException):
            raise value
        return value

    monkeypatch.setattr("builtins.input", fake_input)
    return prompts


def version_list(monkeypatch, *responses):
    """依序回傳版本清單查詢結果；None 代表查詢失敗。"""
    queue = list(responses)
    monkeypatch.setattr(cli, "get_known_game_versions", lambda: queue.pop(0))


@pytest.mark.parametrize("stop", ["q", "ＱＵＩＴ", KeyboardInterrupt, EOFError])
def test_unavailable_version_list_can_only_be_cancelled(monkeypatch, stop):
    version_list(monkeypatch, None)
    prompts = answers(monkeypatch, stop)
    assert cli.ask_game_version() is None
    assert "重試" in prompts[0]


def test_unavailable_version_list_never_accepts_typed_text(monkeypatch):
    version_list(monkeypatch, None, None, None)
    answers(monkeypatch, "abc", "1.21", "q")
    assert cli.ask_game_version() is None


def test_retry_then_confirmed_version(monkeypatch):
    version_list(monkeypatch, None, {"1.21"})
    answers(monkeypatch, "", "abc", "１.２１")
    assert cli.ask_game_version() == "1.21"


def test_snapshot_is_still_accepted(monkeypatch):
    version_list(monkeypatch, {"24w14a"})
    answers(monkeypatch, "24w14a")
    assert cli.ask_game_version() == "24w14a"


@pytest.mark.parametrize(
    "payload",
    [[], {}, [{"version": ["1.21"]}], [{"name": "1.21"}], ["1.21"]],
)
def test_unusable_version_list_counts_as_unavailable(monkeypatch, payload):
    monkeypatch.setattr(api.SESSION, "get", lambda url, **kw: FakeResponse(json_data=payload))
    assert api.get_known_game_versions() is None


def test_usable_version_list(monkeypatch):
    monkeypatch.setattr(api.SESSION, "get", lambda url, **kw: FakeResponse(json_data=VERSIONS))
    assert api.get_known_game_versions() == {"1.21", "24w14a"}


def test_offline_run_creates_nothing(monkeypatch, tmp_path):
    config = tmp_path / "mods.json"
    config.write_text(json.dumps({
        "repository_dir": str(tmp_path / "repo"), "mods": [{"project": "a"}],
    }), encoding="utf-8")

    def offline(url, **kwargs):
        raise requests.ConnectionError("offline")

    monkeypatch.setattr(api.SESSION, "get", offline)
    monkeypatch.setattr("time.sleep", lambda seconds: None)
    answers(monkeypatch, "abc", "q")
    assert cli.run(config) == 0
    assert [p.name for p in tmp_path.iterdir()] == ["mods.json"]


@pytest.mark.parametrize("content", [
    '{"mods": [{"project": "模組"}]}'.encode("cp950"),
    b'{"mods": [{"project": "a"}], "repository_dir": 5}',
    b'{"mods": [{"project": "a"}], "repository_dir": null}',
    b'{"mods": [{"project": "a"}], "repository_dir": "  "}',
])
def test_bad_config_is_reported_without_traceback(tmp_path, capsys, content):
    config = tmp_path / "mods.json"
    config.write_bytes(content)
    assert cli.main(config) == 1
    assert "程式停止" in capsys.readouterr().err


class Site:
    def __init__(self, payload):
        self.payload = payload

    def get(self, url, **kwargs):
        return FakeResponse(json_data=self.payload)

    def post(self, url, **kwargs):
        return FakeResponse(text=json.dumps(self.payload))


@pytest.mark.parametrize("payload", [
    [],
    {"categories": 5},
    {"categories": ["x"]},
    {"categories": [{"packs": []}]},
    {"categories": [{"category": "a", "packs": [{}]}]},
])
def test_vanillatweaks_bad_categories(payload):
    with pytest.raises(vanillatweaks.VanillaTweaksError):
        vanillatweaks.get_pack_categories(Site(payload), "26.3")


@pytest.mark.parametrize("payload", [[], "ok", 5])
def test_vanillatweaks_bad_zip_reply(payload):
    with pytest.raises(vanillatweaks.VanillaTweaksError):
        vanillatweaks.request_zip(Site(payload), "26.3", {})


def test_vanillatweaks_damaged_zip_text(monkeypatch, tmp_path, capsys):
    path = tmp_path / "bad.zip"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("Selected Packs.txt", b"\xff\xfe\xff")
    monkeypatch.setattr(
        resourcepacks, "run", lambda: resourcepacks.read_selected_packs(path),
    )
    assert resourcepacks.main() == 1
    assert "程式停止" in capsys.readouterr().err


@pytest.mark.parametrize("version", ["abc", "../1.0", "9.9"])
def test_install_rejects_unconfirmed_version(monkeypatch, tmp_path, version):
    from fixtures.mojang import FakeMojang

    monkeypatch.setattr(version_manager, "new_session", FakeMojang)
    target = tmp_path / "mc"
    assert install_cli.main(["install", version, "--dir", str(target)]) == 1
    assert not target.exists()
