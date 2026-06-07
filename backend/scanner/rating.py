from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal

from backend.scanner.filters import FilterResult
from backend.scanner.sentiment import SentimentSnapshot
from backend.scanner.technicals import TechnicalSnapshot


@dataclass(frozen=True)
class RatingDecision:
    rating: str
    confidence: Decimal
    combined_score: int
    technical_analysis: str
    sentiment_analysis: str
    catalyst_summary: str
    reasons: list[str] = field(default_factory=list)


def rate_signal(
    *,
    ticker: str,
    filter_result: FilterResult,
    technicals: TechnicalSnapshot,
    sentiment: SentimentSnapshot,
) -> RatingDecision:
    combined_score = technicals.score + sentiment.score
    rating = _rating_from_score(combined_score)
    confidence = _confidence_from_score(combined_score, len(technicals.reasons) + len(sentiment.reasons))
    reasons = [*filter_result.reasons, *technicals.reasons, *sentiment.reasons]
    reasons.append(f"{ticker}: combined scanner score {combined_score} maps to rating {rating} with {confidence:.2f}% confidence.")
    return RatingDecision(
        rating=rating,
        confidence=confidence,
        combined_score=combined_score,
        technical_analysis=technicals.summary,
        sentiment_analysis=sentiment.summary,
        catalyst_summary=sentiment.catalyst_summary,
        reasons=reasons,
    )


def _rating_from_score(score: int) -> str:
    if score >= 5:
        return "STRONG BUY"
    if 3 <= score <= 4:
        return "BUY"
    if -2 <= score <= 2:
        return "HOLD"
    if -4 <= score <= -3:
        return "SELL"
    return "STRONG SELL"


def _confidence_from_score(score: int, reason_count: int) -> Decimal:
    raw = 50 + (abs(score) * 7) + min(reason_count, 5) * 3
    bounded = max(10, min(99, raw))
    return Decimal(str(bounded)).quantize(Decimal("0.01"))
