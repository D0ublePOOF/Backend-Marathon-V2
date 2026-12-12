function legacyRows(body) {
  if (!Array.isArray(body?.entries)) return null;
  return body.entries.map(entry => ({ service: entry?.route, quantity: entry?.copies }));
}
function currentRows(body) { return body?.items; }
module.exports = { currentRows, legacyRows };
