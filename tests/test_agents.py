"""These tests replace the AI call with a fake one, so they are free."""

import json
from unittest.mock import Mock

import pytest
from pydantic import ValidationError

from agents import competitor, content_creator, strategist
from llm import LLMError
from schemas.campaign import (
    CampaignBrief,
    CompetitorAnalysis,
    CompetitorFindings,
    InstagramPost,
    MarketingStrategy,
    WebResearch,
)

BRIEF = CampaignBrief(
    product_name="Test Mug",
    product_description="A ceramic mug that keeps coffee warm.",
    target_audience="Office workers",
    objective="Launch awareness",
    competitors="RivalCup costs $40",
    platforms=["LinkedIn"],
)

STRATEGY = MarketingStrategy.model_validate(
    {
        "campaign_objective": "Objective",
        "audience_analysis": {"summary": "Summary"},
        "unique_value_proposition": "Value",
        "brand_positioning": "Positioning",
        "key_messages": ["One", "Two", "Three"],
        "recommended_channels": [{"channel": "LinkedIn", "reason": "Reason"}],
        "marketing_strategy": {"steps": ["1", "2", "3"]},
    }
)


def test_strategist_sends_the_brief_and_returns_the_strategy(monkeypatch):
    fake_ai = Mock(return_value=STRATEGY)
    monkeypatch.setattr(strategist, "generate_structured", fake_ai)

    assert strategist.run_strategist(BRIEF) == STRATEGY

    sent = fake_ai.call_args.kwargs
    assert "Chief Marketing Strategist" in sent["instructions"]
    assert "Test Mug" in sent["user_input"]
    assert "LinkedIn" in sent["user_input"]
    assert sent["output_model"] is MarketingStrategy


@pytest.mark.parametrize(
    "too_long",
    [
        {"key_messages": ["1", "2", "3", "4"]},
        {"marketing_strategy": {"steps": ["1", "2", "3", "4"]}},
        {"recommended_channels": [{"channel": "X", "reason": "Reason"}] * 4},
    ],
)
def test_a_strategy_must_stay_short_enough_for_one_card(too_long):
    with pytest.raises(ValidationError):
        MarketingStrategy.model_validate({**STRATEGY.model_dump(), **too_long})


def test_strategist_does_not_see_competitor_details(monkeypatch):
    fake_ai = Mock(return_value=STRATEGY)
    monkeypatch.setattr(strategist, "generate_structured", fake_ai)

    strategist.run_strategist(BRIEF)

    assert "RivalCup" not in fake_ai.call_args.kwargs["user_input"]


def test_strategist_does_not_hide_ai_errors(monkeypatch):
    monkeypatch.setattr(
        strategist, "generate_structured", Mock(side_effect=LLMError("failed"))
    )

    with pytest.raises(LLMError):
        strategist.run_strategist(BRIEF)


# --- Competitor Researcher ---

PAGE = "https://webrival.com/pricing"


def make_research(url=PAGE):
    return WebResearch.model_validate(
        {
            "facts": [
                {
                    "competitor": "WebRival",
                    "fact": "WebRival mugs cost $55.",
                    "source_url": url,
                }
            ]
        }
    )


def make_findings(name="RivalCup", quote="costs $40", url=""):
    ours = [{"point": "Point", "evidence": "coffee warm", "source_url": ""}]
    rival = [{"point": "Point", "evidence": quote, "source_url": url}]
    return CompetitorFindings.model_validate(
        {
            "competitors": [
                {
                    "name": name,
                    "summary": "Summary",
                    "strengths": [],
                    "weaknesses": rival,
                }
            ],
            "balanced_takeaway": "Takeaway",
            "differentiation_opportunities": ours,
            "information_gaps": [],
        }
    )


@pytest.fixture
def fake_web(monkeypatch):
    """A web search that finds nothing, unless the test changes it."""
    search = Mock(return_value=(WebResearch(facts=[]), set()))
    monkeypatch.setattr(competitor, "search_web", search)
    return search


@pytest.fixture
def fake_analysis(monkeypatch):
    analysis = Mock(return_value=make_findings())
    monkeypatch.setattr(competitor, "generate_structured", analysis)
    return analysis


def without_competitors():
    return CampaignBrief(**{**BRIEF.model_dump(), "competitors": ""})


