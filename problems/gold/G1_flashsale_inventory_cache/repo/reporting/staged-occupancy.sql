SELECT json_extract(item.value, '$.action') AS planned_action,
  count(*) AS mentions, count(DISTINCT json_extract(item.value, '$.reservation_id')) AS distinct_reservations
FROM handover_progress AS stage CROSS JOIN json_each(stage.instructions, '$.items') AS item
WHERE stage.sku = ? AND stage.state = 'ready'
GROUP BY planned_action ORDER BY planned_action;
