"""
傳統模組下載資料夾的互斥與暫存檔歸屬。

維持逐項提交：已下載完成的 JAR 永遠不在復原範圍，只清除下載前記下名稱的暫存檔。
"""

from __future__ import annotations

import contextlib
import json
import re
from collections.abc import Iterator
from pathlib import Path

from ..core.exceptions import InstallError
from ..models.recovery import RecoveryItem, RecoveryPreview, RecoveryResult
from . import install_transaction as transactions
from . import recovery

LOG_NAME = "downloads.log"
TEMP_NAME = re.compile(r"\.[^/\\:]+\.(?i:jar)\.[0-9a-f]{8}\.part")


def _log_path(folder: Path) -> Path:
    return transactions._state_path(folder, LOG_NAME)


def _recorded(folder: Path) -> list[Path]:
    """紀錄中仍存在、且確實是本程式暫存檔格式的一般檔案。"""
    try:
        lines = _log_path(folder).read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return []
    found = {}
    for line in lines:
        with contextlib.suppress(ValueError):  # 強制終止可能留下半行
            name = json.loads(line)
            if isinstance(name, str) and TEMP_NAME.fullmatch(name):
                path = folder / name
                if path.is_file() and not path.is_symlink():
                    found[name] = path
    return list(found.values())


class TempLog:
    def __init__(self, folder: Path):
        self.folder = folder

    def record(self, temporary: Path) -> None:
        """必須在建立暫存檔之前呼叫。"""
        with _log_path(self.folder).open("a", encoding="utf-8") as log:
            log.write(json.dumps(temporary.name, ensure_ascii=False) + "\n")

    def settle(self) -> None:
        """記錄過的暫存檔都不在了，就移除紀錄。"""
        with contextlib.suppress(OSError):
            if not _recorded(self.folder):
                _log_path(self.folder).unlink(missing_ok=True)


@contextlib.contextmanager
def session(folder: Path, require_recovered: bool = False) -> Iterator[TempLog]:
    """
    下載期間獨占資料夾；正常結束後不留下 .mctools。
    require_recovered 時，取得鎖後若仍有未清除的暫存檔就停止。
    """
    with transactions.lock(folder, tidy=True):
        if require_recovered and _recorded(folder):
            raise InstallError("仍有中斷下載的暫存檔需要先清除，未下載任何檔案。")
        log = TempLog(folder)
        try:
            yield log
        finally:
            log.settle()


def _scan(folder: Path):
    paths = _recorded(folder)
    items = tuple(RecoveryItem(p.name, "remove", p.stat().st_size) for p in paths)
    stamps = [part for p in paths for part in (p.name, recovery.file_stamp(p))]
    return items, recovery.digest(stamps)


def preview(folder: Path) -> RecoveryPreview:
    """唯讀。"""
    try:
        state = transactions.lock_state(folder)
        if state in ("active", "unknown"):
            return RecoveryPreview("blocked", state, reason=transactions.LOCK_MESSAGES[state])
        items, snapshot = _scan(folder)
    except (InstallError, OSError) as exc:
        return RecoveryPreview("blocked", "unknown", reason=str(exc))
    status = "recoverable" if items or state == "stale" else "clean"
    return RecoveryPreview(status, state, items, snapshot=snapshot)


def recover(folder: Path, found: RecoveryPreview) -> RecoveryResult:
    def work() -> tuple[int, list[str]]:
        removed, problems = 0, []
        for path in _recorded(folder):
            try:
                path.unlink()
                removed += 1
            except OSError as exc:
                problems.append(f"{path.name}（{exc}）")
        TempLog(folder).settle()
        return removed, problems

    return recovery.run_locked(folder, found, lambda: _scan(folder)[1], work, tidy=True)
