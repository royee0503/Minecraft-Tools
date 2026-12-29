"""mctools 指令：安裝官方 Minecraft 遊戲檔案。"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

from ..core.exceptions import DownloadError, InstallError
from ..services import version_manager


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="mctools", description="非官方 Minecraft 環境工具")
    commands = parser.add_subparsers(dest="command", required=True)
    install = commands.add_parser("install", help="下載指定版本的官方遊戲檔案")
    install.add_argument("version", help="Minecraft 版本，例如 26.4.1")
    install.add_argument("--dir", required=True, type=Path, help="目標目錄（必填）")
    install.add_argument("--dry-run", action="store_true", help="只列出計畫，不寫入任何檔案")
    return parser


def _progress(done: int, total: int) -> None:
    if done % 500 == 0 or done == total:
        print(f"  已下載 {done} / {total}")


def run(args: argparse.Namespace) -> int:
    root = args.dir.expanduser()
    session = version_manager.new_session()
    plan = version_manager.build_plan(session, args.version)
    missing, conflicts = version_manager.inspect(plan, root)

    counts = Counter(task.kind for task in plan.tasks + plan.final)
    print(f"Minecraft {plan.version} → {root}")
    print("檔案：" + "、".join(f"{kind} {count}" for kind, count in sorted(counts.items())))
    size = sum(task.size or 0 for task in missing)
    print(f"需下載：{len(missing)} 個，約 {size / 1_000_000:,.1f} MB")
    if plan.java_major:
        print(f"需要 Java {plan.java_major}（由官方 Launcher 管理）")

    if args.dry_run:
        if conflicts:
            print(f"注意：{len(conflicts)} 個既有檔案內容不符，實際安裝會停止。")
            for path in conflicts[:10]:
                print(f"  - {path}")
        print("（dry-run：未寫入任何檔案）")
        return 1 if conflicts else 0

    count = version_manager.install(plan, root, _progress)
    print(f"完成：下載 {count} 個檔案，全部通過雜湊驗證。")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return run(args)
    except (InstallError, DownloadError, OSError) as exc:
        print(f"\n程式停止：{exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\n已取消。")
        return 130
