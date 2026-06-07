from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any

import pandas as pd


@dataclass(frozen=True)
class MarketSnapshot:
    ticker: str
    price: Decimal | None
    day_volume: int | None
    exchange: str | None
    quote_type: str | None
    company_name: str | None
    recent_bars: pd.DataFrame = field(repr=False)
    news: list[dict[str, Any]] = field(default_factory=list)


class YFinanceDataProvider:
    def fetch_snapshot(self, ticker: str) -> MarketSnapshot:
        try:
            import yfinance as yf
        except ImportError as exc:
            raise RuntimeError("yfinance is required for scanner data. Install project requirements first.") from exc

        symbol = ticker.strip().upper()
        yf_ticker = yf.Ticker(symbol)
        info = self._safe_info(yf_ticker)
        fast_info = self._safe_fast_info(yf_ticker)
        price = self._first_decimal(
            fast_info.get("last_price"),
            info.get("currentPrice"),
            info.get("regularMarketPrice"),
            info.get("previousClose"),
        )
        day_volume = self._first_int(
            info.get("regularMarketVolume"),
            info.get("volume"),
            fast_info.get("last_volume"),
        )
        bars = self._safe_history(yf_ticker)
        if price is None and not bars.empty:
            price = self._first_decimal(bars["Close"].iloc[-1])
        if day_volume is None and not bars.empty:
            day_volume = self._first_int(bars["Volume"].iloc[-1])

        return MarketSnapshot(
            ticker=symbol,
            price=price,
            day_volume=day_volume,
            exchange=info.get("exchange"),
            quote_type=info.get("quoteType"),
            company_name=info.get("shortName") or info.get("longName"),
            recent_bars=bars,
            news=self._safe_news(yf_ticker),
        )

    @staticmethod
    def _safe_info(yf_ticker: Any) -> dict[str, Any]:
        try:
            data = yf_ticker.info
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    @staticmethod
    def _safe_fast_info(yf_ticker: Any) -> dict[str, Any]:
        try:
            data = dict(yf_ticker.fast_info)
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    @staticmethod
    def _safe_history(yf_ticker: Any) -> pd.DataFrame:
        try:
            bars = yf_ticker.history(period="3mo", interval="1d", auto_adjust=False)
        except Exception:
            return pd.DataFrame()
        if bars is None or bars.empty:
            return pd.DataFrame()
        expected = {"Open", "High", "Low", "Close", "Volume"}
        if not expected.issubset(set(bars.columns)):
            return pd.DataFrame()
        return bars.sort_index()

    @staticmethod
    def _safe_news(yf_ticker: Any) -> list[dict[str, Any]]:
        try:
            news = yf_ticker.news
        except Exception:
            return []
        return news if isinstance(news, list) else []

    @staticmethod
    def _first_decimal(*values: Any) -> Decimal | None:
        for value in values:
            if value is None:
                continue
            try:
                return Decimal(str(value))
            except Exception:
                continue
        return None

    @staticmethod
    def _first_int(*values: Any) -> int | None:
        for value in values:
            if value is None:
                continue
            try:
                return int(value)
            except Exception:
                continue
        return None
