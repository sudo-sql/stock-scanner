from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


RatingValue = Literal["STRONG BUY", "BUY", "HOLD", "SELL", "STRONG SELL"]
SignalStatusValue = Literal["PENDING", "APPROVED", "REJECTED", "EXECUTED"]
ExecutionModeValue = Literal["MANUAL", "AUTOMATED"]
TradeSideValue = Literal["BUY", "SELL"]


class ExecutionModeResponse(BaseModel):
    mode: ExecutionModeValue


class ExecutionModeUpdate(BaseModel):
    mode: ExecutionModeValue


class ScanRequest(BaseModel):
    tickers: list[str] | None = Field(default=None, description="Optional ad-hoc ticker list. Defaults to authenticated watchlist.")


class ExcludedTicker(BaseModel):
    ticker: str
    reasons: list[str]


class SignalResponse(BaseModel):
    id: int
    ticker: str
    signal_value: RatingValue
    confidence_score: Decimal
    technical_analysis: str
    sentiment_analysis: str
    catalyst_summary: str
    status: SignalStatusValue
    created_at: datetime | None
    current_price: Decimal | None = None
    daily_volume: int | None = None
    reasons: list[str] = Field(default_factory=list)
    automation_status: str | None = None

    model_config = ConfigDict(from_attributes=True)


class ScanResponse(BaseModel):
    signals: list[SignalResponse]
    excluded: list[ExcludedTicker]
    execution_mode: ExecutionModeValue


class ExecuteSignalRequest(BaseModel):
    side: TradeSideValue
    quantity: Decimal = Field(gt=0, decimal_places=4)


class TradeResponse(BaseModel):
    id: int
    signal_id: int | None
    ticker: str
    order_id_alpaca: str | None
    side: TradeSideValue
    quantity: Decimal
    execution_price: Decimal
    execution_mode: ExecutionModeValue
    executed_at: datetime | None

    model_config = ConfigDict(from_attributes=True)
