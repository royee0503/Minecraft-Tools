"""材質包下載器的互動介面。"""

from __future__ import annotations

import sys
import unicodedata
from pathlib import Path
from typing import Callable

import requests

from ..core.exceptions import DownloadError, VanillaTweaksError, VersionNotFoundError
from ..infrastructure.download_manager import download_zip
from ..infrastructure.http_client import secure
from ..providers.vanillatweaks import (
    HEADERS,
    TIMEOUT,
    get_supported_versions,
    request_zip,
)
from ..services.resourcepack_manager import (
    DEFAULT_VERSION,
    VERSION_PATTERN,
    leftover_downloads,
    normalize_version,
    pick_pack_set,
    read_selected_packs,
    resolve_version,
    version_tuple,
)

try:
    import msvcrt  # 只有 Windows 有：可以「按一個鍵就立刻反應」
except ImportError:
    msvcrt = None


# 下載位置：使用者的「下載」資料夾。
DOWNLOAD_DIR = Path("~/Downloads").expanduser()


# 輸入版本時最多接受幾個字元，避免亂打一大串。
MAX_INPUT_LEN = 12


# 輸入這些字就是取消（用 Enter 送出時）。
CANCEL_WORDS = {"q", "quit", "exit", "離開", "取消"}


# 按鍵模式下，只接受這些字元，其他按鍵直接忽略。
ALLOWED_KEYS = set("0123456789.x*")


def stdin_is_terminal() -> bool:
    """鍵盤輸入是不是接在真正的終端機上？"""
    try:
        return sys.stdin is not None and sys.stdin.isatty()
    except (AttributeError, ValueError):
        return False


def hotkey_available() -> bool:
    """
    是不是能「按一個鍵就立刻反應」？
    目前只有 Windows 的終端機可以（cmd、PowerShell、Windows Terminal、
    VS Code 終端機）。IDLE、Jupyter 等環境會自動改用一般輸入，
    這時要輸入 q 再按 Enter 才會取消。
    """

    try:
        return (
            msvcrt is not None
            and sys.stdin is not None
            and sys.stdin.isatty()
        )
    except (AttributeError, ValueError):
        return False


def _key_to_char(key: str) -> str:
    """把按下的鍵整理成小寫單一字元：全形轉半形，中文句點、逗號轉成「.」。"""
    key = unicodedata.normalize("NFKC", key).lower()
    if key in {"。", ",", "，"}:
        return "."
    return key


def _drain_keys() -> None:
    """
    清掉還沒被讀走的按鍵。

    例如連續打 qwer：Q 一按就取消程式，後面的 w、e、r 如果不清掉，
    會跑到 PowerShell / cmd 的命令列去，變成「無法辨識 'wer'」的錯誤。
    """

    try:
        while msvcrt.kbhit():
            msvcrt.getwch()
    except (OSError, AttributeError):
        pass


def read_line_hotkey(
    prompt: str,
    getkey: Callable[[], str] | None = None
) -> str | None:
    """一個鍵一個鍵讀取輸入，並在結束時清掉多打的按鍵。詳見 _read_keys。"""

    try:
        return _read_keys(prompt, getkey or msvcrt.getwch)
    finally:
        _drain_keys()


def _read_keys(prompt: str, getkey: Callable[[], str]) -> str | None:
    """
    一個鍵一個鍵讀取輸入。

    - 一開始就按 Q（大小寫、全形都可以）：立刻取消，不用按 Enter，回傳 None
    - 只接受數字、小數點、x、*，其他按鍵直接忽略（防止亂輸入）
    - Backspace 可以刪除；Enter 送出；Ctrl+C 取消
    """

    print(prompt, end="", flush=True)
    buffer: list[str] = []

    while True:
        key = getkey()

        # 方向鍵、功能鍵會送出兩個碼，第二個碼也要讀掉。
        if key in ("\x00", "\xe0"):
            getkey()
            continue

        # Ctrl+C
        if key == "\x03":
            print()
            return None

        # Enter
        if key in ("\r", "\n"):
            print()
            return "".join(buffer)

        # Backspace
        if key == "\x08":
            if buffer:
                buffer.pop()
                print("\b \b", end="", flush=True)
            continue

        char = _key_to_char(key)

        # 還沒輸入任何字就按 Q：直接取消。
        if char == "q" and not buffer:
            print(char)
            return None

        if char in ALLOWED_KEYS and len(buffer) < MAX_INPUT_LEN:
            buffer.append(char)
            print(char, end="", flush=True)


def read_input(prompt: str) -> str | None:
    """讀取一行輸入。回傳 None 代表使用者要取消（Q、Ctrl+C、Ctrl+D）。"""

    if hotkey_available():
        return read_line_hotkey(prompt)

    try:
        return input(prompt)
    except EOFError:
        print()
        if not stdin_is_terminal():
            print(
                "偵測不到鍵盤輸入（目前的執行環境無法輸入文字）。\n"
                "請在 PowerShell、cmd 或 VS Code 的「終端機」裡，"
                "用 python 執行這支程式。"
            )
        return None
    except KeyboardInterrupt:
        print()
        return None


def show_supported_versions(supported: list[str]) -> None:
    """列出 Vanilla Tweaks 目前有的版本（新的在前）。"""

    ordered = sorted(supported, key=version_tuple, reverse=True)
    print("Vanilla Tweaks 目前有的版本：")
    print("  " + "、".join(ordered))
    print("小版本會自動歸到對應的大版本，不用特別挑。")

    if "1.21" in supported:
        print("例如 1.21.1 ~ 1.21.11 都是 1.21.x，會使用 1.21 的材質包。")

    print()


