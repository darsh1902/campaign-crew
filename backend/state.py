"""The information the agents share while a campaign is being made."""

from typing import TypedDict

from schemas.campaign import (
    CampaignBrief,
    CampaignReview,
    CompetitorAnalysis,
    InstagramPost,
    MarketingStrategy,
    RevisionRecord,
)


class CampaignState(TypedDict, total=False):
    brief: CampaignBrief
    strategy: MarketingStrategy
    analysis: CompetitorAnalysis
    post: InstagramPost
    review: CampaignReview | None

    deadline: float  # When everything must be finished (time.monotonic()).
    round: int  # 0 is the first run. 1 and 2 are revisions.
    revisions: list[RevisionRecord]  # Every request so far, oldest first.
    changed: bool  # Has any agent changed its work in this round?
    score_history: list[int]
    notice: str
