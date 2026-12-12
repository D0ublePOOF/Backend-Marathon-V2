CREATE VIEW IF NOT EXISTS live_transfers AS
SELECT v.* FROM vouchers v
WHERE v.kind='P' AND NOT EXISTS (SELECT 1 FROM vouchers u WHERE u.origin=v.ref);
