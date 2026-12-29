"""Saves finished campaigns, so they can be opened again later.

On your computer this is SQLite: one file, backend/campaigns.db. Online,
DATABASE_URL points to a PostgreSQL database (Neon) instead.
"""

import os
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from sqlalchemy import JSON, Column, Engine, LargeBinary, delete, func, inspect, text
from sqlmodel import Field, Session, SQLModel, create_engine, select

from schemas.campaign import CampaignBrief, CampaignResult, CampaignSummary

BACKEND_FOLDER = Path(__file__).parent
load_dotenv(BACKEND_FOLDER / ".env")

DATABASE_URL = (
    os.getenv("DATABASE_URL", "").strip()
    or f"sqlite:///{BACKEND_FOLDER / 'campaigns.db'}"
)
IS_SQLITE = DATABASE_URL.startswith("sqlite")

LIMIT_PERIOD = timedelta(days=1)  # The daily limit counts the last 24 hours.
ONLINE_LIFETIME_HOURS = 24


def connect(url: str) -> Engine:
    if url.startswith("sqlite"):
        return create_engine(url)

    # Neon gives "postgresql://...". This also names the library that connects.
    address = url.split("://", 1)[1]
    return create_engine(
        f"postgresql+psycopg://{address}",
        # Neon sleeps when it is not used, so check that a connection still works.
        pool_pre_ping=True,
        # Needed because Neon shares its connections between many servers.
        connect_args={"prepare_threshold": None},
    )


engine = connect(DATABASE_URL)


class SavedCampaign(SQLModel, table=True):
    """One row for each campaign."""

    id: str = Field(default_factory=lambda: uuid.uuid4().hex, primary_key=True)
    # Who made it. Empty for campaigns from before owners were added: nobody
    # can open those, but they are not deleted.
    owner_id: str | None = Field(default=None, index=True)
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC), index=True
    )
    # Copied out of the result, so the list can be shown without loading it all.
    product_name: str
    score: int | None = None
    verdict: str | None = None

    brief: dict[str, Any] = Field(sa_column=Column(JSON, nullable=False))
    result: dict[str, Any] = Field(sa_column=Column(JSON, nullable=False))
    # Kept here and not in a folder: free web hosts delete files on restart.
    image: bytes | None = Field(default=None, sa_column=Column(LargeBinary))


class CampaignStart(SQLModel, table=True):
    """One row for each campaign that was started, to count them.

    Cancelled, failed and deleted campaigns count too, because they cost money.
    """

    id: str = Field(default_factory=lambda: uuid.uuid4().hex, primary_key=True)
    started_at: datetime = Field(default_factory=lambda: datetime.now(UTC), index=True)


def create_tables() -> None:
    SQLModel.metadata.create_all(engine)
    _add_owner_column()


def _add_owner_column() -> None:
    """Update a database that was made before campaigns had owners.

    create_all() makes missing tables, but never changes one that exists.
    """
    table = SavedCampaign.__tablename__
    if "owner_id" in {column["name"] for column in inspect(engine).get_columns(table)}:
        return
    # Two online servers can start together. PostgreSQL then needs this check.
    if_missing = "" if engine.dialect.name == "sqlite" else "IF NOT EXISTS "
    with engine.begin() as connection:
        connection.execute(
            text(f"ALTER TABLE {table} ADD COLUMN {if_missing}owner_id VARCHAR")
        )
        connection.execute(
            text(
                f"CREATE INDEX IF NOT EXISTS ix_{table}_owner_id "
                f"ON {table} (owner_id)"
            )
        )


def campaign_lifetime() -> timedelta | None:
    """How long a campaign is kept. None means forever, as on your computer."""
    default = 0 if IS_SQLITE else ONLINE_LIFETIME_HOURS
    hours = float(os.getenv("CAMPAIGN_LIFETIME_HOURS", "").strip() or default)
    return timedelta(hours=hours) if hours > 0 else None


