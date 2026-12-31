"""模組下載器的現況基準。重構後這些行為必須維持。"""

from __future__ import annotations

import hashlib
import json
import runpy

import pytest
import requests
from conftest import ROOT, FakeResponse, file_info, mod_version

from minecraft_tools.cli import mods as cli
from minecraft_tools.core import config as cfg
from minecraft_tools.core.exceptions import DownloadError, ModrinthError
from minecraft_tools.infrastructure import download_manager as dm
from minecraft_tools.models import mods as models
from minecraft_tools.providers import modrinth as api
from minecraft_tools.services import mod_manager as mm


def write_config(tmp_path, raw):
    path = tmp_path / "mods.json"
    path.write_text(raw if isinstance(raw, str) else json.dumps(raw), encoding="utf-8")
    return path


def queue(monkeypatch, *responses):
    """依序回應 SESSION.get；回傳呼叫紀錄。"""
    items, calls = list(responses), []

    def get(url, **kwargs):
        calls.append((url, kwargs))
        item = items.pop(0)
        if isinstance(item, Exception):
            raise item
        return item

    monkeypatch.setattr(api.SESSION, "get", get)
    return calls


# ---- 設定檔 ----

def test_config_defaults(tmp_path):
    config = cfg.load_config(write_config(tmp_path, {"mods": [{"project": "a"}]}))
    assert config.loaders == ["fabric"]
    assert config.version_types == ["release"]
    assert config.repository_dir.name == "Minecraft Mod Repository"


@pytest.mark.parametrize("raw", [
    "{bad", [], {}, {"mods": []},
    {"mods": [{}], "loaders": []},
    {"mods": [{}], "version_types": "release"},
])
def test_config_rejected(tmp_path, raw):
    path = write_config(tmp_path, raw)
    with pytest.raises(ModrinthError):
        cfg.load_config(path)


def test_config_missing(tmp_path):
    with pytest.raises(ModrinthError):
        cfg.load_config(tmp_path / "none.json")


def test_config_path_is_next_to_script(monkeypatch):
    seen = []
    monkeypatch.setattr(cli, "main", lambda path: seen.append(path) or 0)
    with pytest.raises(SystemExit):
        runpy.run_path(str(ROOT / "modrinth_downloader.py"), run_name="__main__")
    assert seen == [ROOT / "mods.json"]


@pytest.mark.parametrize("version", ["1.21.1", "24w14a", "26.4.1"])
def test_version_folder_accepted(version):
    assert cfg.safe_version_folder(version) == version


@pytest.mark.parametrize("version", ["../x", "..", "-x", "a/b", "a\\b", ""])
def test_version_folder_rejected(version):
    with pytest.raises(ModrinthError):
        cfg.safe_version_folder(version)


# ---- API 重試 ----

@pytest.mark.parametrize("first", [
    requests.Timeout(), requests.ConnectionError(),
    FakeResponse(500), FakeResponse(429, headers={"X-Ratelimit-Reset": "1"}),
])
def test_api_get_retries_then_succeeds(monkeypatch, first):
    calls = queue(monkeypatch, first, FakeResponse(json_data=[1]))
    assert api.api_get("/x") == [1]
    assert len(calls) == 2
    assert calls[0][1]["timeout"] == api.TIMEOUT


@pytest.mark.parametrize("responses", [
    [requests.Timeout()] * 3,
    [FakeResponse(500)] * 3,
    [FakeResponse(404)],
    [FakeResponse(429, headers={"X-Ratelimit-Reset": "61"})],
    [FakeResponse(json_data=ValueError("bad"))],
])
def test_api_get_fails(monkeypatch, responses):
    calls = queue(monkeypatch, *responses)
    with pytest.raises(ModrinthError):
        api.api_get("/x")
    assert len(calls) == len(responses)


# ---- 挑選版本與檔案 ----

