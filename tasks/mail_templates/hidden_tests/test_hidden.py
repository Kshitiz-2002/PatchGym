import pytest

from mailer import render
from mailer.errors import TemplateError


def test_the_outer_value_is_back_after_the_loop():
    template = (
        "Hello {{ name }}!\n{% for name in items %}- {{ name }}\n{% end %}Thank you, {{ name }}"
    )
    text = render(template, name="Ada", items=["pen", "ink"])
    assert text == "Hello Ada!\n- pen\n- ink\nThank you, Ada"


def test_nested_loops_with_the_same_word():
    template = "{% for x in rows %}{% for x in x.cells %}{{ x }}{% end %}={{ x.sum }};{% end %}"
    rows = [{"cells": [1, 2], "sum": 3}, {"cells": [4], "sum": 4}]
    assert render(template, rows=rows) == "12=3;4=4;"


def test_a_loop_word_is_unknown_after_the_loop():
    with pytest.raises(TemplateError, match="unknown name: item"):
        render("{% for item in items %}{{ item }}{% end %}{{ item }}", items=["a"])


def test_an_empty_loop_changes_nothing():
    assert render("{% for a in b %}{{ a }}{% end %}{{ a }}", a="x", b=[]) == "x"


def test_outer_values_can_be_used_inside_loops():
    template = "{% for item in items %}{{ prefix }}{{ item }} {% end %}{{ prefix }}"
    assert render(template, prefix="#", items=[1, 2]) == "#1 #2 #"


def test_the_callers_data_is_not_changed():
    items = [{"n": 1}]
    render("{% for item in items %}{{ item.n }}{% end %}", items=items)
    assert items == [{"n": 1}]