def _is_current() -> list[Any]:
    """The database conditions that leave out expired campaigns."""
    lifetime = campaign_lifetime()
    if lifetime is None:
        return []
    return [SavedCampaign.created_at > datetime.now(UTC) - lifetime]


def delete_expired() -> None:
    """Permanently delete what is too old, to keep the database small.

    Vercel has no timer that is always running, so this is called when somebody
    visits. Until then _is_current() already hides expired campaigns.
    """
    now = datetime.now(UTC)
    lifetime = campaign_lifetime()
    with Session(engine) as session:
        if lifetime is not None:
            session.exec(
                delete(SavedCampaign).where(SavedCampaign.created_at <= now - lifetime)
            )
        session.exec(
            delete(CampaignStart).where(CampaignStart.started_at <= now - LIMIT_PERIOD)
        )
        session.commit()


def try_to_start(daily_limit: int) -> bool:
    """Count a new campaign. False if the last 24 hours are already full."""
    with Session(engine) as session:
        # Save first and count after, so two people cannot share the last place.
        start = CampaignStart()
        session.add(start)
        session.commit()

        a_day_ago = datetime.now(UTC) - LIMIT_PERIOD
        used = session.exec(
            select(func.count())
            .select_from(CampaignStart)
            .where(CampaignStart.started_at > a_day_ago)
        ).one()
        if used <= daily_limit:
            return True
        session.delete(start)
        session.commit()
        return False


def save_campaign(brief: CampaignBrief, result: CampaignResult, owner_id: str) -> str:
    """Save a finished campaign and return its ID."""
    campaign = SavedCampaign(
        owner_id=owner_id,
        product_name=brief.product_name,
        score=result.review.overall_score if result.review else None,
        verdict=result.review.verdict if result.review else None,
        # by_alias gives "productName", the names the React form uses.
        brief=brief.model_dump(by_alias=True),
        result=result.model_dump(),
    )
    with Session(engine) as session:
        session.add(campaign)
        session.commit()
        return campaign.id


def list_campaigns(owner_id: str, limit: int = 50) -> list[CampaignSummary]:
    """This owner's newest campaigns, without their content."""
    query = (
        select(
            SavedCampaign.id,
            SavedCampaign.created_at,
            SavedCampaign.product_name,
            SavedCampaign.score,
            SavedCampaign.verdict,
        )
        .where(SavedCampaign.owner_id == owner_id, *_is_current())
        .order_by(SavedCampaign.created_at.desc())
        .limit(limit)
    )
    lifetime = campaign_lifetime()
    with Session(engine) as session:
        return [
            CampaignSummary(
                id=row.id,
                created_at=row.created_at,
                product_name=row.product_name,
                score=row.score,
                verdict=row.verdict,
                expires_at=row.created_at + lifetime if lifetime else None,
            )
            for row in session.exec(query)
        ]


def get_campaign(campaign_id: str, owner_id: str) -> SavedCampaign | None:
    """None if it does not exist, has expired or belongs to someone else."""
    with Session(engine) as session:
        return _find_own(session, campaign_id, owner_id)


def _find_own(
    session: Session, campaign_id: str, owner_id: str
) -> SavedCampaign | None:
    return session.exec(
        select(SavedCampaign).where(
            SavedCampaign.id == campaign_id,
            SavedCampaign.owner_id == owner_id,
            *_is_current(),
        )
    ).first()


def save_image(campaign_id: str, image: bytes) -> None:
    """Does nothing if the campaign was deleted in the meantime."""
    with Session(engine) as session:
        campaign = session.get(SavedCampaign, campaign_id)
        if campaign:
            campaign.image = image
            session.add(campaign)
            session.commit()


def delete_campaign(campaign_id: str, owner_id: str) -> bool:
    """Returns False if this owner has no such campaign."""
    with Session(engine) as session:
        campaign = _find_own(session, campaign_id, owner_id)
        if not campaign:
            return False
        session.delete(campaign)
        session.commit()
        return True
