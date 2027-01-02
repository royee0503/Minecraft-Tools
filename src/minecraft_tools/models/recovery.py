"""復原預覽與結果。"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RecoveryItem:
    path: str          # 相對於目標目錄
    action: str        # remove、restore 或 keep
    size: int | None = None
    reason: str = ""


@dataclass(frozen=True)
class RecoveryPreview:
    status: str        # clean、resumable、recoverable 或 blocked
    lock: str          # none、stale、active 或 unknown
    items: tuple[RecoveryItem, ...] = ()
    transactions: tuple[str, ...] = ()   # 同意後會回滾的交易
    resumable: tuple[str, ...] = ()      # keep_partial 交易，直接接續
    reason: str = ""
    snapshot: str = ""                   # 取得鎖後用來確認狀態沒有改變


@dataclass(frozen=True)
class RecoveryResult:
    status: str        # complete、partial、changed、blocked 或 failed
    removed: int = 0
    kept: tuple[str, ...] = ()
    reason: str = ""
