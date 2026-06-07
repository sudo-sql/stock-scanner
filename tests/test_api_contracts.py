from decimal import Decimal

from fastapi.testclient import TestClient

from backend.auth import CurrentUser, get_current_user
from backend.config import Settings, get_settings
from backend.main import app
from backend.schemas import ExcludedTicker, SignalResponse
from database.session import get_db


def test_health_endpoint() -> None:
    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_scanner_requires_auth_without_database_access() -> None:
    client = TestClient(app)
    response = client.post("/scanner/run", json={})
    assert response.status_code == 401


def test_scanner_contract_with_overridden_dependencies(monkeypatch) -> None:
    class FakeScannerService:
        def __init__(self, settings: Settings) -> None:
            self.settings = settings

        def run_scan(self, db: object, user_id: str, tickers: list[str] | None = None):
            signal = SignalResponse(
                id=1,
                ticker="TEST",
                signal_value="STRONG BUY",
                confidence_score=Decimal("85.00"),
                technical_analysis="EMA breakout.",
                sentiment_analysis="Bullish catalyst.",
                catalyst_summary="Bullish catalyst: contract win.",
                status="PENDING",
                created_at=None,
                current_price=Decimal("10.00"),
                daily_volume=750_000,
                reasons=["Exchange passes.", "EMA breakout."],
            )
            excluded = [ExcludedTicker(ticker="OTC1", reasons=["OTC exchange rejected."])]
            return [signal], excluded, "MANUAL"

    import backend.api.scanner as scanner_module

    monkeypatch.setattr(scanner_module, "ScannerService", FakeScannerService)
    app.dependency_overrides[get_current_user] = lambda: CurrentUser(id="00000000-0000-0000-0000-000000000001", email="test@example.com", access_token="token")
    app.dependency_overrides[get_db] = lambda: object()
    app.dependency_overrides[get_settings] = lambda: Settings()
    client = TestClient(app)
    response = client.post("/scanner/run", json={"tickers": ["TEST", "OTC1"]})
    app.dependency_overrides.clear()

    assert response.status_code == 200
    payload = response.json()
    assert payload["execution_mode"] == "MANUAL"
    assert payload["signals"][0]["signal_value"] == "STRONG BUY"
    assert payload["excluded"][0]["ticker"] == "OTC1"


def test_alpaca_gateway_reports_disabled_without_keys() -> None:
    from backend.execution.alpaca_gateway import AlpacaPaperGateway

    result = AlpacaPaperGateway(Settings()).submit_market_order(
        ticker="TEST",
        side="BUY",
        quantity=Decimal("1"),
        fallback_price=Decimal("10"),
    )
    assert not result.success
    assert result.status == "DISABLED"
    assert "missing" in result.message
