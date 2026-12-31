"""Vanilla Tweaks 材質包下載器入口。程式本體在 src/minecraft_tools/。

材質包清單在 src/minecraft_tools/services/resourcepack_manager.py。
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))  # 不需先安裝本專案即可執行

from minecraft_tools.cli.resourcepacks import main

if __name__ == "__main__":
    exit_code = main()

    # 在 Jupyter Notebook 中執行時不呼叫 SystemExit，
    # 避免多出一段例外訊息。
    if "ipykernel" not in sys.modules:
        raise SystemExit(exit_code)
