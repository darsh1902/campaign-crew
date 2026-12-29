"""Protects the app with one shared password, because every campaign costs money."""

import logging
import os
import secrets
from typing import Annotated
from urllib.parse import unquote

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

import db

logger = logging.getLogger(__name__)

read_password = HTTPBearer(auto_error=False)


def check_password(
    sent: Annotated[HTTPAuthorizationCredentials | None, Depends(read_password)],
) -> None:
    """Runs before every private route. Stops the request if the password is wrong."""
    password = os.getenv("APP_PASSWORD", "").strip()
    if not password:
        # On your own computer a password is optional. Online it never is, so a
        # forgotten setting locks the app and does not leave it open to everyone.
        if os.getenv("VERCEL") or not db.IS_SQLITE:
            logger.error("APP_PASSWORD is not set, so every request is refused")
            raise HTTPException(503, "The app is locked: APP_PASSWORD is not set.")
        return

    # The website encodes the password, so that it can hold any character.
    # compare_digest always takes the same time, so timing gives nothing away.
    if not sent or not secrets.compare_digest(
        unquote(sent.credentials).encode(), password.encode()
    ):
        raise HTTPException(401, "That password is not right.")
