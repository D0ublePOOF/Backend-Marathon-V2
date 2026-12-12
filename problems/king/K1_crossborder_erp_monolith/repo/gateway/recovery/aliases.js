const tables = new Map([
  ['v1', {closeout:'folder', recovery:'repair', revision:'cutoff', reason:'note'}],
  ['v2', {closeout:'batch_id', recovery:'repair_id', revision:'book_revision', reason:'comment'}],
  ['v3', {}],
]);
function recoveryAlias(version) { return tables.get(version); }
module.exports = {recoveryAlias};
