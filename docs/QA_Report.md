# P0-10 QA 報告

- 對象：分支 `refactor/p0-core`，commit `879e3a1`；基準 `main`（`a67a340`）
- 日期：2026-12-29
- 環境：Windows 11、Python 3.12、worktree 內的 `.venv`
- 執行者：AI 代理扮演 QA（不是真人驗收）
- 結論：**P0-10 不通過**。有 3 個矩陣項目 FAIL，真人啟動驗收 BLOCKED。

## 1. 執行的指令與結果

| 指令 | 結果 |
|---|---|
| `pytest -q -p no:cacheprovider`（加入 QA 測試前） | 247 passed |
| 同上（加入 `tests/unit/test_qa_defects.py` 後） | 248 passed、8 failed（8 個都是下列缺陷的重現） |
| `pytest tests/integration` | 10 passed（使用假伺服器，不是真實網路） |
| `ruff check --no-cache .`（加入 QA 測試前，以及對 `tests/`） | 通過 |
| `git diff --check main` | 無輸出 |

真實網路只連程式本來就使用的官方端點。User-Agent 在測試包裝中換成通用字串（`vanillatweaks` 腳本維持原本的瀏覽器 UA）。下載資料放在暫存目錄，測後已刪除。repo 內沒有真實網路測試，下文「實測」都是本次手動執行。

### 實測內容（REAL）

1. `install 26.4.1 --loader fabric`：新增 5492 個檔案（約 622 MB）。另外用 plan 的雜湊重算 5491 個檔案，無缺檔、無不符、無 `.part`；Fabric 版本 JSON 存在（沒有雜湊可比對）；目錄內預放的 `saves/keep.txt` 未變。
2. 重跑：新增 0 個。
3. 下載中強制終止（約 150 個檔案時）：`rollback` 先因殘留 lock 拒絕；手動刪除 lock 後移除 143 個檔案，只剩預放的使用者檔案。
4. 下載中中斷（以 `_thread.interrupt_main` 觸發 KeyboardInterrupt，非真的按鍵）：結束碼 130，回滾 61 個檔案。
5. `--add-profile`（寫在自製的 `launcher_profiles.json`，不是真實 Launcher 的檔案）：新增一筆、未知欄位保留、備份與原檔位元組相同；再跑一次不重複新增。
6. 目錄以 `icacls` 拒絕寫入：`[WinError 5] 存取被拒`，結束碼 1，沒有 traceback。
7. Proxy 指到未開啟的連接埠：清楚的錯誤訊息，結束碼 1。
8. 版本 `99.99`、`../x`：被拒絕，沒有建立目錄。
9. Fabric：1.13.2、1.5.2、不存在的 Loader 版本都正確拒絕。
10. 版本規劃（只查詢）：a1.2.6、1.5.2、1.8.9、1.12.2、1.14 Pre-Release 1、1.16.5、1.19、1.21.1、26.4.1 都能產生計畫。舊版本只驗到「能規劃」，沒有下載。
11. 回歸：`main` 與本分支的模組下載器，用同一份臨時 `mods.json`（appleskin、fabric-api、一個不存在的專案），產生的 jar SHA-1 與 `installed.json` 相同，404 訊息相同。本分支是呼叫 `minecraft_tools.cli.mods.main` 指向臨時設定檔，不是直接執行 `modrinth_downloader.py`。
12. 回歸：`main` 與本分支的 `vanillatweaks_downloader.py`（1.21.4，下載資料夾改到暫存目錄）都是 122/122；第二次存成 ` (1).zip`，未覆蓋。

## 2. §8 QA 矩陣

「MOCK」是假伺服器或 monkeypatch，不等於真實環境通過。

