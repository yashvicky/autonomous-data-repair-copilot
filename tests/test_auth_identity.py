from types import SimpleNamespace
from uuid import UUID

import pytest

from data_repair_copilot.api.identity import AuthRejected, verify_identity


class AuthStub:
    def __init__(self, response: object = None, error: bool = False) -> None:
        self.response = response
        self.error = error
        self.tokens: list[str] = []

    def get_user(self, jwt: str) -> object:
        self.tokens.append(jwt)
        if self.error:
            raise RuntimeError("provider error contains a secret")
        return self.response


def test_provider_verified_identity() -> None:
    user = SimpleNamespace(id="12345678-1234-4234-8234-123456789abc")
    auth = AuthStub(SimpleNamespace(user=user))
    identity = verify_identity("access-token", auth)
    assert identity.user_id == UUID("12345678-1234-4234-8234-123456789abc")
    assert auth.tokens == ["access-token"]


@pytest.mark.parametrize("token", ["", " token", "token "])
def test_missing_or_malformed_token_is_rejected_without_call(token: str) -> None:
    auth = AuthStub()
    with pytest.raises(AuthRejected, match="Authentication failed"):
        verify_identity(token, auth)
    assert auth.tokens == []


@pytest.mark.parametrize("response", [None, SimpleNamespace(user=None),
                                    SimpleNamespace(user=SimpleNamespace(id="not-a-uuid"))])
def test_provider_response_without_valid_user_fails_closed(response: object) -> None:
    with pytest.raises(AuthRejected, match="Authentication failed"):
        verify_identity("token", AuthStub(response))


def test_provider_error_does_not_expose_secret() -> None:
    with pytest.raises(AuthRejected) as exc:
        verify_identity("secret-token", AuthStub(error=True))
    assert str(exc.value) == "Authentication failed"
