from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from app.config import SHARING_API_TIMEOUT
from app.sharing.urls import normalise_service_url

ProgressCallback = Callable[[float], None]


class SharingError(Exception):
    def __init__(self, message: str, retryable: bool = False, status: int | None = None):
        super().__init__(message)
        self.message = message
        self.retryable = retryable
        self.status = status


@dataclass(frozen=True)
class UploadReceipt:
    remote_id: str
    size: int
    uploaded_at: str


def _payload_text(payload: object) -> str:
    if isinstance(payload, dict):
        for key in ("message", "detail", "error"):
            value = payload.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
    return ""


def validate_receipt(payload: object) -> UploadReceipt:
    if not isinstance(payload, dict):
        raise SharingError("The sharing service returned an unexpected response.")
    remote_id = payload.get("id")
    if not isinstance(remote_id, str) or not remote_id.strip():
        raise SharingError("The sharing service did not confirm the upload.")
    size = payload.get("size")
    if isinstance(size, bool) or not isinstance(size, int) or size <= 0:
        raise SharingError("The sharing service returned an invalid file size.")
    uploaded_at = payload.get("uploaded_at")
    if not isinstance(uploaded_at, str) or not uploaded_at.strip():
        uploaded_at = ""
    return UploadReceipt(remote_id=remote_id.strip(), size=size, uploaded_at=uploaded_at.strip())


def _decode_json(response) -> object:
    try:
        if not response.content:
            return {}
        return response.json()
    except (json.JSONDecodeError, ValueError):
        return {}


class SharingClient:
    def __init__(self, base_url: str, token: str = "", timeout: float = SHARING_API_TIMEOUT):
        self.base_url = normalise_service_url(base_url)
        self.token = token.strip()
        self.timeout = float(timeout)

    def _headers(self, idempotency: str = "") -> dict[str, str]:
        headers = {"Accept": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        if idempotency:
            headers["Idempotency-Key"] = idempotency
        return headers

    def ping(self) -> dict[str, object]:
        try:
            import httpx
        except ImportError as exc:
            raise SharingError("The httpx package is not installed.") from exc
        try:
            response = httpx.get(
                f"{self.base_url}/v1/health",
                headers=self._headers(),
                timeout=min(self.timeout, 10.0),
            )
        except Exception as exc:
            raise SharingError("Could not reach the sharing service.", retryable=True) from exc
        if response.status_code != 200:
            raise SharingError(
                "The sharing service is not responding correctly.",
                retryable=response.status_code >= 500,
                status=response.status_code,
            )
        payload = _decode_json(response)
        if not isinstance(payload, dict):
            raise SharingError("The sharing service returned an unexpected response.")
        return payload

    def upload(
        self,
        file_path: Path,
        content_type: str,
        sample_id: str = "",
        sample_name: str = "",
        duration: float = 0.0,
        idempotency_key: str = "",
        progress: ProgressCallback | None = None,
    ) -> UploadReceipt:
        try:
            import httpx
        except ImportError as exc:
            raise SharingError("The httpx package is not installed.") from exc
        path = Path(file_path)
        if not path.exists():
            raise SharingError("That sample file is not available.")
        data = {
            "name": sample_name or path.stem,
            "sample_id": sample_id,
            "duration": f"{max(0.0, float(duration)):.3f}",
        }
        if progress is not None:
            progress(0.0)
        try:
            with open(path, "rb") as handle:
                files = {"file": (path.name, handle, content_type or "application/octet-stream")}
                response = httpx.post(
                    f"{self.base_url}/v1/samples",
                    headers=self._headers(idempotency_key),
                    data=data,
                    files=files,
                    timeout=self.timeout,
                    follow_redirects=False,
                )
        except Exception as exc:
            raise SharingError("Could not reach the sharing service.", retryable=True) from exc
        payload = _decode_json(response)
        if response.status_code in (200, 201, 202):
            receipt = validate_receipt(payload)
            if progress is not None:
                progress(1.0)
            return receipt
        if response.status_code == 409:
            return validate_receipt(payload)
        message = _payload_text(payload)
        if not message:
            message = f"The sharing service rejected the upload ({response.status_code})."
        retryable = response.status_code in (408, 425, 429) or response.status_code >= 500
        raise SharingError(message, retryable=retryable, status=response.status_code)
