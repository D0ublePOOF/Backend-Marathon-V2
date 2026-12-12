SELECT station, state, count(*) AS sheets, min(created_at) AS oldest_event_time,
  max(classified_at) AS latest_classification FROM handover_progress WHERE sku = ?
GROUP BY station, state ORDER BY station, state;
