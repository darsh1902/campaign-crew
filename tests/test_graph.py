"""The workflow and the analyst, with fake agents, so these tests are free."""

import json
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

import graph
from agents import competitor, content_creator, marketing_analyst, strategist
from llm import LLMError, deadline
from main import app
from revision import Revision
from schemas.campaign import (
    CampaignResult,
    CompetitorAnalysis,
    ReviewFindings,
    RevisionRecord,
    Scorecard,
)
from test_agents import ANALYSIS, BRIEF, STRATEGY, make_findings, make_post, make_research


def make_scorecard(rating="met", **changes):
    """Every answer gets `rating`, except {"dimension": {"check": "rating"}}."""
    card = {}
    for name, field in Scorecard.model_fields.items():
        card[name] = {
            check: {
                "rating": changes.get(name, {}).get(check, rating),
                "reason": "Reason",
            }
            for check in field.annotation.model_fields
        }
    return card


def make_review_answer(rating="met", requests=(), outcomes=(), weaknesses=(), **changes):
    return ReviewFindings.model_validate(
        {
            "previous_requests": [
                {"request_id": id, "resolved": resolved, "note": "Note"}
                for id, resolved in outcomes
            ],
            "scorecard": make_scorecard(rating, **changes),
            "strengths": ["Strength"],
            "weaknesses": list(weaknesses),
            "missing_information": [],
            "revision_requests": [
                {"target_agent": agent, "reason": "Weak", "instruction": "Fix it"}
                for agent in requests
            ],
            "verdict_summary": "Summary",
        }
    )


@pytest.fixture
def fake_reviewer(monkeypatch):
    reviewer = Mock(return_value=make_review_answer())
    monkeypatch.setattr(marketing_analyst, "generate_structured", reviewer)
    return reviewer


def review():
    return marketing_analyst.run_marketing_analyst(
        BRIEF, STRATEGY, ANALYSIS, make_post()
    )


# --- Scoring and checking ---


def test_analyst_sees_the_whole_campaign(fake_reviewer):
    review()

    sent = json.loads(fake_reviewer.call_args.kwargs["user_input"])
    assert sent["brief"]["objective"] == "Launch awareness"
    assert sent["strategy"]["brand_positioning"] == "Positioning"
    assert sent["competitor_analysis"]["findings"]["competitors"]
    assert sent["post"]["captions"][0]["hook"] == "Hook"
    assert sent["previous_requests"] == []


def test_scores_are_calculated_from_the_answers(fake_reviewer):
    fake_reviewer.return_value = make_review_answer(
        content_quality={"hooks": "not_met", "variety": "partly_met"}
    )

    result = review()

    scores = {item.id: item.score for item in result.dimensions}
    assert scores["content_quality"] == 62  # (100 + 0 + 50 + 100) / 4
    assert scores["strategy_alignment"] == 100
    assert result.overall_score == 92
    assert "supported by the brief?" in result.dimensions[3].checks[0].question


def test_what_cannot_be_judged_does_not_change_the_score(fake_reviewer):
    unknown = dict.fromkeys(
        ["research", "opportunity_used", "specific", "believable"], "cannot_judge"
    )
    fake_reviewer.return_value = make_review_answer(
        competitor_differentiation=unknown, channel_suitability={"practical": "cannot_judge"}
    )

    result = review()

    assert result.dimensions[2].score is None
    assert result.dimensions[4].score == 100
    assert result.overall_score == 100


def test_a_review_that_judges_nothing_is_an_error(fake_reviewer):
    fake_reviewer.return_value = make_review_answer("cannot_judge")

    with pytest.raises(LLMError, match="could not review"):
        review()


@pytest.mark.parametrize(
    ("rating", "severity", "verdict"),
    [
        ("met", "medium", "ready"),
        ("met", "high", "small_fixes"),
        ("partly_met", "low", "needs_work"),
    ],
)
def test_verdict_follows_the_score_and_serious_problems(
    fake_reviewer, rating, severity, verdict
):
    weakness = {
        "problem": "Problem",
        "fix": "Fix",
        "quote": "Hook",
        "severity": severity,
    }
    fake_reviewer.return_value = make_review_answer(rating, weaknesses=[weakness])

    assert review().verdict == verdict


def test_weaknesses_with_made_up_quotes_are_removed(fake_reviewer):
    fake_reviewer.return_value = make_review_answer(
        weaknesses=[
            {"problem": problem, "fix": "Fix", "quote": quote, "severity": severity}
            for problem, quote, severity in [
                ("Invented", "never written", "high"),
                ("Real", "Short version", "low"),
                ("Missing", "", "low"),
            ]
        ]
    )

    result = review()

    assert [item.problem for item in result.weaknesses] == ["Real", "Missing"]
    assert result.removed_claims == 1
    assert result.verdict == "ready"


