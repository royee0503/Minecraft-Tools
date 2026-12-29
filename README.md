# Minecraft Tools

[繁體中文](README.md) | [English](README_EN.md)

---

### 功能

本專案包含兩支獨立的下載器，以及開發中的安裝指令 `mctools`（見下方）：

- **模組下載器**：依照 `mods.json` 中定義的模組清單，從 Modrinth 下載指定 Minecraft 版本的模組。
- **材質包下載器**：從 Vanilla Tweaks 產生並下載指定 Minecraft 版本的材質包，材質包組合與 TaurusTweaks 相同，並依版本自動選用對應的清單（26.x 以後、1.21 及更舊）。

### 環境需求與執行方式

- Python 3.9 以上
- 使用 Python 內建的 `venv` 建立獨立虛擬環境。

### 建立虛擬環境（Windows PowerShell）

#### 1. 進入專案資料夾
```powershell
cd .\Minecraft-Tools
```

#### 2. 建立獨立虛擬環境
```powershell
python -m venv .venv
```

這會在專案內建立 `.venv` 資料夾：
```text
Minecraft-Tools/
├── .venv/
├── modrinth_downloader.py
├── vanillatweaks_downloader.py
└── ...
```

#### 3. 啟用虛擬環境
```powershell
.\.venv\Scripts\Activate.ps1
```

成功後，PowerShell 提示字元前方會出現 `(.venv)`，例如：
```text
(.venv) PS C:\Users\<使用者名稱>\Minecraft-Tools>
```

#### 4. 確認 Python 使用的是虛擬環境
```powershell
python --version
where.exe python
```

`where.exe python` 顯示的第一個 Python 路徑應位於專案的 `.venv\Scripts\` 資料夾內。

#### 5. 安裝專案依賴
```powershell
python -m pip install requests
# 要使用 mctools 指令時改用：python -m pip install -e .
```

#### 6. 執行程式
```powershell
python modrinth_downloader.py
python vanillatweaks_downloader.py
```

離開虛擬環境可輸入 `deactivate`。下次重新開啟終端機時，進入專案資料夾並再次執行啟用指令即可。
執行後依照畫面提示輸入 Minecraft 版本即可。兩支程式都可以隨時取消：模組下載器輸入 `q` 或按 Ctrl+C；材質包下載器按 Q（Windows 終端機會立刻取消，其他環境請輸入 `q` 再按 Enter）。

### 下載官方遊戲檔案（開發中）

`mctools install` 會從 Mojang 官方來源下載指定版本的 client、libraries 與 assets。加上 `--loader fabric` 會一併安裝 Fabric Loader 與相容的 Fabric API（不要 Fabric API 時加 `--no-fabric-api`）。加上 `--add-profile` 會在官方 Launcher 新增一個安裝設定。

#### 安裝方式（裝進官方 Launcher）

需要 Windows、Python 3.9 以上，以及官方 Minecraft Launcher（至少開啟並登入過一次）。以下指令在 PowerShell 執行。

**1. 取得程式並安裝 `mctools`**（只需做一次）

```powershell
git clone https://github.com/royee0503/Minecraft-Tools.git
cd .\Minecraft-Tools
python -m venv .venv
.\.venv\Scripts\python -m pip install -e .
```

**2. 完全關閉 Minecraft Launcher，先預覽**

把 `26.4.1` 換成你要的 Minecraft 版本。

```powershell
.\.venv\Scripts\mctools install 26.4.1 --loader fabric --add-profile --dir "$env:APPDATA\.minecraft" --dry-run
```

預覽不會寫入任何檔案。最後顯示「（dry-run：未寫入任何檔案）」且沒有「衝突」或「程式停止」，再繼續下一步。

**3. 實際安裝**（和上一步相同，拿掉 `--dry-run`）

```powershell
.\.venv\Scripts\mctools install 26.4.1 --loader fabric --add-profile --dir "$env:APPDATA\.minecraft"
```

**4. 開遊戲**

開啟 Launcher，選名稱以 `mctools` 開頭的設定（例如 `mctools fabric-loader-0.20.1-26.4.1`）後按開始。這個設定使用獨立資料夾，看不到原本的存檔是正常的。要加模組時，放進 `.minecraft\instances\<版本設定>\mods\`。

#### 其他用法

```powershell
# 只下載到指定資料夾，不動 Launcher
.\.venv\Scripts\mctools install 26.4.1 --loader fabric --dir D:\mc-test

# 不安裝 Fabric（原版）
.\.venv\Scripts\mctools install 26.4.1 --dir D:\mc-test

