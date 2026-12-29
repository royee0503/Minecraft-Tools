"""兩支腳本的端到端流程（mock 網路、tmp_path 輸出）。"""

from __future__ import annotations

import io
import json
import runpy
import zipfile

import pytest
import requests
from conftest import ROOT, FakeResponse, mod_version

from minecraft_tools.cli import mods as cli
from minecraft_tools.cli import resourcepacks
from minecraft_tools.providers import modrinth as api


def fake_modrinth(url, **kwargs):
    if url.endswith("/tag/game_version"):
        return FakeResponse(json_data=[{"version": "1.21"}])
    if url.endswith("/projects"):
        return FakeResponse(json_data=[{"id": "id-a", "title": "A"}])
    if url.endswith("/project/a/version"):
        return FakeResponse(json_data=[mod_version()])
    if url.startswith("https://cdn.example/"):
        return FakeResponse(content=b"jar-bytes")
    return FakeResponse(404)


def test_mod_download_then_rerun(monkeypatch, tmp_path):
    config = tmp_path / "mods.json"
    config.write_text(json.dumps({
        "repository_dir": str(tmp_path / "repo"),
        "mods": [{"project": "a"}, {"project": "missing"}, {}],
    }), encoding="utf-8")
    monkeypatch.setattr(api.SESSION, "get", fake_modrinth)
    monkeypatch.setattr("builtins.input", lambda prompt: "１.２１")
    folder = tmp_path / "repo" / "1.21"

    def summary():
        report = json.loads((folder / "download_report.json").read_text(encoding="utf-8"))
        return report["summary"]

    assert cli.run(config) == 0  # 現況：個別模組失敗仍回傳 0
    assert summary() == {"success": 1, "skipped": 0, "not_updated": 0, "error": 2, "total": 3}
    assert cli.run(config) == 0
    assert summary()["skipped"] == 1
    assert sorted(p.name for p in folder.iterdir()) == [
        "download_report.json", "installed.json", "mod-1.jar",
    ]


def test_mod_script_entry_cancel(monkeypatch):
    """`python modrinth_downloader.py` 入口：讀取 repo 內的 mods.json，輸入 q 取消。"""
    monkeypatch.setattr(api.SESSION, "get", lambda url, **kw: FakeResponse(json_data=[]))
    monkeypatch.setattr("builtins.input", lambda prompt: "q")
    with pytest.raises(SystemExit) as exit_info:
        runpy.run_path(str(ROOT / "modrinth_downloader.py"), run_name="__main__")
    assert exit_info.value.code == 0


def test_resourcepack_full_flow(monkeypatch, tmp_path):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("Selected Packs.txt", "\tNoFog\n")

    class Session(requests.Session):
        def get(self, url, **kwargs):
            if "picker" in url:
                return FakeResponse(text="<a class='version-item'>26.3</a>")
            if url.endswith("rpcategories.json"):
                return FakeResponse(json_data={"categories": [
                    {"category": "Unobtrusive", "packs": [{"name": "NoFog"}]},
                ]})
            return FakeResponse(content=buffer.getvalue())

        def post(self, url, data=None, **kwargs):
            assert json.loads(data["packs"]) == {"unobtrusive": ["NoFog"]}
            assert data["version"] == "26.3"
            return FakeResponse(json_data={"status": "success", "link": "/download/x.zip"})

    monkeypatch.setattr(resourcepacks.requests, "Session", Session)
    monkeypatch.setattr(resourcepacks, "DOWNLOAD_DIR", tmp_path)
    monkeypatch.setattr(resourcepacks, "read_input", lambda prompt: "26.3")
    assert resourcepacks.run() == 0
    assert [p.name for p in tmp_path.iterdir()] == ["VanillaTweaks_MC26.3.zip"]


def test_mod_download_with_corrupt_record(monkeypatch, tmp_path, capsys):
    config = tmp_path / "mods.json"
    config.write_text(json.dumps({
        "repository_dir": str(tmp_path / "repo"), "mods": [{"project": "a"}],
    }), encoding="utf-8")
    folder = tmp_path / "repo" / "1.21"
    folder.mkdir(parents=True)
    (folder / "installed.json").write_text("{bad", encoding="utf-8")
    monkeypatch.setattr(api.SESSION, "get", fake_modrinth)
    monkeypatch.setattr("builtins.input", lambda prompt: "1.21")
    assert cli.run(config) == 0
    assert "已備份" in capsys.readouterr().out
    [backup] = folder.glob("installed.json.*.bak")
    assert backup.read_text(encoding="utf-8") == "{bad"
    assert json.loads((folder / "installed.json").read_text(encoding="utf-8")) == {"a": "mod-1.jar"}
