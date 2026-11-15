"""Bounded, allowlisted diagnostics for the private MOSS speech server."""

import logging

import httpx

_MAX_ERROR_BYTES = 16_384
_ERROR_TYPES = frozenset({
    "BadRequestError", "InvalidRequestError", "RequestTooLargeError",
    "NotFoundError", "ServiceUnavailableError", "InternalServerError",
    "invalid_request_error", "server_error",
})
_ERROR_PARAMS = frozenset({
    "model", "input", "language", "instructions", "seed", "voice",
    "response_format", "speed", "stream", "max_new_tokens", "token_count",
    "duration_tokens", "task_type", "references", "ref_audio", "ref_text",
    "temperature", "top_p", "top_k", "repetition_penalty",
})
_ERROR_CODES = frozenset({
    "invalid_request_error", "invalid_request", "bad_request",
    "model_not_found", "server_error", "service_unavailable",
})
_HTTP_CODES = frozenset({400, 404, 413, 422, 429, 500, 503})


def _allowed(value: object, allowed: frozenset[str]) -> str:
    return value if isinstance(value, str) and value in allowed else "unknown"


def error_metadata(response: httpx.Response) -> dict[str, str | int]:
    """Do not propagate arbitrary upstream values, messages or payloads."""
    metadata: dict[str, str | int] = {
        "http_status": response.status_code,
        "error_type": "unknown",
        "error_code": "unknown",
        "error_param": "unknown",
    }
    if len(response.content) > _MAX_ERROR_BYTES:
        return metadata
    try:
        body = response.json()
    except (ValueError, RecursionError):
        return metadata
    if not isinstance(body, dict):
        return metadata
    error = body.get("error")
    if not isinstance(error, dict):
        return metadata
    metadata["error_type"] = _allowed(error.get("type"), _ERROR_TYPES)
    metadata["error_param"] = _allowed(error.get("param"), _ERROR_PARAMS)
    code = error.get("code")
    if type(code) is int and code in _HTTP_CODES:
        metadata["error_code"] = code
    else:
        metadata["error_code"] = _allowed(code, _ERROR_CODES)
    return metadata


def raise_for_moss_speech_status(response: httpx.Response, logger: logging.Logger) -> None:
    """Preserve the original HTTP exception and never retry the request."""
    try:
        response.raise_for_status()
    except httpx.HTTPStatusError:
        try:
            metadata = error_metadata(response)
            logger.warning(
                "tts_upstream_http_error model=moss-tts-v1.5 phase=speech "
                "http_status=%s error_type=%s error_code=%s error_param=%s",
                metadata["http_status"], metadata["error_type"],
                metadata["error_code"], metadata["error_param"],
            )
        except Exception:  # noqa: BLE001, S110 - preserve the original error, even if logging fails
            pass
        raise
