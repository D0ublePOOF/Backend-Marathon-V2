const { packSizes } = require('./catalog');

function fromScanner(form) {
  const size = packSizes[form.pack];
  if (!Number.isSafeInteger(size)) throw new TypeError('Unknown case label');
  if (!Number.isSafeInteger(form.cases)) throw new TypeError('Invalid case count');
  const quantity = form.cases * size;
  return {
    sku: form.item, user_id: form.customer, receipt: form.reference,
    qty: quantity, ttl_seconds: form.holdSeconds ?? 60, now: form.at
  };
}
module.exports = { fromScanner };
