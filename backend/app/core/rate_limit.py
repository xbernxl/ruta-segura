from collections import defaultdict, deque
import time

from fastapi import HTTPException, Request, status


class SlidingWindowRateLimiter:
    """Rate limiter en memoria por ventana deslizante (clave: dispositivo o IP)."""

    def __init__(self, max_requests: int, window_seconds: int, detail: str) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.detail = detail
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def _extract_client_key(self, request: Request, device_id: str | None) -> str:
        if device_id and device_id.strip():
            return f"dev:{device_id.strip()[:128]}"
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            ip = forwarded.split(",")[0].strip()
            if ip:
                return f"ip:{ip}"
        host = request.client.host if request.client else "unknown"
        return f"ip:{host}"

    def check(self, request: Request, device_id: str | None = None) -> None:
        now = time.monotonic()
        cutoff = now - self.window_seconds
        key = self._extract_client_key(request, device_id)

        bucket = self._hits[key]
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()

        if len(bucket) >= self.max_requests:
            retry_after = max(1, int(bucket[0] + self.window_seconds - now))
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"{self.detail} Intenta de nuevo en {retry_after}s.",
                headers={"Retry-After": str(retry_after)},
            )

        bucket.append(now)

        # Limpieza ligera si hay demasiadas claves acumuladas
        if len(self._hits) > 5000:
            stale_keys = [k for k, dq in self._hits.items() if not dq or dq[-1] <= cutoff]
            for k in stale_keys:
                del self._hits[k]
