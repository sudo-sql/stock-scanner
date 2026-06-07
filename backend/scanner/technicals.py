from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal

import pandas as pd


@dataclass(frozen=True)
class TechnicalSnapshot:
    score: int
    summary: str
    reasons: list[str] = field(default_factory=list)
    rsi: Decimal | None = None
    macd: Decimal | None = None
    macd_signal: Decimal | None = None
    ema_9: Decimal | None = None
    ema_20: Decimal | None = None
    relative_volume: Decimal | None = None


def calculate_technicals(bars: pd.DataFrame) -> TechnicalSnapshot:
    if bars is None or bars.empty or len(bars) < 35:
        return TechnicalSnapshot(
            score=0,
            summary="Insufficient recent daily bars to calculate RSI, MACD, EMA, and relative volume confidently.",
            reasons=["At least 35 recent daily bars are required for a complete technical rating."],
        )

    frame = bars.copy().sort_index()
    close = frame["Close"].astype(float)
    volume = frame["Volume"].astype(float)

    indicators = _calculate_with_pandas_ta(frame)
    if indicators is None:
        indicators = _calculate_with_pandas(frame)

    latest_close = close.iloc[-1]
    prior_close = close.iloc[-2]
    latest_volume = volume.iloc[-1]
    average_volume_20 = volume.tail(20).mean()
    relative_volume = latest_volume / average_volume_20 if average_volume_20 else 0

    ema_9 = indicators["ema_9"].iloc[-1]
    ema_20 = indicators["ema_20"].iloc[-1]
    prior_ema_20 = indicators["ema_20"].iloc[-2]
    rsi = indicators["rsi"].iloc[-1]
    prior_rsi = indicators["rsi"].iloc[-2]
    macd = indicators["macd"].iloc[-1]
    macd_signal = indicators["macd_signal"].iloc[-1]
    macd_hist = indicators["macd_hist"].iloc[-1]
    prior_macd_hist = indicators["macd_hist"].iloc[-2]

    score = 0
    reasons: list[str] = []

    if latest_close > ema_20 and prior_close <= prior_ema_20:
        score += 2
        reasons.append(f"Price broke above the 20-day EMA (${ema_20:.2f}), indicating a fresh bullish breakout.")
    elif latest_close < ema_20 and prior_close >= prior_ema_20:
        score -= 2
        reasons.append(f"Price fell below the 20-day EMA (${ema_20:.2f}), indicating a bearish technical break.")
    elif latest_close > ema_20:
        score += 1
        reasons.append(f"Price remains above the 20-day EMA (${ema_20:.2f}), supporting bullish trend continuation.")
    else:
        score -= 1
        reasons.append(f"Price remains below the 20-day EMA (${ema_20:.2f}), keeping trend pressure bearish.")

    if latest_close > ema_9 > ema_20:
        score += 1
        reasons.append("9-day EMA is above the 20-day EMA with price above both, showing bullish short-term alignment.")
    elif latest_close < ema_9 < ema_20:
        score -= 1
        reasons.append("9-day EMA is below the 20-day EMA with price below both, showing bearish short-term alignment.")

    if rsi >= 50 and prior_rsi < 50:
        score += 1
        reasons.append(f"RSI recovered above 50 to {rsi:.1f}, confirming improving momentum.")
    elif 50 <= rsi <= 70:
        score += 1
        reasons.append(f"RSI at {rsi:.1f} is bullish without being overextended.")
    elif rsi > 75:
        score -= 1
        reasons.append(f"RSI at {rsi:.1f} is overextended, reducing reward-to-risk.")
    elif rsi < 40:
        score -= 1
        reasons.append(f"RSI at {rsi:.1f} shows weak momentum.")

    if macd > macd_signal and macd_hist > prior_macd_hist:
        score += 2
        reasons.append("MACD is above its signal line and histogram momentum is rising.")
    elif macd > macd_signal:
        score += 1
        reasons.append("MACD is above its signal line, adding bullish confirmation.")
    elif macd < macd_signal:
        score -= 1
        reasons.append("MACD is below its signal line, adding bearish confirmation.")

    if relative_volume >= 1.5:
        score += 2
        reasons.append(f"Relative volume is {relative_volume:.2f}x the 20-day average, showing unusual participation.")
    elif relative_volume >= 1.2:
        score += 1
        reasons.append(f"Relative volume is {relative_volume:.2f}x the 20-day average, showing above-normal activity.")
    elif relative_volume < 0.7:
        score -= 1
        reasons.append(f"Relative volume is only {relative_volume:.2f}x the 20-day average, weakening signal quality.")

    summary = " ".join(reasons)
    return TechnicalSnapshot(
        score=score,
        summary=summary,
        reasons=reasons,
        rsi=_to_decimal(rsi),
        macd=_to_decimal(macd),
        macd_signal=_to_decimal(macd_signal),
        ema_9=_to_decimal(ema_9),
        ema_20=_to_decimal(ema_20),
        relative_volume=_to_decimal(relative_volume),
    )


def _calculate_with_pandas_ta(frame: pd.DataFrame) -> dict[str, pd.Series] | None:
    try:
        import pandas_ta as ta
    except ImportError:
        return None

    close = frame["Close"].astype(float)
    try:
        rsi = ta.rsi(close, length=14)
        macd_frame = ta.macd(close, fast=12, slow=26, signal=9)
        ema_9 = ta.ema(close, length=9)
        ema_20 = ta.ema(close, length=20)
    except Exception:
        return None
    if rsi is None or macd_frame is None or ema_9 is None or ema_20 is None:
        return None
    return {
        "rsi": rsi.ffill().bfill(),
        "macd": macd_frame["MACD_12_26_9"].ffill().bfill(),
        "macd_signal": macd_frame["MACDs_12_26_9"].ffill().bfill(),
        "macd_hist": macd_frame["MACDh_12_26_9"].ffill().bfill(),
        "ema_9": ema_9.ffill().bfill(),
        "ema_20": ema_20.ffill().bfill(),
    }


def _calculate_with_pandas(frame: pd.DataFrame) -> dict[str, pd.Series]:
    close = frame["Close"].astype(float)
    delta = close.diff()
    gains = delta.clip(lower=0)
    losses = -delta.clip(upper=0)
    avg_gain = gains.ewm(alpha=1 / 14, adjust=False, min_periods=14).mean()
    avg_loss = losses.ewm(alpha=1 / 14, adjust=False, min_periods=14).mean()
    rs = avg_gain / avg_loss.replace(0, pd.NA)
    rsi = (100 - (100 / (1 + rs))).fillna(50)
    ema_12 = close.ewm(span=12, adjust=False).mean()
    ema_26 = close.ewm(span=26, adjust=False).mean()
    macd = ema_12 - ema_26
    macd_signal = macd.ewm(span=9, adjust=False).mean()
    macd_hist = macd - macd_signal
    return {
        "rsi": rsi.ffill().bfill(),
        "macd": macd.ffill().bfill(),
        "macd_signal": macd_signal.ffill().bfill(),
        "macd_hist": macd_hist.ffill().bfill(),
        "ema_9": close.ewm(span=9, adjust=False).mean().ffill().bfill(),
        "ema_20": close.ewm(span=20, adjust=False).mean().ffill().bfill(),
    }


def _to_decimal(value: float) -> Decimal:
    return Decimal(str(round(float(value), 4)))
