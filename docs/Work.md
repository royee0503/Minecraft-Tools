# 施工紀錄

狀態：TODO / IN PROGRESS / PASS / FAIL / BLOCKED

| 任務 | 狀態 |
|---|---|
| P0-01 勘查與設計 | PASS（2026-12-29 核准） |
| P0-02 核心模組化 | PASS（2026-12-29 確認） |
| P0-03 統一下載管理 | PASS（2026-12-29 確認） |
| P0-04 Minecraft 版本管理 | PASS（2026-12-29 確認） |
| P0-05 Fabric Loader | PASS（2026-12-29 確認） |
| P0-07 相依性解析 | PASS（2026-12-29 確認） |
| P0-06 Fabric API | PASS（2026-12-29 確認） |
| P0-09 安裝紀錄及保護 | PASS（2026-12-29 確認） |
| P0-08 Launcher 整合 | PASS（2026-12-29 使用者實機啟動確認） |
| P0-10 QA | PASS（2026-12-29；R2 等低風險項目見 `QA_Report.md`） |

## 2026-12-29 — P0-01

- **修改檔案**：新增 `docs/`（Architecture、Gap_Analysis、Integration_Matrix、plan、Work，並複製需求計畫）、`tests/`（conftest、unit 2 檔、integration 1 檔）。產品原始碼未修改。
- **原因**：建立設計文件與重構前的回歸基準。
- **基準**：`a67a3403d558886e41dd929bf9e00394e3336871`，分支 `refactor/p0-core`。
- **環境**：Windows 11、Python 3.12.10、pytest 9.2.0、requests 2.34.2（`.venv`）。
- **指令**：`.venv\Scripts\python -m pytest -q -p no:cacheprovider -rfEs`
- **結果**：75 PASS / 0 FAIL / 0 SKIP。首次執行因測試輔助類別的序列化錯誤而收集失敗，修正 `conftest.py` 後通過。
- **未執行**：Ruff（未安裝）、真實網路下載、Python 3.9、真人啟動驗收。
- **公開 API 查詢**（唯讀）：Mojang manifest 最新版 26.4.1；Fabric Loader 0.20.1；Fabric API 0.170.1+26.4.1。
- **風險**：見 `Gap_Analysis.md`。Launcher 格式與 Minecraft EULA 尚未查證。
- **下一步**：等待人工核准後開始 P0-02。

## 2026-12-29 — P0-02 核心模組化

- **修改檔案**：新增 `src/minecraft_tools/`、`pyproject.toml`、`tests/unit/test_layering.py`；兩支根腳本改為薄入口；README、README_EN 的程式結構段落；`Architecture.md`、`Integration_Matrix.md`。
- **原因**：分層模組化，行為不變。
- **方法**：依 AST 從 `main` 原始碼逐段搬移。與原始定義比對（忽略格式與註解）：md 40/46、vt 33/37 相同。
- **差異**：`load_config`、`run` 改由參數取得 mods.json 路徑；`download_file` 傳入 session；`download_file`、`download_zip` 改丟 `DownloadError`（訊息不變）；兩個例外類別移除多餘的 `pass`；`BASE_DIR`、`CONFIG_PATH` 移到根腳本；vt 重複的 `CHUNK_SIZE` 合併；匯入排序由 Ruff 調整。
- **測試調整**：匯入與 patch 目標改指向新模組；下載失敗的預期例外改為 `DownloadError`；`test_config_path_is_next_to_script` 改為檢查根腳本傳入的路徑；斷言未放寬。
- **指令與結果**：
  - `python -m pytest -q`：Python 3.12.10 / pytest 9.2.0 與 3.9.25 / pytest 8.4.2 各 80 PASS、0 FAIL、0 SKIP。
  - `ruff check .`：通過。`git diff --check`：通過。
  - 系統 Python、不安裝本專案、從其他目錄執行兩支腳本並輸入 `q`：皆 exit 0（含唯讀 GET）。
- **過程中的失敗**：搬移腳本首次因屬性賦值中止（未寫檔）；測試改寫漏一處；3.9 上一項測試的 patch 方式不相容。皆已修正。
- **未執行**：真實檔案下載、真人啟動驗收。
- **風險**：腳本不能再單獨複製到別處執行，也不能整段貼進 Jupyter cell（需 `%run`）。D1～D3 尚未修正。
- **下一步**：人工確認後開始 P0-03。

## 2026-12-29 — P0-03 統一下載管理

- **修改檔案**：新增 `infrastructure/http_client.py`、`checksum.py`、`tests/unit/test_downloads.py`；改寫 `download_manager.py`、`filesystem.py`；修改 `providers/modrinth.py`、`providers/vanillatweaks.py`、`services/mod_manager.py`、README、README_EN、設計文件。
- **原因**：所有請求套用相同的逾時、重試、429 規則；下載驗證後原子發布；修正 D2。
- **行為改變**：
  - 檔案下載與 Vanilla Tweaks 請求現在會重試（最多 3 次，含打包用的 POST）。
  - 429 優先讀 `Retry-After`。
  - 既有同名 jar 驗證大小與雜湊；不符時列為錯誤、保留原檔、不寫入 `installed.json`。
  - 暫存檔名改為唯一值。程式被強制終止時可能留下 `.part` 檔，不會自動刪除，也不影響下次下載。
- **刻意修改的測試**：`test_existing_file_skipped_without_verification` 改為驗證新行為；下載失敗案例改為提供 3 次回應；寫入失敗案例改在發布階段注入；依賴提醒案例的既有檔案改為內容相符。
- **指令與結果**：
  - `python -m pytest -q`：Python 3.12.10 與 3.9.25 各 109 PASS、0 FAIL、0 SKIP。
  - `ruff check .`、`git diff --check`：通過。
  - 實際下載（暫存目錄）：AppleSkin 26.3 下載、重跑略過、截斷後回報錯誤並保留原檔；Vanilla Tweaks 單一材質包下載成功。
