"""Typed exceptions for AI provider integrations with safe secret redaction."""


def redact_secret(text: str, secret: str) -> str:
    """Remove any accidental occurrence of an API key from error strings."""
    if secret and len(secret) >= 6 and secret in text:
        return text.replace(secret, "[REDACTED]")
    return text


class ProviderError(Exception):
    """Base error raised by LLM providers."""

    def __init__(self, message: str, status_code: int = 502) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class ProviderConfigError(ProviderError):
    """Raised when required provider configuration (.env) is missing or invalid."""

    def __init__(self, message: str) -> None:
        super().__init__(message, status_code=503)


class ProviderAuthError(ProviderError):
    """Raised on 401/403 authentication or permission errors."""

    def __init__(self, message: str) -> None:
        super().__init__(message, status_code=401)


class ProviderRateLimitError(ProviderError):
    """Raised on 429 rate-limit responses."""

    def __init__(self, message: str, retry_after: str | None = None) -> None:
        super().__init__(message, status_code=429)
        self.retry_after = retry_after


class ProviderAPIError(ProviderError):
    """Raised on upstream API errors, timeouts, or malformed responses."""

    def __init__(self, message: str, status_code: int = 502) -> None:
        super().__init__(message, status_code=status_code)
