# Minecraft-Tools — P1 開發施工計畫

| 文件資訊 | 內容 |
|---|---|
| 版本 | v0.9 |
| 日期 | 2027-01-02（Asia/Taipei） |
| 變更摘要 | v0.9：新增 P1-UX-02（§0.6、§5.1），更新 P1-A、UX-01、QA-38 狀態；v0.8 的實際施工狀態、原 16 個子階段、QA-01～46、P0 基準、D8/R2 紀錄與 P1-B 閘門不變 |
| Repository | https://github.com/royee0503/Minecraft-Tools |
| 勘查來源 | `main`（唯讀 GitHub 固定快照） |
| P1 開發基準 | `f0a4575523040c08e43e202b320aec3650811611` |
| 前置修復 | FIX-001 R2、FIX-002 D8，已驗收及合併；不重複施工 |
| 指定本機開發分支 | `feature/P1-work`（01A 九項前提 PASS 才建立，不設 upstream、不切換、不建遠端分支） |
| 配套施工指令 | P1-01A_施工指令.md v0.3（與本計畫同步；含完整 PowerShell 前置檢查及報告要求） |
| 施工狀態 | P0 及前置修復結案；P1-A 的 01A、01B、OPT-01～03 已完成；OPT-04、UX-01、UX-02 尚有未結案項目（§0.5、§0.6）；**P1-A 未通過，P1-B BLOCKED** |
| 文件語言 | 繁體中文 |


## 0. v0.7 現況複核及開工決策

本版以遠端 `main` 固定 commit `f0a4575523040c08e43e202b320aec3650811611` 為 P1 候選施工基準。2027-01-01 已確認 GitHub 遠端僅剩 main；舊分支 `refactor/p0-core` 與 `pre/p1-petch` 已清理，過去的合併及修復提交仍可追溯。前版以唯讀 GitHub API 檢查中英文 README、工程與 QA 紀錄、現有 CLI、服務、設定、模型、相關測試及 blob SHA；不修改 GitHub、未建立分支、未開工、未重新執行 Windows 測試。v0.3 的父任務 P1-01～08、12 個施工子階段及 QA-01～28 保留；v0.4 新增 §2.4 防護缺口清單、§4.4 防護契約、QA-29～38 及其施工／驗收對應。新增內容是施工提案及待驗收項目，不代表已實作或已測試。上述勘查及驗收為歷史證據；v0.5 依主任於 2027-01-02 的決策拆分 P1-A/B，v0.6 依同日唯讀文件審查補強五項契約。v0.7 依主任最新授權將分支名稱、BR-01～09 與 01A／01B 實際權限同步至本計畫、配套指令及交接表；上述文件版本更新均未重新查閱 GitHub、未修改程式或重跑測試。文件審查確認原 16 個子階段無循環及缺失前置；五項問題是規格與交接風險，不是已證實的新產品 Bug。

| 項目 | v0.2 的狀態／舊設計 | v0.7 的決策（保留 v0.6 技術契約） |
|---|---|---|
| 基準 | P0 開發分支快照 | 固定至最新已驗收 main；禁止再以已刪除的舊分支開工 |
| D8 | 原案待修 | FIX-002 已完成且驗收；02B 重用有效 pin 重算，完善 canonical identity、多根整合與回歸，不重做原缺陷補丁 |
| R2 | 發布至紀錄之間的中斷待修／緩解 | FIX-001 已完成且驗收；05/06A/06B 將現有硬連結歸屬保護接到多模組交易，保留舊紀錄限制、未知歸屬保護及回滾測試 |
| 回歸基準 | 未取得 R1 決策後最新數字 | Windows Python 3.12/3.9 各 294 PASS、0 FAIL、0 SKIP（已記錄）；01B 必須再跑並保存本機證據 |
| Launcher | P0 原驗收及成功預覽待補 | 2027-01-01 成功預覽、實際 profile 新增及真人啟動均有紀錄；P1-A OPT-04 必做既有 P0 安裝/Profile/真人啟動冒煙（QA-27/P0）；P1-B 仍須驗證新清單流程（QA-27/P1-B） |
| README | 原缺陷列為限制與 P1 待辦 | 兩語版不再列 D8/R2 為未修，已載明硬連結、舊紀錄及指定版本 ID 解析限制；P1 仍未實作 |
| 施工序列 | v0.3 保留 12 階段拓撲序及直接前置 | 保留原 12 個子階段及相依關係，新增 P1-A 的 OPT-01～04；01A/01B 後先優化既有功能，OPT-04 閘門 PASS 且主任核准後才進原 03A；QA-29～38 保留並分階段驗收，新增 QA-39～46；v0.6 維持相同 16 個子階段與 46 個 QA ID，補強子案例與交付閘門 |
| 本機施工分支與權限 | v0.6 待 01B 建分支 | v0.7 依主任授權，在 01A 的 BR-01～09 全 PASS 後只建立本機 feature/P1-work；01B 待核准後只沿用此已驗證分支建立隔離 worktree，不重新建分支 |
| 防呆與探索式測試 | 五層防護已實作，但不是所有入口及環境皆覆蓋 | 補齊離線輸入與傳統下載器安全邊界、殘 lock 處理與故障驗收；跨平台及斷電實測獨立列管 |

### 0.1 開工順序決策：先優化，再擴建

| 階段 | 範圍 | 進入／退出條件 |
|---|---|---|
| P1-A — 既有功能優化 | 基準重驗、輸入防呆、傳統下載防護、殘鎖／故障安全、CLI 互動式復原、既有流程重跑與探索式驗收 | 01A/01B 後施工 OPT-01～04；Windows 必做驗收與回滾新案例全過，主任核准才解除 P1-B 阻擋 |
| P1-B — 新功能開發 | mods.json 自動部署、多根 canonical 相依性解析、Fabric API 去重、多 JAR 交易及新清單的 Profile／整合驗收 | 以 P1-A 已驗收成果為直接基礎；保留原 03A～08 相依順序並擴充原防護做新功能整合回歸 |

優化不是重修 D8/R2，也不新增第二個回滾引擎。P1-A 不接入 --mods-config、不發布任何尚未驗收的新功能；P1-B 不得一邊補 P1-A 安全核心缺陷一邊擴建。P1-A 可在 `feature/P1-work` 的隔離 worktree 完成（01B 核准後才建立），通過後記錄本機已驗收基準、diff 與測試證據；不要求先推送或合併 main。已核准的 01A 分支建立例外見 §0.3；任何其他分支、提交或合併另行核准。

**唯一合法候選施工序列見 §5。Task ID 是追蹤識別碼，不是執行順序。** 01A 為唯讀契約確認，僅 BR-01～09 全部 PASS 後建立指定本機分支為例外；01B 必須等明確開工核准才沿用該分支建立隔離 worktree 並重跑 baseline。原缺陷已結案並不意味整份 P1 已完成或任何新功能已通過 QA。需改順序、跨階段寫入、重寫 resolver/transaction 或擴大範圍時停止回報，提出原始碼證據、直接前置、替代方案與測試計畫，經主任核准再施工。

### 0.2 v0.6 文件審查結論與 v0.7 開工判定

| 審查項 | v0.5 風險 | v0.6 核准契約及關卡 |
|---|---|---|
| 1. 殘 lock vs 一鍵復原 | 真正強制終止可能殘留 lock，人工解鎖最低標準無法滿足 QA-46 一鍵正向案例 | 01A 查明 lock 資料與程序存活證據；OPT-02 交付可安全接手新受控交易殘鎖的服務契約與測試，舊/未知 lock 繼續 fail-closed；OPT-03 接入同意層，OPT-04 實測真正 kill 後不手動解鎖（§4.5.4、QA-32/43/46） |
| 2. 回滾函式鎖所有權 | 若外層與既有 rollback 各取同一非重入 lock，可能自我阻塞；復原與新交易間也有競爭 | 01A 證明實際呼叫鏈；OPT-02 定稿單一所有權與鎖後重檢/交接方案；OPT-03 只呼叫約定的現有 Python 函式（§4.5.4、QA-43/44） |
| 3. 服務/CLI 驗收重疊 | OPT-02 若要求尚未開發的確認 UI 才能 PASS，形成施工阻塞 | OPT-02 只驗收服務層與真實 fixture；OPT-03 驗收對外 CLI 及整合；OPT-04 完整 pytest、REAL、ACCEPTANCE。保留原 QA ID 並分子案例責任（§5.4、§6.4） |
| 4. 傳統下載器交易介面 | 傳統 Modrinth、Vanilla Tweaks 與遊戲安裝交易範圍不同，不能直接交給 rollback | 01A 先查明三入口各自資料、紀錄、提交與撤銷能力；OPT-02 最小安全適配，OPT-03 採同一確認體驗並依來源分派已驗證的 Python 服務；不得盲目清理或新造通用刪檔引擎（§4.5.4、QA-30/31/42） |
| 5. P0 Launcher 驗收缺口 | 既有安裝入口已改變，但真人啟動原排在 P1-B | QA-27/P0 提前成為 OPT-04 必做冒煙驗收（正常安裝及回滾後重跑）；原 QA-27/P1-B 新清單真人驗收保留至 08（§6.4） |

**開工決策：主任交付本版及正式開工指令後，可開始 P1-01A 本機前置勘查，不能因此直接開始改程式。** 先執行 §7.1 與配套指令的 BR-01～09；全部 PASS 才從固定 main 建立指定本機 `feature/P1-work`（唯一 Git 寫入），不 checkout/switch、不設 upstream、不建 worktree。之後唯讀查閱原始碼，提交 BR 閘門、分支／main/HEAD/工作區狀態證據、§4.5.4 契約證據及 §5.4 交接表，不修改檔案、不 fetch/pull、不執行測試及實機下載。01A 報告經主任確認 PASS 並明示核准開工後，才能按 §7.2 重查並沿用該分支建立隔離 worktree、在未改產品程式前重跑基準；01B PASS 且主任核准下一階段後，才開始 OPT-01 實際程式施工。安全殘鎖、鎖所有權或傳統適配查證發現不成立時，先提出方案，不提前接 CLI。OPT-04 真實下載與官方 Launcher 使用另需核准及隔離環境。P1-B 仍待 OPT-04 全部 Windows 必做驗收 PASS 且主任明確核准；本次僅更新文件，尚未實際執行或驗收 01A；01A 條件式分支建立授權須由主任交付並啟動完整開工指令，其他階段仍不得自行開工。

### 0.3 v0.7 — 分支建立前提及 P1-01A 唯一授權例外

主任本次指定 P1 施工分支 `feature/P1-work`，從既有已驗收的本機 main 固定 commit `f0a4575523040c08e43e202b320aec3650811611` 建立。原 v0.6「01A 不建分支、01B 才建分支」調整為：主任正式交付開工指令後，01A 唯一 Git 寫入是 BR-01～09 全數 PASS 後的本機 branch ref 建立（以及 Git 自身必要的 ref/reflog）；不設定 upstream、不切換分支、不建立 worktree、不修改產品或文件、不執行 pytest/Ruff/Launcher、不得操作 GitHub。分支已存在或不安全時停工，不覆寫重建。其餘原有施工權限、原 16 個子階段和 QA-01～46 完全保留。

| ID | 建立前提 | 必須符合 |
|---|---|---|
| BR-01 | 工程及授權 | 確認 repo 確為 Minecraft-Tools、讀取 P1_Plan.md v0.7 與本指令 v0.3；主任已明確核准僅建立指定本機分支 |
| BR-02 | 目前分支與乾淨工作區 | 目前已在本機 main、不是 detached HEAD；HEAD 與 main 一致；git status --porcelain=v1 --untracked-files=all 無輸出（含 staged、unstaged、untracked）。其他分支或有變更時停工，不自行 checkout/switch/stash/clean |
| BR-03 | 已驗收基準 | 本機 refs/heads/main 完整 SHA 必須等於 f0a4575523040c08e43e202b320aec3650811611；確認該提交及所需勘查物件已在本機，不依賴遠端下載。若已更新或 SHA 不符，停止，由主任核准新的已驗收基準才可更改 |
| BR-04 | D8/R2 歷史保留 | FIX-001 R2 與 FIX-002 D8 的完整提交皆是 main 祖先（兩個 merge-base 檢查皆 exit 0）；不能只憑分支名稱或顯示的短 SHA |
| BR-05 | 無進行中的 Git 作業或競爭寫入 | 無 merge/rebase/cherry-pick/revert/bisect/sequencer、無已知其他程序同步／修改本 repo；如 IDE 自動同步或其他 writer 狀態不確定，先停工報告，不能強行終止或刪除 Git lock |
| BR-06 | 分支名稱及既有分支 | `feature/P1-work` 為合法分支名稱且不存在；Windows 下大小寫等價的名稱、父／子 ref 命名衝突、任何舊 P1 施工分支或未核准同用途分支均不得擅自覆蓋、重建或改名 |
| BR-07 | Worktree 隔離及預定路徑 | git worktree list --porcelain 已核對，無與 P1 衝突的現有 worktree；預定相鄰目錄 Minecraft-Tools-P1 不存在。不把其他工作區資料夾刪掉或重用 |
| BR-08 | 遠端界線 | 不 fetch/pull/push/ls-remote、不查 GitHub。若本機已有 origin/main，僅讀取該已快取 ref 與固定 SHA 的差異；不同或 ref 異常則停工回報，未存在則明白記錄「無本機快取 ref」；相同也只能說與本機已知快照一致，不能宣稱現今 GitHub main 已確認最新 |
| BR-09 | 執行前最後確認 | 上述各項均 PASS，工班在對話列出證據/結果後，於建立 ref 前重新檢查 main/HEAD/工作區、同名 ref 及 worktree/path，仍一致才執行唯一 Git 寫入；有任何中途變化先停工 |

**BR 閘門規則：** 任何一項 FAIL、BLOCKED 或無法驗證即禁止建立分支；回報阻擋原因及須由主任決策的事項，不擅自 checkout/switch/stash/reset/clean、fetch/pull、刪除 lock 或修改基準。全部 PASS 且主任已交付開工指令，准許建立指定本機分支，不須就同一次建分支另等第二次核准。BR-01～09 是 01A 內的行政／Git 安全檢查 ID，不是新增的 P1 Task 或產品 QA。主計畫與 P1-01A_施工指令.md v0.3 的檢查前提完全一致，實際執行按配套完整 PowerShell 指令，不能只執行單行 git branch 跳過檢查。

建立前後必須記錄 Git 命令、退出碼、repo、原始 HEAD、分支、main SHA、D8/R2 祖先、工作區/worktree 狀態及 BR 檢查結果。建立後驗 `feature/P1-work` SHA 等於 main/base、無 upstream、原 main/HEAD、工作區及 worktree 不變；這不代表原始碼或產品 QA PASS。01A 回報直接在對話中提交，不寫 repo；主任確認 01A 報告 PASS 並核准 01B 後才能沿用此已建立驗證的分支建隔離 worktree（§7.2），不得再建第二個 P1 分支。若已建立分支而後續勘查 BLOCKED，保留現況等主任決策，不能自行刪除、移動或重建 ref。

### 0.4 P1-UX-01 — Windows 雙擊安裝入口（2027-01-02 主任指示新增）

獨立子任務，來源為 P1-A 探索式回饋「指令太長」。不屬於原 16 個子階段，不改變其相依順序、QA-01～46 或任何閘門；OPT-04 未結案前 P1-B 仍 BLOCKED。

| 項目 | 內容 |
|---|---|
| 範圍 | `start/install.cmd` 與 `start/quick_install.py`：定位專案、檢查 Python ≥3.9、建立或沿用 `.venv`、安裝依賴；詢問版本；固定安裝 Minecraft＋Fabric Loader＋Fabric API 並新增官方 Launcher 設定；先 dry-run，輸入 Y 才安裝 |
| 邊界 | 呼叫既有 `mctools install` 進入點，不複製安裝／回滾演算法；以參數清單傳遞使用者輸入；保留原 CLI 與傳統下載器；不接 `--mods-config`；不加第三方啟動器、GUI 或管理員權限 |
| 失敗行為 | Python 缺少／過舊、`.venv` 損壞、依賴安裝失敗、預覽失敗、非互動輸入：停止且不安裝；不自動刪除既有 `.venv` |
| 驗收 | 首次與重複執行、Python 缺少／不符、錯誤版本、預覽失敗與取消、中文與含空格路徑、中斷後重跑、CLI 與傳統下載器回歸、Windows 雙擊實機操作（主任） |
| 交付 | 本機提交於 `feature/P1-work`；推送、合併 main 及 P1-B 另待核准 |

**相依關係：** 直接前置為 P1-OPT-03（復原確認層）及 OPT-04 已驗收的安裝流程；P1-A 結案納入本子任務，P1-B 不得早於 P1-A 通過。

**附屬驗收矩陣（不取代 QA-01～46；狀態截至 2027-01-02）：**

| ID | 項目 | 狀態 | 證據與限制 |
|---|---|---|---|
| UX-QA-01 | 檔案總管真人雙擊 | TODO | ShellExecute 啟動並進入版本輸入（自動化）；尚無滑鼠雙擊紀錄 |
| UX-QA-02 | 有效版本＋Y 完成安裝及 Launcher 設定 | TODO | 隔離目錄、注入按鍵已通過；待主任真人操作 |
| UX-QA-03 | 官方 Launcher 啟動該環境 | TODO | 待主任操作 |
| UX-QA-04 | 重複執行 | PASS | 隔離 REAL：新增 0、Profile 與遊戲檔不變、沿用 `.venv` |
| UX-QA-05 | 安裝中 Ctrl+C | PASS | 隔離 REAL（程式送出 Ctrl+C）：回滾 331 檔、結束碼 130 |
| UX-QA-06 | 強制關閉視窗後重跑 | PASS | 隔離 REAL：傳統主控台視窗關閉事件；Y 後復原完成。Windows Terminal 分頁關閉未測 |
| UX-QA-07 | 全新 Windows 未裝 Python | BLOCKED | 無全新環境；僅以限縮 PATH 模擬 |
| UX-QA-08 | 中文、空格、括號、& 路徑雙擊 | TODO | ShellExecute 啟動兩種路徑皆正常（自動化）；尚無滑鼠雙擊紀錄 |
| UX-QA-09 | ZIP 解壓縮後執行 | TODO | `git archive` ZIP 全新解壓可建立環境並完成安裝；下載 ZIP 的安全警告未觀察 |
| UX-QA-10 | 取消或預覽失敗 | PASS | 隔離 REAL：兩者皆未修改任何遊戲資料 |

