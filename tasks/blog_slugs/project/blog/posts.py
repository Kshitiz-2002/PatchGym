from dataclasses import dataclass


@dataclass
class Post:
    slug: str
    title: str
    body: str
    published: bool = False
