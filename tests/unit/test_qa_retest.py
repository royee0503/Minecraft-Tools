"""P0-10 複測：針對 D1–D7 修正的獨立驗證與回歸檢查（見 docs/QA_Report.md）。"""

from __future__ import annotations

import json

import pytest
from fixtures.mojang import FakeMojang

from minecraft_tools.core.exceptions import DownloadError
from minecraft_tools.services import install_transaction as tx
from minecraft_tools.services import version_manager as vm

TARGET = ("windows", "x86_64", "10.0")
CLIENT = "https://example.invalid/client"


def plan_for(server, version="1.0"):
    return vm.build_plan(server, version, TARGET)


def do_install(plan, root, server, **kwargs):
    return vm.install(plan, root, session_factory=lambda: server, **kwargs)


def partial_install(root, version="1.0"):
    server = FakeMojang(version)
    plan = plan_for(server, version)
    del server.files[CLIENT]
    with pytest.raises(DownloadError):
        do_install(plan, root, server, keep_partial=True)
    return plan


def test_rollback_after_success_keeps_shared_files_and_removes_the_rest(tmp_path):
    old = partial_install(tmp_path)
    other = FakeMojang("2.0", library_path="b/other.jar")
    new = plan_for(other, "2.0")
    do_install(new, tmp_path, other)

    tx.rollback_pending(tmp_path)

    for item in new.tasks + new.final:
        assert (tmp_path / item.path).is_file(), f"回滾刪掉了 2.0 用到的 {item.path}"
    assert not (tmp_path / "libraries/a/lib.jar").exists()
    assert old.version == "1.0"


def test_torn_published_line_does_not_break_rollback(tmp_path):
    partial_install(tmp_path)
    log = next((tmp_path / ".mctools/transactions").glob("*.published"))
    log.write_text(log.read_text(encoding="utf-8") + '"libraries/a/l', encoding="utf-8")

    _, removed, kept = tx.rollback_pending(tmp_path)

    assert removed and not kept
    assert not (tmp_path / "libraries/a/lib.jar").exists()


def test_every_downloaded_file_is_logged(tmp_path):
    plan = partial_install(tmp_path)
    log = next((tmp_path / ".mctools/transactions").glob("*.published"))
    logged = {json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()}
    on_disk = {
        p.relative_to(tmp_path).as_posix()
        for p in tmp_path.rglob("*") if p.is_file() and ".mctools" not in p.parts
    }
    assert on_disk and on_disk <= logged, on_disk - logged
    assert plan.final[0].path not in logged
