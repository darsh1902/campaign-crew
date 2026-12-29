"""API routes. Each function here answers one URL."""

import json
import logging
import os
from collections.abc import Iterator
from typing import Any, Literal

from fastapi import APIRouter, HTTPException, Response
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.exc import SQLAlchemyError

import db
from agents.content_creator import create_post_image
from api.visitor import VisitorId, owner_of, remember
from graph import run_campaign
from llm import LLMError
from schemas.campaign import (
    CampaignBrief,
    CampaignDetails,
    CampaignResult,
    CampaignSummary,
)

logger = logging.getLogger(__name__)

# The live site is open to everyone, and every campaign costs money.
DEFAULT_DAILY_LIMIT = 10 if db.IS_SQLITE else 5

router = APIRouter(prefix="/api")

NOT_FOUND = "This campaign no longer exists."
NOT_SAVED = (
    "This campaign could not be saved, so copy what you need before you leave "
    "this page."
)


class HealthResponse(BaseModel):
    status: Literal["ok"]


@router.get("/health")
def get_health() -> HealthResponse:
    """Tell the caller that the backend is running."""
    return HealthResponse(status="ok")


@router.post("/campaigns/generate")
def generate_campaign(brief: CampaignBrief, visitor_id: VisitorId) -> StreamingResponse:
    """Run the four agents. Sends one line of JSON each time something happens.

    {"type": "progress", "agent": "strategist", "round": 0}
    {"type": "result", "id": "...", "campaign": {...}}
    {"type": "error", "message": "..."}

    Round 0 is the first run. Rounds 1 and 2 are revisions.
    """
    _clean_up()
    limit = int(os.getenv("DAILY_CAMPAIGN_LIMIT", "").strip() or DEFAULT_DAILY_LIMIT)
    if not db.try_to_start(limit):
        raise HTTPException(
            status_code=429,
            detail=f"The limit of {limit} campaigns in 24 hours has been reached. "
            "Please try again later.",
        )
    response = StreamingResponse(
        _events(brief, owner_of(visitor_id)), media_type="application/x-ndjson"
    )
    remember(response, visitor_id)
    return response


def _clean_up() -> None:
    """Failing to delete old campaigns must not stop the visitor."""
    try:
        db.delete_expired()
    except SQLAlchemyError:
        logger.exception("Expired campaigns could not be deleted")


def _events(brief: CampaignBrief, owner_id: str) -> Iterator[str]:
    # The reply has already started, so errors are sent as a line too.
    try:
        for update in run_campaign(brief):
            if isinstance(update, CampaignResult):
                campaign_id = _save(brief, update, owner_id)
                yield _line(
                    type="result", id=campaign_id, campaign=update.model_dump()
                )
            else:
                yield _line(type="progress", **update)
    except LLMError as error:
        yield _line(type="error", message=str(error))
    except Exception:
        logger.exception("The campaign run stopped unexpectedly")
        yield _line(type="error", message="Something went wrong. Please try again.")


def _save(brief: CampaignBrief, result: CampaignResult, owner_id: str) -> str | None:
    """A database problem must not hide a campaign that is already paid for."""
    try:
        return db.save_campaign(brief, result, owner_id)
    except SQLAlchemyError:
        logger.exception("The campaign could not be saved")
        result.notice = f"{result.notice} {NOT_SAVED}".strip()
        return None


def _line(**event: Any) -> str:
    return json.dumps(event, ensure_ascii=False) + "\n"


@router.get("/campaigns")
def list_campaigns(response: Response, visitor_id: VisitorId) -> list[CampaignSummary]:
    """This visitor's saved campaigns, newest first."""
    _clean_up()
    remember(response, visitor_id)
    response.headers["Cache-Control"] = "private, no-store"
    return db.list_campaigns(owner_of(visitor_id))


@router.get("/campaigns/{campaign_id}")
def open_campaign(
    campaign_id: str, response: Response, visitor_id: VisitorId
) -> CampaignDetails:
    response.headers["Cache-Control"] = "private, no-store"
    saved = _find(campaign_id, visitor_id)
    return CampaignDetails(
        id=saved.id,
        brief=saved.brief,
        campaign=saved.result,
        has_image=saved.image is not None,
    )


@router.delete("/campaigns/{campaign_id}", status_code=204)
def delete_campaign(campaign_id: str, visitor_id: VisitorId) -> None:
    """Delete a campaign and its image. This cannot be undone."""
    # The public demo keeps everything, so a wrong click cannot lose work.
    if not db.IS_SQLITE:
        raise HTTPException(
            status_code=403, detail="Campaigns cannot be deleted on the live site."
        )
    if not db.delete_campaign(campaign_id, owner_of(visitor_id)):
        raise HTTPException(status_code=404, detail=NOT_FOUND)


@router.get("/campaigns/{campaign_id}/image", response_class=Response)
def get_image(campaign_id: str, visitor_id: VisitorId) -> Response:
    saved = _find(campaign_id, visitor_id)
    if saved.image is None:
        raise HTTPException(status_code=404, detail="This campaign has no image yet.")
    return Response(
        content=saved.image,
        media_type="image/jpeg",
        headers={"Cache-Control": "private, no-store"},
    )


@router.post("/campaigns/{campaign_id}/image", response_class=Response)
def create_image(campaign_id: str, visitor_id: VisitorId) -> Response:
    """Draw and save the image. If there already is one, return it for free."""
    saved = _find(campaign_id, visitor_id)
    image = saved.image
    if image is None:
        try:
            image = create_post_image(saved.result["post"]["image_description"])
        except LLMError as error:
            raise HTTPException(status_code=502, detail=str(error)) from error
        db.save_image(campaign_id, image)
    return Response(content=image, media_type="image/jpeg")


def _find(campaign_id: str, visitor_id: str) -> db.SavedCampaign:
    # Someone else's campaign gets the same answer as one that does not exist.
    saved = db.get_campaign(campaign_id, owner_of(visitor_id))
    if not saved:
        raise HTTPException(status_code=404, detail=NOT_FOUND)
    return saved
