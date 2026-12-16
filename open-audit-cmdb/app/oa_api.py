import os
import httpx


class OpenAudITClient:
    """将来のデバイス登録・カスタムフィールド編集用 API クライアント"""

    def __init__(self):
        self.base_url = os.getenv("OA_BASE_URL", "").rstrip("/")
        self.username = os.getenv("OA_API_USER", "")
        self.password = os.getenv("OA_API_PASS", "")
        self._client = httpx.Client(timeout=15.0, verify=True)
        self._logged_in = False

    def login(self):
        resp = self._client.post(
            f"{self.base_url}/index.php/logon",
            headers={"Accept": "application/json"},
            data={"username": self.username, "password": self.password},
        )
        resp.raise_for_status()
        self._logged_in = True

    def request(self, method: str, path: str, **kwargs):
        if not self._logged_in:
            self.login()
        headers = kwargs.pop("headers", {})
        headers.setdefault("Accept", "application/json")
        resp = self._client.request(method, f"{self.base_url}{path}", headers=headers, **kwargs)
        if resp.status_code in (401, 403):
            self.login()
            resp = self._client.request(method, f"{self.base_url}{path}", headers=headers, **kwargs)
        resp.raise_for_status()
        return resp.json()
