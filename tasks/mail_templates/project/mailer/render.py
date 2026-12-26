"""Fills in a template."""

from typing import Any

from mailer.context import Context
from mailer.parser import Loop, Node, Text, Variable, parse


def render(template: str, **values: Any) -> str:
    return _render_nodes(parse(template), Context(values))


def _render_nodes(nodes: list[Node], context: Context) -> str:
    out = []
    for node in nodes:
        if isinstance(node, Text):
            out.append(node.text)
        elif isinstance(node, Variable):
            out.append(str(context.lookup(node.path)))
        elif isinstance(node, Loop):
            for item in context.lookup(node.source):
                context.set(node.name, item)
                out.append(_render_nodes(node.body, context))
    return "".join(out)
