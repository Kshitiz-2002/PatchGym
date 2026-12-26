import pytest

from blog.site import Site
from blog.slug import slugify


def test_slugify():
    assert slugify("Crème brûlée, again!") == "creme-brulee-again"
    assert slugify("???") == "post"


def test_same_title_twice():
    site = Site()
    assert site.create("Hello", "").slug == "hello"
    assert site.create("Hello", "").slug == "hello-2"


def test_only_published_posts_are_shown():
    site = Site()
    post = site.create("Hello", "text")
    assert site.page("hello") is None
    post.published = True
    assert site.page("hello") is post


def test_a_title_is_required():
    with pytest.raises(ValueError):
        Site().create("  ", "")
