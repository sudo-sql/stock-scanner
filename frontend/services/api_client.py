from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import httpx


@dataclass(frozen=True)
class ApiResult:
    ok: bool
    data: Any
    error: str | None = None


class BackendApiClient:
    def __init__(self, base_url: str, access_token: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.access_token = access_token

    def get_execution_mode(self) -> ApiResult:
        return self._request("GET", "/settings/execution-mode")

    def set_execution_mode(self, mode: str) -> ApiResult:
        return self._request("PUT", "/settings/execution-mode", json={"mode": mode})

    def run_scan(self, tickers: list[str] | None = None) -> ApiResult:
        payload = {"tickers": tickers} if tickers else {}
        return self._request("POST", "/scanner/run", json=payload)

    def execute_signal(self, signal_id: int, side: str, quantity: float) -> ApiResult:
        return self._request("POST", f"/signals/{signal_id}/execute", json={"side": side, "quantity": quantity})

    def list_trades(self) -> ApiResult:
        return self._request("GET", "/trades")

    def _request(self, method: str, path: str, json: dict[str, Any] | None = None) -> ApiResult:
        headers = {"Authorization": f"Bearer {self.access_token}"}
        try:
            with httpx.Client(timeout=30) as client:
                response = client.request(method, self.base_url + path, headers=headers, json=json)
        except httpx.HTTPError as exc:
            return ApiResult(ok=False, data=None, error=f"Backend request failed: {exc}")

        if response.status_code >= 400:
            try:
                detail = response.json().get("detail", response.text)
            except ValueError:
                detail = response.text
            return ApiResult(ok=False, data=None, error=f"{response.status_code}: {detail}")
        try:
            data = response.json()
        except ValueError:
            data = response.text
        return ApiResult(ok=True, data=data)