def test_versions_sorted_newest_first(monkeypatch):
    calls = queue(monkeypatch, FakeResponse(json_data=[
        {"date_published": "2025"}, {"date_published": "2026"},
    ]))
    result = api.get_project_versions("a/b", "1.21", ["fabric"])
    assert [v["date_published"] for v in result] == ["2026", "2025"]
    assert calls[0][0].endswith("/project/a%2Fb/version")
    assert calls[0][1]["params"]["game_versions"] == '["1.21"]'


def test_choose_version_filters():
    good = mod_version()
    versions = [
        mod_version(version_type="beta"),
        mod_version(status="archived"),
        mod_version(files=[]),
        good,
    ]
    assert api.choose_version(versions, ["release"]) is good
    assert api.choose_version([], ["release"]) is None


def test_choose_file_prefers_primary():
    first = file_info(filename="a.jar", primary=False)
    second = file_info(filename="b.jar")
    assert api.choose_file(mod_version(files=[first, second])) is second
    assert api.choose_file(mod_version(files=[first])) is first


# ---- 下載與驗證 ----

def test_download_verifies_and_cleans_temp(monkeypatch, tmp_path):
    queue(monkeypatch, FakeResponse(content=b"jar-bytes"))
    target = tmp_path / "v" / "mod-1.jar"
    dm.download_file(file_info(), target, api.SESSION)
    assert target.read_bytes() == b"jar-bytes"
    assert list(target.parent.iterdir()) == [target]


def test_download_sha1_fallback(monkeypatch, tmp_path):
    queue(monkeypatch, FakeResponse(content=b"jar-bytes"))
    info = file_info(hashes={"sha1": hashlib.sha1(b"jar-bytes").hexdigest()})
    dm.download_file(info, tmp_path / "mod-1.jar", api.SESSION)
    assert (tmp_path / "mod-1.jar").exists()


@pytest.mark.parametrize("response, override", [
    (FakeResponse(content=b"jar-bytes"), {"size": 1}),
    (FakeResponse(content=b"jar-bytes"), {"hashes": {"sha512": "0"}}),
    (FakeResponse(content=b"jar"), {}),
    (FakeResponse(404), {}),
    (requests.Timeout(), {}),
])
def test_download_failure_leaves_nothing(monkeypatch, tmp_path, response, override):
    queue(monkeypatch, *[response] * 3)
    with pytest.raises(DownloadError):
        dm.download_file(file_info(**override), tmp_path / "mod-1.jar", api.SESSION)
    assert list(tmp_path.iterdir()) == []


def test_download_without_hash_makes_no_request(monkeypatch, tmp_path):
    calls = queue(monkeypatch)
    with pytest.raises(DownloadError):
        dm.download_file(file_info(hashes={}), tmp_path / "mod-1.jar", api.SESSION)
    assert calls == []


def test_download_never_overwrites(monkeypatch, tmp_path):
    queue(monkeypatch, FakeResponse(content=b"jar-bytes"))
    target = tmp_path / "mod-1.jar"
    target.write_bytes(b"original")
    with pytest.raises(DownloadError):
        dm.download_file(file_info(), target, api.SESSION)
    assert target.read_bytes() == b"original"


def test_download_publish_failure_leaves_nothing(monkeypatch, tmp_path):
    queue(monkeypatch, FakeResponse(content=b"jar-bytes"))

    def disk_full(*args):
        raise OSError("disk full")

    monkeypatch.setattr(dm, "publish", disk_full)
    with pytest.raises(OSError):
        dm.download_file(file_info(), tmp_path / "mod-1.jar", api.SESSION)
    assert list(tmp_path.iterdir()) == []


# ---- installed.json ----

def test_installed_roundtrip_format(tmp_path):
    mm.save_installed(tmp_path, {"b": "b.jar", "a": "模組.jar"})
    text = (tmp_path / "installed.json").read_text(encoding="utf-8")
    assert text == '{\n  "a": "模組.jar",\n  "b": "b.jar"\n}'
    assert mm.load_installed(tmp_path) == {"a": "模組.jar", "b": "b.jar"}


