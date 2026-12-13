"""Domain errors that services raise instead of web-framework exceptions.

Each class names what went wrong; ``status_code`` tells the API layer how to
report it. ``app.api.errors`` turns them into ``{"detail": ...}`` responses.
"""


class AppError(Exception):
    """Base for errors the API reports to the client with a status code."""

    status_code = 500

    def __init__(self, detail: str):
        super().__init__(detail)
        self.detail = detail


class AuthenticationRequiredError(AppError):
    status_code = 401


class NotFoundError(AppError):
    status_code = 404


class ConflictError(AppError):
    status_code = 409


class PayloadTooLargeError(AppError):
    status_code = 413


class UnsupportedFileError(AppError):
    status_code = 415


class InvalidInputError(AppError):
    status_code = 422


class ProviderRateLimitError(AppError):
    status_code = 429


class StorageError(AppError):
    status_code = 500


class UnsupportedProviderError(AppError):
    status_code = 501


class ProviderResponseError(AppError):
    status_code = 502


class ServiceUnavailableError(AppError):
    status_code = 503
