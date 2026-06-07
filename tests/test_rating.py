from decimal import Decimal

from backend.scanner.filters import FilterResult
from backend.scanner.rating import rate_signal
from backend.scanner.sentiment import SentimentSnapshot
from backend.scanner.technicals import TechnicalSnapshot


def _filter() -> FilterResult:
    return FilterResult(passed=True, reasons=["TEST: price, volume, and exchange filters passed."])


def test_score_thresholds_map_to_strong_buy() -> None:
    decision = rate_signal(
        ticker="TEST",
        filter_result=_filter(),
        technicals=TechnicalSnapshot(score=5, summary="EMA breakout", reasons=["Price broke above EMA."]),
        sentiment=SentimentSnapshot(score=0, summary="Neutral", catalyst_summary="Neutral", reasons=["No catalyst."]),
    )
    assert decision.rating == "STRONG BUY"
    assert decision.confidence >= Decimal("80.00")
    assert any("combined scanner score 5" in reason for reason in decision.reasons)


def test_score_thresholds_map_to_buy_hold_sell_and_strong_sell() -> None:
    cases = [(3, "BUY"), (0, "HOLD"), (-3, "SELL"), (-5, "STRONG SELL")]
    for score, expected in cases:
        decision = rate_signal(
            ticker="TEST",
            filter_result=_filter(),
            technicals=TechnicalSnapshot(score=score, summary="technical", reasons=["technical reason"]),
            sentiment=SentimentSnapshot(score=0, summary="sentiment", catalyst_summary="catalyst", reasons=["sentiment reason"]),
        )
        assert decision.rating == expected


def test_reasoning_combines_filter_technical_sentiment_and_catalyst() -> None:
    decision = rate_signal(
        ticker="TEST",
        filter_result=FilterResult(passed=True, reasons=["NASDAQ exchange passes."]),
        technicals=TechnicalSnapshot(
            score=4,
            summary="EMA breakout and high relative volume.",
            reasons=["Price broke above the 20-day EMA.", "Relative volume is 1.75x."],
        ),
        sentiment=SentimentSnapshot(
            score=1,
            summary="Bullish headline.",
            catalyst_summary="Bullish catalyst: contract win.",
            reasons=["Bullish catalyst language found in headline."],
        ),
    )
    joined = " ".join(decision.reasons)
    assert "20-day EMA" in joined
    assert "Relative volume" in joined
    assert "Bullish catalyst" in joined
    assert decision.catalyst_summary == "Bullish catalyst: contract win."
