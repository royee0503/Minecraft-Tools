# Minecraft-Tools — P0 重構施工計畫

- 文件版本：v0.1
- Repository：https://github.com/royee0503/Minecraft-Tools
- 穩定分支：`main`
- 開發分支：`refactor/p0-core`
- 開發範圍：P0 Only
- 文件語言：繁體中文
- 狀態：待原始碼勘查及人工核准

## 1. 給 Claude Code 的任務

你是本專案的 Python 開發工程師。將現有 Minecraft-Tools 逐步重構為開源 Minecraft 環境部署工具。保留目前正常運作的功能，不得推翻重寫。先勘查、設計，再等待使用者核准施工。所有新功能及測試均在隔離的開發分支執行。

## 2. Git 隔離與基準版本

目前 main 可正常執行，視為穩定基準。先執行唯讀檢查：

```bash
git status --short
git branch --show-current
git branch --list
git worktree list
git rev-parse main
git log -5 --oneline main
```

若有未提交變更、分支已存在、路徑衝突或 main 與預期不符，停止並回報，不得自行清理或切換。確認基準 SHA 後，經使用者核准建立 worktree：

```bash
git worktree add -b refactor/p0-core ../Minecraft-Tools-P0 main
cd ../Minecraft-Tools-P0
git branch --show-current
git status
```

原目錄保留 main，新目錄專供施工。若分支已存在，不得覆蓋，先確認是否可安全重用。不得自動 pull、push、commit、merge、rebase、建立 PR、reset --hard、clean -fd 或刪除 worktree。任何提交及合併均須人工核准。Worktree 只隔離程式碼，不隔離真實 Minecraft 資料，測試另用暫存目錄。

## 3. 施工前勘查

閱讀現有原始碼、README、LICENSE、依賴、設定及測試。盤點模組下載、材質及光影管理、installed.json 等既有功能，確認實際入口、I/O、路徑、依賴及錯誤處理。記錄檔案與行號證據、基準 SHA、可重用功能、風險及現有測試結果。核對 Mojang、Fabric、Modrinth 官方文件及授權限制。不得假設未查證功能已存在或缺失。

在開發 worktree 建立 docs/Architecture.md、Gap_Analysis.md、Integration_Matrix.md、plan.md、Work.md。Integration Matrix 應列出現有入口、目標模組、輸入輸出、依賴、遷移方式、驗收案例及證據。第一階段僅允許設計文件與經核准的隔離基準測試，不修改產品原始碼。

## 4. P0 任務與驗收

| ID | 任務 | 驗收標準 |
|---|---|---|
| P0-01 | 勘查與設計 | 完成基準盤點、文件及施工順序 |
| P0-02 | 核心模組化 | 原有 CLI、下載功能及設定相容，回歸測試通過 |
| P0-03 | 統一下載管理 | Timeout、有限重試、429 Retry-After、雜湊驗證、暫存檔及原子替換 |
| P0-04 | Minecraft 版本管理 | 官方 manifest 查詢、指定版本及必要 client、libraries、assets 下載 |
| P0-05 | Fabric Loader | 依官方相容資訊安裝 loader profile 及必要 libraries |
| P0-06 | Fabric API | Modrinth 查詢指定 Minecraft/Fabric 相容版本並下載 |
| P0-07 | 相依性解析 | 必要相依性、版本限制、循環、衝突及去重處理 |
| P0-08 | Launcher 整合 | 安全新增可用安裝設定，不覆蓋既有 profile |
| P0-09 | 安裝紀錄及保護 | installed.json 相容、備份、交易紀錄及失敗回滾 |
| P0-10 | QA | 單元、整合、回歸及隔離環境驗收；真人啟動驗收另行核准 |

## 5. 目標架構

採模組化單體，CLI 與未來 GUI 共用核心。不需伺服器或微服務。

```text
Minecraft-Tools/
├── src/minecraft_tools/
│   ├── __init__.py
│   ├── __main__.py
│   ├── cli/
│   ├── core/
│   │   ├── orchestrator.py
│   │   ├── config.py
│   │   └── exceptions.py
│   ├── providers/
│   │   ├── mojang.py
│   │   ├── fabric.py
│   │   └── modrinth.py
│   ├── services/
│   │   ├── version_manager.py
│   │   ├── loader_manager.py
│   │   ├── mod_manager.py
│   │   ├── dependency_resolver.py
│   │   └── launcher_manager.py
│   ├── infrastructure/
│   │   ├── http_client.py
│   │   ├── download_manager.py
│   │   ├── filesystem.py
│   │   ├── checksum.py
│   │   └── backup_manager.py
│   └── models/
├── tests/
│   ├── unit/
│   ├── integration/
│   └── fixtures/
├── docs/
├── pyproject.toml
├── README.md
├── LICENSE
└── .gitignore
```

此為目標而非現況，不為拆分而拆分。保留既有光影、材質等功能及相容入口。CLI → Orchestrator → Services → Providers / Infrastructure；Providers 專責 API，Infrastructure 專責 HTTP、檔案及下載，避免循環依賴。建議 Python、uv、Typer、HTTPX、Pydantic、pytest、Ruff；先核對既有依賴，新增套件需說明理由。

