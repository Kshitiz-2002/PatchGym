# The total shows an old value

I keep my budget in a sheet. `B1` is my income, `B2` is tax (`=B1*2`, simplified), `B3` is tax
plus fees (`=B2+10`) and at the top, in `A1`, I have the sum of everything: `=B1+B3`.

If I change the income in `B1`, then `B2` and `B3` are right but `A1` is not. It has the new
income plus the old `B3`. If I type the same income again, `A1` becomes right. So it is always
one change behind.

My other sheet, where the total only adds up cells that I type in myself, is always right.
