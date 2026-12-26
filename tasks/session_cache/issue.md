# Active users lose their session although old ones have expired

We keep login sessions in this cache, with room for a limited number and a lifetime of 30
minutes. In the morning there are many sessions left over from the day before. They have all
expired, and nobody can use them any more.

Still, when new people log in, the cache throws out users who are working right now and keeps
the dead sessions. It happens to people who logged in once and then keep an open page, for
example with room for 3:

- a kiosk session is created that lasts all day, and is read once at 8:00
- two short sessions are read a moment later, and both expire at 8:30
- at 9:00 someone new logs in, and the kiosk is logged out

There was room, since the two others were long dead.

When all sessions are alive, throwing out the one that was not used for the longest time is
what we want.
