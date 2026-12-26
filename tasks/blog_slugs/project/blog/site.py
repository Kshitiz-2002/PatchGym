"""All posts of a blog, found by their slug."""

from blog.posts import Post
from blog.slug import unique_slug


class Site:
    def __init__(self) -> None:
        self._posts: list[Post] = []

    def _slugs(self) -> set[str]:
        return {post.slug for post in self._posts}

    def create(self, title: str, body: str) -> Post:
        if not title.strip():
            raise ValueError("a post needs a title")
        post = Post(unique_slug(title, self._slugs()), title.strip(), body)
        self._posts.append(post)
        return post

    def page(self, slug: str) -> Post | None:
        """The published post at this address. Later posts are checked first."""
        for post in reversed(self._posts):
            if post.slug == slug and post.published:
                return post
        return None

    def delete(self, slug: str) -> None:
        self._posts = [post for post in self._posts if post.slug != slug]
