"""Structured, beginner-friendly API error handling."""

from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

logger = logging.getLogger("mavroflow.errors")


class AppError(Exception):
    """Domain error translated to a consistent JSON envelope."""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        details: list[dict[str, Any]] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details or []


def error_payload(
    code: str,
    message: str,
    details: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    return {
        "error": {
            "code": code,
            "message": message,
            "details": details or [],
        }
    }


def _humanize_validation_error(err: dict[str, Any]) -> dict[str, str]:
    loc = [str(part) for part in err.get("loc", []) if part not in {"body", "query", "path"}]
    field = ".".join(loc) if loc else "input"
    raw_msg = str(err.get("msg", "Invalid value.")).removeprefix("Value error, ")
    return {"field": field, "message": raw_msg}


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def handle_app_error(_request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=error_payload(exc.code, exc.message, exc.details),
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        _request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        details = [_humanize_validation_error(err) for err in exc.errors()]
        summary = (
            details[0]["message"]
            if len(details) == 1
            else "Please double-check the highlighted fields and try again."
        )
        return JSONResponse(
            status_code=422,
            content=error_payload("VALIDATION_ERROR", summary, details),
        )

    @app.exception_handler(HTTPException)
    async def handle_http_exception(_request: Request, exc: HTTPException) -> JSONResponse:
        message = str(exc.detail) if exc.detail else "The request could not be completed."
        return JSONResponse(
            status_code=exc.status_code,
            content=error_payload(f"HTTP_{exc.status_code}", message),
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(_request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled server error: %s", exc)
        return JSONResponse(
            status_code=500,
            content=error_payload(
                "INTERNAL_ERROR",
                "Something went wrong on our side. Your data is safe—please try again.",
            ),
        )
