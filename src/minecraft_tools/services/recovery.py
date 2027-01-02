"""
未完成安裝的唯讀預覽與受控復原。不含任何使用者互動。

預覽與回滾共用 Transaction 的判斷；實際刪除與還原只由 Transaction.rollback 執行。
"""

from __future__ import annotations

import hashlib
from collections.abc import Callable
from pathlib import Path

from ..core.exceptions import InstallError
from ..infrastructure.filesystem import safe_join
from ..infrastructure.interrupts import deferred
from ..models.recovery import RecoveryItem, RecoveryPreview, RecoveryResult
from . import install_transaction as transactions


class StateChanged(Exception):
    """同意之後狀態改變。"""


def file_stamp(path: Path) -> str:
    try:
        info = path.stat()
    except OSError:
        return "-"
    return f"{info.st_size}:{info.st_mtime_ns}"


def digest(parts: list[str]) -> str:
    return hashlib.sha256("\0".join(parts).encode("utf-8", "surrogatepass")).hexdigest()


def _created_items(transaction, entry, published) -> list[RecoveryItem]:
    relative = str(entry.get("path"))
    try:
        path = safe_join(transaction.root, entry["path"])
        staged = transaction.data.get("staged")
        stage = transactions._stage(path, transaction.path) if staged else None
        verdict = transaction.judge_created(entry, path, stage, published)
        items = []
        if verdict == "remove":
            items.append(RecoveryItem(relative, "remove", path.stat().st_size))
        elif verdict == "unconfirmed":
            items.append(RecoveryItem(relative, "keep", reason="無法確認是本次建立"))
        elif verdict == "modified":
            items.append(RecoveryItem(relative, "keep", reason="內容已被修改"))
        temporary = stage or path
        if verdict != "modified":
            found = [stage] if stage and stage.exists() else []
            if temporary.parent.is_dir():
                found += [
                    p for p in temporary.parent.iterdir()
                    if p.name.startswith(f".{temporary.name}.") and p.name.endswith(".part")
                ]
            items += [
                RecoveryItem(p.relative_to(transaction.root).as_posix(), "remove", p.stat().st_size)
                for p in found
            ]
        return items
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        return [RecoveryItem(relative, "keep", reason=str(exc))]


def _replaced_items(transaction, entry) -> list[RecoveryItem]:
    relative = str(entry.get("path"))
    try:
        verdict, _, backup = transaction.judge_replaced(entry)
        if verdict == "restore":
            return [RecoveryItem(relative, "restore", backup.stat().st_size)]
        if verdict == "modified":
            return [RecoveryItem(relative, "keep", reason="已被其他程式修改")]
        if verdict == "launcher":
            return [RecoveryItem(relative, "keep", reason="Launcher 正在執行")]
        return []
    except (OSError, ValueError, KeyError, TypeError, InstallError) as exc:
        return [RecoveryItem(relative, "keep", reason=str(exc))]


def _scan(root: Path):
    """回傳 (項目, 需復原的交易, 可接續的交易, 快照)。"""
    items, recover_ids, resume_ids, stamps = [], [], [], []
    for path, data in transactions.pending(root):
        stamps += [path.stem, file_stamp(path), file_stamp(path.with_suffix(".published"))]
        if transactions.resumable(data):
            resume_ids.append(path.stem)
            continue
        recover_ids.append(path.stem)
        transaction = transactions.Transaction(root, path, data)
        try:
            published = transaction.published_paths()
            for entry in data.get("created", []):
                items += _created_items(transaction, entry, published)
            for entry in data.get("replaced", []):
                items += _replaced_items(transaction, entry)
        except (OSError, ValueError, TypeError, AttributeError) as exc:
            raise InstallError(f"交易紀錄無法解讀：{path}（{exc}）") from exc
    for item in items:
        stamps += [item.path, item.action, file_stamp(root / item.path)]
    return tuple(dict.fromkeys(items)), tuple(recover_ids), tuple(resume_ids), digest(stamps)


def preview(root: Path) -> RecoveryPreview:
    """唯讀：不建立、不刪除任何檔案，也不詢問。"""
    try:
        state = transactions.lock_state(root)
        if state in ("active", "unknown"):
            return RecoveryPreview("blocked", state, reason=transactions.LOCK_MESSAGES[state])
        items, recover_ids, resume_ids, snapshot = _scan(root)
    except (InstallError, OSError) as exc:
        return RecoveryPreview("blocked", "unknown", reason=str(exc))
    if recover_ids or state == "stale":
        status = "recoverable"
    else:
        status = "resumable" if resume_ids else "clean"
    return RecoveryPreview(status, state, items, recover_ids, resume_ids, snapshot=snapshot)


def run_locked(
    root: Path,
    found: RecoveryPreview,
    snapshot: Callable[[], str],
    work: Callable[[], tuple[int, list[str]]],
    tidy: bool = False,
) -> RecoveryResult:
    """取得唯一一次鎖、鎖內比對快照後執行 work。"""
    if found.status == "blocked":
        return RecoveryResult("blocked", reason=found.reason)
    if found.status != "recoverable":
        return RecoveryResult("complete")

    started = False

    def verify() -> None:
        nonlocal started
        if snapshot() != found.snapshot:
            raise StateChanged
        started = True

    try:
        with transactions.lock(root, takeover=found.lock == "stale", verify=verify, tidy=tidy):
            removed, problems = work()
    except StateChanged:
        return RecoveryResult("changed", reason="預覽後狀態已改變，未做任何變更")
    except InstallError as exc:
        # 通過鎖內檢查後才出錯，可能已變更部分檔案。
        return RecoveryResult("failed" if started else "blocked", reason=str(exc))
    except OSError as exc:
        return RecoveryResult("failed", reason=str(exc))
    return RecoveryResult("partial" if problems else "complete", removed, tuple(problems))


def recover(root: Path, found: RecoveryPreview) -> RecoveryResult:
    """使用者同意 found 之後呼叫。呼叫端不可先持有鎖。"""

    def work() -> tuple[int, list[str]]:
        removed, problems = 0, []
        # 復原途中按 Ctrl+C：先做完，再停止（不接著安裝）。
        with deferred(reraise=True):
            for path, data in reversed(transactions.pending(root)):
                if path.stem in found.transactions:
                    count, notes = transactions.Transaction(root, path, data).rollback()
                    removed += count
                    problems += notes
        return removed, problems

    return run_locked(root, found, lambda: _scan(root)[3], work)
