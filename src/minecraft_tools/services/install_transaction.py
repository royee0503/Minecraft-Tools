"""
安裝交易紀錄與回滾。

紀錄放在 <遊戲目錄>/.mctools/transactions/。下載前先寫下「打算新增哪些檔案、
內容雜湊是什麼」，因此就算程式被強制終止，之後仍能用 rollback 清除。
回滾只處理本次交易確實建立、且內容仍與寫入時相同的檔案；其他一律保留。
每建立一個檔案就記到同名的 .published 檔，用來分辨別的程式放進來的相同檔案。
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import os
import threading
import time
import uuid
from collections.abc import Callable, Iterator
from pathlib import Path

from ..core.exceptions import InstallError
from ..infrastructure.backup_manager import backup_file
from ..infrastructure.checksum import find_mismatch
from ..infrastructure.filesystem import replace_file, safe_join, write_new
from ..infrastructure.interrupts import deferred
from ..models.install import Document, FileTask

STATE_DIR = ".mctools"
PENDING = ("in_progress", "rollback_incomplete")
LOCK_FORMAT = 2


def _sha1(content: bytes) -> str:
    return hashlib.sha1(content).hexdigest()


def _read(path: Path) -> bytes | None:
    return path.read_bytes() if path.exists() else None


def _state_path(root: Path, relative: str) -> Path:
    """.mctools 內的路徑；經 junction 或符號連結跑出目標目錄時拒絕。"""
    try:
        return safe_join(root, f"{STATE_DIR}/{relative}")
    except ValueError as exc:
        raise InstallError(str(exc)) from exc


# 任何情況都不建議使用者手動刪除鎖檔：刪掉使用中的鎖會讓兩個程序同時寫入。
LOCK_MESSAGES = {
    "active": "另一個程序正在使用此目錄。\n請等待該程序完成後重新執行。\n請勿手動刪除鎖檔。",
    "stale": (
        "上次的程式已結束但留下鎖檔；為避免與另一個程序衝突，這個指令不會接手。\n"
        "請重新執行安裝或下載，同意復原後會安全接手。\n請勿手動刪除鎖檔。"
    ),
    "unknown": (
        "無法確認鎖檔的擁有者是否已結束（舊格式或損壞），可能有另一個程序正在使用此目錄。\n"
        "請勿手動刪除鎖檔。請「重新啟動」電腦後再執行一次，本工具確認安全後會詢問是否接手。"
    ),
}


def _busy(state: str) -> InstallError:
    return InstallError(LOCK_MESSAGES[state])


def _os_lock(handle) -> None:
    """不等待地取得作業系統檔案鎖；程序結束時由系統釋放。"""
    if os.name == "nt":
        import msvcrt

        handle.seek(0)
        msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
    else:
        import fcntl

        fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)


def _token(marker: Path) -> str | None:
    """新格式鎖檔的識別碼；舊格式（只有 PID）、空白或損壞時回傳 None。"""
    try:
        data = json.loads(marker.read_bytes())
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or data.get("format") != LOCK_FORMAT:
        return None
    token = data.get("token")
    return token if isinstance(token, str) and token else None


BOOT_MARGIN = 120   # 秒；鎖檔必須明顯早於本次開機


def _boot_time() -> float | None:
    """本次開機的時間；無法取得時回傳 None（舊鎖檔維持阻擋）。"""
    try:
        if os.name == "nt":
            import ctypes

            ticks = ctypes.windll.kernel32.GetTickCount64
            ticks.restype = ctypes.c_ulonglong
            return time.time() - ticks() / 1000
        uptime = Path("/proc/uptime").read_text(encoding="ascii").split()[0]
        return time.time() - float(uptime)
    except (OSError, ValueError, IndexError, AttributeError):
        return None


def _left_before_boot(marker: Path) -> bool:
    """
    沒有識別碼的鎖檔（舊格式或損壞）只有一種情況可以接手：
    它在本次開機之前就寫下了，原寫入者不可能還在執行。
    """
    boot = _boot_time()
    try:
        return (
            boot is not None
            and marker.is_file()
            and not marker.is_symlink()
            and marker.stat().st_mtime < boot - BOOT_MARGIN
        )
    except OSError:
        return False


def _takeable(marker: Path) -> bool:
    """鎖檔是否屬於可接手的類型（仍須取得 guard，並經使用者同意）。"""
    return bool(_token(marker)) or _left_before_boot(marker)


@contextlib.contextmanager
def _guard(marker: Path) -> Iterator[None]:
    """
    持有 lock.guard 的作業系統鎖。寫入者在整個期間持有它，
    因此拿得到它就代表新格式鎖檔的原寫入者已經結束。
    鎖檔不在了才刪除 guard；鎖檔還在時必須保留，供日後判斷。
    """
    path = marker.with_name("lock.guard")
    try:
        handle = path.open("a+b")
    except OSError as exc:
        raise _busy("unknown") from exc
    try:
        try:
            _os_lock(handle)
            if os.name != "nt" and os.fstat(handle.fileno()).st_ino != path.stat().st_ino:
                raise OSError("guard 已被替換")
        except OSError as exc:
            raise _busy("active") from exc
        try:
            yield
        finally:
            if os.name != "nt" and not os.path.lexists(marker):
                with contextlib.suppress(OSError):
                    path.unlink()
    finally:
        handle.close()
        # Windows 必須先關閉才能刪；若別人已開啟，刪除會失敗而保留。
        if os.name == "nt" and not os.path.lexists(marker):
            with contextlib.suppress(OSError):
                path.unlink()


def lock_state(root: Path) -> str:
    """唯讀判斷鎖狀態：none、active、stale（可接手）或 unknown。"""
    marker = _state_path(root, "lock")
    if not os.path.lexists(marker):
        return "none"
    if not _token(marker):
        if not _left_before_boot(marker):
            return "unknown"
        if not os.path.lexists(marker.with_name("lock.guard")):
            return "stale"
    try:
        with marker.with_name("lock.guard").open("r+b") as handle:
            try:
                _os_lock(handle)
            except OSError:
                return "active"
    except OSError:
        return "unknown"
    return "stale"


@contextlib.contextmanager
def lock(
    root: Path,
    *,
    takeover: bool = False,
    verify: Callable[[], None] | None = None,
    tidy: bool = False,
) -> Iterator[None]:
    """
    同一個目錄一次只允許一個 mctools 寫入。不可重入。
    takeover 只接手「原寫入者已結束」的鎖檔：新格式鎖檔，或本次開機前留下的
    舊格式／損壞鎖檔。呼叫端須先取得使用者同意。
    verify 在取得鎖之後、改寫鎖檔之前執行，丟出例外就放棄且原狀保留。
    tidy 表示釋放後若 .mctools 是空的就移除。
    """
    marker = _state_path(root, "lock")
    marker.parent.mkdir(parents=True, exist_ok=True)
    try:
        with _guard(marker):
            exists = os.path.lexists(marker)
            if exists and not (takeover and _takeable(marker)):
                raise _busy("stale" if _takeable(marker) else "unknown")
            if verify:
                verify()
            token = uuid.uuid4().hex
            content = json.dumps(
                {"format": LOCK_FORMAT, "pid": os.getpid(), "token": token}
            ).encode("ascii")
            if exists:
                replace_file(marker, content)
            else:
                try:
                    with marker.open("xb") as handle:
                        handle.write(content)
                except FileExistsError as exc:  # 舊版 mctools 搶先建立
                    raise _busy("active") from exc
            try:
                yield
            finally:
                if _token(marker) == token:
                    marker.unlink(missing_ok=True)
    finally:
        if tidy:
            with contextlib.suppress(OSError):
                marker.parent.rmdir()


def _journals(root: Path) -> list[tuple[Path, dict]]:
    """依時間先後回傳所有交易紀錄。"""
    found = []
    for path in sorted(_state_path(root, "transactions").glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                raise TypeError("不是 JSON object")
        except (OSError, ValueError, TypeError) as exc:
            raise InstallError(f"交易紀錄損壞：{path}（{exc}）") from exc
        found.append((path, data))
    return found


def pending(root: Path) -> list[tuple[Path, dict]]:
    return [(path, data) for path, data in _journals(root) if data.get("status") in PENDING]


def _save(path: Path, data: dict) -> None:
    replace_file(path, json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8"))


def _stage(path: Path, journal: Path) -> Path:
    # 同目錄確保暫存檔與正式檔位於同一個檔案系統。
    key = hashlib.sha256(path.name.encode("utf-8")).hexdigest()[:24]
    return path.with_name(f".{journal.stem}.{key}.pending")


def resumable(data: dict) -> bool:
    """keep_partial 且尚未嘗試回滾的交易，直接接續即可。"""
    return bool(data.get("keep_partial")) and data.get("status") == "in_progress"


def supersede_pending(root: Path, adopted: set[str]) -> None:
    """
    安裝成功後，它用到的檔案（adopted）不可再被先前未完成的交易回滾。
    用不到的檔案仍留在那些交易裡，之後可用 rollback 清除。
    """
    for path, data in pending(root):
        for entry in data.get("created", []):
            if entry.get("path") in adopted and data.get("staged"):
                _stage(safe_join(root, entry["path"]), path).unlink(missing_ok=True)
        rest = {
            key: [e for e in data.get(key, []) if e.get("path") not in adopted]
            for key in ("created", "replaced")
        }
        if rest["created"] or rest["replaced"]:
            _save(path, {**data, **rest})
        else:
            _save(path, {**data, "status": "superseded"})


class Transaction:
    def __init__(self, root: Path, path: Path, data: dict):
        self.root, self.path, self.data = root, path, data
        self._record: tuple[str, bytes | None, bytes] | None = None
        self.adopted: set[str] = set()  # 成功後由本次安裝接手的路徑
        self._log_lock = threading.Lock()

    def create(self, relative: str, write: Callable[[Path], None]) -> None:
        """先完成暫存檔，再用硬連結發布。紀錄成功之前保留可驗證的檔案身分。"""
        path = safe_join(self.root, relative)
        stage = _stage(path, self.path)
        write(stage)
        try:
            os.link(stage, path)
        except FileExistsError:
            raise
        except OSError as exc:
            raise InstallError(f"無法以硬連結建立 {relative}，請檢查權限與檔案系統：{exc}") from exc
        self.published(relative)
        stage.unlink()

    def published(self, relative: str) -> None:
        """記下一個確實由本次交易建立的檔案（下載執行緒會同時呼叫）。"""
        line = json.dumps(relative, ensure_ascii=False) + "\n"
        with self._log_lock, self.path.with_suffix(".published").open("a", encoding="utf-8") as log:
            log.write(line)

    def _published_paths(self) -> set[str]:
        try:
            text = self.path.with_suffix(".published").read_text(encoding="utf-8")
        except FileNotFoundError:
            return set()
        found = set()
        for line in text.splitlines():
            with contextlib.suppress(ValueError):  # 強制終止可能留下半行
                found.add(json.loads(line))
        return found

    @classmethod
    def begin(
        cls,
        root: Path,
        missing: list[FileTask | Document],
        record: tuple[str, bytes | None, bytes] | None = None,
        keep_partial: bool = False,
    ) -> Transaction:
        """
        record 是 (相對路徑, 原內容, 新內容)：安裝最後要更新的紀錄檔。
        keep_partial 記在紀錄裡，中斷後可直接接續，不視為需要復原。
        """
        name = f"{time.strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:8]}"
        created, replaced = [], []
        for item in missing:
            if isinstance(item, Document):
                entry = {"sha1": _sha1(item.content)}
            else:
                entry = {"sha1": item.sha1, "sha512": item.sha512}
            created.append({"path": item.path, "size": item.size, **entry})

        if record:
            relative, original, new = record
            entry = {"path": relative, "sha1": _sha1(new), "size": len(new)}
            if original is None:
                created.append(entry)
            else:
                backup = backup_file(
                    safe_join(root, relative), root / STATE_DIR / "backups" / name
                )
                replaced.append({**entry, "backup": backup.relative_to(root).as_posix()})

        dirs = set()
        for entry in created:
            for parent in safe_join(root, entry["path"]).parents:
                if parent == root or parent.exists():
                    break
                dirs.add(parent.relative_to(root).as_posix())

        path = root / STATE_DIR / "transactions" / f"{name}.json"
        data = {"status": "in_progress", "staged": True, "created": created, "replaced": replaced,
                "dirs": sorted(dirs)}
        if keep_partial:
            data["keep_partial"] = True
        _save(path, data)
        transaction = cls(root, path, data)
        transaction._record = record
        return transaction

    def write_record(self) -> None:
        if not self._record:
            return
        relative, original, new = self._record
        path = safe_join(self.root, relative)
        if _read(path) != original:
            raise InstallError(f"{relative} 在安裝期間被其他程式修改，停止寫入")
        if original is None:
            self.create(relative, lambda stage: write_new(stage, new))
        else:
            replace_file(path, new)
        for entry in self.data["replaced"]:
            entry["written"] = True
        _save(self.path, self.data)

    def replace(self, relative: str, original: bytes, new: bytes) -> str:
        """
        備份後更新一個既有檔案，回傳備份的相對路徑。
        現有內容必須仍是 original，否則代表被其他程式改過，停止寫入。
        """
        path = safe_join(self.root, relative)
        backup = backup_file(path, self.root / STATE_DIR / "backups" / self.path.stem)
        entry = {"path": relative, "sha1": _sha1(new), "size": len(new),
                 "backup": backup.relative_to(self.root).as_posix()}
        self.data["replaced"].append(entry)
        _save(self.path, self.data)
        if _read(path) != original or backup.read_bytes() != original:
            raise InstallError(f"{relative} 被其他程式修改中，停止寫入")
        replace_file(path, new)
        entry["written"] = True
        _save(self.path, self.data)
        return entry["backup"]

    def commit(self) -> None:
        supersede_pending(self.root, self.adopted)
        self.data["status"] = "committed"
        _save(self.path, self.data)

    def commit_profile(self) -> None:
        """只更新 Launcher 設定的交易完成；不影響其他未完成的安裝。"""
        self.data["status"] = "committed"
        _save(self.path, self.data)

    def judge_created(self, entry: dict, path: Path, stage: Path | None,
                      published: set[str]) -> str:
        """回滾與預覽共用的判斷：absent、unconfirmed、modified 或 remove。唯讀。"""
        if not path.exists():
            return "absent"
        confirmed = entry["path"] in published
        if stage and stage.exists():
            confirmed = not stage.is_symlink() and stage.samefile(path)
        if not confirmed or path.is_symlink():
            return "unconfirmed"
        info = {"size": entry.get("size"), "hashes": entry}
        return "modified" if find_mismatch(path, info, path.name) else "remove"

    def judge_replaced(self, entry: dict) -> tuple[str, Path, Path]:
        """unchanged、untouched、modified、launcher 或 restore。唯讀。"""
        from . import launcher_manager  # 延後匯入：launcher_manager 也使用本模組

        path = safe_join(self.root, entry["path"])
        backup = safe_join(self.root, entry["backup"])
        current = _read(path)
        if current == backup.read_bytes():
            verdict = "unchanged"
        elif current is None or _sha1(current) != entry["sha1"]:
            # 本次沒寫過它，現有內容是別人的，不動
            verdict = "modified" if entry.get("written") else "untouched"
        elif entry["path"] in launcher_manager.PROFILE_FILES and (
            launcher_manager.launcher_running()
        ):
            verdict = "launcher"
        else:
            verdict = "restore"
        return verdict, path, backup

    def published_paths(self) -> set[str]:
        return self._published_paths()

    def rollback(self) -> tuple[int, list[str]]:
        """回傳 (移除的檔案數, 未能回滾的項目)。"""
        removed, kept, unconfirmed = 0, [], []
        published = self._published_paths()
        parents = set()
        for entry in self.data.get("created", []):
            stage = None
            retry = False
            try:
                path = safe_join(self.root, entry["path"])
                if self.data.get("staged"):
                    stage = _stage(path, self.path)
                    parents.add((stage.parent, stage.name))
                else:
                    parents.add((path.parent, path.name))
                verdict = self.judge_created(entry, path, stage, published)
                if verdict == "absent":
                    continue
                if verdict == "unconfirmed":
                    unconfirmed.append(f"{entry['path']}（無法確認是本次建立，保留）")
                    continue
                if verdict == "modified":
                    retry = True
                    kept.append(f"{entry['path']}（內容已被修改，保留）")
                    continue
                path.unlink()
                removed += 1
            except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
                retry = True
                kept.append(f"{entry.get('path')}（{exc}）")
            finally:
                if stage is not None and not retry:
                    try:
                        stage.unlink(missing_ok=True)
                    except OSError as exc:
                        kept.append(f"{stage}（{exc}）")

        for entry in self.data.get("replaced", []):
            try:
                verdict, path, backup = self.judge_replaced(entry)
                if verdict == "modified":
                    kept.append(f"{entry['path']}（已被其他程式修改，原內容在 {entry['backup']}）")
                elif verdict == "launcher":
                    kept.append(f"{entry['path']}（Launcher 正在執行，未還原；關閉後再執行 rollback）")
                elif verdict == "restore":
                    replace_file(path, backup.read_bytes())
            except (OSError, ValueError, KeyError, TypeError, InstallError) as exc:
                kept.append(f"{entry.get('path')}（{exc}）")

        # 被強制終止時可能留下這些檔案專屬的暫存檔。
        for parent, name in parents:
            if parent.is_dir():
                for leftover in parent.iterdir():
                    if leftover.name.startswith(f".{name}.") and leftover.name.endswith(".part"):
                        with contextlib.suppress(OSError):
                            leftover.unlink()

        for relative in sorted(self.data.get("dirs", []), key=len, reverse=True):
            with contextlib.suppress(OSError, ValueError):
                safe_join(self.root, relative).rmdir()  # 非空資料夾會失敗並保留

        self.data["status"] = "rollback_incomplete" if kept else "rolled_back"
        _save(self.path, self.data)
        return removed, kept + unconfirmed


def rollback_pending(root: Path) -> tuple[int, int, list[str]]:
    """回滾所有未完成的交易（新的先做）。回傳 (交易數, 移除檔案數, 未能回滾的項目)。"""
    with lock(root):
        found = pending(root)
        removed, kept = 0, []
        with deferred(reraise=True):
            for path, data in reversed(found):
                count, problems = Transaction(root, path, data).rollback()
                removed += count
                kept += problems
    return len(found), removed, kept
