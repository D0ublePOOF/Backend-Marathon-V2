SELECT stage.sheet, stage.station AS started_at_desk, event.station AS settled_by_desk,
  event.event, event.occurred_at AS settled_at
FROM handover_stage stage JOIN handover_event event ON event.plan=stage.sequence
WHERE stage.sku = ? AND event.event <> 'staged' ORDER BY event.sequence;
