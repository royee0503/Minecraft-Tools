"""檔案路徑與發布工具。"""

from __future__ import annotations

import os
import shutil
import uuid
from pathlib import Path, PurePosixPath


def unique_path(path: Path) -> Path:
    """
    如果檔案已存在，就在檔名後面加 (1)、(2)…，避免覆蓋舊檔。
    """
    if not path.exists():
        return path

    number = 1
    while True:
        candidate = path.with_name(f"{path.stem} ({number}){path.suffix}")
        if not candidate.exists():
            return candidate
        number += 1


def safe_join(root: Path, relative: str) -> Path:
    """
    把來自外部資料的相對路徑接到 root 底下。
    絕對路徑、..、反斜線、磁碟代號，或經符號連結跑出 root 時丟出 ValueError。
    """
    parts = PurePosixPath(relative).parts
    if (
        not parts
        or "\\" in relative
        or ":" in relative
        or relative.startswith("/")
        or ".." in parts
    ):
        raise ValueError(f"不安全的路徑：{relative!r}")
    path = root.joinpath(*parts)
    if not path.resolve().is_relative_to(root.resolve()):
        raise ValueError(f"路徑超出目標目錄：{relative!r}")
    return path


def copy_exclusive(source: Path, destination: Path) -> None:
    """建立新檔並複製內容；目標已存在就失敗，寫到一半失敗會刪掉半成品。"""
    with source.open("rb") as reader, destination.open("xb") as writer:
        try:
            shutil.copyfileobj(reader, writer)
        except BaseException:
            writer.close()
            destination.unlink(missing_ok=True)
            raise


def publish(temp_path: Path, destination: Path) -> None:
    """
    把同一資料夾內的暫存檔原子地改成正式檔名。
    目標已存在時丟出 FileExistsError，絕不覆蓋。
    暫存檔可能仍留著，由呼叫端清除。

    Windows 的 rename 在目標存在時會失敗；其他系統的 rename 會覆蓋，
    所以改用硬連結。檔案系統不支援硬連結時退回複製（此時不是原子操作）。
    """
    if os.name == "nt":
        os.rename(temp_path, destination)
        return
    try:
        os.link(temp_path, destination)
    except FileExistsError:
        raise
    except OSError:
        copy_exclusive(temp_path, destination)


def write_new(path: Path, content: bytes) -> None:
    """經暫存檔原子地建立新檔；目標已存在時丟出 FileExistsError。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_name(f".{path.name}.{uuid.uuid4().hex[:8]}.part")
    try:
        temp_path.write_bytes(content)
        publish(temp_path, path)
    finally:
        temp_path.unlink(missing_ok=True)


def replace_file(path: Path, content: bytes) -> None:
    """經暫存檔原子地寫入；用於本程式自己維護、需要更新的紀錄檔。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_name(f".{path.name}.{uuid.uuid4().hex[:8]}.part")
    try:
        temp_path.write_bytes(content)
        os.replace(temp_path, path)
    finally:
        temp_path.unlink(missing_ok=True)


def replace_text(path: Path, text: str) -> None:
    """同 replace_file，但以文字模式寫入（換行符號依作業系統，與 write_text 相同）。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_name(f".{path.name}.{uuid.uuid4().hex[:8]}.part")
    try:
        temp_path.write_text(text, encoding="utf-8")
        os.replace(temp_path, path)
    finally:
        temp_path.unlink(missing_ok=True)
