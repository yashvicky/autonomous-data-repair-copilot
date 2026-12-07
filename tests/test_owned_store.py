from concurrent.futures import ThreadPoolExecutor
from uuid import UUID, uuid4

import pytest

from data_repair_copilot.api.identity import Identity
from data_repair_copilot.api.owned_store import OwnedStore, ResourceUnavailable


def test_owner_can_create_read_and_update_without_sharing() -> None:
    owner, other = Identity(uuid4()), Identity(uuid4())
    store = OwnedStore()
    resource = store.create(owner, b"original")
    assert store.read(owner, resource) == b"original"
    with pytest.raises(ResourceUnavailable, match="Resource unavailable"):
        store.read(other, resource)
    with pytest.raises(ResourceUnavailable, match="Resource unavailable"):
        store.update(other, resource, b"tampered")
    assert store.read(owner, resource) == b"original"
    store.update(owner, resource, b"changed")
    assert store.read(owner, resource) == b"changed"
    with pytest.raises(ResourceUnavailable):
        store.read(other, resource)


def test_unknown_and_unowned_resources_are_indistinguishable() -> None:
    store = OwnedStore()
    owner, other = Identity(uuid4()), Identity(uuid4())
    resource = store.create(owner, b"data")
    errors = []
    for resource_id in (resource, uuid4()):
        with pytest.raises(ResourceUnavailable) as error:
            store.read(other, resource_id)
        errors.append(str(error.value))
    assert errors == ["Resource unavailable", "Resource unavailable"]


def test_duplicate_id_does_not_overwrite_owner(monkeypatch: pytest.MonkeyPatch) -> None:
    fixed = UUID("12345678-1234-4234-8234-123456789abc")
    monkeypatch.setattr("data_repair_copilot.api.owned_store.uuid4", lambda: fixed)
    owner, other = Identity(uuid4()), Identity(uuid4())
    store = OwnedStore()
    store.create(owner, b"original")
    with pytest.raises(ResourceUnavailable):
        store.create(other, b"tampered")
    assert store.read(owner, fixed) == b"original"


def test_concurrent_cross_user_updates_do_not_change_data() -> None:
    owner, other = Identity(uuid4()), Identity(uuid4())
    store = OwnedStore()
    resource = store.create(owner, b"original")

    def attempt() -> None:
        with pytest.raises(ResourceUnavailable):
            store.update(other, resource, b"tampered")

    with ThreadPoolExecutor(max_workers=8) as executor:
        list(executor.map(lambda _: attempt(), range(100)))
    assert store.read(owner, resource) == b"original"
