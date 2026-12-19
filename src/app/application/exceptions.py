class ApplicationError(Exception):
    """Base class for use-case failures. Messages must be safe to show to API clients."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class NotFoundError(ApplicationError):
    """The requested resource does not exist."""


class ConflictError(ApplicationError):
    """The operation conflicts with the current state (e.g. a duplicate)."""
