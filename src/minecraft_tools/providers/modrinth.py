"""Modrinth API 與版本挑選。"""

from __future__ import annotations

import json
from typing import Any
from urllib.parse import quote

import requests

from ..core.exceptions import ModrinthError
from ..infrastructure.http_client import secure, send

API_BASE = "https://api.modrinth.com/v2"


# Modrinth 要求 User-Agent 能辨識「是哪個程式、怎麼聯絡作者」。
USER_AGENT = "mc-mod-manager/2.0 (https://github.com/royee0503)"


TIMEOUT = (10, 60)          # (連線逾時, 讀取逾時) 秒
PROJECTS_BATCH_SIZE = 50    # 一次最多查詢幾個專案名稱


# 所有 HTTP 請求共用同一個 Session：重複使用連線，User-Agent 只需設定一次。
SESSION = secure(requests.Session())
SESSION.headers["User-Agent"] = USER_AGENT


# 已查過的專案名稱 {專案 ID: 名稱}。同一次執行內不重複查詢。
PROJECT_NAME_CACHE: dict[str, str] = {}


def api_get(path: str, params: dict[str, Any] | None = None) -> Any:
    """
    對 Modrinth API 發送 GET 請求，回傳解析後的 JSON。
    重試規則見 infrastructure/http_client.py。
    """
    url = f"{API_BASE}{path}"

    try:
        response = send(
            lambda: SESSION.get(url, params=params, timeout=TIMEOUT),
            lambda wait: print(f"  - Modrinth 請求過多，等待 {wait} 秒後重試…"),
        )
    except requests.RequestException as exc:
        raise ModrinthError(f"連線 Modrinth API 失敗：{exc}") from exc

    if response.status_code == 429:
        raise ModrinthError("Modrinth API 回覆 429（請求過多），請稍後再試。")

    if response.status_code == 404:
        raise ModrinthError(f"Modrinth 找不到專案或版本（識別值錯誤、已下架或未公開）：{url}")

    try:
        response.raise_for_status()
        return response.json()
    except ValueError as exc:
        # 要放在 RequestException 前面：
        # 新版 requests 的 JSON 錯誤同時屬於兩種例外。
        raise ModrinthError("Modrinth API 回傳的內容不是有效 JSON。") from exc
    except requests.RequestException as exc:
        raise ModrinthError(f"Modrinth API 回應錯誤：{exc}") from exc


def get_project_versions(
    project: str,
    game_version: str | None,
    loaders: list[str],
) -> list[dict[str, Any]]:
    """
    查詢模組在指定 Minecraft 版本與 Loader 下的所有版本，新版在前。
    game_version 為 None 時不限制遊戲版本（用來查模組最新支援到哪一版）。
    """
    params: dict[str, Any] = {
        "loaders": json.dumps(loaders),
        "include_changelog": "false",
    }
    if game_version is not None:
        params["game_versions"] = json.dumps([game_version])

    data = api_get(f"/project/{quote(project, safe='')}/version", params)

    if not isinstance(data, list):
        raise ModrinthError(f"專案 {project} 的版本資料格式不符合預期。")

    # API 通常已經新版在前，但文件沒有保證，自己排序比較保險。
    return sorted(
        data,
        key=lambda v: v.get("date_published", ""),
        reverse=True,
    )


def get_project_names(projects: list[str]) -> dict[str, str]:
    """
    查詢多個專案（專案 ID 或 slug 都可以），回傳 {專案 ID: 名稱}。

    - 每 PROJECTS_BATCH_SIZE 個合併成一次請求。
    - 查過的名稱會記在 PROJECT_NAME_CACHE，同一次執行不會重複查詢。
    - 某一批查詢失敗時直接略過，呼叫端會改顯示 ID。
    """
    names: dict[str, str] = {}
    to_query: list[str] = []

    for project in dict.fromkeys(projects):  # 去除重複，保留順序
        if project in PROJECT_NAME_CACHE:
            names[project] = PROJECT_NAME_CACHE[project]
        else:
            to_query.append(project)

    for start in range(0, len(to_query), PROJECTS_BATCH_SIZE):
        batch = to_query[start:start + PROJECTS_BATCH_SIZE]
        try:
            data = api_get("/projects", {"ids": json.dumps(batch)})
        except ModrinthError:
            continue
        if not isinstance(data, list):
            continue
        for item in data:
            if isinstance(item, dict) and "id" in item:
                title = item.get("title", item["id"])
                PROJECT_NAME_CACHE[item["id"]] = title
                names[item["id"]] = title

    return names


def get_known_game_versions() -> set[str] | None:
    """
    向 Modrinth 取得所有 Minecraft 版本名稱，用來檢查使用者輸入。
    查詢失敗、格式不符或清單是空的時回傳 None，呼叫端不可把任何版本視為已確認。
    """
    try:
        data = api_get("/tag/game_version")
    except ModrinthError:
        return None
    if not isinstance(data, list):
        return None
    versions = {
        item["version"] for item in data
        if isinstance(item, dict) and isinstance(item.get("version"), str) and item["version"]
    }
    return versions or None


def _valid_files(version: dict[str, Any]) -> list[dict[str, Any]]:
    """回傳版本中具有下載網址與檔名的檔案。"""
    return [
        f for f in (version.get("files") or [])
        if isinstance(f, dict) and f.get("url") and f.get("filename")
    ]


def choose_version(
    versions: list[dict[str, Any]],
    allowed_types: list[str],
) -> dict[str, Any] | None:
    """從版本清單中挑出第一個（最新）允許類型、仍上架、且有檔案的版本。"""
    for version in versions:
        if (
            version.get("version_type") in allowed_types
            and version.get("status", "listed") == "listed"
            and _valid_files(version)
        ):
            return version
    return None


def choose_file(version: dict[str, Any]) -> dict[str, Any] | None:
    """優先選擇標記為 primary 的檔案，否則用第一個有效檔案。"""
    files = _valid_files(version)
    if not files:
        return None
    return next((f for f in files if f.get("primary")), files[0])


def get_version(version_id: str) -> dict[str, Any]:
    """以版本 ID 取得單一版本。"""
    data = api_get(f"/version/{quote(version_id, safe='')}")
    if not isinstance(data, dict):
        raise ModrinthError(f"版本 {version_id} 的資料格式不符合預期。")
    return data
