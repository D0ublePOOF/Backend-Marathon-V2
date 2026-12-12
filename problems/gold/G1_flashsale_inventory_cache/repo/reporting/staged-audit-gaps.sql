SELECT sheet, state, event_count FROM handover_progress
WHERE sku = ? AND event_count <> CASE WHEN state = 'ready' THEN 1 ELSE 2 END
ORDER BY sequence;
