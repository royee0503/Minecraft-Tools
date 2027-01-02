# Minecraft 自動化程式

[繁體中文](README.md) | [English](README_EN.md)

---

本專案是一套開源的 Minecraft Java Edition 自動化下載與安裝工具，提供傳統互動式下載及懶人包安裝兩種方式，讓不同程度的玩家依照自己的需求使用。

**不需要另外安裝第三方啟動器，使用 Minecraft 官方啟動器即可，也不需將 Microsoft 帳號交給本工具。**

本專案為個人開源 Side Project，非 Minecraft 官方產品。

> **目前狀態：P1-A 開發測試版**
>
> 懶人包安裝的基礎功能（P0）已併入 `main` 分支。雙擊安裝入口 `start\install.cmd`、輸入防呆與中斷復原（P1-A）目前只在 `feature/P1-work` 分支，**尚未完成驗收、尚未併入 `main`**，也沒有正式 Release。已知問題與未驗證範圍見[已知限制](#已知限制)。模組清單自動部署（P1-B）尚未實作。

## 功能與使用方式

### 第一種：傳統互動式下載

適合熟悉 Minecraft 模組安裝、希望自行管理遊戲環境的玩家。

- 依畫面提示選擇 Minecraft 版本。
- 依照 `mods.json` 中定義的模組清單，從 Modrinth 下載相容模組。
- 可自訂模組清單及下載位置。
- 下載完成後，由使用者自行安裝 Fabric Loader、所需的前置 API 與模組。

### 第二種：懶人包安裝（P1-A 開發測試版）

適合不熟悉 Minecraft 模組安裝，或希望快速建立獨立遊戲環境的玩家。

- 自動下載指定 Minecraft 版本。
- 自動安裝 Fabric Loader。
- 自動下載相容的 Fabric API。
- 可自動建立 Minecraft 官方啟動器的安裝設定。
- 建立獨立遊戲環境。
- 支援安裝預覽、檔案驗證、安裝失敗回滾及中斷後復原。
- Windows 可雙擊 `start\install.cmd` 安裝（推薦）。

目前的懶人包安裝僅負責建立基礎遊戲環境，尚未整合 `mods.json` 的一般模組自動部署。其他模組仍須自行安裝；完整模組部署列入 P1-B 開發規劃。

### 獨立材質包下載器

- 從 Vanilla Tweaks 產生並下載指定 Minecraft 版本的材質包。
- 材質包組合與 TaurusTweaks 相同，並依版本自動選用對應的清單（26.x 以後、1.21 及更舊）。
- 可獨立使用，不必執行懶人包安裝指令。

### 功能比較

| 功能 | 傳統互動式下載 | 懶人包安裝 |
| --- | --- | --- |
| 選擇 Minecraft 版本 | 支援 | 支援 |
| 依 `mods.json` 下載模組 | 支援 | P1 規劃 |
| 自動安裝 Minecraft | — | 支援 |
| 自動安裝 Fabric Loader | — | 支援 |
| 自動安裝 Fabric API | — | 支援（可停用） |
| 自動解析必要模組依賴 | — | P1 規劃 |
| 建立官方啟動器設定 | — | 支援（選用） |
| 建立獨立遊戲環境 | — | 支援（新增啟動器設定時） |
| 安裝失敗回滾 | — | 支援 |
| 一般模組需要自行安裝 | 是 | 目前仍需要 |

## 環境需求

- Python 3.9 以上。
- 使用 Python 內建的 `venv` 建立獨立虛擬環境。
- 網路連線。
- 懶人包安裝（`mctools install`）的目標目錄須位於支援硬連結的檔案系統（例如 NTFS），且有建立硬連結的權限。exFAT、FAT32 不支援。
- 如使用下方 `git clone` 指令，需先安裝 Git。
- 懶人包安裝至官方啟動器的教學以 Windows PowerShell 為主，需已安裝 Minecraft 官方啟動器，且至少開啟並登入過一次。

## 第一種：傳統互動式下載教學（Windows PowerShell）

### 1. 取得程式並進入專案資料夾

若尚未取得程式：

```powershell
git clone https://github.com/royee0503/Minecraft-Tools.git
cd .\Minecraft-Tools
```

若已下載專案，只需進入專案資料夾即可。

### 2. 建立獨立虛擬環境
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

### 3. 啟用虛擬環境
```powershell
.\.venv\Scripts\Activate.ps1
```

成功後，PowerShell 提示字元前方會出現 `(.venv)`，例如：
```text
(.venv) PS C:\Users\<使用者名稱>\Minecraft-Tools>
```

### 4. 確認 Python 使用的是虛擬環境
```powershell
python --version
where.exe python
```

`where.exe python` 顯示的第一個 Python 路徑應位於專案的 `.venv\Scripts\` 資料夾內。

### 5. 安裝專案依賴
```powershell
python -m pip install requests
# 要使用 mctools 指令時改用：python -m pip install -e .
```

### 6. 執行程式

依需求選擇其中一支下載器執行：

```powershell
# 模組下載器
python modrinth_downloader.py

# 材質包下載器
python vanillatweaks_downloader.py
```

離開虛擬環境可輸入 `deactivate`。下次重新開啟終端機時，進入專案資料夾並再次執行啟用指令即可。
執行後依照畫面提示輸入 Minecraft 版本即可。兩支程式都可以隨時取消：模組下載器輸入 `q` 或按 Ctrl+C；材質包下載器按 Q（Windows 終端機會立刻取消，其他環境請輸入 `q` 再按 Enter）。

## 第二種：懶人包安裝（P1-A 開發測試版）

### 推薦方式：Windows 雙擊安裝（不用打指令）

取得程式時請選 `feature/P1-work` 分支（`git clone -b feature/P1-work …`，或在 GitHub 切到該分支後下載 ZIP 並完整解壓縮）。

1. 安裝 [Python](https://www.python.org/downloads/) 3.9 以上（安裝時勾選「Add python.exe to PATH」）。
2. 開啟過一次 Minecraft 官方啟動器並登入，然後**關閉它**。
3. 取得完整的專案資料夾，雙擊 `start\install.cmd`。
4. 輸入 Minecraft 版本（例如 `26.4.1`，`Q` 取消）。
5. 看過安裝預覽後，輸入 `Y` 才會開始安裝；直接按 Enter 是取消。

第一次執行會在專案資料夾建立 `.venv` 並下載必要套件（需要網路）；之後直接沿用。安裝內容是 Minecraft、Fabric Loader、Fabric API，寫入 `%APPDATA%\.minecraft`，並在官方啟動器新增一個使用獨立資料夾的安裝設定。預覽沒通過就不會安裝。

**中斷與復原**

- 安裝中按 Ctrl+C：移除本次新增的檔案，視窗停住讓你看結果。清理期間再按 Ctrl+C 不會打斷清理。
- 直接關閉視窗或當機：再雙擊一次。程式會先顯示上次留下的檔案數量：
  - `Y`：安全清除。完成後再輸入版本、看預覽，**另外**輸入 `y` 才會安裝。
  - `D`：列出完整清單，不變更任何檔案。
  - `N` 或直接按 Enter：取消，不變更任何檔案。
- 不需要手動刪除鎖檔，其他訊息見[鎖檔與復原](#鎖檔與復原)。

### 進階使用：PowerShell 指令

需要指定其他目錄、版本細節或不裝 Fabric 時，使用下面的指令方式。

### 測試版使用提醒

- 建議先備份重要的 Minecraft 存檔，並優先使用獨立測試目錄。
- 安裝前請完全關閉 Minecraft Launcher 與 Minecraft 遊戲。
- 正式安裝前請先使用 `--dry-run` 預覽；預覽不代表正式安裝必定成功。
- 新建立的遊戲環境採用獨立目錄，原有的世界、模組及遊戲設定不會自動同步。
- 目前仍為測試版，如遇到問題，歡迎透過 [GitHub Issues](https://github.com/royee0503/Minecraft-Tools/issues) 回報。

### 安裝功能說明

`mctools install` 會從 Mojang 官方來源下載指定版本的 client、libraries 與 assets。加上 `--loader fabric` 會一併安裝 Fabric Loader 與相容的 Fabric API（不要 Fabric API 時加 `--no-fabric-api`）。加上 `--add-profile` 會在官方 Launcher 新增一個安裝設定。

### 安裝至 Minecraft 官方啟動器

需要 Windows、Python 3.9 以上，以及官方 Minecraft Launcher（至少開啟並登入過一次）。以下指令在 PowerShell 執行。

**1. 取得程式並安裝 `mctools`**（只需做一次；若已完成第一種方式的下載與虛擬環境建立，可直接在專案目錄執行最後一行安裝指令）

```powershell
git clone https://github.com/royee0503/Minecraft-Tools.git
cd .\Minecraft-Tools
python -m venv .venv
.\.venv\Scripts\python -m pip install -e .
```

**2. 完全關閉 Minecraft Launcher 與遊戲，先預覽**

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

### 其他用法

```powershell
# 只下載到指定資料夾，不動 Launcher
.\.venv\Scripts\mctools install 26.4.1 --loader fabric --dir D:\mc-test

# 不安裝 Fabric（原版）
.\.venv\Scripts\mctools install 26.4.1 --dir D:\mc-test

# 清除未完成的安裝
.\.venv\Scripts\mctools rollback --dir D:\mc-test
```

### 安裝參數與安全機制

- `--dir` 為必填。建議使用獨立的測試目錄。
- 新增檔案時會先寫入同目錄的 `.pending` 暫存檔，再以硬連結建立正式檔案，讓回滾能確認檔案是本次安裝建立的。無法建立硬連結時，安裝會停止並回報錯誤。
- Fabric Loader 預設取最新穩定版，可用 `--loader-version` 指定。
- 遊戲檔案與函式庫驗證 SHA-1，模組驗證 SHA-512/SHA-1（部分 Fabric 函式庫的雜湊取自同一伺服器，只能防傳輸損毀）。Fabric 版本設定檔沒有官方雜湊，僅經 HTTPS 取得並檢查版本欄位。既有檔案內容不符時會停止，不覆蓋也不刪除。
- 中途失敗或按 Ctrl+C 時，會移除本次新增的檔案（原有檔案、以及其他程式放入的檔案不動）。想保留已下載的部分以便接續，加上 `--keep-partial`。
- 程式被強制終止時，重新執行同一個 `mctools install` 指令。程式會列出上次留下的檔案並詢問 `[Y/n]`；按 Enter 或 `Y` 就會清除並繼續安裝，不需要手動刪除鎖檔。按 `n` 不做任何變更。詳見下方[回滾未完成的安裝](#回滾未完成的安裝)。
- 更新 `installed.json` 前會先備份到 `<dir>\.mctools\backups\`。
- 模組放在 `<dir>\instances\<版本設定>\mods\`，各版本互不混用。
- 只選正式版且相容指定版本的 Fabric API。出新版後重跑會停止並請你手動移除舊 jar，避免兩個版本並存。先前未完成安裝留下的舊版 jar 也會讓安裝停止，先執行 `mctools rollback`。
- 下載 Fabric API 後會檢查它要求的 Loader 版本，不符就停止。請改用較新的 `--loader-version` 或加 `--no-fabric-api`。`--dry-run` 不下載，因此只能檢查已存在的 jar。
- 所有下載僅接受 HTTPS。
- `--add-profile` 只新增一筆設定，不改動既有 profile，寫入前備份到 `<dir>\.mctools\backups\`。Launcher 開啟中或設定檔損壞時不寫入。
- 新設定使用獨立資料夾 `<dir>\instances\<版本設定>\`，原有的存檔、模組與遊戲設定不會出現在裡面。
- 不需要該啟動設定時，在 Launcher 的「安裝」頁面刪除該設定即可。刪除設定不等同於清除已下載的遊戲檔案。

### 回滾未完成的安裝

安裝被強制終止（例如直接關閉終端機視窗）時，重新執行原本的安裝指令即可：

- 程式先列出待清除、待還原與保留不動的檔案，再詢問 `[Y/n]`。加上 `--dry-run` 只列出完整清單，不詢問也不變更。
- 同意後清除並確認結果，才繼續安裝；有檔案無法安全復原時會停止並列出。
- 非互動環境不視為同意。無法確認上一個程式是否已結束（例如舊版留下的鎖檔）時會停止。
- 用 `--keep-partial` 保留的部分下載，重跑時直接接續，不詢問。

只想清除、不繼續安裝時（包含不打算接續的 `--keep-partial`），用 `rollback`。`--dir` 要和安裝時相同；以下以 `D:\mc-test` 為例：

```powershell
.\.venv\Scripts\mctools rollback --dir D:\mc-test
```

- 成功時顯示「已回滾 N 個未完成的安裝，移除 M 個檔案。」；沒有可清除的項目時顯示「沒有未完成的安裝。」
- `rollback` 不會接手強制終止留下的鎖檔。這時請改為重新執行安裝指令並同意復原，見[鎖檔與復原](#鎖檔與復原)。
- 若安裝時加了 `--add-profile`，請先關閉官方 Launcher 再回滾。
- `rollback` 不是解除安裝，已成功完成的安裝不會被移除。安裝後被修改過、或無法確認是本次建立的檔案會保留。

## 鎖檔與復原

寫入中的目錄會有 `.mctools\lock`，避免兩個程序同時寫入。**請勿手動刪除鎖檔**，刪掉使用中的鎖可能讓資料損壞。

| 訊息 | 意思 | 怎麼做 |
| --- | --- | --- |
| 另一個程序正在使用此目錄 | 有安裝或下載正在進行 | 等它完成後重新執行 |
| 上次的程式已結束但留下鎖檔 | 上次被強制終止 | 重新執行安裝或下載，同意復原後自動接手 |
| 無法確認鎖檔的擁有者是否已結束 | 舊版留下的鎖檔，或鎖檔損壞 | 把電腦「重新啟動」後再執行一次 |

重新啟動後，本工具確認鎖檔是開機前留下的，就會詢問是否接手；同意後只清除能確認屬於上次安裝的檔案，不需要手動改任何檔案。請用開始功能表的「重新啟動」：Windows 的「關機」在快速啟動開啟時不算重開。仍顯示同樣訊息時，請保留資料夾並到 [GitHub Issues](https://github.com/royee0503/Minecraft-Tools/issues) 回報。

目前 `rollback` 不會接手任何遺留的鎖檔；要清除請重新執行安裝或下載並同意復原。

## 安全原則

以下說明兩支獨立下載器的檔案保護機制；懶人包安裝的安全機制請見上方安裝教學。

- 兩支下載器絕不覆蓋或刪除你下載過的模組與材質包（只會清除自己產生的 `.part` 暫存檔）。模組下載器會更新自己的 `installed.json` 與 `download_report.json`。
- 模組下載器：下載後會驗證檔案大小與雜湊值（hash，優先用 SHA-512，沒有時用 SHA-1）。沒有雜湊值的檔案不會下載，驗證失敗的檔案不會保留。同名檔案已存在時會先驗證大小與雜湊：相符才略過，不符會回報錯誤，但不覆蓋也不刪除。下載遇到逾時、連線中斷、伺服器錯誤或 429 時最多嘗試 3 次。模組出新版時，若舊版 jar 仍在資料夾中，只會提醒你手動移除，不會自動刪除。
- 材質包下載器：先下載成暫存檔，確認是有效的 ZIP 才存成正式檔案；檔名重複時會自動加上 (1)、(2)。下載完成後會讀取 ZIP 內的 `Selected Packs.txt`，檢查送出的材質包是否都有打包進去。

## 程式結構

```text
modrinth_downloader.py        模組下載器入口
vanillatweaks_downloader.py   材質包下載器入口
start/
├── install.cmd      Windows 雙擊安裝入口
├── quick_install.py 建立環境、詢問版本、預覽與確認
└── no_python.txt    找不到 Python 時顯示的說明
src/minecraft_tools/
├── cli/             互動介面、安裝指令與畫面輸出
├── core/            設定檔讀取、錯誤類別
├── services/        模組下載、遊戲安裝、材質包清單與版本對應
├── providers/       外部服務與下載來源介接
├── infrastructure/  下載、雜湊驗證、檔案路徑
└── models/          資料結構
tests/               單元與整合測試（不連網路）
```

## 自動化測試

在專案目錄內啟用虛擬環境後執行：

```powershell
python -m pip install -e ".[dev]"
python -m pytest
```

測試包含單元與整合測試，不需連線至外部服務。實際遊戲啟動及 Launcher 操作仍需人工驗收。

## 檔案說明

### `modrinth_downloader.py` - Minecraft 模組下載器（Modrinth）

自動模組下載器的主程式，不需要修改程式本身，只要編輯 `mods.json`。

- 執行時會詢問目標 Minecraft 版本，並用 Modrinth 的版本清單檢查輸入是否正確。
- 依照 `mods.json` 的 Loader 與版本類型，為每個模組挑選最新的合適版本。找不到時會說明原因（例如模組尚未更新、沒有該 Loader 的版本、只有 beta 版），這不算錯誤，之後可以再執行一次。
- 檔案下載到 `<repository_dir>/<Minecraft 版本>/`。
- `installed.json` 記錄每個模組目前下載的檔名，用來偵測舊版 jar；`download_report.json` 是這次執行的完整報告。
- 模組若有必要依賴，只會提醒你另行確認，不會自動下載。

### `mods.json`

你可以編輯這個檔案，指定傳統互動式下載器要自動下載哪些模組。目前 P0 的懶人包安裝指令尚未讀取此清單。範例：

```json
{
  "repository_dir": "~/Downloads/Minecraft Mod Repository",
  "loaders": ["fabric"],
  "version_types": ["release"],
  "mods": [
    { "name": "AppleSkin", "project": "appleskin" },
    { "name": "Architectury", "project": "architectury-api" }
  ]
}
```

傳統互動式下載器不會自動下載模組的必要依賴，所以像 Fabric API、Architectury、Cloth Config 這類前置模組，必須視所選模組的需求自行加入清單或另外安裝。

- `mods`（必填）：模組清單。`project` 填 Modrinth 的專案代稱（slug）或專案 ID；`name` 是選填的顯示名稱。
- `loaders`（選填，預設 `["fabric"]`）：要下載哪些 Loader 的版本。
- `version_types`（選填，預設 `["release"]`）：接受的版本類型，可填 `release`、`beta`、`alpha`。
- `repository_dir`（選填，預設 `~/Downloads/Minecraft Mod Repository`）：下載位置，底下會依 Minecraft 版本建立資料夾。

### `vanillatweaks_downloader.py` - Minecraft 材質包下載器（Vanilla Tweaks）

自動下載材質包的主程式，會向 Vanilla Tweaks 網站產生並下載指定的材質包。

- 啟動時會從網站讀取目前有的版本並列出來，網站新增版本不用改程式。
- 輸入版本：不輸入、直接按 Enter 就是最新版本；按 Q 取消。格式不對或網站沒有的版本會請你重新輸入。
- 小版本會自動歸到大版本：1.21.1 ～ 1.21.11 都使用 1.21，26.3.1 使用 26.3。
- 依版本自動選用材質包清單：26.x 以後使用 `PACKS_26_3`（125 個），1.21 及更舊使用 `PACKS_1_21_11`（122 個）。兩份清單分別取自 TaurusTweaks 26.3 與 1.21.11 材質包 ZIP 內的 `Selected Packs.txt`。
- 某個版本網站還沒有的材質包會列為「尚未更新」，不算錯誤。
- 檔案儲存為 `~/Downloads/VanillaTweaks_MC<輸入的版本>.zip`。
- 想增減材質包，直接修改 `src/minecraft_tools/services/resourcepack_manager.py` 中的清單即可（名稱要用網站內部名稱，例如 `NoFog`）。

## 已知限制

- **雙擊安裝尚待驗收**：滑鼠雙擊實際安裝、由它安裝後啟動遊戲、未安裝 Python 的全新 Windows、下載 ZIP 時的 Windows 安全警告，都還沒有實機驗收。
- **中斷與復原尚待實機驗收**：雙擊入口的 Ctrl+C、關閉視窗、復原選單與兩個視窗同時執行，目前只有自動化測試。
- **指令版的復原清單**：`mctools install` 的清單可能很長，加 `--dry-run` 可先查看完整內容。

- **硬連結**：`mctools install` 無法安裝到不支援硬連結的磁碟（例如 exFAT、FAT32）。
- **相依解析**：處理的是相依項目指定的版本 ID，不是一般的版本範圍求解器，不保證涵蓋所有相依組合。
- **舊版安裝紀錄**：
  - 改用硬連結之前的 P0 版本留下的未完成安裝，若當時在建立檔案後、寫入紀錄前被中斷，回滾仍會保留該檔案。若該檔案是 Fabric API，日後安裝新版時可能出現兩個版本並存，請手動移除舊的 JAR。
  - 開發版 `879e3a1`（含）以前留下的未完成安裝無法回滾，不支援清除。
- **平台**：macOS 與 Linux 尚未驗證。實機啟動遊戲僅在 Windows 11、官方啟動器、作者自己的安裝環境驗收。
- **其他未實測情境**：舊版 Minecraft 僅確認能產生安裝計畫，未實際下載啟動；伺服器限流（429）與錯誤（500）、磁碟空間不足、檔案系統不支援硬連結僅以模擬方式測試；斷電後的復原未驗證。

## 未來開發規劃（P1）

以下 P1-B 項目為開發規劃，尚未實作：

- [ ] 將 `mods.json` 整合至懶人包安裝指令。
- [ ] 自動下載並部署相容模組至指定的獨立遊戲環境。
- [ ] 自動解析必要前置模組與依賴關係。
- [ ] Fabric API 去重及版本衝突檢查。
- [ ] 擴充模組部署的安裝失敗回滾機制。
- [ ] 完整 pytest 自動化測試與驗收。

傳統互動式下載功能將持續保留，不會因為懶人包功能的擴充而移除。

## 問題回報與參與開發

歡迎使用者協助測試及回報問題。

- 一般 Bug 或功能建議：[GitHub Issues](https://github.com/royee0503/Minecraft-Tools/issues)
- 安全問題：[SECURITY.md](SECURITY.md)
- 參與開發：[CONTRIBUTING.md](CONTRIBUTING.md)

回報問題時，建議附上作業系統、Minecraft 版本、使用方式、執行指令及錯誤訊息。請勿公開 Microsoft 帳號、密碼、登入權杖或其他個人資料。

## 注意事項

- 這是個人的非官方工具，與 Mojang、Microsoft、Fabric、Modrinth、Vanilla Tweaks 沒有任何隸屬關係。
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
