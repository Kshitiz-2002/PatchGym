"""Which user has which roles."""


class UserStore:
    def __init__(self) -> None:
        self._roles: dict[str, set[str]] = {}

    def assign(self, user: str, role: str) -> None:
        self._roles.setdefault(user, set()).add(role)

    def remove(self, user: str, role: str) -> None:
        self._roles.get(user, set()).discard(role)

    def roles(self, user: str) -> set[str]:
        return set(self._roles.get(user, set()))
