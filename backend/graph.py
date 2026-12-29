"""Connects the four agents with LangGraph.

First run:  strategist -> competitor -> content creator -> analyst
Revisions:  the analyst can send work back, twice at most. The run restarts at
            the earliest agent it named, and then the analyst looks again.
"""

import logging
import time
from collections.abc import Callable, Iterator
from typing import Any

from langgraph.config import get_stream_writer
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel

from agents.competitor import run_competitor
from agents.content_creator import run_content_creator
from agents.marketing_analyst import run_marketing_analyst
from agents.strategist import run_strategist
from llm import LLMError, deadline
from revision import Revision
from schemas.campaign import (
    AgentId,
    CampaignBrief,
    CampaignResult,
    CompetitorAnalysis,
    RevisionRecord,
)
from state import CampaignState

logger = logging.getLogger(__name__)

MAX_REVISION_ROUNDS = 2

# Vercel stops a request after 300 seconds, which would lose the campaign.
# Finishing earlier leaves time to save it.
MAX_SECONDS = 270
SECONDS_FOR_A_ROUND = 120  # Do not start a revision round with less time left.

RESEARCH_FAILED = (
    "Competitor analysis is limited: the research step failed, so the campaign "
    "was made without it."
)
REVIEW_FAILED = "The campaign was created, but the review failed: {error}"
SECOND_REVIEW_FAILED = (
    "The last changes could not be checked, so the scores and verdict describe "
    "the version before them."
)


# --- One function per agent ---


def strategist(state: CampaignState) -> CampaignState:
    _begin("strategist", state)
    brief = state["brief"]
    if state["round"] == 0:
        return {"strategy": run_strategist(brief)}
    return _revise(
        state, "strategist", "strategy", lambda rev: run_strategist(brief, revision=rev)
    )


def competitor(state: CampaignState) -> CampaignState:
    _begin("competitor", state)
    brief, strategy = state["brief"], state["strategy"]
    if state["round"] == 0:
        try:
            return {"analysis": run_competitor(brief, strategy)}
        except LLMError as error:
            # The campaign is still useful without this, so carry on.
            logger.warning("Continuing without competitor research: %s", error)
            return {
                "analysis": CompetitorAnalysis(status="limited", notice=RESEARCH_FAILED)
            }
    return _revise(
        state,
        "competitor",
        "analysis",
        lambda rev: run_competitor(brief, strategy, revision=rev),
    )


def content_creator(state: CampaignState) -> CampaignState:
    if state["round"] == 0:
        _begin("content_creator", state)
        return {
            "post": run_content_creator(
                state["brief"], state["strategy"], state["analysis"]
            )
        }
    if not state["changed"] and not _waiting(state, "content_creator"):
        return {}  # The earlier revisions failed, so there is nothing to update.

    _begin("content_creator", state)
    return _revise(
        state,
        "content_creator",
        "post",
        lambda rev: run_content_creator(
            state["brief"], state["strategy"], state["analysis"], revision=rev
        ),
    )


def analyst(state: CampaignState) -> CampaignState:
    _begin("analyst", state)
    to_check = [item for item in state["revisions"] if item.status == "applied"]
    try:
        review = run_marketing_analyst(
            state["brief"],
            state["strategy"],
            state["analysis"],
            state["post"],
            previous_requests=to_check,
        )
    except LLMError as error:
        # Keep the finished campaign, and be honest about the missing review.
        logger.warning("The review failed: %s", error)
        if state["review"]:
            return {"notice": SECOND_REVIEW_FAILED}
        return {"notice": REVIEW_FAILED.format(error=error)}

    outcomes = {item.request_id: item for item in review.previous_requests}
    revisions = []
    for record in state["revisions"]:
        outcome = outcomes.get(record.id) if record.status == "applied" else None
        if outcome:
            status = "resolved" if outcome.resolved else "not_resolved"
            record = record.model_copy(update={"status": status, "note": outcome.note})
        revisions.append(record)

    score_history = [*state["score_history"], review.overall_score]
    another_round = (
        bool(review.revision_requests)
        and review.verdict != "ready"
        and state["round"] < MAX_REVISION_ROUNDS
        and state["deadline"] - time.monotonic() > SECONDS_FOR_A_ROUND
    )
    for number, request in enumerate(review.revision_requests, start=1):
        revisions.append(
            RevisionRecord(
                **request.model_dump(),
                id=f"R{len(score_history)}-{number}",
                raised_in_review=len(score_history),
                status="requested" if another_round else "suggested",
            )
        )

    return {
        "review": review,
        "revisions": revisions,
        "score_history": score_history,
        "round": state["round"] + another_round,
        "changed": False,
    }


