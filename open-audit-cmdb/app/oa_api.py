"""Open-AudIT JSON API client used for writes (custom field updates).

Writes go through Open-AudIT itself rather than straight into MariaDB, so Open-AudIT's
own rules apply and every change is recorded in the device's Edit Log.

The CMDB container runs on the host network and talks to the local Apache on
https://127.0.0.1 with the Open-AudIT Host header. 127.0.0.1 is always allowed by the
generated access rules, so ALLOWED_IPS does not need to list the server itself.
"""

from __future__ import annotations

import json
import os
import threading
from urllib.parse import quote

import httpx


class OpenAudITError(Exception):
    """Raised when Open-AudIT rejects a request or cannot be reached."""


class OpenAudITClient:
    def __init__(self):
        self.base_url = os.getenv("OA_API_URL", "https://127.0.0.1").rstrip("/")
        self.host_header = os.getenv("OA_API_HOST", "")
        self.username = os.getenv("OA_API_USER", "")
        self.password = os.getenv("OA_API_PASS", "")
        # Loopback traffic to the local Apache; the certificate is for DOMAIN (and may still be
        # the temporary self-signed one), so verification is off unless asked for.
        verify = os.getenv("OA_API_VERIFY_TLS", "false").lower() in ("1", "true", "yes")
        headers = {"Accept": "application/json"}
        if self.host_header:
            headers["Host"] = self.host_header
        self._client = httpx.Client(timeout=20.0, verify=verify, headers=headers, trust_env=False)
        self._lock = threading.Lock()
        self._logged_in = False

    @property
    def configured(self) -> bool:
        return bool(self.username and self.password)

    def _login(self) -> None:
        try:
            resp = self._client.post(
                f"{self.base_url}/index.php/logon",
                data={"username": self.username, "password": self.password},
            )
        except httpx.HTTPError as exc:
            raise OpenAudITError(f"Open-AudIT に接続できません: {exc}") from exc
        if resp.status_code != 200:
            raise OpenAudITError(
                f"Open-AudIT へのログインに失敗しました (HTTP {resp.status_code})。"
                "OA_API_USER / OA_API_PASS を確認してください。"
            )
        self._logged_in = True

    def _ensure_login(self) -> None:
        with self._lock:
            if not self._logged_in:
                self._login()

    def _relogin(self) -> None:
        with self._lock:
            self._logged_in = False
            self._login()

    def update_device(self, device_id: int, attributes: dict) -> None:
        """PATCH /devices/{id}. Custom fields are set by using the field name as the key."""
        if not self.configured:
            raise OpenAudITError("編集用の Open-AudIT アカウント (OA_API_USER / OA_API_PASS) が未設定です。")
        payload = json.dumps(
            {"data": {"id": str(device_id), "type": "devices", "attributes": attributes}}
        )
        # Same encoding as Open-AudIT's own web UI: a form-style "data=<json>" body.
        body = "data=" + quote(payload, safe="")
        url = f"{self.base_url}/index.php/devices/{int(device_id)}"
        headers = {"Content-Type": "application/json"}

        self._ensure_login()
        for attempt in range(2):
            try:
                resp = self._client.patch(url, content=body, headers=headers)
            except httpx.HTTPError as exc:
                raise OpenAudITError(f"Open-AudIT に接続できません: {exc}") from exc
            if resp.status_code in (401, 403) and attempt == 0:
                self._relogin()  # session expired
                continue
            break

        if resp.status_code == 403:
            raise OpenAudITError(
                "Open-AudIT が更新を拒否しました (HTTP 403)。OA_API_USER に devices の更新権限"
                "（org_admin ロール）と、対象デバイスの組織へのアクセス権があるか確認してください。"
            )
        if resp.status_code != 200:
            raise OpenAudITError(f"Open-AudIT が更新を拒否しました (HTTP {resp.status_code})。")
        try:
            result = resp.json()
        except ValueError as exc:
            raise OpenAudITError("Open-AudIT から想定外の応答がありました。") from exc
        errors = result.get("errors") if isinstance(result, dict) else None
        if errors:
            message = f"Open-AudIT のエラー: {errors}"
            lowered = str(errors).lower()
            if "org this user has no permission" in lowered:
                message += "（OA_API_USER の Orgs に、このデバイスの組織が含まれているか確認してください）"
            elif "permission" in lowered:
                message += "（OA_API_USER には org_admin ロールが必要です）"
            raise OpenAudITError(message)


_client: OpenAudITClient | None = None
_client_lock = threading.Lock()


def get_client() -> OpenAudITClient:
    global _client
    with _client_lock:
        if _client is None:
            _client = OpenAudITClient()
        return _client
