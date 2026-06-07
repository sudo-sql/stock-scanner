from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class FrontendSession:
    access_token: str
    refresh_token: str | None
    user_id: str
    email: str | None


class FrontendSupabaseClient:
    def __init__(self, supabase_url: str, anon_key: str, access_token: str | None = None, refresh_token: str | None = None) -> None:
        if not supabase_url or not anon_key:
            raise RuntimeError("SUPABASE_URL and SUPABASE_ANON_KEY are required for frontend authentication.")
        try:
            from supabase import create_client
        except ImportError as exc:
            raise RuntimeError("The supabase package is required for frontend authentication.") from exc

        self.client = create_client(supabase_url, anon_key)
        if access_token and refresh_token:
            self.client.auth.set_session(access_token, refresh_token)

    def sign_in(self, email: str, password: str) -> FrontendSession:
        response = self.client.auth.sign_in_with_password({"email": email, "password": password})
        return _session_from_auth_response(response)

    def sign_up(self, email: str, password: str) -> FrontendSession | None:
        response = self.client.auth.sign_up({"email": email, "password": password})
        session = getattr(response, "session", None)
        return _session_from_auth_response(response) if session else None

    def list_watchlist(self) -> list[dict[str, Any]]:
        response = self.client.table("user_watchlists").select("*").order("created_at", desc=True).execute()
        return list(response.data or [])

    def add_watchlist_item(self, user_id: str, ticker: str, company_name: str | None) -> list[dict[str, Any]]:
        payload = {"user_id": user_id, "ticker": ticker.strip().upper(), "company_name": company_name or None}
        response = self.client.table("user_watchlists").upsert(payload, on_conflict="user_id,ticker").execute()
        return list(response.data or [])

    def delete_watchlist_item(self, row_id: int) -> None:
        self.client.table("user_watchlists").delete().eq("id", row_id).execute()


def _session_from_auth_response(response: Any) -> FrontendSession:
    session = getattr(response, "session", None)
    user = getattr(response, "user", None) or getattr(session, "user", None)
    access_token = getattr(session, "access_token", None)
    if not user or not access_token:
        raise RuntimeError("Supabase did not return an authenticated session.")
    return FrontendSession(
        access_token=access_token,
        refresh_token=getattr(session, "refresh_token", None),
        user_id=str(getattr(user, "id", "")),
        email=getattr(user, "email", None),
    )
