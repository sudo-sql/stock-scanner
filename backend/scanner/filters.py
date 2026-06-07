from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation


ALLOWED_EXCHANGES = {"NMS", "NGM", "NCM", "NYQ", "NYS"}
OTC_EXCHANGES = {"PNK", "OTC", "OTCBB", "OBB", "GREY", "YHD", "OEM", "OOTC"}
ALLOWED_QUOTE_TYPES = {"EQUITY"}


@dataclass(frozen=True)
class FilterResult:
    passed: bool
    reasons: list[str] = field(default_factory=list)


def normalize_ticker(raw_ticker: str) -> str:
    ticker = raw_ticker.strip().upper().replace("$", "")
    allowed_chars = set("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-")
    if not ticker or len(ticker) > 10 or any(char not in allowed_chars for char in ticker):
        raise ValueError("Ticker must be 1-10 characters using letters, numbers, dots, or dashes.")
    return ticker


def _decimal_or_none(value: object) -> Decimal | None:
    if value is None:
        return None
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None


def evaluate_universe_filter(
    *,
    ticker: str,
    price: object,
    day_volume: object,
    exchange: str | None,
    quote_type: str | None,
    min_price: Decimal,
    max_price: Decimal,
    min_volume: int,
) -> FilterResult:
    reasons: list[str] = []
    exchange_code = (exchange or "").upper().strip()
    normalized_quote_type = (quote_type or "").upper().strip()

    if not exchange_code:
        reasons.append(f"{ticker}: rejected because yfinance did not return a verified exchange code.")
    elif exchange_code in OTC_EXCHANGES or "OTC" in exchange_code or "PNK" in exchange_code:
        reasons.append(f"{ticker}: rejected because exchange code {exchange_code} is OTC/pink-sheet related.")
    elif exchange_code not in ALLOWED_EXCHANGES:
        reasons.append(f"{ticker}: rejected because exchange code {exchange_code} is not NASDAQ or NYSE.")
    else:
        reasons.append(f"{ticker}: exchange code {exchange_code} passes the NASDAQ/NYSE-only rule.")

    if normalized_quote_type and normalized_quote_type not in ALLOWED_QUOTE_TYPES:
        reasons.append(f"{ticker}: rejected because quote type {normalized_quote_type} is not an exchange-listed equity.")
    elif normalized_quote_type:
        reasons.append(f"{ticker}: quote type EQUITY passes the listed-equity rule.")

    parsed_price = _decimal_or_none(price)
    if parsed_price is None:
        reasons.append(f"{ticker}: rejected because no current market price was available.")
    elif parsed_price < min_price or parsed_price > max_price:
        reasons.append(f"{ticker}: rejected because price ${parsed_price:.2f} is outside ${min_price:.2f}-${max_price:.2f}.")
    else:
        reasons.append(f"{ticker}: price ${parsed_price:.2f} is inside the ${min_price:.2f}-${max_price:.2f} scanner range.")

    try:
        parsed_volume = int(day_volume) if day_volume is not None else None
    except (TypeError, ValueError):
        parsed_volume = None
    if parsed_volume is None:
        reasons.append(f"{ticker}: rejected because daily volume was unavailable.")
    elif parsed_volume <= min_volume:
        reasons.append(f"{ticker}: rejected because daily volume {parsed_volume:,} is not above {min_volume:,}.")
    else:
        reasons.append(f"{ticker}: daily volume {parsed_volume:,} is above the {min_volume:,} liquidity floor.")

    failed = any("rejected" in reason for reason in reasons)
    return FilterResult(passed=not failed, reasons=reasons)