- **過程中的失敗**：兩個檔案首次寫入被工具擋下，導致 16 項測試失敗，補寫後通過；實測發現既有檔案的錯誤訊息用詞不當，已修正。
- **未驗證**：Linux/macOS 的硬連結發布路徑（僅測了函式，未在該系統執行）；真實伺服器的 429 與斷線情境（僅 mock）。
- **尚未處理**：下載網址未強制 HTTPS；`request_zip` 未檢查回傳的 link 格式。兩者都不在 P0-03 範圍，需排入 P0-10 前處理。
- **下一步**：人工確認後開始 P0-04。

## 2026-12-29 — P0-04 Minecraft 版本管理（含 HTTPS 限制）

- **修改檔案**：新增 `providers/mojang.py`、`services/version_manager.py`、`models/install.py`、`cli/install.py`、`__main__.py`、`tests/fixtures/`、`tests/unit/test_version_manager.py`、`tests/unit/test_https.py`、`tests/integration/test_install_cli.py`；修改 `http_client.py`、`download_manager.py`、`filesystem.py`、`exceptions.py`、`providers/modrinth.py`、`providers/vanillatweaks.py`、`cli/resourcepacks.py`、`pyproject.toml`、README、README_EN、`Architecture.md`。
- **原因**：以官方 manifest 下載指定版本的遊戲檔案；限制 HTTPS。
- **行為改變**：拒絕 `http://`（含重新導向）；Vanilla Tweaks 回傳的下載連結必須是網站內路徑；新增 `mctools install`。
- **測試調整**：兩個 ZIP 下載測試的假網址由 `x` 改為 `https://x`；斷言未改。
- **指令與結果**：
  - `python -m pytest -q`：Python 3.12.10 與 3.9.25 各 148 PASS、0 FAIL、0 SKIP。
  - `ruff check .`、`git diff --check`：通過。
  - 實際下載 26.4.1 到暫存目錄：dry-run 未寫入；下載 5483 個檔案（618 MB，約 92 秒）全部通過 SHA-1；重跑下載 0 個（約 11 秒）；無 `.part` 殘留。暫存資料已刪除。
- **未驗證**：下載結果能否啟動遊戲（需 P0-08 與真人驗收）；舊版本的實際下載（僅 mock 與 JSON 結構查閱）；Linux/macOS。
- **已知限制**：版本 JSON 在 manifest 中沒有提供大小；pre-1.7 的 virtual assets 由 Launcher 重建；中途失敗保留已下載檔案，完整回滾屬 P0-09。
- **下一步**：人工確認後開始 P0-05。

## 2026-12-29 — P0-05 Fabric Loader

- **修改檔案**：新增 `providers/fabric.py`、`services/loader_manager.py`、`tests/fixtures/fabric.py`、`tests/unit/test_loader_manager.py`；修改 `models/install.py`、`services/version_manager.py`、`infrastructure/filesystem.py`、`cli/install.py`、CLI 整合測試、README、README_EN、設計文件。
- **原因**：依官方相容資訊安裝 loader profile 與函式庫。
- **行為**：`--loader fabric`、`--loader-version`；預設最新穩定版，沒有穩定版或不相容時停止，不自動降級。版本設定最後寫入。
- **指令與結果**：
  - `python -m pytest -q`：Python 3.12.10 與 3.9.25 各 166 PASS、0 FAIL、0 SKIP。
  - `ruff check .`：通過。
  - 實際下載到暫存目錄：26.4.1 + Loader 0.20.1 共 5491 個檔案通過；重跑新增 0 個；1.21.1 dry-run 通過（Java 21）；1.13.2 回報不支援。暫存資料已刪除。
- **未驗證**：遊戲能否以此設定啟動（需 P0-08 與真人驗收）；1.21.1 的實際下載。
- **下一步**：人工確認後開始 P0-07（依 `plan.md`，排在 P0-06 前）。

## 2026-12-29 — P0-07 相依性解析

- **修改檔案**：新增 `services/dependency_resolver.py`、`tests/unit/test_dependency_resolver.py`；修改 `models/mods.py`、`core/exceptions.py`、`providers/modrinth.py`（`get_version`）、設計文件。
- **原因**：必要相依性、版本限制、循環、衝突、去重。
- **行為**：只查詢不下載；尚未接上任何指令（P0-06 接上）。現有模組下載器仍只提醒相依性，行為不變。
- **指令與結果**：
  - `python -m pytest -q`：Python 3.12.10 與 3.9.25 各 193 PASS、0 FAIL、0 SKIP。
  - `ruff check .`：通過。
  - 真實 Modrinth 查詢：minihud 26.3 解析出 MaLiLib；libIPN 1.21.1 解析出 Fabric API；modmenu 26.4.1 正確回報無正式版。
- **未驗證**：真實資料中的指定版本衝突與 incompatible（僅 mock）。
- **待辦**：專案名稱可能含 emoji，P0-06 輸出時需避免非 UTF-8 終端機出現編碼錯誤。
- **下一步**：人工確認後開始 P0-06。

## 2026-12-29 — P0-06 Fabric API

- **修改檔案**：`services/mod_manager.py`、`services/version_manager.py`、`models/install.py`、`infrastructure/filesystem.py`、`cli/install.py`、README、README_EN、設計文件；新增 `tests/fixtures/modrinth.py`、`tests/unit/test_fabric_api.py`，修改 CLI 整合測試。
- **原因**：依 Minecraft 版本與 Fabric 查詢相容的 Fabric API 並下載。
- **行為**：`--loader fabric` 預設安裝 Fabric API（`--no-fabric-api` 關閉）到 `instances/<profile>/mods/`；沒有相容正式版時整個安裝停止；舊版 jar 仍在時停止，不自動刪除；輸出遇到終端機不支援的字元以替代字元顯示。
- **指令與結果**：
  - `python -m pytest -q`：Python 3.12.10 與 3.9.25 各 205 PASS、0 FAIL、0 SKIP。
  - `ruff check .`：通過。
  - 實際下載到暫存目錄：26.4.1 共 5492 個檔案通過（Fabric API 0.170.1+26.4.1）；重跑新增 0 個；cp950 終端機輸出正常。暫存資料已刪除。
