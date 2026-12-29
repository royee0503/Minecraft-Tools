"""檔案大小與雜湊驗證。"""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

READ_SIZE = 1024 * 256


def expected_hash(file_info: dict[str, Any]) -> tuple[str, str] | None:
    """回傳 (演算法, 雜湊值)。優先 SHA-512，其次 SHA-1；都沒有回傳 None。"""
    hashes = file_info.get("hashes") or {}
    for algorithm in ("sha512", "sha1"):
        if hashes.get(algorithm):
            return algorithm, hashes[algorithm]
    return None


def find_mismatch(path: Path, file_info: dict[str, Any], name: str) -> str | None:
    """
    比對檔案與 API 提供的大小、雜湊。相符回傳 None，不符回傳說明。
    file_info 必須含有可用的雜湊（先用 expected_hash 確認）。
    """
    algorithm, expected = expected_hash(file_info)
    digest = hashlib.new(algorithm)
    total = 0
    with path.open("rb") as source:
        while chunk := source.read(READ_SIZE):
            digest.update(chunk)
            total += len(chunk)

    size = file_info.get("size")
    if size is not None and total != int(size):
        return f"{name} 大小不符：實際 {total} bytes，API 預期 {size} bytes。"
    if digest.hexdigest().lower() != expected.lower():
        return f"{name} 的 {algorithm.upper()} 驗證失敗。"
    return None
