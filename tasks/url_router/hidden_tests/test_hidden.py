from itertools import permutations

from web.app import App


def make_app(patterns):
    app = App()
    for pattern in patterns:
        app.route(pattern)(lambda pattern=pattern, **values: pattern)
    return app


def test_a_fixed_address_wins_over_a_short_placeholder():
    app = make_app(["/users/<id>", "/users/new", "/u/<x>", "/u/settings"])
    assert app.handle("GET", "/users/new") == (200, "/users/new")
    assert app.handle("GET", "/u/settings") == (200, "/u/settings")
    assert app.handle("GET", "/users/12") == (200, "/users/<id>")


def test_the_order_of_registration_does_not_matter():
    for patterns in permutations(["/a/<x>", "/a/settings", "/<y>/settings", "/<y>/<x>"]):
        app = make_app(patterns)
        assert app.handle("GET", "/a/settings")[1] == "/a/settings"
        assert app.handle("GET", "/a/other")[1] == "/a/<x>"
        assert app.handle("GET", "/b/settings")[1] == "/<y>/settings"
        assert app.handle("GET", "/b/other")[1] == "/<y>/<x>"


def test_the_leftmost_fixed_part_decides():
    app = make_app(["/files/<folder>/latest", "/files/shared/<name>"])
    assert app.handle("GET", "/files/shared/latest")[1] == "/files/shared/<name>"
    assert app.handle("GET", "/files/mine/latest")[1] == "/files/<folder>/latest"


def test_addresses_of_different_length():
    app = make_app(["/<a>", "/<a>/<b>", "/x"])
    assert app.handle("GET", "/x")[1] == "/x"
    assert app.handle("GET", "/x/y")[1] == "/<a>/<b>"
    assert app.handle("GET", "/x/y/z")[0] == 404
