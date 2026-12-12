SELECT account, ref, delta AS credit FROM legs WHERE delta>0 ORDER BY account, ref, position
