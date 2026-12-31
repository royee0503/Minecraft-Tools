"""
檢查模組 jar 宣告的 Fabric Loader 版本需求。

只讀 jar 最外層的 fabric.mod.json。看不懂的寫法一律停止，不當成符合。
"""

from __future__ import annotations

import json
import re
import zipfile
from pathlib import Path

from ..core.exceptions import InstallError

_TERM = re.compile(r"(>=|<=|>|<|=|\^|~)?(\d+(?:\.(?:\d+|[xX*]))*)(-[0-9A-Za-z.-]*)?(?:\+\S*)?")


def _key(numbers: list[int], prerelease: bool) -> tuple:
    return (tuple((numbers + [0, 0, 0, 0])[:4]), 0 if prerelease else 1)


def _term_matches(version: tuple, term: str) -> bool:
    if term == "*":
        return True
    match = _TERM.fullmatch(term)
    if not match:
        raise ValueError(term)
    operator, core, prerelease = match.groups()
    parts = core.split(".")
    if any(not part.isdigit() for part in parts):  # 0.16.x
        if operator not in (None, "="):
            raise ValueError(term)
        fixed = [int(p) for p in parts[: next(i for i, p in enumerate(parts) if not p.isdigit())]]
        return list(version[0][: len(fixed)]) == fixed
    numbers = [int(part) for part in parts]
    wanted = _key(numbers, prerelease is not None)
    if operator in (None, "="):
        return version == wanted
    if operator == ">=":
        return version >= wanted
    if operator == ">":
        return version > wanted
    if operator == "<=":
        return version <= wanted
    if operator == "<":
        return version < wanted
    same = 1 if operator == "^" else 2
    return version >= wanted and version[0][:same] == wanted[0][:same]


def satisfies(loader_version: str, requirement: str | list[str]) -> bool:
    """requirement 是字串（空白分隔代表全部都要符合）或字串陣列（任一符合即可）。"""
    core, _, rest = loader_version.split("+")[0].partition("-")
    version = _key([int(part) for part in core.split(".")], bool(rest))
    options = [requirement] if isinstance(requirement, str) else requirement
    return any(
        all(_term_matches(version, term) for term in option.split()) for option in options
    )


def loader_problem(jar: Path, loader_version: str) -> str | None:
    """jar 與這個 Loader 版本不相容（或無法確認）時回傳原因。"""
    try:
        with zipfile.ZipFile(jar) as archive:
            metadata = json.loads(archive.read("fabric.mod.json"), strict=False)
        depends = metadata.get("depends", {})
        requirements = [depends[key] for key in ("fabricloader", "fabric-loader") if key in depends]
        if all(satisfies(loader_version, requirement) for requirement in requirements):
            return None
    except (OSError, KeyError, ValueError, TypeError, AttributeError, zipfile.BadZipFile) as exc:
        return f"無法確認 {jar.name} 需要的 Fabric Loader 版本（{exc!r}）"
    needed = "、".join(str(requirement) for requirement in requirements)
    return f"{jar.name} 需要 Fabric Loader {needed}，與指定的 {loader_version} 不相容"


def require_compatible(jar: Path, loader_version: str) -> None:
    problem = loader_problem(jar, loader_version)
    if problem:
        raise InstallError(f"{problem}。請改用較新的 --loader-version，或加上 --no-fabric-api。")