| 項目 | 狀態 | 性質 | 證據 |
|---|---|---|---|
| 正常流程 | PASS | REAL | 實測 1（檔案層級；未啟動遊戲） |
| 不存在版本 | PASS | REAL + MOCK | 實測 8；`test_missing_version_exit_code` |
| Loader/API 不相容 | **FAIL** | REAL | 不支援的遊戲版本與 Loader 版本會擋下；但 Loader 太舊、不符合 Fabric API 要求時照樣安裝（D1） |
| 缺少相依性 | PASS | MOCK | `test_missing_dependency` |
| 循環與衝突 | PASS | MOCK | `test_cycle_terminates`、`test_two_different_pins_conflict`、`test_declared_incompatibility`、`test_same_filename_conflict`（另有潛在問題 D8） |
| 網路中斷 | PASS | MOCK + REAL | `test_retries_then_succeeds`（傳輸中斷）；實測 3、7。真實的傳輸中途斷線沒有測 |
| Timeout | PASS | MOCK | `test_retries_then_succeeds[first0]` |
| HTTP 429/404/500 | PASS | MOCK；404 另有 REAL | `test_gives_up_after_three`、`test_client_error_not_retried`、`test_long_rate_limit_not_waited`、`test_rate_limit_wait`；實測 11 |
| 下載截斷 | PASS | MOCK | `test_retries_then_succeeds`、`test_existing_bad_file_reported_and_kept[truncated]` |
| 雜湊不符 | PASS | MOCK | `test_download_failure_leaves_nothing`、`test_tampered_version_json`（Fabric 版本 JSON 沒有雜湊，見 D7） |
| 重複安裝 | PASS | REAL | 實測 2、5 |
| 磁碟不足 | PASS | MOCK | `test_disk_full_checked_first`、`test_copy_exclusive_removes_partial`。下載中途真的寫滿沒有測 |
| 權限不足 | PASS | REAL + MOCK | 實測 6；`test_failure_rolls_back_only_new_files[PermissionError]` |
| 路徑越界 | PASS | MOCK + 本機檔案系統 | `test_unsafe_paths`、`test_tampered_journal_cannot_delete_outside`、`test_qa_defects.py::test_junction_escape_rejected` |
| Launcher JSON 損壞 | PASS | MOCK | `test_corrupt_file_untouched` |
| 並行變更 | **FAIL** | MOCK | 既有的 `test_concurrent_*`、`test_lock_refuses_second_writer` 通過；D3、D4 失敗 |
| 備份回滾 | **FAIL** | REAL + MOCK | 基本回滾通過（實測 3、4、`test_transaction.py`）；`--keep-partial` 路徑有 D2、D5 |
| 舊 installed.json | PASS | MOCK + REAL | `test_installed_roundtrip_format`、`test_other_records_preserved`、實測 11（格式與 `main` 相同） |
| 既有功能回歸 | PASS | REAL + MOCK | 實測 11、12；`tests/integration/test_flows.py` |

矩陣合計：PASS 16、FAIL 3、BLOCKED 0、NOT COVERED 0。

## 3. §4 驗收標準

| ID | 狀態 | 說明 |
|---|---|---|
| P0-01 | PASS | `docs/` 下 Architecture、Gap_Analysis、Integration_Matrix、plan、Work 存在（未逐字審查內容） |
| P0-02 | PASS | 實測 11、12、整合測試 |
| P0-03 | PASS | 多為 MOCK：`test_downloads.py`、`test_https.py` |
| P0-04 | PASS | REAL：實測 1、10 |
| P0-05 | PASS（檔案層級） | REAL 安裝與雜湊；能否啟動 BLOCKED |
| P0-06 | **FAIL** | D1 |
| P0-07 | PASS | MOCK：`test_dependency_resolver.py`；D8 為潛在問題 |
| P0-08 | BLOCKED | 「不覆蓋既有 profile」PASS；「可用」需真人啟動 Launcher |
| P0-09 | **FAIL** | D2、D3、D4、D5 |
| P0-10 | **FAIL** | 有未通過與受阻項目 |

### §11 完成定義與其他要求

| 項目 | 狀態 |
|---|---|
| `main` 未被修改 | PASS（仍為 `a67a340`） |
| CLI 安裝指定版本、Loader、Fabric API、相依性 | PASS（26.4.1）；相容性檢查見 D1 |
| 官方 Launcher profile 可用 | BLOCKED |
| 完整性、備份、回滾可驗證 | FAIL（D2–D5、D7） |
| 既有功能回歸 | PASS |
| 文件與程式一致 | FAIL（D7） |
| 真人啟動、Microsoft 登入 | BLOCKED（本次範圍外） |
| §7「發布前補足安全回報與貢獻指南」 | NOT COVERED：repo 沒有 `SECURITY.md`、`CONTRIBUTING.md`，README 也沒有 |
| Python 3.9（`requires-python`） | NOT COVERED：本機只有 3.12 |
| macOS、Linux | NOT COVERED |

## 4. 已重現的缺陷（依嚴重度）

路徑相對於 `src/minecraft_tools/`。

### D1（高）指定舊 Loader 時仍安裝需要新 Loader 的 Fabric API，並回報成功

