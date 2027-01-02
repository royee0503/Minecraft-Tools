"""
雙擊安裝的輔助程式，由 install.cmd 呼叫。

第一階段（系統 Python）：建立或沿用 .venv、安裝依賴，再用 .venv 執行第二階段。
第二階段（--run）：詢問版本、預覽、取得同意，呼叫既有的 mctools install。
安裝、回滾、鎖定與復原確認都沿用既有程式，這裡不重寫。
"""

from __future__ import annotations

import functools
import os
import re
import signal
import subprocess
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MINIMUM = (3, 9)
CANCEL = ("q", "quit", "exit")

VERSION_CHECK = f"import sys; sys.exit(0 if sys.version_info >= {MINIMUM} else 1)"
# 依賴齊全，且 minecraft_tools 指向「這個」資料夾（搬移資料夾後舊的指向會失效）。
DEPENDENCY_CHECK = (
    "import pathlib, sys, requests, minecraft_tools; "
    "found = pathlib.Path(minecraft_tools.__file__).resolve(); "
    "sys.exit(0 if pathlib.Path(sys.argv[1]).resolve() in found.parents else 1)"
)


class Stop(Exception):
    """停止安裝，訊息直接顯示給使用者。"""


def venv_python(root: Path) -> Path:
    if sys.platform == "win32":
        return root / ".venv" / "Scripts" / "python.exe"
    return root / ".venv" / "bin" / "python"


def _succeeds(command: list[str], root: Path) -> bool:
    try:
        return subprocess.run(command, check=False, cwd=str(root), capture_output=True).returncode == 0
    except OSError:
        return False


def prepare(root: Path) -> Path:
    """回傳可用的 .venv Python。任何一步失敗就丟出 Stop，不略過。"""
    if not (root / "pyproject.toml").is_file():
        raise Stop("找不到專案檔案。請保留完整的專案資料夾，不要只複製 start 資料夾。")

    python = venv_python(root)
    if not (root / ".venv").exists():
        print("第一次執行：建立虛擬環境 .venv（不影響系統的 Python）…", flush=True)
        create = [sys.executable, "-m", "venv", str(root / ".venv")]
        if subprocess.run(create, check=False).returncode:
            raise Stop("建立 .venv 失敗。")

    if not _succeeds([str(python), "-c", VERSION_CHECK], root):
        raise Stop(
            f"現有的虛擬環境無法使用（損壞，或 Python 版本低於 3.9）：{root / '.venv'}\n"
            "本工具不會自動刪除它。請自行刪除 .venv 資料夾後再執行一次。"
        )

    check = [str(python), "-c", DEPENDENCY_CHECK, str(root / "src")]
    if not _succeeds(check, root):
        print("安裝必要的套件（需要網路）…", flush=True)
        # 在專案目錄用 "."，路徑含特殊字元時 pip 不會誤判。
        pip = [str(python), "-m", "pip", "install", "--disable-pip-version-check", "-e", "."]
        if subprocess.run(pip, check=False, cwd=str(root)).returncode or not _succeeds(check, root):
            raise Stop("套件安裝失敗。請檢查網路後再執行一次；仍失敗時刪除 .venv 資料夾重試。")
    return python


def wait_for(command: list[str]) -> int:
    """
    等子程序結束。Ctrl+C 由子程序處理（它要做回滾），這裡只能繼續等，
    不可以用 subprocess.run：它會在中斷時強制結束子程序。
    """
    process = subprocess.Popen(command)
    # 啟動之後才忽略，子程序仍收得到 Ctrl+C。
    previous = signal.signal(signal.SIGINT, signal.SIG_IGN)
    try:
        while True:
            try:
                return process.wait()
            except KeyboardInterrupt:
                continue
    finally:
        signal.signal(signal.SIGINT, previous)


def _ask(prompt: str) -> str | None:
    try:
        return unicodedata.normalize("NFKC", input(prompt)).strip()
    except EOFError:
        print()
        return None


