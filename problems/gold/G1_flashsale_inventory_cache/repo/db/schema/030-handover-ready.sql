CREATE INDEX IF NOT EXISTS handover_ready_queue
  ON handover_stage(sku, sequence) WHERE state = 'ready';
CREATE INDEX IF NOT EXISTS handover_events_by_plan ON handover_event(plan, sequence);
