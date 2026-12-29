"""預期內的錯誤類別。"""

from __future__ import annotations


class ModrinthError(Exception):
    """預期內的錯誤（設定、API、下載），主程式會統一捕捉並顯示。"""


class DownloadError(Exception):
    """檔案下載或驗證失敗。"""


class VanillaTweaksError(Exception):
    """預期內的錯誤（網路、網站回傳失敗等）。"""


class VersionNotFoundError(VanillaTweaksError):
    """網站沒有這個版本的資料（可以請使用者重新輸入）。"""


class InstallError(Exception):
    """遊戲安裝流程中的預期錯誤。"""


class DependencyError(InstallError):
    """相依性無法滿足：缺少、版本衝突或互不相容。"""
