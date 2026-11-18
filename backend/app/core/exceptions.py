"""Custom exceptions used across the backend application."""

from typing import Any


class AppBaseException(Exception):
    """Base class for all application exceptions."""

    def __init__(
        self,
        message: str,
        status_code: int = 500,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.details = details or {}


class InvalidValidationError(AppBaseException):
    """Raised when an input value does not satisfy validation rules."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message, status_code=400, details=details)


class ResourceNotFoundError(AppBaseException):
    """Raised when a requested resource does not exist."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message, status_code=404, details=details)


class ResourceConflictError(AppBaseException):
    """Raised when a resource conflicts with current state."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message, status_code=409, details=details)


class UnauthorizedError(AppBaseException):
    """Raised when authentication is required or invalid."""

    def __init__(self, message: str = "Authentication required") -> None:
        super().__init__(message, status_code=401)


class ForbiddenError(AppBaseException):
    """Raised when an authenticated user has no permission."""

    def __init__(self, message: str = "Access forbidden") -> None:
        super().__init__(message, status_code=403)


class ExternalServiceError(AppBaseException):
    """Raised when an external service fails unexpectedly."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message, status_code=502, details=details)


class TooManyAttemptsError(AppBaseException):
    """Demasiados intentos de inicio de sesión (RQ-05): responde 429 con ``Retry-After``."""

    def __init__(self, retry_after_seconds: int) -> None:
        minutes = max(1, -(-retry_after_seconds // 60))
        super().__init__(
            f"Demasiados intentos fallidos. Intente de nuevo en {minutes} minuto{'s' if minutes != 1 else ''}.",
            status_code=429,
        )
        self.retry_after_seconds = retry_after_seconds


class RateLimitedError(AppBaseException):
    """Se superó el límite de uso: responde 429 con ``Retry-After``."""

    def __init__(self, message: str, retry_after_seconds: int) -> None:
        super().__init__(message, status_code=429)
        self.retry_after_seconds = retry_after_seconds
