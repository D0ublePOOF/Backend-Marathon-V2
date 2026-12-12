function stockCard(row) {
  return { item: row.sku, free: row.available, onHold: row.reserved, sent: row.sold };
}
module.exports = { stockCard };
