import pytest

from player.playlist import Playlist
from player.queue import Queue
from player.song import Song


@pytest.fixture
def playlist():
    return Playlist([Song(title, 60) for title in "ABCD"])


def test_move_up(playlist):
    playlist.move(4, 2)
    assert playlist.titles() == ["A", "D", "B", "C"]


def test_remove(playlist):
    assert playlist.remove(1).title == "A"
    assert playlist.total_seconds() == 180


def test_bad_position(playlist):
    with pytest.raises(IndexError):
        playlist.move(1, 5)
    with pytest.raises(IndexError):
        playlist.remove(0)


def test_repeat():
    queue = Queue(Playlist([Song("A", 1), Song("B", 1)]), repeat=True)
    assert [queue.next_title() for _ in range(3)] == ["A", "B", "A"]


def test_length():
    assert Song("A", 185).length() == "3:05"
