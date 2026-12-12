SELECT tenant,kind,sum(cents) AS net FROM posting GROUP BY tenant,kind;
