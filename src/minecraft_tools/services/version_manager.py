"""Minecraft 版本：建立安裝計畫、檢查既有檔案、下載。"""

from __future__ import annotations

import json
import platform
import re
import shutil
import sys
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Callable

import requests

from ..core.exceptions import DownloadError, InstallError
from ..infrastructure.checksum import find_mismatch
from ..infrastructure.download_manager import download_file
from ..infrastructure.filesystem import safe_join, write_new
from ..infrastructure.http_client import secure
from ..infrastructure.interrupts import deferred, interrupt_once
from ..models.install import Document, FileTask, InstallPlan
from ..providers import mojang
from . import install_transaction as transactions
from .loader_requirements import loader_problem, require_compatible
from .mod_manager import INSTALLED_FILENAME, outdated_mods, planned_record

WORKERS = 8


def new_session() -> requests.Session:
    session = secure(requests.Session())
    session.headers["User-Agent"] = mojang.USER_AGENT
    return session


def current_platform() -> tuple[str, str, str]:
    """回傳 (os 名稱, 架構, os 版本)，名稱依版本 JSON 的寫法。"""
    names = {"win32": "windows", "darwin": "osx", "linux": "linux"}
    machines = {
        "amd64": "x86_64", "x86_64": "x86_64", "x86": "x86", "i386": "x86",
        "i686": "x86", "arm64": "arm64", "aarch64": "arm64",
    }
    machine = platform.machine().lower()
    if sys.platform not in names or machine not in machines:
        raise InstallError(f"不支援的平台：{sys.platform} / {machine or '未知'}")
    os_version = platform.mac_ver()[0] if sys.platform == "darwin" else platform.version()
    return names[sys.platform], machines[machine], os_version


def rules_allow(rules: list[dict[str, Any]] | None, target: tuple[str, str, str]) -> bool:
    """依 Mojang rules 判斷是否需要；最後一條符合的規則生效。"""
    if not rules:
        return True
    os_name, arch, os_version = target
    allowed = False
    for rule in rules:
        condition = rule.get("os", {})
        if (
            condition.get("name", os_name) != os_name
            or condition.get("arch", arch) != arch
            or ("version" in condition and not re.search(condition["version"], os_version))
            # 沒有啟用任何 feature，要求 feature 為真的規則不適用。
            or any(rule.get("features", {}).values())
        ):
            continue
        allowed = rule.get("action") == "allow"
    return allowed


def _task(path: str, info: dict[str, Any], kind: str) -> FileTask:
    return FileTask(path, info["url"], info["sha1"], info.get("size"), kind)


def _library_tasks(data: dict[str, Any], target: tuple[str, str, str]) -> list[FileTask]:
    tasks = []
    for library in data["libraries"]:
        if not rules_allow(library.get("rules"), target):
            continue
        downloads = library.get("downloads", {})
        found = []
        if "artifact" in downloads:
            found.append(downloads["artifact"])
        classifier = library.get("natives", {}).get(target[0])
        if classifier:  # 1.18 以前的 natives 寫法
            classifier = classifier.replace("${arch}", "32" if target[1] == "x86" else "64")
            found.append(downloads["classifiers"][classifier])
        if not found and "natives" not in library:
            raise InstallError(f"函式庫沒有下載資訊：{library.get('name')}")
        tasks += [_task(f"libraries/{item['path']}", item, "libraries") for item in found]
    return tasks


