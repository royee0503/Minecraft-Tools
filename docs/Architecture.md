# 架構設計（P0）

狀態：草案，待人工核准。基準：`a67a3403d558886e41dd929bf9e00394e3336871`

## 1. 分層與依賴方向

```text
根目錄腳本（相容入口） / mctools
  → cli → core.orchestrator → services → providers → infrastructure
                                       → infrastructure
models：各層可引用，本身不依賴其他層
```

- providers 只處理 API 請求與回應解析，HTTP 一律經 `infrastructure.http_client`。
- infrastructure 不認識 Minecraft、Modrinth 等概念。
- 依賴單向，不得反向匯入。

## 2. 模組配置

```text
src/minecraft_tools/
  cli/        mods.py, resourcepacks.py, install.py
  core/       orchestrator.py, config.py, exceptions.py
  providers/  mojang.py, fabric.py, modrinth.py, vanillatweaks.py
  services/   version_manager.py, loader_manager.py, mod_manager.py,
              resourcepack_manager.py, dependency_resolver.py, launcher_manager.py
  infrastructure/  http_client.py, download_manager.py, filesystem.py,
                   checksum.py, backup_manager.py
  models/
```

`vanillatweaks.py`、`resourcepack_manager.py` 是計畫 §5 目標樹以外的新增項目，用來保留既有材質包功能。檔案只在有內容要放時建立：`orchestrator.py`、`cli/install.py` 等尚未建立。重試規則在 `http_client.py`，雜湊驗證在 `checksum.py`（P0-03）。

## 3. 相容性約束

1. `python modrinth_downloader.py`、`python vanillatweaks_downloader.py` 保留可用，且**不需要先 `pip install` 本專案**（腳本自行把 `src/` 加入 `sys.path`）。
2. `mods.json` 維持放在 repo 根目錄，欄位與預設值不變。路徑由相容入口傳入，不從套件安裝位置推算。
3. `installed.json` 格式維持 `{專案: 檔名字串}`。舊版程式讀到非字串的值會回報錯誤，因此新資訊一律寫到另一個檔案。
4. `download_report.json` 欄位、下載資料夾配置、結束碼（個別模組失敗仍回傳 0）、中文訊息維持不變。
5. 材質包清單與 `DEFAULT_VERSION` 原樣保留。

## 4. 技術選擇（需核准）

| 項目 | 計畫建議 | 本設計建議 | 理由 |
|---|---|---|---|
| HTTP | HTTPX | 沿用 `requests` | 既有依賴，P0 不需要非同步 |
| CLI | Typer | 標準函式庫 `argparse` | P0 只有少量指令，不增加依賴 |
| 資料模型 | Pydantic | `dataclass` + 明確驗證 | 沿用現有寫法 |
| Python | 未指定 | `>=3.9` | 維持 README 宣告；3.9 尚未實測 |
| 測試 | pytest | pytest | 僅開發依賴 |
| Lint | Ruff | Ruff（P0-02 加入） | 僅開發依賴 |
| 環境 | uv | `pyproject.toml`，venv 與 uv 皆可 | 不改變 README 現有流程 |

## 5. 下載管理（P0-03）

- 連線與讀取逾時；連線錯誤、逾時、5xx、429 最多嘗試 3 次。
- 429 讀 `Retry-After`（秒數或 HTTP 日期），沒有時讀 `X-Ratelimit-Reset`；超過 60 秒直接失敗。
- 傳輸中斷、大小或雜湊不符也會重試；403、404 與磁碟錯誤不重試。
- 同目錄的唯一暫存檔 → 驗證大小與雜湊 → 不覆蓋的原子發布（目標已存在即失敗）。Windows 上 `os.rename` 目標存在時會失敗；其他平台用 `os.link`。實作時需以測試確認。
- 既有檔案：雜湊相符才算「已安裝」；不符則回報，不覆蓋、不刪除。

## 相依性解析（P0-07，`services/dependency_resolver.py`）

- 只跟隨 `required`。Modrinth 沒有版本範圍，版本限制來自相依項目的 `version_id` 與目標遊戲版本、Loader、版本類型。
- 指定版本優先於最新版；不相容或類型不符即失敗，不改用其他版本。
- 兩個不同的指定版本、`incompatible`、同名檔案視為衝突。循環相依照樣安裝並記錄。
- 限制：重新解析時沿用先前收集到的指定版本，極端情況下可能回報實際上可避開的衝突（寧可失敗，不裝錯版本）。

