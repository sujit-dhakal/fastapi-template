import pytest

from app.application.exceptions import ApplicationError, ConflictError, NotFoundError


@pytest.mark.parametrize("error_type", [NotFoundError, ConflictError])
def test_specific_errors_are_application_errors(error_type: type[ApplicationError]) -> None:
    error = error_type("something happened")

    assert isinstance(error, ApplicationError)
    assert error.message == "something happened"
    assert str(error) == "something happened"