# --- Helpers ---


def _begin(agent: str, state: CampaignState) -> None:
    """Tell the website which agent has started, and set its deadline."""
    deadline.set(state["deadline"])
    logger.info("Round %d: %s", state["round"], agent)
    get_stream_writer()({"agent": agent, "round": state["round"]})


def _waiting(state: CampaignState, agent: AgentId) -> list[RevisionRecord]:
    """The requests this agent still has to handle."""
    return [
        item
        for item in state["revisions"]
        if item.status == "requested" and item.target_agent == agent
    ]


def _revise(
    state: CampaignState,
    agent: AgentId,
    key: str,
    run: Callable[[Revision], BaseModel],
) -> CampaignState:
    """Let one agent improve its work. If that fails, keep the earlier version."""
    requests = _waiting(state, agent)
    try:
        update: dict[str, Any] = {
            key: run(Revision(previous=state[key], requests=requests)),
            "changed": True,
        }
        result = {"status": "applied"}
    except LLMError as error:
        logger.warning("The %s could not revise its work: %s", agent, error)
        update = {}
        result = {"status": "failed", "note": str(error)}

    handled = {item.id for item in requests}
    update["revisions"] = [
        item.model_copy(update=result) if item.id in handled else item
        for item in state["revisions"]
    ]
    return update


# --- Which agent goes next ---


def _after_strategist(state: CampaignState) -> str:
    if state["round"] == 0 or _waiting(state, "competitor"):
        return "competitor"
    return "content_creator"


def _after_content_creator(state: CampaignState) -> str:
    # Reviewing the same work again would only waste money.
    return "analyst" if state["round"] == 0 or state["changed"] else END


def _after_analyst(state: CampaignState) -> str:
    for agent in ("strategist", "competitor", "content_creator"):
        if _waiting(state, agent):
            return agent
    return END


def _build_graph():
    builder = StateGraph(CampaignState)
    for node in (strategist, competitor, content_creator, analyst):
        builder.add_node(node.__name__, node)

    builder.add_edge(START, "strategist")
    builder.add_conditional_edges(
        "strategist", _after_strategist, ["competitor", "content_creator"]
    )
    builder.add_edge("competitor", "content_creator")
    builder.add_conditional_edges(
        "content_creator", _after_content_creator, ["analyst", END]
    )
    builder.add_conditional_edges(
        "analyst", _after_analyst, ["strategist", "competitor", "content_creator", END]
    )
    return builder.compile()


GRAPH = _build_graph()


def run_campaign(brief: CampaignBrief) -> Iterator[dict[str, Any] | CampaignResult]:
    """Yield {"agent", "round"} as each agent starts, then the CampaignResult.

    Raises LLMError if the strategy or the captions cannot be made.
    """
    state: CampaignState = {
        "brief": brief,
        "review": None,
        "deadline": time.monotonic() + MAX_SECONDS,
        "round": 0,
        "revisions": [],
        "changed": False,
        "score_history": [],
        "notice": "",
    }
    for kind, data in GRAPH.stream(state, stream_mode=["custom", "values"]):
        if kind == "custom":
            yield data
        else:
            state = data

    yield CampaignResult(
        strategy=state["strategy"],
        analysis=state["analysis"],
        post=state["post"],
        review=state["review"],
        revisions=state["revisions"],
        revision_rounds=state["round"],
        score_history=state["score_history"],
        notice=state["notice"],
    )
