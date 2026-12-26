# Songs end up one position too high when I move them down

My playlist is A, B, C, D. I move A to position 3 and expect B, C, A, D. I get B, A, C, D.

Moving a song up works. I also cannot move a song to the very end: moving A to position 4
puts it in front of D.

Positions in the app start at 1 and mean "this is where the song should be afterwards".
