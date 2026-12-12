CREATE TRIGGER IF NOT EXISTS ledger_plan_progress AFTER INSERT ON handover_event
BEGIN
  INSERT INTO posting_ledger(sku, kind, subject, detail)
    SELECT stage.sku, 'plan', stage.sheet,
      json_object('state', new.event, 'station', new.station, 'occurred_at', new.occurred_at)
    FROM handover_stage stage WHERE stage.sequence = new.plan;
END;
