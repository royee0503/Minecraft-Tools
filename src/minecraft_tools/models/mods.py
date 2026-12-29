"""模組下載器的資料結構。"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

# 結果分類
RESULT_SUCCESS = "success"          # 下載成功


RESULT_SKIPPED = "skipped"          # 檔案已存在，略過（不是錯誤）
RESULT_NOT_UPDATED = "not_updated"  # 模組尚未更新（不是錯誤）
RESULT_ERROR = "error"              # 發生錯誤


@dataclass
class Config:
    """mods.json 驗證後的內容。"""
    mods: list[dict[str, Any]]
    loaders: list[str]
    version_types: list[str]
    repository_dir: Path


@dataclass
class ModResult:
    """單一模組的處理結果，會寫進報告。"""
    project: str
    result: str
    status: str
    version: str = ""
    filename: str = ""
    warnings: list[str] = field(default_factory=list)


@dataclass
class ResolvedMod:
    """解析後要安裝的一個模組。"""
    project_id: str
    name: str
    version_id: str
    version_number: str
    file_info: dict[str, Any]
    required_by: str | None = None   # None 表示使用者直接要求


@dataclass
class Resolution:
    mods: list[ResolvedMod]          # 相依項目排在依賴它的模組之前
    cycles: list[str] = field(default_factory=list)
