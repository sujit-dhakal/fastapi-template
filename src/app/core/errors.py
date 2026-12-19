"""One error format for every response, and handlers that map exceptions to it.

Body: {"error": {"code": str, "message": str, "details": [...] | null}}
Messages from DomainError/ApplicationError are written to be client-safe; any
other exception becomes a generic 500 and is only logged.
"""

import logging
from collections.abc import Mapping
from http import HTTPStatus
from typing import cast

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.application.exceptions import ApplicationError, ConflictError, NotFoundError
from app.domain.exceptions import DomainError

logger = logging.getLogger(__name__)

_HTTP_ERROR_CODES = {
    HTTPStatus.BAD_REQUEST: "bad_request",
    HTTPStatus.UNAUTHORIZED: "unauthorized",
    HTTPStatus.FORBIDDEN: "forbidden",
    HTTPStatus.NOT_FOUND: "not_found",
    HTTPStatus.METHOD_NOT_ALLOWED: "method_not_allowed",
}


class FieldError(BaseModel):
    loc: list[str | int]
    msg: str
    type: str


class ErrorBody(BaseModel):
    code: str
    message: str
    details: list[FieldError] | None = None


class ErrorResponse(BaseModel):
    error: ErrorBody


def error_response(
    status_code: int,
    code: str,
    message: str,
    *,
    details: list[FieldError] | None = None,
    headers: Mapping[str, str] | None = None,
) -> JSONResponse:
    body = ErrorResponse(error=ErrorBody(code=code, message=message, details=details))
    return JSONResponse(
        status_code=status_code,
        content=body.model_dump(),
        headers=dict(headers) if headers else None,
    )


def _status_and_code(exc: Exception) -> tuple[int, str]:
    if isinstance(exc, NotFoundError):
        return HTTPStatus.NOT_FOUND, "not_found"
    if isinstance(exc, ConflictError):
        return HTTPStatus.CONFLICT, "conflict"
    if isinstance(exc, DomainError):
        return HTTPStatus.UNPROCESSABLE_ENTITY, "domain_error"
    return HTTPStatus.BAD_REQUEST, "application_error"


async def _handle_known_error(_: Request, exc: Exception) -> JSONResponse:
    status_code, code = _status_and_code(exc)
    return error_response(status_code, code, str(exc))


async def _handle_validation_error(_: Request, exc: Exception) -> JSONResponse:
    errors = cast(RequestValidationError, exc).errors()
    # "input" and "ctx" are left out on purpose: they echo client data back.
    details = [FieldError(loc=list(e["loc"]), msg=e["msg"], type=e["type"]) for e in errors]
    return error_response(
        HTTPStatus.UNPROCESSABLE_ENTITY,
        "validation_error",
        "Request validation failed",
        details=details,
    )


async def _handle_http_error(_: Request, exc: Exception) -> JSONResponse:
    http_exc = cast(StarletteHTTPException, exc)
    status = HTTPStatus(http_exc.status_code)
    message = http_exc.detail if isinstance(http_exc.detail, str) else status.phrase
    return error_response(
        status,
        _HTTP_ERROR_CODES.get(status, "http_error"),
        message,
        headers=http_exc.headers,
    )


async def _handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
    logger.error("Unhandled error on %s %s", request.method, request.url.path, exc_info=exc)
    return error_response(
        HTTPStatus.INTERNAL_SERVER_ERROR, "internal_error", "Internal server error"
    )


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(DomainError, _handle_known_error)
    app.add_exception_handler(ApplicationError, _handle_known_error)
    app.add_exception_handler(RequestValidationError, _handle_validation_error)
    app.add_exception_handler(StarletteHTTPException, _handle_http_error)
    app.add_exception_handler(Exception, _handle_unexpected_error)
