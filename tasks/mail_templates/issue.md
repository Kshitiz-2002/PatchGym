# The wrong name at the end of our mails

Our order mail looks like this:

    Hello {{ name }}!
    {% for name in items %}- {{ name }}
    {% end %}Thank you, {{ name }}

For Ada, who ordered a pen and some ink, the mail ends with "Thank you, ink". The first line is
right.

There is a related problem with a list inside a list. If the inner loop uses the same word as
the outer loop, everything in the outer loop after it shows the last inner value.

A word that is only used inside a loop should also be unknown after the loop. At the moment it
still has the last value, and that is how a typo went out to 300 customers instead of giving us
the usual "unknown name" error.
