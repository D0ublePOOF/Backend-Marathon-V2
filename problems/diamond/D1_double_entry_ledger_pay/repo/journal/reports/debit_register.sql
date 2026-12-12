SELECT account, ref, -delta AS debit FROM legs WHERE delta<0 ORDER BY account, ref, position