def test_web_facts_are_used_when_the_user_names_no_competitor(fake_web, fake_analysis):
    fake_web.return_value = (make_research(), {PAGE})
    fake_analysis.return_value = make_findings("WebRival", "cost $55", "https://wrong.com")

    result = competitor.run_competitor(without_competitors(), STRATEGY)

    assert result.status == "complete"
    assert result.removed_claims == 0
    # The code replaces the AI's wrong link with the real one.
    assert result.findings.competitors[0].weaknesses[0].source_url == PAGE
    assert "WebRival mugs cost $55." in fake_analysis.call_args.kwargs["user_input"]
    assert fake_web.call_args.kwargs["max_searches"] == 5


@pytest.mark.parametrize(
    "url", [PAGE + "?utm_source=openai", "https://www.webrival.com/pricing/"]
)
def test_small_link_differences_are_accepted(fake_web, fake_analysis, url):
    fake_web.return_value = (make_research(url), {PAGE})

    assert len(competitor.run_competitor(BRIEF, STRATEGY).web_facts) == 1


@pytest.mark.parametrize(
    "url", ["https://invented.com", "https://webrival.com/other", "javascript:alert(1)"]
)
def test_facts_with_links_the_search_never_visited_are_removed(
    fake_web, fake_analysis, url
):
    fake_web.return_value = (make_research(url), {PAGE})

    result = competitor.run_competitor(without_competitors(), STRATEGY)

    assert result.status == "limited"
    assert result.web_facts == []
    assert result.removed_claims == 1
    fake_analysis.assert_not_called()


def test_empty_search_falls_back_to_the_brief(fake_web, fake_analysis):
    result = competitor.run_competitor(BRIEF, STRATEGY)

    assert result.status == "limited"
    assert "only the details in the brief" in result.notice
    assert result.findings == make_findings()


def test_failed_search_falls_back_to_the_brief(fake_web, fake_analysis):
    fake_web.side_effect = LLMError("failed")

    result = competitor.run_competitor(BRIEF, STRATEGY)

    assert result.status == "limited"
    assert result.findings is not None


def test_nothing_to_analyse_means_no_analysis_call(fake_web, fake_analysis):
    result = competitor.run_competitor(without_competitors(), STRATEGY)

    assert result.status == "limited"
    assert result.findings is None
    fake_analysis.assert_not_called()


def test_claims_with_made_up_quotes_are_removed(fake_web, fake_analysis):
    findings = make_findings(quote="has 2 million customers")
    made_up = findings.competitors[0].weaknesses[0]
    findings.differentiation_opportunities.append(made_up)
    fake_analysis.return_value = findings

    result = competitor.run_competitor(BRIEF, STRATEGY)

    assert result.removed_claims == 2
    assert result.findings.competitors[0].weaknesses == []
    assert len(result.findings.differentiation_opportunities) == 1


@pytest.mark.parametrize(
    ("field", "limit"),
    [("competitors", 3), ("differentiation_opportunities", 2), ("information_gaps", 1)],
)
def test_an_analysis_must_stay_short_enough_for_one_card(field, limit):
    data = make_findings().model_dump()
    item = "Gap" if field == "information_gaps" else data[field][0]

    CompetitorFindings.model_validate({**data, field: [item] * limit})
    with pytest.raises(ValidationError):
        CompetitorFindings.model_validate({**data, field: [item] * (limit + 1)})


@pytest.mark.parametrize("quote", ["coffee warm", "cost $55"])
def test_facts_about_someone_else_do_not_count(fake_web, fake_analysis, quote):
    # Real quotes, but about our product or WebRival, not about RivalCup.
    fake_web.return_value = (make_research(), {PAGE})
    fake_analysis.return_value = make_findings("RivalCup", quote)

    result = competitor.run_competitor(BRIEF, STRATEGY)

    assert result.findings.competitors[0].weaknesses == []


def test_unknown_competitor_is_removed(fake_web, fake_analysis):
    fake_analysis.return_value = make_findings(name="FamousBrand")

    result = competitor.run_competitor(BRIEF, STRATEGY)

    assert result.status == "limited"
    assert result.findings is None
    assert result.removed_claims >= 1


def test_budget_is_not_sent_to_the_web_search(fake_web, fake_analysis):
    brief = CampaignBrief(**{**BRIEF.model_dump(), "budget": "$9,999"})

    competitor.run_competitor(brief, STRATEGY)

    assert "$9,999" not in fake_web.call_args.kwargs["user_input"]


