"""只允許 HTTPS。"""

from __future__ import annotations

import pytest
import requests
from conftest import FakeResponse, file_info

from minecraft_tools.core.exceptions import DownloadError, VanillaTweaksError
from minecraft_tools.infrastructure import download_manager as dm
from minecraft_tools.infrastructure import http_client as http
from minecraft_tools.providers import modrinth, vanillatweaks


def test_http_download_rejected_before_request(tmp_path):
    with pytest.raises(DownloadError, match="HTTPS"):
        dm.download_file(file_info(url="http://x/a.jar"), tmp_path / "a.jar", None)
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("session", [http.secure(requests.Session()), modrinth.SESSION])
def test_secure_session_blocks_http_adapter(session):
    """重新導向到 http:// 時 requests 會走這個 adapter。"""
    with pytest.raises(http.InsecureURLError):
        session.get_adapter("http://example.com").send(
            requests.Request("GET", "http://example.com").prepare()
        )


def test_insecure_url_not_retried():
    calls = []

    def request():
        calls.append(1)
        raise http.InsecureURLError("http")

    with pytest.raises(http.InsecureURLError):
        http.send(request)
    assert len(calls) == 1


@pytest.mark.parametrize("link", ["@evil.example/x.zip", "https://evil.example/x.zip", 5])
def test_resourcepack_link_must_be_site_path(link):
    class Session:
        def post(self, url, **kwargs):
            return FakeResponse(json_data={"status": "success", "link": link})

    with pytest.raises(VanillaTweaksError):
        vanillatweaks.request_zip(Session(), "26.3", {})