**結案條件：** UX-QA-01～06、08～10 PASS；UX-QA-07 維持 BLOCKED 時須由主任明確決定是否限範圍交付。

### 0.5 v0.8 — P1-A 施工與驗收狀態（2027-01-02）

| 項目 | 狀態 | 說明 |
|---|---|---|
| 01A、01B、OPT-01～03 | PASS | 各階段紀錄見 Work.md |
| 雙 Python 全量、D8/R2 15 項、junction、Ruff、diff check | PASS | 各 401 passed |
| QA-27/P0 正常安裝及真人啟動 | PASS | 26.4 |
| QA-27/P0 復原後啟動 | 未執行 | 主任接受以檔案比對作替代證據；不是啟動驗收 |
| QA-37（P0 固定計畫） | PASS | 重跑新增 0；移除一檔後只補 1 檔 |
| QA-46 主要案例 | PASS | 正向、N、Ctrl+C、keep-partial、活躍鎖、舊格式鎖皆為 REAL |
| QA-46 預覽後替換、併發接手、回滾再中斷 | TODO | 僅自動化；是否需 REAL 由主任判定 |
| QA-30 傳統 Modrinth | PASS | 正向、重跑、下載中強制終止、拒絕與同意復原 |
| QA-31 Vanilla Tweaks | PASS（核准契約） | 依核准方案只列出暫存檔、不清理 |
| QA-33 非硬連結磁碟 | BLOCKED | 無 exFAT 等測試磁碟 |
| QA-34 | 部分 | 強制終止已實測；回滾中再中斷僅自動化；斷電未驗證 |
| QA-35、36 Linux/macOS | BLOCKED | 無設備 |
| QA-38 主任探索式測試 | TODO | 回饋：指令過長（UX-01）、中斷與鎖提示及模組查詢（UX-02） |
| P1-UX-01 | TODO | 見 §0.4 矩陣 |
| P1-UX-02 | TODO | 見 §0.6 |
| P1-A 整體 | **未通過** | P1-B 維持 BLOCKED，須全部必做項目通過或經主任裁定，並明確核准 |

### 0.6 P1-UX-02 — UX-01／QA-38 探索式缺陷修復（2027-01-02）

**直接前置：** P1-UX-01。**施工順序：** UX-D03 → D01 → D02 → D04 → 完整回歸 → 文件與提交。不重寫回滾引擎、不放寬鎖定與歸屬判定、不接 `--mods-config`。程式基準 `f2535b3`，實作提交 `31b7307`。

| 缺陷 | 修復策略 | 驗收條件 | 狀態 |
|---|---|---|---|
| UX-D01 Ctrl+C 批次提示與中斷生命週期 | `.cmd` 單一解析區塊；回滾期間延後處理 Ctrl+C；外層等待子程序 | 安裝前／中、回滾期間中斷、關閉視窗後重跑；程序、交易、鎖與檔案符合安全契約 | 自動化 PASS；安裝入口實機 TODO |
| UX-D02 復原清單與雙擊體驗 | 雙擊入口 `[Y/D/N]` 摘要；空白不同意；復原與安裝分開同意；CLI 不變 | 大量清單摘要、D 不寫入、拒絕不復原、預覽後變更阻擋 | 自動化 PASS；實機 TODO |
| UX-D03 活躍鎖提示（高） | 依 active／stale／unknown 分訊息，不建議刪鎖；README 修正 | 活躍、殘鎖、未知、舊格式、併發；不刪活躍鎖 | 自動化 PASS；雙視窗實機 TODO |
| UX-D04 wi-zoom 404 | 查 Modrinth 官方 API；不擅自替換 | 正確識別值成功、無效值回報、無相容版本分類、其他模組不變 | 分類測試 PASS；**識別值 BLOCKED**（專案 `o7DitHWP` 公開查詢 404，待主任決定移除或替換） |

**回歸（實作提交）：** Python 3.9／3.12 各 428 passed，D8/R2 15、junction、Ruff、diff check 通過。未下載遊戲檔案。

**未結案：** 真實主控台端到端情境（下載中 Ctrl+C、關閉視窗、復原選單、雙視窗）因測試中止，沒有有效結果；提示畫面的 Ctrl+C 無法由測試工具模擬，待真人操作。README 的手動改名步驟已移除。

**契約變更（主任 2027-01-02 指示「必須修」）：** 舊格式或損壞的鎖檔原一律阻擋（QA-32）。現改為：鎖檔修改時間早於本次開機超過 120 秒、且 guard 未被持有時，視為原寫入者已結束，仍須使用者同意才接手；本次開機後寫下的、或無法取得開機時間者，維持阻擋。仍不以 PID 判斷。限制：開機時間依系統時鐘推算，時鐘被大幅往後調整時此判斷可能失準；尚無重新啟動後的實機驗收（TODO）。

**QA 矩陣影響：** QA-32、43、46 的鎖與復原自動化案例維持 PASS，新訊息與摘要尚無 REAL；QA-38 仍 TODO（已回饋四項，即 D01～D04）；P1-UX-01 仍 TODO（§0.4）；P1-A **未通過**。

## 1. 開發目的與範圍

保留現有兩種操作模式，在 P0 已能安裝 Minecraft、Fabric Loader、Fabric API 並以官方 Launcher 啟動的基礎上，把現有 `mods.json` 整合至第二種「懶人包安裝指令」。同一份模組清單可服務熟手與新手，避免維護兩份清單。

- 第一種（傳統互動式）：原指令、設定檔路徑、下載資料夾、正常結果分類及報告均維持；玩家自行放入模組，未列出的依賴仍以提醒為主。P1-A 先施工經核准的最小防護補強（§4.4～4.5），不把傳統模式改成懶人包嚴格整體相依策略。
- 第二種（懶人包）：使用者明確選用模組清單，程式統一規劃遊戲、Loader、Fabric API、指定模組及必要相依性，驗證後部署至既有獨立 instance，選用官方 Launcher Profile。
- 原有 P0 指令行為維持；沒有指定新參數時不會突然安裝整份清單；既有入口仍適用 P1-A 防護與復原確認。
- 帳號登入、授權及遊戲啟動仍由 Minecraft 官方 Launcher 負責，不導入 Microsoft 登入、憑證或自製啟動器。
- 不做 GUI、CurseForge、Forge/NeoForge、世界同步、自由命名多 instance、整合包匯入匯出、無人值守更新或自動刪除舊模組。這些可另立 P1 後續子項／P2。

## 2. 現況勘查（AS-IS）

前版及前次五層防護複核由 GitHub API 直接讀取 `main` 的固定 commit `f0a4575523040c08e43e202b320aec3650811611`。以下 blob SHA 是檔案內容識別值，**不是分支 commit SHA**；來源連結固定於該 commit。工程／QA 文件記載的 Windows 測試由工班及使用者先前執行，本次只做靜態複核；未操作本機遊戲目錄、未重新跑 Windows 測試、未改動 GitHub。施工前應在本機核對 SHA 與環境，若基準已變更先停止重新勘查。

### 2.1 目前可保留的產品入口與能力

| 項目 | 原始碼證據 | 現況 |
|---|---|---|
| 傳統下載 | `cli/mods.py:145` 之 `run(config_path)`、README | `load_config` → 互動詢問 → `repository_dir / game_version` → `process_mod`；保存 installed.json、download_report.json |
| 共用清單 | `mods.json` | 17 個模組，含 fabric-api、architectury-api、cloth-config、fabric-language-kotlin、malilib 等；loaders=[fabric]、version_types=[release]，repository_dir 為 Downloads |
| 懶人包 | `cli/install.py:20,66,129` | argparse；`build_plan` → `add_fabric` → `add_fabric_api`；`--add-profile` 才寫 Launcher |
| 依賴解析 | `services/dependency_resolver.py:21,58,80,147` | 已有 required 遞迴、pin、專案 ID 去重、incompatible、循環記錄；optional/embedded 不下載；D8 已修：每輪重算仍可達的 required_versions、撤銷 stale pin，重複 pin 狀態停止；整份清單 canonical 整合仍待 P1 |
| 模組計畫 | `services/mod_manager.py:248–271` | 目前 `add_fabric_api` 只以 fabric-api 為根解析；將 JAR 映射至 FileTask / records |
| 完整性及回滾 | `version_manager.py:162,234,286`；`install_transaction.py:81,113,145,187,230,310` | 檔案比對、磁碟檢查、鎖、journal、hash、回滾、keep-partial、交易接續；R2 已修：同目錄 .pending、硬連結正式發布、寫 .published、確認 samefile/size/hash 後回滾；新交易 staged 標記，暫存連結仍在時比對 samefile，舊交易依舊規則 |
| 安裝紀錄 | `mod_manager.py:296,310,319` | 舊版衝突、其他 JAR 提醒、installed.json 合併；目前直接項目鍵為 fabric-api，依賴項鍵為 project ID |
| Loader 檢查 | `loader_requirements.py:62,77` | 下載後讀 JAR 根層 fabric.mod.json，檢查 Loader 版本需求；並非完整 mod ID / 遊戲 / Java / 模組版本相容性驗證 |
| Launcher | `launcher_manager.py` ｜ `cli/install.py:129` | 遊戲檔案成功提交後才另行建立 Launcher 設定；Profile 寫入失敗回傳非零、保留完整遊戲檔案，重跑可補上 |
| Package | `pyproject.toml` | Python >=3.9、setuptools、requests、argparse、pytest、ruff；沿用，不在 P1 改工具鏈 |


### 2.2 基準驗收、D8/R2 結案證據與剩餘風險

**版本鏈與狀態（已完成的前置工程，不列為 P1 待修缺陷）：**

