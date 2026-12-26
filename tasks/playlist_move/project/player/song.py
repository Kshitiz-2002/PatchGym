from dataclasses import dataclass


@dataclass(frozen=True)
class Song:
    title: str
    seconds: int

    def length(self) -> str:
        return f"{self.seconds // 60}:{self.seconds % 60:02d}"
