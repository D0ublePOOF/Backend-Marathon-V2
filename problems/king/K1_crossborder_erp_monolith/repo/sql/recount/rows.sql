SELECT warehouse,expected,observed,difference,kind FROM recount_row WHERE tenant=? AND packet=? AND recount=? ORDER BY warehouse;
