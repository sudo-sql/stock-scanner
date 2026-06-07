from __future__ import annotations

from decimal import Decimal
from typing import Iterable

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.config import Settings
from backend.execution.service import ExecutionService
from backend.scanner.data_provider import YFinanceDataProvider
from backend.scanner.filters import evaluate_universe_filter, normalize_ticker
from backend.scanner.rating import rate_signal
from backend.scanner.sentiment import analyze_news
from backend.scanner.technicals import calculate_technicals
from backend.schemas import ExcludedTicker, SignalResponse
from database.models import RealTimeSignal, SystemSetting, UserWatchlist


def get_execution_mode(db: Session) -> str:
    setting = db.scalar(select(SystemSetting).where(SystemSetting.key == "execution_mode"))
    if setting is None:
        setting = SystemSetting(key="execution_mode", value="MANUAL")
        db.add(setting)
        db.commit()
        db.refresh(setting)
    return setting.value if setting.value in {"MANUAL", "AUTOMATED"} else "MANUAL"


def set_execution_mode(db: Session, mode: str) -> str:
    setting = db.scalar(select(SystemSetting).where(SystemSetting.key == "execution_mode"))
    if setting is None:
        setting = SystemSetting(key="execution_mode", value=mode)
        db.add(setting)
    else:
        setting.value = mode
    db.commit()
    return mode


class ScannerService:
    def __init__(
        self,
        settings: Settings,
        data_provider: YFinanceDataProvider | None = None,
        execution_service: ExecutionService | None = None,
    ) -> None:
        self.settings = settings
        self.data_provider = data_provider or YFinanceDataProvider()
        self.execution_service = execution_service or ExecutionService(settings=settings, data_provider=self.data_provider)

    def run_scan(self, db: Session, user_id: str, tickers: Iterable[str] | None = None) -> tuple[list[SignalResponse], list[ExcludedTicker], str]:
        execution_mode = get_execution_mode(db)
        symbols = self._resolve_tickers(db, user_id, tickers)
        signals: list[SignalResponse] = []
        excluded: list[ExcludedTicker] = []

        for symbol in symbols:
            try:
                normalized = normalize_ticker(symbol)
            except ValueError as exc:
                excluded.append(ExcludedTicker(ticker=symbol, reasons=[str(exc)]))
                continue

            try:
                snapshot = self.data_provider.fetch_snapshot(normalized)
            except Exception as exc:
                excluded.append(ExcludedTicker(ticker=normalized, reasons=[f"{normalized}: data fetch failed: {exc}"]))
                continue

            filter_result = evaluate_universe_filter(
                ticker=normalized,
                price=snapshot.price,
                day_volume=snapshot.day_volume,
                exchange=snapshot.exchange,
                quote_type=snapshot.quote_type,
                min_price=self.settings.scanner_min_price,
                max_price=self.settings.scanner_max_price,
                min_volume=self.settings.scanner_min_daily_volume,
            )
            if not filter_result.passed:
                excluded.append(ExcludedTicker(ticker=normalized, reasons=filter_result.reasons))
                continue

            technicals = calculate_technicals(snapshot.recent_bars)
            sentiment = analyze_news(snapshot.news)
            decision = rate_signal(ticker=normalized, filter_result=filter_result, technicals=technicals, sentiment=sentiment)
            signal = RealTimeSignal(
                ticker=normalized,
                signal_value=decision.rating,
                confidence_score=decision.confidence,
                technical_analysis=decision.technical_analysis,
                sentiment_analysis=decision.sentiment_analysis,
                catalyst_summary=decision.catalyst_summary,
                status="PENDING",
            )
            db.add(signal)
            db.flush()

            automation_status = None
            if execution_mode == "AUTOMATED":
                automation_status = self.execution_service.try_automated_execution(
                    db=db,
                    signal=signal,
                    confidence=decision.confidence,
                    current_price=snapshot.price or Decimal("0"),
                )

            signals.append(
                SignalResponse(
                    id=signal.id,
                    ticker=signal.ticker,
                    signal_value=signal.signal_value,
                    confidence_score=signal.confidence_score,
                    technical_analysis=signal.technical_analysis,
                    sentiment_analysis=signal.sentiment_analysis,
                    catalyst_summary=signal.catalyst_summary,
                    status=signal.status or "PENDING",
                    created_at=signal.created_at,
                    current_price=snapshot.price,
                    daily_volume=snapshot.day_volume,
                    reasons=decision.reasons,
                    automation_status=automation_status,
                )
            )

        db.commit()
        return signals, excluded, execution_mode

    @staticmethod
    def _resolve_tickers(db: Session, user_id: str, tickers: Iterable[str] | None) -> list[str]:
        if tickers is not None:
            return list(dict.fromkeys(tickers))
        rows = db.scalars(select(UserWatchlist).where(UserWatchlist.user_id == user_id).order_by(UserWatchlist.created_at.desc())).all()
        return [row.ticker for row in rows]
