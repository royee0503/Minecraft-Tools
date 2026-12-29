"""備份檔案。備份不覆蓋任何既有檔案。"""

from __future__ import annotations

import time
import uuid
from pathlib import Path

from .filesystem import copy_exclusive


def backup_file(path: Path, folder: Path | None = None) -> Path:
    """把 path 複製到 folder（預設同資料夾），檔名加上時間與 .bak。"""
    folder = folder or path.parent
    folder.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    target = folder / f"{path.name}.{stamp}-{uuid.uuid4().hex[:6]}.bak"
    copy_exclusive(path, target)
    return target
