# 施工順序（P0）

每項完成後：跑全部測試、更新 `Work.md`、回報。未通過不進下一項。不自行 commit。

| 順序 | 任務 | 步驟 | 完成條件 |
|---|---|---|---|
| 1 | P0-02 | `pyproject.toml` → 搬 vt 以外的共用基礎 → 搬 md → 搬 vt → 根腳本改薄入口 | 基準測試通過；兩支腳本免安裝可執行；Python 3.9 驗證 |
| 2 | P0-03 | 下載管理器：重試、Retry-After、雜湊、唯一暫存檔、原子發布；修 D2 | QA 網路類案例通過 |
| 3 | P0-04 | Mojang provider、版本管理、`--dry-run`、目標目錄 | mock 通過；真實 API 整合測試分開標記 |
| 4 | P0-05 | Fabric provider、loader profile、libraries | 同上 |
| 5 | P0-07 | 相依性解析器 | 缺少、循環、衝突、去重通過 |
| 6 | P0-06 | Fabric API 經解析器下載 | 指定版本相容性通過 |
| 7 | P0-09 | journal、備份、回滾；修 D1、D3 | 故障注入後狀態可還原 |
| 8 | P0-08 | 確認 Launcher 格式 → 安全寫入 profile | 僅用隔離目錄測試 |
| 9 | P0-10 | 完整 QA 矩陣、README、移交 | 真人啟動驗收需另行核准 |

順序與文件編號不同：P0-07 排在 P0-06 前（Fabric API 需要解析器），P0-09 排在 P0-08 前（寫入 Launcher 設定前要先有備份與回滾）。需核准。

## 開工前需決定

1. `Architecture.md` §4 的技術選擇。
2. 上述順序調整。
3. P0-08 前可否唯讀檢視本機 `launcher_profiles.json`（其中可能含本機路徑，不會提交）。
