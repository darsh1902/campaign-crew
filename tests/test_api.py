from datetime import UTC, datetime, timedelta
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import OperationalError
from sqlmodel import Session, select

import db
from api import routes
from api.visitor import COOKIE_NAME, owner_of
from llm import LLMError
from main import app
from schemas.campaign import CampaignResult
from test_agents import ANALYSIS, BRIEF, STRATEGY, make_post

ME, STRANGER = "m" * 43, "s" * 43
client = TestClient(app, cookies={COOKIE_NAME: ME})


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
    first = db.save_campaign(BRIEF, RESULT, owner_of(ME))
    second = db.save_campaign(BRIEF, RESULT, owner_of(ME))

    listed = client.get("/api/campaigns").json()

    assert [item["id"] for item in listed] == [second, first]
    assert listed[0]["product_name"] == "Test Mug"
    assert listed[0]["created_at"].endswith("Z")
    assert "result" not in listed[0]


def test_deleting_a_campaign():
    url = f"/api/campaigns/{db.save_campaign(BRIEF, RESULT, owner_of(ME))}"

    assert client.delete(url).status_code == 204
    assert client.get(url).status_code == 404
    assert client.delete(url).status_code == 404


def test_an_image_is_only_paid_for_once(fake_image):
    url = f"/api/campaigns/{db.save_campaign(BRIEF, RESULT, owner_of(ME))}/image"
    assert client.get(url).status_code == 404

    first, second, saved = client.post(url), client.post(url), client.get(url)

    assert first.content == second.content == saved.content == b"jpeg data"
    assert saved.headers["content-type"] == "image/jpeg"
    fake_image.assert_called_once_with("A desk")


def test_image_errors_are_explained_and_can_be_retried(fake_image):
    url = f"/api/campaigns/{db.save_campaign(BRIEF, RESULT, owner_of(ME))}/image"
    fake_image.side_effect = [LLMError("The safety check blocked it."), b"jpeg data"]

    failed = client.post(url)

    assert failed.status_code == 502
    assert failed.json() == {"detail": "The safety check blocked it."}
    assert client.post(url).status_code == 200


def test_no_image_is_made_for_an_unknown_campaign(fake_image):
    assert client.post("/api/campaigns/unknown/image").status_code == 404
    fake_image.assert_not_called()


def test_nothing_can_be_deleted_online(monkeypatch):
    monkeypatch.setattr(db, "IS_SQLITE", False)
    url = f"/api/campaigns/{db.save_campaign(BRIEF, RESULT, owner_of(ME))}"

    assert client.delete(url).status_code == 403
    assert client.get(url).status_code == 200


# --- Every visitor has their own campaigns ---


def test_a_stranger_cannot_reach_my_campaign(fake_image):
    campaign_id = db.save_campaign(BRIEF, RESULT, owner_of(ME))
    db.save_image(campaign_id, b"my image")
    url = f"/api/campaigns/{campaign_id}"
    stranger = TestClient(app, cookies={COOKIE_NAME: STRANGER})

    assert stranger.get("/api/campaigns").json() == []
    for answer in (
        stranger.get(url),
        stranger.get(f"{url}/image"),
        stranger.post(f"{url}/image"),
        stranger.delete(url),
    ):
        assert answer.status_code == 404
        assert answer.json() == {"detail": routes.NOT_FOUND}
    fake_image.assert_not_called()

    assert [item["id"] for item in client.get("/api/campaigns").json()] == [campaign_id]
    assert client.get(f"{url}/image").content == b"my image"


@pytest.mark.parametrize("starts_with_list", [True, False])
def test_a_new_browser_gets_an_id_and_finds_its_campaign_again(
    monkeypatch, starts_with_list
):
    monkeypatch.setattr(routes, "run_campaign", lambda brief: iter([RESULT]))
    browser, other = TestClient(app), TestClient(app)
    if starts_with_list:
        assert browser.get("/api/campaigns").json() == []

    event = browser.post(
        "/api/campaigns/generate", json=BRIEF.model_dump(by_alias=True)
    ).json()

    assert [c["id"] for c in browser.get("/api/campaigns").json()] == [event["id"]]
    assert other.get("/api/campaigns").json() == []
    assert browser.cookies[COOKIE_NAME] != other.cookies[COOKIE_NAME]


@pytest.mark.parametrize("bad_id", ["", "short", "x" * 500])
def test_an_id_we_did_not_make_is_replaced(bad_id):
    answer = TestClient(app).get(
        "/api/campaigns", headers={"Cookie": f"{COOKIE_NAME}={bad_id}"}
    )

    assert len(answer.cookies[COOKIE_NAME]) == 43


