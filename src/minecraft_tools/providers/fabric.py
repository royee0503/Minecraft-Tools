"""Fabric Meta API 與 Fabric Maven。"""

from __future__ import annotations

import json
import re
from typing import Any
from urllib.parse import quote

import requests

from ..core.exceptions import InstallError
from ..infrastructure.http_client import require_https, send

META_URL = "https://meta.fabricmc.net/v2"
MAVEN_URL = "https://maven.fabricmc.net/"
TIMEOUT = (10, 60)


def _get(session: requests.Session, url: str) -> requests.Response:
    try:
        require_https(url)
        return send(lambda: session.get(url, timeout=TIMEOUT))
    except requests.RequestException as exc:
        raise InstallError(f"讀取 Fabric 資料失敗：{exc}") from exc


def _content(response: requests.Response, url: str) -> bytes:
    try:
        response.raise_for_status()
    except requests.RequestException as exc:
        raise InstallError(f"讀取 Fabric 資料失敗：{url}（{exc}）") from exc
    return response.content


def _json(content: bytes, url: str) -> Any:
    try:
        return json.loads(content)
    except ValueError as exc:
        raise InstallError(f"Fabric 資料不是有效 JSON：{url}") from exc


def loader_versions(session: requests.Session, game_version: str) -> list[dict[str, Any]]:
    """支援該遊戲版本的 Loader 清單（新的在前）；不支援時回傳空清單。"""
    url = f"{META_URL}/versions/loader/{quote(game_version, safe='')}"
    response = _get(session, url)
    if response.status_code == 400:  # 不支援的遊戲版本
        return []
    data = _json(_content(response, url), url)
    try:
        loaders = [item["loader"] for item in data]
        if not all(isinstance(loader["version"], str) for loader in loaders):
            raise TypeError("version 不是字串")
    except (KeyError, TypeError) as exc:
        raise InstallError(f"Fabric 資料格式異常：{exc!r}") from exc
    return loaders


def fetch_profile(
    session: requests.Session, game_version: str, loader_version: str,
) -> tuple[dict[str, Any], bytes]:
    """官方 Launcher 用的版本 JSON，回傳 (解析結果, 原始內容)。"""
    url = (
        f"{META_URL}/versions/loader/{quote(game_version, safe='')}"
        f"/{quote(loader_version, safe='')}/profile/json"
    )
    content = _content(_get(session, url), url)
    data = _json(content, url)
    if not isinstance(data, dict):
        raise InstallError(f"Fabric 資料格式異常：{url}")
    return data, content


def fetch_sha1(session: requests.Session, file_url: str) -> str:
    """Maven 上與檔案並列的 .sha1。和檔案來自同一伺服器，只能防傳輸損毀。"""
    url = f"{file_url}.sha1"
    text = _content(_get(session, url), url).decode("ascii", "replace").strip().lower()
    if not re.fullmatch(r"[0-9a-f]{40}", text):
        raise InstallError(f"缺少可用的雜湊，未安裝：{file_url}")
    return text
