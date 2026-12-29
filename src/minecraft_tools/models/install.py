"""安裝計畫的資料結構。"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class FileTask:
    """一個要放進遊戲目錄的檔案。path 是相對於遊戲目錄的路徑。"""
    path: str
    url: str
    sha1: str
    size: int | None
    kind: str


@dataclass
class InstallPlan:
    version: str
    java_major: int | None
    tasks: list[FileTask]
    final: list[FileTask]   # 最後才寫入，避免未完成的版本看起來像已安裝
