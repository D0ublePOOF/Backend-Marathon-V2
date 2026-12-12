const { labels } = require('./catalog');
function dispatchTicket(row) {
  return {
    ref: row.receipt, pick_id: row.reservation_id, item: row.sku,
    units: row.qty, lane: labels[row.status], cutoff: row.expires_at
  };
}
module.exports = { dispatchTicket };
