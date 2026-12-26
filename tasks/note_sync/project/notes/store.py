"""The notes on one device."""

from collections.abc import Callable
from dataclasses import replace

from notes.model import Note, is_newer


class NoteStore:
    def __init__(self, clock: Callable[[], int]) -> None:
        self._clock = clock
        self._notes: dict[str, Note] = {}

    def write(self, note_id: str, text: str) -> None:
        """Create a note or replace its text."""
        self._notes[note_id] = Note(note_id, text, self._clock())

    def delete(self, note_id: str) -> None:
        note = self._notes.get(note_id)
        if note is None or note.deleted:
            raise KeyError(note_id)
        self._notes[note_id] = replace(note, deleted=True, updated_at=self._clock())

    def read(self, note_id: str) -> str:
        note = self._notes.get(note_id)
        if note is None or note.deleted:
            raise KeyError(note_id)
        return note.text

    def notes(self) -> list[Note]:
        """The notes to show, oldest change first."""
        visible = [note for note in self._notes.values() if not note.deleted]
        return sorted(visible, key=lambda note: (note.updated_at, note.id))

    def everything(self) -> list[Note]:
        """All records, including those of deleted notes."""
        return sorted(self._notes.values(), key=lambda note: (note.updated_at, note.id))

    def merge(self, incoming: Note) -> bool:
        """Take over a version from elsewhere if it is newer than ours."""
        if not is_newer(incoming, self._notes.get(incoming.id)):
            return False
        self._notes[incoming.id] = incoming
        return True