# 清除未完成的安裝
.\.venv\Scripts\mctools rollback --dir D:\mc-test
```

#### 說明

- `--dir` 為必填。建議使用獨立的測試目錄。
- Fabric Loader 預設取最新穩定版，可用 `--loader-version` 指定。
- 遊戲檔案與函式庫驗證 SHA-1，模組驗證 SHA-512/SHA-1（部分 Fabric 函式庫的雜湊取自同一伺服器，只能防傳輸損毀）。Fabric 版本設定檔沒有官方雜湊，僅經 HTTPS 取得並檢查版本欄位。既有檔案內容不符時會停止，不覆蓋也不刪除。
- 中途失敗或按 Ctrl+C 時，會移除本次新增的檔案（原有檔案、以及其他程式放入的檔案不動）。想保留已下載的部分以便接續，加上 `--keep-partial`。
- 程式被強制終止時，用 `mctools rollback --dir <dir>` 清除未完成的安裝。修正前的開發版（`879e3a1` 以前）留下的未完成安裝不支援清除，檔案會保留。若提示目錄使用中，確認沒有其他 mctools 在執行後，刪除 `<dir>\.mctools\lock`。
- 更新 `installed.json` 前會先備份到 `<dir>\.mctools\backups\`。
- 模組放在 `<dir>\instances\<版本設定>\mods\`，各版本互不混用。
- 只選正式版且相容指定版本的 Fabric API。出新版後重跑會停止並請你手動移除舊 jar，避免兩個版本並存。先前未完成安裝留下的舊版 jar 也會讓安裝停止，先執行 `mctools rollback`。
- 下載 Fabric API 後會檢查它要求的 Loader 版本，不符就停止。請改用較新的 `--loader-version` 或加 `--no-fabric-api`。`--dry-run` 不下載，因此只能檢查已存在的 jar。
- 所有下載僅接受 HTTPS。
- `--add-profile` 只新增一筆設定，不改動既有 profile，寫入前備份到 `<dir>\.mctools\backups\`。Launcher 開啟中或設定檔損壞時不寫入。
- 新設定使用獨立資料夾 `<dir>\instances\<版本設定>\`，原有的存檔、模組與遊戲設定不會出現在裡面。
- 不需要時，在 Launcher 的「安裝」頁面刪除該設定即可。

### 安全原則

- 兩支下載器絕不覆蓋或刪除你下載過的模組與材質包（只會清除自己產生的 `.part` 暫存檔）。模組下載器會更新自己的 `installed.json` 與 `download_report.json`。
- 模組下載器：下載後會驗證檔案大小與雜湊值（hash，優先用 SHA-512，沒有時用 SHA-1）。沒有雜湊值的檔案不會下載，驗證失敗的檔案不會保留。同名檔案已存在時會先驗證大小與雜湊：相符才略過，不符會回報錯誤，但不覆蓋也不刪除。下載遇到逾時、連線中斷、伺服器錯誤或 429 時最多嘗試 3 次。模組出新版時，若舊版 jar 仍在資料夾中，只會提醒你手動移除，不會自動刪除。
- 材質包下載器：先下載成暫存檔，確認是有效的 ZIP 才存成正式檔案；檔名重複時會自動加上 (1)、(2)。下載完成後會讀取 ZIP 內的 `Selected Packs.txt`，檢查送出的材質包是否都有打包進去。

### 程式結構

```text
modrinth_downloader.py        模組下載器入口
vanillatweaks_downloader.py   材質包下載器入口
src/minecraft_tools/
├── cli/             互動介面與畫面輸出
├── core/            設定檔讀取、錯誤類別
├── services/        模組下載流程、installed.json、材質包清單與版本對應
├── providers/       Modrinth API、Vanilla Tweaks 網站
├── infrastructure/  下載、雜湊驗證、檔案路徑
└── models/          資料結構
tests/               單元與整合測試（不連網路）
```

安全問題回報見 [SECURITY.md](SECURITY.md)，參與開發見 [CONTRIBUTING.md](CONTRIBUTING.md)。

執行測試：`python -m pip install -e ".[dev]"` 後執行 `python -m pytest`。

### 檔案說明

#### `modrinth_downloader.py` - Minecraft 模組下載器（Modrinth）

自動模組下載器的主程式，不需要修改程式本身，只要編輯 `mods.json`。

- 執行時會詢問目標 Minecraft 版本，並用 Modrinth 的版本清單檢查輸入是否正確。
- 依照 `mods.json` 的 Loader 與版本類型，為每個模組挑選最新的合適版本。找不到時會說明原因（例如模組尚未更新、沒有該 Loader 的版本、只有 beta 版），這不算錯誤，之後可以再執行一次。
- 檔案下載到 `<repository_dir>/<Minecraft 版本>/`。
- `installed.json` 記錄每個模組目前下載的檔名，用來偵測舊版 jar；`download_report.json` 是這次執行的完整報告。
- 模組若有必要依賴，只會提醒你另行確認，不會自動下載。

#### `mods.json`

你可以編輯這個檔案，指定要自動下載哪些模組。範例：

```json
{
  "repository_dir": "~/Downloads/Minecraft Mod Repository",
  "loaders": ["fabric"],
  "version_types": ["release"],
  "mods": [
    { "name": "Apple Skin", "project": "appleskin" },
    { "name": "Architectury", "project": "architectury-api" }
  ]
}
```

模組的必要依賴不會自動下載，所以像 Fabric API、Architectury、Cloth Config 這類前置模組，也要一起列進清單（如上面的範例）。

- `mods`（必填）：模組清單。`project` 填 Modrinth 的專案代稱（slug）或專案 ID；`name` 是選填的顯示名稱。
- `loaders`（選填，預設 `["fabric"]`）：要下載哪些 Loader 的版本。
- `version_types`（選填，預設 `["release"]`）：接受的版本類型，可填 `release`、`beta`、`alpha`。
- `repository_dir`（選填，預設 `~/Documents/Minecraft Mod Repository`）：下載位置，底下會依 Minecraft 版本建立資料夾。

#### `vanillatweaks_downloader.py` - Minecraft 材質包下載器（Vanilla Tweaks）

自動下載材質包的主程式，會向 Vanilla Tweaks 網站產生並下載指定的材質包。

- 啟動時會從網站讀取目前有的版本並列出來，網站新增版本不用改程式。
- 輸入版本：不輸入、直接按 Enter 就是最新版本；按 Q 取消。格式不對或網站沒有的版本會請你重新輸入。
- 小版本會自動歸到大版本：1.21.1 ～ 1.21.11 都使用 1.21，26.3.1 使用 26.3。
- 依版本自動選用材質包清單：26.x 以後使用 `PACKS_26_3`（125 個），1.21 及更舊使用 `PACKS_1_21_11`（122 個）。兩份清單分別取自 TaurusTweaks 26.3 與 1.21.11 材質包 ZIP 內的 `Selected Packs.txt`。
- 某個版本網站還沒有的材質包會列為「尚未更新」，不算錯誤。
- 檔案儲存為 `~/Downloads/VanillaTweaks_MC<輸入的版本>.zip`。
- 想增減材質包，直接修改 `src/minecraft_tools/services/resourcepack_manager.py` 中的清單即可（名稱要用網站內部名稱，例如 `NoFog`）。

### 注意事項

- 這是個人的非官方工具，與 Modrinth、Vanilla Tweaks 沒有任何隸屬關係。
- 材質包下載器是模擬瀏覽器操作 Vanilla Tweaks 網站，網站改版時可能無法使用。請勿用迴圈或排程反覆下載，以免造成網站負擔。
- 下載到的是 Vanilla Tweaks 網站產生的 ZIP，材質包組合相同，但不包含 TaurusTweaks 作者自訂的名稱與圖示。

---

## 授權條款

本專案由作者自行撰寫的程式碼及相關文件，採用 **GNU General Public License v3.0 only（GPL-3.0-only）** 授權。完整授權條款請參閱專案根目錄中的 [LICENSE](LICENSE)。

你可以使用、研究、修改及散布本專案；若散布本專案或其衍生作品，必須遵守 GPL-3.0-only 的條款，包括提供相應原始碼，並依照相同授權條款散布受 GPL 規範的衍生作品。

### 第三方套件與外部內容

本專案不會將第三方套件、外部網站內容或其他作者的作品重新授權為 GPL-3.0-only。它們仍各自適用其原作者、維護者或來源所提供的授權條款及使用條款。

- **Python 套件及相依元件**：依各套件實際採用的授權條款。
- **Modrinth**：模組檔案及專案內容依各模組作者所指定的授權。
- **Vanilla Tweaks**：網站產生的材質包及相關素材依其原始授權與網站使用條款。
- **TaurusTweaks**：本專案參考其 ZIP 中的 `Selected Packs.txt` 整理材質包選擇清單；該清單及相關內容不因此被本專案重新授權。

散布本專案時，請另外確認實際隨附或下載的第三方元件、模組、材質包及資料之授權要求。
