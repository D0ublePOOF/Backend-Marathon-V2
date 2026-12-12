SELECT stage.sheet, reservation.reservation_id, reservation.status,
  reservation.expires_at FROM handover_progress stage
  CROSS JOIN json_each(stage.instructions, '$.items') item
  LEFT JOIN reservations reservation ON reservation.reservation_id=json_extract(item.value, '$.reservation_id')
WHERE stage.sku = ? AND stage.state = 'ready' AND (reservation.status IS NULL OR reservation.status <> 'reserved')
ORDER BY stage.sequence, item.key;
