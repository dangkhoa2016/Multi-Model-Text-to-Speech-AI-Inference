import logging

import httpx
import pytest

from tts_inference.moss_runtime_diagnostics import error_metadata, raise_for_moss_speech_status


def response(status=400, **kwargs):
    return httpx.Response(
        status, request=httpx.Request("POST", "http://127.0.0.1:8000/v1/audio/speech"),
        **kwargs,
    )


def test_allowlisted_metadata_and_original_error(caplog):
    r = response(json={"error": {
        "type": "BadRequestError", "code": 400, "param": "instructions",
        "message": "PRIVATE_PROMPT PRIVATE_TOKEN",
    }})
    with pytest.raises(httpx.HTTPStatusError) as error:
        raise_for_moss_speech_status(r, logging.getLogger("test"))
    assert error.value.response is r
    assert "http_status=400" in caplog.text
    assert "error_param=instructions" in caplog.text
    assert "error_type=BadRequestError" in caplog.text
    assert "error_code=400" in caplog.text
    assert "PRIVATE" not in caplog.text


@pytest.mark.parametrize("kwargs", [
    {"content": b"PRIVATE_RAW_BODY"},
    {"json": ["PRIVATE_ARRAY"]},
    {"json": {"detail": "PRIVATE_DETAIL"}},
    {"json": {"error": {"type": "PRIVATE_TYPE", "code": ["PRIVATE"], "param": {"PRIVATE": "secret"}}}},
    {"json": {"error": {"type": "BadRequestError", "message": "x" * 17000}}},
])
def test_malformed_unknown_or_oversized_body_falls_back(kwargs, caplog):
    r = response(**kwargs)
    assert error_metadata(r) == {
        "http_status": 400, "error_type": "unknown",
        "error_code": "unknown", "error_param": "unknown",
    }
    with pytest.raises(httpx.HTTPStatusError):
        raise_for_moss_speech_status(r, logging.getLogger("test"))
    assert "PRIVATE" not in caplog.text
    assert "error_param=unknown" in caplog.text


def test_success_does_not_log_or_change_wav(caplog):
    r = response(200, content=b"RIFF-test")
    raise_for_moss_speech_status(r, logging.getLogger("test"))
    assert r.content == b"RIFF-test"
    assert not caplog.text


def test_logging_failure_does_not_replace_original_exception():
    class BrokenLogger:
        def warning(self, *args):
            raise RuntimeError("logging failed")

    r = response(json={"error": {"param": "seed"}})
    with pytest.raises(httpx.HTTPStatusError) as error:
        raise_for_moss_speech_status(r, BrokenLogger())
    assert error.value.response is r
