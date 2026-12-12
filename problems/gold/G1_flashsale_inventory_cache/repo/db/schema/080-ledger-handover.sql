CREATE TRIGGER IF NOT EXISTS ledger_handover_commit AFTER INSERT ON handover_log
BEGIN
  INSERT INTO posting_ledger(sku, kind, subject, detail)
  VALUES(new.sku, 'handover', new.sheet,
    json_object('balance_revision', json_extract(new.confirmation, '$.balance.revision'),
      'line_count', json_array_length(new.confirmation, '$.items'),
      'expired_count', json_array_length(new.confirmation, '$.recovered')));
END;
