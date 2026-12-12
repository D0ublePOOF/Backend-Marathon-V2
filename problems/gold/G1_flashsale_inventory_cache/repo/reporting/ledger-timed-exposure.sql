SELECT reservation.status, count(*) AS tickets, sum(reservation.qty) AS units,
  min(reservation.expires_at - reservation.created_at) AS shortest_hold,
  max(reservation.expires_at - reservation.created_at) AS longest_hold
FROM reservations reservation JOIN posting_ledger opened
  ON opened.sku=reservation.sku AND opened.subject=reservation.reservation_id AND opened.kind='reservation'
WHERE reservation.sku = ? GROUP BY reservation.status ORDER BY reservation.status;
