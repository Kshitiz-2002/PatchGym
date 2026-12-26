"""The server keeps the newest version of each note and numbers every change."""

from notes.codec import decode, encode
from notes.model import Note, is_newer


class Server:
    def __init__(self) -> None:
        self._notes: dict[str, Note] = {}
        self._changed_in: dict[str, int] = {}
        self.revision = 0

    def push(self, payload: str) -> int:
        """Store the versions that are newer than ours. Returns how many were."""
        accepted = 0
        for note in decode(payload):
            if is_newer(note, self._notes.get(note.id)):
                self.revision += 1
                self._notes[note.id] = note
                self._changed_in[note.id] = self.revision
                accepted += 1
        return accepted

    def pull(self, since: int) -> tuple[str, int]:
        """Everything that changed after revision `since`, and the current revision."""
        changed = [
            note for note_id, note in self._notes.items() if self._changed_in[note_id] > since
        ]
        return encode(changed), self.revision
