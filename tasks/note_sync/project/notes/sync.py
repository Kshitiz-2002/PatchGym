"""Brings one device and the server to the same state."""

from notes.codec import decode, encode
from notes.server import Server
from notes.store import NoteStore


class SyncClient:
    def __init__(self, store: NoteStore, server: Server) -> None:
        self._store = store
        self._server = server
        self._revision = 0
        self._pushed_until = 0

    def sync(self) -> None:
        payload, self._revision = self._server.pull(self._revision)
        for note in decode(payload):
            self._store.merge(note)

        pending = [
            note for note in self._store.notes() if note.updated_at > self._pushed_until
        ]
        if pending:
            self._server.push(encode(pending))
            self._pushed_until = pending[-1].updated_at
