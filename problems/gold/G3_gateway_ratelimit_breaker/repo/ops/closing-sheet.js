const { totals } = require('./reconcile');
function closingSheet(sheets) {
  const book = new Map();
  for (const rows of sheets) {
    for (const [key, units] of Object.entries(totals(rows))) book.set(key, (book.get(key) || 0) + units);
  }
  return Array.from(book, ([key, units]) => {
    const [customer, service] = JSON.parse(key);
    return { customer, service, units };
  }).sort((a, b) => a.customer.localeCompare(b.customer) || a.service.localeCompare(b.service));
}
module.exports = { closingSheet };
