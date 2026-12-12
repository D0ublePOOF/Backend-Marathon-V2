SELECT account, opening, movement, balance FROM closing_line WHERE batch=? ORDER BY account;
