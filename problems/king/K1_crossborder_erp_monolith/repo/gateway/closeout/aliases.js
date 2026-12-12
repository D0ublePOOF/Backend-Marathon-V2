const books = new Map([
  ['v1', { closeout:'folder', dispatches:'slips', revision:'cutoff' }],
  ['v2', { closeout:'batch_id', dispatches:'entries', revision:'book_revision' }],
  ['v3', {}],
]);
const lines = new Map([
  ['v1', { return_ref:'rma', destination:'dock', rate:'fx' }],
  ['v2', { return_ref:'credit_no', destination:'receiving_depot', rate:'exchange_rate' }],
  ['v3', {}],
]);
function closeoutAliases(version) { return books.get(version); }
function lineAliases(version) { return lines.get(version); }
module.exports = {closeoutAliases,lineAliases};
