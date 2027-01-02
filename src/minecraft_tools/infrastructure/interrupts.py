"""Ctrl+C 處理：讓清理工作能做完。只影響本程序的主執行緒。"""

from __future__ import annotations

import contextlib
import signal
import threading
from collections.abc import Callable, Iterator

NOTICE = "正在清理，完成後才會停止，請稍候。請不要關閉視窗。"


@contextlib.contextmanager
def _handle(handler) -> Iterator[None]:
    previous = None
    if threading.current_thread() is threading.main_thread():
        previous = signal.getsignal(signal.SIGINT)
    # None（非 Python 設定的處理）或原本就忽略時，不更動。
    if previous is None or previous == signal.SIG_IGN:
        yield
        return
    signal.signal(signal.SIGINT, handler)
    try:
        yield
    finally:
        signal.signal(signal.SIGINT, previous)


@contextlib.contextmanager
def interrupt_once(notify: Callable[[str], None] = print) -> Iterator[None]:
    """第一次 Ctrl+C 照常中斷；收尾期間再按不會打斷收尾。"""
    seen = False

    def handler(signum, frame) -> None:
        nonlocal seen
        if seen:
            notify(NOTICE)
            return
        seen = True
        raise KeyboardInterrupt

    with _handle(handler):
        yield


@contextlib.contextmanager
def deferred(notify: Callable[[str], None] = print, reraise: bool = False) -> Iterator[None]:
    """
    區塊內的 Ctrl+C 延後處理，讓回滾完整做完。
    reraise 時，做完後再丟出 KeyboardInterrupt，使用者的取消仍然有效。
    """
    pressed = False

    def handler(signum, frame) -> None:
        nonlocal pressed
        pressed = True
        notify(NOTICE)

    with _handle(handler):
        yield
    if pressed and reraise:
        raise KeyboardInterrupt
