"""Agent 4: scores the campaign, finds problems and asks for revisions."""

import json
import logging
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from evidence import is_quoted_from
from llm import LLMError, generate_structured
from schemas.campaign import (
    CampaignBrief,
    CampaignReview,
    CompetitorAnalysis,
    DimensionScore,
    InstagramPost,
    MarketingStrategy,
    ReviewFindings,
    RevisionRecord,
    Scorecard,
    ScoredCheck,
    Weakness,
)

logger = logging.getLogger(__name__)

PROMPT_FILE = Path(__file__).parent.parent / "prompts" / "marketing_analyst.md"

# "cannot_judge" is not here, so those answers do not change the score.
POINTS = {"met": 100, "partly_met": 50, "not_met": 0}

READY_SCORE = 80  # "ready" also needs every dimension at 50+ and no high weakness.
READY_DIMENSION_SCORE = 50
SMALL_FIXES_SCORE = 60


def run_marketing_analyst(
    brief: CampaignBrief,
    strategy: MarketingStrategy,
    analysis: CompetitorAnalysis,
    post: InstagramPost,
    previous_requests: list[RevisionRecord] | None = None,
) -> CampaignReview:
    """Review the campaign with one AI call. Raises LLMError if it fails."""
    material = {
        "brief": brief.model_dump(),
        "strategy": strategy.model_dump(),
        "competitor_analysis": analysis.model_dump(exclude={"removed_claims"}),
        "post": post.model_dump(),
    }
    findings = generate_structured(
        instructions=PROMPT_FILE.read_text(encoding="utf-8"),
        user_input=json.dumps(
            {
                **material,
                "previous_requests": [
                    request.model_dump(
                        include={"id", "target_agent", "reason", "instruction"}
                    )
                    for request in previous_requests or []
                ],
            },
            indent=2,
            ensure_ascii=False,
        ),
        output_model=ReviewFindings,
    )

    dimensions = _score(findings.scorecard)
    scores = [item.score for item in dimensions if item.score is not None]
    if not scores:
        logger.error("The analyst could not judge any part of the campaign")
        raise LLMError("The AI could not review this campaign. Please try again.")
    overall = round(sum(scores) / len(scores))

    texts = list(_all_texts(material))
    weaknesses = [
        item
        for item in findings.weaknesses
        if not item.quote.strip() or is_quoted_from(item.quote, texts)
    ]
    removed = len(findings.weaknesses) - len(weaknesses)
    if removed:
        logger.warning("Removed %d weaknesses with quotes that do not exist", removed)

    return CampaignReview(
        overall_score=overall,
        verdict=_verdict(overall, scores, weaknesses),
        dimensions=dimensions,
        weaknesses=weaknesses,
        removed_claims=removed,
        **findings.model_dump(exclude={"scorecard", "weaknesses"}),
    )


def _score(scorecard: Scorecard) -> list[DimensionScore]:
    """A dimension's score is the average of its answers: 100, 50 or 0 each."""
    dimensions = []
    for name in Scorecard.model_fields:
        answers: BaseModel = getattr(scorecard, name)
        checks = [
            ScoredCheck(
                question=field.description or field_name,
                **getattr(answers, field_name).model_dump(),
            )
            for field_name, field in type(answers).model_fields.items()
        ]
        points = [POINTS[check.rating] for check in checks if check.rating in POINTS]
        dimensions.append(
            DimensionScore(
                id=name,
                label=name.replace("_", " ").capitalize(),
                score=round(sum(points) / len(points)) if points else None,
                checks=checks,
            )
        )
    return dimensions


def _verdict(overall: int, scores: list[int], weaknesses: list[Weakness]) -> str:
    """Decided by our code, so it can never disagree with the scores."""
    has_serious_problem = any(item.severity == "high" for item in weaknesses)
    if (
        overall >= READY_SCORE
        and min(scores) >= READY_DIMENSION_SCORE
        and not has_serious_problem
    ):
        return "ready"
    return "small_fixes" if overall >= SMALL_FIXES_SCORE else "needs_work"


def _all_texts(value: Any) -> Iterator[str]:
    """Every piece of text in the campaign, however deeply it is nested."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from _all_texts(item)
    elif isinstance(value, list):
        for item in value:
            yield from _all_texts(item)
