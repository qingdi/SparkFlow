"""
简单内存限流：按 key（如 IP）统计时间窗口内次数，超限返回 True。
适用于单实例；多实例需改用 Redis 等（见安全自查 7.3）。
"""

import time
from collections import defaultdict
from threading import Lock

# key -> 时间戳列表（仅保留窗口内的）
_store: dict[str, list[float]] = defaultdict(list)
_lock = Lock()

# 登录限流：每 IP 每 60 秒最多 10 次
LOGIN_WINDOW_SECONDS = 60
LOGIN_MAX_ATTEMPTS = 10


def is_rate_limited(key: str, window_seconds: int = LOGIN_WINDOW_SECONDS, max_attempts: int = LOGIN_MAX_ATTEMPTS) -> bool:
    """
    记录一次请求并判断是否超限。
    返回 True 表示已限流（应返回 429），False 表示未超限。
    """
    now = time.monotonic()
    cutoff = now - window_seconds
    with _lock:
        times = _store[key]
        times[:] = [t for t in times if t > cutoff]
        if len(times) >= max_attempts:
            return True
        times.append(now)
    return False
