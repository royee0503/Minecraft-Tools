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
from ..models.install import Document, FileTask

STATE_DIR = ".mctools"
PENDING = ("in_progress", "rollback_incomplete")


def _sha1(content: bytes) -> str:
    return hashlib.sha1(content).hexdigest()


def _read(path: Path) -> bytes | None:
    return path.read_bytes() if path.exists() else None


@contextlib.contextmanager
def lock(root: Path) -> Iterator[None]:
    """同一個遊戲目錄一次只允許一個 mctools 寫入。"""
    path = root / STATE_DIR / "lock"
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        handle = path.open("x", encoding="ascii")
    except FileExistsError as exc:
        raise InstallError(
            f"另一個 mctools 可能正在使用此目錄。若確定沒有，請手動刪除 {path}"
        ) from exc
    try:
        with handle:
            handle.write(str(os.getpid()))
        yield
    finally:
        path.unlink(missing_ok=True)


def _journals(root: Path) -> list[tuple[Path, dict]]:
    """依時間先後回傳所有交易紀錄。"""
    found = []
    for path in sorted((root / STATE_DIR / "transactions").glob("*.json")):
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
    ) -> Transaction:
        """record 是 (相對路徑, 原內容, 新內容)：安裝最後要更新的紀錄檔。"""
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
                if not path.exists():
                    continue
                confirmed = entry["path"] in published
                if stage and stage.exists():
                    confirmed = not stage.is_symlink() and stage.samefile(path)
                if not confirmed or path.is_symlink():
                    unconfirmed.append(f"{entry['path']}（無法確認是本次建立，保留）")
                    continue
                info = {"size": entry.get("size"), "hashes": entry}
                if find_mismatch(path, info, path.name):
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

        from . import launcher_manager  # 延後匯入：launcher_manager 也使用本模組

        for entry in self.data.get("replaced", []):
            try:
                path = safe_join(self.root, entry["path"])
                backup = safe_join(self.root, entry["backup"])
                current = _read(path)
                if current == backup.read_bytes():
                    continue
                if current is None or _sha1(current) != entry["sha1"]:
                    if not entry.get("written"):
                        continue  # 本次沒寫過它，現有內容是別人的，不動
                    kept.append(f"{entry['path']}（已被其他程式修改，原內容在 {entry['backup']}）")
                    continue
                if entry["path"] in launcher_manager.PROFILE_FILES and (
                    launcher_manager.launcher_running()
                ):
                    kept.append(f"{entry['path']}（Launcher 正在執行，未還原；關閉後再執行 rollback）")
                    continue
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
        for path, data in reversed(found):
            count, problems = Transaction(root, path, data).rollback()
            removed += count
            kept += problems
    return len(found), removed, kept
