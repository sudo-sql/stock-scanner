from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


POSITIVE_WORDS = {
    "beat",
    "beats",
    "upgrade",
    "upgraded",
    "raises",
    "raised",
    "growth",
    "profit",
    "record",
    "approval",
    "contract",
    "partnership",
    "surge",
    "bullish",
    "launch",
    "guidance",
}
NEGATIVE_WORDS = {
    "miss",
    "misses",
    "downgrade",
    "downgraded",
    "cuts",
    "cut",
    "loss",
    "lawsuit",
    "investigation",
    "delay",
    "bearish",
    "offering",
    "dilution",
    "halt",
    "warning",
}


@dataclass(frozen=True)
class SentimentSnapshot:
    score: int
    summary: str
    catalyst_summary: str
    reasons: list[str] = field(default_factory=list)


def analyze_news(news_items: list[dict[str, Any]]) -> SentimentSnapshot:
    recent_titles = [_extract_title(item) for item in news_items[:8]]
    recent_titles = [title for title in recent_titles if title]
    if not recent_titles:
        return SentimentSnapshot(
            score=0,
            summary="No fresh yfinance news catalysts were available during this scan.",
            catalyst_summary="No fresh catalyst found from yfinance news.",
            reasons=["News sentiment was neutral because no recent catalyst headlines were returned."],
        )

    score = 0
    positive_hits: list[str] = []
    negative_hits: list[str] = []
    for title in recent_titles:
        words = {word.strip(".,:;!?()[]{}'\"").lower() for word in title.split()}
        if words & POSITIVE_WORDS:
            score += 1
            positive_hits.append(title)
        if words & NEGATIVE_WORDS:
            score -= 1
            negative_hits.append(title)

    capped_score = max(-2, min(2, score))
    reasons: list[str] = []
    if positive_hits:
        reasons.append(f"Bullish catalyst language found in headline: {positive_hits[0]}")
    if negative_hits:
        reasons.append(f"Bearish catalyst language found in headline: {negative_hits[0]}")
    if not reasons:
        reasons.append("Recent headlines were present but did not include strong bullish or bearish catalyst language.")

    catalyst_summary = _format_catalyst_summary(positive_hits, negative_hits, recent_titles)
    summary = " ".join(reasons)
    return SentimentSnapshot(score=capped_score, summary=summary, catalyst_summary=catalyst_summary, reasons=reasons)


def _extract_title(item: dict[str, Any]) -> str:
    title = item.get("title")
    if isinstance(title, str):
        return title.strip()
    content = item.get("content")
    if isinstance(content, dict):
        content_title = content.get("title")
        if isinstance(content_title, str):
            return content_title.strip()
    return ""


def _format_catalyst_summary(positive_hits: list[str], negative_hits: list[str], titles: list[str]) -> str:
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    if positive_hits and not negative_hits:
        return f"Bullish catalyst at {timestamp}: {positive_hits[0]}"
    if negative_hits and not positive_hits:
        return f"Bearish catalyst at {timestamp}: {negative_hits[0]}"
    if positive_hits and negative_hits:
        return f"Mixed catalyst at {timestamp}: bullish headline '{positive_hits[0]}' offset by bearish headline '{negative_hits[0]}'."
    return f"Neutral catalyst at {timestamp}: latest headline was '{titles[0]}'."
