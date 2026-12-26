import pytest

from access import AccessService


@pytest.fixture
def service():
    """Three roles that build on each other. Everybody has already used the system."""
    service = AccessService()
    service.add_role("reader")
    service.add_role("editor", base="reader")
    service.add_role("admin", base="editor")
    service.add_role("guest")
    service.grant("reader", "export")
    service.grant("guest", "look")
    for user, role in [("rita", "reader"), ("ed", "editor"), ("ada", "admin"), ("gus", "guest")]:
        service.assign(user, role)
        service.allowed(user, "export")
    return service


def who_can(service, right):
    return [user for user in ("rita", "ed", "ada", "gus") if service.allowed(user, right)]


def test_revoke_reaches_all_roles_that_build_on_it(service):
    assert who_can(service, "export") == ["rita", "ed", "ada"]
    service.revoke("reader", "export")
    assert who_can(service, "export") == []


def test_grant_reaches_all_roles_that_build_on_it(service):
    service.grant("reader", "print")
    assert who_can(service, "print") == ["rita", "ed", "ada"]


def test_changing_the_base_reaches_roles_further_up(service):
    service.set_base("editor", "guest")
    assert who_can(service, "export") == ["rita"]
    assert who_can(service, "look") == ["ed", "ada", "gus"]


def test_a_right_given_directly_is_kept(service):
    service.grant("editor", "export")
    service.revoke("reader", "export")
    assert who_can(service, "export") == ["ed", "ada"]


def test_rights_do_not_move_down(service):
    service.grant("admin", "delete")
    assert who_can(service, "delete") == ["ada"]


def test_repeated_questions_are_still_cheap(service):
    who_can(service, "export")
    before = service.loads()
    for _ in range(10):
        who_can(service, "export")
    assert service.loads() == before
