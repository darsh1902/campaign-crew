"""The shapes of the data that goes into and comes out of the agents."""

from datetime import datetime
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from pydantic.alias_generators import to_camel

Platform = Literal[
    "Instagram", "LinkedIn", "TikTok", "Facebook", "YouTube", "X", "Email"
]

# Text that cannot be empty or only spaces.
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class CampaignBrief(BaseModel):
    """What the user types into the form.

    Keep the limits the same as frontend/src/data/campaignForm.js.
    """

    # React sends "productName" and Python uses "product_name". Accept both.
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        str_strip_whitespace=True,
    )

    product_name: str = Field(min_length=2, max_length=100)
    product_description: str = Field(min_length=20, max_length=2000)
    target_audience: str = Field(min_length=5, max_length=500)
    objective: str = Field(min_length=5, max_length=500)
    competitors: str = Field(default="", max_length=3000)
    budget: str = Field(default="", max_length=100)
    platforms: list[Platform] = Field(default_factory=list)


# --- Agent 1: Marketing Strategist ---


class AudienceAnalysis(BaseModel):
    summary: Text
    needs: list[Text] = Field(min_length=1)
    pain_points: list[Text] = Field(min_length=1)


class ChannelRecommendation(BaseModel):
    channel: Text
    reason: Text


class StrategyPlan(BaseModel):
    summary: Text
    steps: list[Text] = Field(
        min_length=3, max_length=6, description="Actions in the order to do them."
    )


class MarketingStrategy(BaseModel):
    campaign_objective: Text
    audience_analysis: AudienceAnalysis
    unique_value_proposition: Text
    brand_positioning: Text
    key_messages: list[Text] = Field(min_length=3, max_length=5)
    recommended_channels: list[ChannelRecommendation] = Field(
        min_length=1, max_length=5
    )
    marketing_strategy: StrategyPlan
    assumptions: list[Text] = Field(
        description="Guesses made because the brief did not say. Empty if none."
    )


# --- Agent 2: Competitor Researcher ---


class WebFact(BaseModel):
    """One thing the web search found about a competitor."""

    competitor: Text
    fact: Text
    source_url: Text = Field(description="The page that states this fact.")


class WebResearch(BaseModel):
    """What the AI returns after searching the web."""

    facts: list[WebFact]


class EvidencedPoint(BaseModel):
    """A claim together with the words that support it."""

    point: Text
    evidence: Text = Field(
        description="One exact, unbroken quote from the brief or from one web fact."
    )
    source_url: str = Field(
        description="The web fact's source_url. Empty if the quote is from the brief."
    )


class CompetitorProfile(BaseModel):
    name: Text = Field(description="Copied exactly from the brief or web facts.")
    summary: Text
    positioning: Text
    strengths: list[EvidencedPoint]
    weaknesses: list[EvidencedPoint]


class CompetitiveView(BaseModel):
    summary: Text
    points: list[EvidencedPoint]


class CompetitorFindings(BaseModel):
    """What the AI returns."""

    competitors: list[CompetitorProfile]
    positioning_comparison: Text
    optimistic_view: CompetitiveView
    pessimistic_view: CompetitiveView
    balanced_takeaway: Text
    differentiation_opportunities: list[EvidencedPoint]
    information_gaps: list[Text]


class CompetitorAnalysis(BaseModel):
    """What the agent returns after our code has checked the quotes and links."""

    status: Literal["complete", "limited"]
    notice: str = ""
    findings: CompetitorFindings | None = None
    web_facts: list[WebFact] = Field(default_factory=list)
    removed_claims: int = 0


# --- Agent 3: Content Creator ---


class Caption(BaseModel):
    """One caption the user can choose for the post."""

    angle: Text = Field(description="The idea behind it, in two to four words.")
    hook: Text = Field(description="The first line.")
    body: Text = Field(description="The middle, without the hook or call to action.")
    call_to_action: Text
    hashtags: list[Text] = Field(min_length=3, max_length=5)
    x_post: str = Field(
        description="A complete, shorter version for X. 240 characters at most."
    )


class InstagramPost(BaseModel):
    image_description: Text = Field(description="Instructions for the image AI.")
    captions: list[Caption] = Field(min_length=3, max_length=5)


# --- Agent 4: Marketing Analyst ---

AgentId = Literal["strategist", "competitor", "content_creator"]
Rating = Literal["met", "partly_met", "not_met", "cannot_judge"]


class Check(BaseModel):
    """The answer to one scoring question."""

    reason: Text = Field(description="One or two sentences, naming what you saw.")
    rating: Rating


# The scoring rules. Each description below is one question the analyst must
# answer. Our code turns the answers into scores, so the AI never picks a number.


class StrategyAlignmentChecks(BaseModel):
    objective: Check = Field(
        description="Does the plan work directly towards the user's objective?"
    )
    key_messages: Check = Field(
        description="Do the captions put the strategy's key messages to use?"
    )
    calls_to_action: Check = Field(
        description="Do the calls to action move people towards the objective?"
    )
    consistency: Check = Field(
        description="Do the strategy, captions and image share one story and tone?"
    )


