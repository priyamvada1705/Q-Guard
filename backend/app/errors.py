"""One error format for every endpoint: {"error": {"code", "message", "details"}}."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str, details: dict | None = None):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.details = details or {}


def _body(code: str, message: str, details: dict) -> dict:
    return {"error": {"code": code, "message": message, "details": details}}


def _field_name(loc: tuple) -> str:
    parts = [str(p) for p in loc if p not in ("body", "query", "path")]
    return ".".join(parts) or "request"


# Pydantic's default wording is aimed at developers; these are shown to users.
_FRIENDLY = {
    "string_pattern_mismatch": "Invalid format. A Q-Guard address is 'qg' followed by 40 lowercase hex characters.",
    "int_type": "Must be a whole number (no decimals).",
    "int_from_float": "Must be a whole number (no decimals).",
    "int_parsing": "Must be a whole number (no decimals).",
    "missing": "This field is required.",
    "extra_forbidden": "Unexpected field.",
}


def _message(err: dict) -> str:
    return _FRIENDLY.get(err.get("type", ""), err.get("msg", "Invalid value"))


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    async def handle_api_error(_: Request, exc: ApiError) -> JSONResponse:
        return JSONResponse(status_code=exc.status, content=_body(exc.code, exc.message, exc.details))

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        problems = [
            {"field": _field_name(tuple(err.get("loc", ()))), "message": _message(err)}
            for err in exc.errors()
        ]
        first = problems[0] if problems else {"field": "request", "message": "Invalid request"}
        message = f"{first['field']}: {first['message']}"
        return JSONResponse(
            status_code=422,
            content=_body("VALIDATION_ERROR", message, {"problems": problems}),
        )