- 位置：`services/mod_manager.py:254`（解析只用遊戲版本與 `"fabric"`，不看 `plan.loader_version`）；`cli/install.py:70-73`
- 重現（REAL）：`mctools install 1.21.4 --loader fabric --loader-version 0.14.0 --dir <tmp>` 的計畫選了 `fabric-api-0.119.4+1.21.4.jar`，沒有任何警告。下載該 jar 讀 `fabric.mod.json`：`"depends": {"fabricloader": ">=0.16.9", ...}`。
- 影響：遊戲會因相依性不符而無法啟動（依 Fabric Loader 的相依檢查推斷，本次未啟動遊戲）。
- 沒有自動化測試（需要讀 jar 內容的新功能）。

### D2（中高）`--keep-partial` 後接續安裝，可能讓兩個版本的 Fabric API 並存

- 位置：`services/mod_manager.py:296-307`（舊版偵測只看 `installed.json`，但失敗的那次還沒寫紀錄）
- 重現：第一次在下載 client 時失敗（`--keep-partial`），Fabric API 出新版後重跑。觀察：`['fabric-api-1.jar', 'fabric-api-2.jar']`。測試 `test_resume_after_keep_partial_never_leaves_two_fabric_api_jars`（MOCK）。
- 緩解：CLI 會印「另有 N 個 jar」的提醒（`cli/install.py:84`），但仍繼續安裝並回報成功。README 寫「避免兩個版本並存」。
- 依程式推斷，強制終止後直接重跑也會走到同一條路（未另外重現）。

### D3（中）`rollback` 在 Launcher 執行中改寫它的設定檔

- 位置：`services/install_transaction.py:192-205`、`227-233`（沒有呼叫 `launcher_running()`）
- 重現：`add_profile` 寫入後、commit 前終止，Launcher 開著時執行 rollback，`launcher_profiles.json` 被還原。測試 `test_rollback_must_not_write_launcher_file_while_launcher_runs`（MOCK）。
- 觸發視窗很窄。違反 §6「Launcher 正在運行…停止寫入」。

### D4（中低）回滾會刪掉安裝期間由其他程式建立的相同檔案

- 位置：`services/install_transaction.py:129-135`、`171-188`
- 重現：下載某函式庫時，另一個程式先放好同內容的檔案；發布失敗後回滾把它刪除。測試 `test_rollback_keeps_file_created_by_another_program`（MOCK）。
- 情境：安裝到 `.minecraft` 時官方 Launcher 同時下載（遊戲檔案安裝不檢查 Launcher 是否執行中）。

### D5（中低）另一次成功安裝之後，先前保留的部分檔案無法再用 `rollback` 清除

- 位置：`services/install_transaction.py:89-92`、`154-155`；`services/version_manager.py:218-220`（沒有任何要下載的東西時也會 supersede）
- 重現：安裝 1.0 以 `--keep-partial` 失敗，再成功安裝 2.0，`rollback` 後 1.0 的檔案仍在。測試 `test_partial_files_still_removable_after_unrelated_success`（MOCK）。
- CLI 有「本次成功後會併入」提示，但併入的是不相關版本；README 寫可用 `rollback` 清除。

### D6（低）伺服器回傳異常資料時顯示 traceback

- 位置：`providers/mojang.py:42-43`；`services/loader_manager.py:36`、`39`
- 重現：manifest 為 `{"versions": null}` 得 `TypeError`，`["x"]` 得 `AttributeError`；Loader 清單 `[{"loader": "0.1"}]` 得 `AttributeError`，缺 `version` 得 `KeyError`。測試 `test_malformed_*`（MOCK，4 個案例）。

### D7（低）雜湊驗證的說法與程式不一致

- 位置：`cli/install.py:128`（「下載內容皆通過雜湊驗證」）；`README.md`「下載的每個檔案都驗證 SHA-1」；`providers/fabric.py:58-73`
- 事實：Fabric 版本 JSON 沒有任何雜湊驗證，實測 1 的輸出仍印出上述訊息（計畫含 `fabric-profile 1`）。§7 要求缺少完整性資訊時明確回報。
- 其他文件落差（閱讀確認）：README 開頭仍寫「兩支獨立的小工具」；安裝步驟只裝 `requests`，`mctools` 需另跑 `pip install -e .`；「兩支程式都只會新增檔案」，但模組下載器會改寫 `installed.json` 與 `download_report.json`（`main` 亦同）。

### D8（低，目前 CLI 幾乎不會觸發）相依解析沿用已失效的版本限制

