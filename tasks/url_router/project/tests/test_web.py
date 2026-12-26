import pytest

from web.app import App


@pytest.fixture
def app():
    app = App()

    @app.route("/")
    def home():
        return "home"

    @app.route("/posts/<number>")
    def post(number):
        return f"post {number}"

    @app.route("/posts/top")
    def top():
        return "top posts"

    @app.route("/posts/<number>", method="POST")
    def save(number):
        return f"saved {number}"

    return app


def test_pages(app):
    assert app.handle("GET", "/") == (200, "home")
    assert app.handle("GET", "/posts/7/") == (200, "post 7")
    assert app.handle("GET", "/posts/7?full=1") == (200, "post 7")


def test_methods(app):
    assert app.handle("POST", "/posts/7") == (200, "saved 7")
    assert app.handle("DELETE", "/posts/7")[0] == 404


def test_fixed_address_goes_first(app):
    assert app.handle("GET", "/posts/top") == (200, "top posts")


def test_not_found(app):
    assert app.handle("GET", "/nothing")[0] == 404
