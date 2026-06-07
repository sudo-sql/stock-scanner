from decimal import Decimal

import pytest

from backend.scanner.filters import evaluate_universe_filter, normalize_ticker


def test_normalize_ticker_accepts_exchange_symbol_characters() -> None:
    assert normalize_ticker(" $brk.b ") == "BRK.B"


def test_normalize_ticker_rejects_invalid_symbols() -> None:
    with pytest.raises(ValueError):
        normalize_ticker("bad ticker")


def test_filter_rejects_otc_exchange() -> None:
    result = evaluate_universe_filter(
        ticker="ABCD",
        price=Decimal("5.00"),
        day_volume=1_000_000,
        exchange="PNK",
        quote_type="EQUITY",
        min_price=Decimal("1.00"),
        max_price=Decimal("20.00"),
        min_volume=500_000,
    )
    assert not result.passed
    assert any("OTC" in reason for reason in result.reasons)


def test_filter_rejects_non_nasdaq_nyse_exchange() -> None:
    result = evaluate_universe_filter(
        ticker="TEST",
        price=Decimal("5.00"),
        day_volume=1_000_000,
        exchange="ASE",
        quote_type="EQUITY",
        min_price=Decimal("1.00"),
        max_price=Decimal("20.00"),
        min_volume=500_000,
    )
    assert not result.passed
    assert any("not NASDAQ or NYSE" in reason for reason in result.reasons)


def test_filter_rejects_missing_exchange() -> None:
    result = evaluate_universe_filter(
        ticker="TEST",
        price=Decimal("5.00"),
        day_volume=1_000_000,
        exchange=None,
        quote_type="EQUITY",
        min_price=Decimal("1.00"),
        max_price=Decimal("20.00"),
        min_volume=500_000,
    )
    assert not result.passed
    assert any("verified exchange" in reason for reason in result.reasons)


def test_filter_rejects_outside_price_range_and_low_volume() -> None:
    result = evaluate_universe_filter(
        ticker="TEST",
        price=Decimal("25.00"),
        day_volume=500_000,
        exchange="NMS",
        quote_type="EQUITY",
        min_price=Decimal("1.00"),
        max_price=Decimal("20.00"),
        min_volume=500_000,
    )
    assert not result.passed
    assert any("outside" in reason for reason in result.reasons)
    assert any("not above" in reason for reason in result.reasons)


def test_filter_accepts_valid_nasdaq_equity() -> None:
    result = evaluate_universe_filter(
        ticker="TEST",
        price=Decimal("10.50"),
        day_volume=750_000,
        exchange="NMS",
        quote_type="EQUITY",
        min_price=Decimal("1.00"),
        max_price=Decimal("20.00"),
        min_volume=500_000,
    )
    assert result.passed
