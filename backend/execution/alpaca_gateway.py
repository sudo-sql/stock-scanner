from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from backend.config import Settings


@dataclass(frozen=True)
class PaperOrderResult:
    success: bool
    order_id: str | None
    status: str
    filled_quantity: Decimal
    execution_price: Decimal
    message: str


class AlpacaPaperGateway:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    @property
    def enabled(self) -> bool:
        return self.settings.alpaca_execution_enabled

    def submit_market_order(
        self,
        *,
        ticker: str,
        side: str,
        quantity: Decimal,
        fallback_price: Decimal,
    ) -> PaperOrderResult:
        if not self.enabled:
            return PaperOrderResult(
                success=False,
                order_id=None,
                status="DISABLED",
                filled_quantity=Decimal("0"),
                execution_price=Decimal("0"),
                message="Alpaca paper trading is disabled because ALPACA_API_KEY_ID or ALPACA_SECRET_KEY is missing.",
            )
        try:
            from alpaca.trading.client import TradingClient
            from alpaca.trading.enums import OrderSide, TimeInForce
            from alpaca.trading.requests import MarketOrderRequest
        except ImportError as exc:
            return PaperOrderResult(
                success=False,
                order_id=None,
                status="DISABLED",
                filled_quantity=Decimal("0"),
                execution_price=Decimal("0"),
                message=f"alpaca-py is not installed: {exc}",
            )

        client = TradingClient(self.settings.alpaca_api_key_id, self.settings.alpaca_secret_key, paper=self.settings.alpaca_paper)
        order_request = MarketOrderRequest(
            symbol=ticker,
            qty=float(quantity),
            side=OrderSide.BUY if side == "BUY" else OrderSide.SELL,
            time_in_force=TimeInForce.DAY,
        )
        order = client.submit_order(order_data=order_request)
        filled_qty = Decimal(str(getattr(order, "filled_qty", None) or quantity))
        filled_price = Decimal(str(getattr(order, "filled_avg_price", None) or fallback_price))
        order_status = str(getattr(order, "status", "submitted"))
        return PaperOrderResult(
            success=True,
            order_id=str(getattr(order, "id", "")) or None,
            status=order_status,
            filled_quantity=filled_qty,
            execution_price=filled_price,
            message=f"Alpaca paper market order submitted with status {order_status}.",
        )