- **未驗證**：遊戲啟動與 Fabric API 載入（需 P0-08 與真人驗收）。
- **下一步**：人工確認後開始 P0-09（依 `plan.md`，排在 P0-08 前）。

## 2026-12-29 — P0-09 安裝紀錄及保護

- **修改檔案**：新增 `services/install_transaction.py`、`infrastructure/backup_manager.py`、`tests/unit/test_transaction.py`；修改 `version_manager.py`、`mod_manager.py`、`filesystem.py`、`cli/install.py`、`cli/mods.py`、測試、README、README_EN、設計文件。
- **原因**：備份、交易紀錄、失敗回滾；修正 D1、D3。
- **行為改變**：`mctools install` 失敗或中斷時預設回滾（P0-04 原為保留，依需求文件 §6 改變；`--keep-partial` 保留）；新增 `mctools rollback`；原模組下載器遇到無法解讀的 `installed.json` 先備份再重建；`installed.json` 與報告改為原子寫入。
- **測試調整**：版本管理測試的檔案清單排除 `.mctools/`。
- **指令與結果**：
  - `python -m pytest -q`：Python 3.12.10 與 3.9.25 各 225 PASS、0 FAIL、0 SKIP。
  - `ruff check .`：通過。
  - 實際下載途中以 taskkill 強制終止：殘留 lock 時拒絕；刪除 lock 後 `rollback` 移除 896 個檔案，原有檔案保留。
- **過程中的問題**：並行修改紀錄檔時曾誤報未能回滾，已加入寫入標記修正；一次批次修改因比對次數不符中止，其餘部分補做。
- **限制**：回滾無法處理斷電造成的檔案系統層級損毀；強制終止後的 lock 需手動刪除；原模組下載器不使用交易紀錄與 lock。
- **下一步**：人工確認後開始 P0-08。需先確認 Launcher 設定檔格式。

## 2026-12-29 — P0-08 Launcher 整合

- **修改檔案**：新增 `services/launcher_manager.py`、`tests/unit/test_launcher.py`；修改 `install_transaction.py`（`replace`、`commit_profile`）、`cli/install.py`、README、README_EN、設計文件。
- **原因**：安全新增可用安裝設定，不覆蓋既有 profile。
- **本機唯讀查看**（經使用者同意）：profile 設定檔結構（值已遮蔽）、Launcher 套件的執行檔名稱。未讀帳號或憑證檔。
- **指令與結果**：
  - `python -m pytest -q`：Python 3.12.10 與 3.9.25 各 247 PASS、0 FAIL、0 SKIP。
  - `ruff check .`：通過。
  - 在真實設定檔的複本上（暫存目錄）：完整安裝並新增 profile；移除新增項後與原檔逐位元組相同；真實檔案雜湊未變。暫存資料已刪除。
- **過程中的失敗**：首次往返比對不相同（原檔以 `\uXXXX` 跳脫中文），修正後通過。
- **未驗證**：官方 Launcher 是否顯示此設定並能啟動遊戲（需使用者操作與合法登入）；Launcher 開啟時的程序偵測；macOS/Linux。
- **下一步**：P0-10 QA 與真人啟動驗收（需另行核准）。

## 2026-12-29 — P0-10 QA（獨立代理）

- **修改檔案**：新增 `docs/QA_Report.md`、`tests/unit/test_qa_defects.py`；產品原始碼未修改。
- **結果**：FAIL。Python 3.12.10 與 3.9.25（後者為複核時補跑）各 248 PASS、8 FAIL；失敗皆為缺陷重現。
- **影響的任務**：P0-06、P0-09 由 QA 判定為 FAIL；P0-08 為 BLOCKED（未實機啟動）。
- **下一步**：修正缺陷需人工核准。

## 2026-12-29 — P0-10 缺陷修正與複測

- **修改檔案**：新增 `services/loader_requirements.py`、`SECURITY.md`、`CONTRIBUTING.md`、`tests/unit/test_loader_requirements.py`、`test_qa_retest.py`；修改安裝交易、版本安裝、Launcher、Mojang/Fabric 資料檢查、CLI 訊息、README 與既有測試資料。
- **原因**：QA 缺陷 D1–D7。D8 依決定不修。
- **指令與結果**：`python -m pytest -q`，Python 3.12.10 與 3.9.25 各 279 PASS、1 FAIL；`ruff check .` 通過。
- **唯一失敗**：`test_journal_from_previous_commit_can_still_be_rolled_back`（R1：`879e3a1` 留下的未完成交易無法再清除），待決定。
- **剩餘風險**：R2 與其他低嚴重度項目見 `QA_Report.md` §9。
- **下一步**：決定 R1；真人啟動驗收。

## 2026-12-29 — 真人啟動驗收（更正）

- 使用者回報可進入遊戲並建立世界，原記為 PASS。
- 之後的 `--dry-run` 輸出顯示 mctools 的 Launcher 設定尚未新增、Fabric API 尚未下載，
  因此啟動的不是 mctools 安裝的設定。**該 PASS 撤回。**
- **下一步**：執行實際安裝，啟動 `mctools fabric-loader-0.20.1-26.4.1`。

## 2026-12-29 — 真人啟動驗收（mctools 設定）

- **執行者**：使用者，回報遊戲可開啟並判定通過。Windows 11、官方 Launcher。
- **唯讀佐證**：`mctools-fabric-loader-0.20.1-26.4.1` 已新增且 `lastUsed` 晚於建立時間；
  其獨立資料夾有 Fabric API jar，`latest.log` 提及 `fabric-api`。
- **結果**：PASS。macOS/Linux 未測。

## 2026-12-29 — R1 決定與收尾

- 使用者決定移除 R1 測試並註明不支援，提交並推送到 `refactor/p0-core`。