@pytest.mark.parametrize(
    ("field", "limit"),
    [("strengths", 2), ("weaknesses", 3), ("missing_information", 1)],
)
def test_a_review_must_stay_short_enough_for_one_card(field, limit):
    data = make_review_answer().model_dump()
    weakness = {"problem": "P", "fix": "F", "quote": "", "severity": "low"}
    item = weakness if field == "weaknesses" else "Text"

    ReviewFindings.model_validate({**data, field: [item] * limit})
    with pytest.raises(ValidationError):
        ReviewFindings.model_validate({**data, field: [item] * (limit + 1)})


# --- Revising each agent's work ---

REQUEST = RevisionRecord(
    id="R1-1",
    raised_in_review=1,
    status="requested",
    target_agent="strategist",
    reason="Too vague",
    instruction="Be specific",
)


def assert_revision_was_sent(call, previous_text):
    assert "# This is a revision" in call.kwargs["instructions"]
    sent = json.loads(call.kwargs["user_input"])["revision"]
    assert sent["requests"] == [{"reason": "Too vague", "instruction": "Be specific"}]
    assert previous_text in json.dumps(sent["previous_version"])


def test_strategist_and_content_creator_receive_feedback(monkeypatch):
    fake_strategy = Mock(return_value=STRATEGY)
    fake_writer = Mock(return_value=make_post())
    monkeypatch.setattr(strategist, "generate_structured", fake_strategy)
    monkeypatch.setattr(content_creator, "generate_structured", fake_writer)

    strategist.run_strategist(BRIEF, Revision(STRATEGY, [REQUEST]))
    content_creator.run_content_creator(
        BRIEF, STRATEGY, ANALYSIS, revision=Revision(make_post(), [REQUEST])
    )

    assert_revision_was_sent(fake_strategy.call_args, "Positioning")
    assert_revision_was_sent(fake_writer.call_args, "Hook")


@pytest.mark.parametrize("has_facts", [True, False])
def test_competitor_revision_only_searches_again_without_facts(monkeypatch, has_facts):
    search = Mock(return_value=(make_research(), {"https://webrival.com/pricing"}))
    analyse = Mock(return_value=make_findings())
    monkeypatch.setattr(competitor, "search_web", search)
    monkeypatch.setattr(competitor, "generate_structured", analyse)
    facts = make_research().facts if has_facts else []
    previous = CompetitorAnalysis(status="limited", notice="Earlier", web_facts=facts)

    competitor.run_competitor(BRIEF, STRATEGY, Revision(previous, [REQUEST]))

    assert search.called is not has_facts
    assert_revision_was_sent(analyse.call_args, "Earlier")
    last_line = analyse.call_args.kwargs["instructions"].strip().splitlines()[-1]
    assert last_line == "Do this step now: Step 2: Analyse"


# --- The workflow ---


@pytest.fixture
def crew(monkeypatch, fake_reviewer):
    """Fake agents. Only the analyst's scoring and the workflow are real."""
    agents = Mock()
    agents.strategist.return_value = STRATEGY
    agents.competitor.return_value = ANALYSIS
    agents.content_creator.return_value = make_post()
    agents.reviewer = fake_reviewer
    monkeypatch.setattr(graph, "run_strategist", agents.strategist)
    monkeypatch.setattr(graph, "run_competitor", agents.competitor)
    monkeypatch.setattr(graph, "run_content_creator", agents.content_creator)
    return agents


def run():
    """Returns the agents in the order they ran, and the result."""
    *progress, result = graph.run_campaign(BRIEF)
    assert isinstance(result, CampaignResult)
    return [f"{item['round']}:{item['agent']}" for item in progress], result


FIRST_RUN = ["0:strategist", "0:competitor", "0:content_creator", "0:analyst"]


def test_a_good_campaign_runs_once(crew):
    # Even if the analyst asks for changes, a ready campaign is not sent back.
    crew.reviewer.return_value = make_review_answer(requests=["content_creator"])

    order, result = run()

    assert order == FIRST_RUN
    assert result.revision_rounds == 0
    assert result.score_history == [100]
    assert [item.status for item in result.revisions] == ["suggested"]


