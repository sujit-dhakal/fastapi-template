class DomainError(Exception):
    """Base class for violations of business rules.

    Messages must be safe to show to API clients.
    """

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message
