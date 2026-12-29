# 整合矩陣

md = `modrinth_downloader.py`，vt = `vanillatweaks_downloader.py`。
測試：U1 = `tests/unit/test_modrinth.py`，U2 = `tests/unit/test_vanillatweaks.py`，I = `tests/integration/test_flows.py`。

| 現有入口（行） | 目標模組 | 輸入 → 輸出 | 依賴 | 遷移方式 | 驗收案例 | 證據 |
|---|---|---|---|---|---|---|
| md `load_config` (89) | core/config | mods.json → Config | stdlib | 搬移，路徑改由參數傳入 | 預設值、錯誤設定 | U1 `test_config_*` |
| md `safe_version_folder` (116) | core/config | 字串 → 字串 | stdlib | 搬移 | 路徑越界 | U1 `test_version_folder_*` |
| md `api_get` (139) | providers/modrinth + infrastructure/http_client | path → JSON | requests | 搬移 | 重試、429、404 | U1 `test_api_get_*` |
| md 查詢與挑選 (188-279) | providers/modrinth | 專案、版本 → 版本資料 | http_client | 搬移 | 排序、過濾 | U1 `test_versions_*`, `test_choose_*` |
| md `explain_not_updated` (281) | services/mod_manager | 查詢結果 → 訊息 | provider | 搬移 | 只有 beta | U1 `test_not_updated_*` |
| md `download_file` (322) | infrastructure/download_manager, checksum, filesystem | file info → 檔案 | requests | 搬移後於 P0-03 強化 | 雜湊、大小、不覆蓋 | U1 `test_download_*` |
| md installed (393-418) | services/mod_manager, filesystem | 資料夾 ↔ JSON | stdlib | 搬移，格式不變 | 格式、舊版提醒 | U1 `test_installed_*`, `test_old_*` |
| md 相依與單模組 (424-517) | services/mod_manager（P0-07 抽出 dependency_resolver） | 設定項 → ModResult | 以上 | 搬移 | 略過、非 jar、依賴提醒 | U1 `test_required_*` 等 |
| md 報告 (519-594) | cli/mods | 結果 → 畫面、report | stdlib | 搬移 | 摘要欄位 | I `test_mod_download_then_rerun` |
| md `run` (656) | cli/mods | 互動輸入 → 結束碼 | 以上 | 根腳本改為薄入口 | 取消、重跑 | I `test_mod_*` |
| vt 清單與版本 (65-273) | services/resourcepack_manager | 字串 → 版本、清單 | stdlib | 搬移 | 正規化、清單選用 | U2 |
| vt 鍵盤輸入 (278-472) | cli/resourcepacks | 按鍵 → 版本 | msvcrt | 搬移 | Q、Backspace | U2 `test_read_keys`, `test_ask_version` |
| vt 網站存取 (181, 488-623) | providers/vanillatweaks | 版本 → 分類、連結 | http_client | 搬移，標頭不變 | 404 退版、403 | U2 `test_resolve_*`, `test_categories_403` |
| vt 下載與檢查 (630-703) | infrastructure/download_manager, resourcepack_manager | 連結 → ZIP | zipfile | 搬移 | 不覆蓋、無殘檔 | U2 `test_download_zip_*` |
| vt `run` (710) | cli/resourcepacks | 互動輸入 → ZIP | 以上 | 根腳本改為薄入口 | 全流程 | I `test_resourcepack_full_flow` |

## 新功能（無現有入口）

| 目標模組 | 輸入 → 輸出 | 外部來源 | 驗收案例 |
|---|---|---|---|
| providers/mojang, services/version_manager | 版本 → client、libraries、assets | piston-meta / Mojang CDN | 不存在版本、rules 過濾、雜湊不符 |
| providers/fabric, services/loader_manager | 版本 → profile、libraries（`tests/unit/test_loader_manager.py`） | meta.fabricmc.net / Fabric Maven | 不相容、缺雜湊 |
| services/mod_manager (Fabric API) | 版本 → jar | api.modrinth.com | 無相容版本時明確失敗，不降級（`tests/unit/test_fabric_api.py`） |
| services/dependency_resolver | 模組 → 安裝集合 | Modrinth | 缺少、循環、衝突、重複（`tests/unit/test_dependency_resolver.py`） |
| services/launcher_manager, infrastructure/backup_manager | 安裝結果 → profile | 本機 Launcher（格式待確認） | 損壞 JSON、並行變更、回滾（`tests/unit/test_transaction.py`、`test_launcher.py`） |

遷移期間測試的匯入路徑會改到新模組；斷言內容不得放寬。
