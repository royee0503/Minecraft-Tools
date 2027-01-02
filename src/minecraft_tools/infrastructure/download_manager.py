"""串流下載、重試、驗證與原子發布。"""

from __future__ import annotations

import time
import uuid
import zipfile
from pathlib import Path
from typing import Any, Callable

import requests

from ..core.exceptions import DownloadError
from .checksum import expected_hash, find_mismatch
from .filesystem import publish, unique_path
from .http_client import MAX_ATTEMPTS, InsecureURLError, require_https, retry_delay

TIMEOUT = (10, 60)          # (連線逾時, 讀取逾時) 秒
CHUNK_SIZE = 1024 * 256     # 每次讀寫 256 KB


def _download(
    session: requests.Session,
    url: str,
    destination: Path,
    timeout: tuple[int, int],
    find_problem: Callable[[Path], str | None],
    finish: Callable[[Path], Path],
    on_temp: Callable[[Path], None] | None = None,
) -> Path:
    """
    下載到唯一的暫存檔，通過檢查後交給 finish 發布。

    連線錯誤、逾時、傳輸中斷、5xx、429 與內容檢查失敗會重試。
    其他 4xx 與磁碟錯誤不重試。每次嘗試的暫存檔都會清除。
    """
    require_https(url)
    destination.parent.mkdir(parents=True, exist_ok=True)

    for attempt in range(1, MAX_ATTEMPTS + 1):
        is_last = attempt == MAX_ATTEMPTS
        temp_path = destination.with_name(f".{destination.name}.{uuid.uuid4().hex[:8]}.part")
        if on_temp:  # 建立之前先記下名稱，強制終止後才能確認歸屬
            on_temp(temp_path)
        try:
            with session.get(url, stream=True, timeout=timeout) as response:
                delay = retry_delay(response, attempt)
                if delay is None:
                    response.raise_for_status()
                    with temp_path.open("xb") as output:
                        for chunk in response.iter_content(chunk_size=CHUNK_SIZE):
                            output.write(chunk)

            if delay is None:
                problem = find_problem(temp_path)
                if problem is None:
                    return finish(temp_path)
                if is_last:
                    raise DownloadError(problem)
                delay = attempt
        except (requests.HTTPError, InsecureURLError):
            raise
        except requests.RequestException:
            if is_last:
                raise
            delay = attempt
        finally:
            temp_path.unlink(missing_ok=True)

        time.sleep(delay)

    raise DownloadError("重試後仍下載失敗。")


def download_file(
    file_info: dict[str, Any],
    destination: Path,
    session: requests.Session,
    on_temp: Callable[[Path], None] | None = None,
) -> None:
    """
    下載檔案到 destination，並驗證大小與雜湊值。
    沒有 SHA-512/SHA-1 就不下載。正式檔只會在驗證通過後出現，且絕不覆蓋既有檔案。
    """
    filename = destination.name
    if expected_hash(file_info) is None:
        raise DownloadError(f"{filename} 沒有可用的 SHA-512/SHA-1，為安全起見不下載。")

    def finish(temp_path: Path) -> Path:
        publish(temp_path, destination)
        return destination

    try:
        _download(
            session, file_info["url"], destination, TIMEOUT,
            lambda path: find_mismatch(path, file_info, filename), finish, on_temp,
        )
    except FileExistsError as exc:
        raise DownloadError(f"檔案已存在，未覆蓋：{filename}") from exc
    except requests.RequestException as exc:
        raise DownloadError(f"下載 {filename} 失敗：{exc}") from exc


def download_zip(
    session: requests.Session,
    url: str,
    destination: Path,
    timeout: tuple[int, int] = TIMEOUT,
) -> Path:
    """
    下載 ZIP，確認是有效的 ZIP 之後才以正式檔名發布。
    檔名重複時加上 (1)、(2)…。網站沒有提供雜湊，只能檢查 ZIP 結構。
    """

    def finish(temp_path: Path) -> Path:
        while True:
            target = unique_path(destination)
            try:
                publish(temp_path, target)
                return target
            except FileExistsError:
                continue

    try:
        return _download(
            session, url, destination, timeout,
            lambda path: None if zipfile.is_zipfile(path) else "下載的檔案不是有效的 ZIP。",
            finish,
        )
    except requests.RequestException as exc:
        raise DownloadError(f"下載 ZIP 失敗：{exc}") from exc
