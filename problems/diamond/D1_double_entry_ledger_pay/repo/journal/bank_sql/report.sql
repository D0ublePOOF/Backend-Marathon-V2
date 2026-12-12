SELECT account, expected, actual, kind, difference FROM bank_difference WHERE batch=? AND upload=? ORDER BY account;