@pytest.mark.parametrize("content", [None, "{bad", "[]"])
def test_installed_unreadable_is_empty(tmp_path, content):
    # 現況（已知風險）：損壞檔被當成空的，之後會被覆寫。P0-09 將改變。
    if content is not None:
        (tmp_path / "installed.json").write_text(content, encoding="utf-8")
    assert mm.load_installed(tmp_path) == {}


def test_old_version_warning(tmp_path):
    (tmp_path / "old.jar").touch()
    assert "old.jar" in mm.old_version_warning(tmp_path, {"a": "old.jar"}, "a", "new.jar")
    assert mm.old_version_warning(tmp_path, {"a": "gone.jar"}, "a", "new.jar") is None


# ---- 單一模組 ----

def process(monkeypatch, tmp_path, versions, installed=None, known=frozenset()):
    monkeypatch.setattr(mm, "get_project_versions", lambda *a: versions)
    config = models.Config([{}], ["fabric"], ["release"], tmp_path)
    installed = {} if installed is None else installed
    return mm.process_mod({"project": "a"}, "1.21", config, tmp_path, installed, set(known))


@pytest.mark.parametrize("content", [b"truncated", b"jar", b"JAR-bytes"])
def test_existing_bad_file_reported_and_kept(monkeypatch, tmp_path, content):
    (tmp_path / "mod-1.jar").write_bytes(content)
    installed = {}
    result = process(monkeypatch, tmp_path, [mod_version()], installed)
    assert result.result == models.RESULT_ERROR
    assert "未覆蓋" in result.status
    assert installed == {}
    assert (tmp_path / "mod-1.jar").read_bytes() == content


def test_existing_good_file_skipped(monkeypatch, tmp_path):
    (tmp_path / "mod-1.jar").write_bytes(b"jar-bytes")
    installed = {}
    result = process(monkeypatch, tmp_path, [mod_version()], installed)
    assert result.result == models.RESULT_SKIPPED
    assert installed == {"a": "mod-1.jar"}


def test_existing_file_without_hash_is_flagged(monkeypatch, tmp_path):
    (tmp_path / "mod-1.jar").write_bytes(b"x")
    result = process(monkeypatch, tmp_path, [mod_version(file_info(hashes={}))])
    assert result.result == models.RESULT_SKIPPED
    assert "未驗證" in result.status


def test_non_jar_rejected(monkeypatch, tmp_path):
    versions = [mod_version(file_info(filename="x.zip"))]
    assert process(monkeypatch, tmp_path, versions).result == models.RESULT_ERROR


def test_filename_path_is_stripped(monkeypatch, tmp_path):
    queue(monkeypatch, FakeResponse(content=b"jar-bytes"))
    versions = [mod_version(file_info(filename="../../evil.jar"))]
    result = process(monkeypatch, tmp_path, versions)
    assert result.filename == "evil.jar"
    assert (tmp_path / "evil.jar").exists()


def test_required_dependency_warned_not_downloaded(monkeypatch, tmp_path):
    (tmp_path / "mod-1.jar").write_bytes(b"jar-bytes")
    monkeypatch.setattr(mm, "get_project_names", lambda ids: {"dep": "Dependency"})
    versions = [mod_version(dependencies=[
        {"dependency_type": "required", "project_id": "dep"},
        {"dependency_type": "required", "project_id": "listed"},
        {"dependency_type": "optional", "project_id": "opt"},
    ])]
    result = process(monkeypatch, tmp_path, versions, known={"listed"})
    assert len(result.warnings) == 1
    assert result.warnings[0].endswith("Dependency")


def test_not_updated_when_only_beta(monkeypatch, tmp_path):
    result = process(monkeypatch, tmp_path, [mod_version(version_type="beta")])
    assert result.result == models.RESULT_NOT_UPDATED
    assert "beta" in result.status
