"""One error envelope for every API failure.

{"error": {"code": "...", "message": "...", "details": ..., "request_id": "..."}}
"""

import logging

from django.core.exceptions import PermissionDenied as DjangoPermissionDenied
from django.http import Http404
from rest_framework import exceptions, status
from rest_framework.response import Response
from rest_framework.views import exception_handler

from .logging import request_id_var

logger = logging.getLogger(__name__)

_CODE_MAP = {
    exceptions.NotAuthenticated: "not_authenticated",
    exceptions.AuthenticationFailed: "authentication_failed",
    exceptions.PermissionDenied: "permission_denied",
    exceptions.NotFound: "not_found",
    exceptions.ValidationError: "validation_error",
    exceptions.Throttled: "throttled",
    exceptions.MethodNotAllowed: "method_not_allowed",
    exceptions.ParseError: "parse_error",
    exceptions.UnsupportedMediaType: "unsupported_media_type",
}


def _envelope(code: str, message: str, details=None) -> dict:
    return {
        "error": {
            "code": code,
            "message": message,
            "details": details,
            "request_id": request_id_var.get(),
        }
    }


def api_exception_handler(exc, context):
    if isinstance(exc, Http404):
        exc = exceptions.NotFound()
    elif isinstance(exc, DjangoPermissionDenied):
        exc = exceptions.PermissionDenied()

    response = exception_handler(exc, context)
    if response is None:
        # Unhandled server error: log with correlation id, never leak internals.
        logger.exception("Unhandled exception in API view")
        return Response(
            _envelope("server_error", "An unexpected error occurred."),
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    code = next((v for k, v in _CODE_MAP.items() if isinstance(exc, k)), "error")
    custom_code = getattr(exc, "error_code", None)
    if custom_code:
        code = custom_code

    if isinstance(exc, exceptions.ValidationError):
        message, details = "Request validation failed.", response.data
    else:
        detail = response.data.get("detail") if isinstance(response.data, dict) else None
        message, details = (str(detail) if detail else "Request failed."), None

    response.data = _envelope(code, message, details)
    return response