## 2026-12-31 — P0 合併至 main 與驗收

- **核准**：使用者核准合併到本機 `main`；推送 `main` 另待核准。
- **合併**：merge commit `8f27fba`（`main` `cc801d9` + `refactor/p0-core` `f0d8df1`），無衝突，合併後內容與分支相同。
- **合併前文件修正**：預設下載位置改為 `~/Downloads/Minecraft Mod Repository`；README 兩語版本的 clone 指令改用 `main`，補上已知限制。
- **指令與結果**：`pytest` 在 Python 3.12 與 3.9 各 279 PASS；`ruff check .` 通過。
- **乾淨副本驗收**（`git archive main`、全新虛擬環境）：
  - 兩支下載器可啟動並以 `q` 取消（只裝 `requests`）；未重做實際下載。
  - `pip install -e .` 後 `mctools` 可執行；`install 26.4.1 --loader fabric --dry-run` 通過且未建立目標目錄。
  - 加上 `--add-profile` 時，因官方 Launcher 執行中而停止（預期的保護行為），本次未驗證成功路徑。
  - README 兩語版本連到的本地檔案都存在。
- **本次未執行**：完整遊戲下載、真人啟動（沿用 2026-12-29 的結果）。
- **已知限制**：
  - D8：少數版本限制組合可能誤報相依衝突。
  - R2：建檔與寫入紀錄之間被強制終止時，回滾會保留該檔案。
  - R1：`879e3a1`（含）以前的未完成安裝無法回滾，不支援。
  - macOS、Linux 未驗證。
- **後續**：D8、R2 納入 P1 修正與驗收範圍；本次未開始 P1、未建立 Release。

## 2026-12-31 — 推送 P0 至 main（補記）

- 上一節記錄當時「推送 `main` 另待核准」。之後 `main`（`622ee27`）已於 2026-12-31 20:01 推送至 `origin`。
- 依據：本機 `refs/remotes/origin/main` 的 reflog（`update by push`）。本次未 fetch，未查核遠端目前狀態。

## 2027-01-01 — P1 前置修復：R2、D8

- **分支與基準**：`pre/p1-petch`，自本機 `main` `622ee2775c5b92afaebc05d8e1049309216e5150` 建立。施工開始時分支已存在，reflog 只有建立紀錄、與 `main` 同一 commit，因此直接沿用。
- **補丁包**：v0.3，實際位於使用者的 `Downloads` 目錄（不是專案同層）；SHA256SUMS 17/17 相符；未納入版控。
- **提交**：`c1fd2e7`（FIX-001 R2）、`d9f2d47`（FIX-002 D8）。皆以 `git am` 套用，未修改補丁內容。
- **R2 根因與修復**：原本建檔後才寫 `.published`，中間被終止就失去歸屬證據。現在先寫同目錄暫存檔，以硬連結建立正式檔，寫入紀錄後才移除暫存檔；回滾時比對是否同一檔案、大小與雜湊。
- **D8 根因與修復**：解析器沿用已換掉的上層版本所帶來的限制。現在每輪只保留仍可達的指定版本，限制狀態重複時停止並回報衝突。
- **環境**：Windows 11（10.0.26300）、TEMP 位於 NTFS、Python 3.12.10、pytest 9.2.0、Ruff 0.17.8、requests 2.34.2（`.venv`）、`PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`。
- **指令與結果**（結束碼皆為 0，0 failed、0 skipped）：

| 階段 | 指令 | 結果 |
|---|---|---|
| 原始基準 | `python -m pytest -q -rs` | 279 passed |
| R2 後 | `pytest tests/unit/test_transaction.py -v` | 26 passed |
| R2 後 | `pytest -v -k "r2_"` | 7 passed |
| R2 後 | `pytest -q -rs` | 286 passed |
| D8 後 | `pytest tests/unit/test_dependency_resolver.py -v` | 35 passed |
| D8 後 | `pytest -v -k "d8_"` | 8 passed |
| D8 後、最終 | `pytest -q -rs`（各一次） | 294 passed |
| 最終 | `pytest -v -k "r2_ or d8_"` | 15 passed |
| 最終 | `pytest tests/unit/test_qa_defects.py::test_junction_escape_rejected -vv` | 1 passed |
| 基準、最終 | `ruff check src tests` | 通過 |
| 最終 | `git diff --check main..HEAD` | 通過 |

- **範圍**：`main..HEAD` 的兩個修復提交變更 5 個檔案（+215 / −41）。
- **Launcher 預覽**：**BLOCKED**。施工當下 Minecraft 26.4.1（多人遊戲中）與官方 Launcher 皆在執行；依指令不強制關閉，未執行 `--add-profile --dry-run`，也未比對設定檔 SHA-256。
- **未執行**：Python 3.9、macOS、Linux（本機）、真實下載與安裝、真人啟動、斷電耐久性。
- **限制與風險**：
  - 安裝需要檔案系統支援硬連結；不支援（例如 exFAT）時會停止並報錯。此為相容性變更。
  - 舊 P0 交易已遺失的歸屬證據無法補回。強制終止後仍需手動移除 lock 再 `rollback`。
  - D8 只處理指定版本 ID 的限制，不是一般版本範圍求解器。
  - `README.md`、`README_EN.md` 仍將 D8、R2 列為已知限制與待辦，也未說明硬連結需求。
- **下一步**：等待主任核准。未合併 `main`，本次未做任何遠端操作。

## 2027-01-01 — P1 前置修復：Launcher dry-run 補驗

