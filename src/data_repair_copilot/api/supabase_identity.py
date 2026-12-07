"""Request-scoped Supabase identity lookup; not connected to API routes."""

import re

import httpx
from supabase import create_client
from supabase.client import ClientOptions

from data_repair_copilot.api.identity import AuthRejected, Identity, verify_identity

_PROJECT_URL = re.compile(r"https://[a-z0-9-]+\.supabase\.co/?\Z")


def verify_supabase_identity(token: str, project_url: str, publishable_key: str) -> Identity:
    """Validate an access token with the configured Supabase Auth server.

    Only cloud project URLs and publishable keys are supported. This helper is
    intentionally not wired into the local prototype or used for authorization.
    """
    if (
        not isinstance(project_url, str)
        or not _PROJECT_URL.fullmatch(project_url)
        or not isinstance(publishable_key, str)
        or not re.fullmatch(r"sb_publishable_[A-Za-z0-9_-]+", publishable_key)
    ):
        raise AuthRejected("Authentication failed")
    try:
        with httpx.Client(timeout=10.0, trust_env=False) as http:
            client = create_client(
                project_url,
                publishable_key,
                options=ClientOptions(
                    auto_refresh_token=False, persist_session=False, httpx_client=http
                ),
            )
            return verify_identity(token, client.auth)
    except Exception:
        raise AuthRejected("Authentication failed") from None
