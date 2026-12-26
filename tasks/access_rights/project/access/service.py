"""The interface that the rest of the application uses."""

from access.cache import RightsCache
from access.roles import RoleStore
from access.users import UserStore


class AccessService:
    def __init__(self) -> None:
        self._roles = RoleStore()
        self._users = UserStore()
        self._cache = RightsCache(self._roles.all_rights)

    def add_role(self, role: str, base: str | None = None) -> None:
        self._roles.add(role, base)

    def grant(self, role: str, right: str) -> None:
        self._roles.grant(role, right)
        self._cache.forget(role)

    def revoke(self, role: str, right: str) -> None:
        self._roles.revoke(role, right)
        self._cache.forget(role)

    def set_base(self, role: str, base: str | None) -> None:
        self._roles.set_base(role, base)
        self._cache.forget(role)

    def assign(self, user: str, role: str) -> None:
        self._roles.line(role)  # raises for unknown roles
        self._users.assign(user, role)

    def unassign(self, user: str, role: str) -> None:
        self._users.remove(user, role)

    def allowed(self, user: str, right: str) -> bool:
        return any(right in self._cache.rights(role) for role in self._users.roles(user))

    def loads(self) -> int:
        """How often rights had to be put together, for the monitoring page."""
        return self._cache.loads
