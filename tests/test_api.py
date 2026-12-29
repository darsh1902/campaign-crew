from datetime import UTC, datetime, timedelta
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError
from sqlmodel import Session

import db
from api import routes
from llm import LLMError
from main import app
from schemas.campaign import CampaignResult
from test_agents import ANALYSIS, BRIEF, STRATEGY, make_post

client = TestClient(app)


def test_health_returns_ok():
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_react_app_is_allowed_to_call_the_api():
    response = client.get("/api/health", headers={"Origin": "http://localhost:5173"})

    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_unknown_websites_are_not_allowed():
    response = client.get("/api/health", headers={"Origin": "https://example.com"})

    assert "access-control-allow-origin" not in response.headers



# --- Saved campaigns ---

RESULT = CampaignResult(
    strategy=STRATEGY,
    analysis=ANALYSIS,
    post=make_post(),
    review=None,
    revisions=[],
    revision_rounds=0,
    score_history=[],
)


@pytest.fixture
def fake_image(monkeypatch):
    image = Mock(return_value=b"jpeg data")
    monkeypatch.setattr(routes, "create_post_image", image)
    return image


def generate(monkeypatch):
    monkeypatch.setattr(routes, "run_campaign", lambda brief: iter([RESULT]))
    response = client.post(
        "/api/campaigns/generate", json=BRIEF.model_dump(by_alias=True)
    )
    return response.json()  # One event, so one line of JSON.


def test_a_finished_campaign_is_saved_and_can_be_opened(monkeypatch):
    event = generate(monkeypatch)

    saved = client.get(f"/api/campaigns/{event['id']}").json()

    assert saved["campaign"] == event["campaign"]
    assert saved["brief"]["productName"] == "Test Mug"
    assert saved["has_image"] is False


def test_a_campaign_is_still_shown_when_saving_fails(monkeypatch):
    broken = Mock(side_effect=OperationalError("insert", {}, Exception("disk full")))
    monkeypatch.setattr(db, "save_campaign", broken)

    event = generate(monkeypatch)

    assert event["type"] == "result"
    assert event["id"] is None
    assert "could not be saved" in event["campaign"]["notice"]


def test_campaigns_are_listed_newest_first():
    first, second = db.save_campaign(BRIEF, RESULT), db.save_campaign(BRIEF, RESULT)

    listed = client.get("/api/campaigns").json()

    assert [item["id"] for item in listed] == [second, first]
    assert listed[0]["product_name"] == "Test Mug"
    assert listed[0]["created_at"].endswith("Z")
    assert "result" not in listed[0]


def test_deleting_a_campaign():
    url = f"/api/campaigns/{db.save_campaign(BRIEF, RESULT)}"

    assert client.delete(url).status_code == 204
    assert client.get(url).status_code == 404
    assert client.delete(url).status_code == 404


def test_an_image_is_only_paid_for_once(fake_image):
    url = f"/api/campaigns/{db.save_campaign(BRIEF, RESULT)}/image"
    assert client.get(url).status_code == 404

    first, second, saved = client.post(url), client.post(url), client.get(url)

    assert first.content == second.content == saved.content == b"jpeg data"
    assert saved.headers["content-type"] == "image/jpeg"
    fake_image.assert_called_once_with("A desk")


def test_image_errors_are_explained_and_can_be_retried(fake_image):
    url = f"/api/campaigns/{db.save_campaign(BRIEF, RESULT)}/image"
    fake_image.side_effect = [LLMError("The safety check blocked it."), b"jpeg data"]

    failed = client.post(url)

    assert failed.status_code == 502
    assert failed.json() == {"detail": "The safety check blocked it."}
    assert client.post(url).status_code == 200


def test_no_image_is_made_for_an_unknown_campaign(fake_image):
    assert client.post("/api/campaigns/unknown/image").status_code == 404
    fake_image.assert_not_called()


# --- Password ---

PRIVATE_ROUTES = [
    ("GET", "/api/session"),
    ("POST", "/api/campaigns/generate"),
    ("GET", "/api/campaigns"),
    ("GET", "/api/campaigns/1"),
    ("DELETE", "/api/campaigns/1"),
    ("GET", "/api/campaigns/1/image"),
    ("POST", "/api/campaigns/1/image"),
]


@pytest.mark.parametrize(("method", "path"), PRIVATE_ROUTES)
@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer wrong"}])
def test_every_private_route_needs_the_password(monkeypatch, method, path, headers):
    monkeypatch.setenv("APP_PASSWORD", "correct horse")

    assert client.request(method, path, headers=headers).status_code == 401


def test_no_route_was_forgotten_in_the_password_test():
    paths = {
        (method.upper(), path.replace("{campaign_id}", "1"))
        for path, methods in app.openapi()["paths"].items()
        for method in methods
    }

    assert paths == {*PRIVATE_ROUTES, ("GET", "/api/health")}


def test_the_right_password_is_accepted(monkeypatch):
    monkeypatch.setenv("APP_PASSWORD", "grün & 100%")
    headers = {"Authorization": "Bearer gr%C3%BCn%20%26%20100%25"}

    assert client.get("/api/session", headers=headers).status_code == 204
    assert client.get("/api/health").status_code == 200


def test_the_app_is_locked_online_without_a_password(monkeypatch):
    monkeypatch.setenv("VERCEL", "1")

    assert client.get("/api/campaigns").status_code == 503


def test_the_app_is_locked_with_an_online_database_and_no_password(monkeypatch):
    monkeypatch.setattr(db, "IS_SQLITE", False)

    assert client.get("/api/campaigns").status_code == 503


# --- Daily limit ---


def test_the_daily_limit_stops_new_campaigns(monkeypatch):
    monkeypatch.setenv("DAILY_CAMPAIGN_LIMIT", "2")
    generate(monkeypatch)
    campaign_id = generate(monkeypatch)["id"]
    client.delete(f"/api/campaigns/{campaign_id}")  # Deleting frees no place.

    refused = [generate(monkeypatch) for _ in range(2)]

    assert all("limit of 2 campaigns" in answer["detail"] for answer in refused)


def test_starts_from_yesterday_do_not_count(monkeypatch):
    monkeypatch.setenv("DAILY_CAMPAIGN_LIMIT", "1")
    yesterday = datetime.now(UTC) - timedelta(hours=25)
    with Session(db.engine) as session:
        session.add(db.CampaignStart(started_at=yesterday))
        session.commit()

    assert generate(monkeypatch)["type"] == "result"


@pytest.mark.parametrize("scheme", ["postgres", "postgresql"])
def test_a_neon_address_uses_the_postgres_library(scheme):
    engine = db.connect(f"{scheme}://user:pass@host.neon.tech/name?sslmode=require")

    assert engine.url.drivername == "postgresql+psycopg"
    assert engine.url.query["sslmode"] == "require"
