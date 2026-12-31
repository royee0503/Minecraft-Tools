"""把 Fabric Loader 加進安裝計畫。"""

from __future__ import annotations

import re
from dataclasses import replace

import requests

from ..core.exceptions import InstallError
from ..models.install import Document, FileTask, InstallPlan
from ..providers import fabric

_PART = r"[A-Za-z0-9_+-][A-Za-z0-9._+-]*"


def maven_path(name: str) -> str:
    """group:artifact:version[:classifier] 轉成 Maven 路徑。"""
    parts = name.split(":")
    if len(parts) not in (3, 4) or not all(re.fullmatch(_PART, part) for part in parts):
        raise InstallError(f"函式庫名稱格式異常：{name!r}")
    group, artifact, version = parts[:3]
    suffix = f"-{parts[3]}" if len(parts) == 4 else ""
    return f"{group.replace('.', '/')}/{artifact}/{version}/{artifact}-{version}{suffix}.jar"


def choose_loader(session: requests.Session, game_version: str, wanted: str | None) -> str:
    """指定版本必須在官方相容清單內；未指定時取最新的穩定版。不自動降級到非穩定版。"""
    loaders = fabric.loader_versions(session, game_version)
    if not loaders:
        raise InstallError(f"Fabric 不支援 Minecraft {game_version}")
    if wanted:
        if any(item.get("version") == wanted for item in loaders):
            return wanted
        raise InstallError(f"Fabric Loader {wanted} 不支援 Minecraft {game_version}")
    stable = next((item for item in loaders if item.get("stable")), None)
    if stable is None:
        raise InstallError("沒有穩定版的 Fabric Loader，請用 --loader-version 指定版本")
    return stable["version"]


def add_fabric(
    session: requests.Session, plan: InstallPlan, wanted: str | None = None,
) -> InstallPlan:
    """回傳加上 Fabric 函式庫與版本 JSON 的新計畫。不寫入任何東西。"""
    loader = choose_loader(session, plan.version, wanted)
    profile, content = fabric.fetch_profile(session, plan.version, loader)
    profile_id = f"fabric-loader-{loader}-{plan.version}"
    if (
        profile.get("id") != profile_id
        or profile.get("inheritsFrom") != plan.version
        or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+ -]*", profile_id)
    ):
        raise InstallError("Fabric 回傳的版本設定與要求不符")

    tasks = {task.path: task for task in plan.tasks}
    try:
        for library in profile["libraries"]:
            relative = maven_path(library["name"])
            url = library.get("url", fabric.MAVEN_URL).rstrip("/") + "/" + relative
            sha1 = library.get("sha1") or fabric.fetch_sha1(session, url)
            task = FileTask(f"libraries/{relative}", url, sha1, library.get("size"), "fabric")
            if tasks.setdefault(task.path, task).sha1 != sha1:
                raise InstallError(f"同一路徑有不同內容：{task.path}")
    except (KeyError, TypeError, AttributeError) as exc:
        raise InstallError(f"Fabric 資料格式異常：{exc!r}") from exc

    document = Document(f"versions/{profile_id}/{profile_id}.json", content, "fabric-profile")
    return replace(
        plan, tasks=list(tasks.values()), documents=[document], loader_version=loader,
    )
