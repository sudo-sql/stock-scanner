from __future__ import annotations

import enum

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    MetaData,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    metadata = MetaData(schema="public")


class SignalValue(str, enum.Enum):
    STRONG_BUY = "STRONG BUY"
    BUY = "BUY"
    HOLD = "HOLD"
    SELL = "SELL"
    STRONG_SELL = "STRONG SELL"


class SignalStatus(str, enum.Enum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    EXECUTED = "EXECUTED"


class TradeSide(str, enum.Enum):
    BUY = "BUY"
    SELL = "SELL"


class ExecutionMode(str, enum.Enum):
    MANUAL = "MANUAL"
    AUTOMATED = "AUTOMATED"


class SystemSetting(Base):
    __tablename__ = "system_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    key: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    value: Mapped[str] = mapped_column(String(255), nullable=False)
    updated_at: Mapped[object | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        server_default=func.current_timestamp(),
        onupdate=func.current_timestamp(),
    )


class UserWatchlist(Base):
    __tablename__ = "user_watchlists"
    __table_args__ = (UniqueConstraint("user_id", "ticker", name="user_watchlists_user_id_ticker_key"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[str] = mapped_column(UUID(as_uuid=False), ForeignKey("auth.users.id", ondelete="CASCADE"), nullable=False)
    ticker: Mapped[str] = mapped_column(String(10), nullable=False)
    company_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    created_at: Mapped[object | None] = mapped_column(DateTime(timezone=True), nullable=True, server_default=func.current_timestamp())


class RealTimeSignal(Base):
    __tablename__ = "real_time_signals"
    __table_args__ = (
        CheckConstraint(
            "signal_value in ('STRONG BUY', 'BUY', 'HOLD', 'SELL', 'STRONG SELL')",
            name="real_time_signals_signal_value_check",
        ),
        CheckConstraint(
            "status in ('PENDING', 'APPROVED', 'REJECTED', 'EXECUTED')",
            name="real_time_signals_status_check",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    ticker: Mapped[str] = mapped_column(String(10), nullable=False, index=True)
    signal_value: Mapped[str] = mapped_column(String(15), nullable=False)
    confidence_score: Mapped[object] = mapped_column(Numeric(5, 2), nullable=False)
    technical_analysis: Mapped[str] = mapped_column(Text, nullable=False)
    sentiment_analysis: Mapped[str] = mapped_column(Text, nullable=False)
    catalyst_summary: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str | None] = mapped_column(String(20), nullable=True, server_default="PENDING")
    created_at: Mapped[object | None] = mapped_column(DateTime(timezone=True), nullable=True, server_default=func.current_timestamp())

    trades: Mapped[list["ExecutedTrade"]] = relationship(back_populates="signal")


class ExecutedTrade(Base):
    __tablename__ = "executed_trades"
    __table_args__ = (
        UniqueConstraint("order_id_alpaca", name="executed_trades_order_id_alpaca_key"),
        CheckConstraint("side in ('BUY', 'SELL')", name="executed_trades_side_check"),
        CheckConstraint("execution_mode in ('MANUAL', 'AUTOMATED')", name="executed_trades_execution_mode_check"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    signal_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("public.real_time_signals.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    ticker: Mapped[str] = mapped_column(String(10), nullable=False)
    order_id_alpaca: Mapped[str | None] = mapped_column(String(100), nullable=True, unique=True)
    side: Mapped[str] = mapped_column(String(4), nullable=False)
    quantity: Mapped[object] = mapped_column(Numeric(12, 4), nullable=False)
    execution_price: Mapped[object] = mapped_column(Numeric(12, 4), nullable=False)
    execution_mode: Mapped[str] = mapped_column(String(10), nullable=False)
    executed_at: Mapped[object | None] = mapped_column(DateTime(timezone=True), nullable=True, server_default=func.current_timestamp())

    signal: Mapped[RealTimeSignal | None] = relationship(back_populates="trades")
