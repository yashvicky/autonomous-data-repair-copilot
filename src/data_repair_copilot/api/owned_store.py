"""Isolated in-memory ownership primitive, not wired into the prototype API."""

from threading import Lock
from uuid import UUID, uuid4

from data_repair_copilot.api.identity import Identity


class ResourceUnavailable(Exception):
    """Resource does not exist or is not owned by the caller."""


class OwnedStore:
    """Store immutable bytes with an immutable owner, for synthetic testing only.

    Callers must pass an identity verified at the authentication boundary.
    This class does not authenticate users or provide durable storage.
    """

    def __init__(self) -> None:
        self._resources: dict[UUID, tuple[UUID, bytes]] = {}
        self._lock = Lock()

    def create(self, identity: Identity, data: bytes) -> UUID:
        if not isinstance(identity, Identity) or not isinstance(data, bytes):
            raise ValueError("Invalid resource")
        resource_id = uuid4()
        with self._lock:
            if resource_id in self._resources:
                raise ResourceUnavailable("Resource unavailable")
            self._resources[resource_id] = (identity.user_id, data)
        return resource_id

    def read(self, identity: Identity, resource_id: UUID) -> bytes:
        with self._lock:
            return self._owned(identity, resource_id)[1]

    def update(self, identity: Identity, resource_id: UUID, data: bytes) -> None:
        if not isinstance(data, bytes):
            raise ValueError("Invalid resource")
        with self._lock:
            owner_id, _ = self._owned(identity, resource_id)
            self._resources[resource_id] = (owner_id, data)

    def _owned(self, identity: Identity, resource_id: UUID) -> tuple[UUID, bytes]:
        entry = self._resources.get(resource_id)
        if not isinstance(identity, Identity) or entry is None or entry[0] != identity.user_id:
            raise ResourceUnavailable("Resource unavailable")
        return entry
