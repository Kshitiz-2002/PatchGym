"""Roles, the rights given to them, and which role builds on which."""


class RoleError(Exception):
    pass


class RoleStore:
    def __init__(self) -> None:
        self._rights: dict[str, set[str]] = {}
        self._base: dict[str, str | None] = {}

    def add(self, role: str, base: str | None = None) -> None:
        if role in self._rights:
            raise RoleError(f"the role {role} exists already")
        if base is not None:
            self._check(base)
        self._rights[role] = set()
        self._base[role] = base

    def grant(self, role: str, right: str) -> None:
        self._check(role)
        self._rights[role].add(right)

    def revoke(self, role: str, right: str) -> None:
        self._check(role)
        self._rights[role].discard(right)

    def set_base(self, role: str, base: str | None) -> None:
        self._check(role)
        if base is not None and role in self.line(base):
            raise RoleError(f"{role} would build on itself")
        self._base[role] = base

    def line(self, role: str) -> list[str]:
        """The role itself, then the role it builds on, and so on."""
        self._check(role)
        result, current = [], role
        while current is not None:
            result.append(current)
            current = self._base[current]
        return result

    def all_rights(self, role: str) -> frozenset[str]:
        """Rights given to the role or to any role that it builds on."""
        return frozenset().union(*(self._rights[name] for name in self.line(role)))

    def _check(self, role: str) -> None:
        if role not in self._rights:
            raise RoleError(f"unknown role: {role}")
