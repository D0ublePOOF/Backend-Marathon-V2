CREATE VIEW IF NOT EXISTS handover_progress AS
  SELECT stage.sku, stage.sheet, stage.state, stage.sequence, stage.station,
    stage.proposed_revision, stage.created_at, stage.deadline, stage.classified_at,
    stage.instructions, stage.result, count(event.sequence) AS event_count
  FROM handover_stage stage LEFT JOIN handover_event event ON event.plan = stage.sequence
  GROUP BY stage.sequence;
