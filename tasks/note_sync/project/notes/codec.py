"""Converts notes to and from the JSON that travels between device and server."""

import json
from collections.abc import Iterable

from notes.model import Note


def encode(notes: Iterable[Note]) -> str:
    rows = [
        {"id": note.id, "text": note.text, "updated_at": note.updated_at} for note in notes
    ]
    return json.dumps({"version": 1, "notes": rows})


def decode(payload: str) -> list[Note]:
    data = json.loads(payload)
    if data.get("version") != 1:
        raise ValueError("unsupported payload version")
    return [Note(row["id"], row["text"], row["updated_at"]) for row in data["notes"]]