- 位置：`services/dependency_resolver.py:179-189`
- 重現（直接呼叫 `resolve`，假資料）：根項目 A 依賴 Q、P（最新 p2 要求 q1），根項目 B 指定 p1（要求 q2）。`P=p1, Q=q2` 是可行解，卻回報「版本衝突：Q 同時被要求版本 q1 與 q2」。CLI 目前只解析 `fabric-api` 一個根項目。

## 5. 疑慮（未重現）

- 同一秒建立的兩個交易紀錄以隨機字串排序（`install_transaction.py:142`、`224`），回滾順序可能顛倒。
- 未完成的交易永不過期；很久之後執行 `rollback`，可能刪掉 Launcher 已在使用的同內容檔案。
- `.mctools` 本身若是指向外部的 junction，紀錄與備份寫入不經 `safe_join`。
- `--dry-run` 不檢查磁碟空間（`cli/install.py:99-105`）。
- `--no-fabric-api`、`--launcher-file` 缺少搭配參數時默默忽略。
- §5 目標架構的 `core/orchestrator.py` 不存在，流程編排在 CLI；未來 GUI 無法直接共用。

## 6. 本次無法測試

真人啟動遊戲、Microsoft 登入、真實 Launcher 讀取新增的 profile、Launcher 執行中的真實偵測（只有 MOCK）、真實 429/500、真實磁碟寫滿、Python 3.9、macOS/Linux。

## 7. 本次變更

- 新增 `tests/unit/test_qa_defects.py`（9 個案例：8 個失敗＝缺陷，1 個通過＝junction 越界防護）。
- 新增本報告。未修改 `src/`、根目錄腳本，未 commit。
- 注意：合併前若要求測試全綠，需先修正缺陷或明確標記這些測試。

## 8. 建議

先修 D1、D2（影響遊戲能否啟動），再修 D3–D5。D1 可在下載後讀 jar 的 `fabric.mod.json`，或在指定 `--loader-version` 時明確警告。修完後由真人做啟動驗收，才能把 P0-08 與 §11 改為 PASS。

## 9. 開發端修正紀錄（2026-12-29，尚未經 QA 複測）

以上是 `879e3a1` 的結果。D1–D7 與 `SECURITY.md`、`CONTRIBUTING.md` 已在之後處理；D8 未修。
`test_qa_defects.py` 只改了假模組資料（改為真正的 jar），斷言未放寬。

---

## 9. 複測（2026-12-29）

- 對象：`879e3a1` 之上未 commit 的修正（D1–D7；D8 刻意不修），另新增 `SECURITY.md`、`CONTRIBUTING.md`。上面 §1–§8 是修正前的結果，保留不改。
- 結論：**D1–D7 原重現案例全部通過**，沒有發現中等以上的回歸。P0-10 由 FAIL 改為 **BLOCKED**（真人啟動驗收未做）。另有 1 個低嚴重度的新缺陷（R1），測試保持失敗。

### 9.1 指令結果

| 指令 | 結果 |
|---|---|
| `pytest`（Python 3.12，修正版原狀） | 276 passed |
| `pytest`（Python 3.12，加入 `test_qa_retest.py`） | 279 passed、1 failed（R1） |
| 同上，Python 3.9（`uv run -p 3.9`） | 279 passed、1 failed（R1） |
| `ruff check .`、`git diff --check` | 通過 |

### 9.2 各缺陷

| 缺陷 | 狀態 | 證據與性質 |
|---|---|---|
| D1 | 已修 | REAL：`1.21.4 --loader-version 0.14.0` 只下載 Fabric API 就停止、回滾，結束碼 1，目錄內沒有遊戲檔案。`--dry-run` 仍不會發現（README 已說明） |
| D1 誤擋檢查 | 通過 | REAL：1.14 到 26.4.1 共 14 個版本的 Fabric API jar 搭配最新穩定 Loader，全部判定相容 |
| D1 版本語意 | 通過（穩定版） | REAL：以官方 `fabric-loader-0.20.1.jar` 的 `VersionPredicate` 做差異比對 1664 組，穩定版的有效寫法結果一致；不同處僅為 Fabric 回傳不符合、本工具回報「無法確認」（兩者都停止） |
| D2 | 已修（有殘餘，R2） | MOCK：測試通過，且確認停止原因是「先前未完成安裝的舊版」 |
| D3 | 已修 | MOCK：原測試與 `test_rollback_restores_launcher_file_after_launcher_closes` |
| D4 | 已修 | MOCK：原測試通過 |
| D5 | 已修 | MOCK：原測試，加上「共用檔案保留、舊版專屬檔案清除」 |
| D6 | 原案例已修 | MOCK。仍有 traceback 的刻意構造資料：`javaVersion` 為字串（`AttributeError`）、rule 的版本正規式壞掉（`re.error`） |
| D7 | 已修 | MOCK：CLI 輸出已註明 Fabric 版本設定檔沒有官方雜湊；README 兩語版本已改 |
| D8 | 未修（刻意） | 低，目前 CLI 幾乎不會觸發 |

