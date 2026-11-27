from __future__ import annotations

import pytest

from app.sharing.client import SharingError, UploadReceipt, validate_receipt
from app.sharing.urls import normalise_service_url


def test_https_address_is_normalised() -> None:
    assert normalise_service_url(" https://share.pidreams.studio/ ") == "https://share.pidreams.studio"


def test_remote_http_is_rejected() -> None:
    with pytest.raises(ValueError):
        normalise_service_url("http://share.pidreams.studio")


def test_localhost_http_is_allowed() -> None:
    assert normalise_service_url("http://127.0.0.1:8000") == "http://127.0.0.1:8000"


def test_address_without_scheme_is_rejected() -> None:
    with pytest.raises(ValueError):
        normalise_service_url("share.pidreams.studio")


def test_receipt_validation() -> None:
    receipt = validate_receipt({"id": "abc123", "size": 2048, "uploaded_at": "2026-01-01T00:00:00Z"})
    assert receipt == UploadReceipt(
        remote_id="abc123", size=2048, uploaded_at="2026-01-01T00:00:00Z"
    )


def test_receipt_requires_identifier() -> None:
    with pytest.raises(SharingError):
        validate_receipt({"size": 2048})


def test_receipt_rejects_bad_size() -> None:
    with pytest.raises(SharingError):
        validate_receipt({"id": "abc", "size": 0})
    with pytest.raises(SharingError):
        validate_receipt({"id": "abc", "size": "large"})


def test_receipt_rejects_non_object() -> None:
    with pytest.raises(SharingError):
        validate_receipt(["abc"])


def test_error_defaults_to_permanent() -> None:
    error = SharingError("No")
    assert error.retryable is False
    assert error.message == "No"
