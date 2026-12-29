"""Minecraft 模組下載器入口。程式本體在 src/minecraft_tools/。"""

import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR / "src"))  # 不需先安裝本專案即可執行

from minecraft_tools.cli.mods import main

if __name__ == "__main__":
    # mods.json 放在本檔案所在的資料夾。
    raise SystemExit(main(BASE_DIR / "mods.json"))
