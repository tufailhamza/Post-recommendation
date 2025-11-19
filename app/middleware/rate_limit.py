from fastapi import Request, HTTPException, status
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response
from app.cache import get_redis_cache
from typing import Callable
import time


class RateLimiter:
    """Rate limiting using Redis"""
    
    def __init__(self, redis_cache=None):
        self.redis = redis_cache or get_redis_cache()
    
    def is_allowed(
        self,
        key: str,
        limit: int = 100,
        window: int = 60
    ) -> tuple[bool, int]:
        """
        Check if request is allowed
        
        Returns:
            (is_allowed, remaining_requests)
        """
        current = self.redis.increment(f"rate_limit:{key}")
        
        if current == 1:
            # First request in window, set expiration
            self.redis.client.expire(f"rate_limit:{key}", window)
        
        remaining = max(0, limit - current)
        is_allowed = current <= limit
        
        return is_allowed, remaining


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Rate limiting middleware"""
    
    def __init__(self, app, calls: int = 100, period: int = 60):
        super().__init__(app)
        self.rate_limiter = RateLimiter()
        self.calls = calls
        self.period = period
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Get client identifier
        client_id = request.client.host if request.client else "unknown"
        
        # Check rate limit
        is_allowed, remaining = self.rate_limiter.is_allowed(
            key=f"{client_id}:{request.url.path}",
            limit=self.calls,
            window=self.period
        )
        
        if not is_allowed:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded",
                headers={"X-RateLimit-Remaining": str(remaining)}
            )
        
        response = await call_next(request)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        response.headers["X-RateLimit-Limit"] = str(self.calls)
        
        return response


def rate_limit_middleware(app, calls: int = 100, period: int = 60):
    """Add rate limiting to app"""
    app.add_middleware(RateLimitMiddleware, calls=calls, period=period)

