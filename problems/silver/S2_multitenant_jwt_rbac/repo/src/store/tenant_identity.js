function key(actor) {
  return [String(actor.tenant || ''), String(actor.user || '')];
}
module.exports = { key };
