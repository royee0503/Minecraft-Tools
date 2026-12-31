"""安裝計畫的資料結構。"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class FileTask:
    """一個要放進遊戲目錄的檔案。path 是相對於遊戲目錄的路徑。"""
    path: str
    url: str
    sha1: str
    size: int | None
    kind: str
    sha512: str | None = None   # 有 SHA-512 時優先使用


@dataclass(frozen=True)
class Document:
    """內容已在記憶體中的 JSON 檔（Fabric 版本設定）。"""
    path: str
    content: bytes
    kind: str

    @property
    def size(self) -> int:
        return len(self.content)


@dataclass
class InstallPlan:
    version: str
    java_major: int | None
    tasks: list[FileTask]
    final: list[FileTask]   # 最後才寫入，避免未完成的版本看起來像已安裝
    documents: list[Document] = field(default_factory=list)  # 在 final 之後寫入
    loader_version: str | None = None
    mods_dir: str | None = None   # 相對於遊戲目錄
    records: dict[str, str] = field(default_factory=dict)  # 要寫入 installed.json 的 {專案: 檔名}
