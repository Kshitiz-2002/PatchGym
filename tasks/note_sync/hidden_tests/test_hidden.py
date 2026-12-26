from itertools import count

import pytest

from notes.server import Server
from notes.store import NoteStore
from notes.sync import SyncClient


class Setup:
    def __init__(self):
        ticks = count(1)
        self.server = Server()
        self.phone = NoteStore(lambda: next(ticks))
        self.laptop = NoteStore(lambda: next(ticks))
        self.clients = [
            SyncClient(self.phone, self.server),
            SyncClient(self.laptop, self.server),
        ]

    def sync(self, rounds=1):
        for _ in range(rounds):
            for client in self.clients:
                client.sync()


@pytest.fixture
def setup():
    return Setup()


def ids(store):
    return [note.id for note in store.notes()]


def test_a_delete_reaches_the_other_device(setup):
    setup.phone.write("a", "milk")
    setup.phone.write("b", "bread")
    setup.sync()
    setup.phone.delete("a")
    setup.sync()
    assert ids(setup.phone) == ids(setup.laptop) == ["b"]


def test_a_deleted_note_stays_deleted(setup):
    setup.phone.write("a", "milk")
    setup.sync(2)
    setup.laptop.delete("a")
    setup.sync(3)
    assert ids(setup.phone) == ids(setup.laptop) == []


def test_a_device_that_joins_later_does_not_see_deleted_notes(setup):
    setup.phone.write("a", "milk")
    setup.sync()
    setup.phone.delete("a")
    setup.sync()
    tablet = NoteStore(lambda: 1000)
    SyncClient(tablet, setup.server).sync()
    assert ids(tablet) == []


def test_a_later_edit_wins_over_an_earlier_delete(setup):
    setup.phone.write("a", "milk")
    setup.sync()
    setup.phone.delete("a")
    setup.laptop.write("a", "oat milk")
    setup.sync(2)
    assert setup.phone.read("a") == setup.laptop.read("a") == "oat milk"


def test_a_later_delete_wins_over_an_earlier_edit(setup):
    setup.phone.write("a", "milk")
    setup.sync()
    setup.laptop.write("a", "oat milk")
    setup.phone.delete("a")
    setup.sync(2)
    assert ids(setup.phone) == ids(setup.laptop) == []


def test_edits_still_sync(setup):
    setup.phone.write("a", "milk")
    setup.sync()
    setup.laptop.write("a", "oat milk")
    setup.sync(2)
    assert setup.phone.read("a") == "oat milk"
