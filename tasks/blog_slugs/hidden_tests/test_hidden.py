from blog.site import Site
from blog.slug import unique_slug


def test_many_posts_with_one_title():
    site = Site()
    slugs = [site.create("Weekly update", str(n)).slug for n in range(1, 6)]
    assert slugs == [
        "weekly-update",
        "weekly-update-2",
        "weekly-update-3",
        "weekly-update-4",
        "weekly-update-5",
    ]


def test_every_post_keeps_its_own_page():
    site = Site()
    posts = [site.create("Weekly update", str(n)) for n in range(4)]
    for post in posts:
        post.published = True
    assert [site.page(post.slug).body for post in posts] == ["0", "1", "2", "3"]


def test_a_number_that_a_title_already_uses_is_skipped():
    assert unique_slug("Top", {"top", "top-2"}) == "top-3"


def test_free_slugs_get_no_number():
    assert unique_slug("Top", set()) == "top"
    assert unique_slug("Top", {"top-2"}) == "top"
    assert unique_slug("Top", {"top"}) == "top-2"