def test_competitor_does_not_hide_analysis_errors(fake_web, fake_analysis):
    fake_analysis.side_effect = LLMError("failed")

    with pytest.raises(LLMError):
        competitor.run_competitor(BRIEF, STRATEGY)


def test_one_prompt_file_is_used_for_both_steps(fake_web, fake_analysis):
    competitor.run_competitor(BRIEF, STRATEGY)

    prompt = competitor.PROMPT_FILE.read_text(encoding="utf-8")
    for call, step in [
        (fake_web, "Step 1: Search"),
        (fake_analysis, "Step 2: Analyse"),
    ]:
        instructions = call.call_args.kwargs["instructions"]
        assert instructions.startswith(prompt)
        assert instructions.strip().endswith(f"Do this step now: {step}")
        assert f"# {step}" in prompt


# --- Content Creator ---

ANALYSIS = CompetitorAnalysis(status="complete", findings=make_findings())


def make_post(captions=3, **changes):
    caption = {
        "angle": "Angle",
        "hook": "Hook",
        "body": "Body",
        "call_to_action": "Follow us",
        "hashtags": ["#one", "#two", "#three"],
        "x_post": "Short version",
        **changes,
    }
    return InstagramPost.model_validate(
        {"image_description": "A desk", "captions": [caption] * captions}
    )


@pytest.fixture
def fake_writer(monkeypatch):
    writer = Mock(return_value=make_post())
    monkeypatch.setattr(content_creator, "generate_structured", writer)
    return writer


def test_content_creator_makes_one_call_with_what_it_needs(fake_writer):
    result = content_creator.run_content_creator(
        BRIEF, STRATEGY, ANALYSIS, "  student discount  "
    )

    assert result == make_post()
    fake_writer.assert_called_once()
    sent = json.loads(fake_writer.call_args.kwargs["user_input"])
    assert sent["brief"]["product_name"] == "Test Mug"
    assert sent["strategy"]["brand_positioning"] == "Positioning"
    assert sent["opportunities"] == ["Point"]
    assert sent["competitor_names"] == ["RivalCup"]
    assert sent["user_request"] == "student discount"


def test_content_creator_does_not_see_budget_or_competitor_details(fake_writer):
    brief = CampaignBrief(**{**BRIEF.model_dump(), "budget": "$9,999"})

    content_creator.run_content_creator(brief, STRATEGY, ANALYSIS)

    sent = fake_writer.call_args.kwargs["user_input"]
    assert "$9,999" not in sent
    assert "costs $40" not in sent


def test_content_creator_works_without_competitor_findings(fake_writer):
    analysis = CompetitorAnalysis(status="limited")

    assert content_creator.run_content_creator(BRIEF, STRATEGY, analysis) == make_post()


@pytest.mark.parametrize(
    ("x_post", "is_kept"),
    [("a" * 280, True), ("a" * 281, False), ("☕" * 140, True), ("☕" * 141, False)],
)
def test_x_versions_over_the_limit_are_removed(fake_writer, x_post, is_kept):
    fake_writer.return_value = make_post(x_post=x_post)

    result = content_creator.run_content_creator(BRIEF, STRATEGY, ANALYSIS)

    assert result.captions[0].x_post == (x_post if is_kept else "")
    assert result.captions[0].hook == "Hook"


def test_hashtags_are_cleaned(fake_writer):
    fake_writer.return_value = make_post(hashtags=["coffee", "#train life", "##mug"])

    result = content_creator.run_content_creator(BRIEF, STRATEGY, ANALYSIS)

    assert result.captions[0].hashtags == ["#coffee", "#trainlife", "#mug"]


@pytest.mark.parametrize("captions", [2, 4])
def test_a_post_needs_exactly_three_captions(captions):
    with pytest.raises(ValidationError):
        make_post(captions=captions)


def test_content_creator_does_not_hide_ai_errors(fake_writer):
    fake_writer.side_effect = LLMError("failed")

    with pytest.raises(LLMError):
        content_creator.run_content_creator(BRIEF, STRATEGY, ANALYSIS)


def test_post_image_always_forbids_text_and_logos(monkeypatch):
    fake_image = Mock(return_value=b"jpeg")
    monkeypatch.setattr(content_creator, "generate_image", fake_image)

    assert content_creator.create_post_image("A quiet desk") == b"jpeg"

    sent = fake_image.call_args.kwargs
    assert "A quiet desk" in sent["prompt"]
    assert "Do not include any text" in sent["prompt"]
    assert sent["size"] == "1024x1280"
    assert sent["quality"] == "medium"
