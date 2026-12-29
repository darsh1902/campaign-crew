"""Recognises a returning browser, so people only see their own campaigns.

There are no accounts. Each browser gets a long random ID in a cookie, and that
ID works like a key: whoever has it can open the campaigns made with it.
"""

import hashlib
import re
import secrets
from typing import Annotated

from fastapi import Cookie, Depends, Response

import db

COOKIE_NAME = "visitor_id"
COOKIE_SECONDS = 365 * 24 * 60 * 60  # One year, renewed at every visit.
VALID_ID = re.compile(r"[A-Za-z0-9_-]{43}")  # What token_urlsafe(32) makes.


def _read_visitor_id(
    cookie: Annotated[str | None, Cookie(alias=COOKIE_NAME)] = None,
) -> str:
    """The ID in the browser's cookie, or a new one."""
    if cookie and VALID_ID.fullmatch(cookie):
        return cookie
    return secrets.token_urlsafe(32)


VisitorId = Annotated[str, Depends(_read_visitor_id)]


def remember(response: Response, visitor_id: str) -> None:
    """Ask the browser to keep the ID and send it with every request."""
    response.set_cookie(
        COOKIE_NAME,
        visitor_id,
        max_age=COOKIE_SECONDS,
        httponly=True,  # Scripts on the page cannot read it.
        samesite="lax",  # Other websites cannot use it to change anything.
        secure=not db.IS_SQLITE,  # Online it is only sent over HTTPS.
    )


def owner_of(visitor_id: str) -> str:
    """What the database stores. The real ID cannot be worked out from it."""
    return hashlib.sha256(visitor_id.encode()).hexdigest()
