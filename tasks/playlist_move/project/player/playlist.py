"""An ordered list of songs. Positions start at 1."""

from player.song import Song


class Playlist:
    def __init__(self, songs: list[Song] | None = None) -> None:
        self._songs = list(songs or [])

    def titles(self) -> list[str]:
        return [song.title for song in self._songs]

    def total_seconds(self) -> int:
        return sum(song.seconds for song in self._songs)

    def add(self, song: Song) -> None:
        self._songs.append(song)

    def remove(self, position: int) -> Song:
        return self._songs.pop(self._index(position))

    def move(self, position: int, target: int) -> None:
        """Move the song at `position` so that it ends up at `target`."""
        source, destination = self._index(position), self._index(target)
        song = self._songs.pop(source)
        if destination > source:
            destination -= 1
        self._songs.insert(destination, song)

    def _index(self, position: int) -> int:
        if not 1 <= position <= len(self._songs):
            raise IndexError(f"no position {position} in a playlist of {len(self._songs)}")
        return position - 1