## 6. API 與安裝流程

- Mojang Version Manifest：官方版本及遊戲資源，依版本 JSON 處理 libraries 規則、平台 natives、assets 等。
- Fabric Meta API：Loader 相容資訊及安裝 profile；Fabric API 本身是模組，從 Modrinth 取得。
- Modrinth API：依 game version、loader、版本相依性及檔案雜湊選擇資源；不得擅自降級或改裝其他版本。
- Java：依官方版本需求檢查；P0 可由官方 Launcher 管理 runtime，未支援的環境明確回報。

目標指令（示意版本，實際存在性以 API 為準）：

```bash
mctools install 26.4.1 --loader fabric
```

流程：驗證輸入 → 解析版本及依賴 → 產生安裝計畫 → 檢查磁碟與路徑 → 暫存下載 → 驗證雜湊 → 安裝遊戲及 Loader → 安裝 Fabric API → 安全更新 profile → 更新安裝紀錄 → 回報結果。失敗時只回滾本次變更。既有共享資源不得任意刪除。建議支援 dry-run 與明確目標目錄；未確認實際 Launcher 格式不得直接寫入。若 Launcher 正在運行或設定發生並行變更，停止寫入並提示使用者。

## 7. 安全與開源要求

- 不收集 Microsoft 帳密、Token，不繞過正版授權；登入及啟動交給官方 Launcher。
- 不硬編碼版本或私人 API Key，不提交個資、遊戲檔案、存檔或本機設定。
- 驗證路徑，防止 Path Traversal、符號連結越界及不安全解壓縮。
- 使用可信來源及 HTTPS；驗證來源提供的雜湊，缺少必要完整性資訊時明確回報，不假裝已驗證。
- 不覆蓋既有 profile 或刪除存檔；備份設定並採原子寫入，保留未知 JSON 欄位。
- 使用隔離 gameDir 與測試目錄，避免模組互相污染；保留既有 installed.json 相容性。
- 保留現有 LICENSE，確認第三方依賴及資源散布條款；GPL-3.0-only 僅為候選，未核准不得更改授權。
- README 說明安裝、使用、風險及非官方工具定位；發布前補足安全回報與貢獻指南。

## 8. QA 驗收矩陣

至少涵蓋正常流程、不存在版本、Loader/API 不相容、缺少相依性、循環與衝突、網路中斷、Timeout、HTTP 429/404/500、下載截斷、雜湊不符、重複安裝、磁碟不足、權限不足、路徑越界、Launcher JSON 損壞、並行變更、備份回滾、舊 installed.json 及既有功能回歸。

測試全部使用 pytest tmp_path 或明確隔離的測試環境，禁止直接修改真實 .minecraft。網路整合測試與 mock 單元測試分開；真人啟動驗收需使用者同意及合法登入，不得假造成功。

建議測試指令（依實際環境調整）：

```bash
uv run pytest -q
uv run pytest tests/unit -v
uv run pytest tests/integration -v
uv run ruff check .
git diff --check
```

若未使用 uv 或 Ruff，先確認現有工具鏈，不得宣稱未執行指令已通過。記錄指令、環境、PASS/FAIL/SKIP 數量、錯誤及證據。不得降低驗收標準或隱藏失敗。Mock PASS 不等於真人驗收 PASS。

## 9. P0 排除範圍

不新增 GUI、CurseForge、Forge/NeoForge、完整多版本管理、整合包匯入匯出、自製 Launcher、Microsoft 登入、程式自動更新或其他 P1/P2 功能。既有功能不得因此移除。

## 10. 施工閘門

1. 勘查：確認 SHA、現況與風險，提出隔離方案。
2. 設計：經核准建立 worktree，完成文件及基準測試；等待人工核准。
3. 施工：依 P0-02 至 P0-09 逐項開發，每項執行回歸測試並更新 Work.md。
4. QA：P0-10 完整驗收，未通過項目保持 FAIL 或 BLOCKED。
5. 移交：提供 diff、檔案清單、測試證據、剩餘風險及合併建議；不得自行合併。

Work.md 每項記錄日期、任務 ID、修改檔案、原因、測試指令、實際結果、風險及下一步。狀態採 TODO / IN PROGRESS / PASS / FAIL / BLOCKED。

## 11. 最終交付與完成定義

- main 原始基準未被本次施工修改。
- 指定版本可透過 CLI 安裝 Minecraft、Fabric Loader、Fabric API 及必要相依性。
- 官方 Launcher profile 可用，既有資料不受破壞。
- 下載完整性、備份及回滾可驗證。
- 既有功能回歸測試通過，文件與程式一致。
- 所有 P0 驗收證據完整；未經真人驗收不得宣稱全面完成。
- 人工核准前不進入 P1、不提交、不推送、不合併。

## 12. 現在開始

Claude Code：先執行 P0-01 的唯讀勘查。回報 Git 狀態、main SHA、現有功能、預計 worktree 路徑、技術風險及文件規劃。等待使用者核准後再建立 worktree 與設計文件。未核准前不要修改原始碼或 Git 分支。
