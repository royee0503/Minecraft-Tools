"""Vanilla Tweaks 網站存取。"""

from __future__ import annotations

import json
import re
from typing import Any

import requests

from ..core.exceptions import VanillaTweaksError, VersionNotFoundError
from ..infrastructure.http_client import send

SITE = "https://vanillatweaks.net"


# 模擬瀏覽器送出請求，跟在網站上按「Download」一樣。
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:144.0) "
        "Gecko/20100101 Firefox/144.0"
    ),
    "Referer": f"{SITE}/picker/resource-packs/",
    "Origin": SITE,
    "X-Requested-With": "XMLHttpRequest",
}


TIMEOUT = (10, 120)


def get_supported_versions(session: requests.Session) -> list[str]:
    """
    從網站的材質包選擇頁面，讀取目前支援的版本清單。
    例如：["26.3", "26.2", "26.1", "1.21", ...]

    清單是每次執行時即時從網站讀的，網站新增版本（例如 26.4）
    不用改程式就會自動出現。

    讀取失敗時回傳空清單；這時程式會改成直接向網站探測版本，
    所以讀不到清單並不會讓下載失敗。
    """

    try:
        response = send(
            lambda: session.get(f"{SITE}/picker/resource-packs/", timeout=TIMEOUT)
        )
        response.raise_for_status()
    except requests.RequestException:
        return []

    # 版本按鈕的 HTML 長這樣：<a href='#' class='version-item'>26.2</a>
    # 這裡放寬一點：class 裡有 version-item 就算，後面有其他屬性也可以。
    versions = re.findall(
        r"class=['\"][^'\"]*version-item[^'\"]*['\"][^>]*>\s*([\d.]+)\s*</a>",
        response.text
    )

    # 只保留長得像版本號的字串，並去除重複、保留原本順序。
    versions = [v for v in versions if re.fullmatch(r"\d+(\.\d+)+", v)]
    return list(dict.fromkeys(versions))


def category_key(name: str) -> str:
    """
    把分類名稱轉成網站使用的代號。
    規則：轉小寫，英數字以外的字元都換成 "-"。
    例如 "Peace and Quiet" -> "peace-and-quiet"
    """
    return re.sub(r"[^a-z0-9]", "-", name.lower())


def get_pack_categories(
    session: requests.Session,
    version: str
) -> dict[str, str]:
    """
    下載指定版本的分類清單，
    建立「材質包名稱 -> 分類路徑」的對照表。

    子分類用 "." 連接，例如：
        QuieterWolves -> peace-and-quiet.mobs
        NoFog         -> unobtrusive

    網站沒有這個版本時（404）丟出 VersionNotFoundError。
    """

    url = f"{SITE}/assets/resources/json/{version}/rpcategories.json"

    try:
        response = send(lambda: session.get(url, timeout=TIMEOUT))
    except requests.RequestException as exc:
        raise VanillaTweaksError(f"連線 Vanilla Tweaks 失敗：{exc}") from exc

    if response.status_code == 404:
        raise VersionNotFoundError(
            f"Vanilla Tweaks 目前沒有 {version} 版本的材質包。"
        )

    if response.status_code == 403:
        raise VanillaTweaksError(
            "網站拒絕了這次連線（403），可能被防機器人機制擋下，請稍後再試。"
        )

    try:
        response.raise_for_status()
        data = response.json()
    except (requests.RequestException, ValueError) as exc:
        raise VanillaTweaksError(f"讀取分類資料失敗：{exc}") from exc

    pack_map: dict[str, str] = {}

    def walk(categories: list[dict[str, Any]], path: list[str]) -> None:
        """遞迴走訪分類與子分類。"""
        for category in categories:
            current = path + [category_key(category["category"])]

            for pack in category.get("packs", []):
                pack_map[pack["name"]] = ".".join(current)

            if category.get("categories"):
                walk(category["categories"], current)

    try:
        walk(data.get("categories", []), [])
    except (KeyError, TypeError, AttributeError) as exc:
        raise VanillaTweaksError(f"分類資料格式異常：{exc!r}") from exc

    if not pack_map:
        raise VanillaTweaksError("分類資料是空的，無法繼續。")

    return pack_map


def request_zip(
    session: requests.Session,
    version: str,
    selected: dict[str, list[str]]
) -> str:
    """
    把選好的材質包送給網站，
    網站會即時打包，並回傳下載連結。
    """

    url = f"{SITE}/assets/server/zipresourcepacks.php"

    try:
        response = send(
            lambda: session.post(
                url,
                data={
                    "packs": json.dumps(selected),
                    "version": version,
                },
                timeout=TIMEOUT,
            )
        )
        response.raise_for_status()
        result = json.loads(response.text)

    except requests.RequestException as exc:
        raise VanillaTweaksError(f"請網站打包失敗：{exc}") from exc

    except ValueError as exc:
        raise VanillaTweaksError(
            "網站回傳的內容不是 JSON，可能被防機器人機制擋下。"
        ) from exc

    if not isinstance(result, dict):
        raise VanillaTweaksError("網站回傳的打包結果格式異常。")

    if result.get("status") != "success" or not result.get("link"):
        raise VanillaTweaksError(
            f"網站打包失敗：{result.get('message', result)}"
        )

    link = result["link"]
    # 只接受網站自己的路徑，避免拼接後指向其他主機。
    if not isinstance(link, str) or not link.startswith("/"):
        raise VanillaTweaksError(f"網站回傳的下載連結格式異常：{link!r}")

    return SITE + link
