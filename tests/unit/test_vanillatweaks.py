"""材質包下載器的現況基準。"""

from __future__ import annotations

import io
import zipfile

import pytest
from conftest import FakeResponse

from minecraft_tools.cli import resourcepacks as cli
from minecraft_tools.core.exceptions import (
    DownloadError,
    VanillaTweaksError,
    VersionNotFoundError,
)
from minecraft_tools.infrastructure import download_manager as dm
from minecraft_tools.infrastructure import filesystem as fs
from minecraft_tools.providers import vanillatweaks as site
from minecraft_tools.services import resourcepack_manager as rp


class FakeSession:
    def __init__(self, routes):
        self.routes, self.urls = routes, []

    def get(self, url, **kwargs):
        self.urls.append(url)
        return next((r for key, r in self.routes.items() if key in url), FakeResponse(404))


def zip_bytes(text=None):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        if text is None:
            archive.writestr("pack.mcmeta", "{}")
        else:
            archive.writestr("Selected Packs.txt", text)
    return buffer.getvalue()


@pytest.mark.parametrize("raw, expected", [
    ("２６．３", "26.3"), ("MC 1.21.4", "1.21.4"), ("v26。3", "26.3"), ("1.21.x", "1.21"),
])
def test_normalize(raw, expected):
    assert rp.normalize_version(raw) == expected


def test_candidates_and_pack_set():
    assert rp.version_candidates("1.21.11") == ["1.21.11", "1.21"]
    assert rp.pick_pack_set("26.4")[1] is rp.PACKS_26_3
    assert rp.pick_pack_set("1.21")[1] is rp.PACKS_1_21_11
    assert (len(rp.PACKS_26_3), len(rp.PACKS_1_21_11)) == (125, 122)
    assert site.category_key("Peace and Quiet") == "peace-and-quiet"


def test_supported_versions_parsed():
    html = "<a href='#' class='version-item'>26.3</a><a class=\"x version-item\">1.21</a>"
    session = FakeSession({"picker": FakeResponse(text=html)})
    assert site.get_supported_versions(session) == ["26.3", "1.21"]
    assert site.get_supported_versions(FakeSession({})) == []


def test_resolve_falls_back_to_major():
    data = {"categories": [{"category": "A B", "packs": [{"name": "p"}],
                            "categories": [{"category": "c", "packs": [{"name": "q"}]}]}]}
    session = FakeSession({"/1.21/": FakeResponse(json_data=data)})
    assert rp.resolve_version(session, "1.21.4", ["1.21"]) == ("1.21", {"p": "a-b", "q": "a-b.c"})
    assert len(session.urls) == 1
    with pytest.raises(VersionNotFoundError):
        rp.resolve_version(session, "9.9", [])


def test_categories_403():
    with pytest.raises(VanillaTweaksError):
        site.get_pack_categories(FakeSession({"rpcategories": FakeResponse(403)}), "26.3")


def test_unique_path(tmp_path):
    (tmp_path / "a.zip").touch()
    (tmp_path / "a (1).zip").touch()
    assert fs.unique_path(tmp_path / "a.zip").name == "a (2).zip"


def test_download_zip_keeps_existing(tmp_path):
    (tmp_path / "a.zip").write_bytes(b"old")
    session = FakeSession({"x": FakeResponse(content=zip_bytes())})
    result = dm.download_zip(session, "https://x", tmp_path / "a.zip")
    assert result.name == "a (1).zip"
    assert (tmp_path / "a.zip").read_bytes() == b"old"


@pytest.mark.parametrize("response", [FakeResponse(content=b"<html>"), FakeResponse(500)])
def test_download_zip_failure_leaves_nothing(tmp_path, response):
    with pytest.raises(DownloadError):
        dm.download_zip(FakeSession({"x": response}), "https://x", tmp_path / "a.zip")
    assert list(tmp_path.iterdir()) == []


def test_read_selected_packs(tmp_path):
    path = tmp_path / "a.zip"
    path.write_bytes(zip_bytes("Version\n\tp\n\tq\nCombined packs:\n\tz\n"))
    assert rp.read_selected_packs(path) == ["p", "q"]
    path.write_bytes(zip_bytes())
    assert rp.read_selected_packs(path) == []


@pytest.mark.parametrize("keys, expected", [
    ("q", None), ("\x03", None), ("26a.3\r", "26.3"), ("1\x082\r", "2"), ("\r", ""),
])
def test_read_keys(keys, expected):
    iterator = iter(keys)
    assert cli._read_keys("", lambda: next(iterator)) == expected


@pytest.mark.parametrize("inputs, expected", [
    ([""], "26.3"), (["abc", "1.21.4"], "1.21.4"), (["quit"], None), ([None], None),
])
def test_ask_version(monkeypatch, inputs, expected):
    answers = iter(inputs)
    monkeypatch.setattr(cli, "read_input", lambda prompt: next(answers))
    assert cli.ask_version(["1.21", "26.3"]) == expected
