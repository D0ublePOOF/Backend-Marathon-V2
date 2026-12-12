SELECT tenant, plan, reference AS payment, minor, reversed
FROM collection_payment
WHERE reversed = 0
ORDER BY tenant, plan, reference;
