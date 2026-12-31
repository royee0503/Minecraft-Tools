"""Mojang 版本資料（piston-meta）。"""

from __future__ import annotations

import hashlib
import json
from typing import Any

import requests

from ..core.exceptions import InstallError
from ..infrastructure.http_client import require_https, send

MANIFEST_URL = "https://piston-meta.mojang.com/mc/game/version_manifest_v2.json"
ASSET_URL = "https://resources.download.minecraft.net"
USER_AGENT = "mc-mod-manager/2.0 (https://github.com/royee0503)"
TIMEOUT = (10, 60)


def fetch_json(session: requests.Session, url: str, sha1: str | None = None) -> dict[str, Any]:
    """下載 JSON；有提供 sha1 時先驗證原始內容。"""
    try:
        require_https(url)
        response = send(lambda: session.get(url, timeout=TIMEOUT))
        response.raise_for_status()
    except requests.RequestException as exc:
        raise InstallError(f"讀取版本資料失敗：{exc}") from exc

    if sha1 and hashlib.sha1(response.content).hexdigest() != sha1.lower():
        raise InstallError(f"版本資料雜湊不符：{url}")
    try:
        data = json.loads(response.content)
    except ValueError as exc:
        raise InstallError(f"版本資料不是有效 JSON：{url}") from exc
    if not isinstance(data, dict):
        raise InstallError(f"版本資料格式異常：{url}")
    return data


def find_version(session: requests.Session, version: str) -> dict[str, Any]:
    """回傳官方 manifest 中指定版本的項目。"""
    versions = fetch_json(session, MANIFEST_URL).get("versions")
    if not isinstance(versions, list) or not all(isinstance(v, dict) for v in versions):
        raise InstallError("版本清單格式異常")
    for entry in versions:
        if entry.get("id") == version:
            return entry
    raise InstallError(f"找不到 Minecraft 版本：{version}")
