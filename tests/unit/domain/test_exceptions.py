import pytest

from app.domain.exceptions import DomainError


def test_domain_error_exposes_message() -> None:
    error = DomainError("quantity must be positive")

    assert error.message == "quantity must be positive"
    assert str(error) == "quantity must be positive"


def test_domain_error_can_be_raised_and_caught() -> None:
    with pytest.raises(DomainError, match="broken rule"):
        raise DomainError("broken rule")
