"""讀取並驗證 mods.json 與版本名稱。"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from ..models.mods import Config
from .exceptions import ModrinthError


def _require_str_list(value: Any, key: str) -> list[str]:
    """確認設定值是「非空字串陣列」，否則丟出錯誤。"""
    if (
        not isinstance(value, list)
        or not value
        or not all(isinstance(item, str) for item in value)
    ):
        raise ModrinthError(f"mods.json 的 {key} 必須是非空字串陣列。")
    return value


def load_config(path: Path) -> Config:
    """讀取並驗證 mods.json。所有設定檢查都集中在這裡。"""
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ModrinthError(f"找不到設定檔：{path}") from exc
    except json.JSONDecodeError as exc:
        raise ModrinthError(f"mods.json 格式錯誤：{exc}") from exc
    except UnicodeDecodeError as exc:
        raise ModrinthError(f"mods.json 必須以 UTF-8 編碼儲存：{exc}") from exc

    if not isinstance(raw, dict):
        raise ModrinthError("mods.json 最外層必須是 JSON object。")

    mods = raw.get("mods")
    if not isinstance(mods, list) or not mods:
        raise ModrinthError("請在 mods.json 的 mods 陣列中至少設定一個模組。")

    repository_dir = raw.get("repository_dir", "~/Downloads/Minecraft Mod Repository")
    if not isinstance(repository_dir, str) or not repository_dir.strip():
        raise ModrinthError("mods.json 的 repository_dir 必須是非空字串。")

    return Config(
        mods=mods,
        loaders=_require_str_list(raw.get("loaders", ["fabric"]), "loaders"),
        version_types=_require_str_list(
            raw.get("version_types", ["release"]), "version_types"
        ),
        repository_dir=Path(repository_dir).expanduser(),
    )


def safe_version_folder(version: str) -> str:
    """
    確認版本名稱可以安全當作資料夾名稱。
    必須以英數字開頭，之後只能是英數字、點、底線、加號或減號。
    例如 1.21.1、24w14a 合法；../test、...、-x 不合法。
    """
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+-]*", version):
        raise ModrinthError(
            "版本名稱必須以英數字開頭，且只能包含英數字、點、底線、加號或減號。"
        )
    return version