class AudienceRelevanceChecks(BaseModel):
    recognisable: Check = Field(
        description="Would this audience recognise their own life in the captions?"
    )
    needs: Check = Field(
        description="Do the captions address needs or problems this audience has?"
    )
    benefits: Check = Field(
        description="Do the captions say what changes for the reader, not only features?"
    )
    language: Check = Field(
        description="Does the wording suit how this audience talks?"
    )


class DifferentiationChecks(BaseModel):
    research: Check = Field(
        description="Is there enough competitor research to compare against?"
    )
    opportunity_used: Check = Field(
        description="Does the campaign use a real opportunity from that research?"
    )
    specific: Check = Field(
        description="Would the captions stop making sense for a rival product?"
    )
    believable: Check = Field(
        description="Is the claimed difference supported by the brief or research?"
    )


class ContentQualityChecks(BaseModel):
    accuracy: Check = Field(
        description="Is every product fact in the captions supported by the brief?"
    )
    hooks: Check = Field(description="Do the first lines give a reason to keep reading?")
    variety: Check = Field(
        description="Are the captions different ideas, without repeated phrases?"
    )
    platform_fit: Check = Field(
        description="Do the length, tone and hashtags suit Instagram and X?"
    )


class ChannelSuitabilityChecks(BaseModel):
    audience: Check = Field(
        description="Is this audience likely to pay attention on these channels?"
    )
    objective: Check = Field(description="Can these channels support the objective?")
    roles: Check = Field(description="Does each channel have its own clear job?")
    practical: Check = Field(
        description="Do the channels fit the budget and platforms the user gave?"
    )


class Scorecard(BaseModel):
    strategy_alignment: StrategyAlignmentChecks
    audience_relevance: AudienceRelevanceChecks
    competitor_differentiation: DifferentiationChecks
    content_quality: ContentQualityChecks
    channel_suitability: ChannelSuitabilityChecks


class Weakness(BaseModel):
    problem: Text
    quote: str = Field(
        description="The exact words with the problem. Empty if something is missing."
    )
    severity: Literal["high", "medium", "low"]


class Recommendation(BaseModel):
    action: Text
    reason: Text


class RevisionRequest(BaseModel):
    target_agent: AgentId
    reason: Text = Field(description="What is wrong, and where.")
    instruction: Text = Field(description="What the agent should change.")


class RequestOutcome(BaseModel):
    request_id: Text
    resolved: bool
    note: Text = Field(description="What changed, or what is still wrong.")


class ReviewFindings(BaseModel):
    """What the AI returns."""

    previous_requests: list[RequestOutcome] = Field(
        description="One entry for each earlier request. Empty in a first review."
    )
    scorecard: Scorecard
    strengths: list[Text] = Field(min_length=1, max_length=5)
    weaknesses: list[Weakness] = Field(max_length=6)
    missing_information: list[Text] = Field(max_length=5)
    recommendations: list[Recommendation] = Field(max_length=5)
    revision_requests: list[RevisionRequest] = Field(max_length=3)
    verdict_summary: Text


class ScoredCheck(BaseModel):
    question: str
    rating: Rating
    reason: str


class DimensionScore(BaseModel):
    id: str
    label: str
    score: int | None = Field(description="0 to 100. None if it cannot be judged.")
    checks: list[ScoredCheck]


class CampaignReview(BaseModel):
    """What the agent returns after our code has checked quotes and scored it."""

    # Campaign quality only. It says nothing about likes, clicks or sales.
    overall_score: int
    verdict: Literal["ready", "small_fixes", "needs_work"]
    verdict_summary: str
    dimensions: list[DimensionScore]
    strengths: list[str]
    weaknesses: list[Weakness]
    missing_information: list[str]
    recommendations: list[Recommendation]
    revision_requests: list[RevisionRequest]
    previous_requests: list[RequestOutcome]
    removed_claims: int = 0


# --- The whole campaign ---


class RevisionRecord(RevisionRequest):
    """One request from the analyst, and what happened to it."""

    id: str
    raised_in_review: int
    status: Literal[
        "requested",  # Waiting for the agent.
        "applied",  # The agent changed its work, but nobody has confirmed the fix.
        "resolved",  # The analyst checked the change and is happy.
        "not_resolved",  # The analyst checked it, and the problem is still there.
        "failed",  # The agent could not make the change.
        "suggested",  # Not sent: no rounds or time left, or it was good enough.
    ]
    note: str = ""


class CampaignResult(BaseModel):
    strategy: MarketingStrategy
    analysis: CompetitorAnalysis
    post: InstagramPost
    review: CampaignReview | None
    revisions: list[RevisionRecord]
    revision_rounds: int
    score_history: list[int] = Field(description="The overall score of each review.")
    notice: str = ""


# --- Saved campaigns ---


class CampaignSummary(BaseModel):
    """What the dashboard list needs."""

    id: str
    created_at: datetime
    product_name: str
    score: int | None
    verdict: str | None


class CampaignDetails(BaseModel):
    id: str
    brief: dict[str, Any]
    campaign: dict[str, Any]
    has_image: bool