### 9.3 修正帶來的回歸檢查

- REAL：安裝中強制終止 5 次（約 63、152、311、524、845 個檔案時），手動刪 lock 後 `rollback` 都清到 0 個殘留。
- REAL：安裝中觸發 KeyboardInterrupt（`interrupt_main`），結束碼 130，回滾 65 個檔案，無殘留。
- 本輪**沒有**重做完整遊戲下載（前一輪已用掉一次）。模組先下載的新順序，成功路徑只有 MOCK 證據。

### 9.4 對既有測試的修改

沒有放寬斷言。

- `fixtures/modrinth.py`、`test_fabric_api.py`、`test_qa_defects.py`：假內容改成含 `fabric.mod.json` 的真 jar，斷言不變；8 個原缺陷案例的判定條件相同。
- `test_transaction.py`：兩個案例補上 `published()`。「檔案被改過要保留」需要它才會走到原本要測的分支。`test_recover_after_hard_kill` 則是先記紀錄再建檔，和實際順序（先建檔再記）相反，因此不再涵蓋「記錄前被終止」（見 R2）。

### 9.5 剩餘問題

- **R1（低）升級前的交易紀錄無法再回滾**：`879e3a1` 建立的未完成交易沒有 `.published` 檔，新版 `rollback` 全部保留並標成 `rolled_back`，之後清不掉（`services/install_transaction.py:208-218`、`264`）。只影響用過 `879e3a1` 且留有未完成安裝的人。測試 `test_journal_from_previous_commit_can_still_be_rolled_back`（失敗中）。若不打算支援，應由人工決定後移除該測試並寫明。
- **R2（低）建檔與記錄之間被終止**：該檔案保留，之後不再視為未完成安裝。若剛好是 Fabric API jar，下次遇到新版會兩版並存。以注入方式重現（MOCK）；`rollback` 會列出「無法確認是本次建立，保留」，實測 5 次強制終止沒有碰到。
- 版本判斷忽略預覽版（`-beta`、`-rc`）之間的先後順序。官方 Loader 清單目前沒有帶 `-` 的版本，所以實際不會觸發。
- `--keep-partial` 時若因 Loader 不相容停止，仍提示「重新執行可接續」，但同樣參數重跑一定再停。
- `install_transaction` 與 `launcher_manager` 互相引用（延後匯入），與 §5「避免循環依賴」不合。

### 9.6 更新後狀態

- §8 矩陣：PASS 19、FAIL 0。原 FAIL 三項：Loader/API 不相容 PASS（REAL）、並行變更 PASS（MOCK）、備份回滾 PASS（REAL + MOCK，殘餘 R1、R2）。
- §4：PASS 8（P0-01 至 07、09）、BLOCKED 2（P0-08、P0-10）。
- §11：完整性、備份、回滾 PASS；文件與程式一致 PASS；Launcher profile 可用與真人啟動仍 BLOCKED。
- §7 文件：`SECURITY.md`、`CONTRIBUTING.md` 已有（GitHub 的私下回報功能是否啟用未查證）。
- Python 3.9：已涵蓋。macOS、Linux：NOT COVERED。
- `main` 現在是 `cc801d9`（2026-12-29 21:02，「Added P0 docs」），比 §3 記錄的 `a67a340` 多一個只新增施工計畫文件的 commit。不是本次 QA 建立的，沒有改到程式。

## 開發端後記（2026-12-29，非 QA 執行）

- R1 依使用者決定不支援，對應測試已移除，README 與 Architecture 已註明。
- 使用者已實機啟動 mctools 新增的設定並判定通過（見 `Work.md`）。上文的 BLOCKED 為複測當時狀態。

---

## P1 前置修復複測（2027-01-01）

- 對象：分支 `pre/p1-petch`，修復提交 `c1fd2e7`（R2）、`d9f2d47`（D8）；基準 `main` `622ee27`。
- 執行者：AI 代理（不是真人驗收）。
- 環境：Windows 11、NTFS 暫存目錄、Python 3.12.10、pytest 9.2.0、Ruff 0.17.8。指令與各階段數字見 `Work.md`。
- 以上 §1–§9 的原始描述與歷史結果保留不改。

