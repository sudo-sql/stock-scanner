from __future__ import annotations

from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from backend.config import Settings
from backend.scanner.data_provider import YFinanceDataProvider
from database.models import ExecutedTrade, RealTimeSignal


class ExecutionService:
    def __init__(self, settings: Settings, data_provider: YFinanceDataProvider | None = None) -> None:
        from backend.execution.alpaca_gateway import AlpacaPaperGateway

        self.settings = settings
        self.data_provider = data_provider or YFinanceDataProvider()
        self.gateway = AlpacaPaperGateway(settings)

    def execute_manual(self, db: Session, signal_id: int, side: str, quantity: Decimal) -> ExecutedTrade:
        signal = db.get(RealTimeSignal, signal_id)
        if signal is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Signal not found.")
        fallback_price = self._latest_price(signal.ticker)
        result = self.gateway.submit_market_order(
            ticker=signal.ticker,
            side=side,
            quantity=quantity,
            fallback_price=fallback_price,
        )
        if not result.success:
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=result.message)

        trade = ExecutedTrade(
            signal_id=signal.id,
            ticker=signal.ticker,
            order_id_alpaca=result.order_id,
            side=side,
            quantity=result.filled_quantity,
            execution_price=result.execution_price,
            execution_mode="MANUAL",
        )
        signal.status = "EXECUTED"
        db.add(trade)
        db.commit()
        db.refresh(trade)
        return trade

    def try_automated_execution(
        self,
        *,
        db: Session,
        signal: RealTimeSignal,
        confidence: Decimal,
        current_price: Decimal,
    ) -> str:
        if signal.signal_value != "STRONG BUY":
            return "Automation skipped: only STRONG BUY signals are eligible."
        if confidence < self.settings.automated_min_confidence:
            return f"Automation skipped: confidence {confidence:.2f}% is below {self.settings.automated_min_confidence:.2f}%."
        quantity = Decimal("1")
        result = self.gateway.submit_market_order(
            ticker=signal.ticker,
            side="BUY",
            quantity=quantity,
            fallback_price=current_price,
        )
        if not result.success:
            return f"Automation disabled: {result.message}"

        trade = ExecutedTrade(
            signal_id=signal.id,
            ticker=signal.ticker,
            order_id_alpaca=result.order_id,
            side="BUY",
            quantity=result.filled_quantity,
            execution_price=result.execution_price,
            execution_mode="AUTOMATED",
        )
        signal.status = "EXECUTED"
        db.add(trade)
        return f"Automated paper BUY submitted through Alpaca with status {result.status}."

    def list_trades(self, db: Session, limit: int = 100) -> list[ExecutedTrade]:
        return list(db.scalars(select(ExecutedTrade).order_by(desc(ExecutedTrade.executed_at), desc(ExecutedTrade.id)).limit(limit)).all())

    def _latest_price(self, ticker: str) -> Decimal:
        try:
            snapshot = self.data_provider.fetch_snapshot(ticker)
        except Exception:
            return Decimal("0")
        return snapshot.price or Decimal("0")
