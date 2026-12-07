"""Standalone identity adapter; it does not authorize or protect API routes."""

from dataclasses import dataclass
from typing import Protocol
from uuid import UUID


class AuthRejected(Exception):
    """No trustworthy identity could be established."""


class UserLookup(Protocol):
    def get_user(self, jwt: str) -> object: ...


@dataclass(frozen=True)
class Identity:
    user_id: UUID


def verify_identity(token: str, auth: UserLookup) -> Identity:
    """Ask the provider to validate a token; never trust its unverified claims.

    Pass a request-isolated Supabase Auth client configured for the intended
    project. Failures return no provider details or token to the caller.
    """
    if not isinstance(token, str) or not token or token != token.strip():
        raise AuthRejected("Authentication failed")
    try:
        response = auth.get_user(token)
        user = getattr(response, "user", None)
        user_id = getattr(user, "id", None)
        if not isinstance(user_id, str):
            raise ValueError("Missing user identifier")
        return Identity(user_id=UUID(user_id))
    except Exception:
        raise AuthRejected("Authentication failed") from None
