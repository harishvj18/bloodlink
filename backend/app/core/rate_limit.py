from collections import defaultdict
import threading
import time

from fastapi import HTTPException, Request

_lock = threading.Lock()
_hits: dict[tuple[str, str], list[float]] = defaultdict(list)


def extract_client_ip(request: Request | None) -> str:
    if request is None:
        return "unknown"
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip() or "unknown"
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


def check_rate_limit(bucket: str, key: str, limit: int, window_seconds: int = 60) -> None:
    if limit <= 0:
        return
    now = time.monotonic()
    cutoff = now - window_seconds
    with _lock:
        timestamps = [ts for ts in _hits[(bucket, key)] if ts > cutoff]
        if len(timestamps) >= limit:
            _hits[(bucket, key)] = timestamps
            raise HTTPException(
                status_code=429,
                detail="Too many authentication attempts. Please try again in a minute.",
            )
        timestamps.append(now)
        _hits[(bucket, key)] = timestamps


def enforce_auth_rate_limit(
    bucket: str,
    request: Request,
    email: str | None,
    limit: int,
) -> str:
    ip = extract_client_ip(request)
    check_rate_limit(bucket, f"ip:{ip}", limit)
    if email and email.strip():
        check_rate_limit(bucket, f"email:{email.strip().lower()}", limit)
    return ip


def reset_rate_limiter() -> None:
    with _lock:
        _hits.clear()
