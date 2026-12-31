"""P0-03：重試、429、截斷、暫存檔與原子發布。"""

from __future__ import annotations

import os
import time
from email.utils import formatdate

import pytest
import requests
from conftest import FakeResponse, file_info

from minecraft_tools.core.exceptions import DownloadError
from minecraft_tools.infrastructure import download_manager as dm
from minecraft_tools.infrastructure import filesystem as fs
from minecraft_tools.infrastructure import http_client as http


class Session:
    def __init__(self, *items):
        self.items, self.calls = list(items), 0

    def get(self, url, **kwargs):
        self.calls += 1
        assert kwargs["timeout"] and kwargs["stream"]
        item = self.items.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


class Interrupted(FakeResponse):
    def iter_content(self, chunk_size):
        yield b"jar"
        raise requests.exceptions.ChunkedEncodingError("cut")


@pytest.fixture
def sleeps(monkeypatch):
    seen = []
    monkeypatch.setattr("time.sleep", seen.append)
    return seen


def good():
    return FakeResponse(content=b"jar-bytes")


@pytest.mark.parametrize("first", [
    requests.Timeout(), requests.ConnectionError(), Interrupted(),
    FakeResponse(500), FakeResponse(503), FakeResponse(429),
    FakeResponse(content=b"jar"), FakeResponse(content=b"JAR-bytes"),
])
def test_retries_then_succeeds(tmp_path, sleeps, first):
    session = Session(first, good())
    dm.download_file(file_info(), tmp_path / "m.jar", session)
    assert session.calls == 2 and len(sleeps) == 1
    assert [p.name for p in tmp_path.iterdir()] == ["m.jar"]


@pytest.mark.parametrize("status", [403, 404])
def test_client_error_not_retried(tmp_path, sleeps, status):
    session = Session(FakeResponse(status))
    with pytest.raises(DownloadError):
        dm.download_file(file_info(), tmp_path / "m.jar", session)
    assert session.calls == 1 and sleeps == []


@pytest.mark.parametrize("response", [FakeResponse(500), FakeResponse(429), Interrupted()])
def test_gives_up_after_three(tmp_path, sleeps, response):
    session = Session(response, response, response)
    with pytest.raises(DownloadError):
        dm.download_file(file_info(), tmp_path / "m.jar", session)
    assert session.calls == 3 and len(sleeps) == 2
    assert list(tmp_path.iterdir()) == []


def test_long_rate_limit_not_waited(tmp_path, sleeps):
    session = Session(FakeResponse(429, headers={"Retry-After": "61"}))
    with pytest.raises(DownloadError):
        dm.download_file(file_info(), tmp_path / "m.jar", session)
    assert session.calls == 1 and sleeps == []


@pytest.mark.parametrize("headers, expected", [
    ({"Retry-After": "7"}, 7),
    ({"Retry-After": "7", "X-Ratelimit-Reset": "50"}, 7),
    ({"X-Ratelimit-Reset": "5"}, 5),
    ({"Retry-After": "soon"}, 10),
    ({"Retry-After": "inf"}, 10),
    ({}, 10),
])
def test_rate_limit_wait(headers, expected):
    assert http.rate_limit_wait(FakeResponse(429, headers=headers)) == expected


def test_retry_after_http_date():
    headers = {"Retry-After": formatdate(time.time() + 30, usegmt=True)}
    assert 28 <= http.rate_limit_wait(FakeResponse(429, headers=headers)) <= 31


def test_publish_never_overwrites(tmp_path):
    temp, target = tmp_path / "t.part", tmp_path / "m.jar"
    temp.write_bytes(b"new")
    target.write_bytes(b"old")
    with pytest.raises(FileExistsError):
        fs.publish(temp, target)
    with pytest.raises(FileExistsError):
        fs.copy_exclusive(temp, target)
    assert target.read_bytes() == b"old"


def test_copy_exclusive_removes_partial(monkeypatch, tmp_path):
    (tmp_path / "t").write_bytes(b"new")

    def fail(reader, writer):
        writer.write(b"n")
        raise OSError("disk full")

    monkeypatch.setattr(fs.shutil, "copyfileobj", fail)
    with pytest.raises(OSError):
        fs.copy_exclusive(tmp_path / "t", tmp_path / "out")
    assert [p.name for p in tmp_path.iterdir()] == ["t"]


def test_stale_part_file_does_not_block(tmp_path):
    (tmp_path / ".m.jar.part").write_bytes(b"left over")
    dm.download_file(file_info(), tmp_path / "m.jar", Session(good()))
    assert (tmp_path / "m.jar").read_bytes() == b"jar-bytes"
    assert (tmp_path / ".m.jar.part").read_bytes() == b"left over"


def test_publish_uses_rename_or_link(tmp_path):
    temp = tmp_path / "t.part"
    temp.write_bytes(b"new")
    fs.publish(temp, tmp_path / "m.jar")
    assert (tmp_path / "m.jar").read_bytes() == b"new"
    assert temp.exists() == (os.name != "nt")
