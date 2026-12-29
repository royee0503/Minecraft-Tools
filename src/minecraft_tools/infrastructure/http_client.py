"""HTTP 重試規則：連線錯誤、逾時、5xx、429 最多嘗試 MAX_ATTEMPTS 次。"""

from __future__ import annotations

import time
from email.utils import parsedate_to_datetime
from typing import Callable

import requests

MAX_ATTEMPTS = 3            # 最多嘗試幾次
MAX_RATE_LIMIT_WAIT = 60    # 遇到 429 時，最多願意等幾秒再重試


class InsecureURLError(requests.exceptions.InvalidSchema):
    """網址不是 HTTPS。不重試。"""


class _BlockHTTP(requests.adapters.BaseAdapter):
    def send(self, request, **kwargs):
        raise InsecureURLError(f"只允許 HTTPS：{request.url}")

    def close(self):
        pass


def secure(session: requests.Session) -> requests.Session:
    """讓這個 session 拒絕所有 http:// 請求，包含伺服器的重新導向。"""
    session.mount("http://", _BlockHTTP())
    return session


def require_https(url: str) -> None:
    if not url.lower().startswith("https://"):
        raise InsecureURLError(f"只允許 HTTPS：{url}")


def rate_limit_wait(response: requests.Response) -> int:
    """
    429 回應要求等待的秒數。
    優先讀 Retry-After（秒數或 HTTP 日期），其次 X-Ratelimit-Reset；
    讀不到或格式不對時當作 10 秒。
    """
    value = response.headers.get("Retry-After") or response.headers.get("X-Ratelimit-Reset")
    if value is None:
        return 10
    try:
        return max(1, int(float(value)))
    except (ValueError, OverflowError):
        pass
    try:
        return max(1, int(parsedate_to_datetime(value).timestamp() - time.time()) + 1)
    except (TypeError, ValueError, OverflowError):
        return 10


def retry_delay(
    response: requests.Response,
    attempt: int,
    on_rate_limit: Callable[[int], None] | None = None,
) -> float | None:
    """這個回應該等幾秒後重試；不該重試時回傳 None。"""
    if attempt >= MAX_ATTEMPTS:
        return None
    if response.status_code == 429:
        wait = rate_limit_wait(response)
        if wait > MAX_RATE_LIMIT_WAIT:
            return None
        if on_rate_limit:
            on_rate_limit(wait)
        return wait + 1
    if response.status_code >= 500:
        return attempt
    return None


def send(
    request: Callable[[], requests.Response],
    on_rate_limit: Callable[[int], None] | None = None,
) -> requests.Response:
    """
    執行一次請求並依規則重試。

    回傳最後一次的回應（可能仍是錯誤狀態，由呼叫端判斷）；
    最後一次仍連不上時丟出 requests.RequestException。
    """
    attempt = 1
    while True:
        try:
            response = request()
        except InsecureURLError:
            raise
        except requests.RequestException:
            if attempt >= MAX_ATTEMPTS:
                raise
            time.sleep(attempt)
        else:
            delay = retry_delay(response, attempt, on_rate_limit)
            if delay is None:
                return response
            time.sleep(delay)
        attempt += 1
