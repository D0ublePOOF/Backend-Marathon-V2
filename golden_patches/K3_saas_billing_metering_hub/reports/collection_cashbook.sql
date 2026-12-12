SELECT tenant, plan, reference AS payment, minor, reversed
FROM collection_payment
ORDER BY tenant, sequence;
