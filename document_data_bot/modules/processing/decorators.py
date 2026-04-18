"""
Resilience & Circuit Breaker Patterns
Decorators for retry logic, rate limiting, and graceful failure handling
"""

import time
import functools
import logging
from enum import Enum
from typing import Callable, Any, Optional
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class CircuitBreakerState(Enum):
    """States of the circuit breaker"""

    CLOSED = "closed"  # Normal operation
    OPEN = "open"  # Failing, reject calls
    HALF_OPEN = "half_open"  # Testing if service recovered


class CircuitBreakerOpenError(Exception):
    """Raised when circuit breaker is open (service unavailable)"""

    pass


class CircuitBreaker:
    """
    Circuit Breaker pattern to fail fast when external service (e.g., Docling) is unavailable.
    Tracks failure count and temporarily stops requests to prevent cascading failures.
    """

    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: int = 60,
        name: str = "CircuitBreaker",
    ):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout  # Seconds
        self.name = name

        self.failure_count = 0
        self.success_count = 0
        self.last_failure_time: Optional[datetime] = None
        self.state = CircuitBreakerState.CLOSED

    def call(self, func: Callable, *args, **kwargs) -> Any:
        """Execute function with circuit breaker protection"""
        if self.state == CircuitBreakerState.OPEN:
            # Check if we should try recovery
            if self._should_attempt_recovery():
                self.state = CircuitBreakerState.HALF_OPEN
                logger.info(f"[{self.name}] Attempting recovery (HALF_OPEN)")
            else:
                raise CircuitBreakerOpenError(
                    f"Circuit breaker '{self.name}' is OPEN. Service unavailable."
                )

        try:
            result = func(*args, **kwargs)
            self._on_success()
            return result
        except Exception as e:
            self._on_failure()
            raise

    def _on_success(self):
        """Reset counters on success"""
        self.failure_count = 0
        if self.state == CircuitBreakerState.HALF_OPEN:
            self.state = CircuitBreakerState.CLOSED
            logger.info(f"[{self.name}] Service recovered (CLOSED)")
        self.success_count += 1

    def _on_failure(self):
        """Increment failure counter"""
        self.failure_count += 1
        self.last_failure_time = datetime.now()
        if self.failure_count >= self.failure_threshold:
            self.state = CircuitBreakerState.OPEN
            logger.error(
                f"[{self.name}] Circuit breaker OPEN after {self.failure_count} failures"
            )

    def _should_attempt_recovery(self) -> bool:
        """Check if recovery timeout has passed"""
        if not self.last_failure_time:
            return True
        elapsed = (datetime.now() - self.last_failure_time).total_seconds()
        return elapsed >= self.recovery_timeout


def retry(
    max_attempts: int = 3, backoff_factor: float = 2.0, initial_delay: float = 0.5
):
    """
    Decorator for exponential backoff retry logic.

    Args:
        max_attempts: Maximum number of retry attempts
        backoff_factor: Exponential backoff multiplier
        initial_delay: Base delay in seconds before first retry
    """

    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            last_exception = None
            for attempt in range(1, max_attempts + 1):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    if attempt < max_attempts:
                        delay = initial_delay * (backoff_factor ** (attempt - 1))
                        logger.warning(
                            f"[Retry] {func.__name__} failed (attempt {attempt}/{max_attempts}). Retrying in {delay:.2f}s: {str(e)[:100]}"
                        )
                        time.sleep(delay)
                    else:
                        logger.error(
                            f"[Retry] {func.__name__} failed after {max_attempts} attempts"
                        )

            if last_exception:
                raise last_exception

        return wrapper

    return decorator


class RateLimiter:
    """Token bucket rate limiter for API calls"""

    def __init__(self, requests_per_second: float = 1.0):
        self.requests_per_second = requests_per_second
        self.min_interval = 1.0 / requests_per_second
        self.last_request_time = 0.0

    def wait(self):
        """Block until safe to make next request"""
        elapsed = time.time() - self.last_request_time
        if elapsed < self.min_interval:
            time.sleep(self.min_interval - elapsed)
        self.last_request_time = time.time()


def rate_limit(requests_per_second: float = 1.0):
    """Decorator for rate limiting function calls"""

    limiter = RateLimiter(requests_per_second)

    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            limiter.wait()
            return func(*args, **kwargs)

        return wrapper

    return decorator
