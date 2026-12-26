import pytest

from access import AccessService
from access.roles import RoleError


@pytest.fixture
def service():
    service = AccessService()
    service.add_role("reader")
    service.add_role("editor", base="reader")
    service.grant("reader", "read")
    service.grant("editor", "write")
    service.assign("rita", "reader")
    service.assign("ed", "editor")
    return service


def test_roles_build_on_each_other(service):
    assert service.allowed("ed", "read") and service.allowed("ed", "write")
    assert service.allowed("rita", "read") and not service.allowed("rita", "write")


def test_revoke(service):
    assert service.allowed("rita", "read")
    service.revoke("reader", "read")
    assert not service.allowed("rita", "read")


def test_unassign(service):
    service.unassign("ed", "editor")
    assert not service.allowed("ed", "write")


def test_rights_are_put_together_once(service):
    for _ in range(5):
        service.allowed("ed", "write")
    assert service.loads() == 1


def test_circles_and_unknown_roles(service):
    with pytest.raises(RoleError):
        service.set_base("reader", "editor")
    with pytest.raises(RoleError):
        service.assign("rita", "boss")