@pytest.mark.parametrize("is_online", [True, False])
def test_the_cookie_is_protected(monkeypatch, is_online):
    monkeypatch.setattr(db, "IS_SQLITE", not is_online)

    cookie = TestClient(app).get("/api/campaigns").headers["set-cookie"]

    assert "HttpOnly" in cookie
    assert "SameSite=lax" in cookie
    assert ("Secure" in cookie) is is_online


def test_the_database_does_not_store_the_id_itself():
    campaign_id = db.save_campaign(BRIEF, RESULT, owner_of(ME))

    assert db.get_campaign(campaign_id, owner_of(ME)).owner_id != ME


def test_an_older_database_gets_the_owner_column():
    campaign_id = db.save_campaign(BRIEF, RESULT, owner_of(ME))
    with db.engine.begin() as connection:
        connection.execute(text("DROP INDEX ix_savedcampaign_owner_id"))
        connection.execute(text("ALTER TABLE savedcampaign DROP COLUMN owner_id"))

    db.create_tables()
    db.create_tables()  # Starting again must change nothing.

    # The old campaign has no owner: kept, but hidden from everyone.
    with Session(db.engine) as session:
        assert session.get(db.SavedCampaign, campaign_id).owner_id is None
    assert client.get("/api/campaigns").json() == []
    assert client.get(f"/api/campaigns/{campaign_id}").status_code == 404


# --- Old campaigns are deleted ---


def save_aged(hours):
    """Save a campaign that was finished this many hours ago."""
    campaign_id = db.save_campaign(BRIEF, RESULT, owner_of(ME))
    with Session(db.engine) as session:
        campaign = session.get(db.SavedCampaign, campaign_id)
        campaign.created_at = datetime.now(UTC) - timedelta(hours=hours)
        session.add(campaign)
        session.commit()
    return campaign_id


def is_stored(campaign_id):
    with Session(db.engine) as session:
        return session.get(db.SavedCampaign, campaign_id) is not None


def test_campaigns_expire_after_24_hours_online(monkeypatch, fake_image):
    monkeypatch.setattr(db, "IS_SQLITE", False)
    visitor = TestClient(app, "https://testserver", cookies={COOKIE_NAME: ME})
    fresh, expired = save_aged(23.9), save_aged(24.1)
    url = f"/api/campaigns/{expired}"

    # Hidden straight away, even before anything is deleted.
    assert is_stored(expired)
    assert visitor.get(url).status_code == 404
    assert visitor.post(f"{url}/image").status_code == 404
    fake_image.assert_not_called()

    # Loading the dashboard deletes it for good.
    listed = visitor.get("/api/campaigns").json()
    assert [item["id"] for item in listed] == [fresh]
    assert not is_stored(expired)
    lifetime = datetime.fromisoformat(listed[0]["expires_at"]) - datetime.fromisoformat(
        listed[0]["created_at"]
    )
    assert lifetime == timedelta(hours=24)


def test_starting_a_campaign_also_deletes_expired_ones(monkeypatch):
    monkeypatch.setenv("CAMPAIGN_LIFETIME_HOURS", "1")
    expired = save_aged(2)

    generate(monkeypatch)

    assert not is_stored(expired)


@pytest.mark.parametrize("hours", [None, "0", "-5"])
def test_campaigns_on_your_computer_are_kept(monkeypatch, hours):
    if hours:
        monkeypatch.setenv("CAMPAIGN_LIFETIME_HOURS", hours)
    old = save_aged(24 * 365)

    listed = client.get("/api/campaigns").json()

    assert [item["id"] for item in listed] == [old]
    assert listed[0]["expires_at"] is None


def test_a_failed_clean_up_does_not_stop_the_visitor(monkeypatch):
    broken = Mock(side_effect=OperationalError("delete", {}, Exception("locked")))
    monkeypatch.setattr(db, "delete_expired", broken)
    campaign_id = db.save_campaign(BRIEF, RESULT, owner_of(ME))

    assert client.get("/api/campaigns").json()[0]["id"] == campaign_id


def test_clean_up_keeps_the_starts_the_daily_limit_needs():
    now = datetime.now(UTC)
    with Session(db.engine) as session:
        for hours in (23, 25):
            session.add(db.CampaignStart(started_at=now - timedelta(hours=hours)))
        session.commit()

    db.delete_expired()

    with Session(db.engine) as session:
        assert len(session.exec(select(db.CampaignStart)).all()) == 1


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
