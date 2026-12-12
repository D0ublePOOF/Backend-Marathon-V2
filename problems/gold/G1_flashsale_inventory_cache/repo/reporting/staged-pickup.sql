SELECT sheet, station, created_at, deadline AS expires_at, proposed_revision AS expected_revision
FROM handover_progress WHERE sku = ? AND state = 'ready'
ORDER BY deadline IS NULL, deadline, sequence;