def build_plan(
    session: requests.Session,
    version: str,
    target: tuple[str, str, str] | None = None,
) -> InstallPlan:
    """向官方查詢指定版本，列出需要的所有檔案。不寫入任何東西。"""
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+ -]*", version) or ".." in version:
        raise InstallError(f"版本名稱格式不正確：{version!r}")
    target = target or current_platform()
    entry = mojang.find_version(session, version)

    try:
        data = mojang.fetch_json(session, entry["url"], entry["sha1"])
        index_info = data["assetIndex"]
        index = mojang.fetch_json(session, index_info["url"], index_info["sha1"])

        tasks = []
        for item in index["objects"].values():
            digest = item["hash"]
            if not re.fullmatch(r"[0-9a-f]{40}", digest):
                raise InstallError(f"asset 雜湊格式異常：{digest!r}")
            tasks.append(FileTask(
                f"assets/objects/{digest[:2]}/{digest}",
                f"{mojang.ASSET_URL}/{digest[:2]}/{digest}",
                digest, item["size"], "assets",
            ))
        tasks += _library_tasks(data, target)
        logging_file = data.get("logging", {}).get("client", {}).get("file")
        if logging_file:
            tasks.append(_task(f"assets/log_configs/{logging_file['id']}", logging_file, "logging"))
        tasks.append(_task(f"assets/indexes/{index_info['id']}.json", index_info, "assets"))

        final = [
            _task(f"versions/{version}/{version}.jar", data["downloads"]["client"], "client"),
            FileTask(f"versions/{version}/{version}.json", entry["url"], entry["sha1"],
                     None, "version"),
        ]
    except (KeyError, TypeError, AttributeError) as exc:
        raise InstallError(f"版本資料格式異常：{exc!r}") from exc

    unique: dict[str, FileTask] = {}
    for task in tasks:
        if unique.setdefault(task.path, task).sha1 != task.sha1:
            raise InstallError(f"同一路徑有不同內容：{task.path}")

    java = data.get("javaVersion", {}).get("majorVersion")
    return InstallPlan(version, java, list(unique.values()), final)


def _file_info(task: FileTask) -> dict[str, Any]:
    hashes = {"sha1": task.sha1, "sha512": task.sha512}
    return {"url": task.url, "size": task.size, "hashes": hashes}


def _same_document(path: Path, content: bytes) -> bool:
    """比對版本設定。releaseTime、time 是伺服器產生的時間，忽略。"""
    def load(raw: bytes) -> Any:
        data = json.loads(raw)
        for key in ("releaseTime", "time"):
            data.pop(key, None)
        return data

    try:
        return load(path.read_bytes()) == load(content)
    except (ValueError, TypeError, AttributeError):
        return False


def inspect(plan: InstallPlan, root: Path) -> tuple[list[FileTask | Document], list[str]]:
    """比對目標目錄，回傳 (缺少的檔案, 內容不符的既有檔案)。不寫入任何東西。"""
    missing, conflicts = [], []
    for item in plan.tasks + plan.final + plan.documents:
        try:
            path = safe_join(root, item.path)
        except ValueError as exc:
            raise InstallError(str(exc)) from exc
        if not path.exists():
            missing.append(item)
        elif not path.is_file():
            conflicts.append(item.path)
        elif isinstance(item, Document):
            if not _same_document(path, item.content):
                conflicts.append(item.path)
        elif find_mismatch(path, _file_info(item), path.name):
            conflicts.append(item.path)
    conflicts += outdated_mods(plan, root) + _leftover_jars(plan, root)
    for item in plan.tasks:  # 已經在硬碟上的模組也要符合 Loader 版本
        if item.kind == "mod" and item not in missing and item.path not in conflicts:
            problem = loader_problem(safe_join(root, item.path), plan.loader_version)
            if problem:
                conflicts.append(f"{item.path}（{problem}）")
    return missing, conflicts


def _plan_paths(plan: InstallPlan) -> set[str]:
    paths = {item.path for item in plan.tasks + plan.final + plan.documents}
    if plan.records:
        paths.add(f"{plan.mods_dir}/{INSTALLED_FILENAME}")
    return paths


def _leftover_jars(plan: InstallPlan, root: Path) -> list[str]:
    """先前未完成的安裝留下、這次用不到的模組；並存會讓遊戲無法啟動。"""
    if not plan.mods_dir:
        return []
    wanted = _plan_paths(plan)
    found = set()
    for _, data in transactions.pending(root):
        for entry in data.get("created", []):
            relative = str(entry.get("path", ""))
            if (
                relative.startswith(f"{plan.mods_dir}/")
                and relative.endswith(".jar")
                and relative not in wanted
                and (root / relative).exists()
            ):
                found.add(relative)
    return [f"{path}（先前未完成安裝的舊版，請先執行 mctools rollback）" for path in sorted(found)]


def check_disk_space(root: Path, needed: int) -> None:
    probe = root.resolve()
    while not probe.exists():
        probe = probe.parent
    free = shutil.disk_usage(probe).free
    if needed > free:
        raise InstallError(f"磁碟空間不足：需要 {needed:,} bytes，可用 {free:,} bytes。")


