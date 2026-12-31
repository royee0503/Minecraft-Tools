"""
解析模組的必要相依性。

規則：
- 只跟隨 required；optional、embedded 不處理。
- 同一專案只選一個版本。相依指定了版本 ID 時，以指定版本為準。
- 指定版本必須符合目標遊戲版本、Loader 與版本類型，否則失敗，不改用其他版本。
- 兩個不同的指定版本、incompatible 宣告、同名檔案都視為衝突。
- 循環相依照樣安裝，只記錄下來。
"""

from __future__ import annotations

from collections.abc import Sequence

from ..core.exceptions import DependencyError, ModrinthError
from ..models.mods import Resolution, ResolvedMod
from ..providers import modrinth


class _Attempt:
    def __init__(self, game_version, loader, allowed_types, source, pins):
        self.game_version, self.loader = game_version, loader
        self.allowed_types, self.source, self.pins = list(allowed_types), source, pins
        self.required_versions: dict[str, set[str]] = {}
        self.selected: dict[str, dict] = {}    # project_id -> 版本資料
        self.required_by: dict[str, str | None] = {}
        self.names: dict[str, str] = {}
        self.order: list[str] = []
        self.stack: list[str] = []
        self.cycles: list[str] = []

    def name(self, project_id: str) -> str:
        if project_id not in self.names:
            found = self.source.get_project_names([project_id])
            self.names[project_id] = found.get(project_id, project_id)
        return self.names[project_id]

    def path(self, *extra: str) -> str:
        return " → ".join([*(self.name(p) for p in self.stack), *extra])

    def fail(self, message: str) -> DependencyError:
        where = f"（相依路徑：{self.path()}）" if self.stack else ""
        return DependencyError(message + where)

    def check_compatible(self, version: dict) -> None:
        label = f"{self.name(version['project_id'])} {version.get('version_number', version['id'])}"
        if (
            self.game_version not in version.get("game_versions", [])
            or self.loader not in version.get("loaders", [])
        ):
            raise self.fail(f"指定版本 {label} 不支援 Minecraft {self.game_version} / {self.loader}")
        if modrinth.choose_version([version], self.allowed_types) is None:
            raise self.fail(
                f"指定版本 {label} 不符合版本類型 {', '.join(self.allowed_types)} 或沒有可下載檔案"
            )

    def pick(self, project: str | None, version_id: str | None) -> dict:
        try:
            if version_id is None:
                versions = self.source.get_project_versions(
                    project, self.game_version, [self.loader]
                )
                version = modrinth.choose_version(versions, self.allowed_types)
                if version is None:
                    raise self.fail(
                        f"{self.name(project)} 沒有支援 Minecraft {self.game_version} / "
                        f"{self.loader} 的版本（{', '.join(self.allowed_types)}）"
                    )
                pinned = self.pins.get(version["project_id"])
                if pinned is None or pinned == version["id"]:
                    return version
                version_id = pinned
            version = self.source.get_version(version_id)
        except ModrinthError as exc:
            raise self.fail(f"無法取得相依項目 {project or version_id}：{exc}") from exc
        self.check_compatible(version)
        return version

    def visit(self, project: str | None, version_id: str | None) -> None:
        if project in self.selected:
            project_id = project
        else:
            version = self.pick(project, version_id)
            project_id = version["project_id"]

        if version_id:
            self.required_versions.setdefault(project_id, set()).add(version_id)

        if project_id in self.selected:
            if not self.stack:  # 使用者也直接要求了它
                self.required_by[project_id] = None
            if project_id in self.stack:
                start = self.stack.index(project_id)
                names = [self.name(p) for p in [*self.stack[start:], project_id]]
                self.cycles.append(" → ".join(names))
            return

        self.selected[project_id] = version
        self.required_by[project_id] = self.name(self.stack[-1]) if self.stack else None
        self.stack.append(project_id)
        for dependency in version.get("dependencies") or []:
            if dependency.get("dependency_type") != "required":
                continue
            target, target_version = dependency.get("project_id"), dependency.get("version_id")
            if not target and not target_version:
                label = dependency.get("file_name") or "未識別的項目"
                raise self.fail(f"缺少必要相依性：{label}（Modrinth 上沒有對應專案）")
            self.visit(target, target_version)
        self.stack.pop()
        self.order.append(project_id)

    def check_conflicts(self) -> None:
        version_ids = {v["id"]: p for p, v in self.selected.items()}
        for project_id, version in self.selected.items():
            for dependency in version.get("dependencies") or []:
                if dependency.get("dependency_type") != "incompatible":
                    continue
                if dependency.get("version_id"):
                    other = version_ids.get(dependency["version_id"])
                else:
                    other = dependency.get("project_id")
                if other in self.selected and other != project_id:
                    raise DependencyError(
                        f"模組衝突：{self.name(project_id)} 宣告與 {self.name(other)} 不相容"
                    )

    def result(self) -> Resolution:
        mods, filenames = [], {}
        for project_id in self.order:
            version = self.selected[project_id]
            file_info = modrinth.choose_file(version)
            key = file_info["filename"].lower()
            if key in filenames:
                raise DependencyError(
                    f"檔名衝突：{self.name(project_id)} 與 {filenames[key]} 都是 {key}"
                )
            filenames[key] = self.name(project_id)
            mods.append(ResolvedMod(
                project_id, self.name(project_id), version["id"],
                str(version.get("version_number", "未知")), file_info,
                self.required_by[project_id],
            ))
        return Resolution(mods, self.cycles)


def resolve(
    projects: Sequence[str],
    game_version: str,
    loader: str,
    allowed_types: Sequence[str] = ("release",),
    source=modrinth,
) -> Resolution:
    """
    解析 projects（slug 或專案 ID）與其必要相依性。只查詢，不下載。

    source 需提供 get_project_versions、get_version、get_project_names。
    """
    pins: dict[str, str] = {}
    seen = set()
    while True:
        state = frozenset(pins.items())
        if state in seen:
            raise DependencyError("版本衝突：相依版本限制反覆變動，無法收斂")
        seen.add(state)
        attempt = _Attempt(game_version, loader, allowed_types, source, pins)
        try:
            for project in projects:
                attempt.visit(project, None)
            # 僅保留本輪仍可達的指定版本。上層換版後，舊的相依邊會消失。
            # 暫時衝突的專案沿用本輪選擇，先讓其他專案的限制生效。
            active = {}
            conflicts = []
            for project_id, versions in attempt.required_versions.items():
                if len(versions) == 1:
                    active[project_id] = next(iter(versions))
                else:
                    conflicts.append((project_id, versions))
                    if project_id in pins:
                        active[project_id] = pins[project_id]
            # 若所有要求都已滿足，且沒有撤銷的限制，無須再查詢一次 API。
            changed = pins.keys() - active.keys() or any(
                attempt.selected[key]["id"] != value for key, value in active.items()
            )
            if changed and active != pins:
                pins = active
                continue
            if conflicts:
                project_id, versions = conflicts[0]
                raise DependencyError(
                    f"版本衝突：{attempt.name(project_id)} 同時被要求版本 "
                    + " 與 ".join(sorted(versions))
                )
            attempt.check_conflicts()
            return attempt.result()
        except (KeyError, TypeError, AttributeError) as exc:
            raise DependencyError(f"API 資料格式異常：{exc!r}") from exc
