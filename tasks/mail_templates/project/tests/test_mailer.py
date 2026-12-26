import pytest

from mailer import render
from mailer.errors import TemplateError


def test_variables():
    assert render("Hello {{ user.name }}!", user={"name": "Ada"}) == "Hello Ada!"


def test_loop():
    template = "{% for item in items %}{{ item }}, {% end %}done"
    assert render(template, items=["a", "b"]) == "a, b, done"


def test_nested_loops():
    template = "{% for row in rows %}{% for cell in row %}{{ cell }}{% end %};{% end %}"
    assert render(template, rows=[[1, 2], [3]]) == "12;3;"


@pytest.mark.parametrize("template", ["{{ who }}", "{% end %}", "{% for a in b %}", "{% if %}"])
def test_errors(template):
    with pytest.raises(TemplateError):
        render(template)
