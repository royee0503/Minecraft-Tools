"""mctools 指令：安裝官方 Minecraft 遊戲檔案。"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

from ..core.exceptions import DownloadError, InstallError
from ..services import install_transaction, loader_manager, mod_manager, version_manager


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="mctools", description="非官方 Minecraft 環境工具")
    commands = parser.add_subparsers(dest="command", required=True)
    install = commands.add_parser("install", help="下載指定版本的官方遊戲檔案")
    install.add_argument("version", help="Minecraft 版本，例如 26.4.1")
    install.add_argument("--loader", choices=["fabric"], help="同時安裝模組載入器")
    install.add_argument("--loader-version", help="指定 Loader 版本（預設最新穩定版）")
    install.add_argument(
        "--no-fabric-api", action="store_true", help="只裝 Loader，不下載 Fabric API",
    )
    install.add_argument(
        "--keep-partial", action="store_true", help="失敗時保留已下載的檔案以便接續",
    )
    install.add_argument("--dir", required=True, type=Path, help="目標目錄（必填）")
    install.add_argument("--dry-run", action="store_true", help="只列出計畫，不寫入任何檔案")
    rollback = commands.add_parser("rollback", help="清除未完成安裝所新增的檔案")
    rollback.add_argument("--dir", required=True, type=Path, help="安裝時使用的目標目錄")
    return parser


def run_rollback(root: Path) -> int:
    if not (root / install_transaction.STATE_DIR).is_dir():
        print("沒有未完成的安裝。")
        return 0
    count, removed, kept = install_transaction.rollback_pending(root)
    if not count:
        print("沒有未完成的安裝。")
        return 0
    print(f"已回滾 {count} 個未完成的安裝，移除 {removed} 個檔案。")
    for item in kept:
        print(f"未能回滾：{item}")
    return 1 if kept else 0


def _progress(done: int, total: int) -> None:
    if done % 500 == 0 or done == total:
        print(f"  已下載 {done} / {total}")


def run(args: argparse.Namespace) -> int:
    root = args.dir.expanduser()
    if args.command == "rollback":
        return run_rollback(root)
    session = version_manager.new_session()
    plan = version_manager.build_plan(session, args.version)
    if args.loader:
        plan = loader_manager.add_fabric(session, plan, args.loader_version)
        if not args.no_fabric_api:
            plan = mod_manager.add_fabric_api(plan)
    missing, conflicts = version_manager.inspect(plan, root)

    counts = Counter(item.kind for item in plan.tasks + plan.final + plan.documents)
    print(f"Minecraft {plan.version} → {root}")
    if plan.loader_version:
        print(f"Fabric Loader {plan.loader_version}")
    for key, filename in plan.records.items():
        print(f"模組：{filename}（{key}）")
    print("檔案：" + "、".join(f"{kind} {count}" for kind, count in sorted(counts.items())))
    size = sum(task.size or 0 for task in missing)
    print(f"需下載：{len(missing)} 個，約 {size / 1_000_000:,.1f} MB")
    if plan.java_major:
        print(f"需要 Java {plan.java_major}（由官方 Launcher 管理）")

    extra = mod_manager.extra_jars(plan, root)
    if extra:
        print(f"提醒：{plan.mods_dir} 另有 {len(extra)} 個 jar：{'、'.join(extra[:10])}")

    if args.dry_run:
        if conflicts:
            print(f"注意：{len(conflicts)} 個衝突，實際安裝會停止。")
            for path in conflicts[:10]:
                print(f"  - {path}")
        print("（dry-run：未寫入任何檔案）")
        return 1 if conflicts else 0

    if install_transaction.pending(root):
        print("注意：有先前未完成的安裝。本次成功後會併入；要清除請用 mctools rollback。")
    count = version_manager.install(
        plan, root, _progress, keep_partial=args.keep_partial, notify=print,
    )
    print(f"完成：新增 {count} 個檔案，下載內容皆通過雜湊驗證。")
    if plan.loader_version:
        print("注意：尚未新增官方 Launcher 的安裝設定。")
        if plan.mods_dir:
            print(f"模組位置：{root / plan.mods_dir}")
    return 0


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        # 模組名稱可能含終端機編碼不支援的字元（例如 emoji）。
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    parser = build_parser()
    args = parser.parse_args(argv)
    if getattr(args, "loader_version", None) and not args.loader:
        parser.error("--loader-version 需要搭配 --loader fabric")
    try:
        return run(args)
    except (InstallError, DownloadError, OSError) as exc:
        print(f"\n程式停止：{exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\n已取消。")
        return 130