| 項目 | 狀態 | 性質與證據 |
|---|---|---|
| 原始基準 279 項 | PASS | 279 passed |
| R2：下載檔、`installed.json` 建立後程序退出 | PASS | 子程序 `os._exit(77)`，NTFS 上回滾清除，重複回滾無副作用（假伺服器） |
| R2：版本文件中斷、內容修改、外來同內容替換檔 | PASS | 中斷以注入方式模擬；修改與外來檔案保留 |
| R2：不支援硬連結時停止 | PASS | MOCK（`os.link` 丟出 `OSError`）；未在真實的非 NTFS 磁碟測試 |
| R2：後續安裝接手後舊交易不刪除 | PASS | `test_r2_adoption_after_interruption` |
| D8：上層換版、撤銷指定版本、根項目順序、反覆切換 | PASS | MOCK，8 個 `d8_` 案例 |
| D8：真正的版本衝突仍阻擋 | PASS | MOCK，`test_two_different_pins_conflict` |
| NTFS junction 越界防護 | PASS | 本機檔案系統，單獨執行，未跳過 |
| 完整套件 | PASS | 294 passed、0 skipped |
| Ruff、`git diff --check` | PASS | |
| 官方 Launcher `--add-profile --dry-run` 成功路徑 | **BLOCKED** | Minecraft 與官方 Launcher 執行中，未執行 |
| Python 3.9、macOS、Linux、真實下載、真人啟動 | 未執行 | |

FAIL：0。

剩餘風險：安裝新增硬連結需求；舊 P0 交易的歸屬證據無法補回；未驗證斷電耐久性；D8 不是一般版本範圍求解器；README 尚未反映本次修復。

### Launcher dry-run 補驗（2027-01-01）

| 項目 | 狀態 | 性質與證據 |
|---|---|---|
| 官方 Launcher `--add-profile --dry-run` 成功路徑 | PASS | REAL：真實設定檔、唯讀預覽，結束碼 0，設定檔 SHA-256 與存在狀態未變。細節見 `Work.md` |

上表取代本節先前的 BLOCKED。實際寫入 profile 與啟動遊戲本次未執行。

### 使用者實機測試（2027-01-01）

對象：`pre/p1-petch`。指令由使用者執行，Windows 11、NTFS；AI 代理事後唯讀查核資料夾與遊戲紀錄。

| 項目 | 狀態 | 證據 |
|---|---|---|
| 隔離目錄完整安裝（`$HOME\mc-test`） | PASS | 真實下載 5492 個檔案（約 621.8 MB）；無 `.pending`、`.part`、鎖檔；交易狀態 `committed` |
| 強制終止後回滾（`$HOME\mc-test2`） | PASS | 殘留鎖檔時拒絕；手動移除後回滾 1 個安裝、移除 2783 個檔案；`.mctools` 以外無任何檔案，無 `.pending`、`.part` |
| `--add-profile` 實際寫入 `.minecraft` | PASS | 下載 1 個檔案，新增 mctools 設定，原設定檔已備份 |
| 官方 Launcher 啟動並建立、進入世界 | PASS | 使用者回報；`latest.log` 顯示 26.4.1、Fabric Loader 0.20.1、fabric-api 0.170.1+26.4.1 及整合伺服器啟動，無 FATAL、無 crash report；profile `lastUsed` 晚於建立時間 |

未確認：`mc-test` 重跑新增 0 個（未提供輸出）。不支援硬連結的真實磁碟、Python 3.9、macOS、Linux、斷電耐久性未測。

### Python 3.9 補測（2027-01-01）

- 對象：`pre/p1-petch`，`f8f2c17`。Windows 11、Python 3.9.25、pytest 8.4.2、Ruff 0.17.8、requests 2.32.5；以 uv 在暫存目錄另建虛擬環境，停用 pytest 外部插件自動載入。

| 指令 | 狀態 | 結果 |
|---|---|---|
| `pytest -q -rs -p no:cacheprovider` | PASS | 294 passed、0 failed、0 skipped |
| `pytest -q -p no:cacheprovider -k "r2_ or d8_"` | PASS | 15 passed |
| `ruff check --no-cache src tests` | PASS | 通過 |

上表取代本節先前的「Python 3.9 未測／未執行」。macOS、Linux、真實的非硬連結磁碟、斷電耐久性仍未測。