@pytest.mark.parametrize(
    ("target", "expected"),
    [
        ("content_creator", ["content_creator", "analyst"]),
        ("competitor", ["competitor", "content_creator", "analyst"]),
        ("strategist", ["strategist", "content_creator", "analyst"]),
    ],
)
def test_work_is_sent_back_to_the_right_agent(crew, target, expected):
    crew.reviewer.side_effect = [
        make_review_answer("partly_met", requests=[target]),
        make_review_answer("met", outcomes=[("R1-1", True)]),
    ]

    order, result = run()

    assert order == FIRST_RUN + [f"1:{agent}" for agent in expected]
    assert result.score_history == [50, 100]
    assert result.review.verdict == "ready"
    assert [(r.id, r.status, r.note) for r in result.revisions] == [
        ("R1-1", "resolved", "Note")
    ]


def test_there_are_never_more_than_two_revision_rounds(crew):
    crew.reviewer.side_effect = [
        make_review_answer("not_met", requests=["content_creator"]),
        make_review_answer(
            "not_met", requests=["content_creator"], outcomes=[("R1-1", False)]
        ),
        make_review_answer(
            "not_met", requests=["content_creator"], outcomes=[("R2-1", True)]
        ),
    ]

    _, result = run()

    assert crew.reviewer.call_count == 3
    assert result.revision_rounds == 2
    assert [(r.id, r.status) for r in result.revisions] == [
        ("R1-1", "not_resolved"),
        ("R2-1", "resolved"),
        ("R3-1", "suggested"),
    ]


def test_no_revision_starts_when_time_is_short(crew, monkeypatch):
    monkeypatch.setattr(graph, "MAX_SECONDS", graph.SECONDS_FOR_A_ROUND - 1)
    crew.reviewer.return_value = make_review_answer(
        "partly_met", requests=["content_creator"]
    )

    order, result = run()

    assert order == FIRST_RUN
    assert result.revisions[0].status == "suggested"


def test_agents_know_the_deadline(crew):
    seen = []
    crew.strategist.side_effect = lambda brief: seen.append(deadline.get()) or STRATEGY

    run()

    assert seen[0] is not None


def test_a_failed_revision_keeps_the_earlier_work(crew):
    crew.reviewer.return_value = make_review_answer(
        "partly_met", requests=["content_creator"]
    )
    crew.content_creator.side_effect = [make_post(), LLMError("Too slow")]

    _, result = run()

    assert result.post == make_post()
    assert crew.reviewer.call_count == 1  # Nothing changed, so no second review.
    assert result.revisions[0].status == "failed"
    assert result.revisions[0].note == "Too slow"


def test_a_failed_strategy_revision_does_not_rewrite_the_post(crew):
    crew.reviewer.return_value = make_review_answer("partly_met", requests=["strategist"])
    crew.strategist.side_effect = [STRATEGY, LLMError("failed")]

    run()

    assert crew.content_creator.call_count == 1


def test_campaign_is_kept_when_the_review_fails(crew):
    crew.reviewer.side_effect = LLMError("No credit")

    _, result = run()

    assert result.post == make_post()
    assert result.review is None
    assert "No credit" in result.notice


def test_a_failed_second_review_is_explained(crew):
    crew.reviewer.side_effect = [
        make_review_answer("partly_met", requests=["content_creator"]),
        LLMError("failed"),
    ]

    _, result = run()

    assert result.review.overall_score == 50
    assert result.revisions[0].status == "applied"
    assert "version before" in result.notice


def test_failed_research_does_not_stop_the_campaign(crew):
    crew.competitor.side_effect = LLMError("failed")

    _, result = run()

    assert result.analysis.status == "limited"
    assert result.post == make_post()


# --- The API ---

FORM = {
    "productName": "Test Mug",
    "productDescription": "A ceramic mug that keeps coffee warm.",
    "targetAudience": "Office workers",
    "objective": "Launch awareness",
}


def generate(form=FORM):
    response = TestClient(app).post("/api/campaigns/generate", json=form)
    return response, [json.loads(line) for line in response.text.splitlines()]


def test_api_sends_progress_and_then_the_result(crew):
    _, events = generate()

    assert [event["type"] for event in events] == ["progress"] * 4 + ["result"]
    assert events[0] == {"type": "progress", "agent": "strategist", "round": 0}
    assert events[-1]["campaign"]["review"]["overall_score"] == 100


def test_api_rejects_a_bad_brief_without_running_any_agent(crew):
    response, _ = generate({**FORM, "productName": ""})

    assert response.status_code == 422
    crew.strategist.assert_not_called()


@pytest.mark.parametrize(
    ("error", "message"),
    [(LLMError("No credit"), "No credit"), (RuntimeError("secret"), "went wrong")],
)
def test_api_reports_errors_safely(crew, error, message):
    crew.strategist.side_effect = error

    _, events = generate()

    assert events[-1]["type"] == "error"
    assert message in events[-1]["message"]
    assert "secret" not in events[-1]["message"]
