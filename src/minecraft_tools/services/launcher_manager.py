"""
在官方 Launcher 新增一個安裝設定。

只新增，不修改或覆蓋既有 profile；保留所有未知欄位；寫入前備份。
Launcher 正在執行、設定檔損壞或在寫入前被改動時都不寫入。
"""

from __future__ import annotations

import csv
import json
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

from ..core.exceptions import InstallError
from . import install_transaction as transactions

# 檔名取自官方 fabric-installer 的 LauncherType。
PROFILE_FILES = ("launcher_profiles.json", "launcher_profiles_microsoft_store.json")

# Store 版程序是 Minecraft.exe；傳統版是 MinecraftLauncher.exe。
LAUNCHER_PROCESSES = {
    "win32": {"minecraft.exe", "minecraftlauncher.exe"},
    "darwin": {"minecraft", "launcher"},
    "linux": {"minecraft-launcher"},
}


def launcher_running() -> bool:
    """官方 Launcher 是否正在執行。無法判斷時丟出 InstallError，不冒險寫入。"""
    windows = sys.platform == "win32"
    command = ["tasklist", "/FO", "CSV", "/NH"] if windows else ["ps", "-A", "-o", "comm="]
    try:
        output = subprocess.run(
            command, capture_output=True, text=True, errors="replace", check=True, timeout=30,
        ).stdout
    except (OSError, subprocess.SubprocessError) as exc:
        raise InstallError(f"無法確認 Launcher 是否執行中，未寫入設定：{exc}") from exc
    if windows:
        names = (row[0] for row in csv.reader(output.splitlines()) if row)
    else:
        names = (Path(line.strip()).name for line in output.splitlines())
    wanted = LAUNCHER_PROCESSES.get(sys.platform, set())
    return any(name.lower() in wanted for name in names)


@dataclass
class ProfileChange:
    filename: str
    original: bytes
    new: bytes | None     # None 表示相同的設定已經存在
    name: str
    game_dir: str


def _load(path: Path) -> tuple[bytes, dict]:
    try:
        original = path.read_bytes()
        data = json.loads(original.decode("utf-8-sig"))
    except (OSError, ValueError) as exc:
        raise InstallError(f"無法讀取 {path.name}，未修改：{exc}") from exc
    if not isinstance(data, dict) or not isinstance(data.get("profiles"), dict):
        raise InstallError(f"{path.name} 格式不符，未修改")
    return original, data


def _serialize(data: dict, original: bytes) -> bytes:
    """依 Launcher 原本的寫法輸出（兩格縮排、" : "、換行符號、BOM、非 ASCII 跳脫）。"""
    # 原檔是純 ASCII 時，非 ASCII 字元沿用 \\uXXXX 寫法。
    text = json.dumps(
        data, ensure_ascii=original.isascii(), indent=2, separators=(",", " : "),
    )
    if b"\r\n" in original:
        text = text.replace("\n", "\r\n")
    if original.endswith(b"\n"):
        text += "\r\n" if b"\r\n" in original else "\n"
    encoding = "utf-8-sig" if original.startswith(b"\xef\xbb\xbf") else "utf-8"
    return text.encode(encoding)


def choose_profile_file(root: Path, filename: str | None = None) -> str:
    if filename:
        if not (root / filename).is_file():
            raise InstallError(f"{root} 裡沒有 {filename}")
        return filename
    found = [name for name in PROFILE_FILES if (root / name).is_file()]
    if not found:
        raise InstallError(
            f"{root} 裡沒有 Launcher 設定檔。--dir 須是官方 Launcher 的遊戲目錄，"
            "並至少啟動過一次 Launcher"
        )
    if len(found) > 1:
        raise InstallError(f"同時有兩種設定檔，請用 --launcher-file 指定：{'、'.join(found)}")
    return found[0]


def plan_profile(root: Path, version_id: str, filename: str | None = None) -> ProfileChange:
    """計算要做的修改，不寫入任何東西。"""
    if launcher_running():
        raise InstallError("官方 Launcher 正在執行，請關閉後重試")
    filename = choose_profile_file(root, filename)
    original, data = _load(root / filename)
    profiles = data["profiles"]
    game_dir = str((root / "instances" / version_id).resolve())
    name = f"mctools {version_id}"
    key = f"mctools-{version_id}"

    for profile in profiles.values():
        if (
            isinstance(profile, dict)
            and profile.get("lastVersionId") == version_id
            and profile.get("gameDir") == game_dir
        ):
            return ProfileChange(filename, original, None, str(profile.get("name", name)), game_dir)
    if key in profiles:
        raise InstallError(f"已有名為 {key} 但內容不同的 profile，未覆蓋")

    now = time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime())
    profiles[key] = {
        "created": now,
        "gameDir": game_dir,
        "icon": "Furnace",
        "lastUsed": now,
        "lastVersionId": version_id,
        "name": name,
        "type": "custom",
    }
    return ProfileChange(filename, original, _serialize(data, original), name, game_dir)


def add_profile(root: Path, version_id: str, filename: str | None = None) -> tuple[ProfileChange, str]:
    """新增 profile，回傳 (變更, 備份相對路徑；沒有寫入時為空字串)。"""
    with transactions.lock(root):
        change = plan_profile(root, version_id, filename)  # 寫入前重新讀取
        if change.new is None:
            transactions.supersede_pending(root, {change.filename})
            return change, ""
        transaction = transactions.Transaction.begin(root, [])
        try:
            backup = transaction.replace(change.filename, change.original, change.new)
            transaction.commit_profile()
        except BaseException:
            transaction.rollback()
            raise
        transactions.supersede_pending(root, {change.filename})
    return change, backup
