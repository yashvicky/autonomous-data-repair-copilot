from uuid import UUID, uuid4

from fastapi.testclient import TestClient

from data_repair_copilot.api.app import create_app, create_supabase_app
from data_repair_copilot.api.identity import Identity

ALICE = UUID("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa")
BOB = UUID("bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb")


def verifier(token: str) -> Identity:
    users = {"alice": ALICE, "bob": BOB}
    return Identity(users[token])


def test_authenticated_routes_enforce_ownership_and_audit_identity() -> None:
    client = TestClient(create_app(verifier), base_url="http://localhost", client=("127.0.0.1", 1))
    alice = {"authorization": "Bearer alice"}
    bob = {"authorization": "Bearer bob"}
    assert client.post("/uploads", content=b"id\n1\n").status_code == 401
    assert (
        client.get(f"/uploads/{uuid4()}/profile", headers={"authorization": "Bearer "}).status_code
        == 401
    )
    assert (
        client.get(
            f"/uploads/{uuid4()}/profile", headers={"authorization": "Bearer wrong"}
        ).status_code
        == 401
    )
    created = client.post(
        "/uploads", content=b"id,value\n001,bad\n", headers={**alice, "content-type": "text/csv"}
    )
    assert created.status_code == 201
    upload = created.json()["upload_id"]
    assert client.get(f"/uploads/{upload}/profile", headers=alice).status_code == 200
    assert client.get(f"/uploads/{upload}/profile", headers=bob).status_code == 404
    assert client.post(f"/analyses/{upload}", headers=bob).status_code == 404
    proposal = {"proposals": [{"row_index": 0, "column": "value", "proposed_value": "fixed"}]}
    assert client.post(f"/uploads/{upload}/previews", headers=bob, json=proposal).status_code == 404
    review = client.post(f"/uploads/{upload}/previews", headers=alice, json=proposal)
    assert review.status_code == 201
    review_id = review.json()["review_id"]
    decision = {
        "decisions": [{"change_index": 0, "action": "approve"}],
        "metadata": {"0": {"reason": "test", "approver": "forged", "confidence": None}},
    }
    assert (
        client.post(f"/reviews/{review_id}/decisions", headers=bob, json=decision).status_code
        == 404
    )
    assert client.get(f"/reviews/{review_id}/audit", headers=bob).status_code == 404
    assert client.get(f"/reviews/{review_id}/export", headers=bob).status_code == 404
    assert (
        client.post(f"/reviews/{review_id}/decisions", headers=alice, json=decision).status_code
        == 200
    )
    audit = client.get(f"/reviews/{review_id}/audit", headers=alice)
    assert audit.json()["entries"][0]["approver"] == str(ALICE)
    assert client.get(f"/reviews/{review_id}/export", headers=alice).status_code == 200


def test_auth_mode_keeps_local_guard() -> None:
    client = TestClient(create_app(verifier), base_url="http://localhost", client=("192.0.2.1", 1))
    assert client.get("/", headers={"authorization": "Bearer alice"}).status_code == 403


def test_supabase_factory_connects_verifier(monkeypatch) -> None:
    calls = []

    def fake_verify(token, url, key):
        calls.append((token, url, key))
        return Identity(ALICE)

    monkeypatch.setattr("data_repair_copilot.api.app.verify_supabase_identity", fake_verify)
    app = create_supabase_app("https://example.supabase.co", "sb_publishable_test")
    client = TestClient(app, base_url="http://localhost", client=("127.0.0.1", 1))
    response = client.get(f"/uploads/{uuid4()}/profile", headers={"authorization": "Bearer token"})
    assert response.status_code == 404
    assert calls == [("token", "https://example.supabase.co", "sb_publishable_test")]