def ask_version(supported: list[str]) -> str | None:
    """
    讓使用者輸入 Minecraft 版本。

    - 不輸入、直接按 Enter：使用最新版本
    - 按 Q：取消程式（回傳 None）
    - 格式不對會請他重新輸入。這裡只檢查「格式」，
      版本是否真的存在，交給 resolve_version 去向網站確認。
    """

    if supported:
        default = max(supported, key=version_tuple)
        show_supported_versions(supported)
        prompt = (
            f"請輸入要下載的版本"
            f"（不輸入、直接按 Enter = 最新版 {default}；按 Q = 取消）："
        )
    else:
        default = DEFAULT_VERSION
        prompt = (
            f"請輸入要下載的版本"
            f"（讀不到最新版資訊，直接按 Enter = 備用版本 {default}；"
            f"按 Q = 取消）："
        )

    while True:
        raw = read_input(prompt)

        if raw is None:
            return None

        text = normalize_version(raw)

        if text in CANCEL_WORDS:
            return None

        if text == "":
            print(f"  沒有輸入版本，使用最新版本 {default}。")
            return default

        if not VERSION_PATTERN.fullmatch(text):
            shown = raw.strip()[:20]
            print(
                f"  「{shown}」格式不對。請只輸入數字和小數點，"
                f"例如 26.3 或 1.21.4。\n"
            )
            continue

        return text


def report_leftovers(folder: Path) -> None:
    """只提示可能的中斷殘留；沒有歸屬紀錄，不清除。"""
    names = leftover_downloads(folder)
    if not names:
        return
    print("提醒：下載資料夾有下列暫存檔，可能是先前中斷留下的，也可能是另一個下載正在進行。")
    print("本程式不會刪除，確認沒有其他下載後可自行刪除：")
    for name in names:
        print(f"  - {name}")


def run() -> int:
    with requests.Session() as session:
        secure(session)
        session.headers.update(HEADERS)

        # 步驟 0：讀取網站目前有的版本，列出來讓使用者輸入。
        supported = get_supported_versions(session)

        if not supported:
            print("提醒：讀不到網站的版本清單，改成直接向網站確認版本。\n")

        # 輸入版本 -> 向網站確認；找不到就請使用者重新輸入。
        while True:
            requested = ask_version(supported)

            if requested is None:
                print("已取消。")
                return 0

            try:
                version, pack_map = resolve_version(
                    session, requested, supported
                )
                break
            except VersionNotFoundError as exc:
                print(f"  {exc}\n")

        if version != requested:
            print(
                f"  {requested} 屬於 {version}.x，"
                f"將使用 Vanilla Tweaks 的 {version} 材質包。"
            )

        print(f"\n目標版本：Minecraft {requested}（Vanilla Tweaks 分類：{version}）")
        pack_label, packs = pick_pack_set(version)
        print(f"材質包清單：{pack_label}（{len(packs)} 個）")
        print(f"下載位置：{DOWNLOAD_DIR}\n")
        report_leftovers(DOWNLOAD_DIR)

        # 步驟 1：分類資料已在上面讀取完成。
        print("1. 分類資料讀取完成。")

        # 步驟 2：依分類整理要送出的資料；
        # 這個版本沒有的材質包列為「尚未更新」，不算錯誤。
        selected: dict[str, list[str]] = {}
        not_available: list[str] = []

        for name in packs:
            key = pack_map.get(name)
            if key is None:
                not_available.append(name)
                continue
            selected.setdefault(key, []).append(name)

        available_count = len(packs) - len(not_available)
        print(f"   可用：{available_count} 個，尚未更新：{len(not_available)} 個")

        if not selected:
            raise VanillaTweaksError("清單中的材質包在這個版本都沒有。")

        # 步驟 3：請網站打包（用實際對應到的版本，例如 1.21）。
        print("2. 請網站產生 ZIP…")
        link = request_zip(session, version, selected)

        # 步驟 4：下載。檔名使用你輸入的版本，方便辨認。
        print("3. 下載中…")
        zip_path = download_zip(
            session,
            link,
            DOWNLOAD_DIR / f"VanillaTweaks_MC{requested}.zip",
            TIMEOUT,
        )

    # 步驟 5：檢查 ZIP 內容是否完整。
    packed = read_selected_packs(zip_path)
    missing_in_zip = [
        name for name in packs
        if name not in not_available and name not in packed
    ]

    print("\n完成。")
    print(f"檔案位置：{zip_path}")
    print(f"ZIP 內含材質包：{len(packed)} / {len(packs)}")

    if not_available:
        print(f"\n以下材質包在 {version} 尚未更新（不是錯誤）：")
        for name in not_available:
            print(f"  - {name}")

    if missing_in_zip:
        print("\n注意：以下材質包有送出，但 ZIP 裡沒有：")
        for name in missing_in_zip:
            print(f"  - {name}")

    return 0


def main() -> int:
    """執行並把預期內的錯誤轉成結束碼。"""
    try:
        return run()
    except (VanillaTweaksError, DownloadError, OSError) as exc:
        print(f"\n程式停止：{exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        # 使用者按 Ctrl+C 中斷。
        print("\n已取消。")
        return 130