def _checked_missing(plan: InstallPlan, root: Path) -> list[FileTask | Document]:
    missing, conflicts = inspect(plan, root)
    if conflicts:
        shown = "\n".join(f"  - {path}" for path in conflicts[:10])
        raise InstallError(
            f"有 {len(conflicts)} 個既有檔案與預期不符或衝突，未下載任何檔案：\n{shown}"
        )
    check_disk_space(root, sum(task.size or 0 for task in missing))
    return missing


def install(
    plan: InstallPlan,
    root: Path,
    progress: Callable[[int, int], None] = lambda done, total: None,
    session_factory: Callable[[], requests.Session] | None = None,
    keep_partial: bool = False,
    notify: Callable[[str], None] = lambda message: None,
    require_recovered: bool = False,
) -> int:
    """
    下載缺少的檔案，回傳新增數量。
    既有檔案不覆蓋；有任何一個衝突就在下載前停止。
    中途失敗或中斷時回滾本次新增的檔案；keep_partial 時保留，可重新執行接續。
    require_recovered 時，取得鎖後若仍有需要復原的交易就停止。
    """
    _checked_missing(plan, root)  # 有問題就在寫入任何東西（含鎖定檔）之前停止
    with transactions.lock(root):
        if require_recovered and any(
            not transactions.resumable(data) for _, data in transactions.pending(root)
        ):
            raise InstallError("仍有未完成的安裝需要先復原，未下載任何檔案。")
        missing = _checked_missing(plan, root)  # 取得鎖之後再確認一次
        record = planned_record(plan, root)
        if not missing and not record:
            transactions.supersede_pending(root, _plan_paths(plan))
            return 0
        transaction = transactions.Transaction.begin(
            root, missing, record, keep_partial=keep_partial,
        )
        transaction.adopted = _plan_paths(plan)
        # 取消後再按一次 Ctrl+C，不會打斷「等下載停止」與回滾。
        with interrupt_once(notify):
            try:
                done = _download_all(
                    plan, root, missing, progress, session_factory, transaction,
                )
                transaction.write_record()
                transaction.commit()
            except BaseException:
                with deferred(notify):
                    _handle_failure(transaction, keep_partial, notify)
                raise
    return done


def _handle_failure(
    transaction: transactions.Transaction,
    keep_partial: bool,
    notify: Callable[[str], None],
) -> None:
    if keep_partial:
        notify("已保留完成的檔案，重新執行可接續；也可用 mctools rollback 清除。")
        return
    try:
        removed, kept = transaction.rollback()
    except OSError as exc:  # 不蓋掉原本的錯誤
        notify(f"回滾失敗：{exc}。請稍後執行 mctools rollback。")
        return
    notify(f"已回滾本次安裝，移除 {removed} 個新增的檔案。")
    for item in kept:
        notify(f"未能回滾：{item}")


def _download_all(
    plan: InstallPlan,
    root: Path,
    missing: list[FileTask | Document],
    progress: Callable[[int, int], None],
    session_factory: Callable[[], requests.Session] | None,
    transaction: transactions.Transaction,
) -> int:
    local = threading.local()

    def fetch(task: FileTask) -> None:
        if not hasattr(local, "session"):
            local.session = (session_factory or new_session)()
        try:
            transaction.create(task.path, lambda stage: download_file(
                _file_info(task), stage, local.session
            ))
        except FileExistsError as exc:
            raise DownloadError(f"檔案已存在，未覆蓋：{task.path}") from exc

    final = set(plan.final) | set(plan.documents)
    done = 0
    # 模組先下載並檢查 Loader 需求，不相容時不必下載完整個遊戲。
    mods = [task for task in missing if task not in final and task.kind == "mod"]
    for task in mods:
        fetch(task)
        require_compatible(safe_join(root, task.path), plan.loader_version)
        done += 1
        progress(done, len(missing))

    with ThreadPoolExecutor(WORKERS) as pool:
        futures = [
            pool.submit(fetch, task)
            for task in missing
            if task not in final and task.kind != "mod"
        ]
        try:
            for future in as_completed(futures):
                future.result()
                done += 1
                progress(done, len(missing))
        except BaseException:
            for future in futures:
                future.cancel()
            raise

    # 依序：client jar、版本 JSON，最後是 Fabric 版本設定
    for item in plan.final + plan.documents:
        if item in missing:
            if isinstance(item, Document):
                transaction.create(item.path, lambda stage, doc=item: write_new(stage, doc.content))
            else:
                fetch(item)
            done += 1
            progress(done, len(missing))
    return done
