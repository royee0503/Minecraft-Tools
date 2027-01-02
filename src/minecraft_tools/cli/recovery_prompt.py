"""
復原確認層：顯示預覽、詢問使用者、依結果決定是否繼續。

只呼叫傳入的服務，不自行刪除檔案或解除鎖定。
"""

from __future__ import annotations

import sys
import unicodedata
from collections.abc import Callable
from pathlib import Path

from ..models.recovery import RecoveryItem, RecoveryPreview, RecoveryResult

LIST_LIMIT = 20     # 詢問時每一類最多列出幾個檔案
ACTIONS = (("remove", "待清除"), ("restore", "待還原"), ("keep", "保留不動"))


def is_interactive() -> bool:
    try:
        return sys.stdin is not None and sys.stdin.isatty()
    except ValueError:  # stdin 已關閉
        return False


def _describe(item: RecoveryItem) -> str:
    detail = item.reason or (f"{item.size:,} bytes" if item.size is not None else "")
    return f"{item.path}（{detail}）" if detail else item.path


def show(found: RecoveryPreview, limit: int | None) -> None:
    print("[WARNING] 偵測到上一次未完成的下載作業。")
    print("只會清除該次作業產生且可確認歸屬的檔案，並還原該次作業造成的變更。")
    print("不會刪除原有的世界存檔、已完成下載的模組、遊戲設定或帳號資料。")
    for name in found.transactions:
        print(f"[INFO] 交易：{name}")
    if found.lock == "stale":
        print("[INFO] 上次的程式已結束但留下鎖檔，同意後會接手並清除。")
    for action, title in ACTIONS:
        items = [item for item in found.items if item.action == action]
        if not items:
            continue
        size = sum(item.size or 0 for item in items)
        total = f"，共 {size:,} bytes" if action != "keep" else ""
        print(f"[INFO] {title}：{len(items)} 個{total}")
        shown = items if limit is None else items[:limit]
        for item in shown:
            print(f"  - {_describe(item)}")
        if len(shown) < len(items):
            print(f"  …另有 {len(items) - len(shown)} 個，加上 --dry-run 可查看完整清單。")


def _agreed() -> bool:
    if not is_interactive():
        print("目前不是互動式終端機，無法取得同意；未做任何變更。")
        return False
    while True:
        try:
            raw = input("是否先清除殘留檔案並執行復原？ [Y/n]: ")
        except EOFError:
            print()
            return False
        answer = unicodedata.normalize("NFKC", raw).strip().lower()
        if answer in ("", "y"):
            return True
        if answer == "n":
            return False
        print("  請輸入 Y 或 n。")


def _blocked(folder: Path, found: RecoveryPreview) -> None:
    print(f"\n[停止] {found.reason}", file=sys.stderr)
    if found.lock in ("active", "unknown"):
        print(f"鎖檔位置（僅供回報，請勿刪除）：{folder / '.mctools' / 'lock'}", file=sys.stderr)
    print(f"目錄：{folder}\n本次未做任何變更。", file=sys.stderr)


def _list_all(found: RecoveryPreview) -> None:
    for action, title in ACTIONS:
        items = [item for item in found.items if item.action == action]
        if items:
            print(f"\n{title}：{len(items)} 個")
            for item in items:
                print(f"  - {_describe(item)}")


def ask_with_menu(found: RecoveryPreview) -> bool:
    """雙擊安裝用：先顯示摘要；只有明確輸入 Y 才算同意。"""
    count = {action: sum(item.action == action for item in found.items) for action, _ in ACTIONS}
    print("\n偵測到上次未完成的安裝\n")
    print(f"待清理檔案：{count['remove']} 個")
    print(f"待還原檔案：{count['restore']} 個")
    print(f"保留檔案：{count['keep']} 個")
    if found.lock == "stale":
        print("上次的程式已結束但留下鎖檔，同意後會安全接手。")
    print("只處理上次安裝產生且可確認歸屬的變更；原有存檔與遊戲設定不會刪除。")
    if not is_interactive():
        print("目前不是互動式終端機，無法取得同意；未做任何變更。")
        return False
    while True:
        print("\n[Y] 同意安全復原\n[D] 查看完整檔案清單\n[N] 取消，不修改任何檔案")
        try:
            raw = input("請選擇 [Y/D/N]: ")
        except EOFError:
            print()
            return False
        answer = unicodedata.normalize("NFKC", raw).strip().lower()
        if answer == "y":
            return True
        if answer in ("", "n"):
            return False
        if answer == "d":
            _list_all(found)
        else:
            print("  請輸入 Y、D 或 N。")


def confirm_recovery(
    folder: Path,
    preview: Callable[[Path], RecoveryPreview],
    recover: Callable[[Path, RecoveryPreview], RecoveryResult],
    ask: Callable[[RecoveryPreview], bool] | None = None,
) -> bool:
    """回傳是否可以繼續下載。Ctrl+C 會往外丟，由呼叫端回傳 130。"""
    found = preview(folder)
    if found.status == "clean":
        return True
    if found.status == "resumable":
        print("[INFO] 有先前保留的部分下載，本次直接接續。")
        return True
    if found.status == "blocked":
        _blocked(folder, found)
        return False

    if ask is None:
        show(found, LIST_LIMIT)
        agreed = _agreed()
    else:
        agreed = ask(found)
    if not agreed:
        print("已取消復原，本次未下載任何檔案，原有資料保持不變。")
        return False

    print("[INFO] 正在執行復原…")
    result = recover(folder, found)
    print("[INFO] 正在確認復原結果…")
    if result.status == "complete" and preview(folder).status in ("clean", "resumable"):
        print(f"[OK] 復原完成，移除 {result.removed} 個檔案，繼續執行。")
        return True

    if result.status == "changed":
        print(f"{result.reason}。請重新執行，確認新的清單。")
    else:
        print(f"復原未完成（{result.status}），本次未下載任何檔案。")
        if result.reason:
            print(f"  原因：{result.reason}")
        for note in result.kept:
            print(f"  - {note}")
        if result.kept:
            print("請先備份並移走上列保留的檔案，再重新執行。")
    return False


def preview_only(folder: Path, preview: Callable[[Path], RecoveryPreview]) -> bool:
    """dry-run 用：唯讀顯示完整清單。回傳是否沒有阻擋。"""
    found = preview(folder)
    if found.status == "blocked":
        _blocked(folder, found)
        return False
    if found.status == "recoverable":
        show(found, None)
        print("[INFO] dry-run：僅預覽，未執行復原。")
    return True
