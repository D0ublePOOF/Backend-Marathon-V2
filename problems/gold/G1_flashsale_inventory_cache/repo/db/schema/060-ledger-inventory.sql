CREATE TRIGGER IF NOT EXISTS ledger_inventory_registration AFTER INSERT ON inventory
BEGIN
  INSERT INTO posting_ledger(sku, kind, subject, detail)
  VALUES(new.sku, 'registration', new.sku,
    json_object('total_stock', new.total_stock, 'revision', new.revision));
END;
CREATE TRIGGER IF NOT EXISTS ledger_inventory_revision AFTER UPDATE ON inventory
WHEN old.revision <> new.revision
BEGIN
  INSERT INTO posting_ledger(sku, kind, subject, detail)
  VALUES(new.sku, 'balance', new.sku,
    json_object('prior_revision', old.revision, 'revision', new.revision,
      'available', new.available, 'sold', new.sold, 'reserved', new.reserved,
      'change_available', new.available - old.available,
      'change_sold', new.sold - old.sold, 'change_reserved', new.reserved - old.reserved));
END;
