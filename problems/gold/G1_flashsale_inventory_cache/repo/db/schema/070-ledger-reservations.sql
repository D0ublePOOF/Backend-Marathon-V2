CREATE TRIGGER IF NOT EXISTS ledger_reservation_open AFTER INSERT ON reservations
BEGIN
  INSERT INTO posting_ledger(sku, kind, subject, detail)
  VALUES(new.sku, 'reservation', new.reservation_id,
    json_object('qty', new.qty, 'created_at', new.created_at, 'expires_at', new.expires_at));
END;
CREATE TRIGGER IF NOT EXISTS ledger_reservation_transition AFTER UPDATE OF status ON reservations
WHEN old.status <> new.status
BEGIN
  INSERT INTO posting_ledger(sku, kind, subject, detail)
  VALUES(new.sku, 'settlement', new.reservation_id,
    json_object('previous', old.status, 'state', new.status, 'qty', new.qty));
END;
