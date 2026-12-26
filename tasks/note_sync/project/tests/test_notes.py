from itertools import count

import pytest

from notes.server import Server
from notes.store import NoteStore
from notes.sync import SyncClient


@pytest.fixture
def devices():
    ticks = count(1)
    server = Server()
    phone, laptop = NoteStore(lambda: next(ticks)), NoteStore(lambda: next(ticks))
    return phone, SyncClient(phone, server), laptop, SyncClient(laptop, server)


def test_new_note_reaches_the_other_device(devices):
    phone, phone_sync, laptop, laptop_sync = devices
    phone.write("a", "milk")
    phone_sync.sync()
    laptop_sync.sync()
    assert laptop.read("a") == "milk"


def test_the_latest_edit_wins(devices):
    phone, phone_sync, laptop, laptop_sync = devices
    phone.write("a", "first")
    laptop.write("a", "second")
    phone_sync.sync()
    laptop_sync.sync()
    phone_sync.sync()
    assert phone.read("a") == laptop.read("a") == "second"


def test_delete_on_one_device(devices):
    phone, *_ = devices
    phone.write("a", "milk")
    phone.delete("a")
    assert phone.notes() == []
    with pytest.raises(KeyError):
        phone.read("a")
