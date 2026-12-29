# 參與開發 / Contributing

## 環境

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[dev]"
.\.venv\Scripts\python -m pytest
.\.venv\Scripts\python -m ruff check .
```

支援 Python 3.9 以上。

## 規則

- 分層相依方向：`cli` → `core`/`services` → `providers` → `infrastructure`。
- 測試不得連網路，也不得讀寫真實的 `.minecraft` 或下載資料夾；一律使用暫存目錄。
- 不覆蓋、不刪除使用者的檔案；下載僅接受 HTTPS 並盡可能驗證雜湊。
- 不收集帳號或 token，不繞過遊戲授權。
- 不提交遊戲檔案、模組、材質包、個人資料或本機路徑。
- 修正缺陷時一併加上可重現該缺陷的測試。
- 授權為 GPL-3.0-only，貢獻內容視為同意以此授權發布。

**English:** run `pytest` and `ruff check .` before opening a pull request. Tests must
stay offline and use temporary directories only. Contributions are GPL-3.0-only.
