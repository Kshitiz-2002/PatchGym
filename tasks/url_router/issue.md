# /users/new shows "user not found"

Our web app has a page for a single user, `/users/<id>`, and one to create a user,
`/users/new`. Since we split the code into modules, the first one is registered earlier, and
`/users/new` now opens the page for a user with the id "new".

The documentation of the router says that a fixed address always goes before one with a
placeholder, no matter in which order they are added. That seems to be true for some of our
pages, but not for this one. `/files/<folder>/latest` and `/files/shared/<name>` are confusing
as well: `/files/shared/latest` should open the second one, because it is more exact earlier in
the address.
