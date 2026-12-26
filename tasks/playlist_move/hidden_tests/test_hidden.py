import pytest

from player.playlist import Playlist
from player.song import Song


def move(position, target):
    playlist = Playlist([Song(title, 60) for title in "ABCD"])
    playlist.move(position, target)
    return "".join(playlist.titles())


def test_move_down():
    assert move(1, 3) == "BCAD"


def test_move_to_the_end():
    assert move(1, 4) == "BCDA"


def test_move_down_by_one():
    assert move(2, 3) == "ACBD"


def test_move_up():
    assert move(3, 1) == "CABD"
    assert move(4, 3) == "ABDC"


def test_move_to_the_same_place():
    assert move(2, 2) == "ABCD"


def test_positions_are_still_checked():
    with pytest.raises(IndexError):
        move(1, 5)
