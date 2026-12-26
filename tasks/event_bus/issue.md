# The first signup after a restart is not counted

On startup we register three things for `user.signup`:

1. a one-time handler that posts "first signup today!" to our chat
2. a counter for the statistics page
3. a handler that sends the welcome mail

After every restart the counter is one too low. The chat message arrives and the welcome
mail is sent, but the counter never hears about the first signup. From the second signup on
everything works.

If I register the counter before the chat message, the numbers are right, but then somebody
else's handler has the same problem. It should not depend on the order.
