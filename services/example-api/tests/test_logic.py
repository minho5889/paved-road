"""Unit tests for example-api's logic."""

from logic import build_response


def test_healthz():
    status, payload = build_response("/healthz", "GET", "")
    assert status == 200 and payload["service"] == "example-api"


def test_echo_roundtrip():
    status, payload = build_response("/echo", "POST", '{"a": 1}')
    assert status == 200 and payload == {"echo": {"a": 1}}


def test_echo_rejects_bad_json():
    status, payload = build_response("/echo", "POST", "not json")
    assert status == 400 and "error" in payload


def test_unknown_path_404s():
    assert build_response("/nope", "GET", "")[0] == 404
