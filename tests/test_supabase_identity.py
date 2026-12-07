from uuid import UUID

import httpx
import pytest

from data_repair_copilot.api.identity import AuthRejected
from data_repair_copilot.api.supabase_identity import verify_supabase_identity

PROJECT = "https://example.supabase.co"
KEY = "sb_publishable_example"


def test_sdk_requests_user_from_auth_server(monkeypatch: pytest.MonkeyPatch) -> None:
    requests = []

    def handle(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json={
            "id": "12345678-1234-4234-8234-123456789abc",
            "app_metadata": {}, "user_metadata": {}, "aud": "authenticated",
            "created_at": "2026-01-01T00:00:00Z",
        })

    real_client = httpx.Client
    monkeypatch.setattr(
        "data_repair_copilot.api.supabase_identity.httpx.Client",
        lambda **kwargs: real_client(transport=httpx.MockTransport(handle), **kwargs),
    )
    result = verify_supabase_identity("example-access-token", PROJECT, KEY)
    assert result.user_id == UUID("12345678-1234-4234-8234-123456789abc")
    assert len(requests) == 1
    assert str(requests[0].url) == PROJECT + "/auth/v1/user"
    assert requests[0].headers["authorization"] == "Bearer example-access-token"


@pytest.mark.parametrize("url,key", [
    ("", KEY), ("http://example.supabase.co", KEY),
    ("https://attacker.example", KEY), (PROJECT, ""), (PROJECT, "sb_secret_test"),
])
def test_invalid_configuration_fails_closed(url: str, key: str) -> None:
    with pytest.raises(AuthRejected, match="Authentication failed"):
        verify_supabase_identity("token", url, key)


@pytest.mark.parametrize("status", [401, 403, 500])
def test_provider_failure_is_rejected(monkeypatch: pytest.MonkeyPatch, status: int) -> None:
    real_client = httpx.Client
    monkeypatch.setattr(
        "data_repair_copilot.api.supabase_identity.httpx.Client",
        lambda **kwargs: real_client(
            transport=httpx.MockTransport(lambda _: httpx.Response(status, json={"msg": "error"})),
            **kwargs,
        ),
    )
    with pytest.raises(AuthRejected, match="Authentication failed"):
        verify_supabase_identity("token", PROJECT, KEY)


def test_network_failure_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection failed", request=request)

    real_client = httpx.Client
    monkeypatch.setattr(
        "data_repair_copilot.api.supabase_identity.httpx.Client",
        lambda **kwargs: real_client(transport=httpx.MockTransport(fail), **kwargs),
    )
    with pytest.raises(AuthRejected, match="Authentication failed"):
        verify_supabase_identity("token", PROJECT, KEY)