- **前提**：使用者回報 Minecraft 與 Launcher 已關閉；執行前查無 `Minecraft*`、`java`、`javaw` 程序。
- **程式**：`pre/p1-petch`（修復提交 `c1fd2e7`、`d9f2d47`；其後僅文件提交）。
- **指令**：`python -m minecraft_tools install 26.4.1 --loader fabric --add-profile --dir "$env:APPDATA\.minecraft" --dry-run`
- **結果**：PASS，結束碼 0。Minecraft 26.4.1、Fabric Loader 0.20.1、Fabric API 0.170.1+26.4.1；Launcher 設定顯示「將新增」；顯示「dry-run：未寫入任何檔案」，無衝突或停止訊息。
- **設定檔比對**：`launcher_profiles.json` 執行前後 SHA-256 相同；`launcher_profiles_microsoft_store.json` 前後皆不存在。
- **觀察**：目前設定檔沒有任何 mctools profile，`instances/fabric-loader-0.20.1-26.4.1` 也不存在，與 2026-12-29 實機驗收時的記錄不同。移除時間與原因未查明。
- **範圍**：只驗證預覽；未實際寫入 profile、未啟動遊戲。上一節的 BLOCKED 為當時狀態。

## 2027-01-01 — README 更新：硬連結需求與已知限制

- `README.md`、`README_EN.md`：新增硬連結需求與行為說明；已知限制移除 D8、R2 原項目，改列硬連結、相依解析範圍、舊版安裝紀錄及未驗證情境；P1 待辦移除 D8、R2 兩項。
- 取代前述「README 尚未反映本次修復」的狀態。僅文件變更；`main` 未合併。

## 2027-01-01 — 推送 pre/p1-petch

- **指示**：使用者指示提交並推送 `pre/p1-petch`，暫不合併；此指示取代施工指令中「禁止 push」的限制（限本分支）。
- **推送**：`git push -u origin pre/p1-petch`，結束碼 0；遠端新分支指向 `2c3a6fd`，與當時本機一致。本筆紀錄於其後另行提交並推送。
- **遠端 `main`**：以 `git ls-remote` 查核，仍為 `622ee27`。未合併、未建立 PR 或 Release。
- 前述「本次未做任何遠端操作」為各該紀錄當時的狀態。

## 2027-01-01 — P1 前置修復合併至 main

- **指示**：使用者指示將 `pre/p1-petch` 合併到 `main` 並推送；取代施工指令中「禁止合併 main、禁止 push」的限制。
- **合併**：merge commit `adf4640`（`main` `622ee27` + `pre/p1-petch` `cafa37a`，`--no-ff`），無衝突，合併後內容與分支相同。
- **推送前指令與結果**（Windows、Python 3.12）：`pytest -q -rs` 294 passed；`ruff check src tests` 通過；`git diff --check HEAD^1..HEAD` 通過。
- **推送**：`git push origin main`，`origin/main` 由 `622ee27` 更新為 `adf4640`。本筆紀錄於其後另行提交並推送。
- **未執行**：未建立 PR、tag 或 Release，未刪除分支。Python 3.9 的 294 passed 是在分支 `f8f2c17` 上執行（見 `QA_Report.md`）。
- **仍未驗證**：macOS、Linux（本機）、真實的非硬連結磁碟、斷電耐久性。
- 前述「`main` 未合併」「等待主任核准」為各該紀錄當時的狀態。

## 2027-01-02 — P1-01A 結果與 P1-01B 基準重驗

### 交接
- **01A**：BR-01～09 通過後建立本機 `feature/P1-work`（無 upstream）；五項唯讀勘查報告於對話提交，主任核准。BR-01 依開工與補充指令判定，`P1-01A_施工指令.md v0.3` 未找到。
- **基準**：`e99f932332ce8f15a0e0a26cbbed697399b1af82`（父提交 `f0a4575`，僅新增 `docs/P1_Plan.md`）。取代計畫 §7.2 腳本中的 `f0a4575`。
- **隔離**：worktree `C:\Users\royee\Minecraft-Tools-P1`（`feature/P1-work`）。

### 01B 基準（Windows、NTFS，未改產品程式）
| 項目 | Python 3.12.10 / pytest 9.2.0 | Python 3.9.25 / pytest 8.4.2 |
|---|---|---|
| 完整套件 | 294 passed，無 skip | 294 passed，無 skip |
| `-k "r2_ or d8_"` | 15 passed（R2 7、D8 8） | 15 passed（R2 7、D8 8） |
| NTFS junction | 1 passed | 1 passed |
| resolver / fabric_api / transaction | 72 passed | 72 passed |
| install CLI 整合 | 6 passed | 6 passed |
| `ruff check src tests`（0.17.8） | 通過 | 通過 |

