import pytest
from sqlalchemy.pool import StaticPool
from sqlmodel import create_engine

import db


@pytest.fixture(autouse=True)
def test_database(monkeypatch):
    """Every test gets its own empty database in memory, never the real one."""
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    monkeypatch.setattr(db, "engine", engine)
    # Settings in your own .env must not change the tests.
    for name in ("APP_PASSWORD", "DAILY_CAMPAIGN_LIMIT", "VERCEL"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(db, "IS_SQLITE", True)
    db.create_tables()
