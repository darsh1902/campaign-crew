"""Agent 2: finds competitors on the web and compares the product with them."""

import json
import logging
from pathlib import Path
from urllib.parse import urlsplit

from evidence import is_quoted_from
from llm import LLMError, generate_structured, search_web
from revision import Revision, revision_data, revision_rules
from schemas.campaign import (
    CampaignBrief,
    CompetitorAnalysis,
    CompetitorFindings,
    EvidencedPoint,
    MarketingStrategy,
    WebFact,
    WebResearch,
)

logger = logging.getLogger(__name__)

PROMPT_FILE = Path(__file__).parent.parent / "prompts" / "competitor.md"

MAX_SEARCHES = 5  # Each search costs about one cent.

NO_WEB_NOTICE = (
    "Competitor analysis is limited: the web search did not return usable facts, "
    "so this uses only the details in the brief."
)
NOTHING_FOUND_NOTICE = (
    "Competitor analysis is limited: no competitor could be confirmed from the "
    "web search or the brief. Adding competitor names to the brief may help."
)


def run_competitor(
    brief: CampaignBrief,
    strategy: MarketingStrategy,
    revision: Revision | None = None,
) -> CompetitorAnalysis:
    """Search, analyse, then check. Raises LLMError if the analysis fails."""
    if revision and revision.previous.web_facts:
        # Search again only if the first search found nothing: it costs extra.
        web_facts, removed = revision.previous.web_facts, 0
    else:
        web_facts, removed = _find_web_facts(brief)

    # With nothing to analyse, asking the AI would only invite made-up answers.
    if not web_facts and not brief.competitors:
        return CompetitorAnalysis(
            status="limited", notice=NOTHING_FOUND_NOTICE, removed_claims=removed
        )

    findings = generate_structured(
        instructions=_instructions_for("Step 2: Analyse", revision_rules(revision)),
        user_input=json.dumps(
            {
                "brief": brief.model_dump(),
                "web_facts": [fact.model_dump() for fact in web_facts],
                "strategy": strategy.model_dump(),
                **revision_data(revision),
            },
            indent=2,
            ensure_ascii=False,
        ),
        output_model=CompetitorFindings,
    )

    findings, unproven = _remove_unproven_claims(findings, brief, web_facts)
    removed += unproven
    if removed:
        logger.warning("Removed %d unproven competitor facts or claims", removed)

    if not findings.competitors:
        return CompetitorAnalysis(
            status="limited",
            notice=NOTHING_FOUND_NOTICE,
            web_facts=web_facts,
            removed_claims=removed,
        )
    return CompetitorAnalysis(
        status="complete" if web_facts else "limited",
        notice="" if web_facts else NO_WEB_NOTICE,
        findings=findings,
        web_facts=web_facts,
        removed_claims=removed,
    )


def _instructions_for(step: str, extra_rules: str = "") -> str:
    """The whole prompt file, plus a last line saying which step to do."""
    prompt = PROMPT_FILE.read_text(encoding="utf-8") + extra_rules
    return f"{prompt}\nDo this step now: {step}\n"


def _find_web_facts(brief: CampaignBrief) -> tuple[list[WebFact], int]:
    """Return the facts whose links are real, and how many were removed."""
    try:
        research, visited = search_web(
            instructions=_instructions_for("Step 1: Search"),
            # The budget is private and does not help the search.
            user_input=brief.model_dump_json(exclude={"budget"}, indent=2),
            output_model=WebResearch,
            max_searches=MAX_SEARCHES,
        )
    except LLMError as error:
        # Carry on without the web. The notice tells the user what happened.
        logger.warning("Web search failed: %s", error)
        return [], 0

    visited_pages = {_page_key(url) for url in visited}
    proven = [
        fact
        for fact in research.facts
        if fact.source_url.startswith(("https://", "http://"))
        and _page_key(fact.source_url) in visited_pages
    ]
    return proven, len(research.facts) - len(proven)


def _page_key(url: str) -> str:
    """Compare pages by site and path, ignoring "www." and tracking codes."""
    try:
        parts = urlsplit(url)
    except ValueError:
        return url
    return parts.netloc.lower().removeprefix("www.") + parts.path.rstrip("/")


def _remove_unproven_claims(
    findings: CompetitorFindings, brief: CampaignBrief, web_facts: list[WebFact]
) -> tuple[CompetitorFindings, int]:
    """Return a copy with only the proven claims, and how many were removed."""
    checked = findings.model_copy(deep=True)
    whole_brief = [
        brief.product_name,
        brief.product_description,
        brief.target_audience,
        brief.objective,
        brief.budget,
        brief.competitors,
        *brief.platforms,
    ]
    removed = 0

    def keep_proven(
        points: list[EvidencedPoint], brief_texts: list[str], facts: list[WebFact]
    ) -> list[EvidencedPoint]:
        nonlocal removed
        proven = []
        for point in points:
            matches = [
                f.source_url for f in facts if is_quoted_from(point.evidence, [f.fact])
            ]
            if is_quoted_from(point.evidence, brief_texts):
                point.source_url = ""
            elif matches:
                # Our code sets the link, so the AI cannot attach a wrong one.
                if point.source_url not in matches:
                    point.source_url = matches[0]
            else:
                removed += 1
                continue
            proven.append(point)
        return proven

    # A competitor that is in neither the brief nor the web facts is removed.
    known = []
    for competitor in checked.competitors:
        own_facts = [
            f for f in web_facts if f.competitor.casefold() == competitor.name.casefold()
        ]
        if not own_facts and not is_quoted_from(competitor.name, [brief.competitors]):
            removed += 1
            continue
        competitor.strengths = keep_proven(
            competitor.strengths, [brief.competitors], own_facts
        )
        competitor.weaknesses = keep_proven(
            competitor.weaknesses, [brief.competitors], own_facts
        )
        known.append(competitor)
    checked.competitors = known

    for view in (checked.optimistic_view, checked.pessimistic_view):
        view.points = keep_proven(view.points, whole_brief, web_facts)

    checked.differentiation_opportunities = keep_proven(
        checked.differentiation_opportunities, whole_brief, web_facts
    )
    return checked, removed