def ask_version(validate) -> str | None:
    """詢問到版本存在為止。回傳 None 代表取消。"""
    from minecraft_tools.core.exceptions import InstallError

    while True:
        version = _ask("請輸入 Minecraft 版本（例如 26.4.1，輸入 Q 取消）：")
        if version is None or version.lower() in CANCEL:
            return None
        # 第一個字必須是英數字，輸入內容不會被當成指令選項。
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+ -]*", version):
            print("  版本格式不正確，請重新輸入。")
            continue
        try:
            validate(version)
        except InstallError as exc:  # 查無版本或暫時連不上：顯示原因後可重試或取消
            print(f"  {exc}")
            continue
        return version


def launcher_file_args(game_dir: Path, names: tuple[str, ...]) -> list[str] | None:
    """兩種 Launcher 設定檔都存在時請使用者選一個。回傳 None 代表取消。"""
    found = [name for name in names if (game_dir / name).is_file()]
    if len(found) < 2:
        return []
    print("偵測到兩種 Launcher 設定檔，請選擇你平常使用的 Launcher：")
    print("  1. 從 minecraft.net 下載的版本")
    print("  2. Microsoft Store 版本")
    while True:
        choice = _ask("輸入 1 或 2（Q 取消）：")
        if choice is None or choice.lower() in CANCEL:
            return None
        if choice in ("1", "2"):
            return ["--launcher-file", names[int(choice) - 1]]


def run(game_dir: Path | None = None) -> int:
    from minecraft_tools.cli import install, recovery_prompt
    from minecraft_tools.providers import mojang
    from minecraft_tools.services import launcher_manager, recovery, version_manager

    if game_dir is None:
        appdata = os.environ.get("APPDATA")
        game_dir = Path(appdata) / ".minecraft" if appdata else None
    if game_dir is None or not any(
        (game_dir / name).is_file() for name in launcher_manager.PROFILE_FILES
    ):
        raise Stop("找不到官方 Minecraft Launcher 的設定。請先安裝 Launcher、登入並開啟一次。")

    print("將安裝 Minecraft、Fabric Loader、Fabric API，並在官方 Launcher 新增獨立的安裝設定。")
    print(f"安裝位置：{game_dir}")
    print("開始前請先關閉官方 Launcher。\n")

    # 復原同意和安裝同意分開問：先處理上次未完成的安裝。
    confirm = functools.partial(
        recovery_prompt.confirm_recovery, ask=recovery_prompt.ask_with_menu,
    )
    if not confirm(game_dir, recovery.preview, recovery.recover):
        return 1

    session = version_manager.new_session()
    version = ask_version(lambda value: mojang.find_version(session, value))
    extra = None if version is None else launcher_file_args(game_dir, launcher_manager.PROFILE_FILES)
    if extra is None:
        print("已取消，未安裝任何檔案。")
        return 0

    command = [
        "install", version, "--loader", "fabric", "--add-profile", "--dir", str(game_dir), *extra,
    ]
    print("\n── 安裝預覽（尚未寫入任何檔案）──", flush=True)
    code = install.main([*command, "--dry-run"])
    if code:
        raise Stop("預覽沒有通過，未安裝。請依上面的訊息排除問題後再執行一次。")

    if not recovery_prompt.is_interactive():
        print("目前不是互動式終端機，無法取得同意；未安裝任何檔案。")
        return 1
    answer = _ask("\n要依照上面的內容開始安裝嗎？輸入 Y 開始，直接按 Enter 取消 [y/N]: ")
    if answer is None or answer.lower() != "y":
        print("已取消，未安裝任何檔案。")
        return 0

    code = install.main(command, confirm=confirm)
    if code == 0:
        print("\n[完成] 請開啟官方 Launcher，選擇名稱以 mctools 開頭的安裝設定後開始遊戲。")
    else:
        print(f"\n[未完成] 安裝沒有成功（結束碼 {code}）。排除上面的問題後再執行一次即可。")
    return code


def main(argv: list[str]) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    try:
        if argv == ["--run"]:
            return run()
        python = prepare(ROOT)
        return wait_for([str(python), str(Path(__file__).resolve()), "--run"])
    except Stop as exc:
        print(f"\n[停止] {exc}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"\n[停止] {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\n已取消。")
        return 130


if __name__ == "__main__":
    if sys.version_info < MINIMUM:
        raise SystemExit("需要 Python 3.9 以上。 / Python 3.9 or newer is required.")
    raise SystemExit(main(sys.argv[1:]))
