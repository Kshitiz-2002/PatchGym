"""What plays next."""

from player.playlist import Playlist


class Queue:
    def __init__(self, playlist: Playlist, repeat: bool = False) -> None:
        self._playlist = playlist
        self._repeat = repeat
        self._position = 0

    def next_title(self) -> str | None:
        titles = self._playlist.titles()
        if self._position >= len(titles):
            if not self._repeat or not titles:
                return None
            self._position = 0
        title = titles[self._position]
        self._position += 1
        return title
