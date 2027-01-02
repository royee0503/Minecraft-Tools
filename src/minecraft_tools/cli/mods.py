"""模組下載器的互動介面。"""

from __future__ import annotations

import json
import sys
import time
import unicodedata
from dataclasses import asdict
from pathlib import Path

from ..core.config import load_config, safe_version_folder
from ..core.exceptions import InstallError, ModrinthError
from ..infrastructure.filesystem import replace_text
from ..models.mods import (
    RESULT_ERROR,
    RESULT_NOT_UPDATED,
    RESULT_SKIPPED,
    RESULT_SUCCESS,
    Config,
    ModResult,
)
from ..providers.modrinth import get_known_game_versions, get_project_names
from ..services import mod_folder
from ..services.mod_manager import (
    backup_invalid_installed,
    count_by_result,
    load_installed,
    process_mod,
    save_installed,
)
from . import recovery_prompt

REQUEST_DELAY = 0.15        # 每個模組之間的間隔秒數，避免請求過密
REPORT_FILENAME = "download_report.json"
CANCEL_KEYS = {"q", "quit", "exit"}   # 輸入這些字（不分大小寫）就取消


def print_result(result: ModResult) -> None:
    """在畫面上顯示單一模組的結果。"""
    prefix = {
        RESULT_SUCCESS: "下載",
        RESULT_SKIPPED: "略過",
        RESULT_NOT_UPDATED: "尚未更新",
        RESULT_ERROR: "錯誤",
    }[result.result]

    if result.filename:
        print(f"  - 版本：{result.version} / {result.filename}")
    print(f"  - {prefix}：{result.status}")
    for warning in result.warnings:
        print(f"  - 提醒：{warning}")


def write_report(
    folder: Path,
    game_version: str,
    config: Config,
    results: list[ModResult],
) -> Path:
    """將結果寫入 download_report.json，回傳報告路徑。"""
    folder.mkdir(parents=True, exist_ok=True)
    report_path = folder / REPORT_FILENAME
    replace_text(
        report_path,
        json.dumps(
            {
                "minecraft_version": game_version,
                "loaders": config.loaders,
                "version_types": config.version_types,
                "summary": count_by_result(results),
                "results": [asdict(r) for r in results],
            },
            ensure_ascii=False,
            indent=2,
        ),
    )
    return report_path


def print_summary(results: list[ModResult], report_path: Path) -> None:
    counts = count_by_result(results)
    total = counts["total"]

    print("\n完成。")
    print(f"成功下載：{counts[RESULT_SUCCESS]} / {total}")
    print(f"已存在略過：{counts[RESULT_SKIPPED]} / {total}")
    print(f"尚未更新：{counts[RESULT_NOT_UPDATED]} / {total}")
    print(f"發生錯誤：{counts[RESULT_ERROR]} / {total}")

    not_updated = [r for r in results if r.result == RESULT_NOT_UPDATED]
    if not_updated:
        print("\n以下模組尚未更新（不是錯誤，之後可再執行一次）：")
        for r in not_updated:
            print(f"  - {r.project}：{r.status}")

    old_versions = [
        (r.project, w) for r in results for w in r.warnings if w.startswith("舊版")
    ]
    if old_versions:
        print("\n以下模組有舊版 jar 仍在資料夾（請手動移除）：")
        for project, warning in old_versions:
            print(f"  - {project}：{warning}")

    print(f"\n報告位置：{report_path}")


def wait_for_version_list() -> set[str] | None:
    """
    取得 Modrinth 版本清單。取得前不接受任何版本輸入，只能重試或取消。
    取消時回傳 None。
    """
    while True:
        known_versions = get_known_game_versions()
        if known_versions is not None:
            return known_versions

        print("無法取得 Modrinth 版本清單，無法確認版本是否存在，尚未下載任何檔案。")
        try:
            raw = input("請檢查網路後按 Enter 重試（輸入 q 取消）：")
        except (KeyboardInterrupt, EOFError):
            print()
            return None
        if unicodedata.normalize("NFKC", raw).strip().lower() in CANCEL_KEYS:
            return None


def ask_game_version() -> str | None:
    """
    反覆詢問 Minecraft 版本，直到輸入正確為止。
    輸入 q 或按 Ctrl+C 取消，回傳 None。
    """
    known_versions = wait_for_version_list()
    if known_versions is None:
        return None

    while True:
        try:
            raw = input("請輸入目標 Minecraft 版本（例如 1.21.1，輸入 q 取消）：")
        except (KeyboardInterrupt, EOFError):
            print()
            return None

        # NFKC：把中文輸入法打出的全形字（例如 １．２１）轉成半形。
        version = unicodedata.normalize("NFKC", raw).strip()

        if version.lower() in CANCEL_KEYS:
            return None

        if not version:
            print("  版本不可空白，請重新輸入。")
            continue

        try:
            safe_version_folder(version)
        except ModrinthError as exc:
            print(f"  {exc}請重新輸入。")
            continue

        if version not in known_versions:
            print(f"  Modrinth 沒有 Minecraft「{version}」這個版本，請重新輸入。")
            continue

        return version


def run(config_path: Path) -> int:
    config = load_config(config_path)
    game_version = ask_game_version()
    if game_version is None:
        print("已取消。")
        return 0

    folder = config.repository_dir / game_version

    print(f"\n目標版本：Minecraft {game_version}")
    print(f"Loader：{', '.join(config.loaders)}")
    print(f"版本類型：{', '.join(config.version_types)}")
    print(f"下載位置：{folder}")
    print("只會新增檔案，不會覆蓋或刪除既有檔案。\n")

    # 一次查出清單內所有模組的專案 ID，之後檢查依賴時，
    # 清單裡已經有的前置模組就不用重複提醒。查詢失敗時 known_ids 為空，
    # 這時所有必要依賴都會照常提醒。
    listed_projects = [
        str(mod["project"]).strip()
        for mod in config.mods
        if isinstance(mod, dict) and mod.get("project")
    ]
    known_ids = set(get_project_names(listed_projects))

    if not recovery_prompt.confirm_recovery(folder, mod_folder.preview, mod_folder.recover):
        return 1

    with mod_folder.session(folder, require_recovered=True) as temps:
        backup = backup_invalid_installed(folder)
        if backup:
            print(f"提醒：installed.json 損壞，已備份為 {backup.name}，本次重新建立紀錄。\n")
        installed = {} if backup else load_installed(folder)
        results: list[ModResult] = []
        total = len(config.mods)

        try:
            for index, mod in enumerate(config.mods, start=1):
                if not isinstance(mod, dict) or not mod.get("project"):
                    print(f"[{index}/{total}] 略過：模組設定缺少 project。")
                    results.append(ModResult("unknown", RESULT_ERROR, "設定錯誤：缺少 project"))
                    continue

                print(f"[{index}/{total}] {mod.get('name', mod['project'])} ({mod['project']})")
                result = process_mod(
                    mod, game_version, config, folder, installed, known_ids, temps.record,
                )
                print_result(result)
                results.append(result)

                time.sleep(REQUEST_DELAY)
        finally:
            # 就算中途按 Ctrl+C，已經下載的檔案也要記錄下來。
            save_installed(folder, installed)

        report_path = write_report(folder, game_version, config, results)

    print_summary(results, report_path)

    # 尚未更新、已存在都不算錯誤，正常結束回傳 0。
    return 0


def main(config_path: Path) -> int:
    """執行並把預期內的錯誤轉成結束碼。"""
    try:
        return run(config_path)
    except (InstallError, ModrinthError, OSError) as exc:
        print(f"\n程式停止：{exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\n已取消。")
        return 130
