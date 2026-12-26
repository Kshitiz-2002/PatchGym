# People keep access after I take it away

Our roles build on each other: `editor` includes everything a `reader` may do, and `admin`
includes everything an `editor` may do.

I took the right `export` away from `reader`. Readers could not export any more, which is
right. But editors and admins who had already used the export that day still could, until we
restarted the server the next morning. Nobody had given them that right directly.

It also happens the other way round. After I gave `reader` a new right, some editors had it at
once, and others were refused until the restart.

Changing which role another role builds on has the same effect.