| 里程碑 | Commit / 證據 |
|---|---|
| P0 合併 main | [8f27fba](https://github.com/royee0503/Minecraft-Tools/commit/8f27fba) |
| 修復前基準 | [622ee2775c5b92afaebc05d8e1049309216e5150](https://github.com/royee0503/Minecraft-Tools/commit/622ee2775c5b92afaebc05d8e1049309216e5150) |
| FIX-001 R2 | [c1fd2e73f771ee75fe4fc090a074ea1252b26b9d](https://github.com/royee0503/Minecraft-Tools/commit/c1fd2e73f771ee75fe4fc090a074ea1252b26b9d) |
| FIX-002 D8 | [d9f2d47d51553f72fc436a9e6d09757a79a64d44](https://github.com/royee0503/Minecraft-Tools/commit/d9f2d47d51553f72fc436a9e6d09757a79a64d44) |
| 前置修復分支最終提交 | [cafa37a4c85340dab3db3e8a217a373f8cb3fd35](https://github.com/royee0503/Minecraft-Tools/commit/cafa37a4c85340dab3db3e8a217a373f8cb3fd35) |
| 前置修復合併 main | [adf4640](https://github.com/royee0503/Minecraft-Tools/commit/adf4640)，--no-ff |
| P1 施工基準 | [f0a4575523040c08e43e202b320aec3650811611](https://github.com/royee0503/Minecraft-Tools/commit/f0a4575523040c08e43e202b320aec3650811611)，補記合併工程；舊分支已刪除，提交未丟失 |

補丁包 v0.3 SHA256SUMS 17/17 相符，兩次 `git am` 形成獨立提交；兩份 patch 共變更 5 個檔案（+215 / −41），main 對應五個 blob SHA 與先前補丁驗證輸出一致。原 P0 D1–D7、R1 決策及舊驗收保留於歷史紀錄；過往 BLOCKED 或 FAIL 不代表本次結果。

| 項目 | 已記錄的實測／查核結果 | 性質 |
|---|---|---|
| 原始 P0 main（622ee27） | Windows Python 3.12：279 PASS | 工班測試紀錄 |
| FIX-001 R2 | 286 PASS；交易單元測試 26 PASS；R2 專項 7 PASS | 工班測試，含 NTFS 子程序故障注入 |
| FIX-002 D8 與最終回歸 | 294 PASS；resolver 單元測試 35 PASS；D8 專項 8 PASS；合計專項 15 PASS | Windows Python 3.12.10、pytest 9.2.0 |
| Python 3.9 相容性 | 294 PASS、0 FAIL、0 SKIP；專項 15 PASS；Ruff PASS | Windows Python 3.9.25/pytest 8.4.2，在 f8f2c17 執行；後續僅文件／合併 |
| NTFS junction | 單獨 1 PASS，完整測試無跳過 | 真實 Windows 檔案系統 |
| Ruff / git diff --check | PASS；合併推送前再次 294 PASS | Work.md |
| 補充 Launcher 預覽 | --add-profile --dry-run 結束碼 0；兩個設定檔的 SHA-256／存在狀態不變 | REAL，取代早先 BLOCKED |
| 隔離目錄真實安裝 | 5492 個檔案，約 621.8 MB，交易 committed，無 .pending/.part/lock | 使用者實機 26.4.1 |
| 強制終止及真實回滾 | 先因殘鎖拒絕，確認程序停止、手動解鎖後回滾 1 交易、移除 2783 個檔案；.mctools 外無殘留 | 使用者實機；精確中斷窗口另有專項故障注入證明 |
| 實際新增 Profile、啟動遊戲 | PASS；既有設定備份，Minecraft 26.4.1 / Fabric Loader 0.20.1 / Fabric API 0.170.1+26.4.1，建立並進入世界 | ACCEPTANCE，使用者實機及 log 查核 |
| Linux 補丁複核（非本輪） | 293 PASS、1 NTFS junction SKIP；15 專項全過、Ruff PASS | v0.3 REVIEW.md；不能等同 Windows 或 Linux 實機驗收 |

**D8（已結案）：** 舊 resolver 保留不再有效的 pin，A 要 Q/P、P2 要 Q1，B 指定 P1（P1 要 Q2）時誤報衝突。FIX-002 移除舊 _Repin 流程，每輪記錄仍可達的 required_versions、重算 active pins，撤銷失效限制；重複版本限制狀態停止，真衝突仍拒絕。原問題、根順序 permutation、撤銷指定版本、暫時衝突及反覆切換八項已通過。P1 的新工作是 canonical slug/ID、完整根集合、版本歸屬驗證、確定性及複合相依圖回歸；不是重複修 D8，也不宣稱為通用版本範圍求解器。

**R2（已結案）：** 舊實作在建立正式檔案與記 .published 之間遭強制終止會失去歸屬證據。FIX-001 使用同目錄 .pending、os.link 發布、寫 .published 後移除暫存連結；回滾時在暫存連結存在情況以 samefile 檢查身分，並驗證大小／hash。七項新增測試覆蓋真子程序退出、文件中斷、外部修改／替換、硬連結失敗及後續交易接手。P1 的新工作是把此保護完整接入多 JAR 的同一交易、record、metadata 檢查與 keep-partial／重跑，不另造 journal/回滾框架。

**README 複核：** [中文 README](https://github.com/royee0503/Minecraft-Tools/blob/f0a4575523040c08e43e202b320aec3650811611/README.md#L315-L336) 及 [英文 README](https://github.com/royee0503/Minecraft-Tools/blob/f0a4575523040c08e43e202b320aec3650811611/README_EN.md#L318-L339) 已移除 D8/R2 原未修缺陷及個別 P1 待辦；P1 的 mods.json、模組部署、完整依賴解析、Fabric API 去重、多模組回滾與 QA 仍規劃中。硬連結需求、舊交易與相依解析限制仍正確保留，無需為本次更新重改 README。

**仍需保留的風險及 P1 閘門：**

- 目標檔案系統與權限必須支援硬連結（Windows NTFS 已驗收；exFAT/FAT32 不支援）。硬連結失敗應明確停止，不允許退回不保留歸屬證據的發布機制；真實非硬連結磁碟測試未做，僅有 MOCK。
- 舊 P0（硬連結前）中斷已遺失歸屬資訊者不能追溯補回；舊開發版 879e3a1（含）以前的交易不支援回滾（R1）。未知檔案不刪；同 mod ID / 不同版本須阻擋並提示使用者人工處理。
- 新交易強制終止仍可能殘留 lock；目前歷史做法為確認無 mctools writer 後手動清除，再執行 rollback。P1-A 正常安全復原改為 CLI 確認後自動呼叫既有 Python 回滾函式（§4.5）；鎖擁有者不明或活躍時必須阻擋，不把 Y 當成解鎖授權。斷電耐久性未驗證，不把程序終止與斷電混為一談。
- Modrinth resolver 處理指定 version ID，非一般版本範圍 solver；extra_jars 目前僅提醒未列入計畫的 JAR，installed.json 可能有 slug/ID 混用，仍須進行 canonical、跨 JAR mod ID 和 alias 檢查。
- P0/P1 保留兩段式提交（遊戲交易、Profile 獨立交易）；Profile 失敗非零且保留完整遊戲，重跑可補 Profile。
- macOS/Linux 真人驗收、真實非硬連結磁碟、真實斷電均未驗證；QA_Report.md 的 mc-test 重跑新增 0 個未提供輸出，P1 QA-25 仍須實測。真實模組清單安裝、P1 所有新功能 QA 均尚未完成。

### 2.3 快照識別與查核連結

| 檔案（main 固定 commit） | Blob SHA |
|---|---|
| [README.md](https://github.com/royee0503/Minecraft-Tools/blob/f0a4575523040c08e43e202b320aec3650811611/README.md) | b86a97aff124bb01c593df6ef527985545a10c12 |
| [README_EN.md](https://github.com/royee0503/Minecraft-Tools/blob/f0a4575523040c08e43e202b320aec3650811611/README_EN.md) | 03fb69853c6747ecafa4a6ba400c1e600f5999df |
| [mods.json](https://github.com/royee0503/Minecraft-Tools/blob/f0a4575523040c08e43e202b320aec3650811611/mods.json) | b7330ea35cc7971890abb76fb9808b456040a003 |
| [pyproject.toml](https://github.com/royee0503/Minecraft-Tools/blob/f0a4575523040c08e43e202b320aec3650811611/pyproject.toml) | af48805968d058799fe94d219c1a01a999fe8192 |
| [src/minecraft_tools/cli/install.py](https://github.com/royee0503/Minecraft-Tools/blob/f0a4575523040c08e43e202b320aec3650811611/src/minecraft_tools/cli/install.py) | f8249802ce10fb9a346e0bb3ca6880bf59b19bc6 |
| [src/minecraft_tools/cli/mods.py](https://github.com/royee0503/Minecraft-Tools/blob/f0a4575523040c08e43e202b320aec3650811611/src/minecraft_tools/cli/mods.py) | e69b5709b3f0d9e0b29484570ff8edb8fab2a07e |
| [src/minecraft_tools/services/mod_manager.py](https://github.com/royee0503/Minecraft-Tools/blob/f0a4575523040c08e43e202b320aec3650811611/src/minecraft_tools/services/mod_manager.py) | c33de9fbed89bb02bd0d249d732ccf9a0f34bb10 |
| [src/minecraft_tools/services/dependency_resolver.py](https://github.com/royee0503/Minecraft-Tools/blob/f0a4575523040c08e43e202b320aec3650811611/src/minecraft_tools/services/dependency_resolver.py) | c0215cae592acbefbbc2ff6df680609a60069306 |
| [src/minecraft_tools/services/version_manager.py](https://github.com/royee0503/Minecraft-Tools/blob/f0a4575523040c08e43e202b320aec3650811611/src/minecraft_tools/services/version_manager.py) | a522d6eb1b4f6e99bc65a4170af55b30a1607d29 |
| [src/minecraft_tools/services/install_transaction.py](https://github.com/royee0503/Minecraft-Tools/blob/f0a4575523040c08e43e202b320aec3650811611/src/minecraft_tools/services/install_transaction.py) | 94466631e90ca1c3c43e175c8592b9fc493fba7f |
| [src/minecraft_tools/services/loader_requirements.py](https://github.com/royee0503/Minecraft-Tools/blob/f0a4575523040c08e43e202b320aec3650811611/src/minecraft_tools/services/loader_requirements.py) | c56248ef70afca552a58c6e96a84e0527fba7b3b |
| [src/minecraft_tools/services/launcher_manager.py](https://github.com/royee0503/Minecraft-Tools/blob/f0a4575523040c08e43e202b320aec3650811611/src/minecraft_tools/services/launcher_manager.py) | 965530e25cd2b2c9b5b275c7b72ec661d9929abb |
| [src/minecraft_tools/core/config.py](https://github.com/royee0503/Minecraft-Tools/blob/f0a4575523040c08e43e202b320aec3650811611/src/minecraft_tools/core/config.py) | eb5413ee33c814edc3813c37b042d487a133de83 |
| [src/minecraft_tools/providers/modrinth.py](https://github.com/royee0503/Minecraft-Tools/blob/f0a4575523040c08e43e202b320aec3650811611/src/minecraft_tools/providers/modrinth.py) | b9298ae903675c904dc09258022aa4e3a74a496f |
| [src/minecraft_tools/models/install.py](https://github.com/royee0503/Minecraft-Tools/blob/f0a4575523040c08e43e202b320aec3650811611/src/minecraft_tools/models/install.py) | fb0ab609268260ae2d2842ff198320021c5c8806 |
| [src/minecraft_tools/models/mods.py](https://github.com/royee0503/Minecraft-Tools/blob/f0a4575523040c08e43e202b320aec3650811611/src/minecraft_tools/models/mods.py) | 43ed8ca1cd1f2c72dd2f6dbfc42eb1a51d5b21ec |
| [tests/unit/test_dependency_resolver.py](https://github.com/royee0503/Minecraft-Tools/blob/f0a4575523040c08e43e202b320aec3650811611/tests/unit/test_dependency_resolver.py) | 05d4938610f9b46549de704fa08bc7a49e862dce |
| [tests/unit/test_transaction.py](https://github.com/royee0503/Minecraft-Tools/blob/f0a4575523040c08e43e202b320aec3650811611/tests/unit/test_transaction.py) | e3415568b4762e6964a4579215d12268e1808d9f |
| [tests/unit/test_qa_defects.py](https://github.com/royee0503/Minecraft-Tools/blob/f0a4575523040c08e43e202b320aec3650811611/tests/unit/test_qa_defects.py) | 4f6dbbb8572db86e4d972a01e72e97610f0cb997 |
| [tests/integration/test_install_cli.py](https://github.com/royee0503/Minecraft-Tools/blob/f0a4575523040c08e43e202b320aec3650811611/tests/integration/test_install_cli.py) | f12567e2852f01589c2c9880833cfddfdff64be4 |
| [docs/Work.md](https://github.com/royee0503/Minecraft-Tools/blob/f0a4575523040c08e43e202b320aec3650811611/docs/Work.md) | ff0902251816c4ed21362b0c0853e546f0f66992 |
| [docs/QA_Report.md](https://github.com/royee0503/Minecraft-Tools/blob/f0a4575523040c08e43e202b320aec3650811611/docs/QA_Report.md) | c67d18bfeaafde7f1a37aa3e9f81ff1922ccbdd1 |

User/AI 的實機、補測及合併歷史以兩份 docs 為準；本次未執行 Windows 主機測試。

### 2.4 五層防護複核與剩餘待辦（v0.4 歷史複核，v0.5～0.6 分階段追蹤）

依前次唯讀檢查的同一 main 快照：輸入、操作、邏輯、故障防護、交易回滾五層皆已有實作；294 PASS 是歷史 Windows 回歸，不代表所有入口或異常均驗收。下列 DEF ID 是防護與驗收追蹤項（不是重新開啟 D8/R2，也不是已重現的新缺陷）。優先級：P1 必做 = Windows 正式 P1 交付閘門；環境驗收 = 需設備及核准、未執行即 BLOCKED，不能宣稱該環境通過。所有狀態均為待施工／待驗收，已有局部 PASS 仍保留。

| ID | 現況／原始碼證據 | P1 目標及優先級 | 施工階段／QA |
|---|---|---|---|
| DEF-01 輸入降級 | cli/mods.py:106–142、core/config.py:53–63；Modrinth 清單不可得時僅以安全資料夾格式驗證，abc 可能通過；清單可得及材質包入口已有拒絕機制 | P1 必做：驗證來源與失敗狀態明確；離線不得以未驗證版本開始下載或寫入；保留正常版本、快照及取消語意 | P1-A OPT-01/04；P1-B 03A、02A、03B、06B / QA-29 |
| DEF-02 傳統下載交易 | cli/mods.py:145–198、services/mod_manager.py:151–230；單檔不覆蓋、checksum、installed.json 及 Ctrl+C 紀錄已存在，但未使用 install transaction/lock；Vanilla Tweaks 有獨立 ZIP 暫存機制 | P1 必做：經 01A 核准後以傳統語意接入同目錄互斥、可恢復紀錄、受控暫存與明確復原；三入口逐一核准資料／交易範圍與安全復原適配（§4.5.4），不自動刪既有檔案 | P1-A OPT-02/03/04；P1-B 03A、05、06A、03B、06B / QA-30、31 |
| DEF-03 殘 lock | install_transaction.py:41–56；以排他建立 lock、正常退出清除、強制終止後提示人工清除 | P1 必做：安全辨識活躍／不確定／已停止 writer、復原指引及重跑測試；新受控 Windows 交易的可證明殘鎖須可安全接手（不要求手打指令）；活躍／未知／舊證據不足一律阻擋，人工復原僅例外；§4.5.4 | P1-A OPT-02/03/04；P1-B 05、06A、06B / QA-32 |
| DEF-04 不支援硬連結 | install_transaction.py:113–125；已 fail-closed，MOCK PASS，真實非 NTFS/無硬連結磁碟未驗收 | P1 必做 MOCK 與環境驗收 REAL：Windows NTFS 正常、可確認不支援硬連結的隔離磁碟（例 exFAT）拒絕且無錯誤正式檔；其他檔案系統以能力判定 | P1-A OPT-02/04；P1-B 06A、07 / QA-18、33 |
| DEF-05 故障耐久性 | R2 強制終止及 NTFS 回滾 PASS；斷電／OS 崩潰耐久性未知，不能以 os._exit 代替 | P1 必做故障注入；環境驗收僅於可拋棄 VM 或專用測試磁碟模擬非正常斷電，不操作使用者實機；未證明不聲稱斷電安全 | P1-A OPT-02/04；P1-B 06A、06B、07 / QA-19、20、34 |
| DEF-06 跨平台 | Windows Python 3.9/3.12 PASS；先前 Linux 293 PASS/1 NTFS SKIP 僅補丁複核；macOS/Linux 真實安裝與 Launcher 未驗收 | 環境驗收：各平台獨立執行 pytest、Ruff、隔離 install/rollback、官方 Launcher 實機；未 PASS 不宣稱完整支援 | P1-A OPT-04（既有流程，依設備）；P1-B 07、08 / QA-35、36 |
| DEF-07 可重入 | P0 曾有重跑零下載紀錄；最新 mc-test 重跑輸出未提供；完整 P1 新清單尚未安裝 | P1 必做 REAL：固定同一清單及解析結果，重跑新增 0 個；移除本次測試建立的單一檔案再重跑僅補欠缺；保留原世界與紀錄 | P1-A OPT-04（P0 固定計畫）；P1-B 06B、07（新清單） / QA-25、37 |
| DEF-08 探索式測試 | 已具輸入、鎖、checksum、衝突、回滾基礎；規格外操作組合仍待驗 | P1 必做：不讀 README、錯誤輸入、錯誤順序、取消／重跑、同時執行、外部變更；新缺陷先重現、分類、補測再修 | P1-A 01B、OPT-04；P1-B 06B、07、08 / QA-38 |
| DEF-09 互動式回滾 | 既有 FIX-001/R2 journal/rollback 已驗收；重啟後復原的 CLI 使用體驗待優化 | P1-A 必做：偵測前次未完成交易、顯示實際受控範圍、[Y/n] 同意後直接呼叫既有 Python rollback；拒絕／取消／不安全不得寫入或安裝；§4.5 | OPT-03、OPT-04 / QA-39～46；P1-B 03B、06B、07、08 回歸 |

其他原有 P1 工作（canonical identity、多根 resolver、全套 JAR metadata、Fabric API 去重、多 JAR 回滾、官方 Profile 及舊 journal）繼續由 QA-01～28 驗收；不以新增 DEF 項取代。未知歸屬的舊檔案不可追溯補證，D8 仍不是一般版本範圍 solver；如超出契約須另行設計。來源：固定 commit 的上述程式碼、§2.3 的 Work/QA_Report，以及前次五層防護靜態複核；本次只更新文件，未重新跑測試。

## 3. CLI 需求（TO-BE，待使用者核准）

維持既有 P0 指令與正常使用方式（P1-A 安全補強見 §4.4～4.5）：

```powershell
python modrinth_downloader.py
python vanillatweaks_downloader.py
mctools install 26.4.1 --loader fabric --add-profile --dir "$env:APPDATA\.minecraft"
```

P1-B **提議的新參數**（尚未存在，施工完成前不得寫成已支援指令）：

```powershell
# 先預覽，確認清單與相容性；請先關閉 Launcher
mctools install 26.4.1 --loader fabric --mods-config .\mods.json --add-profile --dir "$env:APPDATA\.minecraft" --dry-run

# 核准預覽計畫後才實際安裝
mctools install 26.4.1 --loader fabric --mods-config .\mods.json --add-profile --dir "$env:APPDATA\.minecraft"
```

測試環境用獨立目錄：

```powershell
mctools install 1.21.1 --loader fabric --mods-config .\mods.json --dir D:\mc-test-p1 --dry-run
```

版本僅為示例，以官方資料存在及模組相容性為準。使用者先在官方 Launcher 完成登入，正式安裝目標須經其確認。

### 3.1 參數與設定契約

| 項目 | 建議行為 |
|---|---|
| `--mods-config PATH` | 顯式提供；相對於呼叫時工作目錄；僅與 `--loader fabric` 併用；未提供時維持 P0 正常使用語意（沿用已通過 P1-A 的 §4.4～4.5 安全補強） |
| `mods[].project` | 必填非空、去除空白，僅有效 slug / ID；異常項目在部署模式中整體失敗，不默默忽略 |
| `mods[].name` | 選用顯示名稱，不作為識別或唯一路徑 |
| `loaders` | 自動部署限定 Fabric；若設定未包含 fabric 或包含其他 loader，明確錯誤，請使用者調整 |
| `version_types` | 白名單 release/beta/alpha；預設 release；Fabric API 自動預設維持 release；若使用者要求不同政策，明確報錯或由人工決定，不偷偷降級。建議 P1 首版懶人包整份清單限定 release，其他類型仍可用傳統模式 |
| `repository_dir` | 僅第一種下載器使用；第二種明確顯示忽略此欄位，使用 `--dir` 和獨立 instance |
| `--no-fabric-api` | P0 相容：不自動加 Fabric API。P1 配合清單時，若使用者顯式列出 API 或其他根需要它，建議明確拒絕組合並提示移除 flag；不能靜默忽略必要依賴或裝兩份 |
| `--loader-version` | 維持指定版本；不自動更換 Loader |
| `--add-profile` | 選用且只新增；不指定不寫 Launcher；若兩種設定檔並存沿用 `--launcher-file` |
| `--dry-run` | 查詢、規劃、讀取既有狀態，不建立檔案、JAR、lock、journal、備份；回報乾跑無法讀取尚未下載的 JAR metadata；如有未完成交易只預覽待復原項目及阻擋原因，不詢問 Y、不得回滾 |
| `--keep-partial` | 保留本次執行明示保留部分內容的既有語意及交易證據；下一次正常安裝若需復原，先依 §4.5 確認，不靜默刪除或混入新交易；不讓不完整安裝顯示為完整成功 |
| 結束碼 | 0 完成／預覽無已知衝突；1 失敗、部分完成或拒絕復原（正常安裝未完成）、2 argparse 參數錯誤、130 使用者 Ctrl+C；不顯示未捕捉的預期例外 traceback |

### 3.2 尚未更新與清單衝突政策

採 **嚴格預設**：任何要求的根模組沒有符合版本、必要依賴缺失、版本互斥、API 異常、同 mod ID 或同路徑衝突時，停止整份懶人包，不偷偷省略或換版本；下載前能判斷的問題必須在規劃時發現。傳統模式繼續保有「尚未更新」單項結果，允許其他模組下載。P1 不新增 skip-missing / force / replace flags；若日後確有需求，再設計明示可選根模組的策略。

## 4. 目標設計及 Integration Matrix

不重寫 P0 系統或重新套用 FIX-001/002。整合現有 resolver、plan、download、transaction 等已修能力，保留 Python 3.9 支援與 requests。不得將互動下載 CLI 的 I/O 直接接進自動安裝流程。P1-A 的使用者詢問放在 CLI／流程協調層，服務層維持可獨立測試的既有 Python 回滾函式；P1-B 共用同一確認及安全交易契約。

```text
mods.json → core/config.py（共用基本讀取 + 部署專用驗證）
              ├─ cli/mods.py → process_mod → repository_dir/<version> （保留介面；補強 §4.4）
              └─ cli/install.py --mods-config
                    → version_manager.build_plan → loader_manager.add_fabric
                    → mod_manager.add_configured_mods（擬新增）
                      → dependency_resolver.resolve（整體根集合）
                      → 一份 InstallPlan（tasks / records / mod metadata）
                    → inspect（既有檔案、record、journal、重複 mod ID）
                    → 前次未完成交易？（P1-A §4.5；同意後既有 rollback）
                    → version_manager.install（同一遊戲檔案交易）
                    → launcher_manager.add_profile（成功後選用）
```

| 模組 / 檔案 | 作法 | 輸入 → 輸出 | 驗收 |
|---|---|---|---|
| `cli/install.py` | P1-A 先接入復原確認／退出；P1-B 新增參數，共用現有 P0 流程；讀取部署設定、顯示來源、根集合、相依性與衝突 | args → plan → result | 無新參數正常行為不變；異常復原遵守 §4.5 |
| `core/config.py` | 重用 load_config；加部署專用嚴格驗證；傳統模式保留單項結果，補強非法／未知版本及 API 失敗的安全處理（§4.4） | PATH → validated deployment config | 格式異常與欄位衝突在網路／寫入前拒絕 |
| `services/dependency_resolver.py` | 重用已修 D8 的有效 pin 重算；整合全根集合、canonical ID、版本歸屬、確定性 | roots, game, loader, policies → Resolution | 同一可行案例與根順序無關；真衝突與未能確認的解明確失敗；15 個既有專項中的 D8 8 案不退化 |
| `providers/modrinth.py` | 沿用 get_project_versions / get_version / get_project_names；必要時補 canonical lookup/cache | slug / ID → canonical metadata | slug 與 ID 一致、API 格式錯誤可控 |
| `services/mod_manager.py` | 擴充 `add_configured_mods`；`add_fabric_api` 作相容包裝，復用映射器 | Resolution → FileTask/records | Fabric API、依賴、根去重；不重複 append |
| `models/install.py` / `models/mods.py` | 有必要才增欄位，例如 canonical ID、version ID、來源類型及驗證資訊；保持既有呼叫相容 | Resolution / InstallPlan | 一個專案一個版本；舊測試不放寬 |
| `services/loader_requirements.py` | 重用 Loader 檢查；對模組 metadata 無法確認採 fail-closed；補 mod ID 與已知版本條件檢查 | 安全讀取 JAR metadata → compatibility result | 不相容不進正式提交 |
| `services/version_manager.py` | 擴充 inspect 與下載前後驗證；所有模組在既有交易內走 checksum | plan + root → 安裝結果 | 失敗回滾、既有資料不動 |
| `services/install_transaction.py` | 重用 FIX-001 的 Transaction.create、staged journal、同目錄 .pending/硬連結及 lock、backup、rollback；整合多 JAR | 變更集合 → ownership / status | 硬連結不支援時停止、保留未知歸屬；回滾不破壞成功交易；R2 7 案不退化，額外 schema 變更需核准 |
| `services/launcher_manager.py` | 沿用；僅完整遊戲部署成功後建立設定 | version_id, root → profile | 原有 Profile、存檔不變 |
| `cli/mods.py`、根下載腳本、Vanilla Tweaks | 保留入口與正常語意；按 §4.4 核准後做最小安全補強 | 原 CLI → 原下載結果及安全復原 | 原指令、取消、報告、目錄相容；QA-29～31 通過 |
| tests / docs | 擴充測試及文件，沿用 README / README_EN、Work / Architecture / Integration Matrix | QA 證據 → 核准 | 不宣稱未實作功能 |

### 4.0 施工介面依賴與前置契約

P1-01A 應先確認下列介面；P1-01B 將既有 P0 行為鎖定為基準；P1-A OPT-01～04 優化並驗收既有路徑，通過後 P1-B 03A、02A、02B、04、05、06A、03B、06B 採服務先行、CLI 後接入的順序。

| 生產者 → 消費者 | 須先交付的契約（建議，不固定新函式名） |
|---|---|
| 部署設定 → canonical lookup / resolver | 已驗證的 roots、loader、version_types；只在呼叫者選用清單時啟用；不處理實際安裝 |
| provider canonical lookup → resolver | slug/ID 可辨識為同一專案，候選／指定版本與專案身份一致，錯誤可控；傳統下載器 API 介面不破壞 |
| resolver → plan mapper | 單一有效 Resolution、active required edges、選定 project_id/version_id/file_info、來源與循環報告；無解不回部分解 |
| plan mapper → metadata/衝突檢查 | 唯一 FileTask、預期 record 與 instance 路徑；read-only 的 alias/舊檔檢查；輸出足夠資訊比對 JAR 身分 |
| metadata/衝突檢查 → transaction | 風險辨識及驗證結果；能獨立檢查完整候選 JAR 集合及既有 JAR；不得先提交正式紀錄 |
| transaction → CLI | 明確完整成功／失敗／保留部分內容狀態；交易與鎖範圍、已驗證檔案所有權、record 提交次序；無需 CLI 才能單元測試 |
| CLI → Profile / E2E | 只在遊戲交易成功後才新增 Profile；dry-run 全程唯讀，Profile 失敗回傳 1 可重跑；確認所有對外參數已接入 |

P1-A 的服務先行交接另見 §4.5.4、§5.4。以下規格是邏輯資料契約，不指定新函式名、類別或持久欄位，實際介面以 01A 證據為準。

| 生產者 → 消費者（P1-A） | 最低可驗收交付 |
|---|---|
| OPT-01 已驗證的既有入口 → OPT-02/03 | 入口種類、已正規化且界內的目標、既有參數／取消語意；非法／未知版本或路徑不觸發交易寫入 |
| OPT-02 復原預覽服務 → OPT-03 | 唯讀判定無遺留、可復原、阻擋；交易識別／來源、已驗證目標、待刪/待還原/保留項、大小/數量、鎖分類與阻擋原因、可供鎖後重新比對的快照識別；無 I/O 提問、無寫入 |
| OPT-02 安全執行服務 → OPT-03 | 已核准的真實 Python rollback 呼叫鏈、單一鎖所有權／殘鎖接手／交接規格，接受已同意的復原範圍並在鎖下重驗；明確完整成功／部分／阻擋／失敗狀態和未處理項；服務可在 fixture 獨立測試 |
| OPT-03 CLI 協調層 → OPT-04/P1-B | 各入口正確分派相容服務，Y/y/Enter 才執行，N/取消/乾跑唯讀，安全復原驗證完成且新交易重新檢查後才續行；不把 shell 指令或未驗證路徑當作復原 API；交付整合測試及原始結果 |

上述是依賴方向，不要求新增另一層包裝器或大幅重構。禁止以臨時 stub、mock 成功或跳過相容性檢查充當可用的正式路徑。

### 4.1 多根相依性解析及已修 D8 契約

1. 正規化每個根項目的 slug / project ID 為 canonical project_id，先合併同專案。預設加 fabric-api 時也使用同一 ID。不能按顯示名稱、JAR 檔名或 slug 字面去重。
2. 使用同一次解析，明確列出每個根、誰要求哪個依賴及版本條件。非 pinned 根依相容遊戲版本、Loader、版本類型選擇；有明確 version_id 則驗證該版本屬於相應專案且相容。不符合時不選無關版本。
3. 保留 FIX-002 的已驗收 D8 行為：每輪重算仍有效的指定版本，候選變更後撤銷無效舊限制，反覆狀態終止。執行既有 8 項 D8 測試（含原重現、根順序 permutation）；在 P1 加入 canonical identity 與整份清單情境時擴充回歸。不可恢復永久 pins、跳過真衝突或任意改版。若遇超出現有指定版本 ID 模型的確定反例，需要另行提出設計與核准，不直接推翻 resolver。
4. 保留現有重複 pin 狀態偵測；P1 再驗證 deterministic tie-break、查詢結果快取、有限解析預算與循環偵測；若解析複雜度超限回報無法確認，不回傳部分解。避免無窮循環及不必要 API 請求，不能把 P1 計畫中的上限／快取當成已有功能。
5. 可解循環只記錄景況，每個 mod 安裝一次；真正無解版本衝突或 incompatible 邊應 FAIL，列出相依路徑與限制；optional/embedded 不自動當作獨立必需下載。
6. 下載前整份 resolution 必須成功；解析後驗證所有 active required edges，所有 active pinned IDs 一致，檔名及路徑無重複。任何 malformed API、404 或沒有候選版本要轉成既有 InstallError / DependencyError，不讓 traceback 漏出。
7. 不聲稱可解任意 Fabric metadata。Modrinth 資訊只是首層檢查，已存在／新下載 JAR 的 `fabric.mod.json` 仍須檢查 Loader、mod ID（含可辨識的 provides）與明確可判定的 Minecraft/Java/其他 mod 版本限制。無法判定時停止並報明原因，不默默跳過。巢狀 JAR／複雜版本謂詞若尚未完整支援，安全拒絕或明確限制可支援清單，不宣稱全相容。實作前核對 Modrinth API / Fabric Loader 文件；目前未做外部官方規格查證。

### 4.2 Fabric API 去重、既有紀錄相容

- 根集合 = 清單中 canonical IDs ∪ 預設 Fabric API ID；解析後以 project_id → version_id 得出唯一選擇。Fabric API 同時出現在清單、預設安裝及多個依賴邊時，必須只有一個 FileTask、一個 JAR、一個有效紀錄。
- 再以目標檔案正規化路徑（Windows case-insensitive）、hash、JAR 的 Fabric mod ID 交叉檢查；不同來源版本若同一路徑／mod ID，停止而不是覆蓋。grouped nested API modules 是單一 JAR 的內部組成，不可誤當作獨立重複專案。
- `installed.json` 繼續支援 `{project: filename}` 格式與舊鍵。建議依 canonical ID 索引；Fabric API 保留既有 `fabric-api` 鍵相容，對其他可確認的舊 slug / ID alias 在交易內合併。不得用名稱猜測歸屬；不確定或內容不一致就停止並提示。保留未被本次管理的紀錄，不擅自移除。任何索引新增都須可回滾；不用全新 schema 強迫遷移。
- 同版本同 hash 的既有檔案可重用；同名異內容、同 project 不同版本、不同檔名但同 mod ID、未完成交易遺留都須阻擋，不能自動刪除、覆蓋或挪動使用者原有 JAR。
- FIX-001 已保護新交易；硬連結前的舊交易或其他未知歸屬檔案即使 hash 一致也不能直接刪除。保留並報告；若後續安裝可確認同版本同 hash、完整相容，可明確採用；同 mod ID 但版本不同必須停止。對 JAR 掃描設安全檔案大小、metadata 大小及路徑界限。
- P1 不新增自動更新或替換 JAR 行為；需要升級由使用者備份後手動處理，再重跑。

### 4.3 安裝及回滾契約（以 FIX-001 為基礎）

安裝目標及同目錄暫存檔需支援硬連結且具必要權限。P1 真實安裝不得繞過 Transaction.create；不支援硬連結時 fail-closed，無新正式檔，回滾受控暫存與已確認本次新增檔案。dry-run 不可建立硬連結來試探：只能回報目前可確認的磁碟資訊及未確認能力，實際安裝再檢查。

1. 解析設定並建立完整計畫、查看目標資料夾、檢查衝突與下載量（建議 dry-run 同時顯示磁碟需求；若可讀取可用空間則檢查）。
2. 真實安裝取得同一目標 lock 並重新檢查計畫與既有資料；不允許第二 writer；對外部 Launcher/使用者修改，以實際內容比對及安全失敗防護。
3. 下載至安全暫存或現有受控交易路徑，依來源 hash 驗證，檢查 JAR metadata；不執行下載的 JAR。完整性失敗、必要依賴不相容等問題不得產生成功紀錄。先取得並驗證全部必要 JAR（含可重用檔案）的 metadata，再對整個將載入的 JAR 集合進行交叉檢查：mod ID/provides、依賴及衝突、已知版本要求。此檢查必須在 `transaction.write_record()`、`transaction.commit()`、Profile 新增之前；若沿用 P0 逐檔先發布的方式，驗證失敗須由同一交易回滾，不可提前完成紀錄。dry-run 只能驗證當時可讀的 JAR，不能假稱尚未取得的 JAR 已通過；真實安裝必須再檢查。
4. 將清單所有模組併入同一個 P0 遊戲安裝 transaction，不對每個 mod 分別 commit。每次新增檔案遵循 FIX-001：同目錄 .pending → 硬連結發布 → .published → 解除暫存連結；維護 staged journal 與同一檔案身分／hash 檢查。整體 installed.json 與交易成功狀態晚於完整驗證；沿用 P0 共享資源採用與 journal supersede 條件。
5. 任一下載、磁碟、hash、驗證、使用者中止、記錄寫入失敗，預設回滾本次確定建立的檔案；先前既有檔案、存檔、未管理 JAR、並行寫入的內容保留。回滾不完整必須以非零退出與人工指引顯示，禁止假 PASS。
6. `--keep-partial` 與強制終止沿用現有 staged/legacy journal 與 rollback 語意，重跑前檢查遺留；正常可安全復原的交易依 §4.5 先詢問，按 Y 後直接呼叫既有回滾函式；僅在安全鎖策略證明無其他 writer 時才可處理殘 lock，無法證明則停止。成功或完成回滾後驗證無本次孤立 .pending/.part 與鎖檔；保留的未完成交易及未知歸屬項須明示，禁止誤刪。R1 舊 journal 不支援、舊 P0 已遺失證據不能補回、斷電耐久性未驗證等限制維持。
7. **Profile 交易邊界**：延續 P0，只有遊戲全部提交後才新增官方 Profile；若 Launcher 再開啟或設定競爭導致 Profile 失敗，保留已驗證的遊戲檔案、回傳 1，提示同參數重跑補 Profile。這是可恢復的部分完成，不屬於「所有資料一起回滾」。如欲改成端到端原子交易，屬額外設計，必須另行核准。
8. 官方設定中的未知欄位保持、備份只存在本機且不提交 Git；log/報告不輸出帳號、token、完整敏感設定，不接觸帳號檔案。所有操作保留 HTTPS、路徑安全（含 junction、symlink、.mctools 路徑）與第三方授權，不自行分發遊戲、模組 JAR。

### 4.4 既有功能防護契約（P1-A 優先施工，P1-B 整合回歸；須由 01A 核准具體設計）

- **版本輸入 fail-closed（DEF-01）：** 保留 NFKC、空值／q／Ctrl+C、官方合法版本及快照；版本存在性未確認時只允許重試、取消或使用經驗證且來源可追溯的版本資料（若核准快取策略，需記錄來源、時效）；任意字串、路徑跳脫及未知版本不能因 API 失敗而直接進入下載、建立資料夾或寫 installed.json。傳統單項尚未更新與懶人包整體拒絕的區別維持。材質包空 Enter 的既有預設語意保留，但版本仍須由網站確認。
- **傳統下載防護（DEF-02）：** 01A 先設計交易／復原範圍及與既有 installed.json 相容性；保留逐項成功、錯誤可繼續、已驗證下載可保留的正常語意，不強制改成整包原子提交。建議按目標資料夾互斥、每個成功檔案安全發布並記錄歸屬、原子更新紀錄；失敗時清理本次未完成暫存，明確列出可恢復項目；強制終止後只復原可證明歸屬的未提交檔案，不刪已驗證且已提交的檔案、其他 writer、舊 JAR 或使用者檔案。共用既有 checksum、排他發布/Transaction 能力；若現有交易與傳統模式語意不相容，先提出最小適配、兼容性與實測，經核准再接線。不能假定現有 mctools rollback 可直接處理傳統紀錄。Vanilla Tweaks 另驗證 ZIP 不覆蓋、中斷清理、同時寫入及重跑；若需要新增持久 journal/lock，於 01A 確認範圍，保持正常下載及命名。任何新增檔案格式、復原指令或硬連結需求須明確說明且核准。
- **殘 lock（DEF-03）：** 活躍 writer 不得被解除；查不到程序、PID 重用／權限不足／身份不可確認等不確定情境一律保守阻擋並提供非破壞性指引。既有人工復原是證據不足等例外受控維護路徑；新受控 Windows 交易強制終止後，具可驗證的已停止 writer 證據及合法 journal 時，須依 §4.5.4 安全接手殘鎖，使使用者按 Y 後由程式直接呼叫既有 Python 回滾函式，不要求一般使用者手打指令。安全接手必須以 01A 核准方案證明程序身份、同一鎖及競爭安全，不能只憑 PID 不存在或鎖檔年齡解除；舊格式或不確定情況停止並提供非破壞性指引。無法實作安全接手則 OPT-02 BLOCKED，不將安全正向案例降級成手動解鎖；不重寫既有交易演算法。
- **硬連結及耐久性（DEF-04/05）：** 維持 fail-closed；無法建立硬連結不准退回缺乏歸屬證據的發布。測試下載截斷、強制退出、寫紀錄前後、回滾中斷、權限與磁碟不足，驗證重跑及二次 rollback 安全。真實斷電耐久性獨立驗收；需檢視寫入持久化／檔案系統同步語意與平台差異，不能把一般 process-kill 等同 crash/power-loss。未取得實機證據不得保證。
- **平台與重跑（DEF-06/07）：** Linux/macOS 各自記錄 OS、檔案系統、Python、Launcher 版本；真實驗收包括獨立目錄、完整性、回滾、Profile 安裝及啟動，先備份且經核准；平台專屬 junction 等可合理 SKIP 且需說明。重跑使用固定計畫，記錄檔案數、雜湊及原始輸出，若 API 更新改變計畫須重建可比較測試。
- **探索式驗收（DEF-08）：** 自動化正向、負向、故障注入均必做；主任人工自由操作使用專用測試目錄、測試世界及備份，不用正式存檔。以客戶不閱讀說明書為前提，清楚提示／退出，不讓錯誤操作損壞既有資料；新發現問題建立最小重現、嚴重度、對應回歸案例，修復後重測，不擅自降低測試或跨越核准閘門。

### 4.5 互動式交易復原（DEF-09，P1-A 必做）

**產品決策：複雜的復原由程式代辦，決定權交給使用者。** 優化的是重新進入安裝時的確認與操作體驗，不重寫 FIX-001/R2 的 journal、檔案歸屬或回滾引擎；如既有 lock/介面不足，只允許 01A 經證據與主任核准的最小安全適配（§4.5.4），不得改弱原保護。

#### 4.5.1 觸發與提示

- 正常啟動既有安裝入口，並在任何新下載／寫入／建立新交易或 Profile 前，以既有 journal 判斷該目標是否有未完成且需要復原的上一筆交易。無遺留時照原流程，不多問一次。不得只靠掃描副檔名、檔案年齡或資料夾名稱判斷歸屬。
- 僅針對受控、可安全復原的交易（含經證據確認的 .pending/.part、已發布未提交的本次新增檔及可還原的本次變更）提出確認；先唯讀驗證交易狀態、識別範圍、路徑及歸屬，列出交易 ID、涉及本次清理／還原的實際相對檔案路徑、數量及可確認的大小，明示未知／保留項；長清單可分頁或提供唯讀明細，不誤報清理範圍。
- 目標受活躍或無法確認身份 writer 的 lock 保護、journal 損毀／越界、舊 R1 或缺乏歸屬證據時先安全停止，顯示適當原因及受控指引；不得因使用者同意而跳過安全檢查。未經安全判定不清除殘鎖或任意刪檔。

正常有遺留且可復原的提示示例（實際路徑與數量由程式生成，不硬編示例數字）：

```text
[WARNING] 偵測到上一次未完成的下載作業。
此次只會清除該次作業產生且可確認歸屬的殘留檔案，
並還原該次作業造成的變更（如有可驗證的備份）。
不會刪除原有世界存檔、已提交的模組、遊戲設定或帳號資料。

[INFO] 待清除：<實際檔案清單、數量、大小>
[INFO] 待還原：<實際可還原項目或無>
是否先清除殘留檔案並執行復原？ [Y/n]: Y
[INFO] 正在執行回滾...
[INFO] 正在驗證復原結果...
[OK] 復原完成，繼續安裝。
```

| 使用者操作 | CLI 行為 |
|---|---|
| Y／y／Enter（預設 Y） | 鎖及重新驗證範圍通過後（可安全接手的殘鎖亦同），直接呼叫既有 Python 回滾函式；同一交易一次有效呼叫，完成復原驗證及新交易重檢才繼續安裝 |
| N／n | 不回滾、不清除、不下載、不建立新交易／Profile；保留交易及資料，明確取消，非零退出 |
| 其他輸入 | 去除首尾空白、大小寫正規化後仍無效就重問，不觸發回滾或寫入 |
| Ctrl+C | 確認前取消，不執行任何清理；退出碼 130；若回滾已開始才中斷，保留可復原證據、不可繼續安裝 |
| EOF／非互動 stdin | 不把缺少輸入視為 Enter；無明示同意時安全停止，保留檔案及交易；不為本需求新增自動 yes/force 旗標 |
| --dry-run | 只唯讀預覽交易狀態、範圍與限制，不詢問、不回滾、不建立或清除 lock/journal/備份，不改檔 |

#### 4.5.2 底層執行及安全邊界

1. P1-01A 僅讀現有 `cli/install.py`、`services/version_manager.py`、`services/install_transaction.py` 及既有 rollback 入口，辨識其真正函式、鎖的取得／釋放、回傳結果與 journal 狀態，交付 §4.5.4 的來源證據／呼叫鏈和三入口適配表；本文件不指定虛構函式名。CLI 的 input/stdout 與服務的檔案操作分離，可注入確認／rollback runner 供 pytest 測試。
2. 先唯讀取得復原預覽；使用者 Y（含 y/Enter）只代表同意該交易與顯示範圍。透過 OPT-02 已驗收且唯一的鎖所有權／安全殘鎖接手機制取得執行權，在鎖保護下重檢交易 ID、檔案身分、hash、路徑及狀態；若範圍、歸屬或 writer 狀態改變，安全停止／重新展示並確認，不執行已失效的同意。N/取消不得留下新 lock、journal 或其他檔案。
3. 直接在 Python 流程呼叫既有 rollback 函式，不讓玩家手打 rollback 命令、PowerShell、CMD 或一長串指令，不用 shell/subprocess 拼接命令；不複製或重寫回滾演算法。既有 explicit rollback CLI 維持相容的受控維護入口；不得為一般自動復原引入另一套刪檔流程。
4. 回滾只清除由交易證據及現有 R2 samefile/size/hash 等安全檢查確認歸屬的本次新增檔、暫存及可安全處理的記錄；原先檔案被本次交易合法變更時只依既有已驗證備份還原，不能以刪除代替還原。不刪除原有或已提交的檔案、其他 writer 的新檔、手動模組、世界、個人設定及 Launcher 帳號資料；未知歸屬、外部替換、越界、symlink/junction、舊不支援 journal 均保留／阻擋。
5. 成功須核對既有回滾結果、相關 journal 狀態、已授權的清理／還原項及無阻擋遺留；沒有完整證據不得顯示 [OK] 或啟動下一次安裝。失敗、部分復原、權限錯誤或回滾再次中斷，非零停止，保留可用交易證據與未復原項並報原因，讓下一次安全重試。正常可復原情況全程不要求使用者自行輸入復原指令；活躍／不明 writer 等例外必須安全拒絕，不能為了「一鍵」而強制解鎖。
6. 區分本次與上次：本次執行安裝失敗／取消，仍依既有交易預設自動回滾（除既有 --keep-partial 明示保留）、不另加 Y 詢問；重啟偵測前次需復原的交易才進本節確認。保留原有 --keep-partial 本次語意；後續重新安裝若有需要復原的遺留，不默默清除或跨新交易使用。若現有安全續跑模式與此政策有衝突，01A 提出可驗證的最小調整，經主任核准才實作；不得擅自變更 journal 或取消安全續跑。
7. P1-A 先接入既有懶人包安裝命令（未帶新參數）。傳統 Modrinth／Vanilla Tweaks 依 DEF-02 與 §4.5.4 的三入口交易邊界，先由 OPT-02 驗收最小安全服務適配，OPT-03 共用確認體驗並按已驗證的來源分派對應服務；不能將尚無交易證據的舊 ZIP/JAR 強行交給 mctools rollback 或掃描刪除。P1-B 的 --mods-config 走同一已驗收確認層與既有 rollback，不重複建立新引擎。

#### 4.5.3 驗收與交付

QA-39～46（§6）全部為 TODO、P1-A Windows 必做，OPT-02 完成相關服務子案例，OPT-03 用單元／CLI 整合 fixture 驗證（不借用未來 UI 測試當服務 PASS），OPT-04 做完整回歸與經核准的 Windows 隔離實機中斷／復原（含真正殘鎖，不人工解鎖），並完成 QA-27/P0 官方 Launcher 冒煙驗收。P1-B 再跑相同回歸及清單整合案例；原有 R2 七項及 D8 八項必須持續 PASS。目標是一次確認即可安全復原，而非「任何狀態按 Y 都必須成功」。

#### 4.5.4 v0.6 回滾服務介面、鎖所有權與三入口適配（01A 定稿、OPT-02 交付）

**A. 安全殘鎖復原狀態契約**

| 可觀察條件 | 唯讀偵測及後續行為 |
|---|---|
| 無鎖且前次交易可安全復原 | 預覽及提示 [Y/n]；同意後由約定服務取得鎖、重驗、回滾 |
| 新受控交易的原 writer 已可證明停止，鎖身份及 journal 對應可信 | 預覽明示需接手該交易的殘鎖；Y 後由程式在核准的唯一互斥協定中重新驗證並安全接手，再直接呼叫既有 Python rollback；N/取消/乾跑不清鎖、不寫入 |
| 活躍 writer 或已發生新 writer 競爭 | 不解除或接手其他 writer 的鎖，不下載、不復原；提示停止原因，保留資料 |
| 程序身份／存活不確定、PID 重用或權限不足、舊 lock 證據缺失、lock/journal 不匹配或損毀 | fail-closed；不以 PID 查不到、鎖齡、使用者按 Y 或刪檔嘗試判斷安全；例外僅由主任核准受控維護指引，不冒充一般一鍵復原成功 |

01A 查明既有平台鎖是否會由作業系統隨 process 終止釋放、是否另有持久 lock marker、其建立/釋放/識別欄位、舊格式兼容性與 writer 的實際識別。若現有證據不足，提出最小新增身份/所有權證據及互斥交接方案（例如經 OS 驗證的程序身份及啟動識別、目標/交易/鎖唯一識別與有效排他協定；僅示例，不宣稱已實作），所有參與入口遵循同一鎖協定，包含鎖被替換、兩程序同時接手、已停止卻新 writer 先取得鎖等競爭。不可先刪 lock 再無保護地建立新 lock；不可使用不可靠的自訂跨程序互斥或自動終止其他程序。若需格式變更、平台特定原語或現有取得／恢復流程最小重構，列出兼容性及回歸計畫，經主任核准後才在 OPT-02 實作。普通正向案例以 P1-A 新版可驗證交易在 NTFS 真強制終止形成的殘留為準；若 OS 自動釋鎖，亦須有實際退出及鎖釋放證據；存在持久 lock marker 時另以真實安全 fixture 驗收持久殘鎖分支；若核准設計對新版交易根本不再使用持久排他 marker，必須證明所有入口共用 OS 排他協定、強制退出後實際無殘鎖且不影響 journal 歸屬保護，並確認舊格式安全拒絕，經主任核准才將新版持久殘鎖子案例標不適用。舊版不具身份證據不得被強制納入自動接手範圍。不能證明 P1-A 正向安全復原時 OPT-02/OPT-04 不得標 PASS；不可為通過 QA-46 人工預刪正向案例的 lock。

**B. 唯一鎖所有權、回滾與續行交接**

01A 交付真實檔案/函式/呼叫鏈及行號，標明 preview、既有 explicit rollback CLI、實際 rollback service、安裝交易 create/commit、lock acquire/release 和 finally/異常路徑、回傳/exception 與 journal 成功語意。評估下列兩種鎖責任方向，依既有函式實際行為選擇一種，不可同時使用：

- 若 rollback 服務本身取得鎖：CLI 不再先持有同一非重入 lock；同意後由服務的單一取得點安全取得／接手、鎖內重驗範圍，再執行既有演算法。若服務尚無鎖內重驗能力，OPT-02 最小適配並維持原 API。
- 若既有服務支援外部持鎖或已鎖定的核心函式：僅由一個協調／服務所有者取得鎖，安全交予既有鎖內核心；不二次取得同一鎖、不可直接繞過服務必要驗證，也不新增第二份回滾演算法。最小拆分/適配須在 01A 明確核准且舊命令回歸不變。
- 無論何種方案，同意發生在寫入之前；持鎖後重新驗證預覽交易識別、來源、範圍、hash、journal 及 lock 身分，失效同意→安全停止或重新預覽/確認；放棄確認不能留下新檔。所有例外路徑釋放自己的鎖（不得刪別人的鎖），硬終止保留能復原的證據。
- 完整復原→核對未處理項與 journal，再銜接原 P0 installer；若不能維持經證明可安全交接的同一所有權，允許依既有契約釋鎖後由新交易重新取得排他鎖，但須在新鎖下重新檢查所有 pending transaction、紀錄、目標及計畫，發現另一 writer/新遺留／狀態改變即停止或走新的確認流程，不得在無保護的間隔啟動新寫入或沿用已過期預覽。鎖重入、死鎖、鎖洩漏、二次接手及復原後競爭必須有服務層故障注入及 CLI 回歸。
- OPT-02 交付明確的成功／部分成功／阻擋／失敗狀態與尚未復原項、可查證的清理／還原結果及所有權證據。OPT-03 只據此決定訊息和結束碼，不用「函式沒拋例外」就當成功，不自行刪檔、解鎖或重寫服務。

**C. 入口與交易適配契約**

| 入口 | 01A 查明範圍（非指定新 API） | OPT-02 服務層交付 / OPT-03 消費 |
|---|---|---|
| 既有 P0 mctools install（不加 --mods-config） | 既有 Transaction、.mctools/journal、備份與分段 Profile；固定 main 實際 Python rollback | 直接重用 FIX-001/R2 安全回滾，驗收上列鎖/預覽/回傳契約；OPT-03 使用 Y 直接呼叫其既有 Python 服務 |
| 傳統 Modrinth | repository_dir/<version>、逐項成功、installed.json/download_report.json，未提交 JAR 與暫存 | 僅適配證據相容的既有交易／檔案保護能力；維持逐項提交、已成功下載及其紀錄，必要適配先核准；OPT-03 共用確認層，按來源分派已驗收的 Python 服務 |
| Vanilla Tweaks | 實際 ZIP 目錄、命名、暫存、提交點及既有下載機制，是否具 journal 和鎖 | 先驗收正確版本、暫存歸屬、排他、不覆蓋及可辨識的中斷案件；必要持久紀錄或最小適配需核准，不假設與 JAR 安裝記錄相同；只有具安全交易證據者可觸發確認／復原，使用對應已驗收 Python 能力 |
| 所有來源／歷史未知檔 | 舊 journal、手動檔、已提交檔、外部替換、路徑及資料歸屬 | 來源/交易/目標不匹配即阻擋或只讀報告；絕不可將全目錄、任意 .part/.pending/ZIP/JAR 當可刪；不擅自把傳統入口改成整包原子交易 |

01A 用實際程式碼及歷史文件確認三入口的 transaction/record、取消／重跑、檔案所有權、lock 範圍、備份策略、相容性與受控資料格式，再由主任核准。若傳統入口無法安全重用同一既有 Python rollback，不強行共用名稱或直接呼叫遊戲安裝回滾，也不為了介面統一另造第二套通用回滾引擎；必須提出重用既有能力的最小適配，確認安全範圍及測試，經核准才施工。安全核心尚未具備則擋住對應入口，不冒稱其復原已驗收；不得以限制範圍為理由跳過 P1-A Windows 必做或將待完成安全項目移入 P1-B。OPT-03 只能接入 OPT-02 已實際驗收的服務，不得用 CLI 內部自行補實作、臨時 stub 或模擬成功彌補欠缺前置。

## 5. P1 任務依賴、實際施工順序與核准閘門

### 5.1 依賴矩陣（施工順序唯一依據）

延續 v0.2 的 P1-01～P1-08 父任務 ID 與原 12 個子階段，再新增 P1-OPT-01～04（共 16 個子階段）。P1-A 為 01A、01B、OPT-01～04；P1-B 為原 03A～08。父任務的全部子階段通過才可標 PASS。FIX-001/002 前置工程已結案，但下列正式 P1 均待執行、待核准。下列「直接前置」表示該子階段真正需要的既有產物；未列出的相依可由前置傳遞推得。最後一欄是階段交付及局部驗收，不表示已執行。

| 順序／階段 | Task ID | 施工項目 | 直接前置 | 完成條件 / 驗收 |
|---|---|---|---|---|
| 1 / A | P1-01A | 固定 main 唯讀勘查／條件式建立本機分支及契約核准 | 已合併、驗收前置修復的 main（f0a4575） | 核對實際 SHA、相關 P0/D8/R2 文件與測試證據、分支狀態、硬連結要求、資料模型、API/metadata 規格、設定與交易契約；BR-01～09 全 PASS 且已交付開工指令後，唯一 Git 寫入為建立本機 feature/P1-work，驗證與 base 一致、無 upstream、HEAD/main/工作區/worktree 不變；其餘唯讀、不寫檔、不切換、不建 worktree、不測試、不操作 GitHub；提出調整並等待核准；核准 DEF-01～09 具體契約及既有回滾函式／安全續跑的實際契約、傳統模式交易邊界、殘鎖策略與平台設備；交付 §4.5.4、§5.4 的真實 rollback 呼叫鏈/單一鎖方案、三入口適配表及 QA-27/P0、QA-32/43/46 子案例責任與設備；確認 QA-29～46 的環境及優先級；回報並等待核准 |
| 2 / A | P1-01B | 隔離 worktree、重跑修復後 P0 基準與專項 | P1-01A + 開工核准 | 主任核准後重驗 01A 已建 feature/P1-work 與固定 base 一致、無 upstream/占用，沿用已存在分支建立隔離 worktree（不加 -b、不重新建分支）及 NTFS 暫存測試環境；Windows 3.12/3.9 各 294 PASS、0 FAIL/SKIP 為已記錄基準，重跑完整、15 專項及 junction；Ruff/diff PASS，擬定 P1 新 fixture，不重建已結案補丁；新增探索式測試 fixture 與異常重現清單（QA-38），保存基準 |
| 3 / A | P1-OPT-01 | 既有入口輸入、防呆與 CLI 訊息 | P1-01B | DEF-01：安全驗證版本及離線降級、保留舊參數／取消／報告語意、統一預期錯誤提示；QA-01、02、29（既有流程）；交付合法且界內的入口目標、既有取消／錯誤模式與測試，供 OPT-02/03 消費（§4.0、5.4） |
| 4 / A | P1-OPT-02 | 既有下載與交易防護優化 | P1-OPT-01 | DEF-02～05：按已核准契約適配傳統交易、ZIP 防護、鎖及故障、路徑與歸屬重檢；R2/D8 專項不退化；服務層限定：§4.5.4 的唯讀預覽、真實 Python 回滾／單一鎖所有權、可驗證的新受控殘鎖接手、銜接新交易的重檢、三入口安全適配及回傳契約均可獨立測試；QA-17～24、30～34、39/42～46 的適用服務子案例（§6.4）；不要求尚未存在的 CLI 提示或 REAL/真人結果，不能用 stub；不得重寫回滾或引入新清單部署 |
| 5 / A | P1-OPT-03 | 互動式回滾確認層 | P1-OPT-02 | DEF-09：偵測、唯讀預覽、[Y/n]、直接呼叫既有 Python rollback、鎖後重檢、成功才繼續、拒絕／取消／失敗安全退出、dry-run 無寫入；僅接入 OPT-02 已驗收服務／來源分派與 OPT-01 入口，不自行刪檔或解鎖；QA-29～32、39～46 適用 CLI/整合子案例（§6.4），既有無遺留及本次失敗行為回歸；不以前置服務測試代替整合驗收 |
| 6 / A | P1-OPT-04 | P1-A 既有功能驗收閘門 | P1-OPT-03 | Windows 3.12/3.9 完整 pytest、既有 294 案及 15 專項、junction、Ruff/diff；QA-39～46 全過，DEF-01～05/07/08/09 的既有流程安全核心、QA-29～34 適用項、37（P0 計畫）、38 驗收；核准後隔離 REAL 中斷復原/重跑（QA-46 新版真 kill、殘鎖不人工解除）、QA-27/P0 安裝/Profile/真人 Launcher 啟動及主任探索式測試；跨平台／設備不足獨立列管；提交 Work.md、實作 diff、測試證據及限制、記錄 P1-A 已驗收本機基準；等主任明確核准進 P1-B |
| 附屬 / A | P1-UX-01 | Windows 雙擊安裝入口（§0.4） | P1-OPT-03；沿用 OPT-04 已驗收安裝流程 | UX-QA-01～10（§0.4）；不接 `--mods-config`、不重寫安裝或回滾；納入 P1-A 結案 |
| 附屬 / A | P1-UX-02 | UX-01／QA-38 缺陷修復（§0.6） | P1-UX-01 | UX-D01～D04（§0.6）；納入 P1-A 結案；不解除 P1-B 閘門 |
| 7 / B | P1-03A | 部署設定與解析輸入契約（不接公開 CLI） | P1-OPT-04 + 主任核准 P1-B 開工 | 設定專用嚴格驗證、原 load_config 兼容、明確 flag/policy 契約；QA-03～05、12 的設定層測試；沿用已驗收 P1-A 的 DEF-01/02 輸入降級、傳統紀錄／取消與復原介面，不重複施工（QA-29、30） |
| 8 / B | P1-02A | Modrinth canonical identity / provider 支援 | P1-03A | slug/ID 正規化、候選版本歸屬、查詢 cache、錯誤處理；QA-06、10 的 identity/provider 測試；版本清單失敗、來源可信及錯誤處理 fixture（QA-29） |
| 9 / B | P1-02B | 重用已修 D8 的多根 resolver 整合 | P1-02A | 既有 D8 8 案回歸；canonical 根集合、多重 pin、版本歸屬、順序 permutation、失效限制、真衝突、循環及去重；QA-06、09～12；保留 P0 單根行為，不重新修原缺陷 |
| 10 / B | P1-04 | 計畫映射、Fabric API 去重、record alias 相容（純規劃） | P1-03A、P1-02B | 一次 resolve、一專案一版本一 JAR；產生完整 InstallPlan 與預期 record，無寫入；QA-07、08、13～15 的計畫層測試 |
| 11 / B | P1-05 | JAR 集合相容性、既有 JAR/record/journal、舊遺留與未知歸屬（唯讀檢查器） | P1-04 | 檢驗已存在/取得的全套 JAR、同 mod ID、不同檔名、版本要求和未知歸屬；已修 R2 仍有舊 journal 限制；QA-13～16、20、23 的靜態與 fixture 測試；傳統目錄、殘鎖及既有檔案的唯讀安全檢查（QA-30、32） |
| 12 / B | P1-06A | 將計畫與檢查器接入 FIX-001 已修遊戲安裝交易 | P1-04、P1-05 | 鎖後重檢、硬連結/staged journal、hash/metadata 全集合先於 record/commit；新多 JAR 中斷及回滾、硬連結失敗，保留未知檔；R2 7 案及 QA-15、17～21、23、25 的服務層故障測試；重用 P1-A 傳統下載安全適配及殘鎖／硬連結／故障注入服務，擴充新清單測試（QA-30～34） |
| 13 / B | P1-03B | 對外 CLI 參數及懶人包流程接線 | P1-03A、P1-06A | 新參數才走 P1-B 清單部署；舊命令仍走已完成 P1-A 優化的 P0 流程；結束碼／訊息、dry-run 與 Profile 選用契約；QA-01、03～08、12、22 的 CLI 測試；仍僅在隔離環境測試；沿用 P1-A 已驗收傳統防護與 §4.5 復原確認層，不改正常指令（QA-29～32、39～46） |
| 14 / B | P1-06B | 端到端交易、dry-run、Profile 及重跑整合驗收 | P1-03B、P1-06A | 完整 CLI 狀態、故障注入、Profile 分段提交、接續、R2 歸屬機制及 JAR 防重的整合回歸；QA-01～25、28 的整合與安全回歸（適用項目）；重跑 P1-A 的離線輸入、傳統中斷、並行、殘鎖、互動復原、故障注入、重跑及探索式整合回歸（QA-29～34、37～46，適用 MOCK） |
| 15 / B | P1-07 | 全量 pytest、Python 3.9/3.12、Ruff、隔離真實整合 | P1-06B | 既有 294 案不退化、D8/R2 專項及 junction 通過、新契約各項 QA-01～26、28 全過；真實下載另行核准，含重跑零新增／只補欠缺的證據；未完成真人 QA 不得對外標示正式完成；執行 QA-29～46 適用的自動化與核准 REAL，QA-39～46 必須持續 PASS；真實非硬連結磁碟、Linux/macOS、受控斷電缺設備／未核准須 BLOCKED，Windows 必做閘門不得略過 |
| 16 / B | P1-08 | 真人 QA、文件及人工移交 | P1-07 + 真人驗收核准 | QA-27/P1-B 實機啟動、清單與依賴載入（不替代 P1-A QA-27/P0），QA-28 最終文件/安全核對；更新 Work、README、README_EN、Architecture、Integration Matrix，等待人工合併核准；補 QA-36 跨平台官方 Launcher（可用環境）、QA-38 主任探索式驗收與 QA-39～46 新清單復原體驗驗收，交付逐平台及耐久性狀態 |

### 5.2 確定的施工序列與 DAG

```text
P1-A 既有功能優化
  01A BR-01～09 → 建立本機 feature/P1-work → 唯讀勘查及報告
  ──[01A 報告 PASS ＋ 主任核准開工]──> 01B 沿用分支隔離 worktree 與 294 基準
  → OPT-01 既有輸入與 CLI 防呆
  → OPT-02 既有下載／交易／鎖／故障防護
  → OPT-03 互動式復原（Y → 現有 Python rollback）
  → OPT-04 既有功能完整回歸、隔離實機及驗收

  ──[P1-A 全部必做驗收 PASS ＋ 主任核准 P1-B]──>

P1-B 新功能開發
  → 03A 設定契約
  → 02A Provider / Canonical ID
  → 02B 多根 Resolver / 已修 D8 回歸
  → 04 計畫與 Fabric API/record 去重
  → 05 全集合 metadata / 舊遺留與未知歸屬檢查
  → 06A 已修 R2 的交易、鎖、硬連結與回滾接線
  → 03B 對外 CLI 接線
  → 06B E2E / dry-run / Profile 狀態
  → 07 全量 QA / 隔離真實整合
  ──[人工核准真人驗收]──> 08 實機 / 文件 / 移交
```

DAG 直接依賴以 §5.1 為準。共 16 個子階段；原 12 個 Task ID 保留，P1-A 新增 4 個 OPT 子任務作為 P1-B 的必要前置。v0.7 再次對照 v0.6 的 16 個子階段與每項直接前置，確認 ID、順序及前置完全一致，所有宣告 Task ID 前置均早於消費者，無循環及缺失節點。這僅驗證文件的依賴圖，不證明產品沒有技術缺陷；開工以實際基準 SHA 核對後的契約為準。若新發現跨層依賴導致需要調序，不能自行移動任務，須走變更核准。

P1-A OPT-04 與主任核准為 P1-B 開工閘門；P1-02、P1-04、P1-05、P1-06，以及 P1-03B 的完整接線與 P1-07/08 驗收，都是阻擋發布的條件。不得提前將懶人包新指令提供朋友測試或合併。

### 5.3 每階段施工及停工規則

- P1-A 不得提前新增、接線或實測新清單部署；OPT-04 未 PASS、Windows 安全核心 FAIL/BLOCKED 或主任未核准，P1-B 一律 BLOCKED。環境類待驗項依 §6 獨立列管，主任僅能明確核准限 Windows 交付，不得豁免 Windows 安全核心。
- 每階段開始前，確認所有直接前置子階段已 PASS 且使用者已核准進入該階段；如缺一項，標 BLOCKED 並停工。
- 先補 P1 新契約目標測試／重現（RED），再改對應服務（GREEN），最後最小重構及全量回歸；預期紅燈只能明確標為待實作，不能冒充 baseline PASS。已結案的 D8/R2 15 項基準測試原則上始終綠燈；02B 是新多根流程對 D8 的回歸，05/06A/06B 是已修 R2 在新多 JAR 交易的整合保護，不再重新修原 D8/R2 或重套補丁。
- 除 01A（禁止實際執行測試/Ruff，僅核對歷史證據）外，各階段執行已核准的該階段測試、能執行的全量回歸、ruff 和 git diff --check；記錄真實結果與剩餘風險；新功能未完成不得降低 P0 測試斷言。
- 01A 除 BR 閘門全 PASS 後建立指定本機分支外一律唯讀；01B 開工後才能沿用分支建立 worktree、測試或更新隔離分支 Work.md。03A/02A/02B/04/05 不新增可實際部署的 CLI 路徑；06A 的寫入只准使用測試 fixture/tmp_path；03B/06B 同樣禁止操作真實遊戲資料；OPT-02/03 自動化／故障測試只准 fixture/tmp_path，不使用真實遊戲或 Downloads；OPT-04 與 07 真實下載只准經核准的隔離目錄；OPT-04 QA-27/P0 與 08 QA-27/P1-B 真人安裝/啟動均另行核准。
- 02B PASS 才能把 resolver 接到清單計畫；05 PASS 才能將多 JAR 檢查接到交易；06A PASS 才能接對外 CLI；06B PASS 才能進入完整 QA；07 PASS 且人工核准才做 08 實機驗收。
- 每個階段完成後向使用者提交 Work.md 紀錄：實際變更檔案、測試指令、結果、是否影響 P0、下一階段、是否需要新核准。等待核准再進下一階段。
- 如遇設計衝突、驗收 FAIL、缺少前置產物、需要變更資料格式或 API 契約，立即停止。提供原設計、實際證據、建議順序或修正方案、影響範圍與驗收標準，不得自行跳關或將多個階段合併施工。
- OPT-04、07/08 的真實環境與真人測試不能替代前面 MOCK 測試；版本/API 尚未相容則依 §6 標明 BLOCKED，不宣告全 P1 PASS。QA-29～38 的環境驗收若缺設備或未核准，須將其列為 BLOCKED 並由主任決定是否限 Windows 範圍交付；不可將環境驗收未通過的項目宣稱為完整支援。

### 5.4 P1-A 階段交接清單與停工條件（v0.7，沿用 v0.6 技術分工）

以下是原 6 個 P1-A 子階段的驗收責任細化，不新增任務、不調整順序、也不允許用不同子階段的測試結果提前宣告完成。01A 以 BR-01～09、單一本機分支建立與不變性證據、文件及原始碼證據驗收，實際測試從 01B 開始。

| Producer → Consumer | 誰交付／必備產物 | 消費者的開工檢查（任一缺失即 BLOCKED） |
|---|---|---|
| 01A → 01B | 唯讀報告、BR-01～09 PASS 證據、feature/P1-work 已建立及與 base/main 相同且無 upstream、原 HEAD/工作區/worktree 不變、基準 SHA/分支與 worktree 狀態、既有 rollback 真實呼叫鏈/鎖所有權、殘鎖策略、三入口適配表、影響/最小變更、子案例責任與設備安排 | 主任確認 01A PASS 並核准契約與沿用該分支建立隔離 worktree；重查 main/feature/P1-work/HEAD/base 一致且工作區安全、無分支占用、worktree 路徑未被使用；未證實的技術方案不能假稱已實作 |
| 01B → OPT-01 | Windows 雙 Python 未改產品的 294 基準、15 專項、junction、Ruff/diff 與原始結果、隔離資料位置 | 基準無非預期差異；主任核准正式改程式；有差異先停工 |
| OPT-01 → OPT-02 | 各既有入口版本/路徑驗證與取消/錯誤契約、合規輸入到目標的結果、QA-01/02/29 適用測試 | 服務不得接受未經驗證的目標；原入口語意與基準維持 |
| OPT-02 → OPT-03 | §4.5.4 真實可呼叫服務／預覽與證據快照、明確狀態、單一鎖所有權/安全接手、取得新交易前重檢、三入口來源分派表及 unit/fault fixture 報告；服務 QA 子案例 PASS、15 專項不退化 | 可在不 import/呼叫互動 CLI 的情況測試安全復原；沒有 stub、未實作適配或需人工解鎖的新版可驗證正向路徑；不要求 OPT-03 的 Y/n 測試已存在 |
| OPT-03 → OPT-04 | 實際可運作的 CLI、確認前唯讀、各輸入及異常結果、既有 Python 呼叫 trace/spy、獨立三入口 fixture 整合、完整自動化結果 | 所有適用 CLI/整合案例 PASS；服務層仍 PASS；取得隔離 REAL、真人官方 Launcher 啟動及涉及測試設定的另行核准 |
| OPT-04 → P1-B 03A | 雙 Python 全量、D8/R2、junction、Ruff/diff、QA-29～46 Windows 必做、QA-46 正向/負向 REAL、QA-27/P0 真人冒煙及探索式驗收；已驗收本機 SHA/完整工作區 diff 與測試輸出、剩餘環境限制 | Windows 必做任何 FAIL/BLOCKED 或缺證據都不得開 P1-B；主任明確核准 03A 及驗收基準；不要求 GitHub push/merge，沒有核准不得執行 |

每個交接表是對原直接前置的交付細化；各 consumer 必須驗證 predecessor 的輸出與實際版本一致。發現真實介面不相容、殘鎖證明不足、服務要依賴將來的 CLI 或需要超出核准範圍時，立即回報，不調序、不將安全核心缺口往後推。驗收記錄以 Work.md 及原始輸出為準（01A 僅對話／回報，不能寫 Git worktree）。

## 6. QA 驗收矩陣（pytest、REAL、ACCEPTANCE）

以下保留 QA-01～38 並新增 QA-39～46，全部屬正式 P1 的待驗收契約；其中 D8、R2、junction、舊 P0 CLI 等既有子案例已有 §2.2 的前置工程 PASS 證據，但不代替新多模組流程 QA。測試應注入 fake provider / HTTP fixtures / 可控 JAR 或 journal，pytest tmp_path 為唯一預設寫入位置，Windows TEMP 確認 NTFS；禁止對真實 ~/.minecraft、%APPDATA%\.minecraft 或使用者 Downloads 寫入。

| ID | 風險 / 測試案例 | 預期 |
|---|---|---|
| QA-01 | 不帶 --mods-config 的 P0 安裝及 --no-fabric-api | 固有流程與輸出契約不退化 |
| QA-02 | 原互動下載器、材質包下載器、從其他目錄執行、q/Ctrl+C、報告 | 既有語意與路徑保留 |
| QA-03 | 合法 mods.json、相對/絕對設定路徑、Unicode/空白目錄 | 選用正確清單與 instance，不寫 repository_dir |
| QA-04 | 缺檔、壞 JSON、空清單、缺/空 project、錯誤型別、非 Fabric/非法 version_types | 清楚錯誤，無寫入、無 traceback |
| QA-05 | --mods-config 未搭配 --loader fabric；旗標衝突 | 明確錯誤 |
| QA-06 | 根清單重複同 slug、slug vs ID、直接與傳遞依賴重複 | canonical ID 唯一 |
| QA-07 | Fabric API 自動 + 清單 + 多條 required 邊 | 一個選定版本、一 JAR、一有效紀錄 |
| QA-08 | --no-fabric-api + 清單顯式 API / 需要 API 的模組 | 明確拒絕，無不完整環境 |
| QA-09 | 已修 D8 stale pin 8 案；P1 canonical 根集合、交換 A/B 或依賴順序 | 既有 P=p1、Q=q2 成功且回歸；新多根整合輸出確定性、真衝突仍阻擋 |
| QA-10 | 真正互斥 pins、pin 指向別專案、incompatible、找不到 required | 停止，指出依賴路徑 |
| QA-11 | 可解循環、自循環、optional/embedded | 不死循環、不重複安裝、無必要外下載 |
| QA-12 | 不存在版本、模組尚未更新、只有 beta/alpha、Loader 不相容 | 嚴格停止，傳統模式仍允許單項尚未更新 |
| QA-13 | 不同專案同名 JAR（含大小寫）、不同名同 mod ID/provides | 衝突，不覆蓋 |
| QA-14 | 既有同 hash、異 hash、同 ID 不同版本；手動未知 JAR | 正確重用或阻擋，不刪資料 |
| QA-15 | installed.json 舊 alias、損毀、未管理鍵、寫入失敗 | 兼容讀取、正確合併或停止、回滾保留 |
| QA-16 | 真 JAR metadata：Loader、遊戲/Java/模組限制不相容、壞 ZIP、異常 metadata | 不相容或未知明確停止；未驗證不能 PASS |
| QA-17 | 網路逾時、429、5xx、404、中途截斷、缺/錯 hash | 有限重試、報錯，無錯誤正式檔 |
| QA-18 | 第 N 個模組下載失敗、磁碟不足、權限不足、硬連結不支援／失敗 | 已知衝突先拒絕；不支援硬連結時非零且不建立錯誤正式檔；失敗回滾本次檔案 |
| QA-19 | staged journal、.pending 建立/硬連結發布/.published 紀錄/解除連結/record/commit 階段故障、Ctrl+C | 重用已修 R2 歸屬協定，回滾僅確認所有權的本次檔案；既有內容不變，成功或完整回滾無孤立 .pending/.part |
| QA-20 | 已修 R2 7 案與多 JAR --keep-partial、硬終止、同/異計畫接續、發布後記錄前中斷、舊 journal／殘 lock | 新交易能清除身分及 hash 確認的新增檔；外部修改、替換、接手檔與舊未知歸屬保留；不會悄悄安裝重複 mod |
| QA-21 | 鎖競爭、並行更新 JAR/record/Profile | 不覆蓋其他 writer，非零退出可恢復 |
| QA-22 | --dry-run + 無目錄/衝突/合法清單 | 檔案樹不變；明示未下載 JAR 驗證限制 |
| QA-23 | ..、絕對路徑、Windows reserved names/junction、symlink、異常 journal | 不越界，不執行 JAR；安全拒絕 |
| QA-24 | 完整遊戲安裝後 Profile 新增失敗 | return 1；遊戲保留，重跑補 Profile，所有舊設定不變 |
| QA-25 | 成功安裝及重跑；既有保存世界、不同版本 instance（先前 P0 mc-test 零新增未取證） | 雜湊與 record 正確、重跑新增 0 或只補欠缺內容；保留真實重跑輸出，不能沿用未確認紀錄 |
| QA-26 | 網路真實查詢及隔離目錄實際安裝（經核准） | 版本與依賴符合，報告實際下載、限制與雜湊 |
| QA-27 | 真人 Windows 官方 Launcher：P0 既有路徑冒煙（OPT-04，QA-27/P0）；P1-B 新清單安裝啟動與載入（08，QA-27/P1-B） | P0：正常安裝與回滾後重跑均使用已驗收原入口，Profile 正確、官方 Launcher 啟動並進測試世界，既有設定及存檔保護；P1-B：另驗指定清單與依賴實際載入；兩者各自 ACCEPTANCE，安全查 log，不含憑證 |
| QA-28 | 帳號安全靜態審查、文件和參數一致 | 不導入登入、憑證讀取或傳輸；保留 GPL、隱私聲明 |
| QA-29 | 版本 API 不可用、空／abc／不存在版本、合法快照、全形輸入、q/Ctrl+C | 未經確認不可進下載或寫入；提示可重試／取消；合法既有功能不退化 |
| QA-30 | 傳統 Modrinth 同時執行、下載到一半失敗、強制終止於發布及 record 前後、重跑 | 排他、可辨認歸屬、只復原未提交本次檔案；保留逐項成功與舊紀錄；無假成功；OPT-02 驗傳統 JAR/記錄服務及提交邊界、OPT-03 驗來源路由與確認/拒絕、OPT-04 既有入口回歸，不能用遊戲安裝交易代證 |
| QA-31 | Vanilla Tweaks 錯版、ZIP 下載中斷、同名／併發與重跑 | 清楚拒絕或依原命名安全處理，不覆蓋；暫存／孤立檔依核准契約可清理，既有 ZIP 保留；OPT-02 先驗 ZIP 專屬或相容的交易/暫存證據、OPT-03 只對已證明可復原項分派、未知保留；OPT-04 既有入口回歸 |
| QA-32 | 無鎖、可證明已停止的新版 writer 殘 lock、活躍 writer、未知證據／舊格式／PID 重用、兩程序競爭接手、鎖替換、二次 rollback | OPT-02 服務：新受控交易在核准互斥協定中安全接手；活躍／未知不得解鎖，本服務不得刪他人鎖，不以 PID 不存在/鎖齡判斷；舊/未知需阻擋，例外維護不算一鍵成功。OPT-03 CLI：只有 Y 後才能接手；N/取消/乾跑原狀保留；OPT-04 實機取證 |
| QA-33 | 真實支援與不支援硬連結檔案系統（NTFS、例 exFAT） | REAL：前者正常；後者清楚停止、非零、無錯誤正式檔或既有檔案變更；保留磁碟及能力證據 |
| QA-34 | 強制退出各階段、回滾中再次中斷；受控 VM 非正常關機／斷電模擬 | MOCK/子程序驗證一致性與安全復原；REAL 獨立記錄持久化及資料完整性；未驗證不得稱斷電安全 |
| QA-35 | Linux/macOS 各自完整 pytest、Ruff、隔離真實安裝、強制終止/rollback、重跑 | 分平台記錄版本、檔案系統、PASS/FAIL/SKIP、雜湊及實測；僅有測試結果不能稱真人啟動 PASS |
| QA-36 | Linux/macOS 官方 Launcher 個別新增 Profile、登入由官方處理、啟動並載入清單 | 每平台各自 ACCEPTANCE；核對 log、既有設定與存檔；不可用標 BLOCKED |
| QA-37 | 固定解析計畫成功後重跑及單一受控缺件恢復 | REAL：第一次完整安裝，第二次新增 0，第三次只補測試刻意移除之本次檔案；舊檔及世界 hash 保持；保存輸出 |
| QA-38 | 主任探索式測試：不看 README、錯誤指令／順序、重複執行、突然取消、外部變更、斷網／重新執行 | 不可用操作清楚拒絕或安全處理；資料不損壞、不假成功；新缺陷記重現、影響、測試、修復及回歸結果 |
| QA-39 | 無未完成交易／已提交交易；可復原的前次交易 | 正常流程無提示、無 rollback；有未完成交易先唯讀預覽，準確展示交易 ID、清除／還原範圍與保護項，新下載前才詢問 [Y/n] |
| QA-40 | Y、y、空 Enter；正常可安全復原交易 | 三者各自直接呼叫同一既有 Python rollback（每交易一次有效呼叫）、不執行 shell/subprocess 命令；傳統入口依已驗收來源服務路由，不誤呼叫遊戲交易 rollback；完成驗證才啟動新安裝；無需使用者輸入復原命令 |
| QA-41 | N、n、無效輸入、Ctrl+C、EOF、非互動輸入 | 拒絕／取消／缺少同意時不呼叫回滾、下載或建立交易，檔案樹及舊 journal／lock/profile 狀態不變；無效輸入重問、Ctrl+C 130；EOF 不視為預設 Y |
| QA-42 | 安全歸屬：R2 .pending/.published、已驗證備份、已提交／未知／外部替換檔、路徑越界、損毀／舊 journal | 只清除經現有回滾驗證屬於本次的檔，依既有機制還原合法備份；使用者同意不能覆蓋所有權檢查；世界、舊 JAR、設定、帳號資料及未知檔保留；不可安全完成則非零阻擋；三入口交易來源與目標須匹配，已提交傳統 JAR/ZIP 與原記錄保留；未知來源或舊格式不得以其他入口復原 |
| QA-43 | 活躍／不確定 writer、可證明殘 lock、預覽到確認間 journal 或檔案變更、重複取得非重入 lock、鎖釋放／重新取得間出現新 writer、並行安裝 | OPT-02 服務：唯一 owner/單次持鎖協定、同意後鎖下重檢、安全接手及新交易重驗，不死鎖、不越界或刪他人鎖。OPT-03 CLI：不在外層重複取鎖、不使用失效同意，範圍變更則阻擋或重新提示；N/取消不留下新 lock；復原成功後的新競爭不得開始寫入 |
| QA-44 | rollback 拋錯／部分成功／再次中斷、二次復原、完整成功 | 非完整成功均不得顯示 OK 或進下載／Profile；非零退出、保留恢復證據與未處理項；二次執行安全；例外時只釋放自己持有的鎖且保留證據；成功則確認無阻擋遺留後才繼續，不誤刪既有資料 |
| QA-45 | --dry-run 有／無遺留、危險 journal／lock | 只顯示計畫／阻擋原因，不問 Y、不跑 rollback、不建或刪 lock、journal、備份、目錄；前後檔案樹及雜湊不變 |
| QA-46 | 本次失敗自動回滾 vs 下次偵測需復原、--keep-partial；Windows NTFS 隔離實機新版真強制終止、無鎖正向及可驗證已停止 writer 殘鎖正向、Y/N、活躍／未知鎖負向 | OPT-02 服務 fault fixtures 與 OPT-03 CLI 自動化各自通過；OPT-04 REAL 分別取證：當次既有回滾語意不退化；N 保留檔案及殘鎖，Y 在可復原新版交易安全接手（若 OS 自動解鎖則證明實際釋放並依 §4.5.4 驗持久殘鎖分支／明確核准不適用），直接呼叫既有 Python 回滾且不要求使用者手動解鎖或輸入命令，驗證後重跑；活躍／未知鎖安全拒絕；保留原有資料雜湊及 R2 7 案/D8 8 案；不可人工預清 lock 冒充正向 PASS |

**新增矩陣狀態：** QA-29～46 均 TODO；QA-39～46（含 §6.4 子案例）及 QA-27/P0 是 P1-A Windows 必做，P1-B 重跑適用安全回歸並補 QA-27/P1-B、新清單整合；其中 Windows 自動化及 DEF-01/02/03/07/08 必做（QA-29～32、34 的故障注入部分、37、38），QA-33/35/36 與 QA-34 的耐久性實測為待核准設備驗收，可 BLOCKED 但不得冒充 PASS；Windows 安全核心缺陷不得以環境限制豁免。既有 Windows 294 項、D8/R2 15 項以及已實機完成的前置工程仍依 §2.2。

**分階段 QA 閘門：** QA-01～02、17～25、28～34、37～38 中適用既有 P0／傳統入口的子情境先在 P1-A 執行；QA-39～46 在 P1-A 完成全部 Windows 必做（含 QA-46 核准隔離實機）。QA-27/P0 在 OPT-04 是 Windows 必做真人冒煙；QA-03～16、26、QA-27/P1-B 及原多根／多 JAR／清單／新參數特有案例在 P1-B 按原計畫驗收；P1-B 也不得省略既有流程回歸。QA-33/35/36、34 真實耐久性按平台／設備分階段取證，未核准或設備不可用標 BLOCKED；只有主任可核准限 Windows 施工範圍，不能將其宣稱完整支援。具體案例重疊允許共用測試證據，但必須標明測試的入口與版本，不用 MOCK 取代 REAL 或 ACCEPTANCE。

### 6.1 測試檔案規劃

既有可重用測試：`tests/unit/test_dependency_resolver.py`（已含 8 個 d8_）、`test_fabric_api.py`、`test_transaction.py`（已含 7 個 r2_）、`test_qa_defects.py::test_junction_escape_rejected`、`test_loader_requirements.py`、`tests/integration/test_install_cli.py` 及舊下載器回歸。建議增加 `tests/unit/test_modpack_plan.py`、`tests/unit/test_mod_identity.py`、`tests/integration/test_modpack_install.py`，以多根、多 JAR 整合案例擴充既有 resolver / transaction 測試，不重複原缺陷測試或任意修改既有斷言。命名依實際原始碼調整。P1-A 建議優先擴充 test_install_cli.py、test_transaction.py 及既有傳統 CLI 測試（必要時新增 test_interactive_recovery.py，名稱僅提案）；mock/spy 驗證確認層直接呼叫既有 rollback 且與下載函式的呼叫順序，另以真實 tmp_path/journal 驗證不誤刪及無寫入，不能只靠 mock 證明實際安全。

**基準閘門：** 01B 須在未改產品程式的固定 main 衍生 worktree，實測 Windows Python 3.12/3.9 兩環境各 294 passed（0 failed, 0 skipped）、15 專項、junction、Ruff/diff；有差異先報告並釐清，不調整測試獲得全綠。開發後總數可以因新增案例而超過 294，以保留原用例及新 QA 全數符合為準。OPT-04 再以相同雙 Python 環境重跑及取證 QA-39～46；P1-B 07 重跑 P1-A 已增加的案例，不以 294 當作測試數上限。

### 6.2 建議指令（Windows / PowerShell）

以下只在核准後的 P1 隔離 worktree 執行，復用現有專屬虛擬環境；若沒有才建立。Python 3.12 與 3.9 使用不同環境，不使用全域 Python。先確認 NTFS TEMP 及模組載入來源，避免錯用舊專案的 editable install。

```powershell
# 僅在尚無 .venv 時建立，確認所選直譯器版本
python --version
if (-not (Test-Path -LiteralPath '.\.venv\Scripts\python.exe')) {
    python -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw '建立虛擬環境失敗' }
}
$py = (Resolve-Path '.\.venv\Scripts\python.exe').Path
& $py -m pip install -e ".[dev]"
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = '1'
& $py --version
& $py -m pytest --version
& $py -m ruff --version
& $py -c "import minecraft_tools; print(minecraft_tools.__file__)"
& $py -m pytest -q -rs
& $py -m pytest -v -k "r2_ or d8_"
& $py -m pytest tests/unit/test_qa_defects.py::test_junction_escape_rejected -vv
& $py -m pytest tests/unit/test_dependency_resolver.py tests/unit/test_fabric_api.py tests/unit/test_transaction.py -v
& $py -m pytest tests/integration/test_install_cli.py -v
& $py -m ruff check src tests
git diff --check
```

每條原生命令核對 $LASTEXITCODE；測試 FAIL 或非預期 SKIP 停止相關階段，不直接以 exit 0 代表必測項全部通過。使用相同 worktree 的獨立 Python 3.9 環境（可由 uv 在暫存路徑建立）再跑完整與專項；保留工具版號、命令、退出碼、PASS/FAIL/SKIP 數與原始輸出。歷史工班已記錄 3.12.10 / pytest 9.2.0、3.9.25 / pytest 8.4.2，Ruff 0.17.8；實際可用版本由環境決定，差異必須留紀錄。不移除或放寬既有測試；歷史 R1 排除仍保留記錄。

Mock 測試稱 MOCK，真實網路及隔離安裝稱 REAL，真人啟動稱 ACCEPTANCE，三者不能互相替代。真實測試須挑選當時所有要求根模組均有相容版本的清單，若現有 17 個模組尚未全更新則如實回報 BLOCKED，另經使用者核准用可相容測試清單驗收；不能擅改其 mods.json 來假裝成功。

### 6.3 新增驗收執行與證據要求

- OPT-04、07/08 各環境使用獨立暫存目錄與測試資料，記錄 OS、檔案系統、Python、pytest/Ruff 版本、main/feature SHA、命令、退出碼、PASS/FAIL/SKIP、執行前後檔案清單、雜湊、交易及復原結果。Linux/macOS 不直接套 Windows 專屬路徑；以獨立虛擬環境分別執行相同 pytest/Ruff 與平台適用專項，測試路徑由當地平台決定。
- Windows 真實非硬連結驗收只在獨立測試磁碟／映像及經核准的路徑執行；不格式化現有磁碟、不掛載使用者正式遊戲目錄、不刪除非本次受控檔案。記錄硬連結能力、失敗退出與檔案清單比對。
- 斷電實測僅允許可拋棄 VM 快照／專用測試環境，不能直接使主任的工作電腦斷電。若無條件，記 QA-34 REAL BLOCKED，保留 subprocess 強制終止測試證據；不保證硬體/檔案系統損毀可回復。
- 新測試建議擴充既有 test_modrinth、test_vanillatweaks、test_downloads、test_transaction 及整合 test_flows，依實際適配另建測試；新增命令及測試檔名需等實作才定稿，不將尚不存在的 test ID 當成 PASS。
- QA-38 以測試紀錄表交付：情境／入口／前置檔案、實際操作、預期安全結果、實際結果、PASS/FAIL/BLOCKED、重現及補測 ID、修復與回歸證據。主任驗收期間的新缺陷需記入 Work.md，安全核心 FAIL 停工修正再複驗。測試通過並不代表未探索情境沒有 Bug。

### 6.4 v0.6 細化驗收分工及實機證據（保留原 QA ID）

以下帶有「服務／CLI／REAL」「P0／P1-B」的字尾只為同一 QA 的驗收子案例及責任標記，並非新增正式 QA ID。OPT-02、OPT-03 可分別宣告其責任子案例 PASS，但 QA 的 Windows 整體 PASS 必須等適用的全部子案例均已驗收；無該類型者標不適用並說明證據。OPT-04 不能依舊版歷史數字或上游 MOCK 宣告新功能 REAL/ACCEPTANCE。

| QA／子案例 | OPT-02 服務驗收（不依賴 CLI） | OPT-03 互動／整合驗收 | OPT-04 Windows 完整驗收 |
|---|---|---|---|
| QA-30/31 傳統 JAR/ZIP | 各自 fixture 驗目標、提交、歸屬、並行鎖、備份/紀錄、不覆蓋與未提交復原；證據不足的格式安全拒絕 | 各入口用相容服務路由，確認／拒絕／取消、失敗及未知項保留；不偷轉成遊戲回滾 | 原入口正向下載、重跑、隔離中斷及恢復/拒絕情境回歸，原有逐項成功與 ZIP 命名保留，核准 REAL 才執行 |
| QA-32/43 鎖與競爭 | 安全接手新版確定殘鎖、活躍／不明鎖阻擋、兩 writer 競爭、重入/重複取鎖、釋鎖/重新取得期間新 writer、錯誤釋放；驗證不死鎖、沒有雙 owner | call spy/trace 驗實際服務、Y 後才變更、拒絕無寫入、鎖後重驗與失效同意阻擋；新安裝不能跨過鎖後檢查 | 併發/殘鎖 REAL 及 QA-46 的新交易強制終止，正向不得人工清鎖；負向保留鎖、檔案及 journal |
| QA-39/42/44/45 | 唯讀 preview、資料歸屬、鎖內重檢、回滾結果與失敗狀態、可重試；服務無互動 I/O | 真實 CLI 情境下顯示結果、完整成功才續行、失敗／乾跑不寫入、N/EOF/Ctrl+C 不誤操作、保留證據 | 全量自動化不退化，隔離檔案樹與 hash 對照證明，不以 mock success 代替 |
| QA-40/41 | 不涉及 Y/n 輸入 UI；僅驗安全服務與無寫入 preview（由 §4.5.4 規範） | 三種同意直接呼叫既有 Python 服務；N/n、無效輸入、取消、EOF、非互動 stdin、乾跑，不用 shell；無失效同意 | 既有流程的實機 Y/N 及主任探索式操作證據 |
| QA-46 交易中斷 | 既有當次 auto rollback/keep-partial、真子程序退出及 journal/lock 歸屬、二次回滾、殘鎖接手的服務 fixture | 重啟偵測、同意才接手及正常復原、不安全阻擋、本次失敗仍自動回滾；對 CLI 注入故障 | REAL：以下獨立的安全正向／負向實機清單全過，P1-B 重新跑適用整合 |
| QA-27/P0 | 原 Profile/備份及既有目標 root 安裝的服務測試回歸；不操作真人 Launcher | QA-01/22/24：無遺留、回滾後續行、--add-profile / --dry-run 及 Profile 失敗皆按原契約 | ACCEPTANCE：經主任另行核准，正常安裝及復原後重跑各自驗 Profile，官方 Launcher 實際啟動並進測試世界；保存限定證據 |
| QA-27/P1-B | 不屬 P1-A 新功能 | 不屬 P1-A 新功能 | P1-A 不宣告本子案例 PASS；P1-B 08 仍須實際載入新清單與相依性 |

**OPT-04／QA-46 隔離 Windows 真實中斷驗收（REAL）：**

1. 用 P1-A 實際版本在已核准 NTFS 隔離目錄，建立固定計畫及原有檔案／世界／設定／紀錄的雜湊基準。以受控子程序強制終止於已有交易及可確認歸屬的下載／發布階段，保存退出、PID/身份、journal 與鎖狀態；分別建立獨立的 N 與 Y 案例，保持其各自原始殘留。禁止對使用者正式電腦進行斷電或對正式遊戲資料造故障。
2. 新版可驗證的殘鎖正向例：重啟、展示範圍、按 N → 原殘鎖、journal、遊戲檔及既有檔皆不變且未新下載；另一獨立案例按 Y 或 Enter → 單一安全接手、重檢、直接既有 Python rollback、復原驗證並繼續安裝。不手動移除 lock、不手打 rollback、不可用預先構造的無鎖 fixture 代替這個正向。若核准的 OS lock 機制在真實 kill 後自動釋鎖，記錄實際釋放及其排他安全證據，若仍有持久 marker，另以受控實際檔案／journal fixture 驗證持久殘鎖分支；若不存在該分支，依 §4.5.4 的證據和核准判定不適用，不能偽造原 process 仍占鎖；無法確認則不要宣告 PASS。
3. 負向例：活躍 writer、身份不確定／舊格式、預覽後替換、併發接手或新 writer 介入、回滾再中斷；均不得越權、刪他人鎖、修改舊資料或假報完整成功，保存可用證據。對不可復原的例外維護另記錄，不把其人工流程算一鍵成功。
4. 核對合法已復原範圍、保留項、原檔雜湊、終了狀態與無本次孤立檔；使用固定計畫重跑確認新增 0 或只補欠缺，核對新交易排他與完整提交。保留控制台輸出、退出碼、服務呼叫證據及測試前後檔案清單。

**OPT-04／QA-27/P0 隔離官方 Launcher 冒煙驗收（ACCEPTANCE）：**

- 主任先核准真實網路下載、專用測試 instance 及官方 Launcher Profile 操作（獨立於正式世界及設定；先備份並比對既有官方設定，禁止讀取/傳輸帳號憑證）。選用已可相容且合法的 Minecraft＋Fabric＋Fabric API 固定測試版本，沿用 P0 已有命令，**不得使用 --mods-config**，使用專用 Profile／測試世界、實際官方 Launcher 登入由本人／官方處理。
- 正常安裝：成功預覽（無寫入）、成功建立測試 Profile、啟動官方 Launcher 並進入測試世界，查驗遊戲與 Loader/API 及既有 Profile/設定保護。復原後重跑：沿用 QA-46 安全真實回滾後成功完成固定 P0 安裝並建立／補齊 Profile，實際再次啟動及進入測試世界，核對舊檔雜湊與結果。隔離 Launcher 設定能力須在 01A 確認；若需操作真實 Launcher 設定，必須先另外核准受控備份與測試 Profile 隔離，不直接寫正式世界。
- 交付兩條實際路徑的 CLI 原始輸出、交易/重跑與 Profile 狀態、版本、必要且去敏 log/截圖、檔案雜湊及真人結果。若無法取得真人核准、可用設備、相容測試版本或合法隔離條件，QA-27/P0 記 BLOCKED 且 OPT-04 不得通過；不得等 P1-B 才補此 P0 安全回歸。P1-B QA-27/P1-B 仍需另驗整份清單與依賴載入。

## 7. Git 施工隔離與人工核准（v0.7）

已驗收的固定 main 快照為 `f0a4575523040c08e43e202b320aec3650811611`；舊分支已清理，禁止重建舊分支或再次套用 v0.3 補丁。此為先前驗收的快照，不代表當前 GitHub 即時狀態，本次不查閱或操作 GitHub，也不得用任何方式同步遠端。僅主任交付正式開工指令、BR-01～09 全數通過後，授權在 01A 建立單一本機分支 `feature/P1-work`；這不是 01B／產品施工或遠端的授權。

### 7.1 P1-01A — 先建分支前置閘門，再唯讀勘查

按 §0.3 的 BR-01～09 和 P1-01A_施工指令.md v0.3 Step A0/A1 逐項執行。配套指令有完整 PowerShell 防呆、前後 SHA、ref、工作樹、Git 作業及路徑/衝突檢查；不要將下列示意命令單獨執行。必須從已確認、乾淨且位於 main 的 repo，以明確指定的固定 commit 建分支，不能從不明 HEAD 或 origin/main 建立。

```powershell
# 這是 01A 唯一核准 Git 寫入，僅在完整配套檢查 BR-01～09 全部 PASS、
# 主任已交付開工指令且建立前重查一致後，才執行。
$base = 'f0a4575523040c08e43e202b320aec3650811611'
$branch = 'feature/P1-work'
git branch --no-track $branch $base
if ($LASTEXITCODE -ne 0) { throw '本機分支建立失敗，停止並回報' }
# 隨後按配套指令驗證 ref / SHA / upstream / HEAD / status / worktree；
# 不切換目前 main，不建立 worktree，不操作遠端。
```

若任何 BR 閘門失敗，禁止建立分支；若建立後任何驗證異常、或原始碼勘查有阻擋項，保留狀態並提交主任處理，不自動刪除／reset／重建分支。若分支已存在亦停工回報，不以重複開工指令當作自動覆蓋的授權。勘查以固定提交物件及本機歷史文件、原始碼、測試內容為準；不能匯入／執行產品、跑 pytest/Ruff、建立 lock/journal、實際 rollback/下載或寫 repo 檔案。報告在對話中直接輸出；只有主任另行要求才可在 repo 外指定位置保存報告，不寫 docs/Work.md。

01A 完成必須交付 BR 證據、分支已建立與前後不變性結果、§4.5.4 真實 Python 呼叫鏈及 §5.4 交接清單、§6.4 子案例可行性／阻擋項、01B 待核准事項。提交後立即停工等待：01B 在主任明確核准之前永遠是 BLOCKED，不能自行認定可進入。

### 7.2 P1-01B — 主任核准後沿用已存在分支建立隔離 worktree

僅在主任確認 01A PASS 並明示核准 01B 後才可執行。重新核對 BR-01～09 對原 main 的適用項與先前報告；與 01A 不同的是，本階段必須確認指定本機分支**已存在**、SHA 仍等於固定 base、無 upstream、未被任何 worktree 占用、沒有未核准的提交／ref 移動，預定隔離路徑仍不存在。若任何狀態已變更、中途其他程序寫入或分支缺失，先停工回報，不再建分支、不 reset、不 fetch/pull，不依下列示例跳過前置檢查。

```powershell
# 未經主任核准 01B，不得執行。
# 先人工重查 §7.2 前置、原有工作樹和 Git 作業清單；
# 只使用 01A 已建立且已驗證的同一個本機分支。
$env:GIT_OPTIONAL_LOCKS = '0'
$env:GIT_NO_LAZY_FETCH = '1'
$base = 'f0a4575523040c08e43e202b320aec3650811611'
$branch = 'feature/P1-work'
$root = git rev-parse --show-toplevel
if ($LASTEXITCODE -ne 0 -or -not $root) { throw '非正確 Git repo，停止' }
# 先人工確認 $root 即 01A 回報的正確 Minecraft-Tools repo
Set-Location -LiteralPath $root
$dirty = @(git status --porcelain=v1 --untracked-files=all)
if ($LASTEXITCODE -ne 0 -or $dirty.Count -ne 0) { throw '原工作區不乾淨或無法檢查，停止' }
$currentBranch = git branch --show-current
if ($LASTEXITCODE -ne 0 -or $currentBranch -ne 'main') { throw '原 worktree 不是 main，停止' }
$mainSha = git rev-parse --verify refs/heads/main
if ($LASTEXITCODE -ne 0 -or $mainSha -ne $base) { throw 'main 基準不符，停止' }
$head = git rev-parse HEAD
if ($LASTEXITCODE -ne 0 -or $head -ne $base) { throw 'HEAD 不符，停止' }
$branchSha = git rev-parse --verify "refs/heads/$branch"
if ($LASTEXITCODE -ne 0 -or $branchSha -ne $base) { throw '01A 分支缺失或 SHA 已變動，停止' }
$upstream = git for-each-ref --format='%(upstream)' "refs/heads/$branch"
if ($LASTEXITCODE -ne 0 -or -not [string]::IsNullOrWhiteSpace(($upstream -join ''))) {
    throw '分支 upstream 狀態異常，停止'
}
$registered = @(git worktree list --porcelain)
if ($LASTEXITCODE -ne 0 -or $registered -contains "branch refs/heads/$branch") {
    throw 'worktree 檢查失敗或 P1 分支已被占用，停止'
}
$registered
$plannedWorktree = Join-Path (Split-Path -Parent $root) 'Minecraft-Tools-P1'
if (Test-Path -LiteralPath $plannedWorktree) { throw '預定 worktree 路徑已存在，停止' }
# 再確認 01A 報告、其他 worktree、無正在進行 Git 作業及無競爭寫入，
# 所有條件通過才建立。不要使用 -b/-B/--force、不要再次 git branch。
git worktree add $plannedWorktree $branch
if ($LASTEXITCODE -ne 0) { throw '建立 worktree 失敗，停止並回報' }
Set-Location -LiteralPath $plannedWorktree
$workBranch = git branch --show-current
if ($LASTEXITCODE -ne 0 -or $workBranch -ne $branch) { throw '新 worktree 分支異常，停止' }
$workHead = git rev-parse HEAD
if ($LASTEXITCODE -ne 0 -or $workHead -ne $base) { throw '新 worktree HEAD 異常，停止' }
$workDirty = @(git status --porcelain=v1 --untracked-files=all)
if ($LASTEXITCODE -ne 0 -or $workDirty.Count -ne 0) { throw '新 worktree 不乾淨，停止' }
git worktree list --porcelain
if ($LASTEXITCODE -ne 0) { throw '無法驗證 worktree，停止' }
# 再核對原 worktree 仍為 main/base 且工作區乾淨，才按 §6.2 執行雙 Python baseline。
```

- main 視為受保護基準，不在其上施工。01B 新 worktree 必須 checkout `feature/P1-work` 且 HEAD 等於固定 base，再執行 §6.2 基準；由於分支已在 01A 建立，不得使用 `git worktree add -b` 或新建替代分支。異常保留現況，回報主任。
- **施工順序只依 §5.1～5.2**：P1-A 01A（BR 閘門、唯一分支建立、唯讀勘查）→ 01B（主任核准後沿用分支隔離）→ OPT-01 → OPT-02 → OPT-03 → OPT-04 → [P1-A 驗收 PASS ＋ 主任核准] → P1-B 03A → 02A → 02B → 04 → 05 → 06A → 03B → 06B → 07 → 08。每階段更新 docs/Work.md（01A 例外，只在回報中記錄），FAIL/BLOCKED 或未核准時不得往下推。
- 不執行 fetch、pull、push、ls-remote、GitHub API、PR 或其他遠端操作；commit、merge、rebase、刪除分支／worktree 等除非使用者日後另外明確核准，否則禁止。過去的合併及分支清理核准不自動延伸到 P1。
- Git Worktree 只隔離程式碼，不隔離遊戲目錄；所有自動化測試必須設定 NTFS 暫存 root。虛擬環境、快取、測試報告原始檔及補丁包不得納入 Git 版控。
- 只使用合規的公開 API；真實下載、遊戲啟動、讀取真實 Launcher 設定均另行核准。
- 現有 README/README_EN 已反映 D8/R2 及硬連結限制，維持其 P1 未實作狀態；正式 P1 驗收完成後才更新已支援的新指令與功能（同步 README_EN.md、Architecture、Integration Matrix 和 Work）。

## 8. 完成定義與移交

P1-A 完成先滿足：

- 既有指令、兩種使用方式的現有能力及傳統 ZIP 流程正常；輸入、防呆、故障、殘鎖、交易保護與安全提示均符合核准契約。
- QA-39～46 全部 Windows 必做（含 §6.4）PASS；新版可驗證殘鎖的使用者按 Y/y/Enter 由程式安全接手，直接呼叫既有 Python 回滾函式，不要求手動解鎖或輸入指令；活躍/未知/舊證據不足一律阻擋；復原驗證成功才繼續，拒絕／取消／不安全／失敗時保留資料並停止。
- OPT-04 完成雙 Python 完整回歸、15 專項、junction、Ruff/diff、既有流程 REAL 重跑／隔離實機回滾（QA-46 正向不得人工清鎖）、QA-27/P0 兩路官方 Launcher 真人冒煙與主任探索式驗收，保留 294 baseline 的所有案例；設備相關待驗項如實列管。
- 在 Work.md 記錄 §5.4 交接結果、P1-A 變更、未驗收項及安全限制、測試命令與實際結果、已驗收本機基準／diff；主任明確核准進 P1-B 前不得施工新功能。

P1-B／整體 P1 完成仍須同時滿足以下原有交付條件及 P1-A 全量回歸：

- 傳統使用方式以及 Vanilla Tweaks 回歸正常，P0 未帶參數的命令相容。
- 顯式清單部署可把所有要求且相容的根模組與必要相依性安裝到指定獨立 instance。
- Fabric API 不重複下載／部署，舊版及未管理 JAR 不被覆蓋或刪除；既有 D8/R2 15 案持續 PASS，並通過新整份清單多根相依及多 JAR 交易回歸。
- 解析與下載錯誤明確，交易回滾可驗證；Profile 失敗可恢復且不假報成功。
- Windows 官方 Launcher 顯示目標 Profile、合法登入後啟動成功，確認指定模組載入；沒有世界同步承諾。
- Windows Python 3.9/3.12 既有 294 案不退化、Windows 必做新 QA 完整通過、0 failed/非預期 skipped，NTFS junction 通過；Ruff/diff 成功。真實重跑及 P1 官方 Launcher 驗收取證；QA-29～46 的 Windows 必做防護、互動式回滾與探索式驗收通過，真實非硬連結磁碟、跨平台與斷電耐久性分項列 PASS/FAIL/BLOCKED，若缺設備或核准不得宣稱該環境支援。
- 傳統下載器的輸入降級、交易／中斷復原、殘鎖及 ZIP 安全邊界有明確驗收；不得以懶人包的交易 PASS 替代傳統入口。
- README/README_EN 與實際功能一致，保留 GPL-3.0-only、帳號安全聲明與使用者原有資料。
- 提供變更清單、Git diff、完整測試報告、實機證據、剩餘限制、合併建議；未經人工核准不得合併。


## 9. Claude Code 施工啟動指令（待主任選擇開工時間）

請完整閱讀本文件 v0.7 及配套 P1-01A_施工指令.md v0.3，依 §0.3／§7.1 完成 BR-01～09 分支建立前提，再執行 P1-01A 的條件式本機分支建立及唯讀勘查。以先前已驗收 main 固定快照 `f0a4575523040c08e43e202b320aec3650811611` 為候選基準，核對本機 main SHA、工作區、Git worktree、P0 與 FIX-001 R2 / FIX-002 D8 已驗收狀態，以及現有 294 回歸、15 專項、junction 及 Launcher 實機紀錄。不得重建已刪除的舊施工分支或再套補丁。

確認 `--mods-config` 及嚴格相依性策略是否適合現有程式，提出檔案級變更清單、介面契約、現行 16 子階段 DAG 與測試設計。先完成 P1-A OPT-01～04；01A 必須交付 §4.5.4 的函式呼叫鏈與唯一鎖所有權、可驗證殘鎖、三入口適配契約及 §5.4/§6.4 分工；OPT-02 先做服務與故障驗收，OPT-03 再接確認層，OPT-04 驗收真正強制終止後一鍵復原（正向不得人工解鎖）與 QA-27/P0 官方 Launcher 冒煙；不用 shell/subprocess 或複製演算法。P1-A 驗收閘門未通過或主任未核准前，禁止新增 --mods-config 及其他 P1-B 功能。02B 重用已修 D8；05、06A、06B 重用已修 R2 的歸屬保護及交易，專注多模組新契約和跨層回歸。DEF-01～09 與 QA-29～46 須逐項對照 §2.4、§4.4～4.5、§5.1、§6；先提方案讓主任核准傳統交易、殘鎖策略及跨平台／實測設備，不擅自改動正常傳統語意或替未驗收項目宣告 PASS。請以 §5.1～5.2 的施工序列為唯一依據，不以 Task ID 數字順序施工。

本階段唯一核准 Git 寫入為 BR-01～09 全 PASS 且主任交付開工指令後，建立本機 feature/P1-work（不設 upstream、不切換、不建立 worktree）；不得修改 main 或其他分支／檔案、改程式、commit、push、merge、測試、使用 GitHub 或真實 Launcher。交付完整 P1-01A 勘查報告後立即停止；等待主任確認 01A PASS 並明確核准 01B 開工後，才依 §7.2 重驗既有 feature/P1-work、沿用建立隔離 worktree（不加 -b、不重新建分支），再依 §6.2 重跑 3.12/3.9 的 294 項基準及 15 專項並確認 junction，以 §5 施工。每階段完成後回報、等待核准；不得提前接 CLI（OPT-03 只在 OPT-02 服務 PASS 後；P1-B 另按 03B）或動用真實 Minecraft 環境（OPT-04 / 07 / 08 需另行核准）。如果發現設計或相依關係有問題，先停止，提出原始碼證據、變更理由、調整後的 DAG／施工順序及 QA 影響，等主任核准才調整。

本次 v0.7 為 ChatGPT 依主任 2027-01-02 授權同步分支及施工權限，新增 §0.3 BR-01～09 閘門、更新 01A 分支建立與 01B 隔離交接及完整指令；v0.6 五項技術補強規格、原 16 個子階段、直接相依順序、QA-01～46、DEF-01～09 及 D8/R2 歷史結案證據全數保留。唯一鎖所有權、安全殘鎖方案、三入口實際適配仍由 01A 依實際程式碼確認，非已存在或已驗證的新功能。新版已具備交付 01A 開工指令的文件條件，但 BR-01～09 未實際檢查、feature/P1-work 尚未建立、01A 尚未執行／驗收，01B、實作及實機均待分階段核准。未重新勘查 GitHub、未執行 Windows pytest、實際下載或 P1 施工。GitHub 未修改。
