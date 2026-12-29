"""模組下載流程與安裝紀錄。"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..core.exceptions import DownloadError, ModrinthError
from ..infrastructure.checksum import expected_hash, find_mismatch
from ..infrastructure.download_manager import download_file
from ..models.mods import (
    RESULT_ERROR,
    RESULT_NOT_UPDATED,
    RESULT_SKIPPED,
    RESULT_SUCCESS,
    Config,
    ModResult,
)
from ..providers.modrinth import (
    SESSION,
    choose_file,
    choose_version,
    get_project_names,
    get_project_versions,
)

INSTALLED_FILENAME = "installed.json"


def explain_not_updated(
    project: str,
    game_version: str,
    config: Config,
    versions: list[dict[str, Any]],
) -> str:
    """找不到可下載版本時，判斷原因並回傳說明文字（不是錯誤）。"""
    loader_text = ", ".join(config.loaders)

    # 情況 1：目標版本有檔案，只是都是 beta/alpha。
    if versions:
        found = sorted({str(v.get("version_type", "未知")) for v in versions})
        return (
            f"模組尚未推出 Minecraft {game_version} 的正式版"
            f"（目前只有：{', '.join(found)}；"
            f"設定只接受：{', '.join(config.version_types)}）"
        )

    # 不限遊戲版本再查一次，看模組最新支援到哪一版。
    all_versions = get_project_versions(project, None, config.loaders)

    # 情況 2：完全沒有這個 Loader 的版本。
    if not all_versions:
        return f"此模組沒有 {loader_text} 版本"

    # 情況 3：有這個 Loader，但還沒更新到目標版本。
    latest = choose_version(all_versions, config.version_types) or all_versions[0]
    latest_games = latest.get("game_versions") or []
    if not latest_games:
        return f"模組尚未更新至 Minecraft {game_version}"

    return (
        f"模組尚未更新至 Minecraft {game_version}"
        f"（{loader_text} 最新版本 {latest.get('version_number', '未知')} "
        f"支援：{', '.join(latest_games[-3:])}）"
    )


def load_installed(folder: Path) -> dict[str, str]:
    path = folder / INSTALLED_FILENAME
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def save_installed(folder: Path, installed: dict[str, str]) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / INSTALLED_FILENAME).write_text(
        json.dumps(installed, ensure_ascii=False, indent=2, sort_keys=True),
        encoding="utf-8",
    )


def old_version_warning(
    folder: Path,
    installed: dict[str, str],
    project: str,
    new_filename: str,
) -> str | None:
    """若此專案之前記錄的檔名不同、且舊檔仍存在，回傳提醒文字。"""
    old_filename = installed.get(project)
    if old_filename and old_filename != new_filename and (folder / old_filename).exists():
        return f"舊版 {old_filename} 仍在資料夾中，請確認後手動移除，避免兩個版本衝突"
    return None


def required_dependency_text(
    version: dict[str, Any],
    known_ids: set[str],
) -> str | None:
    """
    回傳「必要依賴，而且不在 mods.json 清單裡」的名稱（以逗號分隔）。
    清單裡已經有的前置模組（例如 Fabric API）不需要再提醒。
    沒有需要提醒的依賴時回傳 None。
    """
    required = [
        dep for dep in (version.get("dependencies") or [])
        if dep.get("dependency_type") == "required"
        and dep.get("project_id") not in known_ids
    ]
    if not required:
        return None

    ids = [dep["project_id"] for dep in required if dep.get("project_id")]
    names = get_project_names(ids)

    labels = [
        names.get(dep.get("project_id", ""))
        or dep.get("project_id")
        or dep.get("file_name")
        or "未識別依賴"
        for dep in required
    ]
    return ", ".join(dict.fromkeys(labels))  # 去除重複，保留順序


def process_mod(
    mod: dict[str, Any],
    game_version: str,
    config: Config,
    folder: Path,
    installed: dict[str, str],
    known_ids: set[str],
) -> ModResult:
    """
    處理一個模組：查詢 → 挑版本 → 略過或下載 → 檢查舊版與依賴。
    預期內的錯誤都在這裡轉成 ModResult，不會中斷整個程式。
    會直接更新 installed 字典。
    known_ids 是 mods.json 裡所有模組的專案 ID，用來略過已在清單內的依賴提醒。
    """
    project = str(mod["project"]).strip()
    label = str(mod.get("name", project))

    try:
        versions = get_project_versions(project, game_version, config.loaders)
        selected = choose_version(versions, config.version_types)

        if selected is None:
            try:
                message = explain_not_updated(project, game_version, config, versions)
            except ModrinthError:
                message = f"模組尚未更新至 Minecraft {game_version}"
            return ModResult(label, RESULT_NOT_UPDATED, message)

        file_info = choose_file(selected)
        if file_info is None:
            return ModResult(label, RESULT_ERROR, "找到版本但沒有可下載檔案")

        # 只取檔名部分，避免 API 回傳的路徑跳到其他資料夾。
        filename = Path(file_info["filename"]).name
        if not filename.lower().endswith(".jar"):
            return ModResult(label, RESULT_ERROR, f"主要檔案不是 .jar：{filename}")

        version_number = str(selected.get("version_number", "未知"))
        result = ModResult(label, RESULT_SUCCESS, "", version_number, filename)

        warning = old_version_warning(folder, installed, project, filename)
        if warning:
            result.warnings.append(warning)

        destination = folder / filename
        if destination.exists():
            problem = None
            if expected_hash(file_info) is None:
                result.status = "檔案已存在（API 未提供雜湊，未驗證）"
            else:
                result.status = "已是最新版本，檔案已存在"
                try:
                    problem = find_mismatch(destination, file_info, filename)
                except OSError as exc:
                    problem = f"{filename} 無法讀取：{exc}。"
            if problem:
                result.result = RESULT_ERROR
                result.status = (
                    f"既有檔案驗證失敗：{problem}"
                    "未覆蓋也未刪除，請確認後手動移除再執行一次"
                )
                return result
            result.result = RESULT_SKIPPED
        else:
            download_file(file_info, destination, SESSION)
            result.status = "下載成功，雜湊驗證通過"

        installed[project] = filename

        deps = required_dependency_text(selected, known_ids)
        if deps:
            result.warnings.append(f"必要依賴不在清單中，請另行確認：{deps}")

        return result

    except (ModrinthError, DownloadError) as exc:
        return ModResult(label, RESULT_ERROR, str(exc))
    except (KeyError, TypeError, ValueError, AttributeError) as exc:
        # API 資料缺欄位或型別不符
        return ModResult(label, RESULT_ERROR, f"API 資料格式異常：{exc!r}")


def count_by_result(results: list[ModResult]) -> dict[str, int]:
    counts = {key: 0 for key in (RESULT_SUCCESS, RESULT_SKIPPED, RESULT_NOT_UPDATED, RESULT_ERROR)}
    for r in results:
        counts[r.result] += 1
    counts["total"] = len(results)
    return counts