- `git diff --check`：通過。模組載入路徑確認為新 worktree 的 `src`。
- 原始輸出（版控外）：`C:\Users\royee\Minecraft-Tools-P1-evidence\01B\`。
- 未執行：真實下載、安裝、Launcher、強制終止實機、GitHub 操作。

### QA-38 異常重現清單（待執行；fixture 程式尚未撰寫）
| ID | 情境 | 預期安全結果 | 所需 fixture | 階段 |
|---|---|---|---|---|
| EX-01 | Modrinth 版本清單取得失敗時輸入 `abc` | 不下載、不建資料夾 | 模擬版本清單失敗 | OPT-01 |
| EX-02 | 安裝中強制終止後直接重跑 | 先詢問或明確阻擋 | 子程序 `os._exit`，保留 lock | OPT-02/03 |
| EX-03 | 兩程序同時接手殘鎖 | 只有一方取得所有權 | 雙子程序 | OPT-02 |
| EX-04 | 舊 PID 格式或空白 lock | 拒絕接手 | 手工 lock 檔 | OPT-02 |
| EX-05 | 預覽後、同意前修改待清除檔案 | 同意失效，保留檔案 | 可注入的確認回呼 | OPT-02/03 |
| EX-06 | 復原提示輸入 N、亂碼、EOF、Ctrl+C | 無任何寫入 | 模擬輸入 | OPT-03 |
| EX-07 | 傳統下載中強制終止後重跑 | 不刪已下載 JAR；暫存依歸屬處理 | 子程序中斷 | OPT-02 |
| EX-08 | 兩個傳統下載器寫同一資料夾 | `installed.json` 不遺失紀錄 | 雙子程序 | OPT-02 |
| EX-09 | Vanilla Tweaks ZIP 下載中斷、同名重跑 | 不覆蓋既有 ZIP | 模擬中斷 | OPT-02 |
| EX-10 | `.mctools` 為指向外部的 junction | 拒絕寫入 | NTFS junction | OPT-02 |

## 2027-01-02 — P1-OPT-01 既有入口輸入防呆（DEF-01、QA-29 既有流程）

- **傳統下載器**：Modrinth 版本清單抓不到、格式不符或為空時，只能按 Enter 重試或輸入 q 取消；不再以「只檢查格式」接受版本。取消仍回傳 0。首版不做版本快取。
- **設定檔**：`mods.json` 非 UTF-8、`repository_dir` 非字串或空白時顯示錯誤訊息，結束碼 1。
- **Vanilla Tweaks**：分類資料、打包回覆格式異常，或 ZIP 內清單無法讀取時顯示錯誤訊息，不顯示 traceback；已下載的 ZIP 保留。
- **未改動**：`mctools install` 與 Vanilla Tweaks 的版本確認原本即向官方來源查核，僅前者補回歸測試。
- **交付給 OPT-02/03 的契約**：`ask_game_version()` 只回傳清單中確認過的版本或 None（取消）；`get_known_game_versions()` 不回傳空集合。
- **測試**：新增 `tests/unit/test_input_validation.py` 30 案。修改前 24 FAIL、6 PASS；修改後 Python 3.12.10、3.9.25 各 324 passed、0 skipped，R2／D8 15 項與 junction 通過，`ruff check src tests`、`git diff --check` 通過。既有測試未修改。
- **限制**：全部為 MOCK，未做真實網路、實機或 Launcher 驗證。未 commit、未 push。

## 2027-01-02 — P1-OPT-02 下載與交易防護（服務層）

OPT-01 已提交於本機 `0f66f1d`（未 push）。主任核准三項建議後施工；本階段尚未 commit。

- **鎖**：保留 `.mctools/lock`（改存格式 2 與識別碼），另由寫入者持有 `lock.guard` 的作業系統鎖。只有 `takeover=True` 能接手原寫入者已結束的新格式鎖；舊 PID、空白、損壞鎖一律阻擋。既有 `mctools rollback` 行為不變。鎖與交易路徑加上 junction 檢查。
- **復原服務**：`services/recovery.py` 的 `preview()`／`recover()`，結果為 complete、partial、changed、blocked、failed。判斷邏輯與 `Transaction.rollback` 共用。
- **接續安裝**：journal 新增 `keep_partial`；僅 `in_progress` 且有此欄位者視為可接續。`install(require_recovered=True)` 供 OPT-03 在取得新鎖後重檢。
- **傳統 Modrinth**：`services/mod_folder.py` 資料夾鎖，下載前記錄暫存檔名；只清除有紀錄的暫存檔，維持逐項提交；正常結束不留 `.mctools`。
- **Vanilla Tweaks**：`leftover_downloads()` 只回報，不清除。
- **測試**：新增 `tests/unit/test_recovery.py` 28 案（含真實子程序結束與終止）。Python 3.12.10、3.9.25 各 352 passed、0 skipped；R2／D8 15 項、junction、Ruff、`git diff --check` 通過；新測試在 3.12 重複 10 次無失敗。既有測試未修改。
- **交給 OPT-03**：Y/n 提示與三入口分派；`install()` 傳 `require_recovered=True`；復原檢查須早於 `inspect`。接上之前，傳統下載器被強制終止後重跑會因殘鎖停止，需手動刪除鎖檔。
- **未涵蓋**：QA-31 的中斷清理（僅回報）；QA-33、34 的實機項目；journal 無 `fsync`，斷電耐久性未驗證；網路磁碟的檔案鎖未驗證。
- **已知限制**：只剩無法確認歸屬的檔案時 journal 仍標 `rolled_back`（沿用原行為），僅能由 partial 結果得知。

## 2027-01-02 — P1-OPT-03 互動式復原確認層

OPT-02 已提交於本機 `e32adb2`（未 push）。本階段尚未 commit。

- **確認層** `cli/recovery_prompt.py`：Y／y／Enter 同意，N 取消（結束碼 1），其他輸入重問，Ctrl+C 130，EOF 或非互動 stdin 不視為同意。只呼叫 OPT-02 服務，不自行刪檔或解鎖。詢問時每類最多列 20 個檔案。
- **`mctools install`**：版本確認後、`inspect` 與任何寫入前檢查；完整復原且重新預覽無遺留才繼續，並以 `require_recovered=True` 在新鎖內重檢。`--dry-run` 只列完整清單；遇阻擋時結束碼 1。`keep_partial` 交易直接接續。
- **傳統 Modrinth**：同一確認層，分派到 `mod_folder` 服務。
- **Vanilla Tweaks**：只列出疑似殘留暫存檔，不刪除。
- **既有 `mctools rollback`**：行為未改。
- **測試**：新增 `tests/integration/test_recovery_cli.py` 25 案。Python 3.12.10、3.9.25 各 377 passed、0 skipped；R2／D8 15 項、junction、Ruff、`git diff --check` 通過。另以真實 NUL 與管線 stdin 確認不清除任何檔案。既有測試未修改。
- **未驗證**：真人在實際終端機按 Y／N／Ctrl+C、隔離實機強制終止後復原（QA-46 REAL）、QA-27/P0 官方 Launcher。
- **待辦**：README 的手動刪鎖說明尚未更新。

## 2027-01-02 — P1-OPT-04 第 1 部分：QA-46 隔離實機中斷與復原（REAL）

OPT-03 已提交於本機 `4e225c3`。主任核准本部分與真實下載，並指示完成後提交、推送 `feature/P1-work`（取代「不得操作 GitHub」，限此分支）。

- **環境**：Windows、NTFS、Python 3.12.10；`C:\Users\royee\mc-test-p1\case-n`、`case-y`；Minecraft 26.4.1、Fabric Loader 0.20.1、Fabric API 0.170.1+26.4.1（5492 檔，約 621.8 MB）。各目錄預放存檔、設定、手動模組與 `installed.json`。
- **中斷**：真實下載約 320 檔時強制終止程序；兩案皆留下格式 2 鎖、`lock.guard`、`in_progress` 交易。
- **唯讀與非互動**：`--dry-run` 列出 322／323 個待清除檔案；管線輸入 `y` 結束碼 1；兩者前後雜湊快照相同。
- **真人終端機**（主任操作，結束碼自動記錄，畫面輸出未擷取）：Ctrl+C → 130；`n` → 1，`case-n` 與中斷當下完全相同；Enter → 0，原交易 `rolled_back`、新交易 `committed`，未手動解鎖。
- **結果**：`case-y` 原有存檔、設定、手動模組雜湊不變；`installed.json` 保留原鍵並加入 `fabric-api`；無 `.pending`、`.part`、鎖檔。重跑新增 0，前後快照相同。
- **文件**：README、README_EN 更新中斷後的復原方式。
- **僅有自動化、未做實機**：活躍寫入者、舊格式鎖、預覽後變更、回滾中再中斷等負向情境。
- **OPT-04 未完成**：QA-27/P0 官方 Launcher 冒煙、主任探索式測試（QA-38）、傳統下載器實機回歸。P1-A 尚未通過，P1-B 仍未開放。
- **原始輸出**（版控外）：`C:\Users\royee\Minecraft-Tools-P1-evidence\OPT-04\qa46\`。

## 2027-01-02 — P1-OPT-04：QA-27/P0 官方 Launcher 冒煙（ACCEPTANCE，部分）

- **正常安裝路徑：PASS**。`install 26.4 --loader fabric --add-profile`（`a95f8d1`）結束碼 0，下載 2 檔（約 1.8 MB）。只新增 profile `mctools-fabric-loader-0.20.1-26.4`，其他 profile 與設定不變；安裝前記錄的 1186 個使用者檔案（存檔、設定、instance）安裝及啟動後雜湊不變。主任以官方 Launcher 啟動、建立並進入世界；log 顯示 Minecraft 26.4、Fabric Loader 0.20.1、Fabric API 0.170.1+26.4.1、Java 25，無 ERROR／FATAL、無 crash report，正常存檔離開。
- **復原後啟動路徑：未執行，待主任決定**。需在真實 `.minecraft` 刻意中斷，與計畫「禁止對正式遊戲資料造故障」衝突。
- **替代證據**：QA-46 復原重裝的 `case-y` 與真實 `.minecraft` 比對 5492 檔，5491 檔雜湊相同；另 1 檔 Fabric 版本 JSON 僅 `time`、`releaseTime` 不同。這不是啟動驗收。
- **觀察**：26.3、26.2、26.1.2 預覽因 `.minecraft` 既有檔案與官方內容不符而停止（依設計不覆蓋）；未修改那些檔案。
- **原始輸出**（版控外）：`C:\Users\royee\Minecraft-Tools-P1-evidence\OPT-04\qa27\`；內含 Launcher 設定備份，不得提交。

## 2027-01-02 — P1-OPT-04：傳統下載器實機回歸（REAL）

主任接受以檔案比對替代「復原後啟動」（QA-27/P0 該路徑未實際啟動）。本節使用 `a95f8d1` 的程式，下載位置改指向 `C:\Users\royee\mc-test-p1\downloader`，各執行兩次，輸入由管線提供。

- **Modrinth（26.4、Fabric、release）**：兩次結束碼 0。第一次下載 15／17、尚未更新 1（World Edit 僅 beta）、錯誤 1（`wi-zoom`）；第二次已存在略過 15，JAR 與 `installed.json` 雜湊不變，無 `.part`。
- **Vanilla Tweaks（26.4）**：兩次結束碼 0，ZIP 內含 125／125；第二次另存 ` (1).zip`，第一份雜湊不變。
- **發現（未修改）**：`mods.json` 的 `wi-zoom` 專案在 Modrinth API 回 404（專案本身不存在或未公開）；該模組每次都會列為錯誤，整體結束碼仍為 0。
- **原始輸出**（版控外）：`C:\Users\royee\Minecraft-Tools-P1-evidence\OPT-04\downloader\`。

## 2027-01-02 — P1-UX-01：Windows 雙擊安裝入口

主任指示新增（P1_Plan §0.4）。OPT-04 仍未結案：主任探索式測試（QA-38）未完成；P1-B 維持阻擋。

- **新增**：`start/install.cmd`、`start/quick_install.py`、`start/no_python.txt`、`.gitattributes`（`*.cmd` 用 CRLF）、`tests/integration/test_quick_install.py`；README、README_EN 加入操作說明。`src/` 未修改。
- **行為**：兩種 Launcher 設定檔並存時詢問使用哪一個；子程序執行中按 Ctrl+C 由子程序完成回滾，外層只等待。
- **自動化（MOCK）**：新增 24 案，含缺少／過舊 Python（實際執行 `.cmd`；過舊以調高門檻模擬）、錯誤版本與指令注入樣式輸入、預覽失敗、取消、非互動、重跑、`.venv` 損壞與依賴失敗。
- **REAL（不安裝遊戲檔案）**：含中文、空格、括號的路徑首次執行建立 `.venv` 並安裝套件、查無版本後取消；第二次沿用環境並完成 26.4 唯讀預覽，非互動輸入被拒；Launcher 設定檔雜湊不變。
- **未驗收**：真人雙擊、Y 安裝、視窗中斷後重跑；全新機器未裝 Python；下載 ZIP 時 Windows 的安全警告；路徑含 `&` 時的雙擊。
- **原始輸出**（版控外）：`C:\Users\royee\Minecraft-Tools-P1-evidence\UX-01\`。
- **啟動檢查**：以 Windows 預設「開啟」動作（ShellExecute，非滑鼠雙擊）執行 `start/install.cmd`，程序樹到達 `quick_install.py --run` 並等待版本輸入。畫面內容未擷取，未輸入任何資料；真人雙擊與安裝仍待驗收。

## 2027-01-02 — P1-UX-01 驗收及 OPT-04 剩餘驗收

基準 `280674835ac2a1287c3b4f2c26e64d451e224f57`，隔離 worktree，開工前工作區乾淨、`FETCH_HEAD` 自 16:59 未變。本次只做本機工作，未操作 GitHub。**產品程式與安裝腳本未修改**，沒有新增 pytest 案例。

**隔離方式：** 以 `git archive` ZIP 解壓到 `C:\Users\royee\mc-test-p1\ux`；僅測試程序的 `APPDATA` 指向假 `.minecraft`；在真實主控台讀取畫面並注入按鍵（非真人操作）。測試前後真實 `.minecraft` 的 Launcher 設定雜湊與交易紀錄不變。

**UX 驗收（矩陣見 P1_Plan §0.4）：** UX-QA-04、05、06、10 PASS；01、02、03、08、09 TODO；07 BLOCKED。

**OPT-04 補做（REAL，隔離目錄）：**
- 活躍 writer：第二個安裝與 rollback 皆結束碼 1，鎖不變，第一個正常完成。
- 舊格式鎖（真實中斷後改寫為 PID 格式）：安裝與 dry-run 皆拒絕，檔案不變。
- QA-37：移除本次安裝的一個檔案，重跑只補 1 檔。
- keep-partial：Ctrl+C 保留 330 檔，重跑不詢問直接接續。
- Modrinth 下載中強制終止：非互動重跑拒絕且不變；同意後只清暫存檔，已完成 JAR 不變。
- Vanilla Tweaks 下載中強制終止：重跑列出暫存檔、不刪除，另行下載完成。

**測試工具的無效結果：** 第一輪 Ctrl+C 因測試子程序繼承「忽略 Ctrl+C」而未送達（探針確認），該輪不計；紀錄保留為 `scenarios-run1-harness-invalid.log`。Windows Terminal 下的視窗關閉訊息無效，改用傳統主控台視窗。

**回歸（Python 3.12.10／3.9.25）：** `pytest -q -rs` 各 401 passed、0 fail、0 skip；`-k "r2_ or d8_"` 各 15 passed；junction 各 1 passed；`test_quick_install.py` 各 24 passed；`ruff check src tests start` 與 `git diff --check` 結束碼 0。

**文件：** README、README_EN（P1-A 狀態、雙擊為推薦方式、目錄結構、限制）；P1_Plan v0.8。

**發現（未修改，待主任決定）：**
1. Ctrl+C 後出現「要終止批次工作嗎」，回答 Y 視窗直接關閉。暫以 README 說明。
2. 中斷後重跑，預覽列出全部清除清單（數百行），提示中的 `--dry-run` 對雙擊使用者無意義；需改 `src/`，超出入口範圍。
3. 另一程序正在寫入時，訊息仍建議手動刪除 lock，措辭有誤導風險；需改 `src/`。
4. `mods.json` 的 `wi-zoom` 在 Modrinth 回 404（既有）。

**原始輸出**（版控外）：`C:\Users\royee\Minecraft-Tools-P1-evidence\UX-01\acceptance\`、`UX-01\regression\`、`OPT-04\remaining\`。

## 2027-01-02 — P1-UX-02：程式與自動化完成，驗收及文件未結案

基準 `f2535b3bfc0d1efc3493648c31cfeca59dcd9a9d`。主任中途要求停止測試並提交、推送（取代本階段「禁止遠端操作」，限 `feature/P1-work`）。

- **UX-D03 鎖提示**：依 active／stale／unknown 顯示訊息，一律「請勿手動刪除鎖檔」；鎖與歸屬判定未放寬。根因：原訊息不分狀態並建議刪除。
- **UX-D01 中斷**：`install.cmd` 改為單一括號區塊，探針實測 Ctrl+C 後不再出現批次終止提示；新增 `infrastructure/interrupts.py`，回滾期間再次 Ctrl+C 不打斷；外層程序忽略重複中斷。
- **UX-D02 復原摘要**：雙擊入口顯示 `[Y/D/N]` 摘要，空白／N／EOF／非互動不同意；復原與安裝分開確認。CLI 行為與 `--dry-run` 清單不變。
- **UX-D04 wi-zoom：BLOCKED（待主任決定）**。代號對應專案 ID `o7DitHWP`，但專案與版本公開查詢皆 404、搜尋無結果，無法確認原模組；`mods.json` 未改。僅補充 404 訊息文字。
- **新增測試**：`tests/integration/test_ux02.py`（Mock、暫存目錄；未下載遊戲檔案）。
- **未完成**：README／README_EN（仍含舊版手動刪鎖說明及舊的復原操作，且程式訊息提到的「鎖檔與復原」章節尚未建立）、P1_Plan；真實主控台端到端情境（下載中 Ctrl+C、關閉視窗、復原選單、雙視窗）被中斷，沒有有效結果；提示畫面的 Ctrl+C 無法由測試工具模擬，待真人驗收。
- P1-A 未通過，P1-B BLOCKED。

## 2027-01-02 — P1-UX-02 文件

README、README_EN：更新雙擊入口的中斷與復原操作、移除手動刪鎖步驟、新增「鎖檔與復原」章節（含無法確認鎖檔時的例外處理：重開機後改名保留，待主任確認）。P1_Plan v0.9：新增 §0.6 與相依列。只改文件，未開啟任何視窗、未重跑 pytest。

## 2027-01-02 — 舊格式／損壞鎖檔可安全接手

主任指示「必須修：程式處理舊鎖檔」。原行為：一律阻擋，雙擊玩家沒有出路。新行為與限制見 P1_Plan §0.6「契約變更」。修改 `install_transaction.py`、README、README_EN、P1_Plan；新增 `tests/unit/test_old_lock.py`（Mock；以改檔案時間與假開機時間模擬）。**未做重新啟動後的實機驗收。**
