"""Turns template text into a tree of nodes."""

import re
from dataclasses import dataclass, field

from mailer.errors import TemplateError

_TAG = re.compile(r"(\{\{.*?\}\}|\{%.*?%\})", re.DOTALL)
_LOOP = re.compile(r"for (\w+) in ([\w.]+)")


@dataclass
class Text:
    text: str


@dataclass
class Variable:
    path: str


@dataclass
class Loop:
    name: str
    source: str
    body: list["Node"] = field(default_factory=list)


Node = Text | Variable | Loop


def parse(template: str) -> list[Node]:
    root: list[Node] = []
    open_loops: list[Loop] = []
    for part in _TAG.split(template):
        target = open_loops[-1].body if open_loops else root
        inside = part[2:-2].strip()
        if part.startswith("{{"):
            target.append(Variable(inside))
        elif not part.startswith("{%"):
            target.append(Text(part))
        elif inside == "end":
            if not open_loops:
                raise TemplateError("end without for")
            open_loops.pop()
        elif match := _LOOP.fullmatch(inside):
            loop = Loop(match[1], match[2])
            target.append(loop)
            open_loops.append(loop)
        else:
            raise TemplateError(f"unknown tag: {inside}")
    if open_loops:
        raise TemplateError(f"loop over {open_loops[-1].source} has no end")
    return root