## 6. 安裝流程（P0-04～P0-09）

```text
驗證輸入 → 解析版本與相依性 → 產生 InstallPlan →（--dry-run 到此結束）
→ 檢查磁碟、路徑、Launcher 狀態 → 下載到暫存區 → 驗證 → 安裝 → 備份並更新 profile → 寫紀錄
```

- **目錄**：版本、libraries、assets 放在指定的 Minecraft 目錄；每個 profile 用獨立 `gameDir`（`instances/<profile id>/`）放 mods。P0-08 的 profile 須指向這裡。
- **Fabric API**：經相依性解析器取得正式版，以 SHA-512 驗證，記入該 mods 資料夾的 `installed.json`。紀錄中的舊版 jar 仍在、或紀錄檔損壞時停止。
- **交易紀錄**（`services/install_transaction.py`）：`.mctools/transactions/` 內的 journal 在下載前寫下預定新增的檔案與雜湊。失敗時只移除本次新增且內容未被改過者；`--keep-partial` 可改為保留。安裝成功後，先前未完成的紀錄標為 superseded，不可再回滾。
- **鎖定**：`.mctools/lock` 防止兩個 mctools 同時寫入；強制終止後需手動刪除。
- **版本資料**：Mojang manifest 與版本 JSON 提供 `sha1`、`size`；libraries 依 `rules` 過濾（含舊版 `natives`/`classifiers`）；assets 依 index 的 `hash`。natives 只下載，解壓由官方 Launcher 處理。
- **寫入順序**：assets、libraries 先行（8 個執行緒），client jar 與版本 JSON 最後寫入。下載前先比對所有既有檔案，任一不符即停止。
- **目標目錄**：`--dir` 必填，沒有預設值，避免誤寫真實 `.minecraft`。
- **Fabric**：Meta API 的 profile JSON。profile 沒附雜湊的函式庫（`fabric-loader`、舊版的 `intermediary`）改取 Maven 的 `.sha1`（2026-12-29 實測 HTTP 200）。此值與 jar 來自同一伺服器，只能防傳輸損毀。
- **版本設定**：只寫 `versions/<id>/<id>.json`，不建立空 jar（與官方 fabric-installer 的 `ClientInstaller` 一致）。比對既有檔案時忽略伺服器產生的 `releaseTime`、`time`。
- **Java**：需求版本取自版本 JSON（26.4.1 為 25）。runtime 由官方 Launcher 管理。

## Launcher 整合（P0-08，`services/launcher_manager.py`）

- `--add-profile` 才寫入。下載前先檢查；下載完成後以獨立交易寫入，失敗時保留已下載的遊戲檔案。
- 新增 `mctools-<版本設定>`，`gameDir` 指向 `instances/<版本設定>`；相同版本與 `gameDir` 已存在時不修改，同名但內容不同時停止。
- 沿用原檔的縮排、換行與跳脫寫法，保留未知欄位。

## P0-10 修正

- `services/loader_requirements.py`：讀模組 jar 最外層 `fabric.mod.json` 的 Loader 需求；看不懂時停止。模組先於其他檔案下載。
- 交易另記 `<name>.published`，回滾只刪確認由本次建立的檔案。強制終止恰好落在「建立檔案」與「寫入紀錄」之間時，該檔案會保留並回報。
- 成功安裝只從未完成交易中移除它用到的路徑。
- R1（決定不支援）：`879e3a1` 以前的未完成交易沒有 `.published` 紀錄，`rollback` 保留其檔案。
- Launcher 執行中時 `rollback` 不還原它的設定檔。

## 7. 安全

路徑一律解析後確認仍在允許的根目錄內；只接受 HTTPS（含重新導向）；不處理帳號與 Token；JSON 更新保留未知欄位並採原子寫入。

## 8. 待確認事項

- Launcher profile 沒有官方格式規格。P0-08 依官方 fabric-installer 原始碼（檔名、欄位）、Minecraft Wiki（`gameDir`）與本機檔案結構（格式版本 6）實作。Launcher 改版時需重新確認。
- Launcher 程序名稱：`Minecraft.exe`（Store 版套件內容查得）、`MinecraftLauncher.exe`；macOS、Linux 名稱未實機確認。
- Minecraft EULA 與使用指南頁面本次逾時未讀到。
